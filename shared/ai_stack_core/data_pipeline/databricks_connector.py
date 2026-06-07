import json
import logging
import asyncio
import time
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    from databricks.sdk import WorkspaceClient
    from databricks.sdk.service import jobs, compute, catalog, sql, ml, pipelines
    from databricks.sdk.core import DatabricksError
    _databricks_sdk_available = True
except ImportError:
    _databricks_sdk_available = False
    WorkspaceClient = None

try:
    import mlflow
    from mlflow.tracking import MlflowClient
    _mlflow_available = True
except ImportError:
    _mlflow_available = False

try:
    import requests
    _requests_available = True
except ImportError:
    _requests_available = False


class ClusterState(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    RESTARTING = "RESTARTING"
    RESIZING = "RESIZING"
    TERMINATING = "TERMINATING"
    TERMINATED = "TERMINATED"
    ERROR = "ERROR"
    UNKNOWN = "UNKNOWN"


class JobState(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"
    TIMEDOUT = "TIMEDOUT"
    CANCELED = "CANCELED"


@dataclass
class DatabricksConfig:
    host: str = ""
    token: str = ""
    workspace_id: Optional[str] = None
    cluster_id: Optional[str] = None
    warehouse_id: Optional[str] = None
    sql_warehouse_id: Optional[str] = None
    catalog: Optional[str] = None
    schema: Optional[str] = None
    azure_workspace_resource_id: Optional[str] = None
    google_service_account: Optional[str] = None
    profile: Optional[str] = None
    timeout: int = 120

    @classmethod
    def from_env(cls):
        import os
        return cls(
            host=os.getenv("DATABRICKS_HOST", ""),
            token=os.getenv("DATABRICKS_TOKEN", ""),
            cluster_id=os.getenv("DATABRICKS_CLUSTER_ID"),
            warehouse_id=os.getenv("DATABRICKS_WAREHOUSE_ID"),
            catalog=os.getenv("DATABRICKS_CATALOG"),
            schema=os.getenv("DATABRICKS_SCHEMA"),
        )


@dataclass
class ClusterConfig:
    cluster_name: str = "ai-stack-cluster"
    spark_version: str = "15.4.x-scala2.12"
    node_type_id: str = "i3.xlarge"
    autoscale_min_workers: int = 1
    autoscale_max_workers: int = 5
    num_workers: Optional[int] = None
    autotermination_minutes: int = 30
    spark_conf: Dict[str, str] = field(default_factory=lambda: {
        "spark.databricks.delta.preview.enabled": "true",
        "spark.sql.adaptive.enabled": "true",
    })
    custom_tags: Dict[str, str] = field(default_factory=lambda: {"application": "ai-stack"})


class DatabricksConnector:
    def __init__(self, config: Optional[DatabricksConfig] = None):
        self.config = config or DatabricksConfig()
        self._client: Optional[WorkspaceClient] = None
        self._mlflow_client: Any = None
        self._http_session: Any = None

    @property
    def client(self) -> WorkspaceClient:
        if self._client is None:
            if not _databricks_sdk_available:
                raise RuntimeError("databricks-sdk not installed. Run: pip install databricks-sdk")
            self._client = WorkspaceClient(
                host=self.config.host,
                token=self.config.token,
                azure_workspace_resource_id=self.config.azure_workspace_resource_id,
                google_service_account=self.config.google_service_account,
                profile=self.config.profile,
            )
        return self._client

    @property
    def mlflow_client(self) -> Any:
        if self._mlflow_client is None:
            if not _mlflow_available:
                raise RuntimeError("mlflow not installed. Run: pip install mlflow")
            self._mlflow_client = MlflowClient(
                tracking_uri=f"{self.config.host}/mlflow",
                registry_uri=f"{self.config.host}/api/2.0/mlflow",
            )
        return self._mlflow_client

    def _api_request(self, method: str, endpoint: str, data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        if not _requests_available:
            raise RuntimeError("requests not installed")
        url = f"{self.config.host}/api/2.0/{endpoint}"
        headers = {"Authorization": f"Bearer {self.config.token}"}
        resp = requests.request(method, url, headers=headers, json=data, timeout=self.config.timeout)
        resp.raise_for_status()
        return resp.json() if resp.content else {}

    def list_clusters(self) -> List[Dict[str, Any]]:
        clusters = self.client.clusters.list()
        return [{"cluster_id": c.cluster_id, "cluster_name": c.cluster_name, "state": c.state.value if c.state else "UNKNOWN"} for c in clusters]

    def get_cluster(self, cluster_id: str) -> Dict[str, Any]:
        info = self.client.clusters.get(cluster_id=cluster_id)
        return {
            "cluster_id": info.cluster_id,
            "cluster_name": info.cluster_name,
            "state": info.state.value if info.state else "UNKNOWN",
            "node_type_id": info.node_type_id,
            "spark_version": info.spark_version,
            "num_workers": info.num_workers,
            "autoscale": {"min_workers": info.autoscale.min_workers, "max_workers": info.autoscale.max_workers} if info.autoscale else None,
            "creator_user_name": info.creator_user_name,
        }

    def create_cluster(self, cluster_config: Optional[ClusterConfig] = None) -> str:
        cfg = cluster_config or ClusterConfig()
        kwargs = {
            "cluster_name": cfg.cluster_name,
            "spark_version": cfg.spark_version,
            "node_type_id": cfg.node_type_id,
            "autotermination_minutes": cfg.autotermination_minutes,
            "spark_conf": cfg.spark_conf,
            "custom_tags": cfg.custom_tags,
        }
        if cfg.num_workers:
            kwargs["num_workers"] = cfg.num_workers
        else:
            kwargs["autoscale"] = compute.AutoScale(
                min_workers=cfg.autoscale_min_workers,
                max_workers=cfg.autoscale_max_workers,
            )
        info = self.client.clusters.create(**kwargs)
        logger.info(f"Cluster created: {info.cluster_id}")
        return info.cluster_id

    def start_cluster(self, cluster_id: str):
        self.client.clusters.start(cluster_id=cluster_id)
        logger.info(f"Cluster started: {cluster_id}")

    def stop_cluster(self, cluster_id: str):
        self.client.clusters.delete(cluster_id=cluster_id)
        logger.info(f"Cluster stopped: {cluster_id}")

    def restart_cluster(self, cluster_id: str):
        self.client.clusters.restart(cluster_id=cluster_id)
        logger.info(f"Cluster restarted: {cluster_id}")

    def resize_cluster(self, cluster_id: str, num_workers: Optional[int] = None, autoscale_min: Optional[int] = None, autoscale_max: Optional[int] = None):
        if num_workers:
            self.client.clusters.resize(cluster_id=cluster_id, num_workers=num_workers)
        elif autoscale_min and autoscale_max:
            self.client.clusters.resize(cluster_id=cluster_id, autoscale=compute.AutoScale(min_workers=autoscale_min, max_workers=autoscale_max))

    def wait_for_cluster_running(self, cluster_id: str, timeout: int = 600):
        self.client.clusters.ensure_cluster_is_running(cluster_id=cluster_id)
        logger.info(f"Cluster is running: {cluster_id}")

    def get_cluster_events(self, cluster_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        events = self.client.clusters.events(cluster_id=cluster_id, limit=limit)
        return [{"type": e.type.value if e.type else None, "timestamp": e.timestamp, "details": str(e.details)} for e in events.events]

    def pin_cluster(self, cluster_id: str):
        self.client.clusters.pin(cluster_id=cluster_id)

    def unpin_cluster(self, cluster_id: str):
        self.client.clusters.unpin(cluster_id=cluster_id)

    def list_instance_profiles(self) -> List[Dict[str, Any]]:
        profiles = self.client.clusters.list_instance_profiles()
        return [{"arn": p.arn, "name": p.name} for p in profiles]

    def list_node_types(self) -> List[Dict[str, Any]]:
        types = self.client.clusters.list_node_types()
        return [{"node_type_id": n.node_type_id, "memory_mb": n.memory_mb, "num_cores": n.num_cores} for n in types]

    def submit_job(self, task: Dict[str, Any], name: Optional[str] = None, cluster_id: Optional[str] = None) -> str:
        task_settings = jobs.SubmitTask.from_dict(task)
        if cluster_id is None:
            cluster_id = self.config.cluster_id
        kwargs = {
            "tasks": [task_settings],
            "run_name": name or "ai-stack-job",
        }
        if cluster_id:
            kwargs["existing_cluster_id"] = cluster_id
        else:
            kwargs["new_cluster"] = jobs.ClusterSpec(
                spark_version="15.4.x-scala2.12",
                node_type_id="i3.xlarge",
                num_workers=2,
            )
        run = self.client.jobs.submit(**kwargs)
        return run.run_id

    def submit_notebook_job(self, notebook_path: str, parameters: Optional[Dict[str, str]] = None, name: Optional[str] = None, cluster_id: Optional[str] = None, warehouse_id: Optional[str] = None) -> str:
        task = {
            "task_key": "notebook_task",
            "notebook_task": {
                "notebook_path": notebook_path,
                "base_parameters": parameters or {},
            },
        }
        if warehouse_id or self.config.warehouse_id:
            task["notebook_task"]["warehouse_id"] = warehouse_id or self.config.warehouse_id
        return self.submit_job(task, name=name, cluster_id=cluster_id)

    def submit_python_job(self, python_file: str, parameters: Optional[List[str]] = None, name: Optional[str] = None, cluster_id: Optional[str] = None) -> str:
        task = {
            "task_key": "python_task",
            "spark_python_task": {
                "python_file": python_file,
                "parameters": parameters or [],
            },
        }
        return self.submit_job(task, name=name, cluster_id=cluster_id)

    def submit_sql_job(self, sql_query: str, name: Optional[str] = None, warehouse_id: Optional[str] = None) -> str:
        wh_id = warehouse_id or self.config.sql_warehouse_id or self.config.warehouse_id
        task = {
            "task_key": "sql_task",
            "sql_task": {
                "query": {"query": sql_query},
                "warehouse_id": wh_id,
            },
        }
        return self.submit_job(task, name=name, cluster_id=None)

    def submit_multi_task_job(self, tasks: List[Dict[str, Any]], name: str = "multi-task-job") -> str:
        run = self.client.jobs.submit(run_name=name, tasks=[jobs.SubmitTask.from_dict(t) for t in tasks])
        return run.run_id

    def cancel_run(self, run_id: str):
        self.client.jobs.cancel_run(run_id=run_id)

    def get_run(self, run_id: str) -> Dict[str, Any]:
        run = self.client.jobs.get_run(run_id=run_id)
        return {
            "run_id": run.run_id,
            "state": run.state.life_cycle_state.value if run.state else "UNKNOWN",
            "result_state": run.state.result_state.value if run.state and run.state.result_state else None,
            "start_time": run.start_time,
            "end_time": run.end_time,
            "run_duration": run.run_duration,
            "run_page_url": run.run_page_url,
            "trigger": run.run_type.value if run.run_type else None,
        }

    def get_run_output(self, run_id: str) -> Dict[str, Any]:
        output = self.client.jobs.get_run_output(run_id=run_id)
        return {
            "error": output.error,
            "error_trace": output.error_trace,
            "metadata": output.metadata,
            "notebook_output": output.notebook_output,
            "sql_output": output.sql_output,
        }

    def list_runs(self, limit: int = 25) -> List[Dict[str, Any]]:
        runs = self.client.jobs.list_runs(limit=limit)
        return [{
            "run_id": r.run_id,
            "run_name": r.run_name,
            "state": r.state.life_cycle_state.value if r.state else "UNKNOWN",
            "start_time": r.start_time,
            "end_time": r.end_time,
        } for r in runs]

    def wait_for_run(self, run_id: str, timeout: int = 3600):
        self.client.jobs.wait_get_run_job_terminated(run_id, timeout=timeout)

    async def submit_and_wait(self, task: Dict[str, Any], name: Optional[str] = None, poll_interval: int = 10, timeout: int = 3600) -> Dict[str, Any]:
        run_id = self.submit_job(task, name=name)
        start = time.time()
        while time.time() - start < timeout:
            run = self.get_run(run_id)
            state = run.get("state", "PENDING")
            if state in ("TERMINATED", "SKIPPED", "INTERNAL_ERROR"):
                return run
            await asyncio.sleep(poll_interval)
        return {"run_id": run_id, "state": "TIMEDOUT", "timeout": timeout}

    def create_job(self, name: str, tasks: List[Dict[str, Any]], schedule: Optional[str] = None, email_notifications: Optional[Dict[str, Any]] = None) -> int:
        job_tasks = [jobs.Task.from_dict(t) for t in tasks]
        kwargs = {
            "name": name,
            "tasks": job_tasks,
        }
        if schedule:
            kwargs["schedule"] = jobs.CronSchedule(quartz_cron_expression=schedule, timezone_id="UTC")
        if email_notifications:
            kwargs["email_notifications"] = jobs.JobEmailNotifications(**email_notifications)
        job = self.client.jobs.create(**kwargs)
        logger.info(f"Job created: {job.job_id}")
        return job.job_id

    def delete_job(self, job_id: int):
        self.client.jobs.delete(job_id=job_id)

    def reset_job(self, job_id: int, new_tasks: List[Dict[str, Any]]):
        self.client.jobs.reset(job_id=job_id, new_tasks=[jobs.Task.from_dict(t) for t in new_tasks])

    def run_job_now(self, job_id: int, parameters: Optional[Dict[str, str]] = None) -> str:
        run = self.client.jobs.run_now(job_id=job_id, python_params=parameters)
        return run.run_id

    def execute_notebook(self, notebook_path: str, parameters: Optional[Dict[str, str]] = None, cluster_id: Optional[str] = None, timeout: int = 3600) -> Dict[str, Any]:
        cid = cluster_id or self.config.cluster_id
        if not cid:
            raise ValueError("cluster_id is required")
        ctx = self.client.cli.create_context(cluster_id=cid)
        try:
            cmd = self.client.cli.execute_command(
                cluster_id=cid,
                context_id=ctx.id,
                language="python",
                command=f"dbutils.notebook.run('{notebook_path}', 0, {json.dumps(parameters or {})})",
            )
            result = self.client.cli.wait_command_execution(
                cluster_id=cid,
                context_id=ctx.id,
                command_id=cmd.id,
                timeout=timeout,
            )
            return {"command_id": cmd.id, "result": result.results if result.results else None}
        finally:
            self.client.cli.destroy_context(cluster_id=cid, context_id=ctx.id)

    def execute_sql(self, query: str, warehouse_id: Optional[str] = None) -> List[Dict[str, Any]]:
        wh_id = warehouse_id or self.config.sql_warehouse_id or self.config.warehouse_id
        if not wh_id:
            raise ValueError("warehouse_id is required")
        result = self.client.sql.execute_statement(warehouse_id=wh_id, statement=query)
        rows = []
        if result.data and result.data.array:
            for row_data in result.data.array:
                row = {}
                for i, col in enumerate(result.manifest.columns):
                    row[col.name] = row_data.values[i] if i < len(row_data.values) else None
                rows.append(row)
        return rows

    def list_warehouses(self) -> List[Dict[str, Any]]:
        whs = self.client.warehouses.list()
        return [{"id": w.id, "name": w.name, "state": w.state.value if w.state else "UNKNOWN", "cluster_size": w.cluster_size, "num_clusters": w.num_clusters} for w in whs]

    def create_warehouse(self, name: str, cluster_size: str = "Small", min_clusters: int = 1, max_clusters: int = 1, auto_stop_mins: int = 30) -> str:
        wh = self.client.warehouses.create(
            name=name,
            cluster_size=cluster_size,
            min_num_clusters=min_clusters,
            max_num_clusters=max_clusters,
            auto_stop_mins=auto_stop_mins,
        )
        return wh.id

    def start_warehouse(self, warehouse_id: str):
        self.client.warehouses.start(id=warehouse_id)

    def stop_warehouse(self, warehouse_id: str):
        self.client.warehouses.stop(id=warehouse_id)

    def dbfs_list(self, path: str) -> List[Dict[str, Any]]:
        files = self.client.dbfs.list(path)
        return [{"path": f.path, "size": f.file_size, "is_dir": f.is_dir} for f in files]

    def dbfs_read(self, path: str, offset: int = 0, length: int = 1048576) -> bytes:
        response = self.client.dbfs.read(path=path, offset=offset, length=length)
        return response.data

    def dbfs_write(self, path: str, content: bytes, overwrite: bool = True):
        self.client.dbfs.upload(path=path, content=content, overwrite=overwrite)

    def dbfs_delete(self, path: str, recursive: bool = False):
        self.client.dbfs.delete(path=path, recursive=recursive)

    def dbfs_mkdirs(self, path: str):
        self.client.dbfs.mkdirs(path=path)

    def dbfs_move(self, source_path: str, dest_path: str):
        self.client.dbfs.move(source_path=source_path, dest_path=dest_path)

    def dbfs_copy_from_local(self, local_path: str, dbfs_path: str, overwrite: bool = True):
        self.client.dbfs.upload(dbfs_path, Path(local_path).read_bytes(), overwrite=overwrite)

    def dbfs_copy_to_local(self, dbfs_path: str, local_path: str):
        content = self.dbfs_read(dbfs_path)
        Path(local_path).write_bytes(content)

    def catalog_list(self, catalog_name: Optional[str] = None) -> List[Dict[str, Any]]:
        catalogs = self.client.catalogs.list() if not catalog_name else self.client.catalogs.list()
        return [{"name": c.name, "comment": c.comment, "owner": c.owner} for c in catalogs]

    def catalog_get(self, name: str) -> Dict[str, Any]:
        c = self.client.catalogs.get(name=name)
        return {"name": c.name, "comment": c.comment, "owner": c.owner, "properties": c.properties}

    def catalog_create(self, name: str, comment: Optional[str] = None):
        self.client.catalogs.create(name=name, comment=comment)

    def catalog_delete(self, name: str):
        self.client.catalogs.delete(name=name)

    def schema_list(self, catalog_name: str) -> List[Dict[str, Any]]:
        schemas = self.client.schemas.list(catalog_name=catalog_name)
        return [{"name": s.name, "catalog_name": s.catalog_name, "owner": s.owner} for s in schemas]

    def schema_create(self, catalog_name: str, name: str):
        self.client.schemas.create(catalog_name=catalog_name, name=name)

    def schema_delete(self, catalog_name: str, name: str):
        self.client.schemas.delete(catalog_name=catalog_name, name=name)

    def table_list(self, catalog_name: str, schema_name: str) -> List[Dict[str, Any]]:
        tables = self.client.tables.list(catalog_name=catalog_name, schema_name=schema_name)
        return [{"name": t.name, "table_type": t.table_type, "owner": t.owner} for t in tables]

    def table_get(self, catalog_name: str, schema_name: str, name: str) -> Dict[str, Any]:
        t = self.client.tables.get(catalog_name=catalog_name, schema_name=schema_name, name=name)
        return {"name": t.name, "table_type": t.table_type, "columns": [{"name": c.name, "type": c.type_text} for c in (t.columns or [])], "owner": t.owner}

    def volume_list(self, catalog_name: str, schema_name: str) -> List[Dict[str, Any]]:
        volumes = self.client.volumes.list(catalog_name=catalog_name, schema_name=schema_name)
        return [{"name": v.name, "volume_type": v.volume_type} for v in volumes]

    def create_delta_shares(self, name: str, comment: Optional[str] = None) -> str:
        share = self.client.shares.create(name=name, comment=comment)
        return share.name

    def list_delta_shares(self) -> List[Dict[str, Any]]:
        shares = self.client.shares.list()
        return [{"name": s.name, "owner": s.owner} for s in shares]

    def update_share_recipient(self, share_name: str, recipient_name: str):
        self.client.shares.share(share_name, recipient_name)

    def create_recipient(self, name: str, share_type: str = "DATABRICKS") -> Dict[str, Any]:
        r = self.client.recipients.create(name=name, share_type=share_type)
        return {"name": r.name, "activation_url": r.activation_url}

    def list_recipients(self) -> List[Dict[str, Any]]:
        recipients = self.client.recipients.list()
        return [{"name": r.name} for r in recipients]

    def add_table_to_share(self, share_name: str, catalog: str, schema: str, table: str):
        self.client.shares.update(
            name=share_name,
            updates=[{
                "action": "ADD",
                "data_object_type": "TABLE",
                "name": f"{catalog}.{schema}.{table}",
            }],
        )

    def mlflow_create_experiment(self, name: str, artifact_location: Optional[str] = None) -> str:
        exp_id = self.mlflow_client.create_experiment(name=name, artifact_location=artifact_location)
        return exp_id

    def mlflow_search_experiments(self, filter_str: Optional[str] = None) -> List[Dict[str, Any]]:
        experiments = self.mlflow_client.search_experiments(filter_string=filter_str)
        return [{"experiment_id": e.experiment_id, "name": e.name, "artifact_location": e.artifact_location} for e in experiments]

    def mlflow_create_run(self, experiment_id: Optional[str] = None, run_name: Optional[str] = None, tags: Optional[Dict[str, str]] = None) -> str:
        run = self.mlflow_client.create_run(experiment_id=experiment_id, run_name=run_name, tags=tags)
        return run.info.run_id

    def mlflow_log_param(self, run_id: str, key: str, value: Any):
        self.mlflow_client.log_param(run_id, key, value)

    def mlflow_log_metric(self, run_id: str, key: str, value: float, step: Optional[int] = None):
        self.mlflow_client.log_metric(run_id, key, value, step=step)

    def mlflow_log_artifact(self, run_id: str, local_path: str, artifact_path: Optional[str] = None):
        self.mlflow_client.log_artifact(run_id, local_path, artifact_path=artifact_path)

    def mlflow_set_tag(self, run_id: str, key: str, value: str):
        self.mlflow_client.set_tag(run_id, key, value)

    def mlflow_list_artifacts(self, run_id: str, path: Optional[str] = None) -> List[Dict[str, Any]]:
        artifacts = self.mlflow_client.list_artifacts(run_id, path=path)
        return [{"path": a.path, "is_dir": a.is_dir, "file_size": a.file_size} for a in artifacts]

    def mlflow_get_run(self, run_id: str) -> Dict[str, Any]:
        run = self.mlflow_client.get_run(run_id)
        return {
            "run_id": run.info.run_id,
            "experiment_id": run.info.experiment_id,
            "status": run.info.status,
            "params": run.data.params,
            "metrics": run.data.metrics,
            "tags": run.data.tags,
        }

    def mlflow_register_model(self, model_name: str, run_id: str, source: str) -> Any:
        result = self.mlflow_client.create_registered_model(model_name)
        version = self.mlflow_client.create_model_version(model_name, source, run_id)
        return {"model": result.name, "version": version.version}

    def mlflow_transition_model(self, model_name: str, version: int, stage: str):
        self.mlflow_client.transition_model_version_stage(model_name, version, stage)

    def secrets_list_scopes(self) -> List[Dict[str, Any]]:
        scopes = self.client.secrets.list_scopes()
        return [{"name": s.name, "backend_type": s.backend_type} for s in scopes]

    def secrets_list(self, scope: str) -> List[Dict[str, Any]]:
        secrets = self.client.secrets.list_secrets(scope=scope)
        return [{"key": s.key, "last_updated_timestamp": s.last_updated_timestamp} for s in secrets]

    def secrets_put(self, scope: str, key: str, value: str):
        self.client.secrets.put_secret(scope=scope, key=key, string_value=value)

    def secrets_delete(self, scope: str, key: str):
        self.client.secrets.delete_secret(scope=scope, key=key)

    def tokens_list(self) -> List[Dict[str, Any]]:
        tokens = self.client.tokens.list()
        return [{"id": t.token_id, "comment": t.comment, "creation_time": t.creation_time} for t in tokens]

    def tokens_create(self, comment: str, lifetime_seconds: int = 2592000) -> Dict[str, Any]:
        token = self.client.tokens.create(comment=comment, lifetime_seconds=lifetime_seconds)
        return {"id": token.token_info.token_id, "token_value": token.token_value}

    def tokens_delete(self, token_id: str):
        self.client.tokens.delete(token_id=token_id)

    def close(self):
        if self._client:
            pass

from __future__ import annotations

import json
import logging
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Union

logger = logging.getLogger(__name__)

try:
    import kfp
    from kfp import dsl, components
    from kfp.dsl import (
        Input,
        Output,
        Dataset,
        Model,
        Metrics,
        ClassificationMetrics,
        Artifact,
        HTML,
    )
    from kfp.client import Client as KFPClient
    from kfp.compiler import Compiler as KFPCompiler
    _KFP_AVAILABLE = True
except ImportError:
    _KFP_AVAILABLE = False
    kfp = None
    dsl = None
    KFPClient = None
    KFPCompiler = None


def kfp_component(
    func: Optional[Callable] = None,
    *,
    base_image: str = "python:3.10-slim",
    packages_to_install: Optional[List[str]] = None,
    output_component_file: Optional[str] = None,
) -> Callable:
    if not _KFP_AVAILABLE:
        logger.warning("Kubeflow not available — returning function unchanged")
        return func if func else lambda f: f

    def decorator(f: Callable) -> Callable:
        return components.create_component_from_func(
            func=f,
            base_image=base_image,
            packages_to_install=packages_to_install or [],
            output_component_file=output_component_file,
        )
    return decorator(func) if func else decorator


class KubeflowRunner:
    def __init__(self, host: Optional[str] = None, namespace: str = "kubeflow"):
        if not _KFP_AVAILABLE:
            raise ImportError("Kubeflow Pipelines is not installed. Install with: pip install kfp")

        self.host = host or os.getenv("KUBEFLOW_HOST", "http://localhost:8080")
        self.namespace = namespace
        self._client: Optional[KFPClient] = None

    @property
    def client(self) -> KFPClient:
        if self._client is None:
            self._client = KFPClient(host=self.host)
        return self._client

    def create_run(
        self,
        pipeline_func: Callable,
        arguments: Optional[Dict[str, Any]] = None,
        experiment_name: str = "Default",
        run_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        try:
            result = self.client.create_run_from_pipeline_func(
                pipeline_func=pipeline_func,
                arguments=arguments or {},
                experiment_name=experiment_name,
                run_name=run_name,
            )
            logger.info(f"Run created: {result.run_id}")
            return {"run_id": result.run_id, "run_url": result.run_url}
        except Exception as e:
            logger.error(f"Failed to create run: {e}")
            return {"error": str(e)}

    def list_runs(self, experiment_name: Optional[str] = None) -> List[Dict[str, Any]]:
        try:
            runs = self.client.list_runs(experiment_name=experiment_name)
            return [
                {
                    "run_id": r.run_id,
                    "name": r.name,
                    "status": r.status,
                    "created_at": str(r.created_at),
                }
                for r in runs
            ]
        except Exception as e:
            logger.error(f"Failed to list runs: {e}")
            return []

    def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        try:
            run = self.client.get_run(run_id)
            return {
                "run_id": run.run_id,
                "name": run.name,
                "status": run.status,
                "pipeline_name": run.pipeline_name,
                "experiment_name": run.experiment_name,
                "created_at": str(run.created_at),
                "finished_at": str(run.finished_at) if hasattr(run, "finished_at") else None,
                "metrics": [
                    {"name": m.name, "value": m.normalized_value, "format": m.format}
                    for m in run.metrics or []
                ],
            }
        except Exception as e:
            logger.error(f"Failed to get run {run_id}: {e}")
            return None

    def wait_for_run_completion(self, run_id: str, timeout: int = 3600) -> Optional[Dict[str, Any]]:
        try:
            response = self.client.wait_for_run_completion(run_id, timeout=timeout)
            return {"run_id": run_id, "status": response.run.status}
        except Exception as e:
            logger.error(f"Failed to wait for run {run_id}: {e}")
            return None


class KubeflowPipeline:
    def __init__(self, pipeline_name: str, pipeline_description: Optional[str] = None):
        if not _KFP_AVAILABLE:
            raise ImportError("Kubeflow Pipelines is not installed. Install with: pip install kfp")

        self.pipeline_name = pipeline_name
        self.pipeline_description = pipeline_description or ""
        self._compiler = KFPCompiler()

    # -- Pipeline DSL ----------------------------------------------------------

    def compile(self, pipeline_func: Callable, output_path: Optional[str] = None) -> str:
        output = output_path or f"{self.pipeline_name}.yaml"
        self._compiler.compile(
            pipeline_func=pipeline_func,
            package_path=output,
        )
        logger.info(f"Pipeline compiled to {output}")
        return output

    def upload(
        self,
        host: Optional[str] = None,
        pipeline_func: Optional[Callable] = None,
        package_path: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        client = KFPClient(host=host or os.getenv("KUBEFLOW_HOST", "http://localhost:8080"))

        if package_path:
            pipeline = client.upload_pipeline(
                pipeline_package_path=package_path,
                pipeline_name=self.pipeline_name,
            )
        elif pipeline_func:
            pipeline = client.upload_pipeline(
                pipeline_package_path=self.compile(pipeline_func),
                pipeline_name=self.pipeline_name,
            )
        else:
            logger.error("Either pipeline_func or package_path required")
            return None

        logger.info(f"Pipeline uploaded: {pipeline.id}")
        return {"pipeline_id": pipeline.id, "name": pipeline.name}

    # -- Component definition --------------------------------------------------

    @staticmethod
    def create_component_from_func(
        func: Callable,
        base_image: str = "python:3.10-slim",
        packages_to_install: Optional[List[str]] = None,
        output_component_file: Optional[str] = None,
    ) -> Callable:
        if not _KFP_AVAILABLE:
            return func
        return components.create_component_from_func(
            func=func,
            base_image=base_image,
            packages_to_install=packages_to_install or [],
            output_component_file=output_component_file,
        )

    @staticmethod
    def load_component_from_url(url: str) -> Callable:
        return components.load_component_from_url(url)

    @staticmethod
    def load_component_from_file(file_path: str) -> Callable:
        return components.load_component_from_file(file_path)

    # -- ContainerOp configuration ---------------------------------------------

    @staticmethod
    def configure_container_op(
        op: Any,
        cpu_limit: str = "1",
        memory_limit: str = "2Gi",
        gpu_limit: Optional[int] = None,
        gpu_vendor: str = "nvidia",
        retry_count: int = 0,
        timeout: int = 86400,
        display_name: Optional[str] = None,
        env_vars: Optional[Dict[str, str]] = None,
    ) -> Any:
        op.set_cpu_limit(cpu_limit)
        op.set_memory_limit(memory_limit)

        if gpu_limit:
            op.set_gpu_limit(gpu_limit, gpu_vendor)

        if retry_count > 0:
            op.set_retry(retry_count)

        if timeout:
            op.set_timeout(timeout)

        if display_name:
            op.set_display_name(display_name)

        if env_vars:
            for k, v in env_vars.items():
                op.container.add_env_variable(k, v)

        return op

    @staticmethod
    def add_volume(
        op: Any,
        name: str,
        mount_path: str,
        claim_name: str,
        sub_path: Optional[str] = None,
        read_only: bool = False,
    ) -> Any:
        op.add_volume(
            name=name,
            mount_path=mount_path,
            persistent_volume_claim=claim_name,
            sub_path=sub_path,
            read_only=read_only,
        )
        return op

    @staticmethod
    def add_sidecar(op: Any, sidecar_op: Any) -> Any:
        op.add_sidecar(sidecar_op)
        return op

    @staticmethod
    def after(op: Any, *dependencies: Any) -> Any:
        op.after(*dependencies)
        return op

    # -- Metric tracking -------------------------------------------------------

    @staticmethod
    def log_metrics(metrics_op: Any, metrics: Dict[str, float]) -> Any:
        op = dsl.ContainerOp(
            name="log-metrics",
            image="python:3.10-slim",
            command=["python", "-c"],
            arguments=[
                f"import json; print(json.dumps({json.dumps(metrics)}))"
            ],
        )
        return op

    # -- Pipeline creation helper ----------------------------------------------

    @staticmethod
    def create_pipeline(
        name: str,
        description: Optional[str] = None,
    ) -> Callable:
        def decorator(func: Callable) -> Callable:
            @dsl.pipeline(
                name=name,
                description=description or "",
            )
            def wrapper(*args, **kwargs) -> Any:
                return func(*args, **kwargs)
            return wrapper
        return decorator

    # -- Experiment management -------------------------------------------------

    def create_experiment(
        self,
        experiment_name: str,
        description: Optional[str] = None,
        host: Optional[str] = None,
    ) -> Dict[str, Any]:
        client = KFPClient(host=host or self.host or os.getenv("KUBEFLOW_HOST", "http://localhost:8080"))
        experiment = client.create_experiment(
            name=experiment_name,
            description=description or "",
        )
        logger.info(f"Experiment '{experiment_name}' created")
        return {"experiment_id": experiment.id, "name": experiment.name}

    def list_experiments(self, host: Optional[str] = None) -> List[Dict[str, Any]]:
        client = KFPClient(host=host or self.host or os.getenv("KUBEFLOW_HOST", "http://localhost:8080"))
        experiments = client.list_experiments()
        return [
            {"experiment_id": e.id, "name": e.name, "description": e.description}
            for e in experiments
        ]

    def schedule_run(
        self,
        pipeline_func: Callable,
        cron_expression: str,
        arguments: Optional[Dict[str, Any]] = None,
        experiment_name: str = "Default",
    ) -> Optional[Dict[str, Any]]:
        try:
            client = KFPClient(host=self.host)
            result = client.create_recurring_run(
                experiment_id=experiment_name,
                job_name=f"{self.pipeline_name}-scheduled",
                pipeline_func=pipeline_func,
                arguments=arguments or {},
                cron_expression=cron_expression,
            )
            logger.info(f"Recurring run created with schedule: {cron_expression}")
            return {"job_id": result.id}
        except Exception as e:
            logger.error(f"Failed to schedule run: {e}")
            return None

    def __repr__(self) -> str:
        return f"KubeflowPipeline(name='{self.pipeline_name}')"


# -- Convenience decorator for common components --------------------------------

def container_op(
    name: str,
    image: str,
    command: List[str],
    arguments: Optional[List[str]] = None,
    file_outputs: Optional[Dict[str, str]] = None,
    cpu: str = "1",
    memory: str = "2Gi",
) -> Any:
    op = dsl.ContainerOp(
        name=name,
        image=image,
        command=command,
        arguments=arguments or [],
        file_outputs=file_outputs or {},
    )
    op.set_cpu_limit(cpu).set_memory_limit(memory)
    return op

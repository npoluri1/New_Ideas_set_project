import json
import logging
import subprocess
import asyncio
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass, field
from pathlib import Path
from enum import Enum
from datetime import datetime

logger = logging.getLogger(__name__)

try:
    from jinja2 import Environment, FileSystemLoader, Template
    _jinja_available = True
except ImportError:
    _jinja_available = False
    Environment = None

try:
    from dbt.cli.main import dbtRunner, dbtRunnerResult
    _dbt_core_available = True
except ImportError:
    _dbt_core_available = False
    dbtRunner = None


class DbtAdapterType(str, Enum):
    SNOWFLAKE = "snowflake"
    BIGQUERY = "bigquery"
    POSTGRES = "postgres"
    REDSHIFT = "redshift"
    DATABRICKS = "databricks"
    DUCKDB = "duckdb"
    TRINO = "trino"


@dataclass
class DbtProjectConfig:
    name: str = "ai_stack_transform"
    profile: str = "ai_stack_profile"
    models_dir: str = "models"
    seeds_dir: str = "seeds"
    tests_dir: str = "tests"
    snapshots_dir: str = "snapshots"
    analyses_dir: str = "analyses"
    macros_dir: str = "macros"
    target_path: str = "target"
    dbt_project_yml_version: int = 2


@dataclass
class SnowflakeConnectionConfig:
    account: str = ""
    user: str = ""
    password: str = ""
    role: str = ""
    warehouse: str = ""
    database: str = ""
    schema: str = "public"
    threads: int = 4
    authenticator: str = "snowflake"
    private_key_path: Optional[str] = None
    ocsp_fail_open: bool = True


@dataclass
class BigQueryConnectionConfig:
    project: str = ""
    dataset: str = ""
    location: str = "US"
    threads: int = 4
    keyfile_path: Optional[str] = None
    priority: str = "interactive"
    retries: int = 3


@dataclass
class PostgresConnectionConfig:
    host: str = "localhost"
    port: int = 5432
    user: str = ""
    password: str = ""
    database: str = ""
    schema: str = "public"
    threads: int = 4
    sslmode: str = "prefer"
    keepalives_idle: int = 0
    connect_timeout: int = 10


@dataclass
class DbtProfileConfig:
    name: str = "ai_stack_profile"
    target: str = "dev"
    adapter: DbtAdapterType = DbtAdapterType.SNOWFLAKE
    snowflake: Optional[SnowflakeConnectionConfig] = None
    bigquery: Optional[BigQueryConnectionConfig] = None
    postgres: Optional[PostgresConnectionConfig] = None
    outputs_dir: str = "profiles"
    custom_settings: Dict[str, Any] = field(default_factory=dict)


class DbtTransformer:
    def __init__(self, project_config: Optional[DbtProjectConfig] = None, profile_config: Optional[DbtProfileConfig] = None):
        self.project = project_config or DbtProjectConfig()
        self.profile = profile_config or DbtProfileConfig()
        self._jinja_env: Any = None
        self._runner: Any = None

    @property
    def project_dir(self) -> Path:
        return Path(self.project.name)

    @property
    def profiles_dir(self) -> Path:
        return Path(self.profile.outputs_dir)

    @property
    def jinja_env(self) -> Any:
        if self._jinja_env is None and _jinja_available:
            self._jinja_env = Environment(loader=FileSystemLoader(str(self.project_dir / self.project.models_dir)))
        return self._jinja_env

    @property
    def runner(self) -> Any:
        if self._runner is None and _dbt_core_available:
            self._runner = dbtRunner()
        return self._runner

    def _execute_dbt(self, *args: str, **kwargs: Any) -> Dict[str, Any]:
        if not _dbt_core_available:
            return self._execute_dbt_cli(*args, **kwargs)
        return self._execute_dbt_core(*args, **kwargs)

    def _execute_dbt_core(self, *args: str, **kwargs: Any) -> Dict[str, Any]:
        if not self.runner:
            raise RuntimeError("dbt-core not installed. Run: pip install dbt-core")
        cli_args = [str(a) for a in args]
        if kwargs.get("project_dir"):
            cli_args.extend(["--project-dir", str(kwargs["project_dir"])])
        else:
            cli_args.extend(["--project-dir", str(self.project_dir)])
        if kwargs.get("profiles_dir"):
            cli_args.extend(["--profiles-dir", str(kwargs["profiles_dir"])])
        else:
            cli_args.extend(["--profiles-dir", str(self.profiles_dir)])
        try:
            result: dbtRunnerResult = self.runner.invoke(cli_args)
            return {
                "success": result.success,
                "exception": str(result.exception) if result.exception else None,
                "result": result.result,
            }
        except Exception as e:
            logger.error(f"dbt command failed: {e}")
            return {"success": False, "exception": str(e), "result": None}

    def _execute_dbt_cli(self, *args: str, **kwargs: Any) -> Dict[str, Any]:
        cmd = ["dbt"] + [str(a) for a in args]
        env = {}
        project_dir = kwargs.get("project_dir") or str(self.project_dir)
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=project_dir,
            env=env,
        )
        return {
            "success": proc.returncode == 0,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "returncode": proc.returncode,
        }

    def _generate_profiles_yml(self) -> Dict[str, Any]:
        profile = {
            self.profile.name: {
                "target": self.profile.target,
                "outputs": {},
            }
        }
        if self.profile.adapter == DbtAdapterType.SNOWFLAKE and self.profile.snowflake:
            cfg = self.profile.snowflake
            output = {
                "type": "snowflake",
                "account": cfg.account,
                "user": cfg.user,
                "password": cfg.password,
                "role": cfg.role,
                "warehouse": cfg.warehouse,
                "database": cfg.database,
                "schema": cfg.schema,
                "threads": cfg.threads,
                "authenticator": cfg.authenticator,
                "ocsp_fail_open": cfg.ocsp_fail_open,
            }
            if cfg.private_key_path:
                output["private_key_path"] = cfg.private_key_path
            profile[self.profile.name]["outputs"][self.profile.target] = output
        elif self.profile.adapter == DbtAdapterType.BIGQUERY and self.profile.bigquery:
            cfg = self.profile.bigquery
            output = {
                "type": "bigquery",
                "project": cfg.project,
                "dataset": cfg.dataset,
                "location": cfg.location,
                "threads": cfg.threads,
                "priority": cfg.priority,
                "retries": cfg.retries,
            }
            if cfg.keyfile_path:
                output["keyfile"] = cfg.keyfile_path
            else:
                output["method"] = "oauth"
            profile[self.profile.name]["outputs"][self.profile.target] = output
        elif self.profile.adapter == DbtAdapterType.POSTGRES and self.profile.postgres:
            cfg = self.profile.postgres
            profile[self.profile.name]["outputs"][self.profile.target] = {
                "type": "postgres",
                "host": cfg.host,
                "port": cfg.port,
                "user": cfg.user,
                "password": cfg.password,
                "database": cfg.database,
                "schema": cfg.schema,
                "threads": cfg.threads,
                "sslmode": cfg.sslmode,
                "keepalives_idle": cfg.keepalives_idle,
                "connect_timeout": cfg.connect_timeout,
            }
        if self.profile.custom_settings:
            output = profile[self.profile.name]["outputs"].get(self.profile.target, {})
            output.update(self.profile.custom_settings)
        return profile

    def init_project(self, overwrite: bool = False) -> Dict[str, Any]:
        if self.project_dir.exists() and not overwrite:
            logger.info(f"dbt project already exists at {self.project_dir}")
            return {"success": True, "message": "Project already exists"}
        return self._execute_dbt("init", self.project.name, project_dir=str(self.project_dir.parent))

    def write_project_yml(self):
        config = {
            "name": self.project.name,
            "version": "1.0.0",
            "config-version": self.project.dbt_project_yml_version,
            "profile": self.project.profile,
            "model-paths": [self.project.models_dir],
            "seed-paths": [self.project.seeds_dir],
            "test-paths": [self.project.tests_dir],
            "snapshot-paths": [self.project.snapshots_dir],
            "analysis-paths": [self.project.analyses_dir],
            "macro-paths": [self.project.macros_dir],
            "target-path": self.project.target_path,
            "models": {
                self.project.name: {
                    "materialized": "view",
                    "example": {"materialized": "table"},
                }
            },
            "seeds": {},
            "snapshots": {},
        }
        file_path = self.project_dir / "dbt_project.yml"
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(json.dumps(config, indent=2))
        logger.info(f"dbt_project.yml written to {file_path}")

    def write_profiles_yml(self):
        profile = self._generate_profiles_yml()
        file_path = self.profiles_dir / "profiles.yml"
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(json.dumps(profile, indent=2))
        logger.info(f"profiles.yml written to {file_path}")

    def run(self, models: Optional[List[str]] = None, select: Optional[str] = None, full_refresh: bool = False, vars: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        args = ["run"]
        if select:
            args.extend(["--select", select])
        if models:
            for m in models:
                args.extend(["--model", m])
        if full_refresh:
            args.append("--full-refresh")
        if vars:
            args.extend(["--vars", json.dumps(vars)])
        return self._execute_dbt(*args)

    def test(self, select: Optional[str] = None, data: bool = True, schema: bool = True) -> Dict[str, Any]:
        args = ["test"]
        if select:
            args.extend(["--select", select])
        if not data:
            args.append("--no-data-test")
        if not schema:
            args.append("--no-schema-test")
        return self._execute_dbt(*args)

    def build(self, select: Optional[str] = None, full_refresh: bool = False, vars: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        args = ["build"]
        if select:
            args.extend(["--select", select])
        if full_refresh:
            args.append("--full-refresh")
        if vars:
            args.extend(["--vars", json.dumps(vars)])
        return self._execute_dbt(*args)

    def seed(self, select: Optional[str] = None, full_refresh: bool = False) -> Dict[str, Any]:
        args = ["seed"]
        if select:
            args.extend(["--select", select])
        if full_refresh:
            args.append("--full-refresh")
        return self._execute_dbt(*args)

    def snapshot(self, select: Optional[str] = None) -> Dict[str, Any]:
        args = ["snapshot"]
        if select:
            args.extend(["--select", select])
        return self._execute_dbt(*args)

    def source_freshness(self, select: Optional[str] = None) -> Dict[str, Any]:
        args = ["source", "freshness"]
        if select:
            args.extend(["--select", select])
        return self._execute_dbt(*args)

    def generate_docs(self, compile_project: bool = True) -> Dict[str, Any]:
        args = ["docs", "generate"]
        if not compile_project:
            args.append("--no-compile")
        return self._execute_dbt(*args)

    def serve_docs(self, port: int = 8080, host: str = "localhost"):
        self._execute_dbt("docs", "serve", "--port", str(port), "--host", host)

    def compile(self, select: Optional[str] = None) -> Dict[str, Any]:
        args = ["compile"]
        if select:
            args.extend(["--select", select])
        return self._execute_dbt(*args)

    def deps(self):
        return self._execute_dbt("deps")

    def debug(self):
        return self._execute_dbt("debug")

    def run_operation(self, macro: str, args: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        cmd = ["run-operation", macro]
        if args:
            cmd.extend(["--args", json.dumps(args)])
        return self._execute_dbt(*cmd)

    def ls(self, select: Optional[str] = None, resource_types: Optional[List[str]] = None, output: str = "json") -> List[str]:
        args = ["ls", "--output", output]
        if select:
            args.extend(["--select", select])
        if resource_types:
            for rt in resource_types:
                args.extend(["--resource-type", rt])
        result = self._execute_dbt(*args)
        if isinstance(result, dict) and not result.get("success"):
            logger.error(f"dbt ls failed: {result}")
            return []
        if isinstance(result, dict) and result.get("stdout"):
            return [line.strip() for line in result["stdout"].strip().split("\n") if line.strip()]
        return []

    def parse_artifacts(self, artifact_name: str = "manifest.json") -> Optional[Dict[str, Any]]:
        artifact_path = self.project_dir / self.project.target_path / artifact_name
        if not artifact_path.exists():
            logger.warning(f"Artifact not found: {artifact_path}")
            return None
        with open(artifact_path) as f:
            return json.load(f)

    def get_manifest(self) -> Optional[Dict[str, Any]]:
        return self.parse_artifacts("manifest.json")

    def get_run_results(self) -> Optional[Dict[str, Any]]:
        return self.parse_artifacts("run_results.json")

    def get_catalog(self) -> Optional[Dict[str, Any]]:
        return self.parse_artifacts("catalog.json")

    def get_sources(self) -> Optional[Dict[str, Any]]:
        return self.parse_artifacts("sources.json")

    def list_models_from_manifest(self) -> List[Dict[str, Any]]:
        manifest = self.get_manifest()
        if not manifest or "nodes" not in manifest:
            return []
        models = []
        for node_id, node in manifest["nodes"].items():
            if node.get("resource_type") == "model":
                models.append({
                    "name": node.get("name"),
                    "database": node.get("database"),
                    "schema": node.get("schema"),
                    "alias": node.get("alias"),
                    "materialized": (node.get("config") or {}).get("materialized"),
                    "description": node.get("description"),
                    "depends_on": node.get("depends_on", {}).get("nodes", []),
                    "tags": node.get("tags", []),
                })
        return models

    def list_sources_from_manifest(self) -> List[Dict[str, Any]]:
        manifest = self.get_manifest()
        if not manifest or "sources" not in manifest:
            return []
        sources = []
        for src_id, src in manifest["sources"].items():
            sources.append({
                "name": src.get("name"),
                "source_name": src.get("source_name"),
                "database": src.get("database"),
                "schema": src.get("schema"),
                "identifier": src.get("identifier"),
                "loaded_at_field": src.get("loaded_at_field"),
                "freshness": (src.get("freshness") or {}),
            })
        return sources

    def list_exposures_from_manifest(self) -> List[Dict[str, Any]]:
        manifest = self.get_manifest()
        if not manifest or "exposures" not in manifest:
            return []
        return list(manifest["exposures"].values())

    def render_jinja_template(self, template_str: str, context: Dict[str, Any]) -> str:
        if not _jinja_available:
            raise RuntimeError("jinja2 not installed. Run: pip install jinja2")
        template = Environment().from_string(template_str)
        return template.render(**context)

    def load_jinja_template(self, template_name: str, context: Dict[str, Any]) -> str:
        if not self.jinja_env:
            raise RuntimeError("jinja2 not available or models dir not found")
        template = self.jinja_env.get_template(template_name)
        return template.render(**context)

    def create_model_sql(self, model_name: str, sql_content: str, subdirectory: Optional[str] = None):
        model_dir = self.project_dir / self.project.models_dir
        if subdirectory:
            model_dir = model_dir / subdirectory
        model_dir.mkdir(parents=True, exist_ok=True)
        file_path = model_dir / f"{model_name}.sql"
        file_path.write_text(sql_content)
        logger.info(f"Model created: {file_path}")

    def create_source_yml(self, source_name: str, schema: str, tables: List[Dict[str, Any]], database: Optional[str] = None):
        source_def = {
            "version": 2,
            "sources": [
                {
                    "name": source_name,
                    "database": database or "",
                    "schema": schema,
                    "tables": [
                        {"name": t.get("name"), "description": t.get("description", ""),
                         "loaded_at_field": t.get("loaded_at_field"),
                         "freshness": t.get("freshness", {"warn_after": {"count": 24, "period": "hour"}})}
                        for t in tables
                    ],
                }
            ],
        }
        file_path = self.project_dir / self.project.models_dir / f"source__{source_name}.yml"
        file_path.write_text(self.render_jinja_template(json.dumps(source_def, indent=2), {}))
        logger.info(f"Source YML created: {file_path}")

    async def async_run(self, select: Optional[str] = None) -> Dict[str, Any]:
        return await asyncio.to_thread(self.run, select=select)

    async def async_test(self, select: Optional[str] = None) -> Dict[str, Any]:
        return await asyncio.to_thread(self.test, select=select)

    async def async_build(self, select: Optional[str] = None) -> Dict[str, Any]:
        return await asyncio.to_thread(self.build, select=select)

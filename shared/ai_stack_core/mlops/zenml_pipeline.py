from __future__ import annotations

import inspect
import logging
import os
from dataclasses import dataclass, field
from datetime import datetime
from functools import wraps
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Type, Union

logger = logging.getLogger(__name__)

try:
    import zenml
    from zenml import pipeline, step, get_step_context, get_pipeline_context
    from zenml.config import DockerSettings, ResourceSettings
    from zenml.integrations import (
        mlflow as zenml_mlflow,
        pytorch,
        tensorflow,
        sklearn,
        xgboost,
    )
    from zenml.client import Client
    from zenml.repository import Repository
    from zenml.stack import Stack, StackComponent
    from zenml.materializers.base_materializer import BaseMaterializer
    from zenml.artifacts.artifact_config import ArtifactConfig
    from zenml.model_deployers import BaseModelDeployer
    from zenml.services import BaseService
    from zenml.enums import ExecutionStatus
    _ZENML_AVAILABLE = True
except ImportError:
    _ZENML_AVAILABLE = False
    zenml = None
    Client = None
    Repository = None
    Stack = None
    BaseMaterializer = None


@dataclass
class ZenMLStackConfig:
    name: str = "default"
    orchestrator: str = "local"
    artifact_store: str = "local"
    container_registry: Optional[str] = None
    model_deployer: Optional[str] = None
    experiment_tracker: Optional[str] = None
    step_operator: Optional[str] = None
    image_builder: Optional[str] = None
    secrets_manager: Optional[str] = None
    alert: Optional[str] = None
    annotations: Dict[str, str] = field(default_factory=dict)


def zenml_step(
    name: Optional[str] = None,
    enable_cache: bool = True,
    experiment_tracker: Optional[str] = None,
    output_materializers: Optional[Dict[str, Any]] = None,
    settings: Optional[Dict[str, Any]] = None,
    step_operator: Optional[str] = None,
) -> Callable:
    if not _ZENML_AVAILABLE:
        logger.warning("ZenML not installed — using dummy decorator")
        return lambda func: func

    decorator_kwargs = {}
    if name:
        decorator_kwargs["name"] = name
    decorator_kwargs["enable_cache"] = enable_cache
    if experiment_tracker:
        decorator_kwargs["experiment_tracker"] = experiment_tracker
    if output_materializers:
        decorator_kwargs["output_materializers"] = output_materializers
    if settings:
        decorator_kwargs["settings"] = settings
    if step_operator:
        decorator_kwargs["step_operator"] = step_operator

    return step(**decorator_kwargs)


class ZenMLPipeline:
    def __init__(self, stack_config: Optional[ZenMLStackConfig] = None):
        if not _ZENML_AVAILABLE:
            raise ImportError("ZenML is not installed. Install with: pip install zenml")

        self.stack_config = stack_config or ZenMLStackConfig()
        self._client: Optional[Client] = None
        self._stack: Optional[Stack] = None

    @property
    def client(self) -> Client:
        if self._client is None:
            self._client = Client()
        return self._client

    # -- Stack configuration ---------------------------------------------------

    def register_stack(self, config: Optional[ZenMLStackConfig] = None) -> bool:
        cfg = config or self.stack_config
        try:
            existing = self.client.get_stack(cfg.name)
            if existing:
                logger.info(f"Stack '{cfg.name}' already exists")
                return True
        except KeyError:
            pass

        components = {}
        if cfg.orchestrator:
            components["orchestrator"] = cfg.orchestrator
        if cfg.artifact_store:
            components["artifact_store"] = cfg.artifact_store
        if cfg.container_registry:
            components["container_registry"] = cfg.container_registry
        if cfg.model_deployer:
            components["model_deployer"] = cfg.model_deployer
        if cfg.experiment_tracker:
            components["experiment_tracker"] = cfg.experiment_tracker
        if cfg.step_operator:
            components["step_operator"] = cfg.step_operator
        if cfg.image_builder:
            components["image_builder"] = cfg.image_builder
        if cfg.secrets_manager:
            components["secrets_manager"] = cfg.secrets_manager
        if cfg.alert:
            components["alert"] = cfg.alert

        try:
            self.client.create_stack(name=cfg.name, components=components)
            logger.info(f"Stack '{cfg.name}' registered")
            return True
        except Exception as e:
            logger.error(f"Failed to register stack '{cfg.name}': {e}")
            return False

    def set_active_stack(self, name: str) -> bool:
        try:
            self.client.set_active_stack(name)
            logger.info(f"Active stack set to '{name}'")
            return True
        except Exception as e:
            logger.error(f"Failed to set active stack '{name}': {e}")
            return False

    def get_stack(self, name: Optional[str] = None) -> Optional[Dict[str, Any]]:
        try:
            stack = self.client.get_stack(name) if name else self.client.active_stack
            return {
                "name": stack.name,
                "components": {
                    k: [c.to_dict() for c in v]
                    for k, v in stack.components.items()
                },
            }
        except Exception as e:
            logger.error(f"Failed to get stack: {e}")
            return None

    def list_stacks(self) -> List[Dict[str, Any]]:
        try:
            stacks = self.client.list_stacks()
            return [
                {
                    "name": s.name,
                    "components": list(s.components.keys()),
                    "is_active": s.name == self.client.active_stack.name,
                }
                for s in stacks
            ]
        except Exception as e:
            logger.error(f"Failed to list stacks: {e}")
            return []

    # -- Pipeline definition ---------------------------------------------------

    def define_pipeline(
        self,
        name: str,
        enable_cache: bool = True,
        settings: Optional[Dict[str, Any]] = None,
        enable_artifact_metadata: bool = True,
    ) -> Callable:
        decorator_kwargs = {
            "name": name,
            "enable_cache": enable_cache,
        }
        if settings:
            decorator_kwargs["settings"] = settings

        return pipeline(**decorator_kwargs)

    def run_pipeline(self, pipeline_instance: Any, **run_kwargs) -> Optional[Any]:
        try:
            return pipeline_instance.run(**run_kwargs)
        except Exception as e:
            logger.error(f"Pipeline run failed: {e}")
            return None

    def get_pipeline(self, name_id_or_obj: Union[str, int, Any]) -> Optional[Dict[str, Any]]:
        try:
            if isinstance(name_id_or_obj, (str, int)):
                pipeline_obj = self.client.get_pipeline(name_id_or_obj)
            else:
                pipeline_obj = name_id_or_obj
            return self._pipeline_to_dict(pipeline_obj)
        except Exception as e:
            logger.error(f"Failed to get pipeline: {e}")
            return None

    def list_pipelines(self) -> List[Dict[str, Any]]:
        try:
            pipelines = self.client.list_pipelines()
            return [self._pipeline_to_dict(p) for p in pipelines]
        except Exception as e:
            logger.error(f"Failed to list pipelines: {e}")
            return []

    def _pipeline_to_dict(self, pipeline_obj: Any) -> Dict[str, Any]:
        return {
            "id": getattr(pipeline_obj, "id", None),
            "name": getattr(pipeline_obj, "name", None),
            "runs": [
                {
                    "id": run.id,
                    "status": run.status.value if hasattr(run.status, "value") else str(run.status),
                    "start_time": run.start_time.isoformat() if run.start_time else None,
                    "end_time": run.end_time.isoformat() if run.end_time else None,
                }
                for run in getattr(pipeline_obj, "runs", []) or []
            ],
        }

    # -- Run management --------------------------------------------------------

    def list_runs(
        self,
        pipeline_name: Optional[str] = None,
        status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        try:
            filters = {}
            if pipeline_name:
                filters["pipeline_name"] = pipeline_name
            if status:
                filters["status"] = status
            runs = self.client.list_pipeline_runs(**filters)
            return [
                {
                    "id": r.id,
                    "name": r.name,
                    "pipeline_name": r.pipeline.name if r.pipeline else None,
                    "status": r.status.value if hasattr(r.status, "value") else str(r.status),
                    "start_time": r.start_time.isoformat() if r.start_time else None,
                    "end_time": r.end_time.isoformat() if r.end_time else None,
                }
                for r in runs
            ]
        except Exception as e:
            logger.error(f"Failed to list runs: {e}")
            return []

    def get_run(self, run_id: Union[str, int]) -> Optional[Dict[str, Any]]:
        try:
            run = self.client.get_pipeline_run(run_id)
            return {
                "id": run.id,
                "name": run.name,
                "status": run.status.value if hasattr(run.status, "value") else str(run.status),
                "start_time": run.start_time.isoformat() if run.start_time else None,
                "end_time": run.end_time.isoformat() if run.end_time else None,
                "steps": {
                    name: {
                        "status": step.status.value if hasattr(step.status, "value") else str(step.status),
                        "start_time": step.start_time.isoformat() if step.start_time else None,
                        "end_time": step.end_time.isoformat() if step.end_time else None,
                        "inputs": list(step.inputs.keys()) if step.inputs else [],
                        "outputs": list(step.outputs.keys()) if step.outputs else [],
                    }
                    for name, step in run.steps.items()
                } if run.steps else {},
            }
        except Exception as e:
            logger.error(f"Failed to get run {run_id}: {e}")
            return None

    # -- Artifact tracking -----------------------------------------------------

    def get_artifact(self, artifact_id: Union[str, int]) -> Optional[Dict[str, Any]]:
        try:
            artifact = self.client.get_artifact(artifact_id)
            return {
                "id": artifact.id,
                "name": artifact.name,
                "type": artifact.type,
                "uri": artifact.uri,
                "materializer": artifact.materializer,
                "data_type": str(artifact.data_type),
                "created": artifact.created.isoformat() if artifact.created else None,
            }
        except Exception as e:
            logger.error(f"Failed to get artifact {artifact_id}: {e}")
            return None

    def list_artifacts(self, pipeline_name: Optional[str] = None) -> List[Dict[str, Any]]:
        try:
            artifacts = self.client.list_artifacts()
            return [
                {
                    "id": a.id,
                    "name": a.name,
                    "type": a.type,
                    "uri": a.uri,
                }
                for a in artifacts
            ]
        except Exception as e:
            logger.error(f"Failed to list artifacts: {e}")
            return []

    # -- Materializer support --------------------------------------------------

    def register_materializer(
        self,
        materializer_class: Type[Any],
        data_types: Optional[List[Type]] = None,
    ) -> bool:
        try:
            from zenml.materializers import MaterializerRegistry
            registry = MaterializerRegistry
            for data_type in data_types or []:
                registry.register_materializer(
                    data_type=data_type,
                    materializer_class=materializer_class,
                )
            logger.info(f"Materializer {materializer_class.__name__} registered")
            return True
        except Exception as e:
            logger.error(f"Failed to register materializer: {e}")
            return False

    # -- Model deployer integration --------------------------------------------

    def deploy_model(
        self,
        model: Any,
        deployer_name: Optional[str] = None,
        **deploy_kwargs,
    ) -> Optional[Dict[str, Any]]:
        try:
            from zenml.model_deployers import BaseModelDeployer
            deployer = self.client.active_stack.model_deployer
            if not deployer:
                logger.error("No model deployer in active stack")
                return None

            service = deployer.deploy_model(model=model, **deploy_kwargs)
            return {
                "service_id": service.id if hasattr(service, "id") else None,
                "status": service.status.value if hasattr(service, "status") else str(service),
                "prediction_url": service.prediction_url if hasattr(service, "prediction_url") else None,
            }
        except Exception as e:
            logger.error(f"Model deployment failed: {e}")
            return None

    def get_deployed_models(self) -> List[Dict[str, Any]]:
        try:
            deployer = self.client.active_stack.model_deployer
            if not deployer:
                return []
            services = deployer.list_services()
            return [
                {
                    "id": s.id,
                    "name": s.name,
                    "status": s.status.value if hasattr(s.status, "value") else str(s.status),
                    "prediction_url": s.prediction_url if hasattr(s.prediction_url, "prediction_url") else None,
                }
                for s in services
            ]
        except Exception as e:
            logger.error(f"Failed to list deployed models: {e}")
            return []

    # -- Integration helpers ---------------------------------------------------

    def configure_mlflow_integration(self, tracking_uri: Optional[str] = None) -> bool:
        try:
            from zenml.integrations.mlflow import MlflowExperimentTracker
            from zenml.integrations.mlflow.flavors.mlflow_experiment_tracker_flavor import (
                MlflowExperimentTrackerConfig,
            )
            return True
        except Exception as e:
            logger.error(f"MLflow integration config failed: {e}")
            return False

    def __repr__(self) -> str:
        return f"ZenMLPipeline(stack='{self.stack_config.name}')"

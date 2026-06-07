from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class MLflowConfig:
    tracking_uri: str = ""
    experiment_name: str = "ai-stack"
    artifact_location: Optional[str] = None


class MLflowRegistry:
    def __init__(self, config: Optional[MLflowConfig] = None, **kwargs: Any):
        self.config = config or MLflowConfig()
        for k, v in kwargs.items():
            if hasattr(self.config, k):
                setattr(self.config, k, v)
        self._client = None
        self._active_run = None

    def _import(self):
        try:
            import mlflow
            from mlflow.tracking import MlflowClient
            import mlflow.pyfunc
            import mlflow.pytorch
            import mlflow.transformers
            return mlflow, MlflowClient, mlflow.pyfunc, mlflow.pytorch, mlflow.transformers
        except ImportError as e:
            raise ImportError("mlflow not installed") from e

    def setup(self, tracking_uri: Optional[str] = None) -> None:
        mlflow, MlflowClient, _, _, _ = self._import()
        uri = tracking_uri or self.config.tracking_uri
        if uri:
            mlflow.set_tracking_uri(uri)
        mlflow.set_experiment(self.config.experiment_name)
        self._client = MlflowClient()

    @property
    def client(self):
        if self._client is None:
            self.setup()
        return self._client

    def start_run(self, run_name: Optional[str] = None, nested: bool = False,
                  tags: Optional[Dict[str, Any]] = None) -> Any:
        mlflow, _, _, _, _ = self._import()
        self._active_run = mlflow.start_run(run_name=run_name, nested=nested, tags=tags)
        return self._active_run

    def end_run(self, status: str = "FINISHED") -> None:
        mlflow, _, _, _, _ = self._import()
        mlflow.end_run(status=status)
        self._active_run = None

    def log_params(self, params: Dict[str, Any]) -> None:
        mlflow, _, _, _, _ = self._import()
        mlflow.log_params(params)

    def log_metrics(self, metrics: Dict[str, float], step: Optional[int] = None) -> None:
        mlflow, _, _, _, _ = self._import()
        mlflow.log_metrics(metrics, step=step)

    def log_artifact(self, local_path: str, artifact_path: Optional[str] = None) -> None:
        mlflow, _, _, _, _ = self._import()
        mlflow.log_artifact(local_path, artifact_path=artifact_path)

    def log_model(self, model: Any, artifact_path: str = "model",
                  model_format: str = "pytorch",
                  registered_model_name: Optional[str] = None, **kwargs: Any) -> str:
        mlflow, _, pyfunc, pytorch, transformers = self._import()
        if model_format == "pytorch":
            mlflow.pytorch.log_model(model, artifact_path=artifact_path,
                                     registered_model_name=registered_model_name, **kwargs)
        elif model_format == "transformers":
            mlflow.transformers.log_model(model, artifact_path=artifact_path,
                                          registered_model_name=registered_model_name, **kwargs)
        elif model_format == "sklearn":
            mlflow.sklearn.log_model(model, artifact_path=artifact_path,
                                     registered_model_name=registered_model_name, **kwargs)
        else:
            mlflow.pyfunc.log_model(artifact_path=artifact_path, python_model=model,
                                    registered_model_name=registered_model_name, **kwargs)
        logger.info("Model logged: %s (%s)", artifact_path, model_format)
        return artifact_path

    def register_model(self, model_uri: str, name: str) -> Any:
        mlflow, _, _, _, _ = self._import()
        result = mlflow.register_model(model_uri=model_uri, name=name)
        logger.info("Model registered: %s (v%s)", name, result.version)
        return result

    def transition_stage(self, name: str, version: str, stage: str) -> None:
        self.client.transition_model_version_stage(name=name, version=version, stage=stage)

    def list_models(self) -> List[Dict[str, Any]]:
        models = self.client.search_registered_models()
        return [{"name": m.name, "versions": [
            {"version": v.version, "stage": v.current_stage, "run_id": v.run_id}
            for v in m.latest_versions]} for m in models]

    def get_version(self, name: str, version: str) -> Dict[str, Any]:
        mv = self.client.get_model_version(name=name, version=version)
        return {"name": mv.name, "version": mv.version, "stage": mv.current_stage,
                "run_id": mv.run_id, "status": mv.status, "tags": mv.tags}

    def search_versions(self, filter_string: Optional[str] = None, max_results: int = 100) -> List[Dict[str, Any]]:
        vs = self.client.search_model_versions(filter_string=filter_string, max_results=max_results)
        return [{"name": v.name, "version": v.version, "stage": v.current_stage} for v in vs]

    def get_run(self, run_id: str) -> Dict[str, Any]:
        run = self.client.get_run(run_id)
        return {"run_id": run.info.run_id, "experiment_id": run.info.experiment_id,
                "status": run.info.status, "params": run.data.params,
                "metrics": dict(run.data.metrics or {})}

    def set_tag(self, key: str, value: str) -> None:
        mlflow, _, _, _, _ = self._import()
        mlflow.set_tag(key, value)

    def get_experiment(self, name: Optional[str] = None) -> Dict[str, Any]:
        exp = self.client.get_experiment_by_name(name or self.config.experiment_name)
        if exp:
            return {"experiment_id": exp.experiment_id, "name": exp.name,
                    "artifact_location": exp.artifact_location}
        return {"error": "Experiment not found"}

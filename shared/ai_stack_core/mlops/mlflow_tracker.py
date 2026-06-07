from __future__ import annotations

import asyncio
import inspect
import logging
import os
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Union

logger = logging.getLogger(__name__)

try:
    import mlflow
    from mlflow import log_metric, log_param, log_params, log_metrics, set_tag, set_tags
    from mlflow.tracking import MlflowClient
    from mlflow.entities import Experiment, Run
    from mlflow.exceptions import MlflowException
    _MLFLOW_AVAILABLE = True
except ImportError:
    _MLFLOW_AVAILABLE = False
    mlflow = None
    MlflowClient = None
    Experiment = None
    Run = None
    MlflowException = Exception


try:
    import pandas as pd
    _PANDAS_AVAILABLE = True
except ImportError:
    _PANDAS_AVAILABLE = False


@dataclass
class ExperimentContext:
    experiment_name: str = "default"
    tracking_uri: Optional[str] = None
    artifact_location: Optional[str] = None
    tags: Dict[str, str] = field(default_factory=dict)
    nested: bool = False


class MLflowTracker:
    def __init__(
        self,
        tracking_uri: Optional[str] = None,
        experiment_name: str = "default",
        artifact_location: Optional[str] = None,
        registry_uri: Optional[str] = None,
    ):
        if not _MLFLOW_AVAILABLE:
            raise ImportError("MLflow is not installed. Install with: pip install mlflow")

        self.tracking_uri = tracking_uri or os.getenv("MLFLOW_TRACKING_URI", "./mlruns")
        self.registry_uri = registry_uri or os.getenv("MLFLOW_REGISTRY_URI", self.tracking_uri)
        self.experiment_name = experiment_name
        self._client: Optional[MlflowClient] = None
        self._active_run: Any = None

        mlflow.set_tracking_uri(self.tracking_uri)
        if registry_uri:
            mlflow.set_registry_uri(registry_uri)

    @property
    def client(self) -> MlflowClient:
        if self._client is None:
            self._client = MlflowClient(self.tracking_uri, self.registry_uri)
        return self._client

    # -- Experiment management -------------------------------------------------

    def get_or_create_experiment(self, name: str, artifact_location: Optional[str] = None) -> str:
        try:
            experiment = self.client.get_experiment_by_name(name)
            if experiment:
                logger.info(f"Using existing experiment '{name}' (id={experiment.experiment_id})")
                return experiment.experiment_id
        except MlflowException:
            pass

        exp_id = self.client.create_experiment(
            name=name,
            artifact_location=artifact_location or mlflow.get_artifact_uri(),
        )
        logger.info(f"Created experiment '{name}' (id={exp_id})")
        return exp_id

    def set_experiment(self, experiment: Union[str, ExperimentContext]) -> None:
        if isinstance(experiment, ExperimentContext):
            mlflow.set_experiment(
                experiment_name=experiment.experiment_name,
            )
            if experiment.tags:
                set_tags(experiment.tags)
        else:
            mlflow.set_experiment(experiment_name=experiment)

    def list_experiments(self) -> List[Dict[str, Any]]:
        experiments = self.client.search_experiments()
        return [
            {
                "experiment_id": e.experiment_id,
                "name": e.name,
                "artifact_location": e.artifact_location,
                "lifecycle_stage": e.lifecycle_stage,
                "tags": e.tags,
            }
            for e in experiments
        ]

    # -- Run management --------------------------------------------------------

    @contextmanager
    def start_run(
        self,
        run_name: Optional[str] = None,
        experiment_name: Optional[str] = None,
        tags: Optional[Dict[str, str]] = None,
        nested: bool = False,
    ):
        exp = experiment_name or self.experiment_name
        self.set_experiment(exp)

        with mlflow.start_run(run_name=run_name, nested=nested) as run:
            if tags:
                set_tags(tags)
            try:
                yield run
            finally:
                self._active_run = None

    def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        try:
            run = self.client.get_run(run_id)
            return {
                "run_id": run.info.run_id,
                "experiment_id": run.info.experiment_id,
                "status": run.info.status,
                "start_time": run.info.start_time,
                "end_time": run.info.end_time,
                "params": run.data.params,
                "metrics": run.data.metrics,
                "tags": run.data.tags,
            }
        except MlflowException as e:
            logger.error(f"Failed to get run {run_id}: {e}")
            return None

    def search_runs(
        self,
        experiment_names: Optional[List[str]] = None,
        filter_string: str = "",
        order_by: List[str] = ["start_time DESC"],
        max_results: int = 100,
    ) -> List[Dict[str, Any]]:
        exp_names = experiment_names or [self.experiment_name]
        exp_ids = []
        for name in exp_names:
            exp = self.client.get_experiment_by_name(name)
            if exp:
                exp_ids.append(exp.experiment_id)

        if not exp_ids:
            return []

        runs = self.client.search_runs(
            experiment_ids=exp_ids,
            filter_string=filter_string,
            order_by=order_by,
            max_results=max_results,
        )
        return [
            {
                "run_id": r.info.run_id,
                "experiment_id": r.info.experiment_id,
                "status": r.info.status,
                "start_time": r.info.start_time,
                "params": r.data.params,
                "metrics": r.data.metrics,
                "tags": r.data.tags,
            }
            for r in runs
        ]

    # -- Logging ---------------------------------------------------------------

    def log_params(self, params: Dict[str, Any]) -> None:
        log_params(params)

    def log_param(self, key: str, value: Any) -> None:
        log_param(key, value)

    def log_metrics(self, metrics: Dict[str, float], step: Optional[int] = None) -> None:
        log_metrics(metrics, step=step)

    def log_metric(self, key: str, value: float, step: Optional[int] = None) -> None:
        log_metric(key, value, step=step)

    def log_dict(self, dictionary: Dict[str, Any], artifact_file: str) -> None:
        mlflow.log_dict(dictionary, artifact_file)

    def log_text(self, text: str, artifact_file: str) -> None:
        mlflow.log_text(text, artifact_file)

    def set_tags(self, tags: Dict[str, str]) -> None:
        set_tags(tags)

    def set_tag(self, key: str, value: str) -> None:
        set_tag(key, value)

    # -- Artifacts -------------------------------------------------------------

    def log_artifact(self, local_path: str, artifact_path: Optional[str] = None) -> None:
        mlflow.log_artifact(local_path, artifact_path)

    def log_artifacts(self, local_dir: str, artifact_path: Optional[str] = None) -> None:
        mlflow.log_artifacts(local_dir, artifact_path)

    def download_artifacts(self, run_id: str, path: str, dst_path: Optional[str] = None) -> str:
        return mlflow.artifacts.download_artifacts(
            run_id=run_id, artifact_path=path, dst_path=dst_path
        )

    def log_figure(self, figure, artifact_file: str) -> None:
        mlflow.log_figure(figure, artifact_file)

    def log_image(self, image, artifact_file: str) -> None:
        mlflow.log_image(image, artifact_file)

    def log_table(
        self,
        data: Union[Dict[str, Any], List[Dict[str, Any]], Any],
        artifact_file: str,
    ) -> None:
        if _PANDAS_AVAILABLE:
            if isinstance(data, dict):
                data = [data]
            df = pd.DataFrame(data)
            mlflow.log_table(df, artifact_file)
        else:
            logger.warning("pandas not available — cannot log table")

    # -- Model logging ---------------------------------------------------------

    def log_model(
        self,
        model: Any,
        artifact_path: str = "model",
        signature: Optional[Any] = None,
        input_example: Optional[Any] = None,
        registered_model_name: Optional[str] = None,
        conda_env: Optional[Union[str, Dict[str, Any]]] = None,
        code_paths: Optional[List[str]] = None,
        pip_requirements: Optional[Union[str, List[str]]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        mlflow.pyfunc.log_model(
            artifact_path=artifact_path,
            python_model=model,
            signature=signature,
            input_example=input_example,
            registered_model_name=registered_model_name,
            conda_env=conda_env,
            code_paths=code_paths,
            pip_requirements=pip_requirements,
            metadata=metadata,
        )

    def log_pytorch_model(
        self,
        model: Any,
        artifact_path: str = "pytorch_model",
        signature: Optional[Any] = None,
        input_example: Optional[Any] = None,
        registered_model_name: Optional[str] = None,
        pip_requirements: Optional[List[str]] = None,
    ) -> None:
        import torch
        mlflow.pytorch.log_model(
            pytorch_model=model,
            artifact_path=artifact_path,
            signature=signature,
            input_example=input_example,
            registered_model_name=registered_model_name,
            pip_requirements=pip_requirements,
        )

    def log_tensorflow_model(
        self,
        model: Any,
        artifact_path: str = "tf_model",
        signature: Optional[Any] = None,
        input_example: Optional[Any] = None,
        registered_model_name: Optional[str] = None,
        pip_requirements: Optional[List[str]] = None,
    ) -> None:
        mlflow.tensorflow.log_model(
            tf_model=model,
            artifact_path=artifact_path,
            signature=signature,
            input_example=input_example,
            registered_model_name=registered_model_name,
            pip_requirements=pip_requirements,
        )

    def log_sklearn_model(
        self,
        model: Any,
        artifact_path: str = "sklearn_model",
        signature: Optional[Any] = None,
        input_example: Optional[Any] = None,
        registered_model_name: Optional[str] = None,
        pip_requirements: Optional[List[str]] = None,
    ) -> None:
        mlflow.sklearn.log_model(
            sk_model=model,
            artifact_path=artifact_path,
            signature=signature,
            input_example=input_example,
            registered_model_name=registered_model_name,
            pip_requirements=pip_requirements,
        )

    # -- Model registry --------------------------------------------------------

    def register_model(
        self,
        model_uri: str,
        name: str,
        description: Optional[str] = None,
        tags: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        result = mlflow.register_model(model_uri=model_uri, name=name)
        version = result.version

        if description:
            self.client.update_registered_model(name=name, description=description)
        if tags:
            self.client.set_registered_model_tag(name=name, key=list(tags.keys())[0], value=list(tags.values())[0])

        logger.info(f"Registered model '{name}' version {version}")
        return {"name": name, "version": version, "status": result.status}

    def transition_model_stage(
        self,
        name: str,
        version: str,
        stage: str = "Production",
        archive_existing_versions: bool = True,
    ) -> None:
        self.client.transition_model_version_stage(
            name=name,
            version=version,
            stage=stage,
            archive_existing_versions=archive_existing_versions,
        )
        logger.info(f"Model '{name}' v{version} transitioned to '{stage}'")

    def list_registered_models(self) -> List[Dict[str, Any]]:
        models = self.client.search_registered_models()
        return [
            {
                "name": m.name,
                "creation_timestamp": m.creation_timestamp,
                "latest_versions": [
                    {"version": v.version, "stage": v.current_stage, "run_id": v.run_id}
                    for v in m.latest_versions
                ],
                "description": m.description,
                "tags": m.tags,
            }
            for m in models
        ]

    def get_model_version(self, name: str, version: str) -> Dict[str, Any]:
        mv = self.client.get_model_version(name=name, version=version)
        return {
            "name": mv.name,
            "version": mv.version,
            "stage": mv.current_stage,
            "run_id": mv.run_id,
            "status": mv.status,
            "description": mv.description,
        }

    # -- Autologging -----------------------------------------------------------

    def enable_autolog(
        self,
        framework: str = "all",
        log_input_examples: bool = False,
        log_model_signatures: bool = True,
        log_models: bool = True,
        exclusive: bool = True,
        disable_for_unsupported_versions: bool = True,
        silent: bool = False,
    ) -> None:
        framework_map = {
            "pytorch": lambda: mlflow.pytorch.autolog(
                log_every_n_epoch=1,
                log_models=log_models,
                exclusive=exclusive,
                disable_for_unsupported_versions=disable_for_unsupported_versions,
                silent=silent,
            ),
            "tensorflow": lambda: mlflow.tensorflow.autolog(
                log_models=log_models,
                log_input_examples=log_input_examples,
                log_model_signatures=log_model_signatures,
                exclusive=exclusive,
                silent=silent,
            ),
            "sklearn": lambda: mlflow.sklearn.autolog(
                log_models=log_models,
                log_input_examples=log_input_examples,
                log_model_signatures=log_model_signatures,
                exclusive=exclusive,
                silent=silent,
            ),
            "xgboost": lambda: mlflow.xgboost.autolog(
                log_models=log_models,
                log_input_examples=log_input_examples,
                log_model_signatures=log_model_signatures,
                exclusive=exclusive,
                silent=silent,
            ),
            "lightgbm": lambda: mlflow.lightgbm.autolog(
                log_models=log_models,
                log_input_examples=log_input_examples,
                log_model_signatures=log_model_signatures,
                exclusive=exclusive,
                silent=silent,
            ),
            "pyspark": lambda: mlflow.spark.autolog(
                log_models=log_models,
                exclusive=exclusive,
                silent=silent,
            ),
            "transformers": lambda: mlflow.transformers.autolog(
                log_models=log_models,
                exclusive=exclusive,
                silent=silent,
            ),
            "all": self._enable_all_autologs,
        }

        autolog_fn = framework_map.get(framework)
        if autolog_fn:
            autolog_fn()
            logger.info(f"MLflow autologging enabled for '{framework}'")
        else:
            logger.warning(f"Unknown framework '{framework}' — supported: {list(framework_map.keys())}")

    def _enable_all_autologs(self) -> None:
        _frameworks_to_try = ["sklearn", "pytorch", "tensorflow", "xgboost", "lightgbm", "transformers"]
        for fw in _frameworks_to_try:
            try:
                self.enable_autolog(framework=fw, silent=True)
            except Exception as e:
                logger.debug(f"Could not enable autolog for {fw}: {e}")

    # -- Async tracking --------------------------------------------------------

    async def async_log_metrics(self, metrics: Dict[str, float], step: Optional[int] = None) -> None:
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self.log_metrics, metrics, step)

    async def async_log_params(self, params: Dict[str, Any]) -> None:
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self.log_params, params)

    async def async_log_model(self, model: Any, artifact_path: str = "model") -> None:
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self.log_model, model, artifact_path)

    # -- MLflow Projects / Recipes --------------------------------------------

    def run_project(
        self,
        uri: str,
        entry_point: Optional[str] = None,
        parameters: Optional[Dict[str, Any]] = None,
        experiment_name: Optional[str] = None,
        backend: str = "local",
        backend_config: Optional[Dict[str, Any]] = None,
        env_manager: Optional[str] = None,
        storage_dir: Optional[str] = None,
        synchronous: bool = True,
    ) -> Any:
        return mlflow.projects.run(
            uri=uri,
            entry_point=entry_point,
            parameters=parameters,
            experiment_name=experiment_name or self.experiment_name,
            backend=backend,
            backend_config=backend_config,
            env_manager=env_manager,
            storage_dir=storage_dir,
            synchronous=synchronous,
        )

    def create_registered_model(self, name: str, description: Optional[str] = None) -> Dict[str, Any]:
        rm = self.client.create_registered_model(name=name)
        if description:
            self.client.update_registered_model(name=name, description=description)
        return {"name": rm.name, "creation_timestamp": rm.creation_timestamp}

    def delete_registered_model(self, name: str) -> None:
        self.client.delete_registered_model(name=name)

    # -- Utilities -------------------------------------------------------------

    def save_model(
        self,
        model: Any,
        path: str,
        signature: Optional[Any] = None,
        input_example: Optional[Any] = None,
        pip_requirements: Optional[List[str]] = None,
    ) -> None:
        mlflow.pyfunc.save_model(
            path=path,
            python_model=model,
            signature=signature,
            input_example=input_example,
            pip_requirements=pip_requirements,
        )

    def load_model(self, model_uri: str) -> Any:
        return mlflow.pyfunc.load_model(model_uri=model_uri)

    @contextmanager
    def _track_duration(self, metric_name: str = "execution_time_seconds"):
        start = time.time()
        try:
            yield
        finally:
            duration = time.time() - start
            self.log_metric(metric_name, duration)

    def __repr__(self) -> str:
        return f"MLflowTracker(tracking_uri='{self.tracking_uri}', experiment='{self.experiment_name}')"


# -- Convenience functions ----------------------------------------------------

def log_model_autolog(model: Any, framework: str = "auto") -> None:
    tracker = MLflowTracker()
    with tracker.start_run(run_name="autolog_run"):
        if framework in ("auto", "all"):
            tracker.enable_autolog("all")
        else:
            tracker.enable_autolog(framework)
        logger.info(f"Autologging enabled and running for {framework}")

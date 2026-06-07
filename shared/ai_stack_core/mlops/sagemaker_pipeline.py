from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union

logger = logging.getLogger(__name__)

try:
    import sagemaker
    from sagemaker import image_uris, model_uris, script_uris
    from sagemaker.estimator import Estimator
    from sagemaker.tuner import HyperparameterTuner as SageMakerTuner
    from sagemaker.pipeline import PipelineModel
    from sagemaker.model import Model
    from sagemaker.predictor import Predictor
    from sagemaker.session import Session
    from sagemaker.inputs import TrainingInput
    from sagemaker.sklearn import SKLearn
    from sagemaker.pytorch import PyTorch
    from sagemaker.tensorflow import TensorFlow
    from sagemaker.xgboost import XGBoost
    from sagemaker.workflow.pipeline import Pipeline as SMPipeline
    from sagemaker.workflow.steps import TrainingStep, ProcessingStep, CreateModelStep
    from sagemaker.workflow.parameters import (
        ParameterString, ParameterInteger, ParameterFloat,
    )
    from sagemaker.processing import ProcessingInput, ProcessingOutput, ScriptProcessor
    from sagemaker.debugger import DebuggerHookConfig, Rule, rule_configs
    _SAGEMAKER_AVAILABLE = True
except ImportError:
    _SAGEMAKER_AVAILABLE = False
    sagemaker = None
    Estimator = None
    SageMakerTuner = None
    Session = None


@dataclass
class SageMakerConfig:
    role_arn: Optional[str] = None
    region: Optional[str] = None
    bucket: Optional[str] = None
    instance_type: str = "ml.m5.large"
    instance_count: int = 1
    volume_size: int = 30
    max_run: int = 86400
    output_path: Optional[str] = None
    checkpoint_s3_uri: Optional[str] = None
    tags: Dict[str, str] = field(default_factory=dict)
    encrypt_inter_container_traffic: bool = True


@dataclass
class TuningConfig:
    strategy: str = "Bayesian"
    max_jobs: int = 20
    max_parallel_jobs: int = 3
    early_stopping_type: str = "Auto"
    objective_type: str = "Minimize"
    objective_metric_name: str = "validation:loss"
    hyperparameter_ranges: Dict[str, Dict[str, Any]] = field(default_factory=dict)


class SageMakerPipeline:
    def __init__(self, config: Optional[SageMakerConfig] = None):
        if not _SAGEMAKER_AVAILABLE:
            raise ImportError("SageMaker SDK is not installed. Install with: pip install sagemaker")

        self.config = config or SageMakerConfig()
        self._session: Optional[Session] = None
        self._role_arn = self.config.role_arn or os.getenv("SAGEMAKER_ROLE_ARN")

    @property
    def session(self) -> Session:
        if self._session is None:
            boto_session = None
            if self.config.region:
                import boto3
                boto_session = boto3.Session(region_name=self.config.region)
            self._session = Session(
                boto_session=boto_session,
                default_bucket=self.config.bucket,
            )
        return self._session

    @property
    def role_arn(self) -> str:
        if self._role_arn:
            return self._role_arn
        from sagemaker import get_execution_role
        self._role_arn = get_execution_role()
        return self._role_arn

    # -- Estimator setup -------------------------------------------------------

    def create_estimator(
        self,
        entry_point: str,
        source_dir: Optional[str] = None,
        framework: str = "pytorch",
        framework_version: Optional[str] = None,
        py_version: str = "py310",
        hyperparameters: Optional[Dict[str, Any]] = None,
        instance_type: Optional[str] = None,
        instance_count: Optional[int] = None,
        output_path: Optional[str] = None,
        use_spot_instances: bool = False,
        max_wait: Optional[int] = None,
        checkpoint_s3_uri: Optional[str] = None,
        debugger_hook_config: Optional[Any] = None,
        rules: Optional[List[Any]] = None,
        subnets: Optional[List[str]] = None,
        security_group_ids: Optional[List[str]] = None,
        tags: Optional[List[Dict[str, str]]] = None,
    ) -> Any:
        framework_cls = self._get_framework_class(framework)
        if framework_cls is None:
            raise ValueError(f"Unsupported framework: {framework}")

        instance_type = instance_type or self.config.instance_type
        instance_count = instance_count or self.config.instance_count

        kwargs = {
            "entry_point": entry_point,
            "source_dir": source_dir,
            "role": self.role_arn,
            "instance_count": instance_count,
            "instance_type": instance_type,
            "volume_size": self.config.volume_size,
            "max_run": self.config.max_run,
            "output_path": output_path or self.config.output_path,
            "sagemaker_session": self.session,
            "hyperparameters": hyperparameters or {},
            "tags": self._build_tags(tags),
            "encrypt_inter_container_traffic": self.config.encrypt_inter_container_traffic,
        }

        if framework_version:
            kwargs["framework_version"] = framework_version
        if py_version:
            kwargs["py_version"] = py_version
        if use_spot_instances:
            kwargs["use_spot_instances"] = True
            kwargs["max_wait"] = max_wait or self.config.max_run
        if checkpoint_s3_uri or self.config.checkpoint_s3_uri:
            kwargs["checkpoint_s3_uri"] = checkpoint_s3_uri or self.config.checkpoint_s3_uri
        if debugger_hook_config:
            kwargs["debugger_hook_config"] = debugger_hook_config
        if rules:
            kwargs["rules"] = rules
        if subnets:
            kwargs["subnets"] = subnets
        if security_group_ids:
            kwargs["security_group_ids"] = security_group_ids

        return framework_cls(**kwargs)

    def _get_framework_class(self, framework: str) -> Any:
        mapping = {
            "pytorch": PyTorch if _SAGEMAKER_AVAILABLE else None,
            "tensorflow": TensorFlow if _SAGEMAKER_AVAILABLE else None,
            "sklearn": SKLearn if _SAGEMAKER_AVAILABLE else None,
            "xgboost": XGBoost if _SAGEMAKER_AVAILABLE else None,
            "custom": Estimator if _SAGEMAKER_AVAILABLE else None,
        }
        return mapping.get(framework.lower())

    def _build_tags(self, extra_tags: Optional[List[Dict[str, str]]] = None) -> List[Dict[str, str]]:
        tags = [{"Key": k, "Value": v} for k, v in self.config.tags.items()]
        if extra_tags:
            tags.extend(extra_tags)
        return tags

    # -- Training job ----------------------------------------------------------

    def fit(
        self,
        estimator: Any,
        inputs: Optional[Union[str, Dict[str, Any]]] = None,
        wait: bool = True,
        logs: bool = True,
        job_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        try:
            estimator.fit(
                inputs=inputs,
                wait=wait,
                logs=logs,
                job_name=job_name,
            )
            return {"job_name": estimator.latest_training_job.name, "status": "completed"}
        except Exception as e:
            logger.error(f"Training job failed: {e}")
            return {"error": str(e)}

    # -- Hyperparameter tuning -------------------------------------------------

    def create_tuner(
        self,
        estimator: Any,
        config: TuningConfig,
        objective_metric_name: Optional[str] = None,
    ) -> Any:
        return SageMakerTuner(
            estimator=estimator,
            objective_metric_name=objective_metric_name or config.objective_metric_name,
            objective_type=config.objective_type,
            hyperparameter_ranges=config.hyperparameter_ranges,
            max_jobs=config.max_jobs,
            max_parallel_jobs=config.max_parallel_jobs,
            strategy=config.strategy,
            early_stopping_type=config.early_stopping_type,
        )

    def fit_tuner(
        self,
        tuner: Any,
        inputs: Optional[Union[str, Dict[str, Any]]] = None,
        wait: bool = True,
        logs: bool = True,
    ) -> Dict[str, Any]:
        try:
            tuner.fit(inputs=inputs, wait=wait, logs=logs)
            return {"tuning_job_name": tuner.latest_tuning_job.name, "status": "completed"}
        except Exception as e:
            logger.error(f"Tuning job failed: {e}")
            return {"error": str(e)}

    def get_best_tuning_job(self, tuner: Any) -> Optional[Dict[str, Any]]:
        try:
            best = tuner.best_training_job()
            return {
                "job_name": best["TrainingJobName"],
                "objective_metric": best.get("FinalHyperParameterTuningJobObjectiveMetric", {}),
                "hyperparameters": best.get("TunedHyperParameters", {}),
            }
        except Exception as e:
            logger.error(f"Failed to get best tuning job: {e}")
            return None

    # -- Model deployment ------------------------------------------------------

    def deploy(
        self,
        estimator: Any,
        initial_instance_count: int = 1,
        instance_type: Optional[str] = None,
        endpoint_name: Optional[str] = None,
        serializer: Optional[Any] = None,
        deserializer: Optional[Any] = None,
        data_capture_config: Optional[Any] = None,
        wait: bool = True,
    ) -> Optional[Dict[str, Any]]:
        try:
            predictor = estimator.deploy(
                initial_instance_count=initial_instance_count,
                instance_type=instance_type or self.config.instance_type,
                endpoint_name=endpoint_name,
                serializer=serializer,
                deserializer=deserializer,
                data_capture_config=data_capture_config,
                wait=wait,
            )
            return {
                "endpoint_name": predictor.endpoint_name,
                "endpoint_arn": predictor.endpoint_arn if hasattr(predictor, "endpoint_arn") else None,
            }
        except Exception as e:
            logger.error(f"Deployment failed: {e}")
            return None

    def deploy_model_from_s3(
        self,
        model_s3_path: str,
        framework: str = "pytorch",
        framework_version: Optional[str] = None,
        instance_type: Optional[str] = None,
        endpoint_name: Optional[str] = None,
        env: Optional[Dict[str, str]] = None,
    ) -> Optional[Dict[str, Any]]:
        try:
            model = Model(
                model_data=model_s3_path,
                role=self.role_arn,
                framework=framework,
                image_uri=self._get_framework_image_uri(framework, framework_version),
                env=env or {},
                sagemaker_session=self.session,
            )
            predictor = model.deploy(
                initial_instance_count=1,
                instance_type=instance_type or self.config.instance_type,
                endpoint_name=endpoint_name,
            )
            return {
                "endpoint_name": predictor.endpoint_name,
            }
        except Exception as e:
            logger.error(f"Model deployment from S3 failed: {e}")
            return None

    def _get_framework_image_uri(self, framework: str, version: Optional[str] = None) -> str:
        return image_uris.retrieve(
            framework=framework,
            region=self.session.boto_region_name,
            version=version or "latest",
        )

    def update_endpoint(
        self,
        endpoint_name: str,
        initial_instance_count: int = 1,
        instance_type: Optional[str] = None,
    ) -> bool:
        try:
            self.session.update_endpoint(
                endpoint_name=endpoint_name,
                instance_count=initial_instance_count,
                instance_type=instance_type or self.config.instance_type,
            )
            return True
        except Exception as e:
            logger.error(f"Failed to update endpoint {endpoint_name}: {e}")
            return False

    def delete_endpoint(self, endpoint_name: str) -> bool:
        try:
            self.session.delete_endpoint(endpoint_name)
            logger.info(f"Endpoint '{endpoint_name}' deleted")
            return True
        except Exception as e:
            logger.error(f"Failed to delete endpoint {endpoint_name}: {e}")
            return False

    # -- Batch transform -------------------------------------------------------

    def create_batch_transform_job(
        self,
        model_name: str,
        input_s3_uri: str,
        output_s3_uri: str,
        instance_type: Optional[str] = None,
        instance_count: int = 1,
        max_concurrent_transforms: int = 5,
        max_payload: Optional[int] = None,
        content_type: str = "text/csv",
    ) -> Dict[str, Any]:
        try:
            transformer = sagemaker.transformer.Transformer(
                model_name=model_name,
                instance_count=instance_count,
                instance_type=instance_type or self.config.instance_type,
                output_path=output_s3_uri,
                sagemaker_session=self.session,
                max_concurrent_transforms=max_concurrent_transforms,
                max_payload=max_payload,
            )
            transformer.transform(
                data=input_s3_uri,
                content_type=content_type,
                wait=True,
            )
            return {"job_name": transformer.latest_transform_job.name, "status": "completed"}
        except Exception as e:
            logger.error(f"Batch transform failed: {e}")
            return {"error": str(e)}

    # -- Pipeline creation -----------------------------------------------------

    def create_pipeline(
        self,
        name: str,
        steps: List[Any],
        parameters: Optional[List[Any]] = None,
    ) -> Any:
        pipeline = SMPipeline(
            name=name,
            steps=steps,
            parameters=parameters or [],
            sagemaker_session=self.session,
        )
        return pipeline

    def upsert_pipeline(self, pipeline: Any) -> Dict[str, Any]:
        try:
            result = pipeline.upsert(role_arn=self.role_arn)
            return {"pipeline_arn": result.arn}
        except Exception as e:
            logger.error(f"Pipeline upsert failed: {e}")
            return {"error": str(e)}

    def start_pipeline_execution(
        self,
        pipeline: Any,
        parameters: Optional[Dict[str, Any]] = None,
    ) -> Optional[str]:
        try:
            execution = pipeline.start(parameters=parameters or {})
            return execution.arn
        except Exception as e:
            logger.error(f"Pipeline execution failed: {e}")
            return None

    # -- Model registry --------------------------------------------------------

    def register_model(
        self,
        estimator: Any,
        model_package_group_name: str,
        content_types: List[str] = None,
        response_types: List[str] = None,
        inference_instances: List[str] = None,
        transform_instances: List[str] = None,
        description: Optional[str] = None,
    ) -> Optional[str]:
        try:
            model_package = estimator.register(
                model_package_group_name=model_package_group_name,
                content_types=content_types or ["application/json"],
                response_types=response_types or ["application/json"],
                inference_instances=inference_instances or ["ml.m5.large"],
                transform_instances=transform_instances or ["ml.m5.large"],
                description=description or "",
            )
            return model_package.model_package_arn
        except Exception as e:
            logger.error(f"Model registration failed: {e}")
            return None

    def __repr__(self) -> str:
        return f"SageMakerPipeline(role='{self._role_arn}', region='{self.session.boto_region_name}')"


class HyperparameterTuner:
    def __init__(self, pipeline: SageMakerPipeline):
        self._pipeline = pipeline

    def create_tuner(
        self,
        estimator: Any,
        parameter_ranges: Dict[str, Dict[str, Any]],
        objective_metric: str = "validation:loss",
        objective_type: str = "Minimize",
        max_jobs: int = 20,
        max_parallel: int = 3,
    ) -> Any:
        config = TuningConfig(
            strategy="Bayesian",
            max_jobs=max_jobs,
            max_parallel_jobs=max_parallel,
            objective_type=objective_type,
            objective_metric_name=objective_metric,
            hyperparameter_ranges=parameter_ranges,
        )
        return self._pipeline.create_tuner(estimator, config)


class SageMakerDeployer:
    def __init__(self, pipeline: SageMakerPipeline):
        self._pipeline = pipeline

    def deploy_latest(
        self,
        model_package_group: str,
        instance_type: str = "ml.m5.large",
        endpoint_name: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        return None

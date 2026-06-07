from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union

logger = logging.getLogger(__name__)

try:
    import vertexai
    from vertexai.preview.tuning import sft
    from vertexai.preview import tuning
    from vertexai.preview.language_models import (
        TextGenerationModel, ChatModel, CodeGenerationModel,
    )
    from vertexai.generative_models import GenerativeModel
    _VERTEX_BASE_AVAILABLE = True
except ImportError:
    _VERTEX_BASE_AVAILABLE = False

try:
    from google.cloud import aiplatform
    from google.cloud.aiplatform import (
        PipelineJob, CustomTrainingJob, CustomContainerTrainingJob,
        Model as VertexModel, Endpoint as VertexEndpoint,
        HyperparameterTuningJob, Experiment, ExperimentRun,
    )
    from google.cloud.aiplatform.prediction import LocalModel
    from google.cloud.aiplatform.matching_engine import MatchingEngineIndex, MatchingEngineIndexEndpoint
    _AIPLATFORM_AVAILABLE = True
except ImportError:
    _AIPLATFORM_AVAILABLE = False
    aiplatform = None
    PipelineJob = None


@dataclass
class VertexAIConfig:
    project_id: Optional[str] = None
    location: str = "us-central1"
    staging_bucket: Optional[str] = None
    credentials_path: Optional[str] = None
    encryption_spec_key_name: Optional[str] = None
    network: Optional[str] = None
    private_endpoint: bool = False
    experiment: Optional[str] = None
    description: Optional[str] = None


class VertexAIPipeline:
    def __init__(self, config: Optional[VertexAIConfig] = None):
        if not _AIPLATFORM_AVAILABLE and not _VERTEX_BASE_AVAILABLE:
            raise ImportError(
                "Vertex AI SDK is not installed. Install with: "
                "pip install google-cloud-aiplatform vertexai"
            )

        self.config = config or VertexAIConfig()
        self._project_id = self.config.project_id or os.getenv("VERTEX_AI_PROJECT")
        self._initialized = False
        self._init_sdk()

    def _init_sdk(self) -> None:
        if self._initialized:
            return

        init_kwargs = {
            "project": self._project_id,
            "location": self.config.location,
        }
        if self.config.staging_bucket:
            init_kwargs["staging_bucket"] = self.config.staging_bucket
        if self.config.credentials_path:
            init_kwargs["credentials"] = self.config.credentials_path
        if self.config.encryption_spec_key_name:
            init_kwargs["encryption_spec_key_name"] = self.config.encryption_spec_key_name

        try:
            vertexai.init(**init_kwargs)
            self._initialized = True
        except Exception as e:
            logger.error(f"Vertex AI SDK init failed: {e}")
            raise

    # -- Pipeline job creation -------------------------------------------------

    def create_pipeline_job(
        self,
        display_name: str,
        template_path: str,
        pipeline_root: Optional[str] = None,
        parameter_values: Optional[Dict[str, Any]] = None,
        enable_caching: bool = True,
        labels: Optional[Dict[str, str]] = None,
        service_account: Optional[str] = None,
        network: Optional[str] = None,
    ) -> Optional[PipelineJob]:
        try:
            job = PipelineJob(
                display_name=display_name,
                template_path=template_path,
                pipeline_root=pipeline_root,
                parameter_values=parameter_values or {},
                enable_caching=enable_caching,
                labels=labels or {},
                credentials=None,
                project=self._project_id,
                location=self.config.location,
                encryption_spec_key_name=self.config.encryption_spec_key_name,
            )
            return job
        except Exception as e:
            logger.error(f"Pipeline job creation failed: {e}")
            return None

    def submit_pipeline_job(
        self,
        job: PipelineJob,
        service_account: Optional[str] = None,
        network: Optional[str] = None,
        sync: bool = True,
    ) -> Optional[Dict[str, Any]]:
        try:
            kwargs = {}
            if service_account:
                kwargs["service_account"] = service_account
            if network or self.config.network:
                kwargs["network"] = network or self.config.network

            job.submit(**kwargs)

            if sync:
                job.wait()
                return {
                    "resource_name": job.resource_name,
                    "state": job.state.name if hasattr(job.state, "name") else str(job.state),
                    "start_time": str(job.start_time) if job.start_time else None,
                    "end_time": str(job.end_time) if job.end_time else None,
                }
            return {"resource_name": job.resource_name, "state": "pending"}
        except Exception as e:
            logger.error(f"Pipeline submission failed: {e}")
            return None

    def list_pipeline_jobs(
        self,
        filter_str: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        try:
            jobs = aiplatform.PipelineJob.list(
                filter=filter_str,
                project=self._project_id,
                location=self.config.location,
            )
            return [
                {
                    "name": j.display_name,
                    "resource_name": j.resource_name,
                    "state": j.state.name if hasattr(j.state, "name") else str(j.state),
                    "start_time": str(j.start_time) if j.start_time else None,
                }
                for j in jobs
            ]
        except Exception as e:
            logger.error(f"Failed to list pipeline jobs: {e}")
            return []

    # -- Custom training -------------------------------------------------------

    def create_custom_training_job(
        self,
        display_name: str,
        script_path: str,
        container_uri: str = "python:3.10",
        model_serving_container_image_uri: Optional[str] = None,
        args: Optional[List[str]] = None,
        replica_count: int = 1,
        machine_type: str = "n1-standard-4",
        accelerator_type: Optional[str] = None,
        accelerator_count: Optional[int] = None,
        training_fraction_split: float = 0.8,
        validation_fraction_split: float = 0.1,
        test_fraction_split: float = 0.1,
        labels: Optional[Dict[str, str]] = None,
        base_output_dir: Optional[str] = None,
    ) -> CustomContainerTrainingJob:
        job = CustomContainerTrainingJob(
            display_name=display_name,
            container_uri=container_uri,
            command=["python", script_path],
            model_serving_container_image_uri=model_serving_container_image_uri,
            args=args or [],
            labels=labels or {},
            project=self._project_id,
            location=self.config.location,
            staging_bucket=self.config.staging_bucket,
            encryption_spec_key_name=self.config.encryption_spec_key_name,
        )
        return job

    def run_custom_training(
        self,
        job: CustomContainerTrainingJob,
        machine_type: str = "n1-standard-4",
        accelerator_type: Optional[str] = None,
        accelerator_count: Optional[int] = None,
        replica_count: int = 1,
        service_account: Optional[str] = None,
        network: Optional[str] = None,
        sync: bool = True,
    ) -> Optional[Dict[str, Any]]:
        try:
            worker_pool_specs = [
                {
                    "machine_spec": {
                        "machine_type": machine_type,
                    },
                    "replica_count": replica_count,
                    "container_spec": {
                        "command": [],
                        "args": [],
                    },
                }
            ]
            if accelerator_type and accelerator_count:
                worker_pool_specs[0]["machine_spec"]["accelerator_type"] = accelerator_type
                worker_pool_specs[0]["machine_spec"]["accelerator_count"] = accelerator_count

            model = job.run(
                machine_type=machine_type,
                accelerator_type=accelerator_type,
                accelerator_count=accelerator_count,
                replica_count=replica_count,
                service_account=service_account,
                network=network or self.config.network,
                sync=sync,
            )
            return {
                "resource_name": job.resource_name,
                "model": model.resource_name if model else None,
            }
        except Exception as e:
            logger.error(f"Custom training failed: {e}")
            return None

    def create_custom_job_from_script(
        self,
        display_name: str,
        script_path: str,
        args: Optional[List[str]] = None,
        machine_type: str = "n1-standard-4",
        accelerator_type: Optional[str] = None,
        accelerator_count: Optional[int] = None,
        replica_count: int = 1,
    ) -> Any:
        return aiplatform.CustomJob.from_local_script(
            display_name=display_name,
            script_path=script_path,
            container_uri="us-docker.pkg.dev/vertex-ai/training/pytorch-gpu.1-13:latest",
            args=args or [],
            machine_type=machine_type,
            accelerator_type=accelerator_type,
            accelerator_count=accelerator_count,
            replica_count=replica_count,
            project=self._project_id,
            location=self.config.location,
            staging_bucket=self.config.staging_bucket,
        )

    # -- Hyperparameter tuning -------------------------------------------------

    def create_hyperparameter_tuning_job(
        self,
        display_name: str,
        custom_job: Any,
        metric_spec: Dict[str, str],
        parameter_spec: Dict[str, Any],
        max_trial_count: int = 20,
        parallel_trial_count: int = 4,
        max_failed_trial_count: int = 3,
        search_algorithm: Optional[str] = None,
    ) -> Optional[HyperparameterTuningJob]:
        try:
            job = HyperparameterTuningJob(
                display_name=display_name,
                custom_job=custom_job,
                metric_spec=metric_spec,
                parameter_spec=parameter_spec,
                max_trial_count=max_trial_count,
                parallel_trial_count=parallel_trial_count,
                max_failed_trial_count=max_failed_trial_count,
                search_algorithm=search_algorithm,
                project=self._project_id,
                location=self.config.location,
            )
            return job
        except Exception as e:
            logger.error(f"Hyperparameter tuning job creation failed: {e}")
            return None

    # -- Model registry --------------------------------------------------------

    def register_model(
        self,
        model_display_name: str,
        artifact_uri: Optional[str] = None,
        serving_container_image_uri: Optional[str] = None,
        description: Optional[str] = None,
        labels: Optional[Dict[str, str]] = None,
        is_default_version: bool = True,
        version_aliases: Optional[List[str]] = None,
        parent_model: Optional[str] = None,
    ) -> Optional[VertexModel]:
        try:
            model = VertexModel(
                model_name=model_display_name,
                project=self._project_id,
                location=self.config.location,
            )
            model = VertexModel.upload(
                display_name=model_display_name,
                artifact_uri=artifact_uri,
                serving_container_image_uri=serving_container_image_uri,
                description=description or "",
                labels=labels or {},
                is_default_version=is_default_version,
                version_aliases=version_aliases or [],
                parent_model=parent_model,
                project=self._project_id,
                location=self.config.location,
            )
            logger.info(f"Model '{model_display_name}' registered")
            return model
        except Exception as e:
            logger.error(f"Model registration failed: {e}")
            return None

    def list_models(self, filter_str: Optional[str] = None) -> List[Dict[str, Any]]:
        try:
            models = VertexModel.list(
                filter=filter_str,
                project=self._project_id,
                location=self.config.location,
            )
            return [
                {
                    "name": m.display_name,
                    "resource_name": m.resource_name,
                    "version": m.version_id,
                    "create_time": str(m.create_time) if m.create_time else None,
                }
                for m in models
            ]
        except Exception as e:
            logger.error(f"Failed to list models: {e}")
            return []

    def get_model(self, model_name: str) -> Optional[Dict[str, Any]]:
        try:
            model = VertexModel(model_name=model_name)
            model.refresh()
            return {
                "name": model.display_name,
                "resource_name": model.resource_name,
                "version": model.version_id,
                "description": model.description,
                "labels": model.labels,
            }
        except Exception as e:
            logger.error(f"Failed to get model: {e}")
            return None

    # -- Endpoint deployment ---------------------------------------------------

    def deploy_model_to_endpoint(
        self,
        model: VertexModel,
        endpoint_name: Optional[str] = None,
        machine_type: str = "n1-standard-4",
        accelerator_type: Optional[str] = None,
        accelerator_count: Optional[int] = None,
        min_replica_count: int = 1,
        max_replica_count: int = 1,
        traffic_percentage: int = 100,
        sync: bool = True,
    ) -> Optional[Dict[str, Any]]:
        try:
            if endpoint_name:
                endpoints = VertexEndpoint.list(
                    filter=f'display_name="{endpoint_name}"',
                    project=self._project_id,
                    location=self.config.location,
                )
                if endpoints:
                    endpoint = endpoints[0]
                else:
                    endpoint = VertexEndpoint.create(
                        display_name=endpoint_name,
                        project=self._project_id,
                        location=self.config.location,
                    )
            else:
                endpoint = VertexEndpoint.create(
                    display_name=f"{model.display_name}-endpoint",
                    project=self._project_id,
                    location=self.config.location,
                )

            deployed_model = model.deploy(
                endpoint=endpoint,
                machine_type=machine_type,
                accelerator_type=accelerator_type,
                accelerator_count=accelerator_count,
                min_replica_count=min_replica_count,
                max_replica_count=max_replica_count,
                traffic_percentage=traffic_percentage,
                sync=sync,
            )

            return {
                "endpoint_name": endpoint.display_name,
                "endpoint_resource_name": endpoint.resource_name,
                "deployed_model_id": deployed_model.id if hasattr(deployed_model, "id") else None,
            }
        except Exception as e:
            logger.error(f"Model deployment failed: {e}")
            return None

    def list_endpoints(self) -> List[Dict[str, Any]]:
        try:
            endpoints = VertexEndpoint.list(
                project=self._project_id,
                location=self.config.location,
            )
            return [
                {
                    "name": e.display_name,
                    "resource_name": e.resource_name,
                    "models": [
                        dm.display_name
                        for dm in e.list_models()
                    ] if hasattr(e, "list_models") else [],
                }
                for e in endpoints
            ]
        except Exception as e:
            logger.error(f"Failed to list endpoints: {e}")
            return []

    def undeploy_model(self, endpoint_name: str, deployed_model_id: str) -> bool:
        try:
            endpoint = VertexEndpoint(
                endpoint_name=endpoint_name,
                project=self._project_id,
                location=self.config.location,
            )
            endpoint.undeploy(deployed_model_id=deployed_model_id)
            logger.info(f"Model undeployed from {endpoint_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to undeploy model: {e}")
            return False

    def delete_endpoint(self, endpoint_name: str) -> bool:
        try:
            endpoint = VertexEndpoint(
                endpoint_name=endpoint_name,
                project=self._project_id,
                location=self.config.location,
            )
            endpoint.delete()
            logger.info(f"Endpoint '{endpoint_name}' deleted")
            return True
        except Exception as e:
            logger.error(f"Failed to delete endpoint: {e}")
            return False

    # -- Experiment management -------------------------------------------------

    def create_experiment(self, name: str, description: Optional[str] = None) -> Experiment:
        return Experiment.create(
            experiment_name=name,
            project=self._project_id,
            location=self.config.location,
            description=description or "",
        )

    def start_experiment_run(self, experiment_name: str, run_name: str) -> ExperimentRun:
        return ExperimentRun.create(
            experiment_run_name=run_name,
            experiment=experiment_name,
            project=self._project_id,
            location=self.config.location,
        )

    # -- Batch prediction ------------------------------------------------------

    def create_batch_prediction_job(
        self,
        model_name: str,
        input_uri: str,
        output_uri: str,
        display_name: Optional[str] = None,
        machine_type: str = "n1-standard-4",
        batch_size: int = 64,
        max_replica_count: int = 10,
    ) -> Optional[Dict[str, Any]]:
        try:
            model = VertexModel(model_name=model_name)
            job = model.batch_predict(
                job_display_name=display_name or f"batch-pred-{int(time.time())}",
                gcs_source=input_uri,
                gcs_destination_prefix=output_uri,
                machine_type=machine_type,
                batch_size=batch_size,
                max_replica_count=max_replica_count,
            )
            return {
                "resource_name": job.resource_name,
                "state": job.state.name if hasattr(job.state, "name") else str(job.state),
            }
        except Exception as e:
            logger.error(f"Batch prediction job failed: {e}")
            return None

    def __repr__(self) -> str:
        return f"VertexAIPipeline(project='{self._project_id}', location='{self.config.location}')"


class VertexAIModelRegistry:
    def __init__(self, pipeline: VertexAIPipeline):
        self._pipeline = pipeline

    def register(self, display_name: str, artifact_uri: str, container_uri: str) -> Optional[VertexModel]:
        return self._pipeline.register_model(
            model_display_name=display_name,
            artifact_uri=artifact_uri,
            serving_container_image_uri=container_uri,
        )

    def list(self) -> List[Dict[str, Any]]:
        return self._pipeline.list_models()

    def get(self, model_name: str) -> Optional[Dict[str, Any]]:
        return self._pipeline.get_model(model_name)


class VertexAIEndpoint:
    def __init__(self, pipeline: VertexAIPipeline):
        self._pipeline = pipeline

    def deploy(self, model_name: str, endpoint_name: Optional[str] = None) -> Optional[Dict[str, Any]]:
        model = VertexModel(model_name=model_name)
        return self._pipeline.deploy_model_to_endpoint(model, endpoint_name=endpoint_name)

    def list(self) -> List[Dict[str, Any]]:
        return self._pipeline.list_endpoints()

    def delete(self, endpoint_name: str) -> bool:
        return self._pipeline.delete_endpoint(endpoint_name)

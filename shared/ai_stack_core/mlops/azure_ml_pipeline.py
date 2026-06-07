from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union

logger = logging.getLogger(__name__)

try:
    import azureml.core
    from azureml.core import (
        Workspace, Experiment, Environment, ScriptRunConfig, Dataset,
        ComputeTarget, Datastore, Model,
    )
    from azureml.core.compute import (
        ComputeTarget as AzureComputeTarget,
        AmlCompute, ComputeInstance,
    )
    from azureml.core.compute_target import ComputeTargetException
    from azureml.pipeline.core import Pipeline, PipelineEndpoint, PublishedPipeline
    from azureml.pipeline.steps import PythonScriptStep, EstimatorStep
    from azureml.train.hyperdrive import (
        HyperDriveConfig, PrimaryMetricGoal, RandomParameterSampling,
        GridParameterSampling, BayesianParameterSampling,
        choice, uniform, loguniform,
    )
    from azureml.train.estimator import Estimator
    from azureml.train.dnn import PyTorch, TensorFlow
    from azureml.core.model import InferenceConfig
    from azureml.core.webservice import AciWebservice, AksWebservice, LocalWebservice
    _AZUREML_AVAILABLE = True
except ImportError:
    _AZUREML_AVAILABLE = False
    azureml = None
    Workspace = None
    Experiment = None
    Environment = None


@dataclass
class AzureMLWorkspaceConfig:
    subscription_id: Optional[str] = None
    resource_group: Optional[str] = None
    workspace_name: Optional[str] = None
    tenant_id: Optional[str] = None
    auth: Optional[str] = None


@dataclass
class AzureMLEnvironment:
    name: str = "ai-stack-env"
    conda_dependencies: Dict[str, Any] = field(default_factory=lambda: {
        "channels": ["conda-forge", "pytorch"],
        "dependencies": [
            "python=3.10",
            "pip",
            {"pip": [
                "torch>=2.0",
                "transformers>=4.30",
                "scikit-learn",
                "pandas",
                "numpy",
            ]},
        ],
    })
    docker_enabled: bool = True
    base_image: Optional[str] = None
    user_managed_dependencies: bool = False


@dataclass
class AzureMLComputeTarget:
    name: str = "cpu-cluster"
    vm_size: str = "STANDARD_DS3_V2"
    min_nodes: int = 0
    max_nodes: int = 4
    idle_seconds_before_scaledown: int = 120
    priority: str = "dedicated"
    vnet_resourcegroup_name: Optional[str] = None
    vnet_name: Optional[str] = None
    subnet_name: Optional[str] = None


class AzureMLPipeline:
    def __init__(self, config: Optional[AzureMLWorkspaceConfig] = None):
        if not _AZUREML_AVAILABLE:
            raise ImportError("Azure ML SDK is not installed. Install with: pip install azureml-core")

        self._config = config or AzureMLWorkspaceConfig()
        self._workspace: Optional[Workspace] = None

    # -- Workspace connection --------------------------------------------------

    @property
    def workspace(self) -> Workspace:
        if self._workspace is None:
            self._workspace = self._connect_workspace()
        return self._workspace

    def _connect_workspace(self) -> Workspace:
        subscription_id = self._config.subscription_id or os.getenv("AZURE_SUBSCRIPTION_ID")
        resource_group = self._config.resource_group or os.getenv("AZURE_RESOURCE_GROUP")
        workspace_name = self._config.workspace_name or os.getenv("AZURE_ML_WORKSPACE")

        if subscription_id and resource_group and workspace_name:
            return Workspace(
                subscription_id=subscription_id,
                resource_group=resource_group,
                workspace_name=workspace_name,
            )

        try:
            return Workspace.from_config()
        except Exception as e:
            raise ConnectionError(f"Cannot connect to Azure ML workspace: {e}")

    def get_workspace_details(self) -> Dict[str, Any]:
        ws = self.workspace
        return {
            "name": ws.name,
            "resource_group": ws.resource_group,
            "subscription": ws.subscription_id,
            "location": ws.location,
            "discovery_url": ws.discovery_url,
        }

    # -- Compute target --------------------------------------------------------

    def get_or_create_compute(
        self,
        config: Optional[AzureMLComputeTarget] = None,
    ) -> AzureComputeTarget:
        cfg = config or AzureMLComputeTarget()
        try:
            compute = AzureComputeTarget(workspace=self.workspace, name=cfg.name)
            logger.info(f"Using existing compute target '{cfg.name}'")
            return compute
        except ComputeTargetException:
            pass

        provisioning_config = AmlCompute.provisioning_configuration(
            vm_size=cfg.vm_size,
            min_nodes=cfg.min_nodes,
            max_nodes=cfg.max_nodes,
            idle_seconds_before_scaledown=cfg.idle_seconds_before_scaledown,
            vnet_resourcegroup_name=cfg.vnet_resourcegroup_name,
            vnet_name=cfg.vnet_name,
            subnet_name=cfg.subnet_name,
        )

        compute = AmlCompute.create(
            workspace=self.workspace,
            name=cfg.name,
            provisioning_configuration=provisioning_config,
        )
        compute.wait_for_completion(show_output=True)
        logger.info(f"Created compute target '{cfg.name}'")
        return compute

    def list_compute_targets(self) -> List[Dict[str, Any]]:
        computes = self.workspace.compute_targets()
        return [
            {
                "name": name,
                "type": ct.type,
                "status": ct.get_status().state,
                "vm_size": ct.vm_size,
            }
            for name, ct in computes.items()
        ]

    # -- Environment setup -----------------------------------------------------

    def create_environment(
        self,
        config: Optional[AzureMLEnvironment] = None,
    ) -> Environment:
        cfg = config or AzureMLEnvironment()

        env = Environment(name=cfg.name)
        if cfg.docker_enabled:
            env.docker.enabled = True
            if cfg.base_image:
                env.docker.base_image = cfg.base_image

        env.python.conda_dependencies.add_sdk_packages(cfg.conda_dependencies.get("dependencies", []))
        env.python.user_managed_dependencies = cfg.user_managed_dependencies

        env.register(workspace=self.workspace)
        logger.info(f"Environment '{cfg.name}' created/registered")
        return env

    def get_environment(self, name: str, version: Optional[str] = None) -> Optional[Environment]:
        try:
            return Environment.get(workspace=self.workspace, name=name, version=version)
        except Exception as e:
            logger.error(f"Environment '{name}' not found: {e}")
            return None

    # -- Experiment management -------------------------------------------------

    def create_experiment(self, name: str) -> Experiment:
        experiment = Experiment(workspace=self.workspace, name=name)
        logger.info(f"Experiment '{name}' ready")
        return experiment

    def list_experiments(self) -> List[Dict[str, Any]]:
        experiments = Experiment.list(self.workspace)
        return [
            {"name": e.name, "id": e.id, "tags": e.tags}
            for e in experiments
        ]

    # -- Pipeline steps --------------------------------------------------------

    def create_python_step(
        self,
        script_name: str,
        source_directory: str,
        arguments: Optional[List[str]] = None,
        compute_target: Optional[AzureComputeTarget] = None,
        environment: Optional[Environment] = None,
        inputs: Optional[List[Any]] = None,
        outputs: Optional[List[Any]] = None,
        allow_reuse: bool = True,
        name: str = "python-step",
    ) -> PythonScriptStep:
        return PythonScriptStep(
            script_name=script_name,
            source_directory=source_directory,
            arguments=arguments or [],
            compute_target=compute_target,
            runconfig=environment,
            inputs=inputs or [],
            outputs=outputs or [],
            allow_reuse=allow_reuse,
            name=name,
        )

    def create_estimator_step(
        self,
        estimator: Any,
        step_name: str = "estimator-step",
        compute_target: Optional[AzureComputeTarget] = None,
        inputs: Optional[List[Any]] = None,
        outputs: Optional[List[Any]] = None,
    ) -> EstimatorStep:
        return EstimatorStep(
            name=step_name,
            estimator=estimator,
            compute_target=compute_target,
            inputs=inputs or [],
            outputs=outputs or [],
        )

    def create_pipeline(self, steps: List[Any], description: str = "") -> Pipeline:
        pipeline = Pipeline(workspace=self.workspace, steps=steps, description=description)
        return pipeline

    def publish_pipeline(
        self,
        pipeline: Pipeline,
        name: str,
        description: str = "",
        version: Optional[str] = None,
    ) -> PublishedPipeline:
        published = pipeline.publish(
            name=name,
            description=description,
            version=version,
        )
        logger.info(f"Pipeline '{name}' published (id={published.id})")
        return published

    def run_pipeline(
        self,
        pipeline: Pipeline,
        experiment_name: str = "pipeline-run",
        pipeline_params: Optional[Dict[str, Any]] = None,
        continue_on_step_failure: bool = False,
    ) -> Dict[str, Any]:
        experiment = self.create_experiment(experiment_name)
        run = experiment.submit(
            pipeline,
            pipeline_parameters=pipeline_params or {},
            continue_on_step_failure=continue_on_step_failure,
        )
        return {"run_id": run.id, "experiment": experiment_name}

    def wait_for_run(self, run_id: str, experiment_name: str = "pipeline-run", timeout: int = 86400) -> str:
        experiment = self.create_experiment(experiment_name)
        run = experiment.submit(experiment_name)
        run.wait_for_completion(timeout=timeout)
        return run.get_status()

    # -- Hyperparameter tuning -------------------------------------------------

    def create_hyperdrive_config(
        self,
        estimator: Any,
        parameter_sampling: str = "random",
        primary_metric: str = "accuracy",
        primary_metric_goal: str = "maximize",
        max_total_runs: int = 20,
        max_concurrent_runs: int = 4,
        parameter_space: Optional[Dict[str, Any]] = None,
    ) -> HyperDriveConfig:
        sampling_map = {
            "random": RandomParameterSampling,
            "grid": GridParameterSampling,
            "bayesian": BayesianParameterSampling,
        }
        sampler_cls = sampling_map.get(parameter_sampling, RandomParameterSampling)
        sampler = sampler_cls(parameter_space or {})

        goal = PrimaryMetricGoal.MAXIMIZE if primary_metric_goal == "maximize" else PrimaryMetricGoal.MINIMIZE

        return HyperDriveConfig(
            estimator=estimator,
            hyperparameter_sampling=sampler,
            primary_metric_name=primary_metric,
            primary_metric_goal=goal,
            max_total_runs=max_total_runs,
            max_concurrent_runs=max_concurrent_runs,
        )

    # -- Model registration ----------------------------------------------------

    def register_model(
        self,
        model_path: str,
        model_name: str,
        description: Optional[str] = None,
        tags: Optional[Dict[str, str]] = None,
        properties: Optional[Dict[str, str]] = None,
        datasets: Optional[List[Any]] = None,
    ) -> Model:
        model = Model.register(
            workspace=self.workspace,
            model_path=model_path,
            model_name=model_name,
            description=description or "",
            tags=tags or {},
            properties=properties or {},
            datasets=datasets or [],
        )
        logger.info(f"Model '{model_name}' registered (v{model.version})")
        return model

    def list_models(self, filter_string: Optional[str] = None) -> List[Dict[str, Any]]:
        models = Model.list(workspace=self.workspace, filter=filter_string)
        return [
            {
                "name": m.name,
                "version": m.version,
                "tags": m.tags,
                "created_time": str(m.created_time),
                "description": m.description,
            }
            for m in models
        ]

    # -- Model deployment ------------------------------------------------------

    def deploy_to_aci(
        self,
        model: Model,
        deployment_name: str,
        inference_config: Optional[Any] = None,
        cpu_cores: int = 2,
        memory_gb: int = 4,
        auth_enabled: bool = True,
        scoring_script: Optional[str] = None,
        conda_file: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        try:
            if inference_config is None and scoring_script:
                inference_config = InferenceConfig(
                    entry_script=scoring_script,
                    environment=self.create_environment(),
                )

            aci_config = AciWebservice.deploy_configuration(
                cpu_cores=cpu_cores,
                memory_gb=memory_gb,
                auth_enabled=auth_enabled,
            )

            service = Model.deploy(
                workspace=self.workspace,
                name=deployment_name,
                models=[model],
                inference_config=inference_config,
                deployment_config=aci_config,
            )
            service.wait_for_deployment(show_output=True)

            return {
                "name": service.name,
                "state": service.state,
                "scoring_uri": service.scoring_uri,
            }
        except Exception as e:
            logger.error(f"ACI deployment failed: {e}")
            return None

    def deploy_to_aks(
        self,
        model: Model,
        deployment_name: str,
        compute_target_name: str,
        inference_config: Optional[Any] = None,
        cpu_cores: int = 2,
        memory_gb: int = 4,
        gpu_cores: int = 0,
        auth_enabled: bool = True,
        scoring_script: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        try:
            if inference_config is None and scoring_script:
                inference_config = InferenceConfig(
                    entry_script=scoring_script,
                    environment=self.create_environment(),
                )

            aks_config = AksWebservice.deploy_configuration(
                cpu_cores=cpu_cores,
                memory_gb=memory_gb,
                gpu_cores=gpu_cores,
                auth_enabled=auth_enabled,
            )

            service = Model.deploy(
                workspace=self.workspace,
                name=deployment_name,
                models=[model],
                inference_config=inference_config,
                deployment_config=aks_config,
                deployment_target=compute_target_name,
            )
            service.wait_for_deployment(show_output=True)

            return {
                "name": service.name,
                "state": service.state,
                "scoring_uri": service.scoring_uri,
            }
        except Exception as e:
            logger.error(f"AKS deployment failed: {e}")
            return None

    def delete_deployment(self, deployment_name: str) -> bool:
        try:
            from azureml.core.webservice import Webservice
            service = Webservice(workspace=self.workspace, name=deployment_name)
            service.delete()
            logger.info(f"Deployment '{deployment_name}' deleted")
            return True
        except Exception as e:
            logger.error(f"Failed to delete deployment '{deployment_name}': {e}")
            return False

    def __repr__(self) -> str:
        ws_name = self._workspace.name if self._workspace else "not connected"
        return f"AzureMLPipeline(workspace='{ws_name}')"

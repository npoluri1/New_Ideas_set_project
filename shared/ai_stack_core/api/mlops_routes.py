from __future__ import annotations

import logging
import time

from fastapi import APIRouter, HTTPException

from ..mlops import available_tools
from .models import (
    AzureMLTrainRequest,
    KubeflowPipelineRequest,
    MLflowExperimentRequest,
    MLflowRunRequest,
    MLOpsResponse,
    MLOpsToolsResponse,
    SageMakerTrainRequest,
    VertexAIPipelineRequest,
    WandbRunRequest,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/mlops", tags=["mlops"])


@router.get("/tools", response_model=MLOpsToolsResponse)
async def list_mlops_tools():
    return MLOpsToolsResponse(tools=available_tools())


@router.post("/mlflow/experiment", response_model=MLOpsResponse)
async def mlflow_create_experiment(req: MLflowExperimentRequest):
    start = time.perf_counter()
    try:
        from ..mlops.mlflow_tracker import MLflowTracker
        tracker = MLflowTracker()
        exp_id = tracker.get_or_create_experiment(req.experiment_name, req.artifact_location)
        if req.tags:
            tracker.client.set_experiment_tag(exp_id, req.tags) if hasattr(tracker.client, "set_experiment_tag") else None
        elapsed = (time.perf_counter() - start) * 1000
        return MLOpsResponse(
            tool="mlflow", action="create_experiment", success=True,
            result={"experiment_id": exp_id, "experiment_name": req.experiment_name},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return MLOpsResponse(tool="mlflow", action="create_experiment", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/mlflow/run", response_model=MLOpsResponse)
async def mlflow_log_run(req: MLflowRunRequest):
    start = time.perf_counter()
    try:
        from ..mlops.mlflow_tracker import MLflowTracker, ExperimentContext
        tracker = MLflowTracker(experiment_name=req.experiment_name)
        with tracker.start_run(run_name=req.run_name) as run:
            if req.params:
                tracker.log_params(req.params)
            if req.metrics:
                tracker.log_metrics(req.metrics)
            if req.tags:
                tracker.set_tags(req.tags)
        elapsed = (time.perf_counter() - start) * 1000
        return MLOpsResponse(
            tool="mlflow", action="log_run", success=True,
            result={"run_id": str(run.info.run_id) if hasattr(run, "info") else "completed"},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return MLOpsResponse(tool="mlflow", action="log_run", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/wandb/run", response_model=MLOpsResponse)
async def wandb_run(req: WandbRunRequest):
    start = time.perf_counter()
    try:
        from ..mlops.wandb_tracker import WandbTracker
        tracker = WandbTracker(project=req.project)
        tracker.init_run(name=req.run_name, config=req.config)
        if req.metrics:
            tracker.log(req.metrics)
        tracker.finish()
        elapsed = (time.perf_counter() - start) * 1000
        return MLOpsResponse(
            tool="wandb", action="run", success=True,
            result={"project": req.project, "run_name": req.run_name or "auto"},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return MLOpsResponse(tool="wandb", action="run", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/kubeflow/pipeline", response_model=MLOpsResponse)
async def kubeflow_pipeline(req: KubeflowPipelineRequest):
    start = time.perf_counter()
    try:
        from ..mlops.kubeflow_pipeline import KubeflowRunner
        runner = KubeflowRunner()

        def pipeline_func():
            from kfp import dsl
            @dsl.component
            def say_hello(text: str) -> str:
                return f"Hello, {text}!"
            @dsl.pipeline(name=req.pipeline_name)
            def my_pipeline():
                say_hello(text="world")
            return my_pipeline

        kfp_pipeline = pipeline_func()
        result = runner.run_pipeline(kfp_pipeline, arguments=req.arguments)
        elapsed = (time.perf_counter() - start) * 1000
        return MLOpsResponse(
            tool="kubeflow", action="pipeline", success=True,
            result={"run_id": str(result), "pipeline_name": req.pipeline_name},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return MLOpsResponse(tool="kubeflow", action="pipeline", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/sagemaker/train", response_model=MLOpsResponse)
async def sagemaker_train(req: SageMakerTrainRequest):
    start = time.perf_counter()
    try:
        from ..mlops.sagemaker_pipeline import SageMakerPipeline, SageMakerConfig
        config = SageMakerConfig(role_arn=req.role_arn, instance_type=req.instance_type, instance_count=req.instance_count)
        pipeline = SageMakerPipeline(config)
        estimator = pipeline.create_estimator(
            entry_point=req.entry_point, source_dir=req.source_dir,
            framework=req.framework, hyperparameters=req.hyperparameters,
        )
        result = pipeline.train(estimator)
        elapsed = (time.perf_counter() - start) * 1000
        return MLOpsResponse(
            tool="sagemaker", action="train", success=True,
            result={"job_name": str(result)}, duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return MLOpsResponse(tool="sagemaker", action="train", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/azure-ml/train", response_model=MLOpsResponse)
async def azure_ml_train(req: AzureMLTrainRequest):
    start = time.perf_counter()
    try:
        from ..mlops.azure_ml_pipeline import AzureMLPipeline, AzureMLWorkspaceConfig
        config = AzureMLWorkspaceConfig()
        pipeline = AzureMLPipeline(config)
        result = pipeline.submit_experiment(
            experiment_name=req.experiment_name, script=req.script,
            arguments=req.arguments, compute_target=req.compute_target,
            environment_name=req.environment_name,
        )
        elapsed = (time.perf_counter() - start) * 1000
        return MLOpsResponse(
            tool="azure-ml", action="train", success=True,
            result={"run_id": str(result)}, duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return MLOpsResponse(tool="azure-ml", action="train", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/vertex-ai/pipeline", response_model=MLOpsResponse)
async def vertex_ai_pipeline(req: VertexAIPipelineRequest):
    start = time.perf_counter()
    try:
        from ..mlops.vertex_ai_pipeline import VertexAIPipeline, VertexAIConfig
        config = VertexAIConfig(location=req.location or "us-central1")
        pipeline = VertexAIPipeline(config)
        result = pipeline.submit_pipeline_job(
            pipeline_name=req.pipeline_name, parameters=req.parameters,
        )
        elapsed = (time.perf_counter() - start) * 1000
        return MLOpsResponse(
            tool="vertex-ai", action="pipeline", success=True,
            result={"job_id": str(result)}, duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return MLOpsResponse(tool="vertex-ai", action="pipeline", success=False, duration_ms=round(elapsed, 2), error=str(e))

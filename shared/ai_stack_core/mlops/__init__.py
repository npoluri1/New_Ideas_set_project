"""
MLOps Module - Unified interface across MLflow, DVC, ZenML, W&B, Kubeflow, SageMaker, Azure ML, and Vertex AI.

Provides experiment tracking, pipeline orchestration, model registry, and hyperparameter
tuning integrations for all major MLOps platforms.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

logger = logging.getLogger(__name__)

_TOOLS: dict[str, bool] = {}

# -- MLflow -------------------------------------------------------------------
try:
    import mlflow  # noqa: F401
    _TOOLS["mlflow"] = True
except ImportError:
    _TOOLS["mlflow"] = False

if _TOOLS["mlflow"]:
    from .mlflow_tracker import (
        MLflowTracker,
        ExperimentContext,
        log_model_autolog,
    )
else:
    logger.warning("MLflow not available — mlflow_tracker stubs unreachable")

# -- DVC ----------------------------------------------------------------------
try:
    import dvc  # noqa: F401
    _TOOLS["dvc"] = True
except ImportError:
    _TOOLS["dvc"] = False

if _TOOLS["dvc"]:
    from .dvc_tracker import (
        DVCTracker,
        PipelineStage,
        DVCMetricsTracker,
    )
else:
    logger.warning("DVC not available — dvc_tracker stubs unreachable")

# -- ZenML --------------------------------------------------------------------
try:
    import zenml  # noqa: F401
    _TOOLS["zenml"] = True
except ImportError:
    _TOOLS["zenml"] = False

if _TOOLS["zenml"]:
    from .zenml_pipeline import (
        ZenMLPipeline,
        zenml_step,
        ZenMLStackConfig,
    )
else:
    logger.warning("ZenML not available — zenml_pipeline stubs unreachable")

# -- Weights & Biases ---------------------------------------------------------
try:
    import wandb  # noqa: F401
    _TOOLS["wandb"] = True
except ImportError:
    _TOOLS["wandb"] = False

if _TOOLS["wandb"]:
    from .wandb_tracker import (
        WandbTracker,
        SweepConfig,
        WandbAlertConfig,
    )
else:
    logger.warning("W&B not available — wandb_tracker stubs unreachable")

# -- Kubeflow -----------------------------------------------------------------
try:
    import kfp  # noqa: F401
    _TOOLS["kubeflow"] = True
except ImportError:
    _TOOLS["kubeflow"] = False

if _TOOLS["kubeflow"]:
    from .kubeflow_pipeline import (
        KubeflowPipeline,
        kfp_component,
        KubeflowRunner,
    )
else:
    logger.warning("Kubeflow not available — kubeflow_pipeline stubs unreachable")

# -- SageMaker ----------------------------------------------------------------
try:
    import sagemaker  # noqa: F401
    _TOOLS["sagemaker"] = True
except ImportError:
    _TOOLS["sagemaker"] = False

if _TOOLS["sagemaker"]:
    from .sagemaker_pipeline import (
        SageMakerPipeline,
        HyperparameterTuner,
        SageMakerDeployer,
    )
else:
    logger.warning("SageMaker not available — sagemaker_pipeline stubs unreachable")

# -- Azure ML -----------------------------------------------------------------
try:
    import azureml  # noqa: F401
    _TOOLS["azureml"] = True
except ImportError:
    _TOOLS["azureml"] = False

if _TOOLS["azureml"]:
    from .azure_ml_pipeline import (
        AzureMLPipeline,
        AzureMLEnvironment,
        AzureMLComputeTarget,
    )
else:
    logger.warning("Azure ML not available — azure_ml_pipeline stubs unreachable")

# -- Vertex AI ----------------------------------------------------------------
try:
    import vertexai  # noqa: F401
    _TOOLS["vertexai"] = True
except ImportError:
    _TOOLS["vertexai"] = False

if _TOOLS["vertexai"]:
    from .vertex_ai_pipeline import (
        VertexAIPipeline,
        VertexAIModelRegistry,
        VertexAIEndpoint,
    )
else:
    logger.warning("Vertex AI not available — vertex_ai_pipeline stubs unreachable")


__all__ = [
    "MLflowTracker",
    "ExperimentContext",
    "log_model_autolog",
    "DVCTracker",
    "PipelineStage",
    "DVCMetricsTracker",
    "ZenMLPipeline",
    "zenml_step",
    "ZenMLStackConfig",
    "WandbTracker",
    "SweepConfig",
    "WandbAlertConfig",
    "KubeflowPipeline",
    "kfp_component",
    "KubeflowRunner",
    "SageMakerPipeline",
    "HyperparameterTuner",
    "SageMakerDeployer",
    "AzureMLPipeline",
    "AzureMLEnvironment",
    "AzureMLComputeTarget",
    "VertexAIPipeline",
    "VertexAIModelRegistry",
    "VertexAIEndpoint",
    "available_tools",
]


def available_tools() -> dict[str, bool]:
    return dict(_TOOLS)

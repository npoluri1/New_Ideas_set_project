"""MLOps end-to-end module: tracking, registry, feature store, pipelines, deployments.

All components use industry-standard vocabulary so they map 1-to-1 to:
- MLflow / Weights & Biases / Vertex AI Experiments
- MLflow Registry / Vertex Model Registry / SageMaker Registry
- Feast / Vertex Feature Store / Tecton
- Kubeflow Pipelines / Airflow / Vertex Pipelines / SageMaker Pipelines
- Argo Rollouts / Flagger / Spinnaker (deployment strategies)
"""
# AUTO-DOCUMENTATION: logical comments: src/mlops/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from .tracking import (
    ExperimentTracker, ModelRegistry, FeatureStore,
    PipelineOrchestrator, DeploymentOrchestrator,
    Experiment, ModelVersion, Feature, PipelineStep, Pipeline,
    stats,
)

__all__ = [
    "ExperimentTracker", "ModelRegistry", "FeatureStore",
    "PipelineOrchestrator", "DeploymentOrchestrator",
    "Experiment", "ModelVersion", "Feature", "PipelineStep", "Pipeline",
    "stats",
]
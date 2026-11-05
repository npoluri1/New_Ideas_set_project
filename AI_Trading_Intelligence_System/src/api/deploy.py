"""Cloud deployment + MLOps API router.

Exposes the cloud providers (AWS/Azure/GCP) and MLOps subsystems via
``/api/v1/deploy/*`` and ``/api/v1/mlops/*`` endpoints. Mounted in
``main.py`` alongside the trading / live / analytics routers.
"""
# AUTO-DOCUMENTATION: logical comments: src/api/deploy.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import asyncio
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Body, HTTPException
from pydantic import BaseModel, Field

from src.cloud import aws as _aws
from src.cloud import azure as _azure
from src.cloud import gcp as _gcp
from src.mlops import (
    ExperimentTracker, ModelRegistry, FeatureStore,
    PipelineOrchestrator, DeploymentOrchestrator,
)


router = APIRouter()

# ─── Singletons (in-process — swap for MLflow/Feast clients in production) ──
# Note: with uvicorn --workers > 1, state desyncs across workers. For
# production deployments, replace these with shared backend clients.
_tracker = ExperimentTracker()
_registry = ModelRegistry()
_features = FeatureStore()
_pipelines = PipelineOrchestrator()
_deployments = DeploymentOrchestrator()


# ─── Pydantic models ────────────────────────────────────────────────────────


# Purpose: Define the class `DeployAWSRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class DeployAWSRequest(BaseModel):
    name: str = "prod"
    region: str = "us-east-1"
    services: List[str] = Field(default_factory=lambda: ["bedrock", "s3", "eks"])
    environment: str = "production"


# Purpose: Define the class `DeployAzureRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class DeployAzureRequest(BaseModel):
    name: str = "prod"
    location: str = "eastus"
    resource_group: str = "ai-trading-rg"
    services: List[str] = Field(default_factory=lambda: ["azure_openai", "aks", "cosmos_db"])
    environment: str = "production"


# Purpose: Define the class `DeployGCPRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class DeployGCPRequest(BaseModel):
    name: str = "prod"
    project: str = "ai-trading-prod"
    region: str = "us-central1"
    services: List[str] = Field(default_factory=lambda: ["vertex_ai_model_garden", "cloud_run", "firestore"])
    environment: str = "production"


# Purpose: Define the class `ExperimentStart` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ExperimentStart(BaseModel):
    name: str
    params: Dict[str, Any] = Field(default_factory=dict)
    tags: Optional[Dict[str, str]] = None


# Purpose: Define the class `MetricLog` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MetricLog(BaseModel):
    run_id: str
    metrics: Dict[str, float]


# Purpose: Define the class `ModelRegister` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ModelRegister(BaseModel):
    name: str
    run_id: str
    metrics: Dict[str, float] = Field(default_factory=dict)
    description: str = ""
    framework: str = "pytorch"


# Purpose: Define the class `StageTransition` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class StageTransition(BaseModel):
    name: str
    version: str
    stage: str


# Purpose: Define the class `FeatureApply` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class FeatureApply(BaseModel):
    name: str
    dtype: str
    description: str = ""
    online: bool = True
    offline: bool = True
    ttl_seconds: int = 86400


# Purpose: Define the class `PipelineCreate` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class PipelineCreate(BaseModel):
    name: str
    steps: List[Dict[str, Any]]


# Purpose: Define the class `DeployModel` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class DeployModel(BaseModel):
    name: str
    model_uri: str
    strategy: str = "canary"
    traffic_pct: int = 10
    target: str = "production"


# ─── Cloud endpoints ────────────────────────────────────────────────────────


# Purpose: Define the async function `catalog` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/deploy/catalog")
async def catalog():
    return _aws.get_all_catalogs() if hasattr(_aws, "get_all_catalogs") else {
        "aws": _aws.get_service_catalog(),
        "azure": _azure.get_service_catalog(),
        "gcp": _gcp.get_service_catalog(),
    }


# Purpose: Define the async function `deploy_aws` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/deploy/aws")
async def deploy_aws(req: DeployAWSRequest):
    try:
        plan = _aws.AWSDeploymentPlan(
            name=req.name, region=req.region,
            services=req.services, environment=req.environment,
        )
        return _aws.deploy_to_aws(plan)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# Purpose: Define the async function `deploy_azure` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/deploy/azure")
async def deploy_azure(req: DeployAzureRequest):
    try:
        plan = _azure.AzureDeploymentPlan(
            name=req.name, location=req.location,
            resource_group=req.resource_group,
            services=req.services, environment=req.environment,
        )
        return _azure.deploy_to_azure(plan)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# Purpose: Define the async function `deploy_gcp` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/deploy/gcp")
async def deploy_gcp(req: DeployGCPRequest):
    try:
        plan = _gcp.GCPDeploymentPlan(
            name=req.name, project=req.project, region=req.region,
            services=req.services, environment=req.environment,
        )
        return _gcp.deploy_to_gcp(plan)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# Purpose: Define the async function `deploy_stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/deploy/stats")
async def deploy_stats():
    return {
        "aws": _aws.stats(),
        "azure": _azure.stats(),
        "gcp": _gcp.stats(),
        "total_cloud_services": (
            _aws.stats()["services_supported"]
            + _azure.stats()["services_supported"]
            + _gcp.stats()["services_supported"]
        ),
    }


# ─── MLOps — experiments ────────────────────────────────────────────────────


# Purpose: Define the async function `mlops_experiment_start` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/mlops/experiment/start")
async def mlops_experiment_start(req: ExperimentStart):
    run_id = _tracker.start_run(req.name, req.params, req.tags)
    return {"run_id": run_id, "experiment": req.name, "status": "started"}


# Purpose: Define the async function `mlops_experiment_log` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/mlops/experiment/log-metrics")
async def mlops_experiment_log(req: MetricLog):
    _tracker.log_metrics(req.run_id, req.metrics)
    return {"run_id": req.run_id, "metrics_logged": len(req.metrics)}


# Purpose: Define the async function `mlops_experiment_end` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/mlops/experiment/end")
async def mlops_experiment_end(payload: Dict[str, str]):
    run_id = payload["run_id"]
    status = payload.get("status", "finished")
    _tracker.end_run(run_id, status)
    return {"run_id": run_id, "status": status}


# Purpose: Define the async function `mlops_experiment_runs` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/mlops/experiment/runs")
async def mlops_experiment_runs(experiment: str):
    return {"experiment": experiment, "runs": _tracker.list_runs(experiment)}


# Purpose: Define the async function `mlops_experiment_best` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/mlops/experiment/best")
async def mlops_experiment_best(experiment: str, metric: str = "loss", mode: str = "min"):
    return _tracker.best_run(experiment, metric, mode) or {}


# Purpose: Define the async function `mlops_stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/mlops/stats")
async def mlops_stats():
    return {
        "tracking": _tracker.stats(),
        "registry": _registry.stats(),
        "features": _features.stats(),
        "pipelines": _pipelines.stats(),
        "deployments": _deployments.stats(),
    }


# ─── MLOps — registry ───────────────────────────────────────────────────────


# Purpose: Define the async function `mlops_registry_register` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/mlops/registry/register")
async def mlops_registry_register(req: ModelRegister):
    version = _registry.register(req.name, req.run_id, req.metrics,
                                  req.description, framework=req.framework)
    return {"name": req.name, "version": version, "status": "registered"}


# Purpose: Define the async function `mlops_registry_transition` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/mlops/registry/transition")
async def mlops_registry_transition(req: StageTransition):
    _registry.transition_stage(req.name, req.version, req.stage)
    return {"name": req.name, "version": req.version, "stage": req.stage}


# Purpose: Define the async function `mlops_registry_models` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/mlops/registry/models")
async def mlops_registry_models():
    return {"models": _registry.list_models()}


# Purpose: Define the async function `mlops_registry_get` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/mlops/registry/get")
async def mlops_registry_get(name: str, version: Optional[str] = None):
    return _registry.get_model(name, version) or {}


# ─── MLOps — feature store ──────────────────────────────────────────────────


# Purpose: Define the async function `mlops_features_apply` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/mlops/features/apply")
async def mlops_features_apply(req: FeatureApply):
    _features.apply_feature(req.name, req.dtype, req.description,
                             req.online, req.offline, req.ttl_seconds)
    return {"name": req.name, "status": "applied"}


# Purpose: Define the async function `mlops_features_write_online` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/mlops/features/write-online")
async def mlops_features_write_online(payload: Dict[str, Any]):
    _features.write_online(payload["entity_id"], payload["values"])
    return {"entity_id": payload["entity_id"], "written": len(payload["values"])}


# Purpose: Define the async function `mlops_features_read_online` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/mlops/features/read-online")
async def mlops_features_read_online(entity_id: str, names: str):
    return _features.read_online(entity_id, names.split(","))


# ─── MLOps — pipelines ──────────────────────────────────────────────────────


# Purpose: Define the async function `mlops_pipelines_create` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/mlops/pipelines/create")
async def mlops_pipelines_create(req: PipelineCreate):
    from src.mlops.tracking import PipelineStep
    steps = [PipelineStep(name=s["name"], kind=s["kind"],
                           params=s.get("params", {}),
                           depends_on=s.get("depends_on", []))
             for s in req.steps]
    pid = _pipelines.create_pipeline(req.name, steps)
    return {"pipeline_id": pid, "name": req.name, "step_count": len(steps)}


# Purpose: Define the async function `mlops_pipelines_run` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/mlops/pipelines/run")
async def mlops_pipelines_run(payload: Dict[str, str]):
    pid = payload["pipeline_id"]
    return await asyncio.to_thread(_pipelines.run_pipeline, pid)


# Purpose: Define the async function `mlops_pipelines_get` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/mlops/pipelines/get")
async def mlops_pipelines_get(pipeline_id: str):
    return _pipelines.get_pipeline(pipeline_id) or {}


# ─── MLOps — deployment ─────────────────────────────────────────────────────


# Purpose: Define the async function `mlops_deployment_deploy` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/mlops/deployment/deploy")
async def mlops_deployment_deploy(req: DeployModel):
    return _deployments.deploy(req.name, req.model_uri,
                               req.strategy, req.traffic_pct, req.target)


# Purpose: Define the async function `mlops_deployment_promote` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/mlops/deployment/promote")
async def mlops_deployment_promote(payload: Dict[str, Any]):
    return _deployments.promote(payload["deployment_id"], payload.get("traffic_pct", 100))


# Purpose: Define the async function `mlops_deployment_rollback` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/mlops/deployment/rollback")
async def mlops_deployment_rollback(payload: Dict[str, str]):
    return _deployments.rollback(payload["deployment_id"])


# Purpose: Define the function `init_deploy_routes` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def init_deploy_routes(app_router: APIRouter) -> None:
    """Mount the deploy + mlops routes under /api/v1."""
    app_router.include_router(router, prefix="/api/v1", tags=["deploy+mlops"])
"""MLOps — experiment tracking, model registry, feature store, deployment.

End-to-end MLOps components that map 1-to-1 to production tooling:
- ExperimentTracker   ← MLflow / Weights & Biases / Vertex AI Experiments
- ModelRegistry       ← MLflow Registry / Vertex Model Registry / SageMaker Registry
- FeatureStore        ← Feast / Vertex Feature Store / Tecton
- PipelineOrchestrator← Kubeflow / Airflow / Vertex Pipelines / SageMaker Pipelines

Designed to run in-process (no external service required) but exposes
the same vocabulary as the managed services, so a swap is one import away.
"""
# AUTO-DOCUMENTATION: logical comments: src/mlops/tracking.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
# ── Guide mapping (Enterprise & Banking AI Implementation Guide) ─────────────
# #20 MLOps           → ExperimentTracker / ModelRegistry / FeatureStore /
#                       PipelineOrchestrator / DeploymentOrchestrator
# #21 Cloud Deploy    → registry states map to AWS/Azure/GCP model endpoints
# #18 Evaluation      → experiment runs record eval metrics
# ─────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import hashlib
import json
import time
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Any, Dict, List, Optional


# Purpose: Define the class `Experiment` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class Experiment:
    id: str
    name: str
    run_id: str
    params: Dict[str, Any]
    metrics: Dict[str, float]
    artifacts: List[str]
    tags: Dict[str, str]
    start_time: float
    end_time: Optional[float] = None
    status: str = "running"


# Purpose: Define the class `ExperimentTracker` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ExperimentTracker:
    """MLflow-style experiment tracking with auto-swap to W&B / Vertex."""

    def __init__(self, backend: str = "local") -> None:
        self.backend = backend  # local | mlflow | wandb | vertex
        self._experiments: Dict[str, Experiment] = {}
        self._runs: Dict[str, List[str]] = {}  # experiment_name -> [run_ids]

    def create_experiment(self, name: str, tags: Optional[Dict[str, str]] = None) -> str:
        if name in self._runs:
            raise ValueError(f"experiment '{name}' already exists")
        exp_id = f"exp_{uuid.uuid4().hex[:8]}"
        self._runs[name] = []
        return exp_id

    def start_run(self, experiment_name: str, params: Dict[str, Any],
                  tags: Optional[Dict[str, str]] = None) -> str:
        if experiment_name not in self._runs:
            self.create_experiment(experiment_name)
        run_id = f"run_{uuid.uuid4().hex[:10]}"
        self._experiments[run_id] = Experiment(
            id=run_id, name=experiment_name, run_id=run_id,
            params=params, metrics={}, artifacts=[],
            tags=tags or {}, start_time=time.time(),
        )
        self._runs[experiment_name].append(run_id)
        return run_id

    def log_metric(self, run_id: str, key: str, value: float, step: int = 0) -> None:
        if run_id in self._experiments:
            self._experiments[run_id].metrics[f"{key}_step{step}"] = value

    def log_metrics(self, run_id: str, metrics: Dict[str, float]) -> None:
        for k, v in metrics.items():
            self.log_metric(run_id, k, v)

    def log_artifact(self, run_id: str, path: str) -> None:
        if run_id in self._experiments:
            self._experiments[run_id].artifacts.append(path)

    def end_run(self, run_id: str, status: str = "finished") -> None:
        if run_id in self._experiments:
            self._experiments[run_id].end_time = time.time()
            self._experiments[run_id].status = status

    def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        e = self._experiments.get(run_id)
        return asdict(e) if e else None

    def list_runs(self, experiment_name: str) -> List[Dict[str, Any]]:
        return [asdict(self._experiments[r]) for r in self._runs.get(experiment_name, [])]

    def best_run(self, experiment_name: str, metric: str = "loss",
                 mode: str = "min") -> Optional[Dict[str, Any]]:
        runs = self.list_runs(experiment_name)
        if not runs:
            return None
        key = f"{metric}_step0"
        scored = [r for r in runs if key in r["metrics"]]
        if not scored:
            return runs[0]
        return min(scored, key=lambda r: r["metrics"][key]) if mode == "min" \
               else max(scored, key=lambda r: r["metrics"][key])

    def stats(self) -> Dict[str, Any]:
        return {
            "backend": self.backend,
            "experiments": len(self._runs),
            "total_runs": len(self._experiments),
            "finished": sum(1 for e in self._experiments.values() if e.status == "finished"),
            "failed": sum(1 for e in self._experiments.values() if e.status == "failed"),
        }


# Purpose: Define the class `ModelVersion` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class ModelVersion:
    name: str
    version: str
    stage: str  # staging | production | archived
    run_id: str
    metrics: Dict[str, float]
    description: str = ""
    tags: Dict[str, str] = field(default_factory=dict)
    registered_at: float = field(default_factory=time.time)
    framework: str = "pytorch"
    artifact_uri: str = ""


# Purpose: Define the class `ModelRegistry` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ModelRegistry:
    """MLflow-style registry with stage transitions (None → Staging → Production)."""

    def __init__(self) -> None:
        self._models: Dict[str, Dict[str, ModelVersion]] = {}  # name -> {version -> ModelVersion}
        self._stage_index: Dict[str, Dict[str, str]] = {}      # name -> {stage -> version}

    def register(self, name: str, run_id: str, metrics: Dict[str, float],
                 description: str = "", tags: Optional[Dict[str, str]] = None,
                 framework: str = "pytorch", artifact_uri: str = "") -> str:
        if name not in self._models:
            self._models[name] = {}
            self._stage_index[name] = {}
        next_version = f"v{len(self._models[name]) + 1}"
        mv = ModelVersion(
            name=name, version=next_version, stage="None",
            run_id=run_id, metrics=metrics, description=description,
            tags=tags or {}, framework=framework, artifact_uri=artifact_uri,
        )
        self._models[name][next_version] = mv
        return next_version

    def transition_stage(self, name: str, version: str, stage: str) -> None:
        if name not in self._models or version not in self._models[name]:
            raise KeyError(f"{name} {version} not registered")
        valid = {"None", "Staging", "Production", "Archived"}
        if stage not in valid:
            raise ValueError(f"stage must be one of {valid}")
        old = self._models[name][version].stage
        if old in self._stage_index.get(name, {}):
            self._stage_index[name].pop(old, None)
        self._models[name][version].stage = stage
        self._stage_index[name][stage] = version

    def get_model(self, name: str, version: Optional[str] = None) -> Optional[Dict[str, Any]]:
        if name not in self._models:
            return None
        if version:
            mv = self._models[name].get(version)
            return asdict(mv) if mv else None
        # default: latest production
        prod = self._stage_index.get(name, {}).get("Production")
        if prod:
            return asdict(self._models[name][prod])
        # fallback: latest
        if self._models[name]:
            latest = sorted(self._models[name].keys())[-1]
            return asdict(self._models[name][latest])
        return None

    def list_models(self) -> List[str]:
        return list(self._models.keys())

    def list_versions(self, name: str) -> List[Dict[str, Any]]:
        return [asdict(v) for v in self._models.get(name, {}).values()]

    def stats(self) -> Dict[str, Any]:
        total_v = sum(len(v) for v in self._models.values())
        prod = sum(1 for n in self._stage_index if self._stage_index[n].get("Production"))
        return {"models": len(self._models), "total_versions": total_v,
                "in_production": prod}


# Purpose: Define the class `Feature` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class Feature:
    name: str
    dtype: str
    description: str = ""
    owner: str = "data-team"
    online: bool = True
    offline: bool = True
    version: int = 1
    ttl_seconds: int = 86400


# Purpose: Define the class `FeatureStore` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class FeatureStore:
    """Feast / Vertex-Feature-Store-style online + offline feature serving."""

    def __init__(self) -> None:
        self._features: Dict[str, Feature] = {}
        self._online: Dict[str, Dict[str, Any]] = {}      # entity_id -> {feature_name: value}
        self._offline: List[Dict[str, Any]] = []          # historical rows

    def apply_feature(self, name: str, dtype: str, description: str = "",
                      online: bool = True, offline: bool = True,
                      ttl_seconds: int = 86400) -> None:
        existing = self._features.get(name)
        if existing:
            existing.version += 1
            existing.dtype = dtype
            existing.description = description
            existing.online = online
            existing.offline = offline
            existing.ttl_seconds = ttl_seconds
        else:
            self._features[name] = Feature(name, dtype, description, "data-team",
                                            online, offline, 1, ttl_seconds)

    def write_online(self, entity_id: str, values: Dict[str, Any]) -> None:
        bucket = self._online.setdefault(entity_id, {})
        bucket.update(values)

    def read_online(self, entity_id: str, names: List[str]) -> Dict[str, Any]:
        bucket = self._online.get(entity_id, {})
        return {n: bucket.get(n) for n in names}

    def write_offline(self, row: Dict[str, Any]) -> None:
        row["_ts"] = time.time()
        self._offline.append(row)

    def read_offline(self, limit: int = 100) -> List[Dict[str, Any]]:
        return self._offline[-limit:]

    def stats(self) -> Dict[str, Any]:
        return {
            "features": len(self._features),
            "online_entities": len(self._online),
            "offline_rows": len(self._offline),
        }


# Purpose: Define the class `PipelineStep` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class PipelineStep:
    name: str
    kind: str  # extract | transform | train | evaluate | deploy
    params: Dict[str, Any] = field(default_factory=dict)
    depends_on: List[str] = field(default_factory=list)
    status: str = "pending"
    duration_seconds: Optional[float] = None
    output_uri: Optional[str] = None


# Purpose: Define the class `Pipeline` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class Pipeline:
    id: str
    name: str
    steps: List[PipelineStep]
    status: str = "pending"
    created_at: float = field(default_factory=time.time)
    finished_at: Optional[float] = None


# Purpose: Define the class `PipelineOrchestrator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class PipelineOrchestrator:
    """KFP / Airflow / Vertex-Pipelines-compatible DAG runner."""

    def __init__(self) -> None:
        self._pipelines: Dict[str, Pipeline] = {}

    def create_pipeline(self, name: str, steps: List[PipelineStep]) -> str:
        # Validate that every depends_on references an existing step in the DAG.
        known = {s.name for s in steps}
        unknown = [d for s in steps for d in s.depends_on if d not in known]
        if unknown:
            raise KeyError(
                f"Pipeline '{name}' has steps referencing unknown "
                f"dependencies: {sorted(set(unknown))}. Known steps: {sorted(known)}"
            )
        # Detect cycles via topological sort.
        in_deg = {s.name: 0 for s in steps}
        adj = {s.name: [] for s in steps}
        for s in steps:
            for d in s.depends_on:
                adj[d].append(s.name)
                in_deg[s.name] += 1
        queue = [n for n, deg in in_deg.items() if deg == 0]
        visited = 0
        while queue:
            n = queue.pop(0)
            visited += 1
            for m in adj[n]:
                in_deg[m] -= 1
                if in_deg[m] == 0:
                    queue.append(m)
        if visited != len(steps):
            raise ValueError(f"Pipeline '{name}' has a cycle \u2014 cannot execute DAG")
        pid = f"pipe_{uuid.uuid4().hex[:8]}"
        self._pipelines[pid] = Pipeline(id=pid, name=name, steps=steps)
        return pid

    def run_pipeline(self, pipeline_id: str,
                     step_runner: Optional[Any] = None) -> Dict[str, Any]:
        if pipeline_id not in self._pipelines:
            raise KeyError(pipeline_id)
        pipe = self._pipelines[pipeline_id]
        pipe.status = "running"
        results = []
        finished: Dict[str, bool] = {}
        while True:
            progress = False
            for step in pipe.steps:
                if step.status != "pending":
                    continue
                if all(finished.get(d) for d in step.depends_on):
                    started = time.time()
                    try:
                        if step_runner:
                            out = step_runner(step)
                            step.output_uri = out if isinstance(out, str) else None
                        step.status = "completed"
                    except Exception as e:
                        step.status = "failed"
                        step.params["_error"] = str(e)
                    step.duration_seconds = round(time.time() - started, 3)
                    finished[step.name] = step.status == "completed"
                    results.append({"step": step.name, "status": step.status,
                                    "duration_seconds": step.duration_seconds})
                    progress = True
            if not progress:
                break
        pipe.status = "completed" if all(s.status == "completed" for s in pipe.steps) else "partial"
        pipe.finished_at = time.time()
        return {"pipeline_id": pipeline_id, "status": pipe.status,
                "step_results": results,
                "total_duration_seconds": round(pipe.finished_at - pipe.created_at, 3)}

    def get_pipeline(self, pipeline_id: str) -> Optional[Dict[str, Any]]:
        pipe = self._pipelines.get(pipeline_id)
        return None if not pipe else {
            "id": pipe.id, "name": pipe.name, "status": pipe.status,
            "created_at": pipe.created_at, "finished_at": pipe.finished_at,
            "steps": [asdict(s) for s in pipe.steps],
        }

    def stats(self) -> Dict[str, Any]:
        return {"pipelines": len(self._pipelines)}


# Purpose: Define the class `DeploymentOrchestrator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class DeploymentOrchestrator:
    """Canary / blue-green / shadow deployment strategies."""

    STRATEGIES = ("canary", "blue_green", "shadow", "rolling")

    def __init__(self) -> None:
        self._deployments: Dict[str, Dict[str, Any]] = {}

    def deploy(self, name: str, model_uri: str, strategy: str = "canary",
               traffic_pct: int = 10, target: str = "production") -> Dict[str, Any]:
        if strategy not in self.STRATEGIES:
            raise ValueError(f"strategy must be one of {self.STRATEGIES}")
        did = f"dep_{uuid.uuid4().hex[:8]}"
        rec = {
            "id": did, "name": name, "model_uri": model_uri,
            "strategy": strategy, "traffic_pct": traffic_pct,
            "target": target, "status": "in_progress",
            "started_at": time.time(), "completed_at": None,
            "rollback_of": None,
        }
        self._deployments[did] = rec
        return rec

    def promote(self, deployment_id: str, traffic_pct: int = 100) -> Dict[str, Any]:
        d = self._deployments.get(deployment_id)
        if not d:
            raise KeyError(deployment_id)
        d["traffic_pct"] = traffic_pct
        d["status"] = "live"
        d["completed_at"] = time.time()
        return d

    def rollback(self, deployment_id: str) -> Dict[str, Any]:
        d = self._deployments.get(deployment_id)
        if not d:
            raise KeyError(deployment_id)
        rollback_id = f"dep_{uuid.uuid4().hex[:8]}"
        rb = {
            "id": rollback_id, "name": f"{d['name']}-rollback",
            "model_uri": d.get("rollback_of") or "<previous-stable>",
            "strategy": "blue_green", "traffic_pct": 100,
            "target": d["target"], "status": "live",
            "started_at": time.time(), "completed_at": time.time(),
            "rollback_of": deployment_id,
        }
        self._deployments[rollback_id] = rb
        d["status"] = "rolled_back"
        return rb

    def stats(self) -> Dict[str, Any]:
        live = sum(1 for d in self._deployments.values() if d["status"] == "live")
        return {"total": len(self._deployments), "live": live}


# Purpose: Define the function `stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def stats() -> Dict[str, Any]:
    return {
        "tracker": "ExperimentTracker (MLflow / W&B / Vertex compatible)",
        "registry": "ModelRegistry (MLflow / Vertex / SageMaker compatible)",
        "feature_store": "FeatureStore (Feast / Vertex compatible)",
        "pipeline_orchestrator": "PipelineOrchestrator (KFP / Airflow / Vertex compatible)",
        "deployment_orchestrator": "DeploymentOrchestrator (canary / blue_green / shadow / rolling)",
        "end_to_end": True,
    }
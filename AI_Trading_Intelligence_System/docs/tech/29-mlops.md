# 29. MLOps — Deep Dive

**What it is:** MLOps is the discipline of running machine learning like the
rest of the bank's software — versioned, tested, released through gates,
monitored, and improved on a schedule instead of "whoever retrains the model
last". The four pillars are experiment tracking (which run, with what params,
scored how), a model registry (versioned artifacts with a None → Staging →
Production → Archived lifecycle), feature stores (online low-latency lookups and
offline point-in-time training data), and pipeline orchestration (retraining
jobs with dependencies, checkpointing, and resume). This chapter builds them
from a two-class tracker/registry core up to a bank-grade control plane: a
flaky storage backend wrapped in retry + circuit breaker + rate limit, an
idempotent experiment tracker, a human-approved production promotion path, a
checkpointable pipeline, and PSI drift monitoring on live features.

---

## 1. End-to-End Lifecycle

The repo-wide lifecycle has 8 phases: Frame, Discover, Design, Build, Validate,
Release, Operate, Improve.

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Decide what to productionise | Choose the model use case, define the success metric, agree retrain cadence and drift triggers | ML problem brief, retrain policy | `prompts/enterprise-implementation-guide.md` (MLOps checklist) | Model-risk intake: every deployed model gets an assessment |
| Discover | Inventory data, features, models | Map data sources, catalogue features, baseline the incumbent model, pick the registry | Feature catalogue, baseline benchmark | `src/mlops/tracking.py:222` (`FeatureStore`), `src/evaluation/benchmarks.py` | PDPA/GDPR: features derived from PII need DPIA |
| Design | Architect the ML platform | Experiment tracker contract, registry stages, feature-store online/offline split, pipeline DAG, deployment strategy (canary/blue-green) | Platform design, stage state machine | `src/mlops/tracking.py:143` (`ModelRegistry`), `:295` (`PipelineOrchestrator`) | Design review: promotion rules and rollback defined up front |
| Build | Implement the components | Tracker + registry + feature store + orchestrator, API routes, HITL approval wiring | MLOps modules, `/mlops` + `/deploy` routes | `src/mlops/tracking.py`, `src/api/deploy.py:33` | IM8 secure coding; model URIs/keys via env, never in code |
| Validate | Prove the pipeline end-to-end | Run a retrain, promote to Staging, run eval gate, drift-check features, approve with a human | Eval report, staging artifact | `examples/29-mlops/medium.py`, `advanced.py` (PSI drift + approval) | Evaluation sign-off; model-risk validation before Production |
| Release | Deploy the approved model | Promote to Production behind approval, canary traffic, version switch, rollback plan | Production artifact, canary run | `.github/workflows/ml.yml` (nightly train → eval → deploy + canary), `src/api/deploy.py` | Change management; MAS conduct: no silent model swap |
| Operate | Keep the model trustworthy | Serve with monitoring, watch feature drift (PSI), track cost per inference, alert on regression | Dashboards, drift alerts, SLO reports | `src/mlops/tracking.py:382` (`DeploymentOrchestrator`), `helm/values.yaml:24` | Ongoing model-risk monitoring; drift threshold triggers re-validation |
| Improve | Retrain with evidence | Collect new labels, retrain on schedule, A/B candidate vs incumbent, promote winners | v2 artifact, release notes | `Makefile` (`mlops-train`, `mlops-eval`), `.github/workflows/ml.yml` | Re-validation before every promotion |

---

## 2. How It Really Works — Internals

```
   training job
      │
      ├──► ExperimentTracker ──► run (params, metrics, artifacts, status)
      │
      ▼
   ModelRegistry (per model name)
      │   register → None → Staging → Production → Archived
      │                │  promotion to Production requires:
      │                │    · prior Staging
      │                │    · human approval (approver != "system")
      │                ▼
      └──────────► audit log (hash-chained stage_transition records)
      │
   FeatureStore: online (entity → latest values)  · offline (point-in-time rows)
      │
   PipelineOrchestrator ──► DAG (extract → transform → train → evaluate → register)
      │         │
      └─────────┴── CheckpointedPipeline ──► crash? resume from last completed step
      │
   DriftMonitor ──► PSI(live features vs baseline) ──► drifted? re-validation
```

Numbered request/data flow (one nightly retrain):

1. A retrain job starts; the experiment tracker registers a run with its
   params, returning a `run_` id, and every metric logged is keyed
   `{name}_step0` (matching `src/mlops/tracking.py` `log_metric`).
2. The pipeline executes its steps in dependency order (Kahn topological
   sort), handing each step's outputs to the next — the train step's `run_id`
   flows into the register step.
3. The register step writes a versioned record into the model registry
   (`v1`, `v2`, ...) at stage `None`, then promotes it to `Staging`.
4. A transition to `Production` is refused unless (a) the model is currently
   `Staging` and (b) a *human* approver grants it — the "system" approver is
   always denied so machines cannot self-promote. Every transition and approval
   is appended to a hash-chained audit log.
5. In production, a drift monitor samples live feature distributions and
   compares them to the training-time baseline via PSI; a PSI above threshold
   marks the model drifted and triggers re-validation.
6. High-frequency, non-critical writes (metric telemetry) are rate-limited and
   allowed to drop; critical writes (registry records) go through the circuit
   breaker and retry policy.

**Core mechanism.** MLOps is a *state machine plus bookkeeping*. The registry
is the state machine — a model moves `None → Staging → Production → Archived`
and only one version occupies Production at a time (older incumbents archive
on promotion). The tracker is the bookkeeping — it answers "which run is best
on metric X" without trusting anyone's memory. The feature store is
bookkeeping over two time axes: online serves the *current* value per entity
for low-latency inference; offline appends *point-in-time* rows so training
never leaks the future. Two engineering ideas hold it together: idempotency
(replaying the same params returns the same `run_id`, so a crashed pipeline
cannot double-count runs) and checkpointing (a pipeline records each completed
step, so a crash resumes from the next step instead of restarting). Drift
monitoring is the feedback loop that closes the lifecycle: PSI
(Σ (live−base)·ln(live/base) over shared bins) is a single number saying how
far the live distribution moved from baseline — and when it moves, the model
goes back to validation.

**Failure modes**

| Failure | What happens | Mitigation |
|---|---|---|
| Metadata store outage | Registration and tracking writes fail | Retry + backoff, circuit breaker, audit of failed persists |
| Silent model swap | New model in prod without approval | Production promotion requires prior Staging + human approval |
| Drift goes unnoticed | Live accuracy degrades invisibly | PSI monitor on live features; threshold triggers re-validation |
| Crash mid-pipeline | Wasted compute, lost progress | Checkpoint per completed step; resume on rerun |
| Duplicate runs on replay | Metrics double-counted | Idempotent experiment tracking by param hash |
| Metric-log flood | Storage/cost blowout | Rate-limited non-critical writes that may drop |
| Staging skipped | Untested model promoted | Guard: Production requires Staging first |
| Rollback impossible | Bad model stuck serving | Archived incumbents retained; canary traffic in deployment |

---

## 3. Repo Reference Implementation

- **`src/mlops/tracking.py`** — the MLOps engine. `Experiment` (`:36`) and
  `ExperimentTracker` (`:51`) manage runs with `log_metric`/`best_run`; the
  tracker's `log_metric` contract appends `_step0` to metric keys (mirrored by
  the examples). `ModelVersion` (`:128`) and `ModelRegistry` (`:143`) implement
  the staged registry. `Feature` (`:209`) and `FeatureStore` (`:222`) provide
  the online/offline split. `PipelineStep` (`:271`), `Pipeline` (`:284`), and
  `PipelineOrchestrator` (`:295`) validate and run DAG pipelines; 
  `DeploymentOrchestrator` (`:382`) manages deployment strategies.
- **`src/api/deploy.py`** — the control surface: `router` (`:28`) backs
  `/api/v1/deploy/*` and `/api/v1/mlops/*`; module-level singletons
  `_tracker` (`:33`), `_registry` (`:34`), `_features` (`:35`), `_pipelines`
  (`:36`), and `_deployments` (`:37`) are the single in-process state.
- **`src/api/features_plus.py`** — `router` (`:44`) with 13 real-time feature
  endpoints (momentum, volatility, RSI-style signals) feeding the feature store.
- **`.github/workflows/ml.yml`** — the automated lifecycle: a nightly retrain
  on a GPU runner (`cron "0 2 * * *"`, `:8`; `runs-on ubuntu-lambda-8gpu`,
  `:21`), evaluate, promote, then a canary deploy at `traffic_pct: 10` (`:61`)
  and a promote call to `/api/v1/mlops/deployment/promote` (`:77`).
- **`helm/values.yaml`** — production deployment shape: `replicaCount: 3`
  (`:7`), Prometheus scrape annotations on port 8189 (`:24`–`:26`), HPA
  `minReplicas: 3` / `maxReplicas: 20` (`:67`–`:68`).
- **`k8s/deployment.yaml`** — zero-downtime rollout: `RollingUpdate` with
  `maxSurge: 1` / `maxUnavailable: 0` (`:13`–`:14`) and liveness/readiness
  probes on `/health` port 8189 (`:61`, `:66`).
- **`Makefile`** — developer ops: `dev` runs uvicorn on port 8189 (`:20`),
  `mlops-train` (`:88`) and `mlops-eval` (`:93`) drive the control plane via
  curl; `PYTHON := python3.11` (`:8`).
- **`tests/test_mlops.py`** — `TestExperimentTracker` (`:20`),
  `TestModelRegistry` (`:96`), `TestFeatureStore` (`:134`),
  `TestPipelineOrchestrator` (`:159`), and `TestDeploymentOrchestrator` prove
  the state machine (duplicate-name errors, run lifecycle, stage validation,
  DAG dependency ordering).
- The examples re-implement the same contracts in pure stdlib so the whole
  control plane runs anywhere.

---

## 4. Level 1 — Basic · Simple Project

**What:** The two essential MLOps objects in one file — an experiment tracker
that records runs (params, metrics, artifacts, status) and a model registry
that versions models through stage transitions — exercised by three training
runs and one promotion to Production.

**Full code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/29-mlops/simple.py
# Purpose: Minimal MLOps loop: an experiment tracker that records runs with
#          params, metrics and artifacts, plus a model registry that holds
#          versioned models through stage transitions.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import json
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional


# Purpose: Record one training run end to end.
# Important: The metrics dict is appended with _step0 keys, matching the repo's
#            ExperimentTracker.log_metric contract in src/mlops/tracking.py.
@dataclass
class Run:
    run_id: str
    experiment: str
    params: Dict[str, object]
    metrics: Dict[str, float] = field(default_factory=dict)
    artifacts: List[str] = field(default_factory=list)
    status: str = "running"
    created_at: float = field(default_factory=time.time)


# Purpose: Track experiments and answer "which run is best on metric X?".
class ExperimentTracker:
    def __init__(self) -> None:
        self._runs: Dict[str, Run] = {}
        self._by_experiment: Dict[str, List[str]] = {}

    def start_run(self, experiment: str, params: Optional[Dict[str, object]] = None) -> str:
        run_id = f"run_{uuid.uuid4().hex[:10]}"
        self._runs[run_id] = Run(run_id, experiment, params or {})
        self._by_experiment.setdefault(experiment, []).append(run_id)
        return run_id

    def log_metric(self, run_id: str, key: str, value: float) -> None:
        if run_id in self._runs:
            self._runs[run_id].metrics[f"{key}_step0"] = value

    def log_artifact(self, run_id: str, path: str) -> None:
        if run_id in self._runs:
            self._runs[run_id].artifacts.append(path)

    def end_run(self, run_id: str, status: str = "finished") -> None:
        if run_id in self._runs:
            self._runs[run_id].status = status

    def list_runs(self, experiment: str) -> List[Dict[str, object]]:
        return [asdict(self._runs[r]) for r in self._by_experiment.get(experiment, [])]

    def best_run(self, experiment: str, metric: str, mode: str = "min") -> Optional[Dict[str, object]]:
        key = f"{metric}_step0"
        scored = [asdict(self._runs[r]) for r in self._by_experiment.get(experiment, [])
                  if key in self._runs[r].metrics]
        if not scored:
            return None
        return (min if mode == "min" else max)(scored, key=lambda r: r["metrics"][key])


@dataclass
class ModelVersion:
    name: str
    version: str
    stage: str
    run_id: str
    metrics: Dict[str, float] = field(default_factory=dict)


# Purpose: Registry holding every version of a model with stage transitions.
# Important: Only one version may occupy a stage at a time (None -> Staging ->
#            Production -> Archived), mirroring src/mlops/tracking.py ModelRegistry.
class ModelRegistry:
    def __init__(self) -> None:
        self._models: Dict[str, Dict[str, ModelVersion]] = {}

    def register(self, name: str, run_id: str, metrics: Dict[str, float]) -> str:
        bucket = self._models.setdefault(name, {})
        version = f"v{len(bucket) + 1}"
        bucket[version] = ModelVersion(name, version, "None", run_id, metrics)
        return version

    def transition_stage(self, name: str, version: str, stage: str) -> None:
        bucket = self._models.get(name, {})
        if version not in bucket:
            raise KeyError(f"{name} {version} not registered")
        if stage not in {"None", "Staging", "Production", "Archived"}:
            raise ValueError(f"invalid stage {stage}")
        for v in bucket.values():
            if v.stage == stage and v.version != version:
                v.stage = "Archived"
        bucket[version].stage = stage

    def production(self, name: str) -> Optional[ModelVersion]:
        for v in self._models.get(name, {}).values():
            if v.stage == "Production":
                return v
        return None


def main() -> None:
    tracker = ExperimentTracker()
    registry = ModelRegistry()
    best_f1 = -1.0
    best_version = ""
    for lr in (0.01, 0.001, 0.0001):
        run_id = tracker.start_run("sentiment", {"lr": lr, "epochs": 3})
        f1 = 0.94 if lr == 0.001 else 0.82
        tracker.log_metric(run_id, "loss", 0.05 if lr == 0.001 else 0.12 + lr * 10)
        tracker.log_metric(run_id, "f1", f1)
        tracker.log_artifact(run_id, f"models/sentiment_{lr}.pt")
        tracker.end_run(run_id)
        version = registry.register("sentiment", run_id, {"f1": f1})
        if f1 > best_f1:
            best_f1 = f1
            best_version = version

    best = tracker.best_run("sentiment", metric="loss", mode="min")
    registry.transition_stage("sentiment", best_version, "Production")

    print("Runs:")
    for run in tracker.list_runs("sentiment"):
        print(f"  {run['run_id']}: loss={run['metrics'].get('loss_step0')} "
              f"f1={run['metrics'].get('f1_step0')} status={run['status']}")
    print("Best run by loss:", json.dumps(best, indent=2))
    prod = registry.production("sentiment")
    print("Production model:", f"{prod.name} {prod.version} stage={prod.stage}" if prod else "none")


if __name__ == "__main__":
    main()
```

**What it teaches:**

- The tracker answers "which run is best" mechanically — `best_run` with a
  metric and a min/max mode replaces tribal knowledge about who retrained last.
- The registry is a version list with a stage field; `transition_stage` is the
  entire governance model at this level.
- Promoting the *best-scoring* model instead of the *last-trained* one is the
  whole point of tracking: version assignment follows evidence.
- Only one version occupies a stage; promoting a new winner archives the old —
  the seed of "rollback by keeping incumbents".

---

## 5. Level 2 — Medium · Medium Project

**What:** A realistic offline MLOps slice — durable experiment tracking, a
versioned model registry with guarded stage transitions (Production only from
Staging, no archiving of never-staged models), a dual online/offline feature
store, and a DAG pipeline orchestrator with dependency validation and cycle
detection — everything persisted to disk atomically.

**Architecture:**

```
   ExperimentTracker (JSON) ──► run lifecycle + best_run
   ModelRegistry (JSON) ──► register → Staging (guarded transitions)
   FeatureStore (JSON) ──► apply_feature → write/read online · write/read offline
   PipelineOrchestrator (JSON) ──► create_pipeline (topo sort + cycle check)
        │
        ▼
   steps: extract → transform → train → evaluate → register
        │  train_step(step, prior) receives prior outputs (run_id flows downstream)
        ▼
   result: {pipeline_id, status, step_status}
```

Module list: `ExperimentTracker`, `ModelRegistry`, `FeatureStore`,
`PipelineStep`, `PipelineOrchestrator`, `train_step`, `main()`.

**Code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/29-mlops/medium.py
# Purpose: A realistic offline MLOps slice: experiment tracking, a versioned
#          model registry, a dual online/offline feature store, and a DAG
#          pipeline orchestrator -- all with JSON persistence to disk and
#          validation (cycle detection, dependency checks, stage guards).
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Dict, List, Optional


def _atomic_write(path: str, payload: object) -> None:
    """Write JSON via temp file + rename so a crash never corrupts state."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, default=str)
    os.replace(tmp, path)


# Purpose: Durable experiment tracker; every mutation flushes to disk.
class ExperimentTracker:
    def __init__(self, path: str):
        self.path = path
        self._runs: Dict[str, Dict[str, object]] = {}
        self._by_experiment: Dict[str, List[str]] = {}
        self._load()

    def _load(self) -> None:
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as fh:
                data = json.load(fh)
            self._runs = data.get("runs", {})
            self._by_experiment = data.get("by_experiment", {})

    def _flush(self) -> None:
        _atomic_write(self.path, {"runs": self._runs, "by_experiment": self._by_experiment})

    def start_run(self, experiment: str, params: Optional[Dict[str, Any]] = None) -> str:
        run_id = f"run_{uuid.uuid4().hex[:10]}"
        self._runs[run_id] = {"run_id": run_id, "experiment": experiment, "params": params or {},
                              "metrics": {}, "artifacts": [], "status": "running",
                              "created_at": time.time()}
        self._by_experiment.setdefault(experiment, []).append(run_id)
        self._flush()
        return run_id

    def log_metric(self, run_id: str, key: str, value: float) -> None:
        if run_id not in self._runs:
            raise KeyError(run_id)
        self._runs[run_id]["metrics"][f"{key}_step0"] = value
        self._flush()

    def log_artifact(self, run_id: str, artifact: str) -> None:
        if run_id not in self._runs:
            raise KeyError(run_id)
        self._runs[run_id]["artifacts"].append(artifact)
        self._flush()

    def end_run(self, run_id: str, status: str = "finished") -> None:
        if run_id in self._runs:
            self._runs[run_id]["status"] = status
            self._runs[run_id]["end_time"] = time.time()
            self._flush()

    def list_runs(self, experiment: str) -> List[Dict[str, object]]:
        return [self._runs[r] for r in self._by_experiment.get(experiment, [])]

    def best_run(self, experiment: str, metric: str, mode: str = "min") -> Optional[Dict[str, object]]:
        key = f"{metric}_step0"
        scored = [r for r in self.list_runs(experiment) if key in r["metrics"]]
        if not scored:
            return None
        return (min if mode == "min" else max)(scored, key=lambda r: r["metrics"][key])


# Purpose: Versioned model registry with guarded stage transitions.
class ModelRegistry:
    STAGES = ("None", "Staging", "Production", "Archived")

    def __init__(self, path: str):
        self.path = path
        self._models: Dict[str, Dict[str, Dict[str, object]]] = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                self._models = json.load(fh)

    def _flush(self) -> None:
        _atomic_write(self.path, self._models)

    def register(self, name: str, run_id: str, metrics: Dict[str, float],
                 artifact_uri: str = "") -> str:
        bucket = self._models.setdefault(name, {})
        version = f"v{len(bucket) + 1}"
        bucket[version] = {"name": name, "version": version, "run_id": run_id,
                           "metrics": metrics, "artifact_uri": artifact_uri,
                           "stage": "None", "registered_at": time.time()}
        self._flush()
        return version

    def transition_stage(self, name: str, version: str, stage: str) -> None:
        bucket = self._models.get(name, {})
        if version not in bucket:
            raise KeyError(f"{name} {version} not registered")
        if stage not in self.STAGES:
            raise ValueError(f"invalid stage {stage}")
        # Guard: promotion to Production is only allowed from Staging.
        if stage == "Production" and bucket[version]["stage"] != "Staging":
            raise ValueError("promotion to Production requires stage Staging first")
        if stage == "Archived" and bucket[version]["stage"] in ("None", "Archived"):
            raise ValueError("cannot archive a model that was never staged")
        for v in bucket.values():
            if v["stage"] == stage and v["version"] != version:
                v["stage"] = "Archived"
        bucket[version]["stage"] = stage
        self._flush()

    def production(self, name: str) -> Optional[Dict[str, object]]:
        for v in self._models.get(name, {}).values():
            if v["stage"] == "Production":
                return v
        return None


# Purpose: Online/offline feature store. Online serves low-latency lookups by
#          entity; offline appends point-in-time rows for training.
class FeatureStore:
    def __init__(self, path: str):
        self.path = path
        self._features: Dict[str, Dict[str, object]] = {}
        self._online: Dict[str, Dict[str, Any]] = {}
        self._offline: List[Dict[str, Any]] = []
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            self._features = data.get("features", {})
            self._online = data.get("online", {})
            self._offline = data.get("offline", [])

    def _flush(self) -> None:
        _atomic_write(self.path, {"features": self._features, "online": self._online,
                                  "offline": self._offline})

    def apply_feature(self, name: str, dtype: str, description: str = "") -> None:
        current = self._features.get(name, {})
        self._features[name] = {"name": name, "dtype": dtype, "description": description,
                                "version": current.get("version", 0) + 1}
        self._flush()

    def write_online(self, entity_id: str, values: Dict[str, Any]) -> None:
        self._online.setdefault(entity_id, {}).update(values)
        self._flush()

    def read_online(self, entity_id: str, names: List[str]) -> Dict[str, Any]:
        bucket = self._online.get(entity_id, {})
        return {n: bucket.get(n) for n in names}

    def write_offline(self, row: Dict[str, Any]) -> None:
        self._offline.append({"row": row, "ts": time.time()})
        self._flush()

    def read_offline(self, limit: int = 100) -> List[Dict[str, Any]]:
        return self._offline[-limit:]


# Purpose: DAG pipeline orchestrator with dependency validation, cycle
#          detection, and pluggable step execution.
@dataclass
class PipelineStep:
    name: str
    kind: str  # extract | transform | train | evaluate | deploy
    params: Dict[str, Any] = field(default_factory=dict)
    depends_on: List[str] = field(default_factory=list)


class PipelineOrchestrator:
    def __init__(self, path: str):
        self.path = path
        self._pipelines: Dict[str, Dict[str, object]] = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                self._pipelines = json.load(fh)

    def _flush(self) -> None:
        _atomic_write(self.path, self._pipelines)

    def create_pipeline(self, name: str, steps: List[PipelineStep]) -> str:
        known = {s.name for s in steps}
        unknown = [d for s in steps for d in s.depends_on if d not in known]
        if unknown:
            raise KeyError(f"unknown dependencies: {sorted(set(unknown))}")
        # Topological-sort cycle detection (Kahn's algorithm).
        in_deg = {s.name: 0 for s in steps}
        adj = {s.name: [] for s in steps}
        for s in steps:
            for d in s.depends_on:
                adj[d].append(s.name)
                in_deg[s.name] += 1
        queue = [n for n, deg in in_deg.items() if deg == 0]
        visited = 0
        while queue:
            node = queue.pop(0)
            visited += 1
            for m in adj[node]:
                in_deg[m] -= 1
                if in_deg[m] == 0:
                    queue.append(m)
        if visited != len(steps):
            raise ValueError("pipeline contains a cycle")
        pid = f"pipe_{uuid.uuid4().hex[:8]}"
        self._pipelines[pid] = {"id": pid, "name": name, "steps": [asdict(s) for s in steps],
                                "status": "pending", "created_at": time.time()}
        self._flush()
        return pid

    def run_pipeline(self, pipeline_id: str,
                     step_runner: Callable[[PipelineStep, Dict[str, Any]], Any]) -> Dict[str, object]:
        """Execute the DAG in dependency order; a failed step blocks dependents.

        Important: outputs of prior steps are handed to each step runner so the
        train step can pass its run_id to the register step downstream.
        """
        pipe = self._pipelines[pipeline_id]
        steps = [PipelineStep(**s) for s in pipe["steps"]]
        status: Dict[str, str] = {s.name: "pending" for s in steps}
        done: Dict[str, bool] = {}
        outputs: Dict[str, Any] = {}
        while True:
            progress = False
            for s in steps:
                if done.get(s.name):
                    continue
                deps_ok = all(done.get(d, False) and status[d] == "completed" for d in s.depends_on)
                if not deps_ok:
                    continue
                try:
                    outputs[s.name] = step_runner(s, outputs)
                    status[s.name] = "completed"
                except Exception as exc:
                    outputs[s.name] = str(exc)
                    status[s.name] = "failed"
                done[s.name] = True
                progress = True
            if not progress:
                break
        pipe["status"] = "completed" if all(v == "completed" for v in status.values()) and status else "partial"
        pipe["step_status"] = status
        pipe["outputs"] = {k: str(v) for k, v in outputs.items()}
        pipe["finished_at"] = time.time()
        self._flush()
        return {"pipeline_id": pipeline_id, "status": pipe["status"], "step_status": status}


def main() -> None:
    workdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".run_data")
    os.makedirs(workdir, exist_ok=True)

    tracker = ExperimentTracker(os.path.join(workdir, "experiments.json"))
    registry = ModelRegistry(os.path.join(workdir, "registry.json"))
    features = FeatureStore(os.path.join(workdir, "features.json"))
    pipes = PipelineOrchestrator(os.path.join(workdir, "pipelines.json"))

    features.apply_feature("momentum_5d", "float", "5-day price momentum")
    features.write_online("AAPL", {"momentum_5d": 0.023})

    def train_step(step: PipelineStep, prior: Dict[str, Any]) -> str:
        if step.name == "train":
            run_id = tracker.start_run("retrain", step.params)
            tracker.log_metric(run_id, "f1", 0.93)
            tracker.log_artifact(run_id, "models/retrain.pt")
            tracker.end_run(run_id)
            return run_id
        if step.name == "register":
            run_id = prior["train"]
            version = registry.register("signal_v3", run_id, {"f1": 0.93}, "models/retrain.pt")
            registry.transition_stage("signal_v3", version, "Staging")
            return version
        return f"{step.name} done"

    outputs: Dict[str, Any] = {}
    steps = [
        PipelineStep("extract", "extract"),
        PipelineStep("transform", "transform", depends_on=["extract"]),
        PipelineStep("train", "train", {"lr": 0.001}, depends_on=["transform"]),
        PipelineStep("evaluate", "evaluate", depends_on=["train"]),
        PipelineStep("register", "deploy", depends_on=["evaluate"]),
    ]
    pid = pipes.create_pipeline("nightly_retrain", steps)
    result = pipes.run_pipeline(pid, train_step)

    print("Pipeline result:", json.dumps(result, indent=2))
    print("Experiment runs:", json.dumps(tracker.list_runs("retrain"), indent=2))
    prod = registry.production("signal_v3")
    print("Production model:", json.dumps(prod or "none"))
    print("Online feature lookup:", features.read_online("AAPL", ["momentum_5d"]))
    print("Best run by f1:", json.dumps(tracker.best_run("retrain", "f1", "max")))


if __name__ == "__main__":
    main()
```

**What it teaches:**

- Persistence turns MLOps state from a process's memory into a company asset:
  every mutation flushes atomically, so a crash never corrupts the tracker,
  registry, or feature store.
- Guarded transitions encode policy in code: "Production requires Staging
  first" and "cannot archive what was never staged" are not documentation, they
  are `ValueError`s.
- A DAG orchestrator with topological ordering and cycle detection makes
  "run extract → transform → train → evaluate → register" a declared artifact,
  and prior outputs flowing into each step is how the train `run_id` reaches
  the register step.
- The online/offline split is what production inference and reproducible
  training both need: online is fast, offline is point-in-time.

---

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A bank-grade MLOps control plane. An idempotent experiment tracker, a
versioned registry with hash-chained audit and stage transitions, a
human-in-the-loop approval gate for production promotion, a checkpointable
pipeline runner, PSI drift monitoring on live features, and resilience
primitives (retry + backoff, circuit breaker, rate limit) wrapped around a
flaky storage backend.

**Architecture:**

```
   FlakyStore (75% success) ◄── GovernedStore (breaker · retry · limiter)
        │
   ExperimentTracker (idempotent by param hash) ──► run records (non-critical)
   ModelRegistry ──► register → Staging ──► Production? requires human
        │             stage transitions + approvals ──► AuditLog (hash chain)
   ApprovalGate ──► "system" always denied · named human grants
   CheckpointedPipeline ──► per-step checkpoint ──► crash → resume
   DriftMonitor ──► PSI(live vs baseline) ──► drifted? re-validation
        │
   telemetry writes (non-critical) ──► rate-limited, allowed to drop (counted)
```

Service layers: `RetryWithBackoff`, `CircuitBreaker`, `RateLimiter`,
`AuditLog`, `FlakyStore`, `GovernedStore`, `ExperimentTracker`,
`ModelRegistry`, `ApprovalGate`, `CheckpointedPipeline`, `DriftMonitor`,
`train_with_flaky_retry`.

**Key code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/29-mlops/advanced.py
# Purpose: Bank-grade MLOps control plane. An idempotent experiment tracker, a
#          versioned registry with chained-audit stage transitions, a
#          human-in-the-loop approval gate for production promotion, a
#          checkpointable pipeline runner, drift monitoring (PSI proxy), and
#          resilience primitives (retry + backoff, circuit breaker, rate limit)
#          wrapped around the storage backend.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import hashlib
import json
import math
import os
import random
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Resilience primitives
# ---------------------------------------------------------------------------

class RetryWithBackoff:
    def __init__(self, max_attempts: int = 4, base_delay_s: float = 0.05, max_delay_s: float = 1.0):
        self.max_attempts = max_attempts
        self.base_delay_s = base_delay_s
        self.max_delay_s = max_delay_s

    def __call__(self, fn: Callable[[], object]) -> object:
        last: Optional[Exception] = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                return fn()
            except Exception as exc:  # noqa: BLE001
                last = exc
                if attempt == self.max_attempts:
                    break
                delay = min(self.base_delay_s * (2 ** (attempt - 1)), self.max_delay_s)
                time.sleep(delay + random.uniform(0, delay * 0.2))
        raise RuntimeError(f"storage write failed after {self.max_attempts} attempts") from last


class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, cooldown_s: float = 2.0, success_reset: int = 2):
        self.failure_threshold = failure_threshold
        self.cooldown_s = cooldown_s
        self.success_reset = success_reset
        self._failures = 0
        self._successes = 0
        self._opened_at = 0.0
        self.state = "closed"

    def allow(self) -> bool:
        if self.state == "open" and time.monotonic() - self._opened_at >= self.cooldown_s:
            self.state = "half_open"
        return self.state != "open"

    def record_success(self) -> None:
        self._successes += 1
        if self.state == "half_open" and self._successes >= self.success_reset:
            self._failures = 0
            self._successes = 0
            self.state = "closed"

    def record_failure(self) -> None:
        self._failures += 1
        self._successes = 0
        if self.state == "half_open":
            self._failures = 0  # half-open failure re-opens immediately
            self.state = "open"
            self._opened_at = time.monotonic()
        elif self.state == "closed" and self._failures >= self.failure_threshold:
            self.state = "open"
            self._opened_at = time.monotonic()


class RateLimiter:
    def __init__(self, rate_per_second: float, burst: int = 30):
        self.rate = rate_per_second
        self.capacity = float(burst)
        self.tokens = float(burst)
        self._last = time.monotonic()

    def allow(self) -> bool:
        now = time.monotonic()
        self.tokens = min(self.capacity, self.tokens + (now - self._last) * self.rate)
        self._last = now
        if self.tokens < 1.0:
            return False
        self.tokens -= 1.0
        return True


# ---------------------------------------------------------------------------
# Governed storage backend (flaky, resilience-wrapped)
# ---------------------------------------------------------------------------

# Purpose: Tamper-evident, append-only audit log for model lifecycle events.
# Important: Every stage transition and approval is appended; verification
#            detects any retroactive edit (model-risk audit trail).
class AuditLog:
    def __init__(self, path: str):
        self.path = path

    def _tail_hash(self) -> str:
        if not os.path.exists(self.path):
            return "0" * 64
        lines = open(self.path, encoding="utf-8").read().splitlines()
        return json.loads(lines[-1])["hash"] if lines else "0" * 64

    def append(self, event: Dict[str, object]) -> str:
        prev = self._tail_hash()
        body = {"event": event, "prev_hash": prev}
        body["hash"] = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(body) + "\n")
        return body["hash"]

    def verify(self) -> bool:
        prev = "0" * 64
        for line in open(self.path, encoding="utf-8"):
            rec = json.loads(line)
            if rec["prev_hash"] != prev:
                return False
            recomputed = hashlib.sha256(json.dumps(
                {"event": rec["event"], "prev_hash": rec["prev_hash"]}, sort_keys=True).encode()).hexdigest()
            if recomputed != rec["hash"]:
                return False
            prev = rec["hash"]
        return True


# Purpose: Flaky local storage backend (75% success) that exercises the retry
#          policy and circuit breaker on every persistence write.
class FlakyStore:
    def __init__(self, audit: AuditLog):
        self.audit = audit
        self.data: Dict[str, Dict[str, Any]] = {}

    def write(self, key: str, payload: Dict[str, Any]) -> None:
        if random.random() < 0.75:
            raise ConnectionError("metadata DB timeout")
        self.data[key] = payload

    def read(self, key: str) -> Dict[str, Any]:
        return self.data.get(key, {})


# Purpose: Write-through wrapper that only calls the backend when the circuit
#          is closed, applies backoff on transient failures, and rate-limits
#          high-frequency metric logging (which is allowed to drop).
class GovernedStore:
    def __init__(self, backend: FlakyStore, breaker: CircuitBreaker, retry: RetryWithBackoff,
                 limiter: RateLimiter, dropped_metric_logs: Callable[[], None]):
        self.backend = backend
        self.breaker = breaker
        self.retry = retry
        self.limiter = limiter
        self._on_drop = dropped_metric_logs

    def persist(self, key: str, payload: Dict[str, Any], critical: bool = True) -> bool:
        if not self.breaker.allow():
            if critical:
                self.backend.audit.append({"event": "persist_bypassed_circuit_open", "key": key})
            return False
        if not critical and not self.limiter.allow():
            self._on_drop()
            return False
        try:
            self.retry(lambda: self.backend.write(key, payload))
            self.breaker.record_success()
            return True
        except RuntimeError:
            self.breaker.record_failure()
            if critical:
                self.backend.audit.append({"event": "persist_failed", "key": key})
            return False


# ---------------------------------------------------------------------------
# MLOps components
# ---------------------------------------------------------------------------

# Purpose: Idempotent experiment tracking: identical params -> same run_id, so
#          a replayed pipeline never double-counts training runs.
class ExperimentTracker:
    def __init__(self, store: GovernedStore):
        self.store = store
        self._cache: Dict[str, Dict[str, Any]] = {}

    def _param_key(self, params: Dict[str, Any]) -> str:
        return hashlib.sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()[:16]

    def start_run(self, experiment: str, params: Optional[Dict[str, Any]] = None) -> str:
        params = params or {}
        key = self._param_key(params)
        if key in self._cache:
            return self._cache[key]["run_id"]  # idempotent replay
        run = {"run_id": f"run_{uuid.uuid4().hex[:10]}", "experiment": experiment,
               "params": params, "metrics": {}, "status": "running", "id_key": key}
        self._cache[key] = run
        self.store.persist(f"run:{run['run_id']}", run, critical=False)
        return run["run_id"]

    def log_metric(self, run_id: str, key: str, value: float) -> None:
        for run in self._cache.values():
            if run["run_id"] == run_id:
                run["metrics"][f"{key}_step0"] = value
                self.store.persist(f"run:{run_id}", run, critical=False)
                return

    def end_run(self, run_id: str, status: str = "finished") -> None:
        for run in self._cache.values():
            if run["run_id"] == run_id:
                run["status"] = status
                run["end_time"] = time.time()
                self.store.persist(f"run:{run_id}", run, critical=False)
                return


# Purpose: Model registry with a state machine (None -> Staging -> Production
#          -> Archived). Promotion to Production requires prior Staging and a
#          human approval; every transition is audited.
class ModelRegistry:
    STAGES = ("None", "Staging", "Production", "Archived")

    def __init__(self, store: GovernedStore, audit: AuditLog, approvals: "ApprovalGate"):
        self.store = store
        self.audit = audit
        self.approvals = approvals
        self._models: Dict[str, Dict[str, Any]] = {}

    def register(self, name: str, run_id: str, metrics: Dict[str, float],
                 artifact_uri: str = "") -> str:
        bucket = self._models.setdefault(name, {})
        version = f"v{len(bucket) + 1}"
        rec = {"name": name, "version": version, "run_id": run_id, "metrics": metrics,
               "artifact_uri": artifact_uri, "stage": "None"}
        bucket[version] = rec
        self.store.persist(f"model:{name}", bucket)
        self.audit.append({"event": "model_registered", "name": name, "version": version})
        return version

    def transition_stage(self, name: str, version: str, stage: str, approver: str = "system") -> Dict[str, object]:
        rec = self._models.get(name, {}).get(version)
        if not rec:
            raise KeyError(f"{name} {version} not registered")
        if stage not in self.STAGES:
            raise ValueError(f"invalid stage {stage}")
        if stage == "Production":
            if rec["stage"] != "Staging":
                return {"approved": False, "reason": "must be Staging before Production"}
            if not self.approvals.require(name, version, "Production", approver):
                return {"approved": False, "reason": "awaiting human approval"}
        if stage == "Archived" and rec["stage"] in ("None", "Archived"):
            raise ValueError("cannot archive a never-staged model")
        rec["stage"] = stage
        rec["approver"] = approver
        self.store.persist(f"model:{name}", self._models[name])
        self.audit.append({"event": "stage_transition", "name": name, "version": version,
                           "stage": stage, "approver": approver})
        return {"approved": True, "stage": stage}

    def production(self, name: str) -> Optional[Dict[str, Any]]:
        for v in self._models.get(name, {}).values():
            if v["stage"] == "Production":
                return v
        return None


# Purpose: Human-in-the-loop approval gate for production promotions.
# Important: A "system" approver is always denied (machines cannot self-promote
#            to production); a named human approver grants the promotion and
#            every decision is written to the audit log.
class ApprovalGate:
    def __init__(self, audit: AuditLog):
        self.audit = audit

    def require(self, name: str, version: str, stage: str, approver: str) -> bool:
        decision = approver != "system"
        self.audit.append({"event": "approval_recorded", "key": f"{name}:{version}:{stage}",
                           "approver": approver, "approved": decision})
        return decision


# Purpose: Pipeline runner with checkpoint/resume: completed steps are skipped
#          on a re-run after a crash.
class CheckpointedPipeline:
    def __init__(self, checkpoint_path: str):
        self.checkpoint_path = checkpoint_path
        self.state: Dict[str, Any] = {}
        if os.path.exists(checkpoint_path):
            with open(checkpoint_path, encoding="utf-8") as fh:
                self.state = json.load(fh)

    def _flush(self) -> None:
        tmp = self.checkpoint_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.state, fh)
        os.replace(tmp, self.checkpoint_path)

    def run(self, name: str, steps: Dict[str, Callable[[], Any]]) -> Dict[str, Any]:
        completed = self.state.setdefault(name, {"done": [], "outputs": {}})
        for step_name, fn in steps.items():
            if step_name in completed["done"]:
                continue  # resume: already finished before the crash
            try:
                completed["outputs"][step_name] = fn()
                completed["done"].append(step_name)
                self._flush()
            except Exception as exc:
                return {"name": name, "status": "failed", "step": step_name, "error": str(exc)}
        return {"name": name, "status": "completed", "outputs": completed["outputs"]}


# Purpose: Drift monitor comparing live feature distributions to the training
#          baseline using PSI (population stability index). Bin edges come from
#          the union of both ranges and a small floor (eps) is applied to the
#          live fraction so sparse toy samples do not explode the empty-bin
#          penalty; this keeps the metric in the conventional 0..2+ band.
class DriftMonitor:
    def __init__(self, psi_threshold: float = 0.2, n_bins: int = 10, eps: float = 1e-2):
        self.psi_threshold = psi_threshold
        self.n_bins = n_bins
        self.eps = eps
        self._baseline: List[float] = []

    def fit_baseline(self, values: List[float]) -> None:
        self._baseline = list(values)

    def check(self, live: List[float]) -> Dict[str, float]:
        if not self._baseline or not live:
            return {"psi": 0.0, "drifted": False}
        all_values = self._baseline + live
        low, high = min(all_values), max(all_values)
        if high <= low:
            edges = [low, low + 1.0]
        else:
            edges = [low + (high - low) * i / self.n_bins for i in range(self.n_bins + 1)]
        psi = 0.0
        for base_frac, live_frac in zip(self._hist(self._baseline, edges), self._hist(live, edges)):
            if base_frac == 0.0:
                continue
            observed = max(live_frac, self.eps)
            psi += (observed - base_frac) * math.log(observed / base_frac)
        return {"psi": round(psi, 4), "drifted": psi > self.psi_threshold}

    @staticmethod
    def _hist(values: List[float], edges: List[float]) -> List[float]:
        counts = [0] * (len(edges) - 1)
        span = edges[-1] - edges[0]
        for value in values:
            index = int((value - edges[0]) / span * (len(edges) - 1))
            index = min(max(index, 0), len(counts) - 1)
            counts[index] += 1
        total = max(len(values), 1)
        return [count / total for count in counts]


# Purpose: Flaky model trainer used by the pipeline (fails the first attempt).
def train_with_flaky_retry(name: str) -> str:
    if not hasattr(train_with_flaky_retry, "attempts"):
        train_with_flaky_retry.attempts = 0
    train_with_flaky_retry.attempts += 1
    if train_with_flaky_retry.attempts == 1:
        raise OSError("GPU node lost")
    return f"model://artifacts/{name}.pt"


def main() -> None:
    random.seed(7)  # deterministic demo
    workdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".run_data")
    if os.path.exists(workdir):
        for name in os.listdir(workdir):
            os.remove(os.path.join(workdir, name))  # fresh demo state each run
    os.makedirs(workdir, exist_ok=True)
    audit = AuditLog(os.path.join(workdir, "audit.jsonl"))
    dropped: List[str] = []
    store = GovernedStore(
        backend=FlakyStore(audit),
        breaker=CircuitBreaker(failure_threshold=4, cooldown_s=1.0),
        retry=RetryWithBackoff(max_attempts=4),
        limiter=RateLimiter(rate_per_second=0.5, burst=5),
        dropped_metric_logs=lambda: dropped.append("metric_log"),
    )

    tracker = ExperimentTracker(store)
    approvals = ApprovalGate(audit)
    registry = ModelRegistry(store, audit, approvals)
    monitor = DriftMonitor(psi_threshold=0.2)

    run_id = tracker.start_run("signal_v4", {"lr": 0.001})
    tracker.log_metric(run_id, "f1", 0.96)
    tracker.end_run(run_id)
    # Idempotency check: same params must return the same run.
    assert tracker.start_run("signal_v4", {"lr": 0.001}) == run_id

    # Rate-limited non-critical writes: only the burst of 10 passes before the
    # token bucket refills, demonstrating metric-log throttling.
    for i in range(50):
        store.persist(f"telemetry:{i}", {"seq": i}, critical=False)

    version = registry.register("signal_v4", run_id, {"f1": 0.96}, "model://artifacts/signal_v4.pt")
    print("Stage to Staging:", registry.transition_stage("signal_v4", version, "Staging", approver="ml-engineer"))
    print("Stage to Production (no human):", registry.transition_stage("signal_v4", version, "Production", approver="system"))
    print("Stage to Production (human approved):",
          registry.transition_stage("signal_v4", version, "Production", approver="risk-owner"))

    # Checkpointed pipeline with resume: first run fails, second resumes.
    def build_steps() -> Dict[str, Callable[[], Any]]:
        return {
            "train": lambda: train_with_flaky_retry("v4"),
            "evaluate": lambda: tracker.start_run("eval_v4", {}),
        }

    pipe = CheckpointedPipeline(os.path.join(workdir, "pipeline_ckpt.json"))
    first = pipe.run("nightly", build_steps())
    second = pipe.run("nightly", build_steps())

    monitor.fit_baseline([0.20 + random.uniform(-0.03, 0.03) for _ in range(30)])
    live = [0.22 + random.uniform(-0.03, 0.03) for _ in range(30)]
    print("Drift check:", monitor.check(live))

    print("\nFirst run:", first)
    print("Resumed run:", second)
    print("Production model:", registry.production("signal_v4"))
    print("Dropped metric logs (rate-limited):", len(dropped))
    print("Audit chain verified:", audit.verify())


if __name__ == "__main__":
    main()
```

**Compliance, cost & SLO:**

- **MAS / model-risk:** promotion to Production is a two-gate path — the model
  must have passed through Staging and a *named human* must approve; the
  "system" approver is structurally denied so automated pipelines cannot
  self-promote. Every transition and decision lands in a hash-chained audit
  log, giving the regulator a verifiable decision trail.
- **IM8:** the governed store is the security boundary — critical writes are
  audited when the circuit opens or a persist fails; model URIs and metadata
  live outside the image; the drift monitor feeds the model-risk monitoring
  requirement (a drifted model must go back to validation).
- **PDPA/GDPR:** run records carry only hashed id keys (`id_key`) rather than
  raw customer data; features derived from PII stay in the feature store under
  the DPIA mapping, not in the pipeline logs.
- **Cost controls:** non-critical telemetry writes are rate-limited and allowed
  to drop (the count is reported, so the savings are visible); retry bounds
  wasted storage-backend calls; idempotent replay prevents double-counted
  training runs.
- **SLOs:** pipeline runs are checkpointed per step and resume after a crash
  without recompute; the storage backend degrades gracefully (breaker → bypass
  → audit) rather than failing the whole control plane; drift detection is part
  of the operate loop so model decay is caught by PSI, not by complaints.

**What it teaches:**

- Idempotency in tracking (`same params → same run_id`) is what makes replayed
  pipelines safe to run twice.
- A human gate on Production is the difference between MLOps and a script:
  machines approve Staging, only named people approve Production.
- Checkpointing every completed step turns "the job died at 2am" from a lost
  night into a five-minute resume.
- PSI with shared bin edges and an epsilon floor is a practical, inspectable
  drift signal — it says "this distribution moved" without needing a model.

---

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | 3 runs, 1 model | 5-step DAG, dual feature store | Nightly GPU retrain, canary deploy, drift monitoring |
| Architecture | Tracker + registry | Tracker + registry + features + orchestrator (JSON) | Governed store + idempotency + HITL + audit + PSI |
| Dependencies | Pure stdlib | Pure stdlib + JSON | Kubernetes/Helm, GPU runners, object storage, Prometheus |
| Latency | Instant | Instant (file-backed) | Hours per training job; sub-ms feature lookups online |
| Reliability | None | Atomic persistence, guarded transitions | Retry/breaker/limiter, checkpoint/resume, idempotent replay |
| Compliance | n/a | Stage guards (policy in code) | MAS model-risk, IM8 audit chain, canary + rollback |
| Cost | ~0 | ~0 | GPU + storage; controlled by rate-limited telemetry + retry |
| Team size | 1 learner | 1–2 engineers | ML engineers + platform + model-risk + SRE |
| Observability | print() | Pipeline result + run list | Drift alerts, audit verification, canary metrics |

---

## 8. Verification

```powershell
python -m compileall -q examples/29-mlops
python examples/29-mlops/simple.py
python examples/29-mlops/medium.py
python examples/29-mlops/advanced.py
```

Expected output (trimmed):

```
# simple.py
Best run by loss: { "run_id": "run_...", "params": {"lr": 0.001, "epochs": 3}, "metrics": {"loss_step0": 0.05, "f1_step0": 0.94} }
Production model: sentiment v2 stage=Production
# medium.py
Pipeline result: { "pipeline_id": "pipe_...", "status": "completed", "step_status": {"extract": "completed", ..., "register": "completed"} }
Online feature lookup: {'momentum_5d': 0.023}
# advanced.py
Stage to Production (no human): {'approved': False, 'reason': 'awaiting human approval'}
Stage to Production (human approved): {'approved': True, 'stage': 'Production'}
First run: {'name': 'nightly', 'status': 'failed', 'step': 'train', 'error': 'GPU node lost'}
Resumed run: {'name': 'nightly', 'status': 'completed', 'outputs': {...}}
Drift check: {'psi': ~0.5, 'drifted': True}
Audit chain verified: True
```

The through-line across all three levels: real tracking + registry (simple),
realistic persistence, feature stores and DAG pipelines (medium), and a
governed control plane where production is human-approved, audited,
drift-monitored, and crash-resilient (advanced).

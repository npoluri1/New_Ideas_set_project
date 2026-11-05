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

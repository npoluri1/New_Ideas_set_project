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

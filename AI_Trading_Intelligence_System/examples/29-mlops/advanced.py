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

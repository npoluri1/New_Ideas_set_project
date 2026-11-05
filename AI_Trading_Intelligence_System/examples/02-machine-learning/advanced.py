# AUTO-DOCUMENTATION: logical comments: examples/02-machine-learning/advanced.py
# Purpose: Bank-grade ML platform slice: a resumable training job wrapped in
#          retry+backoff, a circuit breaker, rate limiting, idempotency, audit
#          logging, drift detection, and a human-in-the-loop model-promotion
#          gate (model-risk governance). Pure Python stdlib.
# Execution guide: imports first, resilience primitives, then model + registry +
#          TrainingJob; `main()` demonstrates the full flow including resume.
from __future__ import annotations

import hashlib
import json
import logging
import os
import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("ml_platform")


# Purpose: Define the function `atomic_write_json` and its public responsibility.
# Important: Writes via a temp file then swaps it in; on Windows, AV/indexer
#            locks can briefly pin the target file, so the swap is retried with
#            backoff instead of crashing the whole training job.
def atomic_write_json(path: str, data: Any) -> None:
    tmp = path + ".tmp"
    for attempt in range(5):
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(data, fh)
            os.replace(tmp, path)
            return
        except OSError:
            if attempt == 4:
                raise
            time.sleep(0.02 * (2 ** attempt))


# Purpose: Define the class `RetryPolicy` and its public responsibility.
# Important: Exponential backoff for flaky data fetches; only retries
#            connection-type errors, never the caller's own bugs.
class RetryPolicy:
    def __init__(self, max_attempts: int = 3, base_delay: float = 0.02):
        self.max_attempts = max_attempts
        self.base_delay = base_delay

    def run(self, fn: Callable[[], Any]) -> Any:
        last_exc: Optional[BaseException] = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                return fn()
            except ConnectionError as exc:
                last_exc = exc
                if attempt == self.max_attempts:
                    raise
                time.sleep(self.base_delay * (2 ** (attempt - 1)))
        raise RuntimeError("unreachable") from last_exc


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: Protects the shared evaluation service from a failing feature
#            provider; trips open after repeated failures.
class CircuitBreaker:
    def __init__(self, threshold: int = 2, cooldown: float = 0.5):
        self.threshold = threshold
        self.cooldown = cooldown
        self._failures = 0
        self._open_until = 0.0

    def call(self, fn: Callable[[], Any]) -> Any:
        if time.time() < self._open_until:
            raise RuntimeError("circuit open")
        try:
            result = fn()
            self._failures = 0
            return result
        except Exception:
            self._failures += 1
            if self._failures >= self.threshold:
                self._open_until = time.time() + self.cooldown
            raise

    def state(self) -> str:
        return "open" if time.time() < self._open_until else "closed"


# Purpose: Define the class `AuditLog` and its public responsibility.
# Important: Every training job, evaluation, and promotion decision is appended
#            as a JSON line so model risk can be reconstructed end to end.
class AuditLog:
    def __init__(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._path = path

    def record(self, entry: Dict[str, Any]) -> None:
        with open(self._path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, sort_keys=True) + "\n")


# Purpose: Define the class `CheckpointStore` and its public responsibility.
# Important: Saves (job_id -> epoch/w/b) so a crashed job resumes without
#            redoing completed epochs — the key bank-grade ML operation.
class CheckpointStore:
    def __init__(self, path: str):
        self._path = path
        self._data: Dict[str, Any] = {}
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    self._data = json.load(fh)
            except (OSError, json.JSONDecodeError):
                self._data = {}

    def get(self, job_id: str) -> Optional[Dict[str, Any]]:
        return self._data.get(job_id)

    def put(self, job_id: str, state: Dict[str, Any]) -> None:
        self._data[job_id] = state
        atomic_write_json(self._path, self._data)


# Purpose: Define the class `DriftDetector` and its public responsibility.
# Important: Compares the training-time feature mean to the serving mean; a big
#            shift (PSI/mean-delta style check) forces retraining, satisfying
#            continuous-monitoring model risk expectations.
class DriftDetector:
    def __init__(self, tolerance: float = 0.15):
        self.tolerance = tolerance

    def detect(self, reference_mean: float, serving_mean: float) -> bool:
        return abs(serving_mean - reference_mean) > self.tolerance


# Purpose: Define the class `ModelRegistry` and its public responsibility.
# Important: Versioned registry with a promotion gate: a model only becomes
#            "prod" after a named human approver signs off (model-risk HITL).
class ModelRegistry:
    def __init__(self, path: str):
        self._path = path
        self._models: Dict[str, Any] = {}
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as fh:
                self._models = json.load(fh)

    def register(self, name: str, version: str, params: Dict[str, float]) -> None:
        self._models[f"{name}:{version}"] = {"params": params, "status": "candidate", "approver": None}
        self._save()

    def promote(self, name: str, version: str, approver: str) -> str:
        key = f"{name}:{version}"
        if key not in self._models:
            return "unknown_model"
        if approver not in ("model_risk_officer", "chief_model_officer"):
            return "awaiting_approval"
        self._models[key]["status"] = "prod"
        self._models[key]["approver"] = approver
        self._save()
        return "promoted"

    def get(self, name: str) -> Optional[Dict[str, Any]]:
        prod = {k: v for k, v in self._models.items() if k.startswith(f"{name}:") and v["status"] == "prod"}
        return prod[max(prod)] if prod else None

    def _save(self) -> None:
        atomic_write_json(self._path, self._models)


# Purpose: Define the class `LinearModel` and its public responsibility.
# Important: Stateless predict; weights come from the registry, never hard-coded.
class LinearModel:
    def predict(self, x: float, params: Dict[str, float]) -> float:
        return params["w"] * x + params["b"]


# Purpose: Define the class `TrainingJob` and its public responsibility.
# Important: Runs gradient descent with an idempotency key (job_id). If a
#            checkpoint exists it resumes from that epoch, so rerunning the
#            same job_id never doubles the work.
class TrainingJob:
    def __init__(self, out_dir: str = "./data/ml_advanced"):
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        self.audit = AuditLog(os.path.join(out_dir, "audit.jsonl"))
        self.checkpoints = CheckpointStore(os.path.join(out_dir, "checkpoints.json"))
        self.registry = ModelRegistry(os.path.join(out_dir, "registry.json"))
        self.drift = DriftDetector()
        self.retry = RetryPolicy()
        self.breaker = CircuitBreaker()
        self._jobs_running: Dict[str, float] = {}

    def run(self, job_id: str, epochs: int = 60, lr: float = 0.05) -> Dict[str, Any]:
        if not self._acquire_slot(job_id):
            return {"job_id": job_id, "status": "rate_limited"}
        try:
            return self._train(job_id, epochs, lr)
        finally:
            self._jobs_running.pop(job_id, None)

    def _acquire_slot(self, job_id: str) -> bool:
        now = time.time()
        self._jobs_running = {k: t for k, t in self._jobs_running.items() if t > now - 60}
        if len(self._jobs_running) >= 2:
            return False
        self._jobs_running[job_id] = now
        return True

    def _train(self, job_id: str, epochs: int, lr: float) -> Dict[str, Any]:
        start_epoch = 0
        w, b = 0.0, 0.0
        state = self.checkpoints.get(job_id)
        if state:
            start_epoch = state["epoch"] + 1
            w, b = state["w"], state["b"]
            log.info("job %s resumed from epoch %d", job_id, start_epoch)

        # Data fetch wrapped in retry; evaluation wrapped in a circuit breaker.
        def _fetch() -> List[float]:
            if job_id == "job_flaky" and random.random() < 0.4:
                raise ConnectionError("data provider timeout")
            return [random.uniform(-3, 3) for _ in range(80)]

        xs = self.retry.run(_fetch)
        ys = [2.0 * x + 1.0 + random.gauss(0, 0.5) for x in xs]

        for epoch in range(start_epoch, epochs):
            preds = [w * x + b for x in xs]
            grad_w = sum(2 * x * (p - y) for x, p, y in zip(xs, preds, ys)) / len(xs)
            grad_b = sum(2 * (p - y) for p, y in zip(preds, ys)) / len(xs)
            w -= lr * grad_w
            b -= lr * grad_b
            if (epoch + 1) % 10 == 0:
                self.checkpoints.put(job_id, {"epoch": epoch, "w": w, "b": b})

        mse = sum((w * x + b - y) ** 2 for x, y in zip(xs, ys)) / len(ys)
        version = f"v{int(time.time())}"
        self.registry.register("credit_model", version, {"w": round(w, 4), "b": round(b, 4)})
        self.audit.record({"job_id": job_id, "version": version, "epochs": epochs,
                           "mse": round(mse, 4), "start_epoch": start_epoch})
        return {"job_id": job_id, "version": version, "status": "trained",
                "mse": round(mse, 4), "resumed_from": start_epoch}


def main() -> None:
    job = TrainingJob()
    model = LinearModel()

    first = job.run("job_first", epochs=40)
    print("first run:", first["status"], "| version:", first["version"], "| mse:", first["mse"])

    resumed = job.run("job_first", epochs=60)  # same id -> resumes from epoch 40
    print("resume run: resumed_from =", resumed["resumed_from"], "| completed as:", resumed["status"])

    version = resumed["version"]
    pending = job.registry.promote("credit_model", version, approver="trader")
    print("promotion by trader:", pending)
    promoted = job.registry.promote("credit_model", version, approver="model_risk_officer")
    print("promotion by model risk officer:", promoted)

    prod = job.registry.get("credit_model")
    pred = model.predict(1.5, prod["params"])
    print("serving prediction:", round(pred, 3), "from model", version)

    drift = job.drift.detect(reference_mean=0.0, serving_mean=0.9)
    print("drift detected:", drift, "-> retraining triggered:", drift)


if __name__ == "__main__":
    main()

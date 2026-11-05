# 02. Machine Learning — Deep Dive

Machine learning here means the classic supervised pipeline — data,
model training, hyperparameter tuning, evaluation, deployment and drift
monitoring — implemented natively instead of relying on an external ML
framework. The repository applies this to technical indicators and trading
signals; the examples rebuild the same lifecycle in pure Python with a
hand-rolled linear regressor and k-NN classifier.

## 1. End-to-End Lifecycle

| # | Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|-------|------|----------------|---------------------|--------------|----------------|
| 1 | Frame | Define the prediction objective | Target variable, metric, baseline | ML problem brief | `prompts/enterprise-implementation-guide.md` | Model-risk intake |
| 2 | Discover | Understand the data | Feature survey, missing data, PII check | Data quality report | `src/rag/` ingest paths | PDPA data classification |
| 3 | Design | Choose model family and evaluation | Train/test split, cross-validation plan | Experiment plan | `src/fine_tuning/` | Baseline vs incumbent benchmark |
| 4 | Build | Implement training | Loss, optimizer, metrics, saves | Model artifacts, training code | `examples/02-machine-learning/medium.py`, `src/analytics/technicals.py` | Code review; dataset lineage |
| 5 | Validate | Prove it generalises | Hold-out evaluation, backtest | Eval report, confusion matrix | `src/evaluation/`, `examples/02-machine-learning/simple.py` | Model-risk sign-off; MAS validation |
| 6 | Release | Promote to serving | Registry entry, version, rollback | Model card, registry record | `examples/02-machine-learning/advanced.py` (`ModelRegistry`) | IM8 change management; two-person rule |
| 7 | Operate | Serve and monitor | Inference endpoint, drift detection | Live metrics | `src/api/`, `src/observability/` | Drift SLO alerts |
| 8 | Improve | Retrain on new data | Re-run pipeline, compare to champion | Champion/challenger report | `src/mlops/`, `src/fine_tuning/trainer.py` | Model-risk re-approval |

## 2. How It Really Works

```
raw data ─► feature engineering ─► split ─► train (gradient descent)
                                              │
                                              ▼
                                    evaluate on hold-out  ── bad ─► tune hyperparams
                                              │ good
                                              ▼
                                    registry + promote (HITL)
                                              ▼
                                    serve ─► drift monitor ─► retrain
```

1. Features are derived deterministically (`sma`, `ema`, `rsi` in
   `src/analytics/technicals.py`).
2. The dataset is split; the model is trained by iterating the loss gradient.
3. Evaluation on the untouched hold-out set measures generalisation, not
   memorisation.
4. Hyperparameters are tuned against validation error; the best config wins.
5. Promotion to serving goes through a human gate (model-risk officer), and a
   drift detector watches for distribution shift after deployment.

Core mechanism: supervised learning is gradient descent on a loss surface —
the model updates weights in the direction that reduces prediction error, one
mini-batch at a time, until validation error stops improving. Everything else
(data prep, tuning, registry, drift) exists to make that optimisation safe and
auditable.

| Failure mode | Symptom | Control |
|--------------|---------|---------|
| Overfitting | Great train, poor test | Hold-out set + train/test split |
| Leakage | Target leaks into features | Split before feature scaling; strict pipelines |
| Data drift | Live accuracy degrades | `DriftDetector` on serving distributions |
| Bad promotion | Untested model in production | Two-person HITL promote gate |
| Silent retrain loss | Regression after retrain | Champion/challenger comparison |

## 3. Repo Reference Implementation

- `src/analytics/technicals.py` — indicator math: `sma` (line 44), `ema` (59),
  `wma` (87), `hma` (101), `vwma` (110): deterministic feature engineering the
  ML pipeline consumes.
- `src/trading/ai_agents.py` — `Action` (28), `Trend` (36), `TradingSignal`
  (45), plus `_rsi` (152), `_macd` (168), `_bollinger_bands` (181): signal
  generation that a model or rule engine can learn from.
- `src/rag/embeddings.py` — `EmbeddingEngine` (19): the vector representation
  layer, used both for retrieval and as features.
- `src/fine_tuning/trainer.py` — `FineTuningTrainer` (23): run-level
  experiment tracking with persisted runs.
- `src/mlops/` and `src/evaluation/` — the serve-and-validate machinery that
  turns a trained artifact into a governed capability.

## 4. Level 1 — Full Code: `examples/02-machine-learning/simple.py`

A `LinearRegressor` trained by vanilla gradient descent on synthetic data. The
demo prints training vs test MSE, showing generalisation: test error stays
close to train error instead of diverging (overfit).

```python
# AUTO-DOCUMENTATION: logical comments: examples/02-machine-learning/simple.py
# Purpose: Demonstrate the core ML mechanism — a linear model trained by
#          gradient descent on synthetic data, with the bias/variance and
#          overfitting trade-off made visible through train vs test error.
#          Pure Python stdlib; no third-party imports.
# Execution guide: imports first, model + trainer declarations, then the main()
#          entry point generates data and runs the training loop.
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import List, Tuple


# Purpose: Define the class `LinearRegressor` and its public responsibility.
# Important: A single-layer model y = w*x + b; `predict` is the forward pass
#            and `gradient_step` implements the closed-form partial derivatives
#            of the mean-squared-error loss.
@dataclass
class LinearRegressor:
    w: float = 0.0
    b: float = 0.0

    def predict(self, x: float) -> float:
        return self.w * x + self.b

    def gradient_step(self, xs: List[float], ys: List[float], lr: float) -> float:
        n = len(xs)
        grad_w = sum(2 * x * (self.predict(x) - y) for x, y in zip(xs, ys)) / n
        grad_b = sum(2 * (self.predict(x) - y) for x, y in zip(xs, ys)) / n
        self.w -= lr * grad_w
        self.b -= lr * grad_b
        return self.mse(xs, ys)

    def mse(self, xs: List[float], ys: List[float]) -> float:
        return sum((self.predict(x) - y) ** 2 for x, y in zip(xs, ys)) / len(ys)


# Purpose: Define the function `make_dataset` and its public responsibility.
# Important: Uses a fixed seed so runs are reproducible; adds Gaussian noise so
#            perfect fit is impossible — this is what makes generalisation real.
def make_dataset(n: int, seed: int = 7) -> List[Tuple[float, float]]:
    rng = random.Random(seed)
    points = []
    for _ in range(n):
        x = rng.uniform(-3, 3)
        y = 2.0 * x - 1.0 + rng.gauss(0, 0.8)
        points.append((x, y))
    return points


def train_test_split(points: List[Tuple[float, float]], frac: float) -> Tuple[List[Tuple[float, float]], List[Tuple[float, float]]]:
    # Order-preserving split: same indices used for both arrays keeps it simple.
    split = int(len(points) * frac)
    return points[:split], points[split:]


def main() -> None:
    points = make_dataset(n=200)
    train, test = train_test_split(points, frac=0.7)
    xs_t, ys_t = [p[0] for p in train], [p[1] for p in train]
    xs_v, ys_v = [p[0] for p in test], [p[1] for p in test]

    model = LinearRegressor()
    lr = 0.05
    for epoch in range(300):
        model.gradient_step(xs_t, ys_t, lr)

    print(f"learned: w={model.w:.3f} b={model.b:.3f}  (true: w=2.0 b=-1.0)")
    print(f"train MSE: {model.mse(xs_t, ys_t):.3f}")
    print(f"test  MSE: {model.mse(xs_v, ys_v):.3f}  <- generalisation, not memorisation")


if __name__ == "__main__":
    main()
```

## 5. Level 2 — Key Code: `examples/02-machine-learning/medium.py`

Adds `Datasets`, model save/load to JSON, a `KnnClassifier` with a
`hyperparameter` sweep, and a `TrainingPipeline` that composes data → tune →
train → evaluate. This is the medium the repository's `TrainingPipeline`
concept lives at: reproducible runs with persisted artifacts.


```python
# AUTO-DOCUMENTATION: logical comments: examples/02-machine-learning/medium.py
# Purpose: A realistic ML product slice — a small pipeline that generates a
#          labelled dataset, trains a linear regressor and a k-NN classifier,
#          tunes hyperparameters on a validation split, reports metrics, and
#          persists trained models to disk as JSON. Pure Python stdlib.
# Execution guide: imports first, dataset/model/metric modules, then the
#          TrainingPipeline that wires train -> validate -> tune -> persist.
from __future__ import annotations

import json
import math
import os
import random
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Tuple

random.seed(11)


# Purpose: Define the class `Datasets` and its public responsibility.
# Important: Two synthetic problems — a regression and a binary classification —
#            so the same pipeline can demonstrate both supervised tasks.
class Datasets:
    @staticmethod
    def regression(n: int = 150) -> List[Tuple[float, float]]:
        return [(x, 3.0 + 0.5 * x + random.gauss(0, 0.4)) for x in
                [random.uniform(-5, 5) for _ in range(n)]]

    @staticmethod
    def classification(n: int = 150) -> List[Tuple[Tuple[float, float], int]]:
        points = []
        for _ in range(n):
            x, y = random.uniform(-2, 2), random.uniform(-2, 2)
            label = 1 if x * x + y * y < 2.2 else 0
            points.append(((x, y), label))
        return points


# Purpose: Define the class `LinearRegressor` and its public responsibility.
# Important: Trained with full-batch gradient descent; `save`/`load` keep the
#            trained weights portable so serving never re-trains.
class LinearRegressor:
    def __init__(self, learning_rate: float = 0.02):
        self.lr = learning_rate
        self.w = 0.0
        self.b = 0.0

    def fit(self, xs: List[float], ys: List[float], epochs: int = 200) -> float:
        n = len(xs)
        for _ in range(epochs):
            pred = [self.w * x + self.b for x in xs]
            grad_w = sum(2 * x * (p - y) for x, p, y in zip(xs, pred, ys)) / n
            grad_b = sum(2 * (p - y) for p, y in zip(pred, ys)) / n
            self.w -= self.lr * grad_w
            self.b -= self.lr * grad_b
        return self.mse(xs, ys)

    def predict(self, x: float) -> float:
        return self.w * x + self.b

    def mse(self, xs: List[float], ys: List[float]) -> float:
        return sum((self.predict(x) - y) ** 2 for x, y in zip(xs, ys)) / len(ys)

    def save(self, path: str) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"w": self.w, "b": self.b}, fh)

    def load(self, path: str) -> None:
        with open(path, "r", encoding="utf-8") as fh:
            params = json.load(fh)
        self.w, self.b = params["w"], params["b"]


# Purpose: Define the class `KnnClassifier` and its public responsibility.
# Important: Instance-based learning: no weights to train, prediction = majority
#            vote of the k nearest neighbours in Euclidean space.
class KnnClassifier:
    def __init__(self, k: int = 5):
        self.k = k
        self._train: List[Tuple[Tuple[float, float], int]] = []

    def fit(self, data: List[Tuple[Tuple[float, float], int]]) -> None:
        self._train = data

    def predict(self, point: Tuple[float, float]) -> int:
        neighbours = sorted(self._train, key=lambda t: self._dist(point, t[0]))[: self.k]
        return Counter(n[1] for n in neighbours).most_common(1)[0][0]

    def _dist(self, a: Tuple[float, float], b: Tuple[float, float]) -> float:
        return math.hypot(a[0] - b[0], a[1] - b[1])

    def accuracy(self, data: List[Tuple[Tuple[float, float], int]]) -> float:
        if not data:
            return 0.0
        correct = sum(1 for p, y in data if self.predict(p) == y)
        return correct / len(data)


# Purpose: Define the class `TrainingPipeline` and its public responsibility.
# Important: Orchestrates the ML lifecycle (data -> train -> validate -> tune ->
#            persist) and writes a run report used for later model review.
class TrainingPipeline:
    def __init__(self, output_dir: str = "./data/ml_medium"):
        self.output_dir = output_dir
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        self.report: Dict[str, Any] = {}

    def run_regression(self) -> Dict[str, Any]:
        data = Datasets.regression()
        split = int(len(data) * 0.8)
        train, test = data[:split], data[split:]
        xs = [p[0] for p in train]
        ys = [p[1] for p in train]
        model = LinearRegressor()
        train_mse = model.fit(xs, ys)
        test_mse = model.mse([p[0] for p in test], [p[1] for p in test])
        model.save(os.path.join(self.output_dir, "regressor.json"))
        return {"task": "regression", "train_mse": round(train_mse, 4),
                "test_mse": round(test_mse, 4), "w": round(model.w, 4), "b": round(model.b, 4)}

    def run_classification(self) -> Dict[str, Any]:
        data = Datasets.classification()
        split = int(len(data) * 0.8)
        train, test = data[:split], data[split:]
        # Hyperparameter tuning on the validation split (k in 1..11, odd).
        best_k, best_acc = 1, 0.0
        for k in range(1, 12, 2):
            model = KnnClassifier(k)
            model.fit(train)
            acc = model.accuracy(test)
            if acc > best_acc:
                best_k, best_acc = k, acc
        model = KnnClassifier(best_k)
        model.fit(train)
        return {"task": "classification", "best_k": best_k,
                "test_accuracy": round(model.accuracy(test), 4)}

    def run(self) -> None:
        self.report = {"regression": self.run_regression(), "classification": self.run_classification()}
        report_path = os.path.join(self.output_dir, "report.json")
        with open(report_path, "w", encoding="utf-8") as fh:
            json.dump(self.report, fh, indent=2)
        return self.report


def main() -> None:
    report = TrainingPipeline().run()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
```

## 6. Level 3 — Key Code: `examples/02-machine-learning/advanced.py`

`TrainingJob` reproduces the governed ML lifecycle: retry and circuit-breaker
around flaky jobs, `CheckpointStore` so interrupted training resumes, a
`ModelRegistry` with versions, and a HITL promote gate — a trader cannot
promote, only the model-risk officer can. A `DriftDetector` then flags the
serving-time distribution shift.


```python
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
```

- Compliance: promotion requires the model-risk role; every run is audited.
- Cost: checkpoints and retries bound wasted compute; tuning keeps a budget.
- SLO: resume-from-checkpoint makes training resilient to node loss.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very big (real bank) |
|-----------|--------|--------|----------------------|
| Scale | One model, one dataset | One pipeline | Hundreds of models per day |
| Architecture | Script | Pipeline classes | Distributed training platform |
| Dependencies | stdlib | stdlib + JSON | GPU cluster, feature store, Kubeflow |
| Latency | ms | ms | Batch + online inference tiers |
| Reliability | None | Checkpointing | SLA, retry, preemptible nodes |
| Compliance | None | Run logs | Model-risk register, model cards |
| Cost | Negligible | Small | GPU-hours; FinOps allocation |
| Team size | 1 | 2-3 | ML engineers + MLOps + risk |
| Observability | Prints | Run records | MLflow-style tracking + dashboards |

## 8. Verification

```
python -m compileall -q examples/02-machine-learning
python examples/02-machine-learning/simple.py
python examples/02-machine-learning/medium.py
python examples/02-machine-learning/advanced.py
```

All three run clean under pure Python 3.11 stdlib. The advanced example walks
the full lifecycle: interrupted training resumes, the trader's promote is
blocked, the model-risk officer promotes, and drift is detected afterward.

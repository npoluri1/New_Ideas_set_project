# MLOps Cookbook — AI Trading Intelligence System

> **Recipes** for the five MLOps components in `src/mlops/tracking.py`:
> `ExperimentTracker`, `ModelRegistry`, `FeatureStore`,
> `PipelineOrchestrator`, `DeploymentOrchestrator`.

---

## 1. Spin up an experiment run

```python
from src.mlops.tracking import ExperimentTracker

tracker = ExperimentTracker(backend="local")          # or "mlflow"
tracker.create_experiment("risk-pulse-v4")

run_id = tracker.start_run(
    "risk-pulse-v4",
    params={"lr": 1e-4, "epochs": 6, "batch_size": 32, "weight_decay": 1e-5},
    tags={"model": "risk-pulse", "author": "<you>"},
)
tracker.log_metrics(run_id, {"train_loss": 0.184, "val_loss": 0.201}, step=0)
tracker.log_metrics(run_id, {"train_loss": 0.121, "val_loss": 0.134}, step=1)
tracker.log_artifact(run_id, "artifacts/risk-pulse-v4.pt")
tracker.end_run(run_id, status="finished")
```

> **Tip.** Promote to MLflow just by setting `backend="mlflow"` and
> exporting `MLFLOW_TRACKING_URI`. No code change required.

---

## 2. Promote to Model Registry

```python
from src.mlops.tracking import ModelRegistry

registry = ModelRegistry()
version = registry.register(
    name="risk-pulse",
    run_id=run_id,
    metrics={"val_loss": 0.134, "sharpe": 1.42, "max_drawdown": 0.08},
    description="Final candidate from risk-pulse-v4 (6 epochs)",
    tags={"framework": "pytorch", "license": "internal"},
    framework="pytorch",
    artifact_uri="s3://models/risk-pulse/v4/",
)
registry.transition_stage("risk-pulse", version, "Staging")
# → manual evaluation
registry.transition_stage("risk-pulse", version, "Production")
```

---

## 3. Online + offline feature serving

```python
from src.mlops.tracking import FeatureStore

fs = FeatureStore()
fs.apply_feature(
    "user_30d_spend", dtype="float64",
    description="rolling 30-day spending",
    online=True, offline=True, ttl_seconds=3600,
)

# online (low-latency lookup during agent execution)
fs.write_online("user-1234", {"user_30d_spend": 482.50})
fs.read_online("user-1234", ["user_30d_spend"])  # → {"user_30d_spend": 482.50}

# offline (historical replay for training)
fs.write_offline({"user_id": "user-1234", "user_30d_spend": 482.50, "date": "2026-07-28"})
df_history = fs.read_offline(limit=10_000)
```

---

## 4. Pipeline DAG with cycle-detection

```python
from src.mlops.tracking import PipelineOrchestrator, PipelineStep

orch = PipelineOrchestrator()
pipeline_id = orch.create_pipeline("daily-risk", steps=[
    PipelineStep("extract_prices",  kind="extract"),
    PipelineStep("extract_news",    kind="extract"),
    PipelineStep("build_features",  kind="transform",
                 depends_on=["extract_prices", "extract_news"]),
    PipelineStep("train_model",     kind="train",      depends_on=["build_features"]),
    PipelineStep("backtest",        kind="evaluate",   depends_on=["train_model"]),
    PipelineStep("deploy",          kind="deploy",     depends_on=["backtest"]),
])

# Async / job-system runner
def runner(step):
    if   step.kind == "extract":  return extract_blob_storage(step.name)
    elif step.kind == "transform":build_features(step.name)
    elif step.kind == "train":    train(step.params); return "s3://model"
    elif step.kind == "evaluate": backtest(); return "s3://report"
    elif step.kind == "deploy":   deploy_to_canary(); return "dep_ok"
    return None

out = orch.run_pipeline(pipeline_id, step_runner=runner)
print(out["status"], out["total_duration_seconds"])
```

`PipelineOrchestrator.create_pipeline` raises `KeyError` on unknown
deps and `ValueError` on a cycle, so the cluster never schedules a
broken DAG.

---

## 5. Canary → 100 % promotion

```python
from src.mlops.tracking import DeploymentOrchestrator

deployer = DeploymentOrchestrator()

# 1. start at 10 %
d = deployer.deploy("aitrade-api", "s3://models/risk-pulse/v4/model.tar.gz",
                    strategy="canary", traffic_pct=10, target="production")
# 2. wait for SLO chip & guardrail signals to converge
# 3. promote
deployer.promote(d["id"], traffic_pct=100)
# 4. (if needed) rollback
deployer.rollback(d["id"])      # → previous-stable restored
```

Strategies supported: `canary`, `blue_green`, `shadow`, `rolling`.

---

## 6. Drift + quality checks

The orchestrator runs the **nightly retrain** workflow
(`.github/workflows/ml.yml`) — which uses:

| Gate                | Threshold       | Tool                |
|---------------------|-----------------|---------------------|
| Calibration         | Brier ≤ 0.025   | `risk_calibration`  |
| Hallucination rate  | ≤ 4 %           | `eval_hallucination_detected_total` |
| Drift (KS test)     | p ≤ 0.01        | `alibi-detect`      |
| Performance v. base | sharpe gain ≥ 5%| `evidently`         |

If any gate fails, the workflow posts to `#mlops-alerts` and leaves
the production slot unchanged.

---

## 7. Snapshot to MLflow / Weights & Biases

```python
# feature parity
from src.mlops.tracking.backend_mlflow import MLflowTracker       # see backend adapters
from src.mlops.tracking.backend_wandb  import WandbTracker

tracker = MLflowTracker() if os.getenv("MLFLOW_URI") else ExperimentTracker()
```

Adapter pattern means swapping the backend is one import line.

---

## 8. Troubleshooting

| Symptom                          | Likely cause                | Fix                                  |
|----------------------------------|-----------------------------|--------------------------------------|
| `KeyError` on `start_run`        | experiment name typo        | `create_experiment("name")` first    |
| `ValueError: stage must be …`    | typo in stage constant       | use: `None`, `Staging`, `Production`,`Archived` |
| pipeline stays `partial`         | step_runner raised          | check `params._error` field          |
| deployment stuck `in_progress`    | no `promote()` call         | call `deployer.promote(id)`          |
| features 404 online              | `apply_feature` not called   | call `apply_feature` first           |

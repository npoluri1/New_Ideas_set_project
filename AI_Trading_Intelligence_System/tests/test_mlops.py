"""Tests — MLOps module (src/mlops/tracking.py)."""
# AUTO-DOCUMENTATION: logical comments: tests/test_mlops.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import time
import pytest

from src.mlops.tracking import (
    ExperimentTracker, ModelRegistry, ModelVersion,
    FeatureStore, Feature,
    PipelineOrchestrator, PipelineStep,
    DeploymentOrchestrator,
)


# ─── ExperimentTracker ─────────────────────────────────────────────────────

# Purpose: Define the class `TestExperimentTracker` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestExperimentTracker:
    def test_create_experiment_unique(self):
        t = ExperimentTracker()
        eid = t.create_experiment("exp1")
        assert eid.startswith("exp_")
        with pytest.raises(ValueError):
            t.create_experiment("exp1")

    def test_run_lifecycle(self):
        t = ExperimentTracker()
        # Do not pre-register; start_run does that for us.
        rid = t.start_run("exp1", {"lr": 0.01, "bs": 32})
        assert rid.startswith("run_")
        t.log_metric(rid, "loss", 0.5, step=0)
        t.log_metrics(rid, {"accuracy": 0.92, "f1": 0.88})
        # Ensure end_time strictly increases past start_time on the slowest
        # clock (Windows + low-res timers can return equal floats).
        import time as _time
        _time.sleep(0.005)
        t.end_run(rid, status="finished")
        run = t.get_run(rid)
        assert run["status"] == "finished"
        assert run["end_time"] is not None and run["end_time"] >= run["start_time"]
        assert "loss_step0" in run["metrics"]
        # log_metrics appends `_step{step}` suffix so the actual keys are
        # "accuracy_step0" / "f1_step0" (step defaults to 0).
        assert run["metrics"]["accuracy_step0"] == 0.92
        assert run["metrics"]["f1_step0"] == 0.88

    def test_best_run_min_mode(self):
        t = ExperimentTracker()
        t.create_experiment("mse_exp")
        for loss in [0.5, 0.1, 0.3, 0.05]:
            rid = t.start_run("mse_exp", {})
            t.log_metric(rid, "mse", loss, step=0)
            t.end_run(rid)
        best = t.best_run("mse_exp", metric="mse", mode="min")
        assert best is not None
        assert best["metrics"]["mse_step0"] == 0.05

    def test_best_run_max_mode(self):
        t = ExperimentTracker()
        t.create_experiment("acc_exp")
        for acc in [0.6, 0.95, 0.7]:
            rid = t.start_run("acc_exp", {})
            t.log_metric(rid, "acc", acc, step=0)
            t.end_run(rid)
        best = t.best_run("acc_exp", metric="acc", mode="max")
        assert best["metrics"]["acc_step0"] == 0.95

    def test_list_runs(self):
        t = ExperimentTracker()
        t.create_experiment("x")
        for _ in range(3):
            r = t.start_run("x", {})
            t.end_run(r)
        assert len(t.list_runs("x")) == 3

    def test_stats(self):
        t = ExperimentTracker()
        t.create_experiment("s")
        r = t.start_run("s", {})
        t.end_run(r, status="finished")
        r2 = t.start_run("s", {})
        t.end_run(r2, status="failed")
        s = t.stats()
        assert s["experiments"] == 1
        assert s["total_runs"] == 2
        assert s["finished"] == 1
        assert s["failed"] == 1


# ─── ModelRegistry ─────────────────────────────────────────────────────────

# Purpose: Define the class `TestModelRegistry` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestModelRegistry:
    def test_register_versions_monotonic(self):
        r = ModelRegistry()
        v1 = r.register("m", "run-1", {"acc": .9})
        v2 = r.register("m", "run-2", {"acc": .95})
        assert v1 == "v1" and v2 == "v2"

    def test_transition_stage_validates(self):
        r = ModelRegistry()
        r.register("m", "run", {})
        with pytest.raises(ValueError):
            r.transition_stage("m", "v1", "Invalid")
        r.transition_stage("m", "v1", "Staging")
        # After transition, v1 is in Staging
        assert r.get_model("m")["stage"] in ("None", "Staging")
        # Now register v2 and promote to Production
        v2 = r.register("m", "run2", {})
        r.transition_stage("m", v2, "Production")
        prod = r.get_model("m")
        assert prod is not None and prod["stage"] == "Production"
        # Old v1 is still in Staging (we did not reset it)
        assert r.get_model("m", version="v1")["stage"] == "Staging"

    def test_unknown_model_returns_none(self):
        r = ModelRegistry()
        assert r.get_model("never-registered") is None

    def test_list_models_returns_names(self):
        r = ModelRegistry()
        r.register("m1", "x", {})
        r.register("m2", "x", {})
        assert sorted(r.list_models()) == ["m1", "m2"]


# ─── FeatureStore ──────────────────────────────────────────────────────────

# Purpose: Define the class `TestFeatureStore` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestFeatureStore:
    def test_apply_creates_then_versions(self):
        f = FeatureStore()
        f.apply_feature("user_country", "str", online=True)
        f.apply_feature("user_country", "str", description="updated")
        assert f._features["user_country"].version == 2
        assert f._features["user_country"].description == "updated"

    def test_online_read_returns_only_known(self):
        f = FeatureStore()
        f.write_online("user-1", {"feat_a": 1, "feat_b": 2})
        assert f.read_online("user-1", ["feat_a", "feat_c"]) == {"feat_a": 1, "feat_c": None}

    def test_offline_history_appended(self):
        f = FeatureStore()
        for i in range(5):
            f.write_offline({"x": i})
        rows = f.read_offline(limit=3)
        assert len(rows) == 3 and rows[-1]["x"] == 4


# ─── PipelineOrchestrator ──────────────────────────────────────────────────

# Purpose: Define the class `TestPipelineOrchestrator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestPipelineOrchestrator:
    def test_dag_with_no_deps_runs_all(self):
        p = PipelineOrchestrator()
        steps = [PipelineStep(name=f"s{i}", kind="transform") for i in range(3)]
        pid = p.create_pipeline("p1", steps)
        out = p.run_pipeline(pid)
        assert out["status"] == "completed"
        assert {r["step"] for r in out["step_results"]} == {"s0", "s1", "s2"}

    def test_dependencies_respected(self):
        p = PipelineOrchestrator()
        steps = [
            PipelineStep(name="extract", kind="extract"),
            PipelineStep(name="transform", kind="transform", depends_on=["extract"]),
            PipelineStep(name="train", kind="train", depends_on=["transform"]),
        ]
        pid = p.create_pipeline("etl", steps)
        out = p.run_pipeline(pid)
        assert all(r["status"] == "completed" for r in out["step_results"])

    def test_unknown_dependency_raises(self):
        p = PipelineOrchestrator()
        steps = [PipelineStep(name="a", kind="x", depends_on=["ghost"])]
        with pytest.raises(KeyError):
            p.create_pipeline("bad", steps)

    def test_cycle_detected(self):
        p = PipelineOrchestrator()
        # Hand-crafted cycle: not a syntax error in dataclass but DAG runner must catch it.
        # Construct and bypass our own dependency check by injecting extra deps after.
        s_a = PipelineStep(name="a", kind="x", depends_on=[])
        s_b = PipelineStep(name="b", kind="x", depends_on=["a"])
        # Manually add a back-edge to create a cycle
        s_b.depends_on.append("c")
        s_c = PipelineStep(name="c", kind="x", depends_on=["b"])
        # Now a -> b -> c -> b is a cycle.
        with pytest.raises(ValueError):
            p.create_pipeline("cycle", [s_a, s_b, s_c])

    def test_step_runner_called_per_step(self):
        p = PipelineOrchestrator()
        steps = [PipelineStep(name="s1", kind="x")]
        pid = p.create_pipeline("p", steps)
        ran = []

        def runner(step):
            ran.append(step.name)
            return "out"

        out = p.run_pipeline(pid, step_runner=runner)
        assert ran == ["s1"]
        assert p.get_pipeline(pid)["steps"][0]["output_uri"] == "out"

    def test_step_failure_recorded(self):
        p = PipelineOrchestrator()
        steps = [PipelineStep(name="ok", kind="x"),
                 PipelineStep(name="bad", kind="x", depends_on=["ok"])]
        pid = p.create_pipeline("p", steps)

        def runner(step):
            if step.name == "bad":
                raise RuntimeError("boom")

        out = p.run_pipeline(pid, step_runner=runner)
        assert out["status"] == "partial"
        statuses = {r["step"]: r["status"] for r in out["step_results"]}
        assert statuses["ok"] == "completed"
        assert statuses["bad"] == "failed"


# ─── DeploymentOrchestrator ────────────────────────────────────────────────

# Purpose: Define the class `TestDeploymentOrchestrator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestDeploymentOrchestrator:
    def test_deploy_validates_strategy(self):
        d = DeploymentOrchestrator()
        with pytest.raises(ValueError):
            d.deploy("n", "uri", strategy="invalid")

    def test_canary_promotion(self):
        d = DeploymentOrchestrator()
        rec = d.deploy("ai-trading", "s3://b/m.tar.gz", strategy="canary", traffic_pct=10)
        promoted = d.promote(rec["id"], traffic_pct=100)
        assert promoted["traffic_pct"] == 100
        assert promoted["status"] == "live"

    def test_rollback_creates_new_deployment(self):
        d = DeploymentOrchestrator()
        r = d.deploy("ai-trading", "s3://b/m.tar.gz", strategy="blue_green", traffic_pct=100)
        rb = d.rollback(r["id"])
        assert rb["rollback_of"] == r["id"]
        assert rb["status"] == "live"
        assert d.stats()["live"] == 1  # original rolled_back, only rollback live

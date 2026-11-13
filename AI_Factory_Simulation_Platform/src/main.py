from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import uuid
import time
from core_tech import router as tech_router

app = FastAPI(title="AI Factory Simulation Platform", version="1.0.0")
app.include_router(tech_router)

class ModelRequest(BaseModel):
    name: str
    layout: dict
    processes: List[dict]
    constraints: Optional[dict] = None
    warmup_period_hours: Optional[float] = 8.0

class RunRequest(BaseModel):
    model_id: str
    duration_hours: Optional[float] = 168.0
    replications: Optional[int] = 10
    parameters: Optional[dict] = None

class OptimizeRequest(BaseModel):
    model_id: str
    target: str
    parameters: List[str]
    constraints: Optional[dict] = None

class ExperimentRequest(BaseModel):
    model_id: str
    factors: List[str]
    levels: Optional[List[list]] = None
    design_type: Optional[str] = "full_factorial"

models = {}
sim_runs = {}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "ai-factory-simulation"}

@app.post("/api/v1/sim/model")
async def create_model(req: ModelRequest):
    model_id = str(uuid.uuid4())
    models[model_id] = {"name": req.name, "status": "ready"}
    return {
        "status": "success",
        "model_id": model_id,
        "validation_status": "valid",
        "estimated_run_time_minutes": 45.0,
        "entity_count": 25,
        "complexity_score": 0.72
    }

@app.post("/api/v1/sim/run")
async def run_simulation(req: RunRequest):
    run_id = str(uuid.uuid4())
    sim_runs[run_id] = {"status": "running", "progress": 0}
    return {
        "status": "success",
        "run_id": run_id,
        "model_id": req.model_id,
        "estimated_completion_minutes": 45,
        "replications": req.replications,
        "warmup_period_hours": 8.0
    }

@app.get("/api/v1/sim/status/{run_id}")
async def get_sim_status(run_id: str):
    if run_id not in sim_runs:
        raise HTTPException(status_code=404, detail="Run not found")
    return {
        "status": "success",
        "run_id": run_id,
        "state": "completed",
        "progress_pct": 100,
        "replications_completed": 10,
        "elapsed_minutes": 42.5
    }

@app.get("/api/v1/sim/results/{run_id}")
async def get_sim_results(run_id: str):
    if run_id not in sim_runs:
        raise HTTPException(status_code=404, detail="Run not found")
    return {
        "status": "success",
        "run_id": run_id,
        "results": {
            "throughput_per_hour": {"mean": 450, "ci_lower": 435, "ci_upper": 465},
            "cycle_time_minutes": {"mean": 8.5, "ci_lower": 8.2, "ci_upper": 8.8},
            "wip_average": {"mean": 120, "ci_lower": 110, "ci_upper": 130},
            "utilization": {
                "machine_01": 0.88,
                "machine_02": 0.72,
                "machine_03": 0.95
            },
            "bottlenecks": ["machine_03"],
            "queue_lengths": {"station_01": 5.5, "station_02": 12.3, "station_03": 2.1}
        },
        "confidence_level": 0.95
    }

@app.post("/api/v1/sim/optimize")
async def optimize_simulation(req: OptimizeRequest):
    opt_id = str(uuid.uuid4())
    return {
        "status": "success",
        "optimization_id": opt_id,
        "optimal_params": {"buffer_size": 25, "machine_speed": 1.15, "batch_size": 500},
        "expected_improvement": {"target": req.target, "gain_pct": 15.2, "confidence": 0.85},
        "sensitivity_analysis": {"buffer_size": 0.45, "machine_speed": 0.32, "batch_size": 0.18}
    }

@app.post("/api/v1/sim/experiment")
async def design_experiment(req: ExperimentRequest):
    exp_id = str(uuid.uuid4())
    return {
        "status": "success",
        "experiment_id": exp_id,
        "design": {
            "type": req.design_type,
            "runs": len(req.factors) ** 2,
            "factors": req.factors,
            "resolution": "full",
            "aliasing": "none"
        },
        "recommended_runs": 16
    }

@app.get("/api/v1/sim/scenarios")
async def list_scenarios():
    return {
        "status": "success",
        "scenarios": [
            {"name": "baseline", "description": "Current production configuration"},
            {"name": "increased_capacity", "description": "Add 2 machines to bottleneck"},
            {"name": "reduced_changeover", "description": "50% reduction in changeover time"},
            {"name": "shift_pattern", "description": "Switch to 3-shift operation"}
        ]
    }

@app.post("/api/v1/sim/validate")
async def validate_model(req: ModelRequest):
    return {
        "status": "success",
        "model_id": str(uuid.uuid4()),
        "validation_results": {
            "passed": True,
            "accuracy_metrics": {
                "throughput_error_pct": 3.2,
                "cycle_time_error_pct": 4.1,
                "utilization_error_pct": 2.8
            },
            "warnings": ["Queue behavior diverges at high utilization (>95%)"]
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8219)

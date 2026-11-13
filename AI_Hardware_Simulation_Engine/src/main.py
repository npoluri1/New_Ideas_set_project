from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import uuid
import time
from core_tech import router as tech_router

app = FastAPI(title="AI Hardware Simulation Engine", version="1.0.0")
app.include_router(tech_router)

class SimRunRequest(BaseModel):
    architecture_config: dict
    workload: str
    simulation_type: Optional[str] = "cycle_accurate"
    max_cycles: Optional[int] = 1000000
    power_analysis: Optional[bool] = True

class WorkloadRequest(BaseModel):
    name: str
    description: str
    trace_format: Optional[str] = "instruction"
    inputs: Optional[dict] = None

class CompareRequest(BaseModel):
    configs: List[dict]
    workload: str
    metrics: Optional[List[str]] = ["ipc", "power", "area"]

sim_jobs = {}
workloads = {}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "ai-hardware-simulation"}

@app.post("/api/v1/simulate/run")
async def run_simulation(req: SimRunRequest):
    job_id = str(uuid.uuid4())
    sim_jobs[job_id] = {"status": "running", "progress": 0, "created": time.time()}
    # Simulate completion
    sim_jobs[job_id] = {"status": "completed", "progress": 100}
    return {
        "status": "success",
        "job_id": job_id,
        "message": "Simulation started",
        "estimated_duration_seconds": 120
    }

@app.get("/api/v1/simulate/status/{job_id}")
async def get_sim_status(job_id: str):
    if job_id not in sim_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "status": "success",
        "job_id": job_id,
        "state": sim_jobs[job_id]["status"],
        "progress_pct": sim_jobs[job_id]["progress"],
        "elapsed_seconds": 85
    }

@app.get("/api/v1/simulate/results/{job_id}")
async def get_sim_results(job_id: str):
    if job_id not in sim_jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "status": "success",
        "job_id": job_id,
        "results": {
            "cycles_executed": 985000,
            "instructions_committed": 2450000,
            "ipc": 2.49,
            "branch_mispredict_rate": 0.032,
            "cache_hit_rate_l1": 0.95,
            "cache_hit_rate_l2": 0.88,
            "dram_accesses": 125000,
            "avg_memory_latency_cycles": 42.5,
            "power_dynamic_mw": 425.0,
            "power_static_mw": 85.0,
            "total_energy_mj": 510.0
        },
        "bottlenecks": [
            {"component": "L2_cache", "utilization": 0.92, "stall_cycles": 45000},
            {"component": "load_store_unit", "utilization": 0.78, "stall_cycles": 12000}
        ]
    }

@app.post("/api/v1/simulate/workload")
async def define_workload(req: WorkloadRequest):
    wid = str(uuid.uuid4())
    workloads[wid] = req.dict()
    return {
        "status": "success",
        "workload_id": wid,
        "characteristics": {
            "instruction_mix": {"alu": 0.35, "load": 0.25, "store": 0.15, "branch": 0.15, "fp": 0.10},
            "ilp": 3.2,
            "memory_footprint_mb": 128.0,
            "compute_intensity": 2.5
        }
    }

@app.post("/api/v1/simulate/compare")
async def compare_configs(req: CompareRequest):
    comparison_id = str(uuid.uuid4())
    return {
        "status": "success",
        "comparison_id": comparison_id,
        "results": [
            {
                "config": req.configs[0] if len(req.configs) > 0 else {},
                "metrics": {"ipc": 2.49, "power_mw": 510.0, "area_mm2": 4.2}
            },
            {
                "config": req.configs[1] if len(req.configs) > 1 else {},
                "metrics": {"ipc": 2.85, "power_mw": 580.0, "area_mm2": 5.1}
            }
        ],
        "recommendation": "config_2 offers 14% better IPC with 14% more power"
    }

@app.get("/api/v1/simulate/performance")
async def get_performance():
    return {
        "status": "success",
        "predictions": {
            "dhrystone_mips": 42500,
            "coremark": 18.5,
            "specint_rate": 32.4,
            "specfp_rate": 28.1,
            "ml_performance_tops": 12.8
        }
    }

@app.post("/api/v1/simulate/trace")
async def upload_trace():
    trace_id = str(uuid.uuid4())
    return {
        "status": "success",
        "trace_id": trace_id,
        "instructions": 5000000,
        "unique_pcs": 24500,
        "loops_detected": 450,
        "trace_quality": "good"
    }

@app.get("/api/v1/simulate/models")
async def list_models():
    return {
        "status": "success",
        "models": [
            {"name": "cycle_accurate_v3", "type": "cycle_accurate", "accuracy": 0.98, "supported_isas": ["riscv", "arm"]},
            {"name": "performance_model_v2", "type": "analytical", "accuracy": 0.92, "supported_isas": ["riscv", "arm", "x86"]},
            {"name": "power_model_v1", "type": "ml_based", "accuracy": 0.90, "supported_nodes": ["7nm", "5nm", "3nm"]}
        ]
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8205)

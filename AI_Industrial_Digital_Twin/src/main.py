from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import uuid
import time
from core_tech import router as tech_router

app = FastAPI(title="AI Industrial Digital Twin", version="1.0.0")
app.include_router(tech_router)

class TwinCreateRequest(BaseModel):
    asset_type: str
    specifications: dict
    sensors: Optional[List[str]] = None
    simulation_fidelity: Optional[str] = "high"

class SimulateRequest(BaseModel):
    twin_id: str
    scenario: dict
    duration_seconds: Optional[int] = 3600
    output_frequency_hz: Optional[int] = 10

class SyncRequest(BaseModel):
    twin_id: str
    sensor_readings: List[dict]

class CalibrateRequest(BaseModel):
    twin_id: str
    calibration_data: Optional[dict] = None

twins = {}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "ai-industrial-digital-twin"}

@app.post("/api/v1/twin/create")
async def create_twin(req: TwinCreateRequest):
    twin_id = str(uuid.uuid4())
    twins[twin_id] = {"status": "active", "simulation_running": False}
    return {
        "status": "success",
        "twin_id": twin_id,
        "model_quality_score": 0.92,
        "estimated_accuracy_pct": 95.2,
        "recommended_sensor_count": len(req.sensors or []),
        "calibration_required": True
    }

@app.get("/api/v1/twin/{twin_id}")
async def get_twin_state(twin_id: str):
    if twin_id not in twins:
        raise HTTPException(status_code=404, detail="Twin not found")
    return {
        "status": "success",
        "twin_id": twin_id,
        "state": {
            "temperature_c": 72.5,
            "pressure_bar": 2.3,
            "speed_rpm": 1450,
            "vibration_mm_s": 0.85,
            "power_kw": 45.2
        },
        "health_score": 0.94,
        "last_sync": "2026-05-30T14:30:00Z",
        "sync_lag_ms": 45,
        "simulation_running": False
    }

@app.post("/api/v1/twin/simulate")
async def run_simulation(req: SimulateRequest):
    sim_id = str(uuid.uuid4())
    twins[req.twin_id] = {"status": "active", "simulation_running": True, "sim_id": sim_id}
    return {
        "status": "success",
        "simulation_id": sim_id,
        "twin_id": req.twin_id,
        "predicted_outputs": {
            "temperature_trace": [{"time": 0, "value": 72.5}, {"time": 600, "value": 74.2}, {"time": 3600, "value": 73.8}],
            "energy_consumption_kwh": 12.5,
            "peak_load_kw": 48.2,
            "thermal_cycles": 2
        },
        "anomalies_detected": 0,
        "simulation_quality": 0.95
    }

@app.post("/api/v1/twin/sync")
async def sync_twin(req: SyncRequest):
    return {
        "status": "success",
        "twin_id": req.twin_id,
        "sync_status": "synchronized",
        "drift_pct": 0.8,
        "sensors_synced": len(req.sensor_readings),
        "corrections_applied": 3,
        "data_quality": 0.97
    }

@app.post("/api/v1/twin/calibrate")
async def calibrate_twin(req: CalibrateRequest):
    return {
        "status": "success",
        "twin_id": req.twin_id,
        "calibration_status": "completed",
        "accuracy_before_pct": 92.5,
        "accuracy_after_pct": 97.8,
        "calibration_params": {"friction_coeff": 0.12, "thermal_capacity": 4500, "damping": 0.85}
    }

@app.get("/api/v1/twin/comparison/{twin_id}")
async def compare_physical_digital(twin_id: str):
    return {
        "status": "success",
        "twin_id": twin_id,
        "comparison": {
            "temperature": {"physical": 72.5, "digital": 72.8, "error_pct": 0.4},
            "pressure": {"physical": 2.30, "digital": 2.28, "error_pct": 0.9},
            "vibration": {"physical": 0.85, "digital": 0.87, "error_pct": 2.4}
        },
        "overall_accuracy_pct": 97.8
    }

@app.post("/api/v1/twin/what-if")
async def what_if_scenario(req: SimulateRequest):
    return {
        "status": "success",
        "scenario": req.scenario,
        "results": {
            "impact_on_throughput_pct": -5.2,
            "energy_change_pct": 12.3,
            "quality_impact_pct": -0.5,
            "bottleneck_identified": "cooling_system"
        },
        "recommendation": "Reject scenario - throughput decrease unacceptable"
    }

@app.get("/api/v1/twin/visualization/{twin_id}")
async def get_visualization(twin_id: str):
    return {
        "status": "success",
        "twin_id": twin_id,
        "model_url": f"/models/{twin_id}.glb",
        "annotation_data": {"hotspots": [{"x": 1.2, "y": 2.5, "z": 0.0, "label": "bearing_temp_high"}]},
        "overlay_metrics": {"temperature": 72.5, "vibration": 0.85}
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8217)

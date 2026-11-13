from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import uuid
import time
from core_tech import router as tech_router

app = FastAPI(title="AI Predictive Maintenance Platform", version="1.0.0")
app.include_router(tech_router)

class PredictRequest(BaseModel):
    equipment_id: str
    horizon_days: Optional[int] = 30
    sensor_data: Optional[dict] = None

class ScheduleRequest(BaseModel):
    equipment_id: str
    maintenance_type: Optional[str] = "preventive"
    preferred_date: Optional[str] = None

class RegisterRequest(BaseModel):
    equipment_id: str
    equipment_type: str
    manufacturer: str
    install_date: str
    criticality: Optional[str] = "medium"

class SparePartsRequest(BaseModel):
    equipment_id: str
    part_ids: Optional[List[str]] = None
    optimization_target: Optional[str] = "cost"

equipment_db = {}
maintenance_log = []

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "ai-predictive-maintenance"}

@app.post("/api/v1/maintain/predict")
async def predict_failure(req: PredictRequest):
    pred_id = str(uuid.uuid4())
    return {
        "status": "success",
        "prediction_id": pred_id,
        "failure_probability": 0.08,
        "predicted_rul_days": 185,
        "confidence_interval": {"lower": 150, "upper": 220},
        "critical_components": [
            {"component": "bearing", "risk": "medium", "rul_days": 210},
            {"component": "motor_winding", "risk": "low", "rul_days": 365},
            {"component": "drive_belt", "risk": "high", "rul_days": 45}
        ],
        "recommended_action": "Replace drive belt within 30 days"
    }

@app.get("/api/v1/maintain/health/{equipment_id}")
async def get_health(equipment_id: str):
    return {
        "status": "success",
        "equipment_id": equipment_id,
        "health_score": 0.85,
        "status": "good",
        "degradation_pct": 15.2,
        "last_maintenance_days": 45,
        "next_maintenance_days": 120,
        "alerts": ["Drive belt degradation increasing"]
    }

@app.post("/api/v1/maintain/schedule")
async def schedule_maintenance(req: ScheduleRequest):
    sched_id = str(uuid.uuid4())
    maintenance_log.append({"id": sched_id, **req.dict()})
    return {
        "status": "success",
        "schedule_id": sched_id,
        "recommended_date": "2026-06-15",
        "estimated_downtime_hours": 4.5,
        "required_parts": ["belt_003", "bearing_012"],
        "technician_skill_required": "level_2",
        "priority": "medium"
    }

@app.get("/api/v1/maintain/recommendations")
async def get_recommendations():
    return {
        "status": "success",
        "recommendations": [
            {"equipment": "machine_01", "action": "Replace drive belt", "urgency": "high", "cost_savings_usd": 12500},
            {"equipment": "machine_03", "action": "Bearing lubrication", "urgency": "medium", "cost_savings_usd": 5000},
            {"equipment": "machine_05", "action": "Calibration", "urgency": "low", "cost_savings_usd": 2000}
        ],
        "total_cost_savings_usd": 19500,
        "prevented_failures": 3
    }

@app.post("/api/v1/maintain/register")
async def register_equipment(req: RegisterRequest):
    equipment_db[req.equipment_id] = req.dict()
    return {
        "status": "success",
        "equipment_id": req.equipment_id,
        "baseline_health": 0.95,
        "recommended_inspection_interval_days": 90,
        "critical_spare_parts": ["bearing_012", "belt_003", "seal_kit_005"]
    }

@app.get("/api/v1/maintain/rul/{equipment_id}")
async def get_rul(equipment_id: str):
    return {
        "status": "success",
        "equipment_id": equipment_id,
        "rul_days": 185,
        "rul_by_component": [
            {"component": "bearing", "rul_days": 210, "confidence": 0.88},
            {"component": "motor", "rul_days": 365, "confidence": 0.92},
            {"component": "drive_belt", "rul_days": 45, "confidence": 0.85}
        ]
    }

@app.post("/api/v1/maintain/spare-parts")
async def optimize_spare_parts(req: SparePartsRequest):
    return {
        "status": "success",
        "optimal_inventory": [
            {"part_id": "belt_003", "optimal_stock": 5, "current_stock": 2, "reorder_point": 3, "lead_time_days": 14},
            {"part_id": "bearing_012", "optimal_stock": 8, "current_stock": 6, "reorder_point": 4, "lead_time_days": 21}
        ],
        "total_inventory_cost_usd": 4500,
        "stockout_risk_pct": 12.5,
        "inventory_optimization": "balanced"
    }

@app.get("/api/v1/maintain/dashboard")
async def get_dashboard():
    return {
        "status": "success",
        "total_equipment": 45,
        "healthy": 38,
        "warning": 5,
        "critical": 2,
        "maintenance_due_this_week": 3,
        "overdue_maintenance": 1,
        "cost_savings_ytd_usd": 285000,
        "mtbf_hours": 2450,
        "mttr_hours": 3.5
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8213)

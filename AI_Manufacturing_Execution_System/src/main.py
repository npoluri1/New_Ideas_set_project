from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import uuid
import time
from core_tech import router as tech_router

app = FastAPI(title="AI Manufacturing Execution System", version="1.0.0")
app.include_router(tech_router)

class OrderRequest(BaseModel):
    product_id: str
    quantity: int
    due_date: str
    priority: Optional[str] = "standard"
    routing_id: Optional[str] = None

class TrackRequest(BaseModel):
    order_id: str
    operation: str
    equipment_id: str
    operator_id: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    quantity_produced: Optional[int] = 0
    quantity_scrapped: Optional[int] = 0

class QualityRequest(BaseModel):
    order_id: str
    operation: str
    measurements: dict
    inspector_id: Optional[str] = None

class DowntimeRequest(BaseModel):
    equipment_id: str
    start_time: str
    end_time: str
    reason_code: str
    description: Optional[str] = None

orders = {}
quality_records = []

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "ai-manufacturing-execution"}

@app.post("/api/v1/mes/order")
async def create_order(req: OrderRequest):
    order_id = str(uuid.uuid4())
    orders[order_id] = {"status": "released", "created": time.time()}
    return {
        "status": "success",
        "order_id": order_id,
        "routing": [
            {"sequence": 10, "operation": "cutting", "work_center": "WC-01", "setup_min": 15, "run_time_per_unit": 2.5},
            {"sequence": 20, "operation": "bending", "work_center": "WC-02", "setup_min": 20, "run_time_per_unit": 3.0},
            {"sequence": 30, "operation": "welding", "work_center": "WC-03", "setup_min": 30, "run_time_per_unit": 5.0}
        ],
        "estimated_completion": "2026-06-10",
        "material_requirements": [{"material": "steel_plate", "quantity": 500, "unit": "kg"}]
    }

@app.get("/api/v1/mes/order/{order_id}")
async def get_order_status(order_id: str):
    if order_id not in orders:
        raise HTTPException(status_code=404, detail="Order not found")
    return {
        "status": "success",
        "order_id": order_id,
        "status": "in_progress",
        "current_operation": "bending",
        "completed_operations": ["cutting"],
        "total_quantity": 1000,
        "completed_quantity": 650,
        "scrapped_quantity": 5,
        "estimated_completion_pct": 65.0,
        "remaining_time_hours": 4.5
    }

@app.post("/api/v1/mes/track")
async def track_production(req: TrackRequest):
    event_id = str(uuid.uuid4())
    return {
        "status": "success",
        "event_id": event_id,
        "operation_status": "completed",
        "quantity_accepted": req.quantity_produced - req.quantity_scrapped,
        "quantity_scrapped": req.quantity_scrapped,
        "next_operation": "welding",
        "hold_flag": req.quantity_scrapped > 0
    }

@app.get("/api/v1/mes/performance")
async def get_performance():
    return {
        "status": "success",
        "oee": {"overall": 0.82, "availability": 0.90, "performance": 0.92, "quality": 0.99},
        "throughput_today": 4500,
        "orders_completed_today": 12,
        "orders_in_progress": 8,
        "average_cycle_time_minutes": 12.5,
        "first_pass_yield_pct": 97.2
    }

@app.post("/api/v1/mes/quality")
async def record_quality(req: QualityRequest):
    record_id = str(uuid.uuid4())
    quality_records.append({"id": record_id, **req.dict()})
    return {
        "status": "success",
        "record_id": record_id,
        "quality_verdict": "pass",
        "measurements_summary": {
            "length_mm": {"value": 45.2, "tolerance": "45.0 +/- 0.5", "pass": True},
            "width_mm": {"value": 22.8, "tolerance": "23.0 +/- 0.5", "pass": True}
        }
    }

@app.get("/api/v1/mes/trace/{lot_id}")
async def trace_lot(lot_id: str):
    return {
        "status": "success",
        "lot_id": lot_id,
        "traceability": {
            "raw_materials": [{"batch": "RM-4521", "supplier": "steel_corp", "date_received": "2026-04-15"}],
            "operations": [
                {"operation": "cutting", "date": "2026-05-28", "operator": "OP-001", "equipment": "CNC-01"},
                {"operation": "bending", "date": "2026-05-29", "operator": "OP-002", "equipment": "PRESS-02"}
            ],
            "quality_records": [
                {"operation": "cutting", "result": "pass", "inspector": "QC-001"}
            ]
        },
        "full_genealogy": "available"
    }

@app.post("/api/v1/mes/downtime")
async def report_downtime(req: DowntimeRequest):
    record_id = str(uuid.uuid4())
    return {
        "status": "success",
        "record_id": record_id,
        "downtime_minutes": 45,
        "impact": {"lost_production": 75, "affected_orders": 2},
        "category": "equipment_failure",
        "recommended_action": "Schedule bearing replacement"
    }

@app.get("/api/v1/mes/dashboard")
async def get_dashboard():
    return {
        "status": "success",
        "active_orders": 8,
        "completed_today": 12,
        "on_time_rate_pct": 94.5,
        "overall_oee": 0.82,
        "quality_yield_pct": 98.2,
        "downtime_today_minutes": 85,
        "labor_efficiency_pct": 92.5,
        "energy_per_unit_kwh": 2.45
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8220)

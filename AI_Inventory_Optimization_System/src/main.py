from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import uuid
import time
from core_tech import router as tech_router

app = FastAPI(title="AI Inventory Optimization System", version="1.0.0")
app.include_router(tech_router)

class OptimizeRequest(BaseModel):
    sku: Optional[str] = None
    category: Optional[str] = None
    service_level: Optional[float] = 0.95
    constraints: Optional[dict] = None

class ReorderRequest(BaseModel):
    sku: str
    current_stock: int
    pending_orders: Optional[int] = 0
    lead_time_days: Optional[int] = 14

class AllocateRequest(BaseModel):
    sku: str
    total_available: int
    channel_demands: dict

class TransferRequest(BaseModel):
    sku: str
    from_location: str
    to_location: str
    quantity: Optional[int] = None

class SafetyStockRequest(BaseModel):
    sku: str
    lead_time_days: int
    demand_std: Optional[float] = None
    service_level: Optional[float] = 0.95

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "ai-inventory-optimization"}

@app.post("/api/v1/inventory/optimize")
async def optimize_inventory(req: OptimizeRequest):
    opt_id = str(uuid.uuid4())
    return {
        "status": "success",
        "optimization_id": opt_id,
        "recommendations": [
            {"sku": "SKU001", "current": 500, "optimal": 350, "action": "reduce", "savings_usd": 1500},
            {"sku": "SKU002", "current": 200, "optimal": 380, "action": "increase", "stockout_risk": 0.35}
        ],
        "total_inventory_reduction_pct": 8.5,
        "cost_savings_usd": 45000,
        "service_level_impact": "maintained"
    }

@app.post("/api/v1/inventory/reorder")
async def generate_reorder(req: ReorderRequest):
    return {
        "status": "success",
        "sku": req.sku,
        "reorder_quantity": 500,
        "reorder_point": 150,
        "safety_stock": 75,
        "days_until_stockout": 12,
        "urgency": "low",
        "suggested_suppliers": [{"supplier": "supplier_a", "lead_time_days": 14, "unit_cost_usd": 2.45}]
    }

@app.get("/api/v1/inventory/status/{sku}")
async def get_inventory_status(sku: str):
    return {
        "status": "success",
        "sku": sku,
        "on_hand": 450,
        "reserved": 50,
        "available": 400,
        "on_order": 200,
        "in_transit": 100,
        "forecast_demand_30d": 350,
        "stockout_risk_pct": 8.5,
        "days_of_supply": 28,
        "last_updated": "2026-05-30T14:30:00Z"
    }

@app.post("/api/v1/inventory/allocate")
async def allocate_inventory(req: AllocateRequest):
    return {
        "status": "success",
        "sku": req.sku,
        "total_available": req.total_available,
        "allocations": {
            "online": 250,
            "store_01": 100,
            "store_02": 75,
            "wholesale": 75
        },
        "allocation_strategy": "demand_weighted",
        "unallocated": 0
    }

@app.post("/api/v1/inventory/transfer")
async def suggest_transfer(req: TransferRequest):
    return {
        "status": "success",
        "sku": req.sku,
        "transfer_quantity": 150,
        "from_location": req.from_location,
        "to_location": req.to_location,
        "reason": "Imbalance: warehouse excess, store low",
        "cost_usd": 75.00,
        "net_benefit_usd": 1200.00,
        "roi": 16.0
    }

@app.post("/api/v1/inventory/safety-stock")
async def calculate_safety_stock(req: SafetyStockRequest):
    return {
        "status": "success",
        "sku": req.sku,
        "safety_stock": 85,
        "reorder_point": 220,
        "service_level": req.service_level,
        "demand_std": 45,
        "lead_time_demand": 350,
        "safety_factor": 1.65,
        "parameters": {"lead_time_variability_days": 3, "demand_variability": "medium"}
    }

@app.get("/api/v1/inventory/dashboard")
async def get_dashboard():
    return {
        "status": "success",
        "total_inventory_value_usd": 2500000,
        "inventory_turns": 8.5,
        "days_of_supply": 35,
        "stockout_rate_pct": 2.5,
        "overstock_rate_pct": 5.2,
        "accuracy_pct": 97.8,
        "slow_moving_pct": 8.5,
        "carrying_cost_usd": 425000
    }

@app.post("/api/v1/inventory/write-off")
async def identify_write_offs():
    return {
        "status": "success",
        "write_off_candidates": [
            {"sku": "SKU045", "reason": "expired", "quantity": 45, "value_usd": 2250},
            {"sku": "SKU078", "reason": "obsolete", "quantity": 120, "value_usd": 4800}
        ],
        "total_write_off_value_usd": 12500,
        "recommended_action": "Liquidate via discount channel",
        "potential_recovery_usd": 3750
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8227)

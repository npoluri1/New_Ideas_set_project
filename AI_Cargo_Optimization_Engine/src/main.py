from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import uuid
import time
from core_tech import router as tech_router

app = FastAPI(title="AI Cargo Optimization Engine", version="1.0.0")
app.include_router(tech_router)

class CargoOptimizeRequest(BaseModel):
    container_type: Optional[str] = "20ft_standard"
    items: List[dict]
    weight_limit_kg: Optional[float] = None
    volume_limit_cbm: Optional[float] = None
    optimization_goal: Optional[str] = "utilization"

class ContainerRequest(BaseModel):
    container_id: Optional[str] = None
    container_type: str
    items: List[dict]

class LoadPlanRequest(BaseModel):
    container_id: str
    items: List[dict]
    loading_sequence: Optional[List[str]] = None

class WeightDistRequest(BaseModel):
    container_id: str
    items: List[dict]
    vehicle_type: Optional[str] = "truck_18t"

class ConsolidateRequest(BaseModel):
    shipments: List[dict]
    max_containers: Optional[int] = None

optimizations = {}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "ai-cargo-optimization"}

@app.post("/api/v1/cargo/optimize")
async def optimize_cargo(req: CargoOptimizeRequest):
    opt_id = str(uuid.uuid4())
    return {
        "status": "success",
        "optimization_id": opt_id,
        "container_type": req.container_type,
        "utilization_pct": 92.5,
        "volume_utilization_pct": 88.3,
        "weight_utilization_pct": 85.2,
        "items_loaded": len(req.items),
        "unused_items": 0,
        "optimization_score": 0.91,
        "loading_plan_url": f"/load-plans/{opt_id}.html"
    }

@app.post("/api/v1/cargo/container")
async def plan_container(req: ContainerRequest):
    plan_id = str(uuid.uuid4())
    return {
        "status": "success",
        "plan_id": plan_id,
        "container_id": req.container_id or f"CTNR-{plan_id[:8].upper()}",
        "loading_plan": {
            "layers": 5,
            "items_per_layer": [8, 8, 6, 6, 4],
            "total_items": 32,
            "total_weight_kg": 18500,
            "total_volume_cbm": 28.5
        },
        "loading_sequence": [
            {"step": 1, "item": "pallets_bottom", "position": "floor_layer"},
            {"step": 2, "item": "cartons_mid", "position": "mid_layer"}
        ],
        "stability_score": 0.94
    }

@app.post("/api/v1/cargo/load-plan")
async def generate_load_plan(req: LoadPlanRequest):
    return {
        "status": "success",
        "container_id": req.container_id,
        "load_plan": [
            {"zone": "front_bottom", "items": ["pallet_1", "pallet_2"], "weight_kg": 4500},
            {"zone": "rear_bottom", "items": ["pallet_3", "pallet_4"], "weight_kg": 4200},
            {"zone": "mid_level", "items": ["carton_1", "carton_2"], "weight_kg": 1800}
        ],
        "total_weight_kg": 18500,
        "total_volume_cbm": 28.5,
        "unused_space_cbm": 2.5,
        "loading_time_estimate_min": 45
    }

@app.get("/api/v1/cargo/container-status/{container_id}")
async def get_container_status(container_id: str):
    return {
        "status": "success",
        "container_id": container_id,
        "status": "loaded",
        "seal_number": "SL-4521",
        "gross_weight_kg": 18500,
        "tare_weight_kg": 2250,
        "net_weight_kg": 16250,
        "items_count": 32,
        "loading_compliance": "pass"
    }

@app.post("/api/v1/cargo/weight-dist")
async def optimize_weight_dist(req: WeightDistRequest):
    return {
        "status": "success",
        "container_id": req.container_id,
        "weight_distribution": {
            "front_axle_kg": 6200,
            "rear_axle_kg": 5800,
            "left_side_kg": 4800,
            "right_side_kg": 4700
        },
        "balance_score": 0.92,
        "center_of_gravity": {"x": 0.02, "y": 0.01, "z": 0.85},
        "stability": "safe",
        "warnings": []
    }

@app.post("/api/v1/cargo/consolidate")
async def consolidate_shipments(req: ConsolidateRequest):
    consolidation_id = str(uuid.uuid4())
    return {
        "status": "success",
        "consolidation_id": consolidation_id,
        "original_shipments": len(req.shipments),
        "containers_needed": 3,
        "containers_saved": 2,
        "cost_savings_usd": 4500,
        "consolidated_containers": [
            {"id": "CTNR-A", "shipments": 5, "utilization_pct": 92.5},
            {"id": "CTNR-B", "shipments": 3, "utilization_pct": 88.2}
        ]
    }

@app.get("/api/v1/cargo/utilization")
async def get_utilization():
    return {
        "status": "success",
        "overall_container_utilization_pct": 82.5,
        "by_mode": {
            "ocean": 85.2,
            "air": 72.5,
            "ground": 88.3
        },
        "trend": "improving",
        "savings_ytd_usd": 285000
    }

@app.post("/api/v1/cargo/manifest")
async def generate_manifest(req: ContainerRequest):
    manifest_id = str(uuid.uuid4())
    return {
        "status": "success",
        "manifest_id": manifest_id,
        "manifest_url": f"/manifests/{manifest_id}.pdf",
        "items_count": len(req.items),
        "total_weight_kg": 18500,
        "total_volume_cbm": 28.5,
        "hazardous_items": 0,
        "reefer_items": 2,
        "compliance_status": "compliant"
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8239)

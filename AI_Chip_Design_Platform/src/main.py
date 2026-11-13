from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import uuid
import time
from core_tech import router as tech_router

app = FastAPI(title="AI Chip Design Platform", version="1.0.0")
app.include_router(tech_router)

class DesignSpec(BaseModel):
    name: str
    process_node_nm: int
    target_freq_mhz: int
    power_budget_mw: float
    logic_description: str
    constraints: Optional[dict] = None

class ExploreRequest(BaseModel):
    spec_id: str
    iterations: Optional[int] = 100
    objectives: Optional[List[str]] = ["power", "performance", "area"]

class SynthesisRequest(BaseModel):
    design_id: str
    library: Optional[str] = "typical_7nm"

class OptimizationRequest(BaseModel):
    design_id: str
    target: Optional[str] = "power"
    constraints: Optional[dict] = None

class FloorplanRequest(BaseModel):
    design_id: str
    die_size_mm2: Optional[float] = None

designs = {}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "ai-chip-design"}

@app.post("/api/v1/design/spec")
async def submit_spec(spec: DesignSpec):
    design_id = str(uuid.uuid4())
    designs[design_id] = {
        "id": design_id,
        "spec": spec.dict(),
        "status": "submitted",
        "created_at": time.time(),
        "metrics": None
    }
    return {"status": "success", "design_id": design_id, "message": "Design specification submitted"}

@app.post("/api/v1/design/explore")
async def explore(req: ExploreRequest):
    if req.spec_id not in designs:
        raise HTTPException(status_code=404, detail="Design not found")
    exploration_id = str(uuid.uuid4())
    designs[req.spec_id]["status"] = "exploring"
    return {
        "status": "success",
        "exploration_id": exploration_id,
        "explored_configs": 142,
        "top_candidates": [
            {"config": "pipeline_4_issue_8", "ppa_score": 0.89},
            {"config": "pipeline_3_issue_6", "ppa_score": 0.85},
            {"config": "pipeline_5_issue_4", "ppa_score": 0.82}
        ],
        "recommended": "pipeline_4_issue_8"
    }

@app.get("/api/v1/design/status/{design_id}")
async def get_status(design_id: str):
    if design_id not in designs:
        raise HTTPException(status_code=404, detail="Design not found")
    return {"status": "success", "design_id": design_id, "current_status": designs[design_id]["status"]}

@app.post("/api/v1/design/synthesize")
async def synthesize(req: SynthesisRequest):
    if req.design_id not in designs:
        raise HTTPException(status_code=404, detail="Design not found")
    synthesis_id = str(uuid.uuid4())
    designs[req.design_id]["status"] = "synthesized"
    return {
        "status": "success",
        "synthesis_id": synthesis_id,
        "rtl_generated": True,
        "gate_count": 1250000,
        "estimated_area_mm2": 3.45,
        "estimated_power_mw": 850.0,
        "max_freq_mhz": 3200,
        "timing_met": True
    }

@app.get("/api/v1/design/metrics/{design_id}")
async def get_metrics(design_id: str):
    if design_id not in designs:
        raise HTTPException(status_code=404, detail="Design not found")
    return {
        "status": "success",
        "design_id": design_id,
        "metrics": {
            "power_mw": 850.0,
            "area_mm2": 3.45,
            "freq_mhz": 3200,
            "wire_length_mm": 125.4,
            "congestion_score": 0.12,
            "design_rule_violations": 0
        }
    }

@app.post("/api/v1/design/optimize")
async def optimize(req: OptimizationRequest):
    if req.design_id not in designs:
        raise HTTPException(status_code=404, detail="Design not found")
    opt_id = str(uuid.uuid4())
    return {
        "status": "success",
        "optimization_id": opt_id,
        "improvements": {
            "power_reduction_pct": 12.5,
            "area_reduction_pct": 5.3,
            "performance_gain_pct": 2.1
        },
        "suggestions": [
            "Enable clock gating on ALU units",
            "Resize buffer chains in critical path",
            "Apply multi-Vt cell swapping"
        ]
    }

@app.get("/api/v1/design/library")
async def list_libraries():
    return {
        "status": "success",
        "libraries": [
            {"name": "typical_7nm", "vdd": 0.75, "cells": 450},
            {"name": "typical_5nm", "vdd": 0.65, "cells": 520},
            {"name": "typical_3nm", "vdd": 0.55, "cells": 580}
        ]
    }

@app.post("/api/v1/design/floorplan")
async def generate_floorplan(req: FloorplanRequest):
    if req.design_id not in designs:
        raise HTTPException(status_code=404, detail="Design not found")
    return {
        "status": "success",
        "floorplan_id": str(uuid.uuid4()),
        "die_size": "3.5mm x 3.5mm",
        "utilization_pct": 72.4,
        "blocks": [
            {"name": "Core_Cluster", "area_pct": 35.2, "x": 0.0, "y": 0.0},
            {"name": "Cache_L2", "area_pct": 22.8, "x": 0.0, "y": 1.8},
            {"name": "Memory_Controller", "area_pct": 12.1, "x": 2.2, "y": 0.0},
            {"name": "IO_Ring", "area_pct": 15.5, "x": 0.0, "y": 0.0},
            {"name": "PLL_Clocking", "area_pct": 5.2, "x": 2.0, "y": 2.5}
        ]
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8200)

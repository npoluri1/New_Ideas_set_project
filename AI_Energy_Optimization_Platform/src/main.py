from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn, uuid, datetime
from core_tech import router as tech_router

app = FastAPI(title="AI Energy Optimization Platform", version="1.0.0")
app.include_router(tech_router)

class AuditRequest(BaseModel):
    building_id: str
    audit_depth: str = "standard"
    include_equipment: Optional[bool] = True

class OptimizeRequest(BaseModel):
    building_id: str
    optimization_target: str = "cost"
    constraints: Optional[dict] = None

class HVACRequest(BaseModel):
    building_id: str
    zone: str
    schedule: dict
    optimization_mode: Optional[str] = "comfort"

class AnomalyRequest(BaseModel):
    building_id: str
    sensor_data: dict
    sensitivity: float = 0.8

@app.post("/api/v1/energy/audit")
async def run_audit(req: AuditRequest):
    return {
        "status": "success",
        "result": {
            "audit_id": str(uuid.uuid4()),
            "building_id": req.building_id,
            "annual_consumption_kwh": 2500000,
            "energy_cost_annual": 425000.0,
            "savings_potential": [
                {"measure": "HVAC Optimization", "savings_kwh": 125000, "cost_savings": 21250.0, "roi": "18 months"},
                {"measure": "LED Retrofit", "savings_kwh": 85000, "cost_savings": 14450.0, "roi": "12 months"},
                {"measure": "Solar Installation", "savings_kwh": 200000, "cost_savings": 34000.0, "roi": "5 years"}
            ],
            "total_potential_savings": 69700.0,
            "efficiency_score": 62.5
        }
    }

@app.get("/api/v1/energy/profile")
async def get_profile(building_id: str):
    return {
        "status": "success",
        "result": {
            "building_id": building_id,
            "consumption_pattern": {
                "peak_daily_kwh": 8500,
                "off_peak_daily_kwh": 4200,
                "peak_hours": "10:00-12:00, 14:00-16:00"
            },
            "breakdown": {
                "hvac": 45.2,
                "lighting": 22.5,
                "equipment": 18.3,
                "other": 14.0
            },
            "peak_demand_kw": 520,
            "load_factor": 0.72,
            "carbon_footprint_tonnes": 1050
        }
    }

@app.post("/api/v1/energy/optimize")
async def optimize_energy(req: OptimizeRequest):
    return {
        "status": "success",
        "result": {
            "optimization_id": str(uuid.uuid4()),
            "strategy": "Load shifting + HVAC optimization",
            "estimated_savings_kwh": 145000,
            "estimated_cost_savings": 24650.0,
            "recommended_actions": [
                "Shift HVAC pre-cooling to 5 AM",
                "Reduce lighting levels by 20% in corridors",
                "Install occupancy sensors in low-traffic areas"
            ],
            "implementation_cost": 45000.0,
            "payback_period_months": 22
        }
    }

@app.post("/api/v1/energy/hvac")
async def control_hvac(req: HVACRequest):
    return {
        "status": "success",
        "result": {
            "schedule_id": str(uuid.uuid4()),
            "building_id": req.building_id,
            "zone": req.zone,
            "schedule": req.schedule,
            "temperature_setpoints": {"occupied": 24.0, "unoccupied": 27.0},
            "estimated_energy_saving": 12.5,
            "comfort_impact": "minimal"
        }
    }

@app.get("/api/v1/energy/savings")
async def get_savings(building_id: str, date_from: str = None, date_to: str = None):
    return {
        "status": "success",
        "result": {
            "building_id": building_id,
            "period_savings_kwh": 28500,
            "period_cost_savings": 4845.0,
            "cumulative_savings_kwh": 152000,
            "cumulative_cost_savings": 25840.0,
            "year_over_year_change": -15.2,
            "measures_active": ["HVAC schedule", "LED lighting"]
        }
    }

@app.post("/api/v1/energy/anomaly")
async def detect_anomaly(req: AnomalyRequest):
    return {
        "status": "success",
        "result": {
            "anomaly_id": str(uuid.uuid4()),
            "anomaly_detected": True,
            "type": "unexpected_consumption_spike",
            "severity": "medium",
            "location": "Server Room A",
            "deviation_percent": 35.2,
            "possible_causes": ["Cooling system failure", "New equipment added"],
            "recommended_action": "Inspect cooling system in Server Room A"
        }
    }

@app.get("/api/v1/energy/benchmark")
async def get_benchmarks(building_id: str, building_type: str = "commercial"):
    return {
        "status": "success",
        "result": {
            "building_id": building_id,
            "kwh_per_sqft": 18.5,
            "industry_average": 22.3,
            "top_percentile": 14.2,
            "eu_label": "B",
            "percentile_rank": 72,
            "comparison": [
                {"metric": "Energy Intensity", "value": 18.5, "benchmark": 22.3, "status": "better"},
                {"metric": "Peak Demand", "value": 5.2, "benchmark": 6.1, "status": "better"}
            ]
        }
    }

@app.post("/api/v1/energy/lighting")
async def optimize_lighting(building_id: str, zone: str, schedule_type: str = "occupancy_based"):
    return {
        "status": "success",
        "result": {
            "schedule_id": str(uuid.uuid4()),
            "zone": zone,
            "recommended_schedule": {
                "monday": "07:00-19:00: 100%, 19:00-22:00: 50%, 22:00-07:00: 10%",
                "weekend": "08:00-18:00: 50%, otherwise: 10%"
            },
            "estimated_savings_kwh": 28000,
            "estimated_cost_savings": 4760.0
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8273)

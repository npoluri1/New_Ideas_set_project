from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn, uuid, datetime
from core_tech import router as tech_router

app = FastAPI(title="AI Power Plant Intelligence System", version="1.0.0")
app.include_router(tech_router)

class PredictiveRequest(BaseModel):
    plant_id: str
    asset_type: Optional[str] = None
    horizon_days: int = 30

class OptimizeRequest(BaseModel):
    plant_id: str
    optimization_target: str = "efficiency"
    constraints: Optional[dict] = None

class ScheduleRequest(BaseModel):
    plant_id: str
    asset_id: str
    maintenance_type: str
    priority: str = "medium"

@app.post("/api/v1/plant/predictive")
async def predictive_maintenance(req: PredictiveRequest):
    return {
        "status": "success",
        "result": {
            "plant_id": req.plant_id,
            "risk_assessment": [
                {"asset": "GT-001 (Gas Turbine)", "failure_probability": 0.12, "remaining_life_days": 45, "action": "Inspect bearings", "priority": "high"},
                {"asset": "HRSG-001 (Heat Recovery)", "failure_probability": 0.05, "remaining_life_days": 120, "action": "Monitor tube temperatures", "priority": "medium"}
            ],
            "critical_assets": 1,
            "maintenance_savings_estimated": 2500000.0
        }
    }

@app.get("/api/v1/plant/performance")
async def get_performance(plant_id: str):
    return {
        "status": "success",
        "result": {
            "plant_id": plant_id,
            "current_output_mw": 450,
            "capacity_factor": 0.85,
            "heat_rate_btu_kwh": 7850,
            "availability": 96.2,
            "reliability": 98.5,
            "forced_outage_rate": 1.2,
            "performance_score": 88.5
        }
    }

@app.post("/api/v1/plant/optimize")
async def optimize_combustion(req: OptimizeRequest):
    return {
        "status": "success",
        "result": {
            "optimization_id": str(uuid.uuid4()),
            "current_efficiency": 42.5,
            "optimized_efficiency": 44.8,
            "fuel_savings_annual": 3200000.0,
            "emissions_reduction": {"co2": "3.5%", "nox": "12%", "sox": "8%"},
            "parameter_adjustments": [
                {"parameter": "air_fuel_ratio", "from": 2.1, "to": 2.05},
                {"parameter": "excess_oxygen", "from": 4.5, "to": 3.8}
            ]
        }
    }

@app.get("/api/v1/plant/emissions")
async def get_emissions(plant_id: str, date_from: str = None, date_to: str = None):
    return {
        "status": "success",
        "result": {
            "plant_id": plant_id,
            "emissions": [
                {"pollutant": "CO2", "rate_tonnes_hour": 85.5, "limit_tonnes_hour": 100, "compliant": True},
                {"pollutant": "NOx", "rate_kg_hour": 45.2, "limit_kg_hour": 60, "compliant": True},
                {"pollutant": "SOx", "rate_kg_hour": 12.8, "limit_kg_hour": 20, "compliant": True}
            ],
            "compliance_status": "fully_compliant",
            "year_to_date_tonnes": {"co2": 625000, "nox": 125, "sox": 35}
        }
    }

@app.post("/api/v1/plant/anomaly")
async def detect_anomaly(plant_id: str, sensor_readings: dict):
    return {
        "status": "success",
        "result": {
            "anomaly_id": str(uuid.uuid4()),
            "anomaly_detected": False,
            "asset_health_scores": {
                "turbine": 0.92,
                "generator": 0.95,
                "boiler": 0.88,
                "cooling_system": 0.78
            },
            "warnings": ["Cooling system efficiency below optimal"]
        }
    }

@app.get("/api/v1/plant/efficiency")
async def get_efficiency(plant_id: str):
    return {
        "status": "success",
        "result": {
            "plant_id": plant_id,
            "thermal_efficiency": 44.2,
            "industry_benchmark": 42.8,
            "top_quartile": 46.5,
            "efficiency_by_unit": [
                {"unit": "Unit 1", "efficiency": 44.5},
                {"unit": "Unit 2", "efficiency": 43.8}
            ],
            "loss_breakdown": {"stack_loss": 12.5, "condenser_loss": 8.2, "radiation_loss": 2.1}
        }
    }

@app.post("/api/v1/plant/schedule")
async def schedule_maintenance(req: ScheduleRequest):
    return {
        "status": "success",
        "result": {
            "schedule_id": str(uuid.uuid4()),
            "asset_id": req.asset_id,
            "maintenance_type": req.maintenance_type,
            "optimal_date": "2026-06-15",
            "estimated_duration_hours": 72,
            "production_impact_mwh": -10800,
            "crew_size": 6
        }
    }

@app.get("/api/v1/plant/compliance")
async def get_compliance(plant_id: str):
    return {
        "status": "success",
        "result": {
            "plant_id": plant_id,
            "compliance_overall": "99.8%",
            "regulations": [
                {"regulation": "EPA Emission Standards", "status": "compliant", "last_audit": "2026-04-15"},
                {"regulation": "Safety Regulations", "status": "compliant", "last_audit": "2026-03-20"},
                {"regulation": "Water Discharge Permit", "status": "compliant", "last_audit": "2026-05-01"}
            ],
            "violations": [],
            "next_audit_date": "2026-08-15"
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8275)

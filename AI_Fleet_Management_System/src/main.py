from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import uuid
import time
from core_tech import router as tech_router

app = FastAPI(title="AI Fleet Management System", version="1.0.0")
app.include_router(tech_router)

class VehicleRequest(BaseModel):
    registration: str
    vehicle_type: str
    capacity_kg: float
    year: Optional[int] = None
    driver_id: Optional[str] = None

class RouteRequest(BaseModel):
    vehicle_ids: List[str]
    stops: List[dict]
    optimize_for: Optional[str] = "fuel"
    departure_time: Optional[str] = None

class MaintenanceRequest(BaseModel):
    vehicle_id: str
    mileage_km: Optional[float] = None
    hours_operated: Optional[float] = None

class GeofenceRequest(BaseModel):
    vehicle_id: str
    zone_name: str
    coordinates: List[dict]
    alerts: Optional[List[str]] = ["entry", "exit"]

vehicles = {}
drivers = {}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "ai-fleet-management"}

@app.post("/api/v1/fleet/vehicle")
async def register_vehicle(req: VehicleRequest):
    vehicle_id = str(uuid.uuid4())
    vehicles[vehicle_id] = req.dict()
    return {
        "status": "success",
        "vehicle_id": vehicle_id,
        "registration": req.registration,
        "status": "active",
        "telematics_connected": True
    }

@app.get("/api/v1/fleet/vehicles")
async def list_vehicles():
    return {
        "status": "success",
        "vehicles": [
            {"id": "v001", "registration": "ABC-1234", "type": "truck_18t", "status": "active", "driver": "John Doe", "fuel_pct": 72.5},
            {"id": "v002", "registration": "XYZ-5678", "type": "van_3.5t", "status": "en_route", "driver": "Jane Smith", "fuel_pct": 55.0}
        ],
        "total_active": 12,
        "total_idle": 3,
        "total_maintenance": 1
    }

@app.post("/api/v1/fleet/route")
async def optimize_route(req: RouteRequest):
    opt_id = str(uuid.uuid4())
    return {
        "status": "success",
        "optimization_id": opt_id,
        "routes": [
            {"vehicle_id": req.vehicle_ids[0], "stops": ["Stop_1", "Stop_2", "Stop_3"], "distance_km": 125, "eta": "14:30", "fuel_l": 18.5},
            {"vehicle_id": req.vehicle_ids[1], "stops": ["Stop_4", "Stop_5"], "distance_km": 85, "eta": "13:45", "fuel_l": 12.2}
        ],
        "total_distance_km": 210,
        "total_fuel_l": 30.7,
        "savings_vs_unoptimized_pct": 18.5
    }

@app.get("/api/v1/fleet/track/{vehicle_id}")
async def track_vehicle(vehicle_id: str):
    return {
        "status": "success",
        "vehicle_id": vehicle_id,
        "location": {"lat": 34.0522, "lng": -118.2437, "address": "Los Angeles, CA"},
        "speed_kmh": 85,
        "heading": 270,
        "ignition": "on",
        "fuel_pct": 72.5,
        "last_updated": "2026-05-30T14:30:00Z",
        "current_driver": "John Doe"
    }

@app.post("/api/v1/fleet/maintenance")
async def predict_maintenance(req: MaintenanceRequest):
    return {
        "status": "success",
        "vehicle_id": req.vehicle_id,
        "health_score": 0.82,
        "next_maintenance": {
            "type": "oil_change",
            "due_in_km": 2500,
            "due_in_days": 30
        },
        "predicted_issues": [
            {"component": "brakes", "remaining_life_pct": 65, "estimated_replacement_km": 15000},
            {"component": "tires", "remaining_life_pct": 70, "estimated_replacement_km": 20000}
        ],
        "maintenance_priority": "low"
    }

@app.get("/api/v1/fleet/driver/{driver_id}")
async def get_driver_score(driver_id: str):
    return {
        "status": "success",
        "driver_id": driver_id,
        "overall_score": 85.5,
        "metrics": {
            "fuel_efficiency": 82.0,
            "safe_driving": 88.5,
            "on_time_delivery": 92.0,
            "idle_time": 78.0
        },
        "recent_events": ["harsh_braking", "speeding_alert"],
        "rank_vs_peers": 15
    }

@app.get("/api/v1/fleet/metrics")
async def get_metrics():
    return {
        "status": "success",
        "total_vehicles": 16,
        "total_drivers": 14,
        "total_km_today": 2450,
        "total_fuel_l": 325,
        "avg_fuel_consumption_l_100km": 13.2,
        "utilization_rate_pct": 78.5,
        "on_time_delivery_pct": 94.5,
        "maintenance_cost_per_km_usd": 0.12
    }

@app.post("/api/v1/fleet/geofence")
async def configure_geofence(req: GeofenceRequest):
    geofence_id = str(uuid.uuid4())
    return {
        "status": "success",
        "geofence_id": geofence_id,
        "vehicle_id": req.vehicle_id,
        "zone_name": req.zone_name,
        "alerts_configured": req.alerts,
        "active": True
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8235)

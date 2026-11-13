from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn, uuid, datetime
from core_tech import router as tech_router

app = FastAPI(title="AI Emergency Response System", version="1.0.0")
app.include_router(tech_router)

class EmergencyAlertRequest(BaseModel):
    alert_type: str
    location: dict
    description: str
    reporter_contact: Optional[str] = None
    severity: Optional[str] = "medium"

class DispatchRequest(BaseModel):
    incident_id: str
    units: Optional[List[str]] = None
    resource_type: Optional[str] = None

class EscalateRequest(BaseModel):
    incident_id: str
    new_severity: str
    reason: str

class UpdateRequest(BaseModel):
    incident_id: str
    status: str
    notes: Optional[str] = None
    resources_involved: Optional[List[str]] = None

@app.post("/api/v1/emergency/alert")
async def receive_alert(req: EmergencyAlertRequest):
    return {
        "status": "success",
        "result": {
            "incident_id": f"INC-{uuid.uuid4().hex[:10].upper()}",
            "classification": req.alert_type,
            "severity": req.severity,
            "auto_dispatched": True,
            "dispatched_units": ["AMB-042", "POL-015", "SCDF-008"],
            "estimated_arrival": "4 minutes",
            "acknowledged_at": str(datetime.datetime.now())
        }
    }

@app.get("/api/v1/emergency/status")
async def get_status(incident_id: str):
    return {
        "status": "success",
        "result": {
            "incident_id": incident_id,
            "status": "responding",
            "severity": "high",
            "units_on_scene": 3,
            "victims_reported": 2,
            "updated_at": str(datetime.datetime.now())
        }
    }

@app.post("/api/v1/emergency/dispatch")
async def dispatch_resources(req: DispatchRequest):
    return {
        "status": "success",
        "result": {
            "dispatch_id": f"DSP-{uuid.uuid4().hex[:8].upper()}",
            "incident_id": req.incident_id,
            "units_dispatched": [
                {"unit": "AMB-042", "eta": "3 min", "status": "en_route"},
                {"unit": "POL-015", "eta": "2 min", "status": "en_route"}
            ],
            "coordination_center": "CC-East",
            "dispatch_time": str(datetime.datetime.now())
        }
    }

@app.get("/api/v1/emergency/resources")
async def get_resources(resource_type: Optional[str] = None, area: Optional[str] = None):
    return {
        "status": "success",
        "result": {
            "available": {
                "ambulance": 15,
                "fire_engine": 8,
                "police_car": 24,
                "scdf_specialist": 6
            },
            "in_use": {"ambulance": 7, "fire_engine": 3, "police_car": 12},
            "total_fleet": 75,
            "area": area or "nationwide"
        }
    }

@app.get("/api/v1/emergency/nearby")
async def get_nearby_units(lat: float, lng: float, radius_km: float = 2.0, unit_type: Optional[str] = None):
    return {
        "status": "success",
        "result": {
            "units": [
                {"id": "AMB-042", "type": "ambulance", "distance_km": 0.8, "status": "available", "eta": "2 min"},
                {"id": "POL-015", "type": "police", "distance_km": 1.2, "status": "available", "eta": "3 min"},
                {"id": "SCDF-008", "type": "fire", "distance_km": 1.5, "status": "on_call", "eta": "5 min"}
            ],
            "total_available": 5
        }
    }

@app.post("/api/v1/emergency/escalate")
async def escalate_incident(req: EscalateRequest):
    return {
        "status": "success",
        "result": {
            "incident_id": req.incident_id,
            "previous_severity": "medium",
            "new_severity": req.new_severity,
            "additional_resources_dispatched": 4,
            "duty_officer_notified": "Duty Commander - North Sector",
            "notification_sent": True
        }
    }

@app.get("/api/v1/emergency/timeline")
async def get_timeline(incident_id: str):
    return {
        "status": "success",
        "result": {
            "incident_id": incident_id,
            "events": [
                {"time": "2026-05-30T14:30:00", "event": "Alert received", "actor": "system"},
                {"time": "2026-05-30T14:30:15", "event": "Resources dispatched", "actor": "AI dispatch"},
                {"time": "2026-05-30T14:32:00", "event": "First unit on scene", "actor": "AMB-042"},
                {"time": "2026-05-30T14:35:00", "event": "Incident contained", "actor": "SCDF-008"}
            ],
            "total_response_time": "5 minutes 23 seconds"
        }
    }

@app.post("/api/v1/emergency/update")
async def update_incident(req: UpdateRequest):
    return {
        "status": "success",
        "result": {
            "incident_id": req.incident_id,
            "previous_status": "responding",
            "new_status": req.status,
            "updated_by": "system",
            "update_timestamp": str(datetime.datetime.now()),
            "log_entry_id": str(uuid.uuid4())
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8260)

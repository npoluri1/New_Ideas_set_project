from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
from datetime import datetime
import random
from core_tech import router as tech_router

app = FastAPI(title="AI Incident Commander System", version="1.0.0")
app.include_router(tech_router)

class DeclareIncidentRequest(BaseModel):
    title: str
    severity: str = "major"
    description: str
    service: str
    channel: str = "slack"

class RespondRequest(BaseModel):
    incident_id: str
    team: Optional[str] = None

class UpdateIncidentRequest(BaseModel):
    incident_id: str
    status: str
    details: dict = {}

class ResolveIncidentRequest(BaseModel):
    incident_id: str
    resolution_notes: str = ""

class TimelineRequest(BaseModel):
    incident_id: str

class PostmortemRequest(BaseModel):
    incident_id: str

class ActionItemsRequest(BaseModel):
    incident_id: str

class CommBridgeRequest(BaseModel):
    incident_id: str
    action: str = "create"

@app.post("/api/v1/incident/declare")
async def declare_incident(req: DeclareIncidentRequest):
    incident_id = f"inc-{datetime.now().timestamp():.0f}"
    return {
        "status": "success",
        "result": {
            "incident_id": incident_id,
            "title": req.title,
            "severity": req.severity,
            "status": "declared",
            "commander": "AI_Commander",
            "response_channel": f"#{req.service}-incident",
            "timestamp": datetime.now().isoformat()
        },
        "message": f"Incident {incident_id} declared"
    }

@app.post("/api/v1/incident/respond")
async def respond_incident(req: RespondRequest):
    return {
        "status": "success",
        "result": {
            "incident_id": req.incident_id,
            "assigned_team": req.team or "SRE",
            "responders": ["sre-lead", "backend-dev", "db-admin"],
            "bridge_info": {"slack": f"#inc-{req.incident_id}", "zoom": "https://zoom.us/j/incident"},
            "status": "responding"
        }
    }

@app.post("/api/v1/incident/update")
async def update_incident(req: UpdateIncidentRequest):
    return {
        "status": "success",
        "result": {
            "incident_id": req.incident_id,
            "status": req.status,
            "updated_at": datetime.now().isoformat(),
            "timeline_entries": 12,
            "current_phase": "mitigation"
        }
    }

@app.post("/api/v1/incident/resolve")
async def resolve_incident(req: ResolveIncidentRequest):
    return {
        "status": "success",
        "result": {
            "incident_id": req.incident_id,
            "status": "resolved",
            "duration_minutes": random.randint(15, 180),
            "resolution_notes": req.resolution_notes or "Auto-remediation applied",
            "resolved_at": datetime.now().isoformat()
        },
        "message": f"Incident {req.incident_id} resolved"
    }

@app.post("/api/v1/incident/timeline")
async def incident_timeline(req: TimelineRequest):
    return {
        "status": "success",
        "result": {
            "incident_id": req.incident_id,
            "timeline": [
                {"time": "2026-05-30T10:00:00Z", "event": "Incident declared", "actor": "AI_Detector"},
                {"time": "2026-05-30T10:02:00Z", "event": "Team paged", "actor": "AI_Commander"},
                {"time": "2026-05-30T10:05:00Z", "event": "Root cause identified", "actor": "RCA_Engine"},
                {"time": "2026-05-30T10:10:00Z", "event": "Fix deployed", "actor": "Remediation_Bot"}
            ]
        }
    }

@app.post("/api/v1/incident/postmortem")
async def incident_postmortem(req: PostmortemRequest):
    return {
        "status": "success",
        "result": {
            "incident_id": req.incident_id,
            "title": "Post-mortem: Database connection pool exhaustion",
            "summary": "The payment service experienced connection pool exhaustion due to a slow query regression",
            "root_cause": "Unoptimized JOIN query introduced in v2.3.1",
            "impact": "12,500 users affected, 47 minutes downtime",
            "action_items": [
                {"item": "Add connection pool monitoring", "owner": "SRE", "due": "2026-06-06"},
                {"item": "Review query performance in CI", "owner": "Backend", "due": "2026-06-13"}
            ]
        }
    }

@app.post("/api/v1/incident/action-items")
async def action_items(req: ActionItemsRequest):
    return {
        "status": "success",
        "result": {
            "incident_id": req.incident_id,
            "items": [
                {"id": "ai-001", "description": "Add connection pool alerts", "status": "open", "assignee": "sre-team", "due": "2026-06-06"},
                {"id": "ai-002", "description": "Fix slow query in payment service", "status": "in_progress", "assignee": "backend-team", "due": "2026-06-13"},
                {"id": "ai-003", "description": "Add load test for payment flow", "status": "open", "assignee": "qa-team", "due": "2026-06-20"}
            ]
        }
    }

@app.post("/api/v1/incident/comm-bridge")
async def comm_bridge(req: CommBridgeRequest):
    return {
        "status": "success",
        "result": {
            "incident_id": req.incident_id,
            "action": req.action,
            "bridges": {
                "slack": f"#inc-{req.incident_id}",
                "zoom": f"https://zoom.us/j/inc-{req.incident_id}",
                "jira": f"INC-{random.randint(1000, 9999)}"
            }
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8105)

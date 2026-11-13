from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import uuid
from datetime import datetime
from core_tech import router as tech_router

app = FastAPI(title="AI Digital Security Twin", version="1.0.0")
app.include_router(tech_router)

class AssetModel(BaseModel):
    asset_id: Optional[str] = None
    name: str
    asset_type: str
    ip_address: str
    os: str
    software: List[str] = []

class SecurityState(BaseModel):
    twin_id: str
    state_type: str
    data: dict

class SimulationScenario(BaseModel):
    name: str
    attack_type: str
    target_asset: str

@app.post("/api/v1/twin/create")
async def create_twin(asset: AssetModel):
    return {
        "status": "success",
        "twin_id": str(uuid.uuid4()),
        "asset_id": str(uuid.uuid4()),
        "name": asset.name,
        "asset_type": asset.asset_type,
        "state": "ACTIVE",
        "created_at": datetime.utcnow().isoformat(),
        "digital_twin": {
            "virtualized": True,
            "network_segment": "SIMULATED_DMZ",
            "software_stack": asset.software,
            "vulnerability_profile": "SIMULATED"
        }
    }

@app.post("/api/v1/twin/sync-state")
async def sync_state(state: SecurityState):
    return {
        "status": "success",
        "twin_id": state.twin_id,
        "state_type": state.state_type,
        "state_hash": uuid.uuid4().hex[:16],
        "synced_at": datetime.utcnow().isoformat(),
        "delta_detected": False
    }

@app.post("/api/v1/twin/simulate-attack")
async def simulate_attack(scenario: SimulationScenario):
    return {
        "status": "success",
        "simulation_id": str(uuid.uuid4()),
        "scenario": scenario.name,
        "attack_type": scenario.attack_type,
        "target": scenario.target_asset,
        "results": {
            "breach_successful": True,
            "time_to_compromise_seconds": 34,
            "detection_probability": 0.45,
            "blast_radius": ["asset-1", "asset-2", "db-primary"],
            "indicators": ["Suspicious process", "Registry modification", "Network connection to C2"]
        },
        "twin_state_after": "COMPROMISED",
        "recommended_patches": ["KB-2026-05-SECURITY", "FW-RULE-042"]
    }

@app.get("/api/v1/twin/{twin_id}")
async def get_twin(twin_id: str):
    return {
        "twin_id": twin_id,
        "name": "WebServer-Prod-Twin",
        "asset_type": "SERVER",
        "status": "ACTIVE",
        "current_state": {
            "os": "Ubuntu 24.04",
            "services_running": ["nginx", "postgresql", "ssh"],
            "open_ports": [22, 80, 443, 5432],
            "connected_assets": ["db-primary", "cache-redis-01"],
            "active_connections": 234
        },
        "security_state": {
            "patch_level": "UP_TO_DATE",
            "firewall_rules": 12,
            "ids_alerts": 0,
            "vulnerabilities": 2
        },
        "last_synced": "2026-05-30T10:00:00Z"
    }

@app.get("/api/v1/twin/{twin_id}/history")
async def get_twin_history(twin_id: str):
    return {
        "twin_id": twin_id,
        "events": [
            {"timestamp": "2026-05-30T09:00:00Z", "event": "Configuration change", "details": "Port 8080 opened"},
            {"timestamp": "2026-05-30T08:30:00Z", "event": "Patch applied", "details": "KB-2026-05 installed"},
            {"timestamp": "2026-05-30T07:00:00Z", "event": "Anomaly detected", "details": "Unusual outbound traffic"}
        ],
        "total_events": 3
    }

@app.post("/api/v1/twin/remediate")
async def remediate_twin(twin_id: str, remediation_action: str):
    return {
        "status": "success",
        "twin_id": twin_id,
        "action": remediation_action,
        "simulated_outcome": "VULNERABILITY_PATCHED",
        "risk_reduction": 0.85,
        "estimated_time_minutes": 5
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8308)

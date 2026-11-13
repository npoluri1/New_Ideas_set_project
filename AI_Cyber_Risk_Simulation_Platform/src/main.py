from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import uuid
from datetime import datetime
from core_tech import router as tech_router

app = FastAPI(title="AI Cyber Risk Simulation Platform", version="1.0.0")
app.include_router(tech_router)

class SimulationConfig(BaseModel):
    name: str
    scenario_type: str
    parameters: dict
    duration_hours: Optional[float] = 24.0

class RiskAssessment(BaseModel):
    asset_id: str
    asset_type: str
    value: float
    vulnerabilities: List[dict]

class MitigationStrategy(BaseModel):
    strategy_id: Optional[str] = None
    name: str
    actions: List[dict]
    cost: float

@app.post("/api/v1/simulation/create")
async def create_simulation(config: SimulationConfig):
    return {
        "status": "success",
        "simulation_id": str(uuid.uuid4()),
        "name": config.name,
        "scenario_type": config.scenario_type,
        "estimated_duration_hours": config.duration_hours,
        "state": "INITIALIZED",
        "parameters": {
            "attack_vector": "ransomware",
            "target_sector": "healthcare",
            "initial_access": "phishing",
            "lateral_movement": True,
            "data_exfiltration": True
        },
        "created_at": datetime.utcnow().isoformat()
    }

@app.post("/api/v1/simulation/run")
async def run_simulation(simulation_id: str):
    return {
        "status": "success",
        "simulation_id": simulation_id,
        "state": "RUNNING",
        "progress": 0.0,
        "estimated_completion": "2026-05-30T11:30:00Z",
        "current_phase": "Initial Access"
    }

@app.get("/api/v1/simulation/{simulation_id}/results")
async def get_simulation_results(simulation_id: str):
    return {
        "simulation_id": simulation_id,
        "state": "COMPLETED",
        "scenario": "Ransomware Attack on Healthcare",
        "summary": {
            "total_impact_score": 8.7,
            "financial_loss_estimate_usd": 4500000,
            "data_records_exposed": 240000,
            "downtime_hours": 72,
            "recovery_cost_usd": 1200000
        },
        "attack_path": [
            {"step": 1, "action": "Phishing email sent to 50 staff", "success": True, "time": "T+0h"},
            {"step": 2, "action": "Initial foothold on workstation", "success": True, "time": "T+2h"},
            {"step": 3, "action": "Credential dumping via mimikatz", "success": True, "time": "T+4h"},
            {"step": 4, "action": "Lateral movement to domain controller", "success": True, "time": "T+8h"},
            {"step": 5, "action": "Ransomware deployment", "success": True, "time": "T+12h"},
            {"step": 6, "action": "Data exfiltration to C2", "success": False, "time": "T+14h"}
        ],
        "detection_gaps": [
            {"gap": "Missing EDR on legacy servers", "severity": "HIGH"},
            {"gap": "No MFA for privileged accounts", "severity": "CRITICAL"},
            {"gap": "Unpatched SMB vulnerability", "severity": "MEDIUM"}
        ],
        "recommendations": [
            {"priority": 1, "action": "Deploy EDR to all endpoints", "risk_reduction": 0.85},
            {"priority": 2, "action": "Enable MFA for all accounts", "risk_reduction": 0.90},
            {"priority": 3, "action": "Patch SMB vulnerability", "risk_reduction": 0.45}
        ]
    }

@app.post("/api/v1/risk/assess")
async def assess_risk(assessment: RiskAssessment):
    base_score = min(10.0, assessment.value / 10000)
    vuln_count = len(assessment.vulnerabilities)
    adjusted_score = base_score * (1 + vuln_count * 0.1)
    return {
        "status": "success",
        "asset_id": assessment.asset_id,
        "asset_type": assessment.asset_type,
        "risk_score": round(min(10.0, adjusted_score), 2),
        "risk_level": "CRITICAL" if adjusted_score > 7.5 else "HIGH" if adjusted_score > 5 else "MEDIUM",
        "factors": {
            "asset_value_factor": round(base_score, 2),
            "vulnerability_exposure": vuln_count,
            "threat_intel_correlation": 0.72,
            "business_impact": 0.85
        },
        "mitigation_priority": "IMMEDIATE"
    }

@app.post("/api/v1/mitigation/plan")
async def create_mitigation_plan(strategies: List[MitigationStrategy]):
    total_cost = sum(s.cost for s in strategies)
    return {
        "status": "success",
        "plan_id": str(uuid.uuid4()),
        "strategies": [
            {
                "strategy_id": str(uuid.uuid4()),
                "name": s.name,
                "cost": s.cost,
                "risk_reduction": round(min(1.0, s.cost / 100000), 2)
            } for s in strategies
        ],
        "total_cost": total_cost,
        "projected_risk_reduction": round(min(1.0, total_cost / 500000), 2),
        "roi_score": round(total_cost / 1000000 * 100, 2)
    }

@app.get("/api/v1/reports/compliance")
async def get_compliance_report(standard: str = "ISO27001"):
    return {
        "status": "success",
        "standard": standard,
        "compliance_score": 0.78,
        "passed_controls": 124,
        "failed_controls": 35,
        "not_applicable": 12,
        "critical_gaps": [
            {"control": "A.12.6.1", "description": "Vulnerability scanning frequency", "severity": "HIGH"},
            {"control": "A.9.4.2", "description": "Privileged access management", "severity": "HIGH"}
        ]
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8306)

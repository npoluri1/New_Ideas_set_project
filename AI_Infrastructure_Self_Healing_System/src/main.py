from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
from datetime import datetime
import random
from core_tech import router as tech_router

app = FastAPI(title="AI Infrastructure Self-Healing System", version="1.0.0")
app.include_router(tech_router)

class InfraHealthRequest(BaseModel):
    layer: str = "all"
    components: Optional[List[str]] = None

class DiagnoseRequest(BaseModel):
    component: str
    symptoms: List[str]

class RemediateRequest(BaseModel):
    component: str
    issue: str
    action: str
    parameters: dict = {}

class VerifyRequest(BaseModel):
    remediation_id: str
    component: str

class SelfHealRequest(BaseModel):
    component: str
    auto_approve: bool = False

class HistoryRequest(BaseModel):
    component: Optional[str] = None
    limit: int = 20

class PredictRequest(BaseModel):
    component: str
    days_ahead: int = 7

class ConfigRequest(BaseModel):
    policy_name: str
    enabled: bool = True
    threshold: Optional[float] = None

@app.post("/api/v1/infra/health")
async def infra_health(req: InfraHealthRequest):
    return {
        "status": "success",
        "result": {
            "overall": "healthy",
            "layers": {
                "compute": {"status": "healthy", "cpu_avg": 42.5, "memory_avg": 68.3},
                "network": {"status": "healthy", "throughput": "2.4 Gbps", "packet_loss": 0.01},
                "storage": {"status": "degraded", "usage_pct": 87.2, "iops": 3400}
            },
            "timestamp": datetime.now().isoformat()
        }
    }

@app.post("/api/v1/infra/diagnose")
async def infra_diagnose(req: DiagnoseRequest):
    return {
        "status": "success",
        "result": {
            "diagnosis_id": f"diag-{datetime.now().timestamp():.0f}",
            "component": req.component,
            "root_cause": "disk_space_critical",
            "details": "Storage volume /dev/sda1 at 94% capacity",
            "confidence": 0.95,
            "recommended_action": "clean_temp_files_or_expand_volume"
        }
    }

@app.post("/api/v1/infra/remediate")
async def infra_remediate(req: RemediateRequest):
    rem_id = f"rem-{datetime.now().timestamp():.0f}"
    return {
        "status": "success",
        "result": {
            "remediation_id": rem_id,
            "component": req.component,
            "action": req.action,
            "status": "executed",
            "output": f"Successfully executed {req.action} on {req.component}"
        },
        "message": f"Remediation {rem_id} executed"
    }

@app.post("/api/v1/infra/verify")
async def infra_verify(req: VerifyRequest):
    return {
        "status": "success",
        "result": {
            "remediation_id": req.remediation_id,
            "component": req.component,
            "post_health": "healthy",
            "metrics_recovered": True,
            "verification_status": "passed",
            "duration_seconds": 32
        },
        "message": "Remediation verified successfully"
    }

@app.post("/api/v1/infra/self-heal")
async def infra_self_heal(req: SelfHealRequest):
    return {
        "status": "success",
        "result": {
            "workflow_id": f"sh-{datetime.now().timestamp():.0f}",
            "component": req.component,
            "stages": [
                {"step": "detect", "status": "completed"},
                {"step": "diagnose", "status": "completed", "finding": "disk_space_critical"},
                {"step": "remediate", "status": "in_progress", "action": "clean_temp_files"},
                {"step": "verify", "status": "pending"}
            ],
            "auto_approved": req.auto_approve
        }
    }

@app.post("/api/v1/infra/history")
async def infra_history(req: HistoryRequest):
    return {
        "status": "success",
        "result": {
            "total_events": 234,
            "auto_healed": 218,
            "success_rate": 93.2,
            "events": [
                {"id": "sh-001", "component": "web-server-01", "issue": "disk_space", "status": "resolved", "time": "2026-05-30T08:00:00Z"},
                {"id": "sh-002", "component": "db-primary", "issue": "replication_lag", "status": "resolved", "time": "2026-05-30T07:30:00Z"}
            ][:req.limit],
            "limit": req.limit
        }
    }

@app.post("/api/v1/infra/predict")
async def infra_predict(req: PredictRequest):
    return {
        "status": "success",
        "result": {
            "component": req.component,
            "days_ahead": req.days_ahead,
            "risk_score": 0.35,
            "predicted_issues": [
                {"day": 3, "issue": "disk_space_warning", "probability": 0.42},
                {"day": 6, "issue": "memory_pressure", "probability": 0.28}
            ],
            "recommendations": ["cleanup_logs", "schedule_maintenance"]
        }
    }

@app.post("/api/v1/infra/config")
async def infra_config(req: ConfigRequest):
    return {
        "status": "success",
        "result": {
            "policy": req.policy_name,
            "enabled": req.enabled,
            "threshold": req.threshold,
            "configured": True
        },
        "message": f"Policy '{req.policy_name}' configured"
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8108)

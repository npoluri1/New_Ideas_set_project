from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Fraud Detection Insurance System", version="1.0.0")
app.include_router(tech_router)

class ClaimScoreRequest(BaseModel):
    claim_id: str
    policy_number: str
    claimant_id: str
    claim_amount: float
    claim_type: str
    incident_details: dict
    claimant_history: Optional[dict] = None

class ProviderRequest(BaseModel):
    provider_id: str
    provider_name: str
    specialty: str
    billing_data: dict

alerts_db = []
rules_db = [
    {"id": "FR001", "name": "Claim Velocity", "condition": "claims_30days > 3", "severity": "medium"},
    {"id": "FR002", "name": "Amount Threshold", "condition": "claim_amount > 50000", "severity": "high"}
]

@app.post("/api/v1/fraud/claims/score")
async def score_claim(req: ClaimScoreRequest):
    score = min(100, max(0, (req.claim_amount / 100000 * 20) + (10 if "accident" in req.incident_details.get("description", "").lower() else 0) + (15 if req.claim_amount > 50000 else 0)))
    return {"status": "success", "result": {"claim_id": req.claim_id, "fraud_score": round(score, 2), "risk_level": "low" if score < 30 else "medium" if score < 60 else "high", "indicators": [{"name": "amount_vs_avg", "flagged": req.claim_amount > 50000, "detail": "Above average claim amount"}], "recommended_action": "auto_approve" if score < 30 else "review"}}

@app.get("/api/v1/fraud/claims/alerts")
async def get_fraud_alerts(status: str = "open"):
    filtered = [a for a in alerts_db if a["status"] == status] if status else alerts_db
    return {"status": "success", "result": {"alerts": filtered[:10], "count": len(filtered), "total_open": len([a for a in alerts_db if a["status"] == "open"])}}

@app.post("/api/v1/fraud/provider/analyze")
async def analyze_provider(req: ProviderRequest):
    return {"status": "success", "result": {"provider_id": req.provider_id, "fraud_score": 35, "risk_level": "low", "billing_patterns": {"avg_claim": 2500, "volume_trend": "stable", "procedure_codes": ["99213", "99214"], "outlier_detected": False}, "network_connections": 5, "years_in_network": 8}}

@app.get("/api/v1/fraud/network")
async def fraud_network():
    return {"status": "success", "result": {"nodes": [{"id": "Provider-A", "type": "provider", "risk": 0.45}, {"id": "Patient-X", "type": "claimant", "risk": 0.32}], "edges": [{"source": "Patient-X", "target": "Provider-A", "type": "treated_by", "claims_count": 12}], "fraud_rings": [{"ring_id": "FRING-001", "members": 8, "total_claims": 45, "total_amount": 850000, "pattern": "coordinated_billing"}]}}

@app.get("/api/v1/fraud/rules")
async def get_rules():
    return {"status": "success", "result": {"rules": rules_db, "count": len(rules_db)}}

@app.post("/api/v1/fraud/rules")
async def create_rule(rule: dict):
    rule_id = f"FR{len(rules_db)+1:03d}"
    rules_db.append({"id": rule_id, **rule})
    return {"status": "success", "result": {"rule_id": rule_id, "active": True}}

@app.get("/api/v1/fraud/cases")
async def get_cases(status: str = "open"):
    return {"status": "success", "result": {"cases": [{"case_id": "CASE-001", "fraud_score": 85, "status": "under_investigation", "estimated_savings": 25000, "created_at": "2026-05-28"}], "total": 15, "total_savings": 350000}}

@app.get("/api/v1/fraud/metrics")
async def fraud_metrics():
    return {"status": "success", "result": {"claims_screened": 250000, "flagged_count": 8500, "confirmed_fraud": 425, "false_positive_rate": 0.035, "detection_rate": 0.78, "savings": 8500000, "model_accuracy": 0.94, "top_fraud_types": [{"type": "provider_fraud", "count": 180}, {"type": "claimant_fraud", "count": 150}, {"type": "organized_ring", "count": 95}]}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8168)

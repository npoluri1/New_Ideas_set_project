from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Claims Automation Engine", version="1.0.0")
app.include_router(tech_router)

class FNOLRequest(BaseModel):
    policy_number: str
    claimant_name: str
    incident_type: str
    incident_date: str
    description: str
    estimated_loss: Optional[float] = None
    contact_info: dict

class DamageRequest(BaseModel):
    claim_id: str
    damage_type: str
    images: Optional[List[str]] = None

claims_db = {}

@app.post("/api/v1/claims/fnol")
async def file_fnol(req: FNOLRequest):
    claim_id = f"CLM-{len(claims_db)+1:08d}"
    claims_db[claim_id] = {"status": "filed", "claimant": req.claimant_name, "incident_type": req.incident_type, "filed_at": datetime.now().isoformat()}
    return {"status": "success", "result": {"claim_id": claim_id, "status": "filed", "estimated_processing_time": "24 hours", "next_steps": ["Upload damage photos", "Schedule adjuster inspection"], "auto_assign_adjuster": True}}

@app.get("/api/v1/claims/{claim_id}/status")
async def claim_status(claim_id: str):
    if claim_id not in claims_db:
        raise HTTPException(status_code=404, detail="Claim not found")
    return {"status": "success", "result": {"claim_id": claim_id, "status": claims_db[claim_id]["status"], "last_updated": datetime.now().isoformat(), "timeline": [{"date": "2026-05-30", "event": "FNOL Filed"}, {"date": "2026-05-30", "event": "Auto-adjuster assigned"}]}}

@app.post("/api/v1/claims/{claim_id}/assess")
async def assess_damage(claim_id: str, req: DamageRequest):
    if claim_id not in claims_db:
        raise HTTPException(status_code=404, detail="Claim not found")
    claims_db[claim_id]["status"] = "assessed"
    return {"status": "success", "result": {"claim_id": claim_id, "damage_assessment": {"severity": "moderate", "estimated_repair_cost": 4500, "damage_areas": ["front_bumper", "headlight"], "parts_needed": ["bumper_assembly", "headlight_assembly"], "labor_hours": 12}, "confidence": 0.89, "inspection_required": False}}

@app.get("/api/v1/claims/{claim_id}/estimate")
async def get_estimate(claim_id: str):
    if claim_id not in claims_db:
        raise HTTPException(status_code=404, detail="Claim not found")
    return {"status": "success", "result": {"claim_id": claim_id, "estimate": {"parts_cost": 1800, "labor_cost": 2400, "tax": 300, "total": 4500, "deductible": 500, "net_payout": 4000}, "breakdown": [{"item": "Bumper assembly", "cost": 800, "type": "part"}, {"item": "Headlight assembly", "cost": 1000, "type": "part"}, {"item": "Body labor (8 hrs)", "cost": 1600, "type": "labor"}, {"item": "Paint labor (4 hrs)", "cost": 800, "type": "labor"}], "valid_until": "2026-07-30"}}

@app.post("/api/v1/claims/{claim_id}/fraud-check")
async def fraud_check(claim_id: str):
    if claim_id not in claims_db:
        raise HTTPException(status_code=404, detail="Claim not found")
    return {"status": "success", "result": {"claim_id": claim_id, "fraud_score": 12, "risk_level": "low", "indicators_checked": [{"check": "claim_history", "result": "clean", "weight": 0.3}, {"check": "incident_timing", "result": "normal", "weight": 0.2}, {"check": "documentation_quality", "result": "good", "weight": 0.2}], "recommended_action": "auto_approve"}}

@app.post("/api/v1/claims/{claim_id}/approve")
async def approve_claim(claim_id: str):
    if claim_id not in claims_db:
        raise HTTPException(status_code=404, detail="Claim not found")
    claims_db[claim_id]["status"] = "approved"
    return {"status": "success", "result": {"claim_id": claim_id, "status": "approved", "approved_amount": 4000, "approved_by": "AI_Adjuster", "approval_note": "Auto-approved - low risk, within threshold", "next_action": "payment_processing"}}

@app.post("/api/v1/claims/{claim_id}/payment")
async def process_payment(claim_id: str, payment_method: str = "ach"):
    if claim_id not in claims_db:
        raise HTTPException(status_code=404, detail="Claim not found")
    claims_db[claim_id]["status"] = "paid"
    return {"status": "success", "result": {"claim_id": claim_id, "payment_id": f"PAY-{datetime.now().strftime('%Y%m%d%H%M%S')}", "amount": 4000, "method": payment_method, "status": "initiated", "estimated_arrival": "T+2"}}

@app.get("/api/v1/claims/analytics")
async def claims_analytics():
    return {"status": "success", "result": {"total_claims": 25000, "avg_processing_time_hours": 8.5, "auto_adjudication_rate": 0.72, "avg_claim_cost": 4500, "loss_ratio": 0.65, "top_claim_types": [{"type": "auto_collision", "count": 8500}, {"type": "property_damage", "count": 6200}], "fraud_savings": 1250000}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8167)

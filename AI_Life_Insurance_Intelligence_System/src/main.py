from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Life Insurance Intelligence System", version="1.0.0")
app.include_router(tech_router)

class MortalityRequest(BaseModel):
    applicant_age: int
    gender: str
    smoking_status: str
    health_conditions: List[str]
    family_history: List[str]
    occupation: str
    coverage_amount: float

class PolicyIssueRequest(BaseModel):
    product_type: str
    applicant: dict
    beneficiary: dict
    premium_mode: str
    face_amount: float

class ClaimRequest(BaseModel):
    policy_number: str
    claimant_name: str
    date_of_death: str
    cause_of_death: str
    documents: Optional[List[str]] = None

policies_db = {}
claims_db = []

@app.post("/api/v1/life/mortality/assess")
async def assess_mortality(req: MortalityRequest):
    base_mortality = 0.001
    if req.smoking_status == "current": base_mortality *= 2.5
    if req.applicant_age > 60: base_mortality *= 1 + (req.applicant_age - 60) * 0.05
    if len(req.health_conditions) > 2: base_mortality *= 1.8
    return {"status": "success", "result": {"mortality_risk": round(base_mortality, 4), "expected_lifetime_years": round(80 - req.applicant_age * 0.8 if base_mortality < 0.005 else 75 - req.applicant_age * 0.7, 1), "risk_class": "preferred" if base_mortality < 0.002 else "standard" if base_mortality < 0.005 else "substandard", "rating_multiplier": 1.0 if base_mortality < 0.002 else 1.5 if base_mortality < 0.005 else 2.5}}

@app.post("/api/v1/life/policy/issue")
async def issue_policy(req: PolicyIssueRequest):
    policy_number = f"LIFE-{len(policies_db)+1:08d}"
    policies_db[policy_number] = {"status": "in_force", "product": req.product_type, "face_amount": req.face_amount, "issued_at": datetime.now().isoformat()}
    return {"status": "success", "result": {"policy_number": policy_number, "status": "in_force", "effective_date": datetime.now().isoformat(), "annual_premium": round(req.face_amount * 0.008, 2), "premium_mode": req.premium_mode, "free_look_period_end": "2026-07-15"}}

@app.get("/api/v1/life/policy/{policy_number}")
async def get_policy(policy_number: str):
    if policy_number not in policies_db:
        raise HTTPException(status_code=404, detail="Policy not found")
    return {"status": "success", "result": {"policy_number": policy_number, "status": policies_db[policy_number]["status"], "cash_value": 12500, "death_benefit": 500000, "loans_outstanding": 0, "beneficiary": "Jane Doe (100%)", "next_premium_due": "2026-07-01"}}

@app.post("/api/v1/life/claims/submit")
async def submit_claim(req: ClaimRequest):
    claim_id = f"LCLM-{len(claims_db)+1:08d}"
    claims_db.append({"claim_id": claim_id, "policy_number": req.policy_number, "status": "pending_review", "submitted_at": datetime.now().isoformat()})
    return {"status": "success", "result": {"claim_id": claim_id, "policy_number": req.policy_number, "status": "pending_review", "estimated_processing_days": 5, "required_documents": ["Death certificate", "Claimant statement", "Policy document"]}}

@app.get("/api/v1/life/claims/{claim_id}")
async def get_claim(claim_id: str):
    for claim in claims_db:
        if claim["claim_id"] == claim_id:
            return {"status": "success", "result": claim}
    return {"status": "success", "result": {"claim_id": claim_id, "policy_number": "LIFE-00000001", "status": "approved", "benefit_amount": 500000, "approved_at": datetime.now().isoformat()}}

@app.post("/api/v1/life/actuarial/reserve")
async def life_reserve(params: dict):
    return {"status": "success", "result": {"policy_count": params.get("policy_count", 10000), "total_reserve": 45000000, "reserve_method": "commissioners_reserve_valuation_method", "components": {"net_premium_reserve": 35000000, "deficiency_reserve": 5000000, "claim_reserve": 5000000}, "interest_assumption": 0.035, "mortality_table": "CSO_2020"}}

@app.post("/api/v1/life/product/design")
async def design_product(params: dict):
    return {"status": "success", "result": {"product_name": "FlexTerm 20", "product_type": "term_life", "key_features": ["20-year level term", "Convertible to permanent", "Waiver of premium"], "target_premium": round(params.get("face_amount", 500000) * 0.007, 2), "projected_margins": {"year_1": -0.15, "year_5": 0.12, "year_10": 0.22}, "competitive_position": "top_quartile"}}

@app.get("/api/v1/life/analytics")
async def life_analytics():
    return {"status": "success", "result": {"policies_in_force": 125000, "total_face_amount": 62500000000, "annual_premium": 500000000, "lapse_rate": 0.045, "mortality_experience_ratio": 0.92, "avg_policy_size": 500000, "new_business_ytd": 8500, "claims_paid_ytd": 125000000}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8175)

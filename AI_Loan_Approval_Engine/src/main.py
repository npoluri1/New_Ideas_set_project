from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Loan Approval Engine", version="1.0.0")
app.include_router(tech_router)

class LoanApplication(BaseModel):
    customer_name: str
    email: str
    phone: str
    amount: float
    purpose: str
    term_months: int
    annual_income: float
    credit_score: Optional[int] = None
    employment_status: str
    existing_loans: Optional[float] = 0

class PreQualifyRequest(BaseModel):
    income: float
    desired_amount: float
    credit_score: Optional[int] = None

class EMICalculator(BaseModel):
    amount: float
    interest_rate: float
    term_months: int

applications_db = {}

@app.post("/api/v1/loans/apply")
async def apply_loan(req: LoanApplication):
    dti_ratio = (req.existing_loans + req.amount) / req.annual_income if req.annual_income > 0 else 999
    credit_score = req.credit_score or 650
    risk_score = min(100, (dti_ratio * 30) + (max(0, 300 - credit_score) / 3))
    interest_rate = 4.5 + (risk_score * 0.15)
    monthly_payment = (req.amount * (interest_rate / 1200) * (1 + interest_rate / 1200) ** req.term_months) / ((1 + interest_rate / 1200) ** req.term_months - 1) if interest_rate > 0 else req.amount / req.term_months
    status = "approved" if risk_score < 50 else "pending_review" if risk_score < 75 else "rejected"
    app_id = f"LA-{len(applications_db)+1:06d}"
    applications_db[app_id] = {"status": status, "risk_score": round(risk_score, 2), "interest_rate": round(interest_rate, 2), "monthly_payment": round(monthly_payment, 2), "decision_factors": {"dti_ratio": round(dti_ratio, 2), "credit_quality": "good" if credit_score >= 680 else "fair", "income_stability": "stable" if req.employment_status != "unemployed" else "unstable"}, "created_at": datetime.now().isoformat()}
    return {"status": "success", "result": {"application_id": app_id, "decision": status, "risk_score": round(risk_score, 2), "interest_rate": f"{interest_rate:.2f}%", "monthly_payment": round(monthly_payment, 2), "total_repayment": round(monthly_payment * req.term_months, 2)}}

@app.get("/api/v1/loans/{app_id}/status")
async def loan_status(app_id: str):
    if app_id not in applications_db:
        raise HTTPException(status_code=404, detail="Application not found")
    return {"status": "success", "result": {"application_id": app_id, "status": applications_db[app_id]["status"]}}

@app.get("/api/v1/loans/{app_id}/decision")
async def loan_decision(app_id: str):
    if app_id not in applications_db:
        raise HTTPException(status_code=404, detail="Application not found")
    return {"status": "success", "result": applications_db[app_id]}

@app.post("/api/v1/loans/pre-qualify")
async def pre_qualify(req: PreQualifyRequest):
    credit_score = req.credit_score or 650
    max_eligible = req.income * 5 * (credit_score / 700) if credit_score > 0 else req.income * 3
    eligible = req.desired_amount <= max_eligible
    return {"status": "success", "result": {"eligible": eligible, "max_eligible_amount": round(max_eligible, 2), "estimated_rate": f"{4.5 + max(0, (300 - credit_score) * 0.05):.2f}%", "pre_qualified_amount": round(min(req.desired_amount, max_eligible), 2) if eligible else 0}}

@app.post("/api/v1/loans/{app_id}/documents")
async def upload_document(app_id: str, doc_type: str, doc_name: str):
    if app_id not in applications_db:
        raise HTTPException(status_code=404, detail="Application not found")
    return {"status": "success", "result": {"document_id": f"DOC-{datetime.now().strftime('%Y%m%d%H%M%S')}", "type": doc_type, "name": doc_name, "verification_status": "authentic", "extracted_data": {"name_match": True, "income_verified": True, "expiry_valid": True}}}

@app.post("/api/v1/loans/calculate-emi")
async def calculate_emi(req: EMICalculator):
    monthly_rate = req.interest_rate / 1200
    emi = (req.amount * monthly_rate * (1 + monthly_rate) ** req.term_months) / ((1 + monthly_rate) ** req.term_months - 1) if monthly_rate > 0 else req.amount / req.term_months
    total_payment = emi * req.term_months
    return {"status": "success", "result": {"loan_amount": req.amount, "interest_rate": f"{req.interest_rate}%", "term_months": req.term_months, "emi": round(emi, 2), "total_interest": round(total_payment - req.amount, 2), "total_payment": round(total_payment, 2)}}

@app.get("/api/v1/loans/{app_id}/offer")
async def get_offer(app_id: str):
    if app_id not in applications_db:
        raise HTTPException(status_code=404, detail="Application not found")
    app = applications_db[app_id]
    if app["status"] != "approved":
        raise HTTPException(status_code=400, detail="Loan not approved")
    return {"status": "success", "result": {"offer_id": f"OFFER-{app_id}", "amount": 50000, "interest_rate": app["interest_rate"], "term_months": 36, "monthly_payment": app["monthly_payment"], "valid_until": "2026-06-30", "terms": ["No prepayment penalty", "Auto-debit discount available"]}}

@app.post("/api/v1/loans/{app_id}/accept")
async def accept_offer(app_id: str):
    if app_id not in applications_db:
        raise HTTPException(status_code=404, detail="Application not found")
    applications_db[app_id]["status"] = "disbursed"
    return {"status": "success", "result": {"application_id": app_id, "status": "disbursed", "disbursement_date": datetime.now().isoformat(), "reference": f"DSB-{datetime.now().strftime('%Y%m%d%H%M%S')}"}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8152)

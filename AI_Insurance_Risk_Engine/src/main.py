from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Insurance Risk Engine", version="1.0.0")
app.include_router(tech_router)

class RiskAssessRequest(BaseModel):
    applicant_age: int
    coverage_amount: float
    health_status: str
    occupation: str
    lifestyle: Optional[dict] = None
    line_of_business: str

class PriceRequest(BaseModel):
    risk_score: float
    coverage_amount: float
    term_years: int
    line_of_business: str

class ReserveRequest(BaseModel):
    line_of_business: str
    accident_year: int
    paid_losses: float
    reported_claims: int

class CatastropheRequest(BaseModel):
    peril_type: str
    location: str
    exposure_value: float
    scenario: Optional[str] = "base"

@app.post("/api/v1/insurance/risk/assess")
async def assess_risk(req: RiskAssessRequest):
    base_risk = 30
    if req.health_status == "poor": base_risk += 25
    if "mining" in req.occupation.lower() or "construction" in req.occupation.lower(): base_risk += 15
    if req.applicant_age > 60: base_risk += 10
    risk_score = min(100, base_risk)
    classification = "preferred" if risk_score < 20 else "standard" if risk_score < 50 else "substandard" if risk_score < 75 else "declined"
    return {"status": "success", "result": {"risk_score": risk_score, "classification": classification, "key_factors": ["age", "health", "occupation"], "modifiers": [{"factor": "smoking", "impact": "+15 points", "applies": False}], "recommended_action": "accept" if classification != "declined" else "decline"}}

@app.post("/api/v1/insurance/risk/price")
async def calculate_premium(req: PriceRequest):
    base_rate = 0.005
    risk_multiplier = 1 + (req.risk_score / 100) * 2
    premium = req.coverage_amount * base_rate * risk_multiplier / (req.term_years ** 0.1)
    return {"status": "success", "result": {"annual_premium": round(premium, 2), "monthly_premium": round(premium / 12, 2), "base_rate": base_rate, "risk_multiplier": round(risk_multiplier, 4), "loadings": [{"type": "age_loading", "amount": round(premium * 0.05, 2)}, {"type": "occupation_loading", "amount": round(premium * 0.03, 2)}], "total_premium": round(premium * 1.08, 2)}}

@app.post("/api/v1/insurance/risk/reserve")
async def calculate_reserve(req: ReserveRequest):
    return {"status": "success", "result": {"line_of_business": req.line_of_business, "accident_year": req.accident_year, "case_reserves": round(req.paid_losses * 0.3, 2), "ibnr_reserve": round(req.paid_losses * 0.15, 2), "total_reserve": round(req.paid_losses * 0.45, 2), "methods": [{"method": "chain_ladder", "estimate": round(req.paid_losses * 0.42, 2)}, {"method": "bornhuetter_ferguson", "estimate": round(req.paid_losses * 0.48, 2)}, {"method": "ml_ensemble", "estimate": round(req.paid_losses * 0.45, 2)}], "selected_method": "ml_ensemble", "confidence_interval": {"p50": round(req.paid_losses * 0.45, 2), "p10": round(req.paid_losses * 0.35, 2), "p90": round(req.paid_losses * 0.60, 2)}}}

@app.post("/api/v1/insurance/risk/catastrophe")
async def catastrophe_model(req: CatastropheRequest):
    return {"status": "success", "result": {"peril": req.peril_type, "location": req.location, "exposure": req.exposure_value, "annual_loss_exceedance": [{"return_period": 10, "loss": round(req.exposure_value * 0.02, 2)}, {"return_period": 50, "loss": round(req.exposure_value * 0.08, 2)}, {"return_period": 100, "loss": round(req.exposure_value * 0.15, 2)}, {"return_period": 250, "loss": round(req.exposure_value * 0.25, 2)}], "aep": 0.015, "oep": 0.012, "var_95": round(req.exposure_value * 0.10, 2), "tvar_95": round(req.exposure_value * 0.18, 2), "scenario_result": req.scenario}}

@app.get("/api/v1/insurance/risk/portfolio")
async def portfolio_risk():
    return {"status": "success", "result": {"total_exposure": 500000000, "risk_based_capital": 65000000, "solvency_ratio": 2.45, "loss_ratio": 0.62, "combined_ratio": 0.95, "concentration": {"line_of_business": {"life": 0.35, "health": 0.25, "property": 0.25, "casualty": 0.15}, "geography": {"USA": 0.50, "Europe": 0.25, "Asia": 0.15, "Other": 0.10}}, "tail_risk": {"var_99": 25000000, "tvar_99": 45000000}}}

@app.post("/api/v1/insurance/risk/segregation")
async def risk_segmentation(segment_params: dict):
    return {"status": "success", "result": {"segments": [{"name": "Low Risk Group A", "size": 15000, "avg_risk_score": 15, "loss_ratio": 0.35}, {"name": "Standard Group B", "size": 25000, "avg_risk_score": 40, "loss_ratio": 0.55}, {"name": "High Risk Group C", "size": 8000, "avg_risk_score": 72, "loss_ratio": 0.82}], "segmentation_model": "gradient_boosting", "lift_chart": [{"decile": 1, "response_rate": 0.02}, {"decile": 5, "response_rate": 0.05}, {"decile": 10, "response_rate": 0.15}]}}

@app.post("/api/v1/insurance/risk/reinsurance")
async def reinsurance_optimization(portfolio_data: dict):
    return {"status": "success", "result": {"recommended_structure": {"type": "excess_of_loss", "retention": 10000000, "limit": 90000000, "premium": 2500000}, "alternatives": [{"type": "quota_share", "cession": 0.30, "premium": 3000000}, {"type": "stop_loss", "attachment": 0.80, "limit": 0.95}], "risk_transfer_efficiency": 0.65, "capital_relief": 12000000}}

@app.get("/api/v1/insurance/risk/report")
async def risk_report(report_type: str = "quarterly"):
    return {"status": "success", "result": {"report_type": report_type, "generated_at": datetime.now().isoformat(), "risk_overview": {"total_risk_score": 42.5, "portfolio_health": "good", "key_risks": ["Natural catastrophe exposure in Florida", "Long-term care claims trend"], "action_items": ["Review FL property rates", "Increase LTC reserves"]}}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8161)

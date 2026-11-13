from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Credit Risk Platform", version="1.0.0")
app.include_router(tech_router)

class RiskScoreRequest(BaseModel):
    entity_id: str
    entity_type: str
    financial_data: dict
    market_data: Optional[dict] = None

class StressTestRequest(BaseModel):
    scenario_name: str
    parameters: dict

class PDRequest(BaseModel):
    entity_id: str
    financial_ratios: dict
    industry: str
    credit_history_months: int

class LGDRequest(BaseModel):
    facility_type: str
    collateral_value: float
    exposure_amount: float
    recovery_rate: Optional[float] = None

@app.post("/api/v1/risk/score")
async def risk_score(req: RiskScoreRequest):
    pd_score = min(100, max(0, 50 - req.financial_data.get("profit_margin", 0) * 2 + req.financial_data.get("debt_ratio", 0) * 10))
    lgd_score = min(100, max(0, 40 - req.financial_data.get("collateral_coverage", 0) * 5 + 20))
    final_score = round(pd_score * 0.6 + lgd_score * 0.4, 2)
    rating = "AAA" if final_score < 15 else "AA" if final_score < 30 else "A" if final_score < 45 else "BBB" if final_score < 55 else "BB" if final_score < 70 else "B" if final_score < 85 else "CCC"
    return {"status": "success", "result": {"entity_id": req.entity_id, "risk_score": final_score, "rating": rating, "pd": round(pd_score / 100, 4), "lgd": round(lgd_score / 100, 4), "confidence_interval": {"lower": max(0, final_score - 5), "upper": min(100, final_score + 5)}}}

@app.get("/api/v1/risk/portfolio")
async def portfolio_risk(portfolio_id: str = "main"):
    return {"status": "success", "result": {"portfolio_id": portfolio_id, "total_exposure": 1250000000, "risk_adjusted_assets": 875000000, "average_risk_score": 42.5, "total_expected_loss": 12500000, "risk_distribution": {"low_risk": 0.35, "medium_risk": 0.45, "high_risk": 0.20}, "concentration": {"top_sector": "Real Estate: 28%", "top_geography": "North America: 45%"}}}

@app.post("/api/v1/risk/stress-test")
async def stress_test(req: StressTestRequest):
    scenarios = {
        "recession": {"pd_multiplier": 2.5, "lgd_multiplier": 1.3, "capital_impact": "+35%"},
        "market_crash": {"pd_multiplier": 3.0, "lgd_multiplier": 1.5, "capital_impact": "+50%"},
        "interest_rate_shock": {"pd_multiplier": 1.8, "lgd_multiplier": 1.1, "capital_impact": "+20%"}
    }
    scenario = scenarios.get(req.scenario_name, {"pd_multiplier": 2.0, "lgd_multiplier": 1.2, "capital_impact": "+25%"})
    return {"status": "success", "result": {"scenario": req.scenario_name, "parameters": req.parameters, "impact": scenario, "projected_losses": {"baseline": 12500000, "stressed": 12500000 * scenario["pd_multiplier"], "capital_shortfall": 5000000}, "passes_threshold": False}}

@app.post("/api/v1/risk/pd-calc")
async def pd_calculation(req: PDRequest):
    pd = max(0.001, min(0.50, 0.02 * (1 - req.financial_ratios.get("interest_coverage", 2) / 10) + 0.03 * req.financial_ratios.get("debt_to_equity", 1) / 5 + 0.01 * max(0, 12 - req.credit_history_months) / 12))
    return {"status": "success", "result": {"entity_id": req.entity_id, "probability_of_default": round(pd, 4), "pd_rating": "Low" if pd < 0.02 else "Moderate" if pd < 0.10 else "High", "methodology": "Merton-style hybrid model", "key_drivers": ["interest_coverage_ratio", "debt_to_equity", "credit_history_length"]}}

@app.post("/api/v1/risk/lgd-calc")
async def lgd_calculation(req: LGDRequest):
    recovery = req.recovery_rate or min(0.8, req.collateral_value / req.exposure_amount if req.exposure_amount > 0 else 0.1)
    lgd = 1 - recovery
    return {"status": "success", "result": {"facility_type": req.facility_type, "loss_given_default": round(lgd, 4), "recovery_rate": round(recovery, 4), "secured_pct": round(req.collateral_value / req.exposure_amount * 100 if req.exposure_amount > 0 else 0, 2)}}

@app.get("/api/v1/risk/exposure")
async def exposure_at_default(entity_id: str = "all"):
    return {"status": "success", "result": {"entity_id": entity_id, "ead": 25000000, "off_balance_sheet": 5000000, "total_credit_exposure": 30000000, "undrawn_commitments": 8000000, "net_exposure": 22000000}}

@app.get("/api/v1/risk/concentration")
async def concentration_risk():
    return {"status": "success", "result": {"hhi_index": 1450, "top_5_exposure_pct": 0.32, "sector_breakdown": {"technology": 0.25, "real_estate": 0.28, "manufacturing": 0.18, "healthcare": 0.15, "energy": 0.14}, "geographic_breakdown": {"north_america": 0.45, "europe": 0.30, "asia_pacific": 0.20, "other": 0.05}, "alerts": ["Sector concentration exceeding 25% threshold for Real Estate"]}}

@app.get("/api/v1/risk/capital")
async def regulatory_capital():
    return {"status": "success", "result": {"rwa": 875000000, "tier_1_capital": 70000000, "tier_2_capital": 25000000, "total_capital": 95000000, "cet1_ratio": 0.08, "tier_1_ratio": 0.10, "total_capital_ratio": 0.12, "leverage_ratio": 0.05, "capital_conservation_buffer": 0.025}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8153)

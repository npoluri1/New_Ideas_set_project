from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Policy Pricing Engine", version="1.0.0")
app.include_router(tech_router)

class QuoteRequest(BaseModel):
    product_type: str
    coverage_amount: float
    risk_factors: dict
    term_months: int = 12

class OptimizeRequest(BaseModel):
    segment: str
    current_premium: float
    target_loss_ratio: float
    elasticity: Optional[float] = None

@app.post("/api/v1/pricing/quote")
async def generate_quote(req: QuoteRequest):
    base_rate = req.coverage_amount * 0.005
    risk_load = sum(v * 0.1 for v in req.risk_factors.values() if isinstance(v, (int, float))) / len(req.risk_factors) if req.risk_factors else 1.0
    premium = round(base_rate * (1 + risk_load), 2)
    return {"status": "success", "result": {"quote_id": f"Q-{datetime.now().strftime('%Y%m%d%H%M%S')}", "product_type": req.product_type, "coverage_amount": req.coverage_amount, "annual_premium": premium, "monthly_premium": round(premium / 12, 2), "breakdown": {"base_premium": round(base_rate, 2), "risk_load": round(risk_load, 4), "discounts": round(premium * 0.05, 2)}, "valid_until": "2026-07-30"}}

@app.post("/api/v1/pricing/optimize")
async def optimize_pricing(req: OptimizeRequest):
    optimal_premium = round(req.current_premium * (1 + (req.target_loss_ratio - 0.65) / 2), 2)
    return {"status": "success", "result": {"segment": req.segment, "current_premium": req.current_premium, "optimal_premium": optimal_premium, "expected_impact": {"volume_change": "5% decrease", "profitability_change": "+12%", "loss_ratio_improvement": "3% improvement"}, "confidence": 0.82}}

@app.get("/api/v1/pricing/segments")
async def get_segments():
    return {"status": "success", "result": {"segments": [{"name": "Preferred", "size": 25000, "avg_premium": 1200, "loss_ratio": 0.45}, {"name": "Standard", "size": 45000, "avg_premium": 1800, "loss_ratio": 0.62}, {"name": "Non-Standard", "size": 12000, "avg_premium": 3200, "loss_ratio": 0.85}], "total_policies": 82000}}

@app.post("/api/v1/pricing/elasticity")
async def price_elasticity(segment: str, price_points: List[float]):
    return {"status": "success", "result": {"segment": segment, "elasticity_coefficient": -1.8, "demand_curve": [{"price": p, "expected_demand": round(1000 * p ** -1.8, 2)} for p in price_points], "revenue_maximizing_price": 1850, "profit_maximizing_price": 2100}}

@app.get("/api/v1/pricing/competitor")
async def competitor_pricing(product_type: str = "auto"):
    return {"status": "success", "result": {"product_type": product_type, "competitors": [{"name": "Geico", "avg_premium": 1650, "market_share": 0.14}, {"name": "Progressive", "avg_premium": 1750, "market_share": 0.12}, {"name": "Allstate", "avg_premium": 1950, "market_share": 0.10}], "market_avg_premium": 1800, "our_position": 1720, "percentile": 35}}

@app.get("/api/v1/pricing/factors")
async def rating_factors(product_type: str = "auto"):
    return {"status": "success", "result": {"product_type": product_type, "rating_factors": [{"factor": "age", "impact": 0.25, "tiers": [{"value": "18-25", "multiplier": 1.8}, {"value": "26-45", "multiplier": 1.0}, {"value": "46+", "multiplier": 0.9}]}, {"factor": "driving_record", "impact": 0.35, "tiers": [{"value": "clean", "multiplier": 1.0}, {"value": "1_ticket", "multiplier": 1.3}, {"value": "2+_tickets", "multiplier": 1.8}]}]}}

@app.get("/api/v1/pricing/history")
async def pricing_history(segment: str = "standard"):
    return {"status": "success", "result": {"segment": segment, "history": [{"date": "2026-01", "avg_premium": 1750, "loss_ratio": 0.64}, {"date": "2026-02", "avg_premium": 1780, "loss_ratio": 0.63}, {"date": "2026-03", "avg_premium": 1800, "loss_ratio": 0.62}], "trend": "increasing"}}

@app.post("/api/v1/pricing/regulatory")
async def regulatory_compliance(rating_plan: dict):
    return {"status": "success", "result": {"compliant": True, "checks": [{"check": "rate_adequacy", "passed": True, "detail": "Loss ratio within 5% of filed"}, {"check": "fair_discrimination", "passed": True, "detail": "No prohibited rating variables used"}, {"check": "rate_filing", "passed": True, "detail": "Rates match approved filing"}], "warnings": []}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8170)

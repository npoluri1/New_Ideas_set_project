from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import uuid
import time
from core_tech import router as tech_router

app = FastAPI(title="AI Dynamic Pricing Engine", version="1.0.0")
app.include_router(tech_router)

class PriceOptimizeRequest(BaseModel):
    product_id: str
    current_price_usd: float
    inventory: Optional[int] = None
    target: Optional[str] = "revenue"
    constraints: Optional[dict] = None

class BatchPriceRequest(BaseModel):
    products: List[PriceOptimizeRequest]
    strategy: Optional[str] = "individual"

class PricingRulesRequest(BaseModel):
    product_id: Optional[str] = None
    category: Optional[str] = None
    min_price_usd: float
    max_price_usd: float
    rules: Optional[dict] = None

class PromotionRequest(BaseModel):
    product_id: str
    base_price_usd: float
    budget_usd: Optional[float] = None
    duration_days: Optional[int] = 7
    target_roas: Optional[float] = 5.0

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "ai-dynamic-pricing"}

@app.post("/api/v1/pricing/optimize")
async def optimize_price(req: PriceOptimizeRequest):
    return {
        "status": "success",
        "product_id": req.product_id,
        "current_price_usd": req.current_price_usd,
        "recommended_price_usd": 47.99,
        "expected_impact": {
            "revenue_change_pct": 8.5,
            "volume_change_pct": -3.2,
            "margin_change_pct": 5.8
        },
        "confidence": 0.85,
        "elasticity": -1.8,
        "strategy": "demand_based",
        "factors": ["competitor_price_49.99", "high_demand", "low_inventory"]
    }

@app.post("/api/v1/pricing/batch")
async def batch_optimize(req: BatchPriceRequest):
    batch_id = str(uuid.uuid4())
    return {
        "status": "success",
        "batch_id": batch_id,
        "results": [
            {"product_id": req.products[0].product_id, "current": 49.99, "recommended": 47.99, "change_pct": -4.0, "confidence": 0.85},
            {"product_id": req.products[1].product_id, "current": 29.99, "recommended": 32.99, "change_pct": 10.0, "confidence": 0.82}
        ],
        "expected_total_revenue_impact_pct": 5.2
    }

@app.get("/api/v1/pricing/elasticity/{product_id}")
async def get_elasticity(product_id: str):
    return {
        "status": "success",
        "product_id": product_id,
        "price_elasticity": -1.8,
        "elasticity_curve": [
            {"price_usd": 39.99, "demand": 1200},
            {"price_usd": 44.99, "demand": 1000},
            {"price_usd": 49.99, "demand": 800},
            {"price_usd": 54.99, "demand": 550}
        ],
        "revenue_maximizing_price": 47.99,
        "profit_maximizing_price": 52.99,
        "confidence": 0.88
    }

@app.post("/api/v1/pricing/rules")
async def set_pricing_rules(req: PricingRulesRequest):
    return {
        "status": "success",
        "rules_id": str(uuid.uuid4()),
        "product_id": req.product_id,
        "price_bounds": {"min": req.min_price_usd, "max": req.max_price_usd},
        "rules_applied": ["no_discount_below_cost", "max_change_15pct_daily"],
        "active": True
    }

@app.get("/api/v1/pricing/history/{product_id}")
async def get_price_history(product_id: str):
    return {
        "status": "success",
        "product_id": product_id,
        "price_history": [
            {"date": "2026-05-25", "price_usd": 49.99, "action": "ai_optimized"},
            {"date": "2026-05-20", "price_usd": 54.99, "action": "manual"},
            {"date": "2026-05-15", "price_usd": 49.99, "action": "promotion_end"}
        ],
        "average_price_usd": 51.25,
        "price_volatility_pct": 5.2
    }

@app.post("/api/v1/pricing/promotion")
async def optimize_promotion(req: PromotionRequest):
    return {
        "status": "success",
        "product_id": req.product_id,
        "recommended_promo_price_usd": 39.99,
        "discount_pct": 20.0,
        "expected_volume_uplift_pct": 45.0,
        "expected_revenue_usd": 48000,
        "roas_estimate": 6.5,
        "cannibalization_risk": "low"
    }

@app.get("/api/v1/pricing/impact")
async def get_pricing_impact():
    return {
        "status": "success",
        "price_changes_today": 125,
        "revenue_impact_pct": 3.2,
        "margin_impact_pct": -0.5,
        "volume_impact_pct": 5.8,
        "win_rate_pct": 52.3,
        "price_competitiveness_score": 0.78
    }

@app.post("/api/v1/pricing/competitor")
async def track_competitor(req: PriceOptimizeRequest):
    return {
        "status": "success",
        "product_id": req.product_id,
        "our_price_usd": req.current_price_usd,
        "competitor_prices": [
            {"competitor": "Comp_A", "price_usd": 49.99, "in_stock": True},
            {"competitor": "Comp_B", "price_usd": 54.99, "in_stock": True},
            {"competitor": "Comp_C", "price_usd": 44.99, "in_stock": False}
        ],
        "price_position": "mid_range",
        "recommendation": "Maintain current price - good competitive position"
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8225)

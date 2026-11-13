from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Insurance Marketplace Platform", version="1.0.0")
app.include_router(tech_router)

class SearchRequest(BaseModel):
    product_type: str
    coverage_amount: float
    zip_code: str
    customer_info: Optional[dict] = None

class CompareRequest(BaseModel):
    product_type: str
    coverage_amount: float
    customer_info: dict

class PurchaseRequest(BaseModel):
    quote_id: str
    customer_info: dict
    payment_info: dict

quotes_db = []

@app.post("/api/v1/marketplace/search")
async def search_products(req: SearchRequest):
    return {"status": "success", "result": {"products_found": 15, "carriers": 5, "quotes": [{"carrier": "Progressive", "premium": 1650, "coverage": req.coverage_amount, "rating": "A+"}, {"carrier": "Geico", "premium": 1580, "coverage": req.coverage_amount, "rating": "A++"}, {"carrier": "Allstate", "premium": 1820, "coverage": req.coverage_amount, "rating": "A"}], "avg_premium": 1683, "lowest_premium": 1580, "price_range": {"min": 1580, "max": 2100}}}

@app.post("/api/v1/marketplace/compare")
async def compare_quotes(req: CompareRequest):
    return {"status": "success", "result": {"comparison": [{"carrier": "Geico", "monthly_premium": 132, "annual_premium": 1580, "deductible": 500, "coverage_details": {"liability": "100/300", "collision": 500, "comprehensive": 500}, "rating": "A++", "features": ["Accident forgiveness", "Roadside assistance"]}, {"carrier": "Progressive", "monthly_premium": 138, "annual_premium": 1650, "deductible": 500, "coverage_details": {"liability": "100/300", "collision": 500, "comprehensive": 500}, "rating": "A+", "features": ["Name your price", "Snapshot discount"]}], "recommended": "Geico", "savings": 70}}

@app.post("/api/v1/marketplace/recommend")
async def recommend_products(customer_profile: dict):
    return {"status": "success", "result": {"recommendations": [{"product": "Auto Insurance - Liability Plus", "match_score": 95, "reason": "Matched to driving profile"}, {"product": "Renters Insurance", "match_score": 78, "reason": "Living in rental property"}, {"product": "Umbrella Policy", "match_score": 62, "reason": "Asset protection need"}], "bundling_savings": 180}}

@app.get("/api/v1/marketplace/quotes/{quote_id}")
async def get_quote(quote_id: str):
    return {"status": "success", "result": {"quote_id": quote_id, "carrier": "Geico", "product": "Auto Insurance", "premium": 1580, "coverage": {"liability": "100/300", "collision": 500, "comprehensive": 500}, "valid_until": "2026-07-30", "discounts": ["Safe driver - 15%", "Multi-policy - 10%"]}}

@app.post("/api/v1/marketplace/purchase")
async def purchase_policy(req: PurchaseRequest):
    policy_id = f"POL-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    return {"status": "success", "result": {"policy_id": policy_id, "quote_id": req.quote_id, "status": "active", "effective_date": datetime.now().isoformat(), "expiration_date": "2027-05-30", "payment_schedule": "monthly", "next_payment": req.customer_info.get("payment_info", {}).get("amount", 132)}}

@app.get("/api/v1/marketplace/carriers")
async def list_carriers():
    return {"status": "success", "result": {"carriers": [{"name": "Geico", "rating": "A++", "products": ["auto", "home", "renters"], "market_share": 0.14}, {"name": "Progressive", "rating": "A+", "products": ["auto", "home", "boat"], "market_share": 0.12}, {"name": "Allstate", "rating": "A", "products": ["auto", "home", "life"], "market_share": 0.10}], "count": 3}}

@app.get("/api/v1/marketplace/reviews")
async def carrier_reviews(carrier: str = None):
    return {"status": "success", "result": {"reviews": [{"carrier": "Geico", "avg_rating": 4.2, "reviews_count": 12500, "topics": {"claims": 4.0, "customer_service": 4.3, "pricing": 4.5}}]}}

@app.get("/api/v1/marketplace/analytics")
async def marketplace_analytics():
    return {"status": "success", "result": {"total_searches": 85000, "total_quotes": 45000, "conversion_rate": 0.12, "avg_premium": 1680, "top_carrier": "Geico", "carrier_market_share": [{"carrier": "Geico", "share": 0.28}, {"carrier": "Progressive", "share": 0.24}, {"carrier": "Allstate", "share": 0.18}], "customer_satisfaction": 4.3}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8172)

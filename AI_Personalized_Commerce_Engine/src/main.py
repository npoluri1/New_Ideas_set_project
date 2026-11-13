from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import uuid
import time
from core_tech import router as tech_router

app = FastAPI(title="AI Personalized Commerce Engine", version="1.0.0")
app.include_router(tech_router)

class PersonalizeProductsRequest(BaseModel):
    customer_id: str
    category: Optional[str] = None
    count: Optional[int] = 10
    context: Optional[dict] = None

class ProfileRequest(BaseModel):
    customer_id: str
    include_preferences: Optional[bool] = True

class EventRequest(BaseModel):
    customer_id: str
    event_type: str
    product_id: Optional[str] = None
    metadata: Optional[dict] = None

class CampaignRequest(BaseModel):
    name: str
    segment_id: str
    content: dict
    schedule: Optional[dict] = None

class SegmentRequest(BaseModel):
    name: str
    rules: dict
    priority: Optional[int] = 5

profiles = {}
segments = {}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "ai-personalized-commerce"}

@app.post("/api/v1/personalize/products")
async def get_personalized_products(req: PersonalizeProductsRequest):
    return {
        "status": "success",
        "customer_id": req.customer_id,
        "products": [
            {"id": "prod_001", "name": "Premium Headphones", "price_usd": 129.99, "score": 0.95, "reason": "Based on your browsing history"},
            {"id": "prod_002", "name": "Phone Case", "price_usd": 19.99, "score": 0.88, "reason": "Frequently bought together"},
            {"id": "prod_003", "name": "USB-C Hub", "price_usd": 34.99, "score": 0.82, "reason": "Trending in electronics"}
        ],
        "personalization_id": str(uuid.uuid4()),
        "strategy": "hybrid_collaborative_content"
    }

@app.post("/api/v1/personalize/content")
async def get_personalized_content(req: PersonalizeProductsRequest):
    return {
        "status": "success",
        "customer_id": req.customer_id,
        "content": {
            "hero_banner": {"url": "/banners/electronics_sale.jpg", "alt": "Electronics Sale"},
            "featured_category": "smart_home",
            "promotional_message": "Complete your setup - 15% off accessories",
            "sort_order": "recommended"
        }
    }

@app.post("/api/v1/personalize/search")
async def personalized_search(req: PersonalizeProductsRequest):
    return {
        "status": "success",
        "customer_id": req.customer_id,
        "query": req.context.get("query", ""),
        "results": [
            {"product": "Wireless Headphones", "relevance": 0.95, "personalized": True},
            {"product": "Bluetooth Speaker", "relevance": 0.82, "personalized": True}
        ],
        "total_results": 25,
        "search_id": str(uuid.uuid4())
    }

@app.get("/api/v1/personalize/profile/{customer_id}")
async def get_profile(customer_id: str):
    return {
        "status": "success",
        "customer_id": customer_id,
        "profile": {
            "preferences": {"categories": ["electronics", "accessories"], "brands": ["brand_a", "brand_b"]},
            "recently_viewed": [{"product": "Laptop Pro", "timestamp": "2026-05-30T12:00:00Z"}],
            "abandoned_cart": [{"product": "Wireless Mouse", "price_usd": 49.99, "abandoned_at": "2026-05-29T18:30:00Z"}],
            "lifetime_value_segment": "high",
            "predicted_churn_risk": 0.12
        }
    }

@app.post("/api/v1/personalize/event")
async def track_event(req: EventRequest):
    return {
        "status": "success",
        "event_id": str(uuid.uuid4()),
        "customer_id": req.customer_id,
        "profile_updated": True,
        "recommendations_invalidated": req.event_type in ["purchase", "cart_add"]
    }

@app.post("/api/v1/personalize/campaign")
async def create_campaign(req: CampaignRequest):
    campaign_id = str(uuid.uuid4())
    return {
        "status": "success",
        "campaign_id": campaign_id,
        "targeted_customers": 12500,
        "expected_lift_pct": 15.2,
        "estimated_revenue_usd": 285000,
        "personalization_level": "1:1"
    }

@app.get("/api/v1/personalize/performance")
async def get_performance():
    return {
        "status": "success",
        "metrics": {
            "recommendation_ctr_pct": 8.5,
            "personalization_lift_pct": 22.3,
            "aov_improvement_pct": 12.5,
            "revenue_per_visitor_usd": 4.25
        },
        "model_health": "good",
        "a_b_test_results": {"variant_b_wins": True, "lift_pct": 8.2, "confidence": 0.95}
    }

@app.post("/api/v1/personalize/segment")
async def create_segment(req: SegmentRequest):
    segment_id = str(uuid.uuid4())
    segments[segment_id] = req.dict()
    return {
        "status": "success",
        "segment_id": segment_id,
        "estimated_size": 8500,
        "rules_evaluated": True,
        "activation_status": "active"
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8223)

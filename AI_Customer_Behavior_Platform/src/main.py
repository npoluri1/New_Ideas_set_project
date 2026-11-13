from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import uuid
import time
from core_tech import router as tech_router

app = FastAPI(title="AI Customer Behavior Platform", version="1.0.0")
app.include_router(tech_router)

class AnalyzeRequest(BaseModel):
    customer_id: str
    timeframe_days: Optional[int] = 90
    metrics: Optional[List[str]] = None

class ChurnPredictRequest(BaseModel):
    customer_id: str
    features: Optional[dict] = None

class SegmentRequest(BaseModel):
    criteria: Optional[dict] = None
    algorithm: Optional[str] = "rfm"
    num_segments: Optional[int] = 4

class SentimentRequest(BaseModel):
    text: str
    source: Optional[str] = "review"
    customer_id: Optional[str] = None

class NextBestActionRequest(BaseModel):
    customer_id: str
    context: Optional[dict] = None

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "ai-customer-behavior"}

@app.post("/api/v1/behavior/analyze")
async def analyze_behavior(req: AnalyzeRequest):
    return {
        "status": "success",
        "customer_id": req.customer_id,
        "behavioral_profile": {
            "visit_frequency": "4.2 visits/week",
            "avg_session_duration_min": 12.5,
            "preferred_channel": "mobile_app",
            "purchase_frequency": "monthly",
            "avg_basket_size_usd": 85.00,
            "product_categories": ["electronics", "accessories"],
            "price_sensitivity": "medium",
            "loyalty_score": 72.5
        },
        "lifecycle_stage": "growth",
        "predicted_ltv_usd": 1250
    }

@app.get("/api/v1/behavior/journey/{customer_id}")
async def get_journey(customer_id: str):
    return {
        "status": "success",
        "customer_id": customer_id,
        "journey_map": [
            {"stage": "awareness", "channel": "social_media", "date": "2026-04-15", "actions": 3},
            {"stage": "consideration", "channel": "website", "date": "2026-04-20", "actions": 8},
            {"stage": "purchase", "channel": "mobile_app", "date": "2026-04-25", "actions": 1},
            {"stage": "support", "channel": "chat", "date": "2026-05-01", "actions": 2},
            {"stage": "repeat", "channel": "mobile_app", "date": "2026-05-15", "actions": 1}
        ],
        "drop_off_points": ["checkout_page_exit"],
        "time_to_conversion_days": 10
    }

@app.post("/api/v1/behavior/predict-churn")
async def predict_churn(req: ChurnPredictRequest):
    return {
        "status": "success",
        "customer_id": req.customer_id,
        "churn_probability": 0.23,
        "risk_level": "low",
        "key_factors": [
            {"factor": "purchase_frequency_decrease", "impact": 0.35},
            {"factor": "support_ticket_increase", "impact": 0.25},
            {"factor": "price_sensitivity", "impact": 0.15}
        ],
        "recommended_actions": ["Send re-engagement offer", "Proactive support outreach"],
        "predicted_churn_timeframe_days": 60
    }

@app.post("/api/v1/behavior/segment")
async def segment_customers(req: SegmentRequest):
    return {
        "status": "success",
        "segments": [
            {"name": "Champions", "size": 15000, "avg_ltv_usd": 2500, "characteristics": "high frequency, high value"},
            {"name": "Loyal", "size": 25000, "avg_ltv_usd": 1200, "characteristics": "regular purchases"},
            {"name": "At Risk", "size": 8000, "avg_ltv_usd": 450, "characteristics": "declining engagement"},
            {"name": "New", "size": 12000, "avg_ltv_usd": 150, "characteristics": "single purchase"}
        ],
        "algorithm": req.algorithm,
        "silhouette_score": 0.65
    }

@app.post("/api/v1/behavior/sentiment")
async def analyze_sentiment(req: SentimentRequest):
    return {
        "status": "success",
        "sentiment": "positive",
        "score": 0.82,
        "confidence": 0.92,
        "aspects": [
            {"aspect": "product_quality", "sentiment": "positive", "score": 0.85},
            {"aspect": "delivery", "sentiment": "neutral", "score": 0.55},
            {"aspect": "customer_service", "sentiment": "positive", "score": 0.78}
        ],
        "key_phrases": ["great product", "fast shipping", "excellent quality"]
    }

@app.get("/api/v1/behavior/insights")
async def get_insights():
    return {
        "status": "success",
        "insights": [
            {"finding": "Mobile app users have 30% higher LTV", "confidence": 0.95, "actionable": True},
            {"finding": "Tuesday evening has highest conversion rate", "confidence": 0.88, "actionable": True},
            {"finding": "Chat support interaction increases retention by 25%", "confidence": 0.82, "actionable": True}
        ]
    }

@app.post("/api/v1/behavior/next-best-action")
async def next_best_action(req: NextBestActionRequest):
    return {
        "status": "success",
        "customer_id": req.customer_id,
        "next_best_action": "send_personalized_recommendation",
        "channel": "email",
        "content": "Based on your recent interest in wireless audio",
        "expected_impact": {"conversion_probability": 0.28, "revenue_usd": 85},
        "alt_actions": ["offer_loyalty_discount", "request_review"]
    }

@app.get("/api/v1/behavior/dashboard")
async def get_dashboard():
    return {
        "status": "success",
        "active_customers": 45000,
        "churn_rate_pct": 5.2,
        "customer_satisfaction_score": 4.2,
        "net_promoter_score": 42,
        "repeat_purchase_rate_pct": 35.2,
        "average_ltv_usd": 850,
        "engagement_score": 72.5
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8226)

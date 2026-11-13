from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn, uuid, datetime
from core_tech import router as tech_router

app = FastAPI(title="AI Civic Intelligence Platform", version="1.0.0")
app.include_router(tech_router)

class FeedbackAnalysisRequest(BaseModel):
    feedback_text: str
    source: str
    category: Optional[str] = None
    location: Optional[dict] = None

class ConsultationCreateRequest(BaseModel):
    title: str
    description: str
    questions: List[str]
    target_audience: Optional[str] = "public"
    duration_days: int = 30

class PetitionAnalysisRequest(BaseModel):
    petition_text: str
    signatures: int
    target_authority: str

@app.post("/api/v1/feedback/analyze")
async def analyze_feedback(req: FeedbackAnalysisRequest):
    return {
        "status": "success",
        "result": {
            "analysis_id": str(uuid.uuid4()),
            "sentiment": "negative",
            "sentiment_score": 0.28,
            "topics": ["public_transport", "delays"],
            "urgency": "medium",
            "extracted_issues": [
                {"issue": "Bus frequency reduced on route 154", "impact": "high"},
                {"issue": "Peak hour overcrowding", "impact": "medium"}
            ],
            "recommended_action": "Escalate to LTA for review"
        }
    }

@app.get("/api/v1/sentiment/trends")
async def get_sentiment_trends(date_from: str = None, date_to: str = None, topic: Optional[str] = None):
    return {
        "status": "success",
        "result": {
            "overall_sentiment": 0.65,
            "trends": [
                {"date": "2026-05-01", "score": 0.62},
                {"date": "2026-05-15", "score": 0.58},
                {"date": "2026-05-30", "score": 0.65}
            ],
            "topics_breakdown": {
                "housing": {"positive": 45, "negative": 30, "neutral": 25},
                "transport": {"positive": 35, "negative": 45, "neutral": 20},
                "healthcare": {"positive": 55, "negative": 20, "neutral": 25}
            },
            "volume_total": 45230
        }
    }

@app.get("/api/v1/topics/emerging")
async def get_emerging_topics():
    return {
        "status": "success",
        "result": {
            "emerging_topics": [
                {"topic": "Electric vehicle charging infrastructure", "momentum": 0.85, "volume_change": "+45%"},
                {"topic": "Flexible work arrangements policy", "momentum": 0.72, "volume_change": "+28%"},
                {"topic": "Community garden program", "momentum": 0.45, "volume_change": "+12%"}
            ],
            "declining_topics": ["Parking availability", "Hawker centre renovation"]
        }
    }

@app.post("/api/v1/consultation/create")
async def create_consultation(req: ConsultationCreateRequest):
    return {
        "status": "success",
        "result": {
            "consultation_id": f"CNS-{uuid.uuid4().hex[:8].upper()}",
            "title": req.title,
            "status": "active",
            "participation_goal": 5000,
            "url": f"/consultations/{uuid.uuid4().hex[:8]}",
            "created_at": str(datetime.datetime.now())
        }
    }

@app.get("/api/v1/consultation/results")
async def get_consultation_results(consultation_id: str):
    return {
        "status": "success",
        "result": {
            "consultation_id": consultation_id,
            "total_responses": 3421,
            "demographics": {
                "age_groups": {"18-30": 35, "31-50": 42, "51+": 23},
                "regions": {"east": 28, "west": 25, "north": 22, "south": 15, "central": 10}
            },
            "key_findings": [
                {"question": "Support for new park connector?", "yes": 78, "no": 12, "undecided": 10},
                {"question": "Preferred operating hours?", "morning": 45, "evening": 35, "24hrs": 20}
            ]
        }
    }

@app.get("/api/v1/civic/metrics")
async def get_civic_metrics():
    return {
        "status": "success",
        "result": {
            "engagement_score": 72.5,
            "active_participants": 45231,
            "feedback_processed": 128450,
            "average_response_time": "48 hours",
            "satisfaction_rate": 86.3,
            "consultatations_active": 12,
            "petitions_active": 45
        }
    }

@app.post("/api/v1/petition/analyze")
async def analyze_petition(req: PetitionAnalysisRequest):
    return {
        "status": "success",
        "result": {
            "analysis_id": str(uuid.uuid4()),
            "petition_id": f"PET-{uuid.uuid4().hex[:8].upper()}",
            "legitimacy_score": 92.5,
            "predicted_success_rate": 0.65,
            "similar_petitions": [
                {"title": "Improve bus services in Sengkang", "outcome": "successful", "signatures": 15200}
            ],
            "recommended_response": "Acknowledge and review with relevant agency within 14 days"
        }
    }

@app.get("/api/v1/community/pulse")
async def get_community_pulse(area: Optional[str] = None):
    return {
        "status": "success",
        "result": {
            "area": area or "nationwide",
            "pulse_score": 74.2,
            "mood": "generally positive",
            "top_concerns": [
                {"rank": 1, "issue": "Cost of living", "intensity": 0.82},
                {"rank": 2, "issue": "Public transport reliability", "intensity": 0.68},
                {"rank": 3, "issue": "Housing affordability", "intensity": 0.65}
            ],
            "positive_highlights": ["New community events initiative well received"]
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8259)

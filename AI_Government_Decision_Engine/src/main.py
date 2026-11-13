from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn, uuid, datetime
from core_tech import router as tech_router

app = FastAPI(title="AI Government Decision Engine", version="1.0.0")
app.include_router(tech_router)

class DecisionAnalyzeRequest(BaseModel):
    decision_title: str
    context: str
    options: List[str]
    stakeholders: List[str]
    constraints: Optional[List[str]] = None

class RecommendationRequest(BaseModel):
    decision_id: str
    criteria: List[str]
    weights: Optional[dict] = None

class ImpactRequest(BaseModel):
    decision_id: str
    impact_categories: List[str]
    time_horizon_years: int = 5

class DecisionTrackRequest(BaseModel):
    decision_id: str
    outcome: str
    actual_results: dict
    lessons_learned: Optional[str] = None

@app.post("/api/v1/decision/analyze")
async def analyze_decision(req: DecisionAnalyzeRequest):
    return {
        "status": "success",
        "result": {
            "analysis_id": str(uuid.uuid4()),
            "decision_summary": f"Analysis of '{req.decision_title}' with {len(req.options)} options across {len(req.stakeholders)} stakeholders.",
            "option_rankings": [
                {"option": o, "score": round(85.0 - i*10.0, 1), "risk_level": "medium"} for i, o in enumerate(req.options)
            ],
            "stakeholder_impact": {
                s: {"alignment": round(70.0 + i*5.0, 1)} for i, s in enumerate(req.stakeholders)
            },
            "key_trade_offs": ["Option A favors economic growth, Option B favors equity"]
        }
    }

@app.post("/api/v1/decision/recommend")
async def get_recommendation(req: RecommendationRequest):
    return {
        "status": "success",
        "result": {
            "recommendation_id": str(uuid.uuid4()),
            "recommended_option": "Option B - Phased Implementation",
            "confidence": 0.84,
            "reasoning": "Option B offers best balance of economic impact and social equity with moderate implementation risk.",
            "supporting_evidence": [
                "Similar policy in Sweden showed 3.2% GDP improvement",
                "Stakeholder alignment score: 82%"
            ],
            "alternative_considered": "Option C with modified timeline"
        }
    }

@app.get("/api/v1/decision/history")
async def get_history(domain: Optional[str] = None, status: Optional[str] = None):
    return {
        "status": "success",
        "result": {
            "decisions": [
                {"id": "DEC-001", "title": "Carbon Tax Rate Review", "status": "approved", "date": "2026-05-15"},
                {"id": "DEC-002", "title": "Housing Grant Expansion", "status": "pending", "date": "2026-05-20"}
            ],
            "total": 156,
            "accuracy_rate": 91.2
        }
    }

@app.post("/api/v1/decision/impact")
async def assess_impact(req: ImpactRequest):
    return {
        "status": "success",
        "result": {
            "impact_assessment_id": str(uuid.uuid4()),
            "decision_id": req.decision_id,
            "impact_categories": {
                "economic": {"score": 72.5, "description": "Moderate positive GDP impact after 2 years"},
                "social": {"score": 65.0, "description": "Mixed social outcomes, benefits lower-income groups"},
                "environmental": {"score": 88.0, "description": "Significant positive environmental impact"}
            },
            "overall_impact_score": 75.2,
            "timeline": {"short_term": "Disruption in transition", "long_term": "Sustainable growth"}
        }
    }

@app.get("/api/v1/decision/risk")
async def get_risk(decision_id: str):
    return {
        "status": "success",
        "result": {
            "decision_id": decision_id,
            "overall_risk_score": 35.5,
            "risk_factors": [
                {"category": "implementation", "probability": 0.45, "impact": "high", "mitigation": "Phased rollout"},
                {"category": "legal", "probability": 0.15, "impact": "medium", "mitigation": "Legal review completed"},
                {"category": "public_acceptance", "probability": 0.55, "impact": "medium", "mitigation": "Public consultation"}
            ],
            "risk_level": "moderate"
        }
    }

@app.post("/api/v1/decision/track")
async def track_outcome(req: DecisionTrackRequest):
    return {
        "status": "success",
        "result": {
            "tracking_id": str(uuid.uuid4()),
            "decision_id": req.decision_id,
            "recorded": True,
            "model_update": "Decision model updated with new outcome data",
            "accuracy_impact": "+2.1% improvement"
        }
    }

@app.get("/api/v1/decision/insights")
async def get_insights(decision_id: str):
    return {
        "status": "success",
        "result": {
            "decision_id": decision_id,
            "patterns": [
                "Similar decisions in transport sector had 90% success rate",
                "Optimal decision time: within 30 days of analysis"
            ],
            "bias_flags": [
                {"type": "confirmation_bias", "severity": "low", "evidence": "Overweighting of positive precedents"}
            ],
            "suggested_improvements": ["Include broader stakeholder consultation"]
        }
    }

@app.post("/api/v1/decision/approve")
async def approve_decision(decision_id: str, approver: str, comments: Optional[str] = None):
    return {
        "status": "success",
        "result": {
            "decision_id": decision_id,
            "approved_by": approver,
            "status": "approved",
            "approved_at": str(datetime.datetime.now()),
            "reference_number": f"GOV-DEC-{uuid.uuid4().hex[:8].upper()}"
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8258)

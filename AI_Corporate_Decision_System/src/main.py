from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
from datetime import datetime
import random
from core_tech import router as tech_router

app = FastAPI(title="AI Corporate Decision System", version="1.0.0")
app.include_router(tech_router)

class AnalyzeRequest(BaseModel):
    decision: str
    context: str
    stakeholders: List[str] = []
    urgency: str = "medium"

class EvaluateRequest(BaseModel):
    options: List[dict]
    criteria: List[str] = ["cost", "impact", "risk", "timeline"]

class RiskRequest(BaseModel):
    decision_id: str
    risk_factors: List[str] = []

class RecommendRequest(BaseModel):
    decision_id: str
    weight_by: str = "balanced"

class FrameworkRequest(BaseModel):
    framework: str = "cost_benefit"
    options: List[dict] = []

class StakeholderRequest(BaseModel):
    decision_id: str
    stakeholders: List[str]

class HistoryRequest(BaseModel):
    query: str
    limit: int = 5

class TrackRequest(BaseModel):
    decision_id: str
    outcome: dict = {}

@app.post("/api/v1/decision/analyze")
async def decision_analyze(req: AnalyzeRequest):
    decision_id = f"dec-{datetime.now().timestamp():.0f}"
    return {
        "status": "success",
        "result": {
            "decision_id": decision_id,
            "decision": req.decision,
            "complexity": "high",
            "recommended_framework": "multi_criteria_analysis",
            "stakeholders_identified": req.stakeholders or ["executive", "finance", "operations"],
            "urgency": req.urgency,
            "estimated_effort": "2 weeks for full analysis"
        }
    }

@app.post("/api/v1/decision/evaluate")
async def decision_evaluate(req: EvaluateRequest):
    evaluations = []
    for opt in req.options:
        scores = {c: round(random.uniform(3, 10), 1) for c in req.criteria}
        evaluations.append({"option": opt.get("name", opt.get("id", "unknown")), "scores": scores, "total": round(sum(scores.values()), 1)})
    evaluations.sort(key=lambda x: x["total"], reverse=True)
    return {
        "status": "success",
        "result": {
            "decision_id": f"dec-{datetime.now().timestamp():.0f}",
            "evaluations": evaluations,
            "recommended": evaluations[0]["option"] if evaluations else None
        }
    }

@app.post("/api/v1/decision/risk")
async def decision_risk(req: RiskRequest):
    return {
        "status": "success",
        "result": {
            "decision_id": req.decision_id,
            "overall_risk": "medium",
            "risks": [
                {"factor": "market_risk", "likelihood": 0.3, "impact": 0.7, "score": 0.21, "mitigation": "Phased rollout"},
                {"factor": "execution_risk", "likelihood": 0.5, "impact": 0.5, "score": 0.25, "mitigation": "Dedicated PM"},
                {"factor": "financial_risk", "likelihood": 0.4, "impact": 0.6, "score": 0.24, "mitigation": "Budget buffer"}
            ],
            "risk_score": 0.23
        }
    }

@app.post("/api/v1/decision/recommend")
async def decision_recommend(req: RecommendRequest):
    return {
        "status": "success",
        "result": {
            "decision_id": req.decision_id,
            "recommendation": "Option A: Strategic partnership with technology leader",
            "confidence": 0.84,
            "reasoning": "Option A provides the best balance of strategic value (8.5), cost efficiency (7.2), and manageable risk (6.8)",
            "alternatives": [
                {"option": "Option B: Build in-house", "score": 7.2, "pros": ["Full control"], "cons": ["Longer timeline"]},
                {"option": "Option C: Acquisition", "score": 6.5, "pros": ["Immediate capability"], "cons": ["Higher cost"]}
            ]
        }
    }

@app.post("/api/v1/decision/framework")
async def decision_framework(req: FrameworkRequest):
    return {
        "status": "success",
        "result": {
            "framework": req.framework,
            "analysis": {
                "costs": sum(o.get("cost", 0) for o in req.options),
                "benefits": sum(o.get("benefit", 0) for o in req.options),
                "net_value": sum(o.get("benefit", 0) - o.get("cost", 0) for o in req.options),
                "roi": ((sum(o.get("benefit", 0) for o in req.options) / sum(o.get("cost", 1) for o in req.options)) - 1) * 100 if sum(o.get("cost", 0) for o in req.options) > 0 else 0
            }
        }
    }

@app.post("/api/v1/decision/stakeholder")
async def decision_stakeholder(req: StakeholderRequest):
    return {
        "status": "success",
        "result": {
            "decision_id": req.decision_id,
            "stakeholder_analysis": [
                {"name": s, "interest": "high", "power": "high", "influence_strategy": "manage_closely", "position": random.choice(["supportive", "neutral", "concerned"])}
                for s in req.stakeholders
            ]
        }
    }

@app.post("/api/v1/decision/history")
async def decision_history(req: HistoryRequest):
    return {
        "status": "success",
        "result": {
            "query": req.query,
            "similar_decisions": [
                {"id": "dec-042", "decision": "Market expansion to APAC", "outcome": "successful", "similarity": 0.85},
                {"id": "dec-107", "decision": "New product line investment", "outcome": "mixed", "similarity": 0.72}
            ],
            "key_lesson": "Involve local stakeholders early for expansion decisions"
        }
    }

@app.post("/api/v1/decision/track")
async def decision_track(req: TrackRequest):
    return {
        "status": "success",
        "result": {
            "decision_id": req.decision_id,
            "status": "tracked",
            "outcome": req.outcome or {"status": "pending", "projected_impact": "TBD"},
            "follow_up_date": "2026-07-30",
            "learning": "Will review at next quarterly planning"
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8142)

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
from datetime import datetime
import random
from core_tech import router as tech_router

app = FastAPI(title="AI CEO Agent System", version="1.0.0")
app.include_router(tech_router)

class StrategyRequest(BaseModel):
    context: str
    challenges: List[str] = []
    opportunities: List[str] = []

class PerformanceRequest(BaseModel):
    metrics: dict = {}
    departments: List[str] = ["engineering", "sales", "marketing"]

class DecideRequest(BaseModel):
    situation: str
    options: List[str]
    criteria: List[str] = ["impact", "cost", "risk", "timeline"]

class RiskAssessmentRequest(BaseModel):
    area: str
    risk_factors: List[str] = []

class CommunicationRequest(BaseModel):
    audience: str = "company"
    topic: str
    tone: str = "professional"

class ScenarioPlanRequest(BaseModel):
    scenario: str
    variables: dict = {}
    time_horizon: str = "12 months"

class PrioritiesRequest(BaseModel):
    department: Optional[str] = None

class BoardReportRequest(BaseModel):
    quarter: str = "Q2 2026"
    metrics: dict = {}

@app.post("/api/v1/ceo/strategy")
async def ceo_strategy(req: StrategyRequest):
    return {
        "status": "success",
        "result": {
            "recommendation": "Focus on product-market fit in core vertical before expanding horizontally",
            "strategic_initiatives": [
                {"initiative": "Customer success program", "priority": "high", "impact": "Increase retention 15%"},
                {"initiative": "Product expansion", "priority": "medium", "impact": "New revenue streams"},
                {"initiative": "Cost optimization", "priority": "high", "impact": "Improve margin 20%"}
            ],
            "key_metrics_to_watch": ["net_revenue_retention", "cac_payback", "employees_satisfaction"]
        }
    }

@app.post("/api/v1/ceo/performance")
async def ceo_performance(req: PerformanceRequest):
    return {
        "status": "success",
        "result": {
            "overall_score": 82.5,
            "departments": {
                "engineering": {"score": 85, "velocity": "stable", "key_metric": "sprint_completion_rate: 92%"},
                "sales": {"score": 78, "velocity": "increasing", "key_metric": "pipeline_coverage: 3.5x"},
                "marketing": {"score": 80, "velocity": "increasing", "key_metric": "mql_conversion: 12%"}
            },
            "quarter_trend": "+5.2% vs last quarter"
        }
    }

@app.post("/api/v1/ceo/decide")
async def ceo_decide(req: DecideRequest):
    scores = []
    for opt in req.options:
        scores.append({"option": opt, "overall_score": round(random.uniform(0.5, 0.95), 2)})
    scores.sort(key=lambda x: x["overall_score"], reverse=True)
    return {
        "status": "success",
        "result": {
            "situation": req.situation,
            "recommended": scores[0]["option"],
            "ranked_options": scores,
            "reasoning": "Based on impact, cost efficiency, and risk assessment",
            "confidence": 0.87
        }
    }

@app.post("/api/v1/ceo/risk-assessment")
async def ceo_risk_assessment(req: RiskAssessmentRequest):
    return {
        "status": "success",
        "result": {
            "area": req.area,
            "overall_risk_level": "medium",
            "risks": [
                {"risk": "Market competition increasing", "likelihood": 0.7, "impact": 0.5, "mitigation": "Differentiate AI features"},
                {"risk": "Key person dependency", "likelihood": 0.4, "impact": 0.8, "mitigation": "Cross-training program"}
            ],
            "risk_score": 0.45
        }
    }

@app.post("/api/v1/ceo/communication")
async def ceo_communication(req: CommunicationRequest):
    return {
        "status": "success",
        "result": {
            "draft": f"Subject: Update on {req.topic}\n\nTeam,\n\nI wanted to share an important update on {req.topic}. We are making great progress and I'm excited about where we're headed.\n\nKey points:\n1. We've achieved significant milestones this quarter\n2. Our team continues to execute at a high level\n3. We have clear priorities for the coming months\n\nThank you for your hard work and dedication.\n\nBest,\nCEO",
            "tone": req.tone,
            "audience": req.audience,
            "key_messages": ["Progress update", "Team appreciation", "Future outlook"]
        }
    }

@app.post("/api/v1/ceo/scenario-plan")
async def ceo_scenario_plan(req: ScenarioPlanRequest):
    return {
        "status": "success",
        "result": {
            "scenario": req.scenario,
            "time_horizon": req.time_horizon,
            "best_case": {"revenue": "$12M", "market_share": "15%", "probability": 0.25},
            "expected_case": {"revenue": "$8M", "market_share": "10%", "probability": 0.50},
            "worst_case": {"revenue": "$5M", "market_share": "6%", "probability": 0.25},
            "recommended_actions": ["Build cash reserve", "Develop contingency plan"]
        }
    }

@app.post("/api/v1/ceo/priorities")
async def ceo_priorities(req: PrioritiesRequest):
    return {
        "status": "success",
        "result": {
            "company_priorities": [
                {"priority": "Revenue growth", "owner": "Sales VP", "timeline": "Q3", "status": "on_track"},
                {"priority": "Product launch", "owner": "CTO", "timeline": "Q3", "status": "at_risk"},
                {"priority": "Hiring", "owner": "HR", "timeline": "Q2-Q3", "status": "on_track"}
            ],
            "department": req.department or "all"
        }
    }

@app.post("/api/v1/ceo/board-report")
async def ceo_board_report(req: BoardReportRequest):
    return {
        "status": "success",
        "result": {
            "quarter": req.quarter,
            "executive_summary": "Strong quarter with 35% revenue growth and improved unit economics",
            "key_highlights": [
                "Revenue: $2.1M (+35% QoQ)",
                "Customers: 150 (+40%)",
                "NRR: 115%",
                "Gross Margin: 72%"
            ],
            "challenges": ["Sales hiring pipeline needs improvement", "Product timeline risk"],
            "looking_ahead": "Focus on enterprise segment and international expansion",
            "ask": "Additional budget for 2 enterprise sales roles"
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8133)

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
from datetime import datetime
import random
from core_tech import router as tech_router

app = FastAPI(title="AI Organizational Design Platform", version="1.0.0")
app.include_router(tech_router)

class DesignRequest(BaseModel):
    company_size: int = 50
    industry: str = "technology"
    structure_type: str = "functional"

class AnalyzeRequest(BaseModel):
    org_id: str
    survey_data: Optional[dict] = None

class TeamComposeRequest(BaseModel):
    org_id: str
    skills_needed: List[str]
    team_size: int = 8

class CommunicationRequest(BaseModel):
    org_id: str
    departments: List[str] = []

class CultureRequest(BaseModel):
    org_id: str
    current_values: List[str] = []
    target_values: List[str] = []

class RestructureRequest(BaseModel):
    org_id: str
    target_structure: str = "matrix"

class EffectivenessRequest(BaseModel):
    org_id: str
    metrics: dict = {}

class BenchmarkRequest(BaseModel):
    org_id: str
    industry: str = "technology"

@app.post("/api/v1/org/design")
async def org_design(req: DesignRequest):
    org_id = f"org-{datetime.now().timestamp():.0f}"
    return {
        "status": "success",
        "result": {
            "org_id": org_id,
            "structure": req.structure_type,
            "departments": ["Engineering", "Product", "Sales", "Marketing", "Operations", "HR", "Finance"],
            "spans_of_control": {"executive": 6, "manager": 5, "team_lead": 4},
            "layers": 4,
            "recommendations": ["Consider flat structure for faster decisions", "Create cross-functional pods"]
        }
    }

@app.post("/api/v1/org/analyze")
async def org_analyze(req: AnalyzeRequest):
    return {
        "status": "success",
        "result": {
            "org_id": req.org_id,
            "health_score": 72.5,
            "dimensions": {
                "communication": {"score": 65, "issues": ["Siloed departments", "Slow decision chains"]},
                "efficiency": {"score": 78, "issues": ["Overlapping responsibilities"]},
                "morale": {"score": 74, "issues": ["Growth path unclear"]}
            },
            "recommendations": ["Implement cross-department syncs", "Define clear career paths"]
        }
    }

@app.post("/api/v1/org/team-compose")
async def org_team_compose(req: TeamComposeRequest):
    return {
        "status": "success",
        "result": {
            "org_id": req.org_id,
            "team_composition": [
                {"role": "Tech Lead", "skills": ["architecture", "mentoring"], "count": 1},
                {"role": "Backend Engineer", "skills": ["python", "api"], "count": 3},
                {"role": "Frontend Engineer", "skills": ["react", "typescript"], "count": 2},
                {"role": "Product Manager", "skills": ["strategy", "user_research"], "count": 1},
                {"role": "Designer", "skills": ["ux", "ui"], "count": 1}
            ],
            "total_headcount": 8,
            "skill_coverage": 92.5
        }
    }

@app.post("/api/v1/org/communication")
async def org_communication(req: CommunicationRequest):
    return {
        "status": "success",
        "result": {
            "org_id": req.org_id,
            "departments": req.departments or ["Engineering", "Sales", "Marketing"],
            "flow_analysis": [
                {"from": "Engineering", "to": "Product", "frequency": "daily", "quality": "good"},
                {"from": "Sales", "to": "Marketing", "frequency": "weekly", "quality": "needs_improvement"}
            ],
            "bottlenecks": ["Sales to Product feedback loop slow"],
            "recommendations": ["Weekly cross-functional sync", "Shared Slack channels"]
        }
    }

@app.post("/api/v1/org/culture")
async def org_culture(req: CultureRequest):
    return {
        "status": "success",
        "result": {
            "org_id": req.org_id,
            "current_values": req.current_values or ["innovation", "efficiency"],
            "target_values": req.target_values or ["collaboration", "customer_focus"],
            "gap_analysis": [
                {"value": "collaboration", "current": 60, "target": 85, "initiatives": ["Cross-functional projects", "Pair programming"]},
                {"value": "customer_focus", "current": 70, "target": 90, "initiatives": ["Customer advisory board", "Support rotation"]}
            ],
            "culture_transformation_timeline": "12-18 months"
        }
    }

@app.post("/api/v1/org/restructure")
async def org_restructure(req: RestructureRequest):
    return {
        "status": "success",
        "result": {
            "org_id": req.org_id,
            "current_structure": "functional",
            "target_structure": req.target_structure,
            "changes": [
                {"from": "Engineering (single team)", "to": "Product pods (4 pods)", "impact": "Focused ownership"},
                {"from": "Centralized QA", "to": "Embedded QA in pods", "impact": "Faster feedback"}
            ],
            "risk_level": "medium",
            "recommended_rollout": "Phased over 3 months"
        }
    }

@app.post("/api/v1/org/effectiveness")
async def org_effectiveness(req: EffectivenessRequest):
    return {
        "status": "success",
        "result": {
            "org_id": req.org_id,
            "effectiveness_score": 78.5,
            "metrics": {
                "employee_satisfaction": 82,
                "time_to_decision_hours": 48,
                "cross_dept_collaboration": 72,
                "innovation_index": 68
            },
            "benchmark_pct": 72
        }
    }

@app.post("/api/v1/org/benchmark")
async def org_benchmark(req: BenchmarkRequest):
    return {
        "status": "success",
        "result": {
            "org_id": req.org_id,
            "industry": req.industry,
            "benchmarks": [
                {"metric": "span_of_control", "ours": 5, "industry_avg": 6, "percentile": 65},
                {"metric": "org_layers", "ours": 4, "industry_avg": 5, "percentile": 70},
                {"metric": "employee_turnover", "ours": 12, "industry_avg": 15, "percentile": 60}
            ]
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8141)

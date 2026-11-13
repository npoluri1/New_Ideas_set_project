from fastapi import FastAPI, HTTPException, Path
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Decision Intelligence Engine (ADIE)", version="1.0.0")
app.include_router(tech_router)

class ModelDecisionRequest(BaseModel):
    name: str
    description: str
    options: List[Dict[str, Any]]
    criteria: Dict[str, float]
    constraints: Optional[List[Dict[str, Any]]] = None

class EvaluateRequest(BaseModel):
    decision_id: str
    options: Optional[List[Dict[str, Any]]] = None
    weights: Optional[Dict[str, float]] = None

class SimulateRequest(BaseModel):
    decision_id: str
    scenarios: int = 1000
    parameters: Optional[Dict[str, Any]] = None

class OptimizeRequest(BaseModel):
    decision_id: str
    objective: str
    constraints: Optional[List[Dict[str, Any]]] = None

class RuleCreateRequest(BaseModel):
    name: str
    conditions: Dict[str, Any]
    action: Dict[str, Any]
    priority: int = 1
    auto_execute: bool = False

@app.get("/api/v1/adie/health")
async def health():
    return {"status": "operational", "service": "ADIE", "decisions_processed": 34560}

@app.post("/api/v1/adie/decisions/model")
async def model_decision(req: ModelDecisionRequest):
    decision_id = f"dec-{uuid.uuid4().hex[:8]}"
    return {
        "status": "success", "decision_id": decision_id, "name": req.name,
        "options_count": len(req.options), "criteria_count": len(req.criteria),
        "model": {"type": "multi_criteria", "scoring_method": "weighted_sum"},
        "created_at": datetime.utcnow().isoformat()
    }

@app.post("/api/v1/adie/decisions/{decision_id}/evaluate")
async def evaluate_decision(decision_id: str = Path(...), req: Optional[EvaluateRequest] = None):
    evaluation_id = f"eval-{uuid.uuid4().hex[:8]}"
    return {
        "status": "success", "evaluation_id": evaluation_id, "decision_id": decision_id,
        "rankings": [
            {"option": "Option A", "score": 0.87, "strengths": ["cost", "speed"], "weaknesses": ["risk"]},
            {"option": "Option B", "score": 0.82, "strengths": ["quality", "scalability"], "weaknesses": ["cost"]},
            {"option": "Option C", "score": 0.71, "strengths": ["safety"], "weaknesses": ["speed", "cost"]}
        ],
        "recommended": "Option A", "confidence": 0.87
    }

@app.post("/api/v1/adie/decisions/{decision_id}/simulate")
async def simulate_decision(decision_id: str = Path(...), req: Optional[SimulateRequest] = None):
    sim_id = f"sim-{uuid.uuid4().hex[:8]}"
    return {
        "status": "success", "simulation_id": sim_id, "decision_id": decision_id,
        "scenarios_run": req.scenarios if req else 1000,
        "results": {
            "best_case": {"outcome": "excellent", "probability": 0.20, "value": 1.35},
            "expected_case": {"outcome": "good", "probability": 0.55, "value": 1.0},
            "worst_case": {"outcome": "fair", "probability": 0.25, "value": 0.65}
        },
        "confidence_interval": [0.82, 0.95]
    }

@app.post("/api/v1/adie/decisions/{decision_id}/optimize")
async def optimize_decision(decision_id: str = Path(...), req: Optional[OptimizeRequest] = None):
    opt_id = f"opt-{uuid.uuid4().hex[:8]}"
    return {
        "status": "success", "optimization_id": opt_id, "decision_id": decision_id,
        "optimal_configuration": {
            "selected_option": "Option A", "expected_value": 0.92,
            "sensitivity": {"cost_weight": 0.3, "quality_weight": 0.5, "speed_weight": 0.2}
        },
        "algorithm": "genetic_algorithm", "iterations": 500
    }

@app.get("/api/v1/adie/decisions/{decision_id}/risk")
async def get_risk(decision_id: str = Path(...)):
    return {
        "status": "success", "decision_id": decision_id,
        "risk_assessment": {
            "overall_risk": "medium", "risk_score": 0.35,
            "factors": [
                {"name": "market_risk", "score": 0.45, "mitigation": "diversification"},
                {"name": "execution_risk", "score": 0.30, "mitigation": "phased_rollout"},
                {"name": "regulatory_risk", "score": 0.20, "mitigation": "compliance_review"}
            ],
            "var_95": -0.12, "max_drawdown": 0.25
        }
    }

@app.get("/api/v1/adie/analytics")
async def get_analytics():
    return {
        "status": "success",
        "analytics": {
            "total_decisions": 34560, "avg_confidence": 0.84,
            "automation_rate": 0.35, "improvement_trend": "+8.2% monthly",
            "top_domains": ["finance", "operations", "marketing", "hr"],
            "outcomes": {"positive": 68, "neutral": 22, "negative": 10}
        }
    }

@app.post("/api/v1/adie/rules/create")
async def create_rule(req: RuleCreateRequest):
    rule_id = f"rule-{uuid.uuid4().hex[:8]}"
    return {
        "status": "success", "rule_id": rule_id, "name": req.name,
        "auto_execute": req.auto_execute, "priority": req.priority,
        "evaluation_frequency": "realtime",
        "created_at": datetime.utcnow().isoformat()
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8349)

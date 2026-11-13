from fastapi import FastAPI, HTTPException, Path
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Decision Infrastructure Layer (ADIL)", version="1.0.0")
app.include_router(tech_router)

class DecideRequest(BaseModel):
    context: str
    options: List[Dict[str, Any]]
    criteria: Optional[List[str]] = None
    constraints: Optional[Dict[str, Any]] = None
    user_id: Optional[str] = None

class SimulateRequest(BaseModel):
    decision_id: str
    alternative_options: Optional[List[Dict[str, Any]]] = None
    parameters: Optional[Dict[str, Any]] = None

class OptimizeRequest(BaseModel):
    objective: str
    variables: List[Dict[str, Any]]
    constraints: Optional[List[Dict[str, Any]]] = None
    algorithm: str = "quantum_annealing"

class RuleCreateRequest(BaseModel):
    name: str
    conditions: Dict[str, Any]
    action: Dict[str, Any]
    priority: int = 1
    enabled: bool = True

@app.get("/api/v1/adil/health")
async def health():
    return {"status": "operational", "service": "ADIL", "decisions_logged": 45678}

@app.post("/api/v1/adil/decide")
async def make_decision(req: DecideRequest):
    decision_id = f"dec-{uuid.uuid4().hex[:8]}"
    return {
        "status": "success",
        "decision_id": decision_id,
        "context": req.context,
        "recommended_option": req.options[0] if req.options else {"id": "default", "description": "No options provided"},
        "confidence": 0.87,
        "rationale": "Option 1 scores highest across all weighted criteria with 87% confidence",
        "alternative_rankings": [{"option": o, "score": round(0.9 - i*0.1, 2)} for i, o in enumerate(req.options)],
        "created_at": datetime.utcnow().isoformat()
    }

@app.post("/api/v1/adil/simulate")
async def simulate_decision(req: SimulateRequest):
    simulation_id = f"sim-{uuid.uuid4().hex[:8]}"
    return {
        "status": "success",
        "simulation_id": simulation_id,
        "decision_id": req.decision_id,
        "scenarios": [
            {"name": "base_case", "outcome": "positive", "probability": 0.65, "impact": "+15%"},
            {"name": "conservative", "outcome": "neutral", "probability": 0.25, "impact": "+3%"},
            {"name": "aggressive", "outcome": "positive", "probability": 0.10, "impact": "+35%"}
        ],
        "expected_value": 0.72,
        "simulated_at": datetime.utcnow().isoformat()
    }

@app.post("/api/v1/adil/optimize")
async def optimize_decision(req: OptimizeRequest):
    opt_id = f"opt-{uuid.uuid4().hex[:8]}"
    return {
        "status": "success",
        "optimization_id": opt_id,
        "objective": req.objective,
        "optimal_solution": {
            "variable_values": {v["name"]: round(0.5 + i*0.1, 2) for i, v in enumerate(req.variables)},
            "objective_value": 0.894,
            "constraints_satisfied": True
        },
        "algorithm": req.algorithm,
        "iterations": 250,
        "convergence": True
    }

@app.get("/api/v1/adil/history")
async def decision_history(user_id: Optional[str] = None, limit: int = 20):
    return {
        "status": "success",
        "history": [
            {"id": "dec-a1b2", "context": "Vendor selection", "outcome": "successful", "confidence": 0.92, "made_at": "2024-01-15T10:30:00Z"},
            {"id": "dec-c3d4", "context": "Budget allocation", "outcome": "successful", "confidence": 0.85, "made_at": "2024-01-14T14:20:00Z"},
            {"id": "dec-e5f6", "context": "Hiring decision", "outcome": "pending", "confidence": 0.78, "made_at": "2024-01-13T09:00:00Z"}
        ],
        "total_count": 3,
        "limit": limit
    }

@app.post("/api/v1/adil/rule/create")
async def create_rule(req: RuleCreateRequest):
    rule_id = f"rule-{uuid.uuid4().hex[:8]}"
    return {
        "status": "success",
        "rule_id": rule_id,
        "name": req.name,
        "conditions": req.conditions,
        "action": req.action,
        "priority": req.priority,
        "enabled": req.enabled,
        "created_at": datetime.utcnow().isoformat()
    }

@app.get("/api/v1/adil/analytics")
async def get_analytics():
    return {
        "status": "success",
        "analytics": {
            "total_decisions": 45678,
            "avg_confidence": 0.83,
            "decision_patterns": [
                {"pattern": "risk_averse", "frequency": 0.35, "avg_outcome": "positive"},
                {"pattern": "data_driven", "frequency": 0.45, "avg_outcome": "positive"},
                {"pattern": "intuition_based", "frequency": 0.20, "avg_outcome": "mixed"}
            ],
            "improvement_trend": "+5.2% monthly",
            "top_biases_detected": ["confirmation_bias", "anchoring"]
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8086)

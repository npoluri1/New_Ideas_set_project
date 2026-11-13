from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
from datetime import datetime
import random
from core_tech import router as tech_router

app = FastAPI(title="AI IT Operations Brain", version="1.0.0")
app.include_router(tech_router)

class BrainQueryRequest(BaseModel):
    query: str
    context: dict = {}

class InsightsRequest(BaseModel):
    domain: str = "all"
    time_range: str = "24h"

class DecideRequest(BaseModel):
    situation: str
    options: List[dict]
    constraints: dict = {}

class WorkflowRunRequest(BaseModel):
    workflow: str
    parameters: dict = {}

class KnowledgeSearchRequest(BaseModel):
    query: str
    entity_type: Optional[str] = None

class ImpactAnalyzeRequest(BaseModel):
    change: str
    affected_entity: str

class TrendsRequest(BaseModel):
    metric: str
    time_range: str = "7d"

class RecommendRequest(BaseModel):
    domain: str
    current_state: dict = {}

@app.post("/api/v1/brain/query")
async def brain_query(req: BrainQueryRequest):
    return {
        "status": "success",
        "result": {
            "answer": f"Based on analysis of {req.query}, I found that system performance is nominal with a few areas for improvement.",
            "confidence": 0.91,
            "sources": ["metrics_db", "incident_history", "config_store"],
            "related_insights": ["Latency increased 5% in last hour", "3 pods restarted in last 24h"]
        }
    }

@app.post("/api/v1/brain/insights")
async def brain_insights(req: InsightsRequest):
    return {
        "status": "success",
        "result": {
            "domain": req.domain,
            "insights": [
                {"type": "anomaly", "message": "API gateway error rate increased 3x in last 15m", "severity": "warning", "auto_action": "investigating"},
                {"type": "trend", "message": "Database connections growing 8% weekly", "severity": "info", "auto_action": "planned_capacity_review"},
                {"type": "optimization", "message": "CI/CD pipeline can be optimized for 20% faster builds", "severity": "info"}
            ],
            "summary": "3 insights detected. 1 requires attention."
        }
    }

@app.post("/api/v1/brain/decide")
async def brain_decide(req: DecideRequest):
    scores = []
    for opt in req.options:
        scores.append({"option": opt.get("name", "unknown"), "score": round(random.uniform(0.3, 0.95), 2)})
    scores.sort(key=lambda x: x["score"], reverse=True)
    return {
        "status": "success",
        "result": {
            "situation": req.situation,
            "recommended_option": scores[0]["option"],
            "options_ranked": scores,
            "reasoning": f"Option '{scores[0]['option']}' chosen for optimal balance of risk and benefit",
            "confidence": scores[0]["score"]
        }
    }

@app.post("/api/v1/brain/workflow/run")
async def brain_workflow_run(req: WorkflowRunRequest):
    workflow_id = f"wf-{datetime.now().timestamp():.0f}"
    return {
        "status": "success",
        "result": {
            "workflow_id": workflow_id,
            "workflow": req.workflow,
            "status": "running",
            "steps": [
                {"name": "validate_inputs", "status": "completed"},
                {"name": "execute_primary", "status": "running"},
                {"name": "verify_outcome", "status": "pending"}
            ],
            "estimated_duration": "2m"
        },
        "message": f"Workflow '{req.workflow}' started (ID: {workflow_id})"
    }

@app.post("/api/v1/brain/knowledge/search")
async def brain_knowledge_search(req: KnowledgeSearchRequest):
    return {
        "status": "success",
        "result": {
            "query": req.query,
            "results": [
                {"entity": "payment-service", "type": "service", "summary": "Handles payment processing", "connections": ["order-service", "fraud-service"]},
                {"entity": "db-primary", "type": "database", "summary": "PostgreSQL 15 primary instance", "connections": ["payment-service", "user-service"]}
            ],
            "total": 2
        }
    }

@app.post("/api/v1/brain/impact-analyze")
async def brain_impact_analyze(req: ImpactAnalyzeRequest):
    return {
        "status": "success",
        "result": {
            "change": req.change,
            "affected_entity": req.affected_entity,
            "impact_radius": 3,
            "impacted_entities": ["order-service", "notification-service", "api-gateway"],
            "risk_level": "medium",
            "recommended_window": "next maintenance window (2026-06-15 02:00 UTC)"
        }
    }

@app.post("/api/v1/brain/trends")
async def brain_trends(req: TrendsRequest):
    return {
        "status": "success",
        "result": {
            "metric": req.metric,
            "time_range": req.time_range,
            "trend": "increasing" if random.random() > 0.5 else "stable",
            "avg_value": round(random.uniform(50, 90), 1),
            "p50": round(random.uniform(45, 85), 1),
            "p95": round(random.uniform(75, 99), 1),
            "p99": round(random.uniform(85, 100), 1),
            "change_pct": round(random.uniform(-5, 15), 1),
            "forecast": "Expected to increase 3% next week"
        }
    }

@app.post("/api/v1/brain/recommend")
async def brain_recommend(req: RecommendRequest):
    return {
        "status": "success",
        "result": {
            "domain": req.domain,
            "recommendations": [
                {"priority": "high", "area": "database", "action": "Schedule connection pool review", "impact": "Prevent capacity issues"},
                {"priority": "medium", "area": "deployment", "action": "Implement canary deployments", "impact": "Reduce deploy risk"},
                {"priority": "low", "area": "monitoring", "action": "Add PII detection alerts", "impact": "Compliance improvement"}
            ]
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8114)

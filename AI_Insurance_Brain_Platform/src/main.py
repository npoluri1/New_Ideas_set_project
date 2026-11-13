from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Insurance Brain Platform", version="1.0.0")
app.include_router(tech_router)

class QueryRequest(BaseModel):
    query: str
    context: Optional[dict] = None

class AnalyzeRequest(BaseModel):
    entity_type: str
    entity_id: str
    analysis_type: str

class PredictRequest(BaseModel):
    model: str
    features: dict

class RecommendRequest(BaseModel):
    customer_id: str
    segment: str
    coverage_needs: Optional[list] = None

decision_log = []

@app.post("/api/v1/brain/query")
async def brain_query(req: QueryRequest):
    response = {"answer": f"Analysis of '{req.query}' completed. Key findings: policy retention rate is 89% with main lapse drivers being price sensitivity and life events.", "confidence": 0.91, "sources": ["policy_database", "claims_history", "customer_surveys"]}
    decision_log.append({"action": "query", "input": req.query, "output": response, "timestamp": datetime.now().isoformat()})
    return {"status": "success", "result": response}

@app.post("/api/v1/brain/analyze")
async def brain_analyze(req: AnalyzeRequest):
    return {"status": "success", "result": {"entity_id": req.entity_id, "analysis_type": req.analysis_type, "findings": {"claims_trend": "declining", "avg_claim_cost": 12500, "frequency": 0.08, "severity": 0.15, "seasonal_pattern": "Q4 peak"}, "confidence": 0.87}}

@app.post("/api/v1/brain/predict")
async def brain_predict(req: PredictRequest):
    predictions = {
        "lapse": {"probability": 0.15, "risk_level": "low", "key_factors": ["policy_tenure", "payment_method"]},
        "claim": {"probability": 0.08, "expected_cost": 15000, "claim_type": "property"},
        "renewal": {"probability": 0.85, "recommended_action": "early_renewal_incentive"}
    }.get(req.model, {"message": "Unknown model"})
    return {"status": "success", "result": {"model": req.model, "prediction": predictions, "confidence": 0.84}}

@app.post("/api/v1/brain/recommend")
async def brain_recommend(req: RecommendRequest):
    return {"status": "success", "result": {"customer_id": req.customer_id, "recommendations": [{"product": "Comprehensive Auto Plus", "match_score": 92, "reason": "Current auto policy + home bundling opportunity"}, {"product": "Term Life 20", "match_score": 85, "reason": "Life stage - young family detected"}, {"product": "Umbrella Insurance", "match_score": 72, "reason": "High net worth profile"}]}}

@app.get("/api/v1/brain/decisions")
async def brain_decisions(limit: int = 10):
    return {"status": "success", "result": {"decisions": decision_log[-limit:], "total_logged": len(decision_log)}}

@app.post("/api/v1/brain/report")
async def brain_report(req: QueryRequest):
    return {"status": "success", "result": {"report_type": req.query, "generated_at": datetime.now().isoformat(), "key_metrics": {"policies_in_force": 450000, "avg_premium": 1800, "loss_ratio": 0.65, "expense_ratio": 0.28, "combined_ratio": 0.93}, "trends": ["Increasing property claims in coastal regions", "Health insurance utilization up 12%"]}}

@app.get("/api/v1/brain/anomalies")
async def brain_anomalies():
    return {"status": "success", "result": {"anomalies": [{"type": "claims_spike", "severity": "high", "region": "Southeast", "details": "Unusual 40% increase in auto claims"}, {"type": "underwriting_deviation", "severity": "medium", "details": "Policy issuance rate dropped 15% in last week"}], "count": 2}}

@app.post("/api/v1/brain/knowledge")
async def brain_knowledge(req: QueryRequest):
    return {"status": "success", "result": {"query": req.query, "entities": ["Policy: POL-12345", "Claim: CLM-67890", "Customer: John Smith"], "relationships": [{"from": "John Smith", "to": "POL-12345", "type": "policyholder"}, {"from": "CLM-67890", "to": "POL-12345", "type": "claim_against"}]}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8166)

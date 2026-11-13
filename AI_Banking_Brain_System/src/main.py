from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Banking Brain System", version="1.0.0")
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

class ReportRequest(BaseModel):
    report_type: str
    parameters: Optional[dict] = None

decision_log = []
knowledge_base = {"customers": {}, "accounts": {}, "products": {}}

@app.post("/api/v1/brain/query")
async def brain_query(req: QueryRequest):
    response = {"answer": f"Based on my analysis of {req.query}, I found relevant banking insights.", "confidence": 0.92, "sources": ["transaction_history", "customer_profile"], "timestamp": datetime.now().isoformat()}
    decision_log.append({"action": "query", "input": req.query, "output": response, "timestamp": datetime.now().isoformat()})
    return {"status": "success", "result": response}

@app.post("/api/v1/brain/analyze")
async def brain_analyze(req: AnalyzeRequest):
    results = {"spending_patterns": {"average_monthly": 4500, "top_categories": ["groceries", "utilities", "entertainment"], "trend": "increasing"}, "behavior_score": 78, "engagement_level": "high", "life_events_detected": ["new_job", "relocation"]}
    return {"status": "success", "result": {"entity_id": req.entity_id, "analysis_type": req.analysis_type, "findings": results, "confidence": 0.85}}

@app.post("/api/v1/brain/predict")
async def brain_predict(req: PredictRequest):
    predictions = {
        "churn": {"probability": 0.12, "risk_level": "low", "key_factors": ["tenure > 24 months", "multiple products"]},
        "spending": {"next_month_forecast": 5200, "upper_bound": 6200, "lower_bound": 4200},
        "risk": {"credit_risk_score": 72, "default_probability": 0.03}
    }.get(req.model, {"message": "Unknown model"})
    return {"status": "success", "result": {"model": req.model, "prediction": predictions, "confidence": 0.88}}

@app.post("/api/v1/brain/recommend")
async def brain_recommend(req: RecommendRequest):
    recommendations = [
        {"product": "Premium Savings Account", "match_score": 92, "reason": "High balance and savings pattern detected"},
        {"product": "Travel Rewards Card", "match_score": 85, "reason": "Frequent travel spending detected"},
        {"product": "Investment Portfolio", "match_score": 78, "reason": "Growing wealth segment"}
    ]
    return {"status": "success", "result": {"customer_id": req.customer_id, "recommendations": recommendations, "segment": req.segment}}

@app.get("/api/v1/brain/anomalies")
async def brain_anomalies(date_range: str = "7d"):
    anomalies = [
        {"type": "unusual_location", "severity": "medium", "transaction_id": "TXN-00001234", "details": "Transaction from unusual geographic location"},
        {"type": "velocity_alert", "severity": "high", "account_id": "ACC-000567", "details": "5 transactions in 2 minutes exceeding daily limit"}
    ]
    return {"status": "success", "result": {"anomalies": anomalies, "count": len(anomalies), "date_range": date_range}}

@app.post("/api/v1/brain/report")
async def brain_report(req: ReportRequest):
    report = {"report_type": req.report_type, "generated_at": datetime.now().isoformat(), "summary": f"Generated {req.report_type} report with aggregated banking intelligence", "sections": ["Executive Summary", "Key Metrics", "Trends", "Recommendations"], "metrics": {"total_customers": 125000, "active_loans": 34000, "total_deposits": 850000000}}
    return {"status": "success", "result": report}

@app.post("/api/v1/brain/knowledge")
async def brain_knowledge(req: QueryRequest):
    return {"status": "success", "result": {"query": req.query, "entities_found": ["Customer: John Doe", "Account: ACC-001", "Product: Premium Savings"], "relationships": [{"from": "John Doe", "to": "ACC-001", "type": "owns"}, {"from": "ACC-001", "to": "Premium Savings", "type": "product_type"}], "graph_visualization_url": "/api/v1/brain/knowledge/graph?q=" + req.query}}

@app.get("/api/v1/brain/decisions")
async def brain_decisions(limit: int = 10):
    return {"status": "success", "result": {"decisions": decision_log[-limit:], "total_logged": len(decision_log)}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8151)

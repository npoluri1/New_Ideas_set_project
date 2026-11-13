from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Fraud Detection Network", version="1.0.0")
app.include_router(tech_router)

class TransactionRequest(BaseModel):
    transaction_id: str
    account_id: str
    amount: float
    merchant: str
    location: str
    timestamp: str
    device_id: Optional[str] = None
    ip_address: Optional[str] = None
    transaction_type: str

class AlertActionRequest(BaseModel):
    action: str
    notes: Optional[str] = None

class FraudRuleRequest(BaseModel):
    name: str
    description: str
    condition: str
    severity: str
    action: str

alerts_db = []
rules_db = [
    {"id": "R001", "name": "High Amount", "description": "Flag transactions over $10,000", "condition": "amount > 10000", "severity": "high", "action": "block", "active": True},
    {"id": "R002", "name": "Velocity Check", "description": "More than 5 transactions in 10 minutes", "condition": "txn_count_10min > 5", "severity": "medium", "action": "review", "active": True}
]

@app.post("/api/v1/fraud/analyze")
async def analyze_transaction(req: TransactionRequest):
    risk_score = min(100, max(0, (req.amount / 50000 * 30) + (10 if req.transaction_type == "international" else 0) + (5 if "high_risk" in req.merchant.lower() else 0)))
    is_fraudulent = risk_score > 70
    alert_id = None
    if is_fraudulent:
        alert_id = f"ALERT-{len(alerts_db)+1:08d}"
        alerts_db.append({"alert_id": alert_id, "transaction": req.dict(), "risk_score": round(risk_score, 2), "status": "open", "created_at": datetime.now().isoformat()})
    return {"status": "success", "result": {"transaction_id": req.transaction_id, "risk_score": round(risk_score, 2), "is_fraudulent": is_fraudulent, "alert_id": alert_id, "risk_factors": ["high_amount"] if req.amount > 10000 else ["normal_pattern"], "recommended_action": "block" if is_fraudulent else "allow"}}

@app.get("/api/v1/fraud/alerts")
async def get_alerts(status: str = "open", limit: int = 10):
    filtered = [a for a in alerts_db if a["status"] == status][:limit] if status else alerts_db[:limit]
    return {"status": "success", "result": {"alerts": filtered, "count": len(filtered), "total_open": len([a for a in alerts_db if a["status"] == "open"])}}

@app.get("/api/v1/fraud/alerts/{alert_id}")
async def get_alert(alert_id: str):
    for alert in alerts_db:
        if alert["alert_id"] == alert_id:
            return {"status": "success", "result": alert}
    raise HTTPException(status_code=404, detail="Alert not found")

@app.post("/api/v1/fraud/alerts/{alert_id}/action")
async def take_action(alert_id: str, req: AlertActionRequest):
    for alert in alerts_db:
        if alert["alert_id"] == alert_id:
            alert["status"] = req.action
            alert["action_taken_at"] = datetime.now().isoformat()
            alert["notes"] = req.notes
            return {"status": "success", "result": {"alert_id": alert_id, "new_status": req.action, "actioned_by": "AI_Agent"}}
    raise HTTPException(status_code=404, detail="Alert not found")

@app.get("/api/v1/fraud/rules")
async def get_rules():
    return {"status": "success", "result": {"rules": rules_db, "count": len(rules_db)}}

@app.post("/api/v1/fraud/rules")
async def create_rule(req: FraudRuleRequest):
    rule_id = f"R{len(rules_db)+1:03d}"
    rules_db.append({"id": rule_id, "name": req.name, "description": req.description, "condition": req.condition, "severity": req.severity, "action": req.action, "active": True})
    return {"status": "success", "result": {"rule_id": rule_id, "name": req.name, "active": True}}

@app.get("/api/v1/fraud/network")
async def fraud_network(account_id: str = None):
    return {"status": "success", "result": {"nodes": [{"id": "ACC-001", "type": "account", "risk": 0.75}, {"id": "ACC-002", "type": "account", "risk": 0.23}], "edges": [{"source": "ACC-001", "target": "MERCHANT-X", "type": "transaction", "amount": 15000}], "fraud_rings": [{"ring_id": "FR-001", "size": 5, "total_volume": 250000, "pattern": "structured_deposits"}]}}

@app.get("/api/v1/fraud/metrics")
async def fraud_metrics():
    return {"status": "success", "result": {"total_transactions_today": 1250000, "flagged_count": 3400, "confirmed_fraud": 128, "false_positive_rate": 0.023, "avg_detection_time_ms": 45, "saved_amount": 2500000, "model_accuracy": 0.967, "top_fraud_types": [{"type": "card_not_present", "count": 45}, {"type": "account_takeover", "count": 32}]}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8154)

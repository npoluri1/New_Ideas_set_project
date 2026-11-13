from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI AML Compliance System", version="1.0.0")
app.include_router(tech_router)

class ScreenRequest(BaseModel):
    entity_name: str
    entity_type: str
    country: str
    date_of_birth: Optional[str] = None
    id_document: Optional[str] = None

class MonitorRequest(BaseModel):
    transaction_id: str
    sender_name: str
    sender_account: str
    recipient_name: str
    recipient_account: str
    amount: float
    currency: str
    channel: str

class CDDRequest(BaseModel):
    customer_id: str
    customer_name: str
    business_type: str
    jurisdiction: str
    expected_volume: float
    source_of_funds: str

class SARRequest(BaseModel):
    case_id: str
    narrative: str
    suspicious_indicators: List[str]
    involved_parties: List[str]

alerts_db = []
cases_db = {}

@app.post("/api/v1/aml/screen")
async def screen_entity(req: ScreenRequest):
    match_score = 0
    if "sanction" in req.entity_name.lower():
        match_score = 85
    elif "politically" in req.entity_name.lower() or "pep" in req.entity_name.lower():
        match_score = 60
    hit = match_score > 50
    return {"status": "success", "result": {"entity_name": req.entity_name, "screen_id": f"SCR-{datetime.now().strftime('%Y%m%d%H%M%S')}", "match_found": hit, "match_score": match_score, "lists_matched": ["OFAC_SDN"] if hit else [], "recommended_action": "escalate" if hit else "clear", "review_required": hit}}

@app.post("/api/v1/aml/transaction/monitor")
async def monitor_transaction(req: MonitorRequest):
    risk_indicators = []
    if req.amount > 10000:
        risk_indicators.append("high_value")
    if req.amount % 5000 == 0 and req.amount < 10000:
        risk_indicators.append("potential_structuring")
    if req.channel == "international_wire":
        risk_indicators.append("cross_border")
    risk_level = "high" if len(risk_indicators) >= 2 else "medium" if len(risk_indicators) >= 1 else "low"
    alert_id = None
    if risk_level in ["high", "medium"]:
        alert_id = f"AML-ALERT-{len(alerts_db)+1:08d}"
        alerts_db.append({"alert_id": alert_id, "transaction": req.dict(), "risk_level": risk_level, "indicators": risk_indicators, "status": "open", "created_at": datetime.now().isoformat()})
    return {"status": "success", "result": {"transaction_id": req.transaction_id, "risk_level": risk_level, "risk_indicators": risk_indicators, "alert_id": alert_id, "recommended_action": "report" if risk_level == "high" else "monitor"}}

@app.post("/api/v1/aml/cdd/assess")
async def cdd_assessment(req: CDDRequest):
    risk_score = 0
    high_risk_jurisdictions = ["iran", "north_korea", "syria", "crimea"]
    if req.jurisdiction.lower() in high_risk_jurisdictions:
        risk_score += 40
    if req.expected_volume > 1000000:
        risk_score += 20
    if req.source_of_funds.lower() in ["crypto", "cash_business"]:
        risk_score += 15
    risk_category = "low" if risk_score < 20 else "medium" if risk_score < 50 else "high"
    return {"status": "success", "result": {"customer_id": req.customer_id, "risk_score": risk_score, "risk_category": risk_category, "cdd_level": "simplified" if risk_category == "low" else "standard" if risk_category == "medium" else "enhanced", "required_actions": ["beneficial_ownership_check"] if risk_category == "high" else [], "review_date": datetime.now().isoformat()}}

@app.post("/api/v1/aml/sar/generate")
async def generate_sar(req: SARRequest):
    sar_id = f"SAR-{datetime.now().strftime('%Y%m%d')}-{len(cases_db)+1:04d}"
    cases_db[sar_id] = {"case_id": req.case_id, "narrative": req.narrative, "indicators": req.suspicious_indicators, "parties": req.involved_parties, "status": "draft", "generated_at": datetime.now().isoformat()}
    return {"status": "success", "result": {"sar_id": sar_id, "case_id": req.case_id, "status": "draft", "filing_deadline": "2026-06-15", "regulatory_body": "FinCEN", "priority": "urgent" if len(req.suspicious_indicators) > 3 else "normal"}}

@app.get("/api/v1/aml/alerts")
async def get_aml_alerts(status: str = "open", limit: int = 10):
    filtered = [a for a in alerts_db if a["status"] == status][:limit] if status else alerts_db[:limit]
    return {"status": "success", "result": {"alerts": filtered, "count": len(filtered), "total_open": len([a for a in alerts_db if a["status"] == "open"])}}

@app.get("/api/v1/aml/reports")
async def get_aml_reports(report_type: str = "monthly"):
    return {"status": "success", "result": {"report_type": report_type, "generated_at": datetime.now().isoformat(), "total_sars_filed": 45, "pending_investigations": 12, "high_risk_customers": 234, "transactions_screened": 1250000, "alerts_generated": 3400, "false_positive_rate": 0.08, "regulatory_filings_due": [{"filing": "FinCEN SAR Q2", "due_date": "2026-07-15", "status": "in_progress"}]}}

@app.get("/api/v1/aml/case/{case_id}")
async def get_case(case_id: str):
    if case_id in cases_db:
        return {"status": "success", "result": cases_db[case_id]}
    return {"status": "success", "result": {"case_id": case_id, "status": "under_investigation", "created_at": datetime.now().isoformat(), "entity_name": "Unknown Entity", "risk_level": "medium", "transactions_reviewed": 23, "alerts_related": ["AML-ALERT-00000001"], "investigator": "AI_Agent"}}

@app.post("/api/v1/aml/regulatory/filing")
async def regulatory_filing(filing_type: str, data: dict):
    filing_id = f"FIL-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    return {"status": "success", "result": {"filing_id": filing_id, "filing_type": filing_type, "submitted_to": "FinCEN", "submission_status": "accepted", "submitted_at": datetime.now().isoformat(), "acknowledgment": filing_id}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8155)

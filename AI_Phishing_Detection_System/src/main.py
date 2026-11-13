from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import uuid
from datetime import datetime
from core_tech import router as tech_router

app = FastAPI(title="AI Phishing Detection System", version="1.0.0")
app.include_router(tech_router)

class EmailContent(BaseModel):
    sender: str
    recipient: str
    subject: str
    body: str
    headers: Optional[dict] = None
    links: Optional[List[str]] = None
    attachments: Optional[List[str]] = None

class URLToAnalyze(BaseModel):
    url: str
    source_context: Optional[str] = None

class PhishingReport(BaseModel):
    report_id: Optional[str] = None
    reported_by: str
    email_content: EmailContent
    reason: str

@app.post("/api/v1/phishing/analyze-email")
async def analyze_email(email: EmailContent):
    return {
        "status": "success",
        "analysis_id": str(uuid.uuid4()),
        "verdict": "PHISHING",
        "confidence": 0.96,
        "risk_score": 0.92,
        "indicators": [
            {"type": "SPOOFED_SENDER", "detail": f"Display name mismatch: '{email.sender}' vs actual", "severity": "HIGH"},
            {"type": "SUSPICIOUS_LINKS", "detail": "Link text does not match URL destination", "severity": "HIGH"},
            {"type": "URGENCY_LANGUAGE", "detail": "Creates false sense of urgency", "severity": "MEDIUM"},
            {"type": "GRAMMAR_ISSUES", "detail": "Unusual phrasing and grammatical errors", "severity": "LOW"}
        ],
        "analyzed_links": [
            {"url": email.links[0] if email.links else "https://example.com", "malicious": True, "threat_type": "CREDENTIAL_PHISHING", "domain_age_days": 2}
        ],
        "recommended_action": "QUARANTINE_AND_ALERT",
        "analyzed_at": datetime.utcnow().isoformat()
    }

@app.post("/api/v1/phishing/analyze-url")
async def analyze_url(url_data: URLToAnalyze):
    return {
        "status": "success",
        "url": url_data.url,
        "risk_score": 0.89,
        "category": "PHISHING",
        "domain_info": {
            "domain": "secure-login.example.com",
            "age_days": 1,
            "registrar": "PrivacyProtect LLC",
            "ssl_valid": True,
            "ssl_issuer": "Not Trusted"
        },
        "target_brand": "Microsoft",
        "technique": "Homograph attack (latin 'c' vs cyrillic 'с')",
        "screenshot_match": {"known_phishing_page": True, "similarity": 0.94},
        "recommended_action": "BLOCK"
    }

@app.post("/api/v1/phishing/report")
async def report_phishing(report: PhishingReport):
    return {
        "status": "success",
        "report_id": str(uuid.uuid4()),
        "acknowledged": True,
        "auto_actions": [
            "Quarantined email from all recipients",
            "Blocked sender domain at gateway",
            "Submitted URL to threat intel feed",
            "Notified security team"
        ],
        "processed_at": datetime.utcnow().isoformat()
    }

@app.post("/api/v1/phishing/train")
async def train_model(feedback: dict):
    return {
        "status": "success",
        "feedback_processed": True,
        "model_update": {"samples_added": 1, "accuracy_delta": "+0.0003"},
        "current_accuracy": 0.987,
        "false_positive_rate": 0.008
    }

@app.get("/api/v1/phishing/stats")
async def get_stats():
    return {
        "emails_analyzed_today": 245893,
        "phishing_detected": 4567,
        "detection_rate": 0.0186,
        "false_positives": 23,
        "false_negative_rate": 0.0002,
        "top_targeted_brands": [
            {"brand": "Microsoft", "count": 1234},
            {"brand": "Google", "count": 892},
            {"brand": "Amazon", "count": 567},
            {"brand": "PayPal", "count": 432}
        ],
        "model_version": "phishing-detector-v3.2.1"
    }

@app.post("/api/v1/phishing/analyze-attachment")
async def analyze_attachment(filename: str, file_hash: str):
    return {
        "status": "success",
        "filename": filename,
        "file_hash": file_hash,
        "malicious": True,
        "threat_type": "MACRO_MALWARE",
        "detected_payload": "Downloader for AgentTesla",
        "sandbox_results": {
            "network_connections": ["185.220.101.42:443"],
            "dropped_files": ["invoice.exe", "details.vbs"],
            "registry_changes": ["HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run"]
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8310)

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn, uuid, datetime
from core_tech import router as tech_router

app = FastAPI(title="AI Legal Automation System", version="1.0.0")
app.include_router(tech_router)

class LegalAnalysisRequest(BaseModel):
    document_text: str
    analysis_type: Optional[str] = "full"
    jurisdiction: Optional[str] = "singapore"

class DraftRequest(BaseModel):
    clause_type: str
    context: str
    jurisdiction: Optional[str] = "singapore"
    parameters: Optional[dict] = None

class CaseSearchRequest(BaseModel):
    query: str
    jurisdiction: Optional[str] = "singapore"
    court: Optional[str] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None

class ComplianceRequest(BaseModel):
    document_text: str
    regulation_domain: str
    jurisdiction: Optional[str] = "singapore"

@app.get("/api/v1/legal/templates")
async def get_templates(category: Optional[str] = None):
    return {
        "status": "success",
        "result": {
            "templates": [
                {"id": "TMP-001", "name": "Non-Disclosure Agreement", "category": "contracts"},
                {"id": "TMP-002", "name": "Employment Contract", "category": "employment"},
                {"id": "TMP-003", "name": "Service Agreement", "category": "commercial"}
            ],
            "total": 45
        }
    }

@app.post("/api/v1/legal/analyze")
async def analyze_document(req: LegalAnalysisRequest):
    return {
        "status": "success",
        "result": {
            "analysis_id": str(uuid.uuid4()),
            "document_summary": "Employment contract with IP assignment and non-compete clauses.",
            "key_clauses": [
                {"type": "confidentiality", "text": "Section 4.1", "risk_level": "medium"},
                {"type": "non-compete", "text": "Section 7.2", "risk_level": "high"},
                {"type": "termination", "text": "Section 9.3", "risk_level": "low"}
            ],
            "risk_score": 35.5,
            "recommendations": ["Narrow non-compete scope to 6 months", "Define confidential information clearly"]
        }
    }

@app.post("/api/v1/legal/draft")
async def draft_clause(req: DraftRequest):
    return {
        "status": "success",
        "result": {
            "draft_id": str(uuid.uuid4()),
            "clause_text": f"The {req.clause_type} shall be governed by and construed in accordance with the laws of the Republic of Singapore. Any dispute arising out of or in connection with this agreement shall be referred to and finally resolved by arbitration in Singapore in accordance with the SIAC Rules.",
            "clause_type": req.clause_type,
            "jurisdiction": req.jurisdiction,
            "alternatives": ["Clause variant A (more protective)", "Clause variant B (more balanced)"]
        }
    }

@app.get("/api/v1/legal/case-search")
async def search_case(query: str, jurisdiction: str = "singapore"):
    return {
        "status": "success",
        "result": {
            "results": [
                {"case": "ABC Pte Ltd v XYZ Ltd [2025] SGCA 12", "relevance": 0.95, "summary": "Breach of contract - damages calculation", "date": "2025-03-15"},
                {"case": "Tan v Lee [2024] SGHC 89", "relevance": 0.87, "summary": "Non-compete clause enforceability", "date": "2024-11-20"}
            ],
            "total_found": 24,
            "suggested_searches": ["non-compete enforceability singapore", "contractual damages sgca"]
        }
    }

@app.post("/api/v1/legal/compliance")
async def check_compliance(req: ComplianceRequest):
    return {
        "status": "success",
        "result": {
            "compliance_id": str(uuid.uuid4()),
            "overall": {"compliant": True, "score": 88.5},
            "checks": [
                {"regulation": "PDPA", "status": "compliant", "notes": ""},
                {"regulation": "Employment Act", "status": "warning", "notes": "Rest day clause needs amendment"},
                {"regulation": "Companies Act", "status": "compliant", "notes": ""}
            ]
        }
    }

@app.get("/api/v1/legal/contract-review")
async def review_contract(contract_id: str):
    return {
        "status": "success",
        "result": {
            "contract_id": contract_id,
            "review_id": str(uuid.uuid4()),
            "overall_risk": "medium",
            "unfavorable_clauses": ["Section 8.1 - Indemnity too broad", "Section 12.3 - Notice period too short"],
            "favorable_clauses": ["Section 5.2 - Limitation of liability"],
            "negotiation_priorities": ["Cap indemnity at contract value", "Extend notice period to 30 days"]
        }
    }

@app.post("/api/v1/legal/summarize")
async def summarize_document(req: LegalAnalysisRequest):
    return {
        "status": "success",
        "result": {
            "summary_id": str(uuid.uuid4()),
            "executive_summary": "This document is a service agreement between two Singapore companies for IT services valued at $500,000 over 12 months.",
            "key_points": [
                "Service scope defined in Schedule A",
                "Monthly payment of $41,667",
                "Auto-renewal unless 30-day notice"
            ],
            "reading_time_minutes": 3
        }
    }

@app.post("/api/v1/legal/entity-extract")
async def extract_entities(req: LegalAnalysisRequest):
    return {
        "status": "success",
        "result": {
            "parties": ["ABC Pte Ltd", "XYZ Corporation"],
            "dates": [{"type": "effective", "value": "2026-01-01"}, {"type": "termination", "value": "2026-12-31"}],
            "obligations": [
                {"party": "ABC Pte Ltd", "obligation": "Deliver software", "deadline": "2026-06-30"},
                {"party": "XYZ Corporation", "obligation": "Make payment", "deadline": "2026-07-15"}
            ],
            "jurisdictions": ["Singapore"]
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8256)

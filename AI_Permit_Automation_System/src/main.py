from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn, uuid, datetime
from core_tech import router as tech_router

app = FastAPI(title="AI Permit Automation System", version="1.0.0")
app.include_router(tech_router)

class PermitApplyRequest(BaseModel):
    permit_type: str
    applicant_name: str
    applicant_id: str
    property_address: str
    details: dict
    documents: Optional[List[str]] = None

class DocumentUploadRequest(BaseModel):
    application_id: str
    document_type: str
    file_name: str
    file_content: str

class ValidationRequest(BaseModel):
    application_id: str
    data: dict

class PaymentRequest(BaseModel):
    application_id: str
    amount: float
    payment_method: str

@app.get("/api/v1/permit/template")
async def get_templates(permit_type: Optional[str] = None):
    return {
        "status": "success",
        "result": {
            "templates": [
                {"id": "PT-001", "name": "Building Permit - Residential", "category": "construction"},
                {"id": "PT-002", "name": "Business License - F&B", "category": "business"},
                {"id": "PT-003", "name": "Event Permit - Public", "category": "events"}
            ]
        }
    }

@app.get("/api/v1/permit/requirements")
async def get_requirements(permit_type: str):
    return {
        "status": "success",
        "result": {
            "permit_type": permit_type,
            "documents_required": [
                {"name": "NRIC/Passport Copy", "mandatory": True},
                {"name": "Property Title Deed", "mandatory": True},
                {"name": "Floor Plan", "mandatory": True},
                {"name": "Insurance Certificate", "mandatory": False}
            ],
            "fees": {"application": 150.0, "processing": 75.0},
            "estimated_duration": "5-7 working days"
        }
    }

@app.post("/api/v1/permit/apply")
async def apply_permit(req: PermitApplyRequest):
    return {
        "status": "success",
        "result": {
            "application_id": f"APP-{uuid.uuid4().hex[:10].upper()}",
            "permit_type": req.permit_type,
            "applicant": req.applicant_name,
            "status": "received",
            "estimated_completion": "2026-06-06",
            "next_steps": ["Upload supporting documents", "Pay processing fee"],
            "created_at": str(datetime.datetime.now())
        }
    }

@app.get("/api/v1/permit/status")
async def get_status(application_id: str):
    return {
        "status": "success",
        "result": {
            "application_id": application_id,
            "status": "under_review",
            "stage": "document_verification",
            "assigned_reviewer": "REV-023",
            "progress": 45,
            "estimated_completion": "2026-06-06",
            "last_updated": "2026-05-29T14:30:00"
        }
    }

@app.post("/api/v1/permit/document/upload")
async def upload_document(req: DocumentUploadRequest):
    return {
        "status": "success",
        "result": {
            "document_id": f"DOC-{uuid.uuid4().hex[:8].upper()}",
            "application_id": req.application_id,
            "status": "uploaded",
            "validation_result": {
                "valid": True,
                "ocr_quality": 92.4,
                "extracted_fields": {"name": req.file_name, "pages": 3}
            }
        }
    }

@app.post("/api/v1/permit/validate")
async def validate_application(req: ValidationRequest):
    return {
        "status": "success",
        "result": {
            "application_id": req.application_id,
            "valid": True,
            "completeness_score": 88.5,
            "missing_fields": ["insurance_policy_number"],
            "warnings": ["Address format differs from NRIC"],
            "overall_verdict": "proceed"
        }
    }

@app.post("/api/v1/permit/review")
async def review_application(req: ValidationRequest):
    return {
        "status": "success",
        "result": {
            "application_id": req.application_id,
            "review_id": str(uuid.uuid4()),
            "auto_approve": True,
            "confidence": 0.94,
            "risk_score": 12,
            "recommendation": "Approve with conditions"
        }
    }

@app.post("/api/v1/permit/payment")
async def process_payment(req: PaymentRequest):
    return {
        "status": "success",
        "result": {
            "transaction_id": f"TXN-{uuid.uuid4().hex[:12].upper()}",
            "application_id": req.application_id,
            "amount": req.amount,
            "status": "paid",
            "receipt_url": f"/receipts/{uuid.uuid4()}.pdf"
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8253)

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn, uuid, datetime
from core_tech import router as tech_router

app = FastAPI(title="AI Citizen Service System", version="1.0.0")
app.include_router(tech_router)

class ChatRequest(BaseModel):
    message: str
    language: Optional[str] = "en"
    citizen_id: Optional[str] = None
    channel: Optional[str] = "web"

class TicketRequest(BaseModel):
    citizen_id: str
    category: str
    description: str
    priority: Optional[str] = "normal"

class FeedbackRequest(BaseModel):
    ticket_id: str
    rating: int
    comments: Optional[str] = None

class NotificationRequest(BaseModel):
    citizen_id: str
    title: str
    message: str
    channel: Optional[str] = "email"

@app.get("/api/v1/service/catalog")
async def get_service_catalog():
    return {
        "status": "success",
        "result": {
            "services": [
                {"id": "S001", "name": "Apply for NRIC", "category": "identity"},
                {"id": "S002", "name": "Register Business", "category": "business"},
                {"id": "S003", "name": "Apply Housing Grant", "category": "housing"},
                {"id": "S004", "name": "Renew Passport", "category": "travel"},
                {"id": "S005", "name": "Tax Filing", "category": "finance"},
                {"id": "S006", "name": "Healthcare Subsidy", "category": "health"}
            ],
            "total": 156
        }
    }

@app.post("/api/v1/chat/message")
async def process_message(req: ChatRequest):
    return {
        "status": "success",
        "result": {
            "message_id": str(uuid.uuid4()),
            "response": "I can help you with government services. What would you like to know?",
            "language": req.language,
            "intent": "greeting",
            "confidence": 0.96,
            "requires_escalation": False,
            "suggested_actions": ["Apply for Passport", "Check CPF", "Tax Inquiry"]
        }
    }

@app.post("/api/v1/ticket/create")
async def create_ticket(req: TicketRequest):
    return {
        "status": "success",
        "result": {
            "ticket_id": f"TKT-{uuid.uuid4().hex[:8].upper()}",
            "citizen_id": req.citizen_id,
            "status": "created",
            "estimated_response_time": "30 minutes",
            "created_at": str(datetime.datetime.now())
        }
    }

@app.get("/api/v1/ticket/status")
async def get_ticket_status(ticket_id: str):
    return {
        "status": "success",
        "result": {
            "ticket_id": ticket_id,
            "status": "in_progress",
            "assigned_to": "CSO-042",
            "last_updated": "2026-05-30T10:15:00",
            "next_step": "Pending document verification"
        }
    }

@app.post("/api/v1/feedback/submit")
async def submit_feedback(req: FeedbackRequest):
    return {
        "status": "success",
        "result": {
            "feedback_id": str(uuid.uuid4()),
            "acknowledged": True,
            "message": "Thank you for your feedback!"
        }
    }

@app.get("/api/v1/citizen/profile")
async def get_citizen_profile(citizen_id: str):
    return {
        "status": "success",
        "result": {
            "citizen_id": citizen_id,
            "active_tickets": 2,
            "pending_applications": 1,
            "completed_services": 15,
            "preferred_language": "en",
            "notification_channels": ["email", "sms", "telegram"]
        }
    }

@app.post("/api/v1/notification/send")
async def send_notification(req: NotificationRequest):
    return {
        "status": "success",
        "result": {
            "notification_id": str(uuid.uuid4()),
            "channel": req.channel,
            "delivered": True,
            "sent_at": str(datetime.datetime.now())
        }
    }

@app.get("/api/v1/analytics/sentiment")
async def get_sentiment_analytics(date_from: str = None, date_to: str = None):
    return {
        "status": "success",
        "result": {
            "overall_sentiment": 0.78,
            "total_interactions": 45231,
            "breakdown": {
                "positive": 65.2,
                "neutral": 28.4,
                "negative": 6.4
            },
            "top_topics": ["passport renewal", "housing grant", "tax filing"]
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8251)

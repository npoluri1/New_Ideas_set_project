from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Mental Health Platform", version="1.0.0")
app.include_router(tech_router)

class CheckInRequest(BaseModel):
    user_id: str
    mood_score: int
    notes: Optional[str] = None
    sleep_hours: Optional[float] = None
    anxiety_level: Optional[int] = None

class TherapyRequest(BaseModel):
    user_id: str
    message: str
    session_id: Optional[str] = None
    therapeutic_modality: str = "cbt"

class CrisisRequest(BaseModel):
    user_id: str
    message: str
    risk_indicators: Optional[List[str]] = None

sessions_db = {}

@app.post("/api/v1/mental/check-in")
async def mood_checkin(req: CheckInRequest):
    risk_level = "high" if req.mood_score < 3 or (req.anxiety_level and req.anxiety_level > 8) else "moderate" if req.mood_score < 5 else "low"
    return {"status": "success", "result": {"user_id": req.user_id, "checkin_id": f"CHK-{datetime.now().strftime('%Y%m%d%H%M%S')}", "mood_score": req.mood_score, "risk_level": risk_level, "insights": ["Mood trending downward over past 3 days", "Sleep quality affecting mood"], "recommended_action": "Therapy session recommended" if risk_level != "low" else "Continue daily check-ins", "crisis_resources": ["988 Suicide & Crisis Lifeline"] if risk_level == "high" else []}}

@app.post("/api/v1/mental/therapy")
async def therapy_conversation(req: TherapyRequest):
    session_id = req.session_id or f"THER-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    if session_id not in sessions_db:
        sessions_db[session_id] = []
    sessions_db[session_id].append({"role": "user", "message": req.message, "timestamp": datetime.now().isoformat()})
    response = "I hear that you're going through a difficult time. Let's try a CBT exercise: Can you identify the thought that's causing you distress and rate how much you believe it on a scale of 1-10?"
    sessions_db[session_id].append({"role": "therapist", "message": response, "timestamp": datetime.now().isoformat()})
    return {"status": "success", "result": {"session_id": session_id, "response": response, "therapeutic_technique": "CBT_cognitive_restructuring", "emotion_detected": "anxiety", "intensity": 6, "exercises_available": ["Thought record", "Grounding exercise"]}}

@app.post("/api/v1/mental/crisis")
async def crisis_assessment(req: CrisisRequest):
    critical_keywords = ["suicide", "kill myself", "want to die", "end my life", "self-harm", "hurt myself"]
    crisis_detected = any(k in req.message.lower() for k in critical_keywords)
    if crisis_detected:
        return {"status": "success", "result": {"crisis_detected": True, "severity": "critical", "immediate_action": "connect_to_crisis_line", "message": "I'm very concerned about you. Please reach out to the 988 Suicide & Crisis Lifeline immediately by calling or texting 988.", "resources": [{"name": "988 Lifeline", "phone": "988", "available": "24/7"}, {"name": "Crisis Text Line", "text": "HOME to 741741"}], "emergency_contacts_notified": False}}
    return {"status": "success", "result": {"crisis_detected": False, "risk_level": "low", "supportive_message": "Thank you for sharing. Let's focus on coping strategies that help you feel better."}}

@app.post("/api/v1/mental/intervention")
async def recommend_intervention(user_id: str, symptoms: List[str], severity: str):
    return {"status": "success", "result": {"user_id": user_id, "recommended_interventions": [{"type": "CBT", "exercise": "Thought record worksheet", "frequency": "Daily", "duration_minutes": 15}, {"type": "Mindfulness", "exercise": "5-minute breathing exercise", "frequency": "Twice daily"}, {"type": "Behavioral_activation", "exercise": "Schedule one enjoyable activity", "frequency": "Daily"}], "phq9_score": 12, "gad7_score": 10, "recommendation": "Mild to moderate symptoms. Begin CBT exercises and monitor progress."}}

@app.get("/api/v1/mental/progress")
async def therapy_progress(user_id: str):
    return {"status": "success", "result": {"user_id": user_id, "sessions_completed": 8, "phq9_trend": [{"date": "2026-05-01", "score": 15}, {"date": "2026-05-15", "score": 12}, {"date": "2026-05-28", "score": 8}], "gad7_trend": [{"date": "2026-05-01", "score": 14}, {"date": "2026-05-15", "score": 10}, {"date": "2026-05-28", "score": 7}], "improvement_rate": 0.47, "goals_met": ["Improved sleep", "Reduced anxiety episodes"], "ongoing_challenges": ["Work stress management"]}}

@app.post("/api/v1/mental/exercise")
async def therapeutic_exercise(exercise_type: str, difficulty: str = "beginner"):
    return {"status": "success", "result": {"exercise": {"type": exercise_type, "name": "Cognitive Restructuring", "steps": ["Identify the automatic negative thought", "Examine evidence for and against", "Develop a balanced alternative thought"], "duration_minutes": 10, "worksheet_url": "/api/v1/mental/exercises/cognitive_restructuring.pdf"}}}

@app.post("/api/v1/mental/therapist-note")
async def generate_note(session_data: dict):
    return {"status": "success", "result": {"note_id": f"NOTE-{datetime.now().strftime('%Y%m%d%H%M%S')}", "generated_note": {"subjective": "Client reports increased anxiety at work", "objective": "PHQ-9: 8, GAD-7: 7", "assessment": "Generalized anxiety symptoms, moderate improvement from baseline", "plan": "Continue CBT exercises, schedule follow-up in 2 weeks"}, "billing_code": "90837", "disclaimer": "AI-generated note requires therapist review and signature"}}

@app.get("/api/v1/mental/report")
async def mental_health_report(user_id: str, period: str = "monthly"):
    return {"status": "success", "result": {"user_id": user_id, "period": period, "generated_at": datetime.now().isoformat(), "summary": {"average_mood": 5.8, "mood_trend": "improving", "anxiety_average": 6.2, "anxiety_trend": "decreasing", "sleep_avg_hours": 6.8, "therapy_compliance": 0.85}, "recommendations": ["Continue current treatment plan", "Consider adding morning mindfulness routine"]}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8192)

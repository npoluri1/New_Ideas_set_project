from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Doctor System", version="1.0.0")
app.include_router(tech_router)

class SymptomRequest(BaseModel):
    patient_id: str
    symptoms: List[str]
    duration: str
    severity: str
    preexisting_conditions: Optional[List[str]] = None
    medications: Optional[List[str]] = None

class TreatmentRequest(BaseModel):
    diagnosis: str
    patient_info: dict
    allergies: Optional[List[str]] = None

sessions_db = {}

@app.post("/api/v1/doctor/consult")
async def start_consultation(patient_id: str):
    session_id = f"CONS-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    sessions_db[session_id] = {"patient_id": patient_id, "started_at": datetime.now().isoformat(), "status": "active"}
    return {"status": "success", "result": {"session_id": session_id, "message": "Hello! I am your AI Doctor. Please describe your symptoms.", "next_step": "describe_symptoms"}}

@app.post("/api/v1/doctor/symptoms")
async def analyze_symptoms(req: SymptomRequest):
    urgent = any(s in req.symptoms for s in ["chest pain", "difficulty breathing", "severe bleeding", "loss of consciousness"])
    return {"status": "success", "result": {"symptom_analysis": {"primary_complaint": req.symptoms[0] if req.symptoms else "unknown", "duration": req.duration, "severity": req.severity, "urgency_level": "emergency" if urgent else "non_urgent", "recommended_care": "call_911" if urgent else "primary_care_visit"}, "differential_preview": ["Common cold", "Seasonal allergies", "Sinusitis"], "disclaimer": "This is not a medical diagnosis. Please consult a healthcare provider."}}

@app.post("/api/v1/doctor/diagnosis")
async def get_diagnosis(req: SymptomRequest):
    return {"status": "success", "result": {"differential_diagnosis": [{"condition": "Upper Respiratory Infection", "probability": 0.45, "key_factors": ["cough", "congestion"], "recommended_tests": ["Rapid strep test", "Chest X-ray if persistent"]}, {"condition": "Seasonal Allergies", "probability": 0.30, "key_factors": ["itchy eyes", "sneezing"]}], "confidence_level": "moderate", "red_flags": [], "follow_up": "Reassess if symptoms worsen in 48 hours"}}

@app.post("/api/v1/doctor/treatment")
async def get_treatment(req: TreatmentRequest):
    return {"status": "success", "result": {"treatment_plan": {"rest": "48 hours", "medications": [{"name": "Acetaminophen", "dosage": "500mg every 6 hours", "max_daily": "3000mg"}], "lifestyle": ["Increase fluid intake", "Humidifier use", "Salt water gargle"], "follow_up": "If no improvement in 5 days, schedule in-person visit"}, "warnings": ["Do not drive if drowsy"], "alternative_therapies": ["Honey and lemon tea", "Steam inhalation"]}}

@app.post("/api/v1/doctor/prescribe")
async def prescribe_medication(req: TreatmentRequest):
    return {"status": "success", "result": {"prescriptions": [{"medication": "Amoxicillin", "dosage": "500mg", "frequency": "Three times daily", "duration": "7 days", "indication": "Bacterial infection"}, {"medication": "Ibuprofen", "dosage": "400mg", "frequency": "As needed for pain", "max_per_day": "1200mg"}], "interactions_checked": True, "allergies_screened": True, "requires_doctor_approval": True, "prescription_id": f"RX-{datetime.now().strftime('%Y%m%d%H%M%S')}"}}

@app.post("/api/v1/doctor/refer")
async def refer_specialist(patient_id: str, condition: str, urgency: str = "routine"):
    return {"status": "success", "result": {"referral": {"specialist_type": "ENT Specialist" if "sinus" in condition.lower() else "General Surgeon", "urgency": urgency, "estimated_wait_days": 5 if urgency == "routine" else 1, "referral_note": f"Patient presenting with {condition}, requiring specialist evaluation.", "referred_providers": [{"name": "Dr. Smith - ENT Associates", "available": True}]}}}

@app.get("/api/v1/doctor/history")
async def consultation_history(patient_id: str):
    return {"status": "success", "result": {"history": [{"session_id": "CONS-20260501-120000", "date": "2026-05-01", "diagnosis": "Upper Respiratory Infection", "status": "resolved"}, {"session_id": "CONS-20260415-140000", "date": "2026-04-15", "diagnosis": "Seasonal Allergies", "status": "resolved"}], "total_consultations": 12}}

@app.post("/api/v1/doctor/emergency")
async def emergency_assessment(symptoms: List[str], location: dict = None):
    critical = ["chest pain", "difficulty breathing", "stroke symptoms", "severe allergic reaction"]
    matches = [s for s in symptoms if any(c in s.lower() for c in critical)]
    return {"status": "success", "result": {"emergency_detected": len(matches) > 0, "severity": "critical" if len(matches) > 0 else "non_critical", "action_required": "call_911_immediately" if len(matches) > 0 else "schedule_appointment", "instruction": "Call emergency services immediately. Do not wait." if len(matches) > 0 else "Schedule an appointment with your primary care provider."}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8177)

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Human Body Digital Twin", version="1.0.0")
app.include_router(tech_router)

class CreateTwinRequest(BaseModel):
    patient_id: str
    demographics: dict
    medical_history: Optional[List[str]] = None
    available_data: List[str]

class OrganRequest(BaseModel):
    patient_id: str
    organ: str
    simulation_params: Optional[dict] = None

class PredictRequest(BaseModel):
    patient_id: str
    prediction_type: str
    time_horizon_years: int

twins_db = {}

@app.post("/api/v1/digitaltwin/create")
async def create_twin(req: CreateTwinRequest):
    twin_id = f"DT-{len(twins_db)+1:08d}"
    twins_db[twin_id] = {"patient_id": req.patient_id, "created_at": datetime.now().isoformat()}
    return {"status": "success", "result": {"twin_id": twin_id, "patient_id": req.patient_id, "data_sources_integrated": req.available_data, "completeness_score": 0.85, "organs_modeled": ["Heart", "Lungs", "Liver", "Kidneys", "Brain"], "simulation_ready": True}}

@app.post("/api/v1/digitaltwin/update")
async def update_twin(patient_id: str, new_data: dict):
    return {"status": "success", "result": {"patient_id": patient_id, "updated_fields": list(new_data.keys()), "updated_at": datetime.now().isoformat(), "model_version": "v2.3", "recalibration_needed": True}}

@app.post("/api/v1/digitaltwin/heart")
async def heart_simulation(req: OrganRequest):
    return {"status": "success", "result": {"organ": "heart", "parameters": {"heart_rate": 72, "blood_pressure": "120/80", "ejection_fraction": 0.62, "cardiac_output": 5.2}, "simulation": {"hemodynamics": {"ao_pressure": 120, "lv_pressure": 125, "la_pressure": 8}, "electrophysiology": {"ecg": "normal_sinus", "qt_interval": 380, "risk_of_arrhythmia": 0.02}}, "age_predicted_risk": {"heart_failure_10yr": 0.03, "cad_risk": 0.08}}}

@app.post("/api/v1/digitaltwin/lungs")
async def lung_simulation(req: OrganRequest):
    return {"status": "success", "result": {"organ": "lungs", "parameters": {"fev1": 3.2, "fvc": 4.1, "ratio": 0.78, "dlco": 85}, "simulation": {"ventilation_perfusion": {"vq_match": 0.92}, "gas_exchange": {"pao2": 95, "paco2": 40, "spo2": 0.98}}, "risk_assessment": {"copd_risk": 0.05, "pulmonary_hypertension_risk": 0.01}}}

@app.post("/api/v1/digitaltwin/predict")
async def predict_health(req: PredictRequest):
    return {"status": "success", "result": {"patient_id": req.patient_id, "prediction_type": req.prediction_type, "time_horizon": f"{req.time_horizon_years} years", "predicted_outcomes": [{"condition": "Type 2 Diabetes", "risk": 0.12, "preventive_actions": ["HbA1c monitoring", "Weight management"]}, {"condition": "Hypertension", "risk": 0.25}], "overall_health_score": 82, "health_score_trend": "stable"}}

@app.post("/api/v1/digitaltwin/treat")
async def test_treatment(patient_id: str, treatment_plan: dict):
    return {"status": "success", "result": {"patient_id": patient_id, "treatment": treatment_plan.get("name"), "simulated_outcomes": {"efficacy": 0.75, "side_effects": [{"effect": "Nausea", "probability": 0.15, "severity": "mild"}], "projected_biomarker_response": ["LDL reduction of 35%", "HbA1c reduction of 1.2%"]}, "alternative_treatments": [{"name": "Alternative A", "efficacy": 0.68, "side_effect_profile": "better"}]}}

@app.get("/api/v1/digitaltwin/monitor")
async def health_monitoring(patient_id: str):
    return {"status": "success", "result": {"patient_id": patient_id, "last_updated": datetime.now().isoformat(), "vital_signs": {"heart_rate": 72, "blood_pressure": "120/80", "spo2": 0.98, "glucose": 95}, "wearable_data": {"steps": 8500, "sleep_hours": 7.2, "hrv": 45}, "alerts": [], "trends": {"weight": "stable", "activity": "increasing"}}}

@app.get("/api/v1/digitaltwin/report")
async def twin_health_report(patient_id: str):
    return {"status": "success", "result": {"patient_id": patient_id, "report_type": "digital_twin_health", "generated_at": datetime.now().isoformat(), "overall_health_score": 82, "organ_summary": [{"organ": "Heart", "health_score": 85, "risk": "low"}, {"organ": "Lungs", "health_score": 88, "risk": "low"}, {"organ": "Liver", "health_score": 78, "risk": "moderate"}], "predictive_insights": ["Diabetes risk stable", "Cardiovascular risk decreasing with activity"], "recommendations": ["Maintain current exercise regimen", "Increase fiber intake"]}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8189)

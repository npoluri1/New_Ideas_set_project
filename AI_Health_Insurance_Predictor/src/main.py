from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Health Insurance Predictor", version="1.0.0")
app.include_router(tech_router)

class CostPredictRequest(BaseModel):
    member_id: str
    age: int
    gender: str
    chronic_conditions: List[str]
    prior_claims: Optional[list] = None

class UtilizationRequest(BaseModel):
    member_id: str
    age: int
    risk_score: float
    prior_utilization: dict

class DiseaseRiskRequest(BaseModel):
    member_id: str
    age: int
    bmi: float
    smoking_status: str
    family_history: List[str]
    lab_results: Optional[dict] = None

@app.post("/api/v1/health/predict/cost")
async def predict_cost(req: CostPredictRequest):
    base_cost = 5000 + req.age * 50 + len(req.chronic_conditions) * 3000
    return {"status": "success", "result": {"member_id": req.member_id, "predicted_annual_cost": round(base_cost, 2), "prediction_breakdown": {"inpatient": round(base_cost * 0.35, 2), "outpatient": round(base_cost * 0.30, 2), "pharmacy": round(base_cost * 0.25, 2), "other": round(base_cost * 0.10, 2)}, "risk_adjustment": 1.15, "confidence_interval": {"p50": base_cost, "p10": round(base_cost * 0.7, 2), "p90": round(base_cost * 1.5, 2)}}}

@app.post("/api/v1/health/predict/utilization")
async def predict_utilization(req: UtilizationRequest):
    return {"status": "success", "result": {"member_id": req.member_id, "predictions": {"inpatient_admissions": 0.15, "er_visits": 1.2, "primary_care_visits": 4.5, "specialist_visits": 3.2, "prescription_fills": 8}, "high_cost_pct": 0.05, "utilization_tier": "moderate"}}

@app.post("/api/v1/health/predict/disease-risk")
async def predict_disease_risk(req: DiseaseRiskRequest):
    diabetes_risk = max(0, min(1, 0.05 + (req.age - 30) * 0.005 + (req.bmi - 25) * 0.02 + (0.1 if req.smoking_status == "current" else 0)))
    heart_disease_risk = max(0, min(1, 0.03 + (req.age - 40) * 0.008 + (req.bmi - 25) * 0.015 + (0.15 if req.smoking_status == "current" else 0)))
    return {"status": "success", "result": {"member_id": req.member_id, "risks": [{"disease": "Type 2 Diabetes", "risk_score": round(diabetes_risk, 3), "risk_level": "low" if diabetes_risk < 0.2 else "moderate" if diabetes_risk < 0.5 else "high"}, {"disease": "Heart Disease", "risk_score": round(heart_disease_risk, 3), "risk_level": "low" if heart_disease_risk < 0.2 else "moderate" if heart_disease_risk < 0.5 else "high"}], "preventive_recommendations": ["Annual physical exam", "HbA1c screening", "Lipid panel"]}}

@app.post("/api/v1/health/predict/readmission")
async def predict_readmission(discharge_data: dict):
    return {"status": "success", "result": {"readmission_risk_30day": 0.12, "risk_level": "low", "key_factors": ["age > 65", "congestive_heart_failure", "prior_readmission"], "recommended_interventions": ["Follow-up appointment within 7 days", "Medication reconciliation", "Home health referral"]}}

@app.post("/api/v1/health/stratify")
async def stratify_members(population_data: dict):
    return {"status": "success", "result": {"segments": [{"group": "Healthy", "members": 45000, "avg_cost": 2500, "pct": 0.45}, {"group": "At Risk", "members": 25000, "avg_cost": 8500, "pct": 0.25}, {"group": "Chronic", "members": 20000, "avg_cost": 18500, "pct": 0.20}, {"group": "Complex", "members": 10000, "avg_cost": 45000, "pct": 0.10}], "stratification_model": "gradient_boosting", "top_cost_drivers": ["Diabetes", "Heart Disease", "Cancer"]}}

@app.post("/api/v1/health/network")
async def analyze_network(provider_data: dict):
    return {"status": "success", "result": {"network_metrics": {"total_providers": 15000, "avg_cost_per_claim": 250, "quality_score": 4.2, "access_score": 3.8}, "top_performers": [{"provider": "Mayo Clinic", "quality": 4.8, "cost_efficiency": 0.85}], "network_gaps": ["Rural primary care", "Pediatric mental health"]}}

@app.get("/api/v1/health/population")
async def population_health():
    return {"status": "success", "result": {"total_members": 100000, "avg_risk_score": 1.25, "top_conditions": [{"condition": "Hypertension", "prevalence": 0.28}, {"condition": "Diabetes", "prevalence": 0.12}, {"condition": "Asthma", "prevalence": 0.08}], "utilization_rates": {"admissions_per_1000": 85, "er_visits_per_1000": 250, "pmpm_cost": 525}}}

@app.get("/api/v1/health/report")
async def health_report(report_type: str = "monthly"):
    return {"status": "success", "result": {"report_type": report_type, "generated_at": datetime.now().isoformat(), "key_metrics": {"pmpm": 525, "medical_loss_ratio": 0.85, "readmission_rate": 0.08, "preventable_admissions": 0.12, "generic_dispensing_rate": 0.85}, "trends": {"cost_trend": "+5.2% YoY", "utilization_trend": "+2.1% YoY"}}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8174)

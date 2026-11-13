from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Cancer Detection System", version="1.0.0")
app.include_router(tech_router)

class ScreenRequest(BaseModel):
    patient_age: int
    gender: str
    risk_factors: dict
    symptoms: Optional[List[str]] = None
    family_history: Optional[List[str]] = None

class ImageDetectRequest(BaseModel):
    image_type: str
    body_part: str
    findings: Optional[str] = None

class BiopsyRequest(BaseModel):
    sample_type: str
    biomarkers: dict
    clinical_context: dict

@app.post("/api/v1/cancer/screen")
async def cancer_screening(req: ScreenRequest):
    risk_score = min(100, sum(v * 0.1 if isinstance(v, (int, float)) else 0 for v in req.risk_factors.values()))
    return {"status": "success", "result": {"patient_age": req.patient_age, "overall_risk_score": round(risk_score, 2), "recommended_screens": [{"cancer_type": "Breast", "screen": "Mammogram", "frequency": "Annual", "age_to_start": 40}, {"cancer_type": "Colorectal", "screen": "Colonoscopy", "frequency": "10 years", "age_to_start": 45}], "high_risk_factors": ["age", "family_history"] if req.family_history else [], "next_screening_due": "Immediately" if risk_score > 50 else "Within 1 year"}}

@app.post("/api/v1/cancer/detect-image")
async def detect_cancer_image(req: ImageDetectRequest):
    return {"status": "success", "result": {"image_type": req.image_type, "body_part": req.body_part, "findings": [{"finding": "No suspicious mass detected", "confidence": 0.97, "birads_category": "2", "location": "Right breast upper outer quadrant"}], "critical_alerts": [], "recommended_follow_up": "Routine screening in 1 year", "nodules_detected": 0}}

@app.post("/api/v1/cancer/biopsy")
async def analyze_biopsy(req: BiopsyRequest):
    return {"status": "success", "result": {"sample_type": req.sample_type, "ctdna_detected": True, "max_vaf": 0.023, "methylation_score": 0.78, "cancer_types_suggested": [{"type": "Colorectal", "likelihood": 0.65, "methylation_signatures": ["SEPT9", "BCAT1"]}, {"type": "Lung", "likelihood": 0.15}], "tissue_of_origin": "Colorectal", "mutation_found": ["KRAS G12D", "TP53 R175H"]}}

@app.post("/api/v1/cancer/genomic-profile")
async def genomic_profile(tumor_data: dict):
    return {"status": "success", "result": {"tmb": 12.5, "msi_status": "MSS", "hRd_score": 35, "biomarkers": [{"marker": "PD-L1 CPS", "value": 15, "positive": True}, {"marker": "HER2", "value": "3+", "positive": True}], "actionable_mutations": [{"gene": "EGFR", "variant": "L858R", "drug": "Osimertinib", "evidence": "NCCN Category 1"}], "clinical_trials_available": 5}}

@app.post("/api/v1/cancer/risk")
async def cancer_risk(req: ScreenRequest):
    return {"status": "success", "result": {"cancer_type_risks": [{"type": "Breast Cancer", "lifetime_risk_pct": 12.5, "population_avg": 12.0, "risk_level": "average", "screening": "Mammogram at 40"}, {"type": "Ovarian Cancer", "lifetime_risk_pct": 2.5, "population_avg": 1.3, "risk_level": "slightly_elevated"}], "modifiable_risk_factors": ["BMI", "Smoking", "Alcohol"], "prevention_tips": ["Maintain healthy weight", "Regular exercise", "Limit alcohol"]}}

@app.post("/api/v1/cancer/staging")
async def predict_staging(clinical_data: dict):
    return {"status": "success", "result": {"predicted_tnm": {"t": "T2", "n": "N1", "m": "M0"}, "stage_group": "IIB", "prognosis": {"5yr_survival": 0.72, "recurrence_risk": 0.25}, "ajcc_edition": "8th", "staging_method": "AJCC_prognostic"}}

@app.post("/api/v1/cancer/treatment")
async def treatment_recommendation(diagnosis: dict):
    return {"status": "success", "result": {"cancer_type": diagnosis.get("type", "NSCLC"), "stage": diagnosis.get("stage", "IIB"), "recommendations": [{"line": "First-line", "regimen": "Pembrolizumab + Pemetrexed + Carboplatin", "evidence": "NCCN Category 1", "expected_response_rate": 0.55}, {"alternative": "Surgical resection", "criteria": "Medically operable"}], "clinical_trials": [{"trial": "KEYNOTE-789", "phase": "III", "eligibility": "Matched"}]}}

@app.get("/api/v1/cancer/monitor")
async def treatment_monitoring(patient_id: str):
    return {"status": "success", "result": {"patient_id": patient_id, "treatment_response": "partial_response", "tumor_change_pct": -35, "ctdna_trend": "declining", "ae_grades": {"nausea": 1, "fatigue": 2}, "next_assessment": "2026-07-15", "recommendation": "Continue current regimen"}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8183)

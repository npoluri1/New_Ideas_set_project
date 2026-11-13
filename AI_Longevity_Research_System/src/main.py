from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Longevity Research System", version="1.0.0")
app.include_router(tech_router)

class BioAgeRequest(BaseModel):
    chronological_age: int
    biomarkers: dict
    lifestyle_factors: Optional[dict] = None
    genetic_data: Optional[dict] = None

class ClockRequest(BaseModel):
    methylation_data: dict
    tissue_type: str = "blood"

class InterventionRequest(BaseModel):
    compound_smiles: str
    target: Optional[str] = None

class PlanRequest(BaseModel):
    bio_age: int
    chrono_age: int
    goals: List[str]
    preferences: Optional[dict] = None

@app.post("/api/v1/longevity/biological-age")
async def biological_age(req: BioAgeRequest):
    calculated_age = req.chronological_age - 2 + sum(v * 0.05 if isinstance(v, (int, float)) else 0 for v in req.biomarkers.values()) / max(len(req.biomarkers), 1)
    return {"status": "success", "result": {"chronological_age": req.chronological_age, "biological_age": round(calculated_age, 1), "age_delta": round(calculated_age - req.chronological_age, 1), "aging_rate": "slower_than_average" if calculated_age < req.chronological_age else "faster_than_average", "age_estimators": [{"method": "Homeostatic dysregulation", "age": round(calculated_age + 1, 1)}, {"method": "Inflammatory clock", "age": round(calculated_age - 1, 1)}], "recommendations": ["Consider intermittent fasting", "Increase NAD+ precursors"]}}

@app.post("/api/v1/longevity/aging-clock")
async def aging_clock(req: ClockRequest):
    return {"status": "success", "result": {"tissue": req.tissue_type, "dna_methylation_age": 52.5, "horvath_clock": 53.2, "hannum_clock": 51.8, "grimage": 55.1, "phenoage": 50.5, "age_acceleration": 2.5, "epigenetic_age_analysis": ["Age acceleration detected in immune system pathways"], "interventions_to_slow": ["Rapamycin analogs", "Metformin"]}}

@app.post("/api/v1/longevity/targets")
async def identify_targets(omics_data: dict):
    return {"status": "success", "result": {"longevity_targets": [{"gene": "mTOR", "pathway": "Nutrient sensing", "druggable": True, "evidence_level": "strong"}, {"gene": "SIRT1", "pathway": "NAD+ metabolism", "druggable": True, "evidence_level": "moderate"}, {"gene": "FOXO3", "pathway": "Stress resistance", "druggable": False}], "top_hits": [{"target": "mTORC1 inhibition", "estimated_lifespan_extension": 0.12}]}}

@app.post("/api/v1/longevity/interventions")
async def screen_interventions(req: InterventionRequest):
    return {"status": "success", "result": {"compound": req.compound_smiles, "target": req.target, "anti_aging_score": 0.72, "mechanisms": ["mTOR inhibition", "Autophagy activation", "Senolytic activity"], "predicted_effect": {"lifespan_extension_pct": 15, "healthspan_extension_pct": 22}, "toxicity_score": 0.15, "known_drug": True, "clinical_trials": ["NCT05203324 - Rapamycin and aging"]}}

@app.post("/api/v1/longevity/biomarkers")
async def analyze_biomarkers(biomarker_data: dict):
    return {"status": "success", "result": {"biomarker_analysis": [{"marker": "Telomere length", "value": "6.5 kb", "percentile": 65, "trend": "declining"}, {"marker": "NAD+ levels", "value": "35 uM", "percentile": 40, "trend": "low"}, {"marker": "hsCRP", "value": "1.2 mg/L", "percentile": 75, "trend": "normal"}], "overall_biological_health_score": 72, "inflammatory_score": 0.25, "oxidative_stress_score": 0.35}}

@app.post("/api/v1/longevity/plan")
async def longevity_plan(req: PlanRequest):
    return {"status": "success", "result": {"plan_id": f"LONG-{datetime.now().strftime('%Y%m%d%H%M%S')}", "biological_age": req.bio_age, "goals": req.goals, "interventions": [{"category": "Supplement", "name": "NMN", "dosage": "500mg daily", "evidence": "NAD+ precursor"}, {"category": "Lifestyle", "name": "Time-restricted feeding", "protocol": "16:8 schedule"}, {"category": "Medication", "name": "Metformin", "dosage": "500mg BID", "note": "Requires prescription"}], "projected_impact": {"age_slowdown": "Slow biological aging by 15%", "healthspan_extension": "5-7 years"}}}

@app.post("/api/v1/longevity/lifespan-predict")
async def predict_lifespan(health_data: dict):
    return {"status": "success", "result": {"predicted_lifespan": 85, "predicted_healthspan": 78, "lifespan_healthspan_gap": 7, "mortality_risk_10yr": 0.08, "top_modifiable_risk_factors": ["Smoking cessation could add 8 years", "BMI optimization could add 3 years"], "genetic_score_percentile": 72}}

@app.get("/api/v1/longevity/report")
async def longevity_report(patient_id: str):
    return {"status": "success", "result": {"patient_id": patient_id, "report_type": "longevity_assessment", "generated_at": datetime.now().isoformat(), "biological_age": 52.5, "chronological_age": 50, "summary": "Biological age is 2.5 years above chronological age. Interventions recommended.", "key_findings": ["Elevated inflammatory markers", "Suboptimal NAD+ levels", "Good telomere length"], "recommendations": ["NMN supplementation", "Anti-inflammatory diet", "Strength training 3x/week"]}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8188)

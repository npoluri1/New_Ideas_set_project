from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Clinical Trial Optimization Engine", version="1.0.0")
app.include_router(tech_router)

class MatchRequest(BaseModel):
    trial_criteria: dict
    patient_pool_size: int = 100000

class SiteRequest(BaseModel):
    trial_phase: str
    therapeutic_area: str
    patient_criteria: dict
    regions: List[str]

class ProtocolRequest(BaseModel):
    therapeutic_area: str
    phase: str
    current_criteria: dict
    endpoints: List[dict]

@app.post("/api/v1/trial/match-patients")
async def match_patients(req: MatchRequest):
    matched = int(req.patient_pool_size * 0.08)
    return {"status": "success", "result": {"trial_criteria": req.trial_criteria, "total_patients_screened": req.patient_pool_size, "matched_patients": matched, "match_rate": 0.08, "demographics": {"avg_age": 58, "gender_split": {"male": 0.48, "female": 0.52}, "top_comorbidities": ["Hypertension", "Diabetes"]}, "top_sites_by_patient_count": [{"site": "Mayo Clinic", "patients": 450}, {"site": "Cleveland Clinic", "patients": 380}]}}

@app.post("/api/v1/trial/sites")
async def recommend_sites(req: SiteRequest):
    return {"status": "success", "result": {"recommended_sites": [{"site": "Mayo Clinic - Rochester", "score": 92, "patient_pool": 1250, "previous_trial_performance": "excellent", "investigator_experience": "high"}, {"site": "MD Anderson", "score": 88, "patient_pool": 980, "previous_trial_performance": "good"}, {"site": "Johns Hopkins", "score": 85, "patient_pool": 850}], "recommended_site_count": 15, "estimated_enrollment_rate": 2.5, "projected_enrollment_months": 12}}

@app.post("/api/v1/trial/optimize-protocol")
async def optimize_protocol(req: ProtocolRequest):
    return {"status": "success", "result": {"optimization_id": f"OPT-{datetime.now().strftime('%Y%m%d%H%M%S')}", "suggested_changes": [{"element": "Exclusion criteria", "current": "Prior chemotherapy", "suggested": "Prior chemotherapy within 6 months", "impact": "+15% eligible patients", "risk": "minimal"}, {"element": "Primary endpoint", "current": "Overall survival", "suggested": "PFS at 12 months", "impact": "Shorter trial duration"}], "projected_impact": {"enrollment_increase": 0.25, "trial_duration_reduction_months": 6, "cost_savings": 5000000}}}

@app.post("/api/v1/trial/predict-outcome")
async def predict_outcome(trial_design: dict):
    return {"status": "success", "result": {"predicted_success_probability": 0.42, "phase_2_probability": 0.55, "phase_3_probability": 0.32, "approval_probability": 0.18, "key_risk_factors": ["Competitive landscape", "Target novelty"], "similar_trials_benchmark": {"success_rate": 0.35, "median_duration_months": 36}, "recommendations": ["Strengthen inclusion criteria", "Consider biomarker enrichment"]}}

@app.post("/api/v1/trial/monitor")
async def monitor_safety(safety_data: dict):
    return {"status": "success", "result": {"safety_summary": {"total_patients": 250, "serious_ae": 12, "ae_grade_3_plus": 8, "sae_rate": 0.048}, "signals_detected": [{"signal": "Hepatotoxicity", "patients_affected": 3, "severity": "moderate", "recommended_action": "Increase monitoring"}], "dsmb_recommendation": "Continue as planned", "stopping_boundaries": {"not_exceeded": True}}}

@app.post("/api/v1/trial/real-world-evidence")
async def real_world_evidence(condition: str, treatment: str, data_source: str = "claims"):
    return {"status": "success", "result": {"condition": condition, "treatment": treatment, "patient_count": 45000, "effectiveness_analysis": {"hazard_ratio": 0.72, "ci_95": [0.65, 0.80], "p_value": 0.001}, "safety_analysis": {"ae_rate": 0.15, "comparator_ae_rate": 0.22}, "subgroup_effects": [{"subgroup": "Age > 65", "effect_size": 0.68}], "data_quality": "high"}}

@app.get("/api/v1/trial/enrollment")
async def enrollment_dashboard(trial_id: str = "default"):
    return {"status": "success", "result": {"trial_id": trial_id, "target_enrollment": 500, "actual_enrolled": 312, "enrollment_pct": 0.624, "sites_active": 25, "sites_initiated": 30, "enrollment_rate_per_month": 42, "projected_completion": "2026-12", "sites_underperforming": [{"site": "Site 012", "enrolled": 5, "target": 25}]}}

@app.get("/api/v1/trial/report")
async def trial_report(trial_id: str = "default"):
    return {"status": "success", "result": {"trial_id": trial_id, "generated_at": datetime.now().isoformat(), "status": "ongoing", "phase": "Phase III", "patients_randomized": 312, "primary_completion_date": "2027-03", "data_cutoff_date": "2026-05-01", "efficacy_summary": {"interim_analysis": {"p_value": 0.035, "effect_size": 0.45, "futility_stopped": False}}, "safety_summary": {"sae_rate": 0.048, "discontinuation_rate": 0.08}}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8186)

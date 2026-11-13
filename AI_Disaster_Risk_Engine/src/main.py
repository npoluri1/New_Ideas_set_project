from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Disaster Risk Engine", version="1.0.0")
app.include_router(tech_router)

class HazardRequest(BaseModel):
    hazard_type: str
    location: dict
    return_periods: Optional[List[int]] = [10, 50, 100, 250]

class LossRequest(BaseModel):
    event_type: str
    location: str
    severity: float
    affected_policies: List[str]

class ClimateRequest(BaseModel):
    location: str
    time_horizon_years: int
    scenarios: List[str]

alerts_db = [
    {"id": "ALERT-001", "type": "hurricane", "severity": "warning", "location": "Gulf Coast", "timestamp": "2026-05-30T10:00:00Z"}
]

@app.post("/api/v1/disaster/hazard")
async def hazard_analysis(req: HazardRequest):
    return {"status": "success", "result": {"hazard_type": req.hazard_type, "location": req.location, "risk_scores": {"10yr": 0.02, "50yr": 0.08, "100yr": 0.15, "250yr": 0.25}, "aep_curve": [{"return_period": rp, "loss": round(100000000 * (rp / 100) ** 0.5, 2)} for rp in req.return_periods], "zone": "moderate_risk", "historical_frequency": "1 event per 15 years"}}

@app.get("/api/v1/disaster/exposure")
async def exposure_analysis(hazard_type: str = "hurricane", region: str = "Southeast"):
    return {"status": "success", "result": {"region": region, "hazard": hazard_type, "total_exposure": 2500000000, "policies_at_risk": 45000, "exposure_by_zone": {"high": {"policies": 5000, "exposure": 500000000}, "moderate": {"policies": 15000, "exposure": 1000000000}, "low": {"policies": 25000, "exposure": 1000000000}}, "top_cities_at_risk": [{"city": "Miami", "exposure": 500000000}, {"city": "Tampa", "exposure": 350000000}]}}

@app.post("/api/v1/disaster/loss-estimate")
async def estimate_losses(req: LossRequest):
    return {"status": "success", "result": {"event_type": req.event_type, "location": req.location, "severity": req.severity, "estimated_insured_loss": 25000000, "estimated_total_loss": 45000000, "policies_affected": len(req.affected_policies), "loss_breakdown": {"property": 18000000, "auto": 5000000, "business_interruption": 2000000}, "confidence_interval": {"p50": 25000000, "p10": 15000000, "p90": 40000000}}}

@app.get("/api/v1/disaster/alerts")
async def get_alerts():
    return {"status": "success", "result": {"alerts": alerts_db, "count": len(alerts_db), "active_warnings": 1}}

@app.post("/api/v1/disaster/climate-risk")
async def climate_risk(req: ClimateRequest):
    return {"status": "success", "result": {"location": req.location, "time_horizon": f"{req.time_horizon_years} years", "scenarios": [{"name": s, "risk_increase_pct": round(10 + hash(s) % 30, 1), "key_hazards": ["flood", "heatwave"], "annual_loss_change": round(5000000 * (1 + (hash(s) % 20) / 100), 2)} for s in req.scenarios], "adaptation_cost": 15000000, "recommended_actions": ["Increase coastal rates by 15%", "Adjust underwriting criteria for flood zones"]}}

@app.get("/api/v1/disaster/historical")
async def historical_data(hazard_type: str = "hurricane", years: int = 30):
    return {"status": "success", "result": {"hazard_type": hazard_type, "years": years, "events": [{"year": 2025, "events": 12, "total_loss": 85000000000}, {"year": 2024, "events": 14, "total_loss": 95000000000}], "annual_average_loss": 75000000000, "trend": "increasing", "most_costly_event": {"name": "Hurricane Ian", "year": 2022, "loss": 112000000000}}}

@app.post("/api/v1/disaster/scenario")
async def run_scenario(scenario_params: dict):
    return {"status": "success", "result": {"scenario": scenario_params, "projected_losses": {"base": 25000000, "worst_case": 75000000, "best_case": 10000000}, "capital_impact": -0.05, "rating_impact": "AA to A+", "recovery_time_months": 12}}

@app.get("/api/v1/disaster/report")
async def disaster_report(report_type: str = "quarterly"):
    return {"status": "success", "result": {"report_type": report_type, "generated_at": datetime.now().isoformat(), "key_metrics": {"total_exposure": 2500000000, "pml_100yr": 350000000, "pml_250yr": 600000000, "annual_expected_loss": 50000000, "risk_adjusted_capital": 400000000}, "top_risks": [{"hazard": "Hurricane", "exposure": 1500000000}, {"hazard": "Earthquake", "exposure": 500000000}]}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8173)

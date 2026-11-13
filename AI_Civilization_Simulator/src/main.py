from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import uuid
from datetime import datetime
from core_tech import router as tech_router

app = FastAPI(title="AI Civilization Simulator", version="1.0.0")
app.include_router(tech_router)

class CivilizationConfig(BaseModel):
    name: str
    starting_era: str
    population: int
    resources: dict
    ai_agents: bool = True

class PolicyDecision(BaseModel):
    civilization_id: str
    policy_type: str
    decision: str
    expected_impact: dict

class SimulationTick(BaseModel):
    civilization_id: str
    years_to_simulate: int = 10
    events: Optional[List[dict]] = None

@app.post("/api/v1/civ-sim/initialize")
async def initialize_civilization(config: CivilizationConfig):
    return {
        "status": "success",
        "civilization_id": str(uuid.uuid4()),
        "name": config.name,
        "era": config.starting_era,
        "population": config.population,
        "resources": config.resources,
        "metrics": {
            "gdp_per_capita": 25000,
            "hdi": 0.75,
            "gini_coefficient": 0.35,
            "carbon_emissions_tco2": 5000000,
            "technology_level": 0.45,
            "social_stability": 0.80
        },
        "agent_count": 100 if config.ai_agents else 0,
        "initialized_at": datetime.utcnow().isoformat()
    }

@app.post("/api/v1/civ-sim/tick")
async def simulate_tick(tick: SimulationTick):
    return {
        "status": "success",
        "civilization_id": tick.civilization_id,
        "years_elapsed": tick.years_to_simulate,
        "new_era": "INFORMATION_AGE",
        "events": [
            {"year": 2, "event": "Technological breakthrough in energy storage", "impact": "+15% industrial output"},
            {"year": 5, "event": "Major conflict between neighboring states", "impact": "-8% GDP, +5% military spending"},
            {"year": 8, "event": "Climate policy implemented", "impact": "-20% emissions, -2% GDP growth"}
        ],
        "updated_metrics": {
            "gdp_per_capita": 32000,
            "hdi": 0.82,
            "gini_coefficient": 0.32,
            "carbon_emissions_tco2": 4000000,
            "technology_level": 0.62,
            "social_stability": 0.72
        },
        "simulation_speed": "1M years/second"
    }

@app.post("/api/v1/civ-sim/policy")
async def apply_policy(policy: PolicyDecision):
    return {
        "status": "success",
        "policy_id": str(uuid.uuid4()),
        "civilization_id": policy.civilization_id,
        "policy": policy.policy_type,
        "decision": policy.decision,
        "projected_outcomes": {
            "short_term_5yrs": {"gdp_impact": -0.02, "emissions_impact": -0.30},
            "medium_term_20yrs": {"gdp_impact": 0.08, "hdi_impact": 0.05},
            "long_term_50yrs": {"sustainability_score": 0.85, "risk_reduction": 0.40}
        },
        "simulation_confidence": 0.78
    }

@app.post("/api/v1/civ-sim/what-if")
async def what_if_scenario(civilization_id: str, scenario_parameters: dict):
    return {
        "status": "success",
        "scenario_id": str(uuid.uuid4()),
        "civilization_id": civilization_id,
        "baseline_outcome": {"survival_probability": 0.85, "ascension_timeline_years": 150},
        "scenario_outcome": {"survival_probability": 0.62, "ascension_timeline_years": 200},
        "divergence_points": [
            {"year": 15, "event": "Resource shortage triggers conflict", "probability": 0.45},
            {"year": 40, "event": "Technological singularity", "probability": 0.30}
        ],
        "key_factors": ["Resource management", "Technological investment", "Social cohesion"]
    }

@app.get("/api/v1/civ-sim/history/{civilization_id}")
async def get_civilization_history(civilization_id: str):
    return {
        "civilization_id": civilization_id,
        "name": "Test Civilization",
        "age_years": 500,
        "population": 85000000,
        "era": "SPACE_AGE",
        "major_events": [
            {"year": 0, "event": "Founded", "era": "AGRICULTURAL"},
            {"year": 150, "event": "Industrial Revolution", "era": "INDUSTRIAL"},
            {"year": 300, "event": "Information Age", "era": "INFORMATION"},
            {"year": 450, "event": "Space Colonization", "era": "SPACE_AGE"}
        ],
        "current_state": {"stability": "HIGH", "threats": ["Climate change", "AI alignment"]}
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8335)

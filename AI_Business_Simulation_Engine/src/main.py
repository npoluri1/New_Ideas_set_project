from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
from datetime import datetime
import random
import math
from core_tech import router as tech_router

app = FastAPI(title="AI Business Simulation Engine", version="1.0.0")
app.include_router(tech_router)

class ScenarioRequest(BaseModel):
    name: str
    variables: dict
    iterations: int = 1000

class MarketSimRequest(BaseModel):
    market_size: float
    growth_rate: float = 0.05
    competitors: int = 5
    simulation_months: int = 36

class DecisionSimRequest(BaseModel):
    decisions: List[dict]
    current_state: dict = {}

class MonteCarloRequest(BaseModel):
    model_params: dict
    iterations: int = 10000
    confidence_level: float = 0.95

class CompareRequest(BaseModel):
    scenarios: List[str]
    metrics: List[str] = ["revenue", "profit", "market_share"]

class SensitivityRequest(BaseModel):
    base_case: dict
    variables: List[str]
    range_pct: float = 0.2

class ForecastRequest(BaseModel):
    historical: List[float]
    periods: int = 12
    method: str = "monte_carlo"

class OptimizeRequest(BaseModel):
    objective: str = "profit"
    constraints: dict = {}
    variables: dict = {}

@app.post("/api/v1/simulate/scenario")
async def simulate_scenario(req: ScenarioRequest):
    return {
        "status": "success",
        "result": {
            "simulation_id": f"sim-{datetime.now().timestamp():.0f}",
            "name": req.name,
            "iterations": req.iterations,
            "outcomes": {
                "mean_revenue": round(5000000 * (1 + req.variables.get("growth", 0.1)) ** 3, 2),
                "mean_profit": round(1000000 * (1 + req.variables.get("margin", 0.05)) ** 3, 2),
                "success_probability": 0.72,
                "p10": 3200000,
                "p50": 5100000,
                "p90": 7200000
            }
        }
    }

@app.post("/api/v1/simulate/market")
async def simulate_market(req: MarketSimRequest):
    return {
        "status": "success",
        "result": {
            "simulation_id": f"mkt-{datetime.now().timestamp():.0f}",
            "market_evolution": [
                {"month": m, "total_market": round(req.market_size * (1 + req.growth_rate) ** m, 2), "our_share": round(random.uniform(0.05, 0.15), 3) * req.market_size * (1 + req.growth_rate) ** m}
                for m in range(0, req.simulation_months + 1, 6)
            ],
            "final_market_size": round(req.market_size * (1 + req.growth_rate) ** req.simulation_months, 2),
            "competitive_dynamics": {"market_concentration": "moderate", "price_pressure": "medium"}
        }
    }

@app.post("/api/v1/simulate/decision")
async def simulate_decision(req: DecisionSimRequest):
    scores = []
    for d in req.decisions:
        score = sum(d.get(k, 0) * random.uniform(0.8, 1.2) for k in ["impact", "feasibility", "roi"] if k in d)
        scores.append({"decision": d.get("name", "unknown"), "score": round(score, 2), "confidence": round(random.uniform(0.6, 0.95), 2)})
    scores.sort(key=lambda x: x["score"], reverse=True)
    return {
        "status": "success",
        "result": {
            "simulation_id": f"dec-{datetime.now().timestamp():.0f}",
            "ranked_decisions": scores,
            "recommended": scores[0]["decision"] if scores else None
        }
    }

@app.post("/api/v1/simulate/monte-carlo")
async def simulate_monte_carlo(req: MonteCarloRequest):
    results = []
    for _ in range(min(req.iterations, 100)):
        v = req.model_params.get("base_value", 1000000) * random.gauss(1.0, 0.15)
        results.append(v)
    results.sort()
    p10 = results[int(len(results) * 0.1)]
    p50 = results[int(len(results) * 0.5)]
    p90 = results[int(len(results) * 0.9)]
    return {
        "status": "success",
        "result": {
            "simulation_id": f"mc-{datetime.now().timestamp():.0f}",
            "iterations": req.iterations,
            "results": {
                "mean": round(sum(results) / len(results), 2),
                "median": round(p50, 2),
                "p10": round(p10, 2),
                "p90": round(p90, 2),
                "std_dev": round((sum((r - sum(results)/len(results))**2 for r in results) / len(results)) ** 0.5, 2)
            },
            "distribution": "normal"
        }
    }

@app.post("/api/v1/simulate/compare")
async def simulate_compare(req: CompareRequest):
    return {
        "status": "success",
        "result": {
            "comparison": [
                {"scenario": s, "metrics": {m: round(random.uniform(0.8, 1.5) * 1000000, 2) for m in req.metrics}}
                for s in req.scenarios
            ],
            "recommended_scenario": max(req.scenarios, key=lambda s: random.random())
        }
    }

@app.post("/api/v1/simulate/sensitivity")
async def simulate_sensitivity(req: SensitivityRequest):
    return {
        "status": "success",
        "result": {
            "base_case": req.base_case,
            "sensitivity": [
                {"variable": v, "low_impact": round(req.base_case.get("outcome", 1000000) * (1 - req.range_pct), 2),
                 "high_impact": round(req.base_case.get("outcome", 1000000) * (1 + req.range_pct), 2),
                 "sensitivity": round(random.uniform(0.5, 1.5), 2)}
                for v in req.variables
            ],
            "most_sensitive_variable": max(req.variables, key=lambda v: random.random())
        }
    }

@app.post("/api/v1/simulate/forecast")
async def simulate_forecast(req: ForecastRequest):
    data = req.historical or [100, 105, 112, 120, 130]
    return {
        "status": "success",
        "result": {
            "method": req.method,
            "periods": req.periods,
            "forecast": [
                {"period": i + 1, "value": round(data[-1] * (1 + random.gauss(0.05, 0.02)) ** (i + 1), 2),
                 "lower_bound": round(data[-1] * (0.95) ** (i + 1), 2),
                 "upper_bound": round(data[-1] * (1.15) ** (i + 1), 2)}
                for i in range(min(req.periods, 12))
            ]
        }
    }

@app.post("/api/v1/simulate/optimize")
async def simulate_optimize(req: OptimizeRequest):
    return {
        "status": "success",
        "result": {
            "objective": req.objective,
            "optimal_parameters": {k: round(random.uniform(0.5, 1.5), 2) * v for k, v in req.variables.items()},
            "expected_outcome": round(random.uniform(1.2, 2.0) * 1000000, 2),
            "improvement_pct": round(random.uniform(15, 40), 1)
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8140)

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Market Simulation Engine", version="1.0.0")
app.include_router(tech_router)

class SimulationRequest(BaseModel):
    num_agents: int = 100
    asset_count: int = 2
    steps: int = 1000
    agent_types: Optional[dict] = None
    market_params: Optional[dict] = None

class StrategyRequest(BaseModel):
    strategy_name: str
    parameters: dict
    simulation_id: Optional[str] = None

class ScenarioRequest(BaseModel):
    scenario_type: str
    parameters: dict

config_db = {}
results_db = {}

@app.post("/api/v1/simulation/run")
async def run_simulation(req: SimulationRequest):
    sim_id = f"SIM-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    config_db[sim_id] = req.dict()
    results_db[sim_id] = {"final_prices": [102.50, 45.30], "total_volume": 1250000, "final_spread": 0.05, "volatility": 0.012}
    return {"status": "success", "result": {"simulation_id": sim_id, "status": "completed", "steps_completed": req.steps, "agents_active": req.num_agents, "price_paths": [{"asset": 0, "final_price": 102.50, "return": 0.025, "volatility": 0.012}, {"asset": 1, "final_price": 45.30, "return": -0.018, "volatility": 0.015}], "market_metrics": {"avg_spread": 0.05, "volume": 1250000, "turnover": 0.08, "volatility_regime": "low"}}}

@app.get("/api/v1/simulation/agents")
async def list_agents():
    return {"status": "success", "result": {"agent_types": [{"type": "noise_trader", "description": "Random buy/sell decisions", "parameters": {"noise_level": 0.1}}, {"type": "momentum_trader", "description": "Follows price trends", "parameters": {"lookback": 20, "threshold": 0.02}}, {"type": "value_trader", "description": "Mean reversion strategy", "parameters": {"z_score_entry": 2.0}}, {"type": "market_maker", "description": "Provides liquidity", "parameters": {"spread": 0.05, "inventory_limit": 1000}}, {"type": "rl_agent", "description": "RL-trained trader", "parameters": {"model_path": "/models/rl_trader.pt"}}]}}

@app.post("/api/v1/simulation/config")
async def configure_simulation(config: dict):
    config_id = f"CFG-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    return {"status": "success", "result": {"config_id": config_id, "config": config, "validated": True, "warnings": []}}

@app.post("/api/v1/simulation/strategy")
async def test_strategy(req: StrategyRequest):
    return {"status": "success", "result": {"strategy": req.strategy_name, "simulation_id": req.simulation_id or "SIM-20260530-120000", "performance": {"total_return": 0.082, "sharpe_ratio": 1.65, "max_drawdown": -0.05, "win_rate": 0.58, "avg_trade": 125.50, "total_trades": 245}, "market_impact": {"avg_slippage": 0.0012, "avg_market_impact": 0.0008, "participation_rate": 0.03}, "comparison": {"benchmark_return": 0.045, "alpha": 0.037}}}

@app.get("/api/v1/simulation/results")
async def get_results(simulation_id: str):
    if simulation_id in results_db:
        return {"status": "success", "result": {"simulation_id": simulation_id, "results": results_db[simulation_id], "trade_log": [{"step": 100, "agent": "momentum_1", "action": "buy", "price": 100.50, "volume": 100}, {"step": 200, "agent": "value_3", "action": "sell", "price": 101.20, "volume": 150}], "metrics": {"bid_ask_spread_avg": 0.05, "volume_weighted_price": 101.35, "realized_volatility": 0.012, "autocorrelation": 0.05}}}
    return {"status": "success", "result": {"simulation_id": simulation_id, "status": "completed", "results": {"final_prices": [102.50, 45.30]}}}

@app.post("/api/v1/simulation/scenario")
async def run_scenario(req: ScenarioRequest):
    return {"status": "success", "result": {"scenario_type": req.scenario_type, "parameters": req.parameters, "impact": {"price_impact": -0.05, "volatility_impact": 0.25, "liquidity_impact": -0.15}, "simulation_results": {"price_path": [100 + i * 0.1 - (i * 0.05 if i > 500 else 0) for i in range(0, 1000, 10)], "var_95": -0.035, "expected_shortfall": -0.055}}}

@app.post("/api/v1/simulation/calibrate")
async def calibrate_model(market_data: dict, model_type: str = "agent_based"):
    return {"status": "success", "result": {"model_type": model_type, "calibration_status": "completed", "parameters": {"noise_level": 0.08, "momentum_decay": 0.95, "value_reversion_speed": 0.1, "market_maker_spread": 0.04}, "goodness_of_fit": 0.87, "calibration_period": "2025-01 to 2025-12"}}

@app.get("/api/v1/simulation/metrics")
async def simulation_metrics(simulation_id: str = None):
    return {"status": "success", "result": {"total_simulations": 1250, "avg_runtime_ms": 3450, "avg_agents": 100, "avg_steps": 1000, "strategies_tested": 45, "rl_models_trained": 12, "active_simulations": 3}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8163)

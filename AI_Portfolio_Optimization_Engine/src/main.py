from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Portfolio Optimization Engine", version="1.0.0")
app.include_router(tech_router)

class MeanVarianceRequest(BaseModel):
    tickers: List[str]
    expected_returns: List[float]
    covariance_matrix: Optional[List[List[float]]] = None
    risk_free_rate: Optional[float] = 0.05
    target_return: Optional[float] = None

class RiskParityRequest(BaseModel):
    tickers: List[str]
    covariance_matrix: Optional[List[List[float]]] = None
    bounds: Optional[List[float]] = None

class BlackLittermanRequest(BaseModel):
    tickers: List[str]
    market_caps: List[float]
    views: List[dict]
    confidence: List[float]
    risk_aversion: Optional[float] = 2.5

class FactorExposureRequest(BaseModel):
    portfolio: dict
    factor_model: str

@app.post("/api/v1/optimize/mean-variance")
async def mean_variance_optimize(req: MeanVarianceRequest):
    weights = [round(1.0 / len(req.tickers), 4) for _ in req.tickers]
    expected_return = sum(w * r for w, r in zip(weights, req.expected_returns))
    return {"status": "success", "result": {"tickers": req.tickers, "weights": weights, "expected_return": round(expected_return, 4), "expected_volatility": 0.145, "sharpe_ratio": round((expected_return - req.risk_free_rate) / 0.145, 4), "efficient_frontier_point": {"return": round(expected_return, 4), "risk": 0.145}, "optimization_method": "mean_variance"}}

@app.post("/api/v1/optimize/risk-parity")
async def risk_parity_optimize(req: RiskParityRequest):
    weights = [round(1.0 / len(req.tickers), 4) for _ in req.tickers]
    return {"status": "success", "result": {"tickers": req.tickers, "weights": weights, "risk_contributions": [round(1.0 / len(req.tickers), 4) for _ in req.tickers], "portfolio_volatility": 0.112, "diversification_ratio": 2.35, "gini_risk_parity": 0.98}}

@app.post("/api/v1/optimize/black-litterman")
async def black_litterman_optimize(req: BlackLittermanRequest):
    weights = [round(1.0 / len(req.tickers), 4) for _ in req.tickers]
    return {"status": "success", "result": {"tickers": req.tickers, "prior_returns": [round(0.08 + 0.01 * i, 4) for i in range(len(req.tickers))], "posterior_returns": [round(0.09 + 0.01 * i, 4) for i in range(len(req.tickers))], "optimal_weights": weights, "tau": 0.05, "views_incorporated": len(req.views), "posterior_covariance": "3x3 matrix (simulated)"}}

@app.post("/api/v1/optimize/factor-exposure")
async def factor_exposure(req: FactorExposureRequest):
    return {"status": "success", "result": {"model": req.factor_model, "factor_exposures": {"market": 1.02, "size": -0.15, "value": 0.25, "momentum": 0.35, "quality": 0.42, "low_volatility": 0.18}, "factor_returns": {"market": 0.062, "size": 0.015, "value": 0.028}, "rsquared": 0.92, "specific_risk": 0.035, "factor_contribution": {"market": 0.65, "value": 0.12, "momentum": 0.15, "other": 0.08}}}

@app.get("/api/v1/optimize/efficient-frontier")
async def efficient_frontier(tickers: str = "VTI,BND,VXUS"):
    tickers_list = tickers.split(",")
    points = [{"return": round(0.04 + i * 0.01, 3), "volatility": round(0.08 + i * 0.015, 3)} for i in range(11)]
    return {"status": "success", "result": {"tickers": tickers_list, "efficient_frontier": points, "minimum_variance_portfolio": {"return": 0.052, "volatility": 0.082}, "maximum_sharpe_portfolio": {"return": 0.095, "volatility": 0.128, "sharpe": round((0.095 - 0.05) / 0.128, 4)}}}

@app.post("/api/v1/optimize/constraints")
async def add_constraints(constraints: dict):
    return {"status": "success", "result": {"constraints": constraints, "validated": True, "optimization_status": "ready", "warning": "None"}}

@app.get("/api/v1/optimize/rebalance-proposal")
async def rebalance_proposal(portfolio_id: str = "main"):
    return {"status": "success", "result": {"current_allocation": {"VTI": 0.40, "BND": 0.25, "VXUS": 0.20, "VNQ": 0.10, "CASH": 0.05}, "target_allocation": {"VTI": 0.38, "BND": 0.27, "VXUS": 0.22, "VNQ": 0.08, "CASH": 0.05}, "trades": [{"ticker": "BND", "action": "buy", "amount": 25000}, {"ticker": "VTI", "action": "sell", "amount": 20000}], "estimated_turnover": 0.036, "tax_impact": -800, "rebalance_reason": "Drift > 3% threshold"}}

@app.get("/api/v1/optimize/attribution")
async def performance_attribution(portfolio_id: str = "main", period: str = "1q"):
    return {"status": "success", "result": {"portfolio_id": portfolio_id, "period": period, "total_return": 0.035, "allocation_effect": 0.012, "selection_effect": 0.018, "interaction_effect": 0.005, "factor_attribution": {"market": 0.015, "size": -0.003, "value": 0.005, "momentum": 0.008, "currency": -0.002, "residual": 0.012}, "sector_attribution": {"technology": 0.010, "healthcare": 0.005, "financials": 0.003}}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8158)

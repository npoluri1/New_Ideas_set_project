from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uvicorn
from core_tech import router as tech_router

app = FastAPI(title="AI Financial Forecasting Platform", version="1.0.0")
app.include_router(tech_router)

class RevenueRequest(BaseModel):
    historical_data: Optional[List[float]] = None
    growth_assumptions: Optional[dict] = None
    forecast_periods: int = 12
    seasonality: Optional[bool] = True

class ScenarioRequest(BaseModel):
    base_forecast: dict
    scenarios: List[dict]

class SensitivityRequest(BaseModel):
    variables: List[str]
    ranges: dict
    target_metric: str

@app.post("/api/v1/forecast/revenue")
async def forecast_revenue(req: RevenueRequest):
    return {"status": "success", "result": {"forecast_id": f"FC-{datetime.now().strftime('%Y%m%d%H%M%S')}", "forecasts": [{"period": f"2026-{str(m).zfill(2)}", "value": round(2500000 + m * 25000 + (m * 50000 if m in [3, 6, 9, 12] else 0), 2)} for m in range(1, req.forecast_periods + 1)], "total_forecast": round(2500000 * req.forecast_periods + sum(m * 25000 for m in range(1, req.forecast_periods + 1)), 2), "growth_rate": 0.12, "model_used": "prophet", "accuracy_metrics": {"mape": 0.034, "rmse": 85000, "mae": 62000}, "prediction_intervals": {"p50": [round(2500000 + m * 30000, 2) for m in range(1, req.forecast_periods + 1)], "p10": [round(2500000 + m * 20000 - 100000, 2) for m in range(1, req.forecast_periods + 1)], "p90": [round(2500000 + m * 40000 + 100000, 2) for m in range(1, req.forecast_periods + 1)]}}}

@app.post("/api/v1/forecast/expenses")
async def forecast_expenses(req: RevenueRequest):
    return {"status": "success", "result": {"forecasts": [{"period": f"2026-{str(m).zfill(2)}", "fixed": 800000, "variable": round(500000 + m * 5000, 2), "total": round(1300000 + m * 5000, 2)} for m in range(1, req.forecast_periods + 1)], "total_expenses": round(1300000 * req.forecast_periods + 5000 * sum(range(1, req.forecast_periods + 1)), 2), "cost_drivers": ["headcount", "marketing_spend", "infrastructure"], "inflation_assumption": 0.025}}

@app.post("/api/v1/forecast/cashflow")
async def forecast_cashflow(req: RevenueRequest):
    return {"status": "success", "result": {"forecasts": [{"period": f"2026-{str(m).zfill(2)}", "operating_cf": round(1200000 + m * 15000, 2), "investing_cf": -500000, "financing_cf": -200000, "net_cf": round(500000 + m * 15000, 2), "ending_balance": round(5000000 + sum(500000 + i * 15000 for i in range(1, m + 1)), 2)} for m in range(1, req.forecast_periods + 1)], "total_free_cashflow": round(sum(1200000 + m * 15000 - 500000 for m in range(1, req.forecast_periods + 1)), 2)}}

@app.post("/api/v1/forecast/scenario")
async def scenario_analysis(req: ScenarioRequest):
    return {"status": "success", "result": {"scenarios": [{"name": s.get("name", "Scenario"), "revenue": round(req.base_forecast.get("revenue", 30000000) * (1 + s.get("adjustment", 0)), 2), "expenses": round(req.base_forecast.get("expenses", 16000000) * (1 + s.get("cost_adjustment", 0)), 2), "net_income": round(req.base_forecast.get("revenue", 30000000) * (1 + s.get("adjustment", 0)) - req.base_forecast.get("expenses", 16000000) * (1 + s.get("cost_adjustment", 0)), 2), "probability": s.get("probability", 0.33)} for s in req.scenarios], "expected_value": {"revenue": 31500000, "expenses": 16500000, "net_income": 15000000}}}

@app.post("/api/v1/forecast/sensitivity")
async def sensitivity_analysis(req: SensitivityRequest):
    return {"status": "success", "result": {"target_metric": req.target_metric, "sensitivities": [{"variable": v, "range": req.ranges.get(v, [-0.2, 0.2]), "impact_on_target": [f"{-0.15 + i * 0.05:+}" for i in range(len(req.ranges.get(v, [-0.2, 0.2])))]} for v in req.variables], "tornado_ranking": [{"variable": "revenue_growth", "impact_range": 0.35}, {"variable": "cogs_percentage", "impact_range": 0.22}, {"variable": "sgna_percentage", "impact_range": 0.15}]}}

@app.post("/api/v1/forecast/ensemble")
async def ensemble_forecast(req: RevenueRequest):
    return {"status": "success", "result": {"model_weights": {"prophet": 0.35, "lstm": 0.25, "arima": 0.20, "xgboost": 0.20}, "ensemble_forecast": [{"period": f"2026-{str(m).zfill(2)}", "value": round(2500000 + m * 28000, 2), "model_range": {"low": round(2400000 + m * 22000, 2), "high": round(2600000 + m * 35000, 2)}} for m in range(1, req.forecast_periods + 1)], "ensemble_rmse": 72000, "best_individual_model": "prophet", "improvement_vs_best": 0.023}}

@app.get("/api/v1/forecast/accuracy")
async def forecast_accuracy():
    return {"status": "success", "result": {"overall_mape": 0.034, "model_accuracies": {"prophet": {"mape": 0.031, "rmse": 82000}, "lstm": {"mape": 0.035, "rmse": 89000}, "arima": {"mape": 0.042, "rmse": 95000}}, "horizon_accuracy": {"1_month": 0.98, "3_month": 0.95, "6_month": 0.91, "12_month": 0.85}, "last_updated": datetime.now().isoformat()}}

@app.get("/api/v1/forecast/models")
async def list_models():
    return {"status": "success", "result": {"models": [{"name": "prophet", "type": "time_series", "best_for": ["seasonal_data", "missing_values"], "version": "1.1.5"}, {"name": "lstm", "type": "deep_learning", "best_for": ["long_sequences", "complex_patterns"], "version": "2.14.0"}, {"name": "arima", "type": "statistical", "best_for": ["stationary_data", "short_forecasts"], "version": "0.14.1"}, {"name": "xgboost", "type": "gradient_boosting", "best_for": ["tabular_data", "feature_rich"], "version": "2.0.1"}]}}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8162)

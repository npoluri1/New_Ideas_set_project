from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import uuid
import time
from core_tech import router as tech_router

app = FastAPI(title="AI Demand Forecasting Engine", version="1.0.0")
app.include_router(tech_router)

class DemandForecastRequest(BaseModel):
    product_id: Optional[str] = None
    category: Optional[str] = None
    horizon_weeks: Optional[int] = 12
    granularity: Optional[str] = "weekly"
    include_external: Optional[bool] = True

class BatchForecastRequest(BaseModel):
    product_ids: List[str]
    horizon_weeks: Optional[int] = 12

class PromotionForecastRequest(BaseModel):
    product_id: str
    promotion_type: str
    discount_pct: float
    duration_days: int
    base_price_usd: float

class NewProductRequest(BaseModel):
    product_name: str
    category: str
    attributes: dict
    similar_products: Optional[List[str]] = None

models = {}
forecasts = {}

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "ai-demand-forecasting"}

@app.post("/api/v1/forecast/demand")
async def forecast_demand(req: DemandForecastRequest):
    forecast_id = str(uuid.uuid4())
    return {
        "status": "success",
        "forecast_id": forecast_id,
        "product_id": req.product_id or req.category,
        "forecast": [
            {"week": 1, "value": 1250, "ci_lower": 1100, "ci_upper": 1400},
            {"week": 2, "value": 1320, "ci_lower": 1150, "ci_upper": 1490},
            {"week": 3, "value": 1180, "ci_lower": 1020, "ci_upper": 1340}
        ],
        "total_forecast_quantity": 14500,
        "model_used": "ensemble_lstm_prophet",
        "accuracy_metrics": {"mape": 8.5, "mae": 95, "rmse": 125}
    }

@app.post("/api/v1/forecast/batch")
async def batch_forecast(req: BatchForecastRequest):
    batch_id = str(uuid.uuid4())
    return {
        "status": "success",
        "batch_id": batch_id,
        "products_forecasted": len(req.product_ids),
        "forecasts": [
            {"product_id": req.product_ids[0], "total_quantity": 14500, "confidence": "high"},
            {"product_id": req.product_ids[1], "total_quantity": 8500, "confidence": "medium"}
        ],
        "processing_time_seconds": 12.5
    }

@app.get("/api/v1/forecast/accuracy/{model_id}")
async def get_accuracy(model_id: str):
    return {
        "status": "success",
        "model_id": model_id,
        "accuracy_summary": {
            "mape": 8.5,
            "mae": 95,
            "rmse": 125,
            "r2": 0.92,
            "bias": -0.02
        },
        "by_horizon": [
            {"weeks_ahead": 4, "mape": 6.2},
            {"weeks_ahead": 8, "mape": 8.8},
            {"weeks_ahead": 12, "mape": 11.5}
        ],
        "accuracy_trend": "improving"
    }

@app.post("/api/v1/forecast/promotion")
async def forecast_promotion(req: PromotionForecastRequest):
    return {
        "status": "success",
        "product_id": req.product_id,
        "baseline_weekly_demand": 1250,
        "promotion_uplift_pct": 45.0,
        "promotion_forecast": 1812,
        "cannibalization_effect_pct": -5.2,
        "net_incremental_units": 432,
        "promotion_elasticity": -2.2
    }

@app.post("/api/v1/forecast/new-product")
async def forecast_new_product(req: NewProductRequest):
    forecast_id = str(uuid.uuid4())
    return {
        "status": "success",
        "forecast_id": forecast_id,
        "product_name": req.product_name,
        "method": "analogy_based",
        "similar_products_used": 3,
        "forecast": [
            {"month": 1, "value": 500, "ci_lower": 350, "ci_upper": 650},
            {"month": 2, "value": 750, "ci_lower": 550, "ci_upper": 950},
            {"month": 3, "value": 1000, "ci_lower": 750, "ci_upper": 1250}
        ],
        "ramp_up_factor": 1.5,
        "confidence": "medium"
    }

@app.get("/api/v1/forecast/seasonality")
async def get_seasonality():
    return {
        "status": "success",
        "seasonality_patterns": [
            {"pattern": "weekly_peak_saturday", "strength": 0.85},
            {"pattern": "monthly_peak_end_of_month", "strength": 0.65},
            {"pattern": "quarterly_q4_peak", "strength": 0.92}
        ],
        "holiday_effects": [
            {"holiday": "christmas", "uplift_pct": 85.0, "window_days": 21},
            {"holiday": "black_friday", "uplift_pct": 120.0, "window_days": 7}
        ]
    }

@app.post("/api/v1/forecast/model/train")
async def train_model(req: DemandForecastRequest):
    job_id = str(uuid.uuid4())
    return {
        "status": "success",
        "job_id": job_id,
        "model_type": "ensemble",
        "training_samples": 500000,
        "features": 45,
        "estimated_minutes": 60,
        "expected_improvement": {"mape": -1.2, "mae": -15}
    }

@app.get("/api/v1/forecast/dashboard")
async def get_dashboard():
    return {
        "status": "success",
        "overall_mape": 8.5,
        "forecast_coverage_pct": 95.0,
        "models_active": 5,
        "last_trained": "2026-05-29T02:00:00Z",
        "total_forecasts_today": 12500,
        "by_category": [
            {"category": "electronics", "mape": 7.2, "status": "good"},
            {"category": "clothing", "mape": 10.5, "status": "acceptable"},
            {"category": "food", "mape": 5.8, "status": "excellent"}
        ]
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8229)

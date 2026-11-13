from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uvicorn, uuid, datetime
from core_tech import router as tech_router

app = FastAPI(title="AI Energy Trading Platform", version="1.0.0")
app.include_router(tech_router)

class ForecastRequest(BaseModel):
    market: str
    product: str
    horizon_hours: int = 24
    include_volatility: Optional[bool] = True

class StrategyRequest(BaseModel):
    name: str
    market: str
    parameters: dict
    risk_tolerance: str = "medium"

class TradeRequest(BaseModel):
    strategy_id: str
    product: str
    side: str
    quantity_mwh: float
    order_type: str = "limit"
    price_limit: Optional[float] = None

class TradeRecRequest(BaseModel):
    certificate_type: str
    quantity: int
    vintage_year: int

@app.post("/api/v1/trading/forecast")
async def price_forecast(req: ForecastRequest):
    return {
        "status": "success",
        "result": {
            "market": req.market,
            "product": req.product,
            "forecast": [
                {"timestamp": "2026-05-31T00:00:00", "price_per_mwh": 85.50, "confidence_lower": 78.20, "confidence_upper": 92.80},
                {"timestamp": "2026-05-31T06:00:00", "price_per_mwh": 72.30, "confidence_lower": 65.10, "confidence_upper": 79.50},
                {"timestamp": "2026-05-31T12:00:00", "price_per_mwh": 95.80, "confidence_lower": 88.40, "confidence_upper": 103.20}
            ],
            "volatility_index": 0.32,
            "recommendation": "Buy during off-peak hours (02:00-06:00)"
        }
    }

@app.post("/api/v1/trading/strategy")
async def create_strategy(req: StrategyRequest):
    return {
        "status": "success",
        "result": {
            "strategy_id": str(uuid.uuid4()),
            "name": req.name,
            "market": req.market,
            "backtest_results": {
                "sharpe_ratio": 1.85,
                "max_drawdown": -12.5,
                "annual_return": 18.2,
                "win_rate": 62.5,
                "total_trades": 1250
            },
            "risk_rating": req.risk_tolerance,
            "status": "active"
        }
    }

@app.post("/api/v1/trading/execute")
async def execute_trade(req: TradeRequest):
    return {
        "status": "success",
        "result": {
            "trade_id": f"TRD-{uuid.uuid4().hex[:12].upper()}",
            "executed": True,
            "product": req.product,
            "side": req.side,
            "quantity_mwh": req.quantity_mwh,
            "price_per_mwh": 85.50,
            "total_value": req.quantity_mwh * 85.50,
            "fees": 125.0,
            "timestamp": str(datetime.datetime.now())
        }
    }

@app.get("/api/v1/trading/portfolio")
async def get_portfolio(strategy_id: Optional[str] = None):
    return {
        "status": "success",
        "result": {
            "total_value": 12500000.0,
            "cash_balance": 3200000.0,
            "positions": [
                {"product": "Base Load Futures Q3 2026", "quantity_mwh": 50000, "avg_price": 82.50, "pnl_unrealized": 125000.0},
                {"product": "Solar RECs 2025", "quantity": 15000, "avg_price": 45.00, "pnl_unrealized": 45000.0}
            ],
            "total_pnl": 320000.0,
            "daily_pnl": 12500.0
        }
    }

@app.get("/api/v1/trading/risk")
async def get_risk(strategy_id: Optional[str] = None):
    return {
        "status": "success",
        "result": {
            "var_95": 450000.0,
            "var_99": 680000.0,
            "exposure": 9300000.0,
            "margin_used": 1250000.0,
            "risk_metrics": {
                "sharpe": 1.85,
                "sortino": 2.12,
                "calmar": 1.45,
                "beta": 0.72
            },
            "concentration_risk": [
                {"sector": "Solar", "exposure": 35.2, "limit": 40.0},
                {"sector": "Wind", "exposure": 28.5, "limit": 40.0}
            ]
        }
    }

@app.post("/api/v1/trading/rec")
async def trade_recs(req: TradeRecRequest):
    return {
        "status": "success",
        "result": {
            "trade_id": str(uuid.uuid4()),
            "certificate_type": req.certificate_type,
            "quantity": req.quantity,
            "vintage_year": req.vintage_year,
            "price_per_unit": 48.50,
            "total_cost": req.quantity * 48.50,
            "retirement_benefit_tco2e": req.quantity * 1.0
        }
    }

@app.get("/api/v1/trading/history")
async def get_trading_history(strategy_id: Optional[str] = None, limit: int = 50):
    return {
        "status": "success",
        "result": {
            "trades": [
                {"id": "TRD-001", "product": "Base Load", "side": "buy", "quantity": 5000, "price": 82.50, "pnl": 0, "timestamp": "2026-05-30T10:30:00"},
                {"id": "TRD-002", "product": "Peak Load", "side": "sell", "quantity": 2000, "price": 95.00, "pnl": 12500, "timestamp": "2026-05-30T11:00:00"}
            ],
            "total": 1250,
            "limit": limit
        }
    }

@app.get("/api/v1/trading/market")
async def get_market_data(market: str, product: Optional[str] = None):
    return {
        "status": "success",
        "result": {
            "market": market,
            "products": [
                {"name": "Base Load Futures", "bid": 84.50, "ask": 85.00, "last": 84.75, "volume": 15000},
                {"name": "Peak Load Futures", "bid": 94.00, "ask": 94.80, "last": 94.50, "volume": 8000},
                {"name": "Solar REC", "bid": 47.00, "ask": 49.00, "last": 48.50, "volume": 500}
            ],
            "market_hours": "24/7",
            "last_updated": str(datetime.datetime.now())
        }
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8279)

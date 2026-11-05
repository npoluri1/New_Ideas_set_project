"""
Trading API Routes — All trading-related endpoints.
Market data, orders, portfolio, scanner, AI agents, alerts, options, risk, backtesting.
"""
# AUTO-DOCUMENTATION: logical comments: src/api/trading.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import asyncio
import math
import statistics
import uuid
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, List, Optional, TypeVar

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

T = TypeVar("T")

# Purpose: Run a blocking synchronous callable in a thread with a hard timeout.
# Important: Prevents slow external data providers (Yahoo/CoinGecko/AlphaVantage)
# from stalling the FastAPI event loop and making the dashboard unresponsive.
def _run_with_timeout(fn: Callable[[], T], timeout: float = 5.0, fallback: T | None = None) -> T:
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(fn)
        try:
            return future.result(timeout=timeout)
        except concurrent.futures.TimeoutError:
            return fallback if fallback is not None else []  # type: ignore[return-value]

# ── Trading engine imports ────────────────────────────────────────────────────
from src.trading.market_data import MarketDataEngine
from src.trading.order_management import (
    OrderManagementSystem,
    OrderSide,
    OrderType,
    TimeInForce,
)
from src.trading.portfolio_management import PortfolioManager
from src.trading.risk_management import RiskManager
from src.trading.watchlist_alerts import AlertManager, AlertType
from src.trading.news_sentiment import NewsEngine
from src.trading.options_pricing import OptionsEngine
from src.trading.ai_agents import AIPortfolioManager, create_default_portfolio_manager

try:
    from src.trading.technical_analysis import TechnicalAnalyzer
except ImportError:
    TechnicalAnalyzer = None  # type: ignore[misc,assignment]

try:
    from src.trading.market_scanner import MarketScanner
except ImportError:
    MarketScanner = None  # type: ignore[misc,assignment]

try:
    from src.trading.algorithmic_trading import Backtester, StrategyExecutor
except ImportError:
    Backtester = None  # type: ignore[misc,assignment]
    StrategyExecutor = None  # type: ignore[misc,assignment]

# ── Module-level engine instances ─────────────────────────────────────────────
market_engine = MarketDataEngine()
oms = OrderManagementSystem()
portfolio = PortfolioManager(initial_cash=1_000_000)
analyzer = TechnicalAnalyzer() if TechnicalAnalyzer is not None else None
risk_mgr = RiskManager()
scanner = MarketScanner(market_engine) if MarketScanner is not None else None
alert_mgr = AlertManager()
news_engine = NewsEngine()
options_engine = OptionsEngine()
backtester = Backtester() if Backtester is not None else None
strategy_executor = StrategyExecutor() if StrategyExecutor is not None else None
# NOTE: build via the factory so all 8 trading agents are registered — a bare
# AIPortfolioManager() leaves agents empty and every AI panel returns UNKNOWN/0.
ai_manager = create_default_portfolio_manager()

_news_seeded = False


# Purpose: Define the function `_ensure_news` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _ensure_news():
    global _news_seeded
    if not _news_seeded:
        top_syms = market_engine.get_top_gainers(limit=20) + market_engine.get_top_losers(limit=20)
        news_data = {}
        for item in top_syms:
            s = item["symbol"]
            snap = market_engine.get_snapshot(s)
            if snap:
                news_data[s] = {
                    "price": snap.price,
                    "prev_price": snap.prev_close,
                    "volume": int(snap.volume),
                    "avg_volume": int(snap.avg_volume),
                    "sector": snap.sector,
                }
        if news_data:
            news_engine.generate_news(news_data)
        _news_seeded = True


# ── Router ────────────────────────────────────────────────────────────────────
router = APIRouter(prefix="/trading", tags=["trading"])

# ── Pydantic request models ──────────────────────────────────────────────────


# Purpose: Define the class `PlaceOrderRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class PlaceOrderRequest(BaseModel):
    symbol: str
    side: str = "BUY"
    type: str = "MARKET"
    quantity: float = Field(gt=0)
    price: Optional[float] = None
    stop_price: Optional[float] = None
    trail_amount: Optional[float] = None
    trail_percent: Optional[float] = None
    time_in_force: str = "DAY"
    notes: str = ""


# Purpose: Define the class `ModifyOrderRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ModifyOrderRequest(BaseModel):
    quantity: Optional[float] = None
    price: Optional[float] = None
    stop_price: Optional[float] = None
    trail_amount: Optional[float] = None
    trail_percent: Optional[float] = None
    time_in_force: Optional[str] = None
    notes: Optional[str] = None


# Purpose: Define the class `BracketOrderRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class BracketOrderRequest(BaseModel):
    symbol: str
    side: str = "BUY"
    quantity: float = Field(gt=0)
    entry_price: Optional[float] = None
    take_profit_price: Optional[float] = None
    stop_loss_price: Optional[float] = None


# Purpose: Define the class `TrailingStopRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TrailingStopRequest(BaseModel):
    symbol: str
    side: str = "SELL"
    quantity: float = Field(gt=0)
    trail_amount: Optional[float] = None
    trail_percent: Optional[float] = None


# Purpose: Define the class `RebalanceRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RebalanceRequest(BaseModel):
    target_allocation: Dict[str, float]


# Purpose: Define the class `AlertCreateRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AlertCreateRequest(BaseModel):
    symbol: str
    alert_type: str = "price_above"
    condition_value: float = 0.0
    message: str = ""
    repeat: bool = False


# Purpose: Define the class `WatchlistCreateRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class WatchlistCreateRequest(BaseModel):
    name: str
    symbols: List[str] = []


# Purpose: Define the class `MarketScanRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MarketScanRequest(BaseModel):
    asset_type: Optional[str] = None
    sector: Optional[str] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    min_change_pct: Optional[float] = None
    max_change_pct: Optional[float] = None
    min_volume: Optional[float] = None
    min_market_cap: Optional[float] = None
    min_pe: Optional[float] = None
    max_pe: Optional[float] = None
    min_dividend_yield: Optional[float] = None


# Purpose: Define the class `StressTestRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class StressTestRequest(BaseModel):
    scenarios: List[Dict[str, Any]] = []


# Purpose: Define the class `OrderCheckRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class OrderCheckRequest(BaseModel):
    symbol: str
    side: str = "BUY"
    quantity: float = Field(gt=0)
    price: Optional[float] = None


# Purpose: Define the class `BacktestRunRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class BacktestRunRequest(BaseModel):
    strategy: str = "trend"
    symbol: str = "AAPL"
    timeframe: str = "1d"
    periods: int = 252
    initial_capital: float = 100000.0
    risk_per_trade: float = 0.02


# ══════════════════════════════════════════════════════════════════════════════
#  MARKET DATA ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════


# Purpose: Define the async function `list_symbols` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/market/symbols")
async def list_symbols(
    asset_type: Optional[str] = Query(None, description="Filter by asset type"),
    sector: Optional[str] = Query(None, description="Filter by sector"),
):
    """List all available symbols with metadata."""
    try:
        if asset_type == "stock":
            assets = market_engine.generate_market_data()
        elif asset_type == "crypto":
            assets = market_engine.generate_crypto_data()
        elif asset_type == "forex":
            assets = market_engine.generate_forex_data()
        elif asset_type == "commodity":
            assets = market_engine.generate_commodity_data()
        elif asset_type == "index":
            assets = market_engine.generate_index_data()
        else:
            assets = market_engine._assets

        symbols = []
        for sym, a in assets.items():
            if sector and a.sector != sector:
                continue
            symbols.append(a.to_dict())

        return {
            "count": len(symbols),
            "symbols": symbols,
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `market_snapshot` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/market/snapshot/{symbol}")
async def market_snapshot(symbol: str):
    """Get a real-time snapshot for a symbol."""
    try:
        snap = market_engine.get_snapshot(symbol.upper())
        if snap is None:
            raise HTTPException(status_code=404, detail=f"Symbol {symbol} not found")
        return snap.to_dict()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `market_historical` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/market/historical/{symbol}")
async def market_historical(
    symbol: str,
    timeframe: str = Query("1d", description="1m,5m,15m,30m,1h,4h,1d,1W,1M"),
    limit: int = Query(100, ge=1, le=2000),
):
    """Get historical OHLCV data for a symbol."""
    try:
        candles = market_engine.get_historical(symbol.upper(), timeframe, limit)
        if not candles:
            raise HTTPException(status_code=404, detail=f"No data for {symbol}")
        return {
            "symbol": symbol.upper(),
            "timeframe": timeframe,
            "count": len(candles),
            "candles": [c.to_dict() for c in candles],
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `market_orderbook` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/market/orderbook/{symbol}")
async def market_orderbook(
    symbol: str,
    depth: int = Query(10, ge=1, le=50),
):
    """Get L2 order book for a symbol."""
    try:
        ob = market_engine.get_order_book(symbol.upper(), depth)
        if ob is None:
            raise HTTPException(status_code=404, detail=f"No order book for {symbol}")
        return ob.to_dict()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `top_gainers` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/market/top-gainers")
async def top_gainers(limit: int = Query(10, ge=1, le=100)):
    """Get top gaining symbols."""
    try:
        gainers = _run_with_timeout(lambda: market_engine.get_top_gainers(limit), timeout=5.0, fallback=[])
        return {"count": len(gainers), "gainers": gainers}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `top_losers` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/market/top-losers")
async def top_losers(limit: int = Query(10, ge=1, le=100)):
    """Get top losing symbols."""
    try:
        losers = market_engine.get_top_losers(limit)
        return {"count": len(losers), "losers": losers}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `most_active` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/market/most-active")
async def most_active(limit: int = Query(10, ge=1, le=100)):
    """Get most actively traded symbols."""
    try:
        active = market_engine.get_most_active(limit)
        return {"count": len(active), "most_active": active}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `sector_performance` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/market/sectors")
async def sector_performance():
    """Get sector performance overview."""
    try:
        sectors = market_engine.get_sector_performance()
        return {"count": len(sectors), "sectors": sectors}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `market_heatmap` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/market/heatmap")
async def market_heatmap():
    """Get market heatmap data."""
    try:
        heatmap = market_engine.get_market_heatmap()
        return {"sectors": heatmap}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `market_status` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/market/status")
async def market_status():
    """Get current market status."""
    try:
        return market_engine.get_market_status()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `fear_greed_index` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/market/fear-greed")
async def fear_greed_index():
    """Get Fear & Greed index."""
    try:
        return market_engine.get_fear_greed_index()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `vix_data` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/market/vix")
async def vix_data():
    """Get VIX volatility data."""
    try:
        return market_engine.get_vix()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `market_scan` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/market/scan")
async def market_scan(req: MarketScanRequest):
    """Run a market scanner with filters."""
    try:
        filters: Dict[str, Any] = {}
        if req.asset_type is not None:
            filters["asset_type"] = req.asset_type
        if req.sector is not None:
            filters["sector"] = req.sector
        if req.min_price is not None:
            filters["min_price"] = req.min_price
        if req.max_price is not None:
            filters["max_price"] = req.max_price
        if req.min_change_pct is not None:
            filters["min_change_pct"] = req.min_change_pct
        if req.max_change_pct is not None:
            filters["max_change_pct"] = req.max_change_pct
        if req.min_volume is not None:
            filters["min_volume"] = req.min_volume
        if req.min_market_cap is not None:
            filters["min_market_cap"] = req.min_market_cap
        if req.min_pe is not None:
            filters["min_pe"] = req.min_pe
        if req.max_pe is not None:
            filters["max_pe"] = req.max_pe
        if req.min_dividend_yield is not None:
            filters["min_dividend_yield"] = req.min_dividend_yield

        results = market_engine.scan_market(filters if filters else None)
        return {"count": len(results), "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `earnings_calendar` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/market/earnings-calendar")
async def earnings_calendar(days_ahead: int = Query(30, ge=1, le=365)):
    """Get upcoming earnings reports."""
    try:
        earnings = market_engine.get_earnings_calendar(days_ahead)
        return {"count": len(earnings), "earnings": earnings}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `economic_calendar` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/market/economic-calendar")
async def economic_calendar(days_ahead: int = Query(30, ge=1, le=365)):
    """Get upcoming economic events."""
    try:
        events = market_engine.get_economic_calendar(days_ahead)
        return {"count": len(events), "events": events}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `correlation_matrix` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/market/correlation")
async def correlation_matrix(
    symbols: str = Query(
        "AAPL,MSFT,GOOGL,AMZN,NVDA", description="Comma-separated symbols"
    ),
):
    """Get correlation matrix for a set of symbols."""
    try:
        symbol_list = [s.strip().upper() for s in symbols.split(",") if s.strip()]
        matrix = market_engine.get_correlation_matrix(symbol_list)
        return matrix
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ══════════════════════════════════════════════════════════════════════════════
#  ORDER MANAGEMENT ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════


# Purpose: Define the async function `place_order` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/orders")
async def place_order(req: PlaceOrderRequest):
    """Place a new order."""
    try:
        snap = market_engine.get_snapshot(req.symbol.upper())
        if snap:
            oms.set_market_price(req.symbol.upper(), snap.price)
            oms.set_avg_volume(req.symbol.upper(), snap.avg_volume)

        order = oms.place_order(
            symbol=req.symbol.upper(),
            side=OrderSide(req.side.upper()),
            order_type=OrderType(req.type.upper()),
            quantity=req.quantity,
            price=req.price,
            stop_price=req.stop_price,
            trail_amount=req.trail_amount,
            trail_percent=req.trail_percent,
            time_in_force=TimeInForce(req.time_in_force.upper()),
            notes=req.notes,
        )
        return order.model_dump(mode="json")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `modify_order` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.put("/orders/{order_id}")
async def modify_order(order_id: str, req: ModifyOrderRequest):
    """Modify an existing open order."""
    try:
        changes: Dict[str, Any] = {}
        if req.quantity is not None:
            changes["quantity"] = req.quantity
        if req.price is not None:
            changes["price"] = req.price
        if req.stop_price is not None:
            changes["stop_price"] = req.stop_price
        if req.trail_amount is not None:
            changes["trail_amount"] = req.trail_amount
        if req.trail_percent is not None:
            changes["trail_percent"] = req.trail_percent
        if req.time_in_force is not None:
            changes["time_in_force"] = TimeInForce(req.time_in_force.upper())
        if req.notes is not None:
            changes["notes"] = req.notes

        if not changes:
            raise HTTPException(status_code=400, detail="No fields to modify")

        order = oms.modify_order(order_id, changes)
        return order.model_dump(mode="json")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `cancel_order` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.delete("/orders/{order_id}")
async def cancel_order(order_id: str):
    """Cancel an open order."""
    try:
        order = oms.cancel_order(order_id)
        return {"status": "cancelled", "order": order.model_dump(mode="json")}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `list_orders` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/orders")
async def list_orders(
    symbol: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    side: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
):
    """List orders with optional filters."""
    try:
        from src.trading.order_management import OrderStatus, OrderSide as SideFilter

        status_filter = OrderStatus(status.upper()) if status else None
        side_filter = SideFilter(side.upper()) if side else None

        orders = oms.get_orders(
            symbol=symbol.upper() if symbol else None,
            status=status_filter,
            side=side_filter,
            limit=limit,
        )
        return {
            "count": len(orders),
            "orders": [o.model_dump(mode="json") for o in orders],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `open_orders` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/orders/open")
async def open_orders(symbol: Optional[str] = Query(None)):
    """Get all open orders."""
    try:
        orders = oms.get_open_orders(symbol=symbol.upper() if symbol else None)
        return {
            "count": len(orders),
            "orders": [o.model_dump(mode="json") for o in orders],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `order_history` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/orders/history")
async def order_history(
    order_id: Optional[str] = Query(None, description="Specific order ID history"),
    limit: int = Query(100, ge=1, le=500),
):
    """Get order history."""
    try:
        if order_id:
            history = oms.get_order_history(order_id)
            return {
                "order_id": order_id,
                "count": len(history),
                "history": [o.model_dump(mode="json") for o in history],
            }
        stats = oms.get_statistics()
        return {"statistics": stats}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `fill_history` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/orders/fills")
async def fill_history(
    order_id: Optional[str] = Query(None),
    symbol: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
):
    """Get fill history."""
    try:
        fills = oms.get_fills(
            order_id=order_id,
            symbol=symbol.upper() if symbol else None,
            limit=limit,
        )
        return {
            "count": len(fills),
            "fills": [f.model_dump(mode="json") for f in fills],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `place_bracket_order` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/orders/bracket")
async def place_bracket_order(req: BracketOrderRequest):
    """Place a bracket order (entry + take-profit + stop-loss)."""
    try:
        snap = market_engine.get_snapshot(req.symbol.upper())
        if snap:
            oms.set_market_price(req.symbol.upper(), snap.price)
            oms.set_avg_volume(req.symbol.upper(), snap.avg_volume)

        result = oms.place_bracket_order(
            symbol=req.symbol.upper(),
            side=OrderSide(req.side.upper()),
            quantity=req.quantity,
            entry_price=req.entry_price,
            take_profit_price=req.take_profit_price,
            stop_loss_price=req.stop_loss_price,
        )
        response: Dict[str, Any] = {}
        for key, val in result.items():
            response[key] = val.model_dump(mode="json") if val is not None else None
        return {"status": "placed", "bracket": response}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `place_trailing_stop` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/orders/trailing-stop")
async def place_trailing_stop(req: TrailingStopRequest):
    """Place a trailing stop order."""
    try:
        snap = market_engine.get_snapshot(req.symbol.upper())
        if snap:
            oms.set_market_price(req.symbol.upper(), snap.price)
            oms.set_avg_volume(req.symbol.upper(), snap.avg_volume)

        order = oms.place_trailing_stop(
            symbol=req.symbol.upper(),
            side=OrderSide(req.side.upper()),
            quantity=req.quantity,
            trail_amount=req.trail_amount,
            trail_percent=req.trail_percent,
        )
        return {"status": "placed", "order": order.model_dump(mode="json")}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `cancel_all_orders` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.delete("/orders/all")
async def cancel_all_orders(symbol: Optional[str] = Query(None)):
    """Cancel all open orders, optionally filtered by symbol."""
    try:
        cancelled = oms.cancel_all_orders(symbol=symbol.upper() if symbol else None)
        return {
            "status": "cancelled",
            "count": len(cancelled),
            "orders": [o.model_dump(mode="json") for o in cancelled],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ══════════════════════════════════════════════════════════════════════════════
#  PORTFOLIO ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════


# Purpose: Define the async function `portfolio_summary` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/portfolio")
async def portfolio_summary():
    """Get portfolio summary."""
    try:
        report = portfolio.generate_report()
        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `portfolio_positions` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/portfolio/positions")
async def portfolio_positions():
    """Get all portfolio positions."""
    try:
        positions = portfolio.get_all_positions()
        return {
            "count": len(positions),
            "positions": [
                {
                    "symbol": p.symbol,
                    "quantity": p.quantity,
                    "avg_entry": p.avg_entry,
                    "current_price": p.current_price,
                    "market_value": round(p.market_value, 2),
                    "unrealized_pnl": round(p.unrealized_pnl, 2),
                    "weight": round(p.weight, 4),
                    "sector": p.sector,
                    "asset_class": p.asset_class,
                }
                for p in positions
            ],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `portfolio_pnl` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/portfolio/pnl")
async def portfolio_pnl():
    """Get P&L summary."""
    try:
        pnl = portfolio.get_pnl_summary()
        return pnl
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `portfolio_allocation` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/portfolio/allocation")
async def portfolio_allocation():
    """Get allocation breakdown."""
    try:
        alloc = portfolio.get_allocation()
        return alloc
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `equity_curve` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/portfolio/equity-curve")
async def equity_curve():
    """Get equity curve data."""
    try:
        curve = portfolio.get_equity_curve()
        return {"count": len(curve), "curve": curve}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `portfolio_performance` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/portfolio/performance")
async def portfolio_performance(lookback_days: int = Query(365, ge=1, le=3650)):
    """Get performance metrics."""
    try:
        perf = portfolio.get_performance_metrics(lookback_days)
        return {
            "total_return": perf.total_return,
            "annual_return": perf.annual_return,
            "sharpe": perf.sharpe,
            "sortino": perf.sortino,
            "max_drawdown": perf.max_drawdown,
            "win_rate": perf.win_rate,
            "profit_factor": perf.profit_factor,
            "avg_trade_pnl": perf.avg_trade_pnl,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `portfolio_rebalance` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/portfolio/rebalance")
async def portfolio_rebalance(req: RebalanceRequest):
    """Calculate rebalancing trades for target allocation."""
    try:
        trades = portfolio.calculate_rebalancing(req.target_allocation)
        return {"trade_count": len(trades), "trades": trades}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ══════════════════════════════════════════════════════════════════════════════
#  TECHNICAL ANALYSIS ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════


# Purpose: Define the function `_compute_basic_indicators` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _compute_basic_indicators(symbol: str) -> Dict[str, Any]:
    """Compute basic indicators from historical data when TechnicalAnalyzer is unavailable."""
    candles = market_engine.get_historical(symbol.upper(), "1d", 200)
    if not candles:
        return {"error": f"No data for {symbol}"}

    closes = [c.close for c in candles]
    highs = [c.high for c in candles]
    lows = [c.low for c in candles]
    volumes = [c.volume for c in candles]

    def sma(vals: List[float], period: int) -> Optional[float]:
        if len(vals) < period:
            return None
        return round(sum(vals[-period:]) / period, 4)

    def ema_calc(vals: List[float], period: int) -> float:
        if not vals:
            return 0.0
        k = 2.0 / (period + 1)
        e = vals[0]
        for v in vals[1:]:
            e = v * k + e * (1 - k)
        return round(e, 4)

    def rsi_calc(vals: List[float], period: int = 14) -> float:
        if len(vals) < period + 1:
            return 50.0
        deltas = [vals[i] - vals[i - 1] for i in range(1, len(vals))]
        gains = [d if d > 0 else 0.0 for d in deltas]
        losses = [-d if d < 0 else 0.0 for d in deltas]
        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period
        if avg_loss == 0:
            return 100.0
        rs = avg_gain / avg_loss
        return round(100.0 - (100.0 / (1.0 + rs)), 2)

    price = closes[-1]
    sma20 = sma(closes, 20)
    sma50 = sma(closes, 50)
    sma200 = sma(closes, 200)
    ema12 = ema_calc(closes, 12)
    ema26 = ema_calc(closes, 26)
    rsi = rsi_calc(closes)

    macd_line = round(ema12 - ema26, 4)
    macd_signal = ema_calc(
        [round(ema_calc(closes[:i + 1], 12) - ema_calc(closes[:i + 1], 26), 4) for i in range(len(closes))],
        9,
    )
    macd_hist = round(macd_line - macd_signal, 4)

    if len(closes) >= 20:
        bb_mean = sma20 if sma20 else price
        bb_std = statistics.stdev(closes[-20:])
        bb_upper = round(bb_mean + 2 * bb_std, 4)
        bb_lower = round(bb_mean - 2 * bb_std, 4)
    else:
        bb_upper = price * 1.02
        bb_lower = price * 0.98
        bb_mean = price

    atr_val = 0.0
    if len(closes) >= 15:
        tr_list = []
        for i in range(1, len(closes)):
            h, l, pc = highs[i], lows[i], closes[i - 1]
            tr_list.append(max(h - l, abs(h - pc), abs(l - pc)))
        atr_val = round(sum(tr_list[-14:]) / 14, 4)

    return {
        "symbol": symbol.upper(),
        "price": price,
        "sma_20": sma20,
        "sma_50": sma50,
        "sma_200": sma200,
        "ema_12": ema12,
        "ema_26": ema26,
        "rsi_14": rsi,
        "macd": macd_line,
        "macd_signal": macd_signal,
        "macd_histogram": macd_hist,
        "bollinger_upper": bb_upper,
        "bollinger_middle": round(bb_mean, 4),
        "bollinger_lower": bb_lower,
        "atr_14": atr_val,
        "adx": round(min(abs(macd_hist) / max(price, 1) * 500, 100), 2),
        "stochastic_k": round(max(0, min(100, 50 + (price - bb_lower) / max(bb_upper - bb_lower, 0.01) * 50)), 2),
        "data_points": len(closes),
    }


# Purpose: Define the async function `all_indicators` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/analysis/{symbol}/indicators")
async def all_indicators(symbol: str):
    """Get all technical indicators for a symbol."""
    try:
        if analyzer is not None:
            indicators = analyzer.calculate_all_indicators(symbol.upper())
            return indicators
        return _compute_basic_indicators(symbol)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `trading_signals` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/analysis/{symbol}/signals")
async def trading_signals(symbol: str):
    """Get trading signals for a symbol."""
    try:
        indicators = _compute_basic_indicators(symbol)
        if "error" in indicators:
            return indicators

        signals: List[Dict[str, Any]] = []
        price = indicators.get("price", 0)
        rsi = indicators.get("rsi_14", 50)
        macd_hist = indicators.get("macd_histogram", 0)
        sma20 = indicators.get("sma_20")
        sma50 = indicators.get("sma_50")
        bb_upper = indicators.get("bollinger_upper", price * 1.02)
        bb_lower = indicators.get("bollinger_lower", price * 0.98)

        if rsi < 30:
            signals.append({
                "signal": "RSI_OVERSOLD",
                "direction": "bullish",
                "strength": round((30 - rsi) / 30, 2),
                "description": f"RSI at {rsi:.1f} — oversold territory",
            })
        elif rsi > 70:
            signals.append({
                "signal": "RSI_OVERBOUGHT",
                "direction": "bearish",
                "strength": round((rsi - 70) / 30, 2),
                "description": f"RSI at {rsi:.1f} — overbought territory",
            })

        if sma20 and sma50:
            if sma20 > sma50:
                signals.append({
                    "signal": "GOLDEN_CROSS",
                    "direction": "bullish",
                    "strength": 0.7,
                    "description": f"SMA20 ({sma20:.2f}) > SMA50 ({sma50:.2f})",
                })
            else:
                signals.append({
                    "signal": "DEATH_CROSS",
                    "direction": "bearish",
                    "strength": 0.7,
                    "description": f"SMA20 ({sma20:.2f}) < SMA50 ({sma50:.2f})",
                })

        if macd_hist > 0:
            signals.append({
                "signal": "MACD_BULLISH",
                "direction": "bullish",
                "strength": min(abs(macd_hist) / price * 100, 1.0) if price else 0.5,
                "description": f"MACD histogram positive ({macd_hist:.4f})",
            })
        else:
            signals.append({
                "signal": "MACD_BEARISH",
                "direction": "bearish",
                "strength": min(abs(macd_hist) / price * 100, 1.0) if price else 0.5,
                "description": f"MACD histogram negative ({macd_hist:.4f})",
            })

        if price <= bb_lower:
            signals.append({
                "signal": "BOLLINGER_LOWER_TOUCH",
                "direction": "bullish",
                "strength": 0.6,
                "description": f"Price ({price:.2f}) at lower Bollinger Band ({bb_lower:.2f})",
            })
        elif price >= bb_upper:
            signals.append({
                "signal": "BOLLINGER_UPPER_TOUCH",
                "direction": "bearish",
                "strength": 0.6,
                "description": f"Price ({price:.2f}) at upper Bollinger Band ({bb_upper:.2f})",
            })

        bullish = sum(1 for s in signals if s["direction"] == "bullish")
        bearish = sum(1 for s in signals if s["direction"] == "bearish")
        if bullish > bearish:
            overall = "BUY"
        elif bearish > bullish:
            overall = "SELL"
        else:
            overall = "HOLD"

        return {
            "symbol": symbol.upper(),
            "overall_signal": overall,
            "signal_count": len(signals),
            "bullish_signals": bullish,
            "bearish_signals": bearish,
            "signals": signals,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `support_resistance` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/analysis/{symbol}/support-resistance")
async def support_resistance(symbol: str):
    """Get support and resistance levels for a symbol."""
    try:
        candles = market_engine.get_historical(symbol.upper(), "1d", 100)
        if not candles:
            raise HTTPException(status_code=404, detail=f"No data for {symbol}")

        closes = [c.close for c in candles]
        highs = [c.high for c in candles]
        lows = [c.low for c in candles]
        price = closes[-1]

        pivot = (highs[-1] + lows[-1] + closes[-1]) / 3
        s1 = 2 * pivot - highs[-1]
        s2 = pivot - (highs[-1] - lows[-1])
        s3 = lows[-1] - 2 * (highs[-1] - pivot)
        r1 = 2 * pivot - lows[-1]
        r2 = pivot + (highs[-1] - lows[-1])
        r3 = highs[-1] + 2 * (pivot - lows[-1])

        recent_high = max(highs[-20:])
        recent_low = min(lows[-20:])
        mid_high = max(highs[-50:]) if len(highs) >= 50 else recent_high
        mid_low = min(lows[-50:]) if len(lows) >= 50 else recent_low

        support_levels = sorted(
            list({round(s, 2) for s in [s1, s2, s3, recent_low, mid_low] if s < price}),
            reverse=True,
        )
        resistance_levels = sorted(
            list({round(r, 2) for r in [r1, r2, r3, recent_high, mid_high] if r > price}),
        )

        return {
            "symbol": symbol.upper(),
            "current_price": price,
            "pivot_point": round(pivot, 2),
            "support_levels": support_levels[:5],
            "resistance_levels": resistance_levels[:5],
            "floor_trader_pivots": {
                "s1": round(s1, 2), "s2": round(s2, 2), "s3": round(s3, 2),
                "r1": round(r1, 2), "r2": round(r2, 2), "r3": round(r3, 2),
            },
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `candlestick_patterns` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/analysis/{symbol}/patterns")
async def candlestick_patterns(symbol: str):
    """Get candlestick pattern detection for a symbol."""
    try:
        candles = market_engine.get_historical(symbol.upper(), "1d", 50)
        if not candles or len(candles) < 3:
            raise HTTPException(status_code=404, detail=f"Insufficient data for {symbol}")

        patterns: List[Dict[str, Any]] = []
        c = candles

        for i in range(2, len(c)):
            o, h, l, cl = c[i].open, c[i].high, c[i].low, c[i].close
            po, ph, pl, pc = c[i - 1].open, c[i - 1].high, c[i - 1].low, c[i - 1].close
            body = abs(cl - o)
            range_hl = h - l if h != l else 0.001
            body_ratio = body / range_hl

            is_green = cl > o
            upper_shadow = h - max(o, cl)
            lower_shadow = min(o, cl) - l

            if body < range_hl * 0.1 and range_hl > 0:
                patterns.append({
                    "pattern": "Doji",
                    "date": c[i].timestamp,
                    "direction": "neutral",
                    "significance": 0.6,
                })
            elif lower_shadow > body * 2 and upper_shadow < body * 0.5 and i > 2:
                patterns.append({
                    "pattern": "Hammer",
                    "date": c[i].timestamp,
                    "direction": "bullish",
                    "significance": 0.7,
                })
            elif upper_shadow > body * 2 and lower_shadow < body * 0.5 and i > 2:
                patterns.append({
                    "pattern": "Shooting Star",
                    "date": c[i].timestamp,
                    "direction": "bearish",
                    "significance": 0.7,
                })
            elif body > range_hl * 0.7:
                direction = "bullish" if is_green else "bearish"
                if i >= 2:
                    prev_body = abs(pc - po)
                    if body > prev_body * 2:
                        patterns.append({
                            "pattern": "Bullish Engulfing" if is_green else "Bearish Engulfing",
                            "date": c[i].timestamp,
                            "direction": direction,
                            "significance": 0.8,
                        })
            if i >= 2:
                prev2_o, prev2_c = c[i - 2].open, c[i - 2].close
                prev2_green = prev2_c > prev2_o
                if not prev2_green and not (pc > po) and is_green:
                    if o < pc and cl > prev2_o:
                        patterns.append({
                            "pattern": "Morning Star",
                            "date": c[i].timestamp,
                            "direction": "bullish",
                            "significance": 0.9,
                        })
                if prev2_green and (pc > po) and not is_green:
                    if o > pc and cl < prev2_o:
                        patterns.append({
                            "pattern": "Evening Star",
                            "date": c[i].timestamp,
                            "direction": "bearish",
                            "significance": 0.9,
                        })

        recent = [p for p in patterns if p["date"] > (candles[-1].timestamp - 30 * 86400)]
        return {
            "symbol": symbol.upper(),
            "total_patterns": len(patterns),
            "recent_patterns": len(recent),
            "patterns": recent[-10:] if recent else patterns[-10:],
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ══════════════════════════════════════════════════════════════════════════════
#  AI AGENTS ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════


# Purpose: Define the function `_prepare_market_data_for_agent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _prepare_market_data_for_agent(symbol: str) -> Dict[str, Any]:
    """Build the market_data dict expected by AI agents."""
    # Normalize crypto ticker variants: the UI passes BTC-USD / ETH-USDT style
    # symbols while the market engine catalogs them as BTC / ETH.
    engine_symbol = symbol
    for suffix in ("-USD", "-USDT", "-USDC", "USD"):
        if symbol.upper().endswith(suffix) and len(symbol) > len(suffix) + 1:
            engine_symbol = symbol.upper()[: -len(suffix)]
            break
    snap = market_engine.get_snapshot(engine_symbol)
    if snap is None:
        snap = market_engine.get_snapshot(symbol)
    candles = market_engine.get_historical(engine_symbol, "1d", 200)
    closes = [c.close for c in candles] if candles else []
    highs = [c.high for c in candles] if candles else []
    lows = [c.low for c in candles] if candles else []
    volumes = [c.volume for c in candles] if candles else []

    price = snap.price if snap else (closes[-1] if closes else 100.0)
    prev = snap.prev_close if snap else price

    return {
        "symbol": symbol,
        "close": closes if closes else [price],
        "high": highs if highs else [price],
        "low": lows if lows else [price * 0.99],
        "volume": volumes if volumes else [1_000_000],
        "price": price,
        "prev_price": prev,
        "pe_ratio": snap.pe_ratio if snap else 20.0,
        "dividend_yield": snap.dividend_yield if snap else 0.02,
        "sector": snap.sector if snap else "Technology",
        "news_sentiment": 0.0,
        "fear_greed_index": market_engine._fear_greed,
        "vix": market_engine._vix_level,
        "put_call_ratio": 1.0,
    }


# Purpose: Define the async function `list_ai_agents` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/ai/agents")
async def list_ai_agents():
    """List all registered AI trading agents."""
    try:
        agents_info = []
        for name, agent in ai_manager.agents.items():
            perf = agent.performance
            agents_info.append({
                "name": name,
                "description": agent.description,
                "performance": {
                    "total_signals": perf.total_signals,
                    "winning_signals": perf.winning_signals,
                    "losing_signals": perf.losing_signals,
                    "win_rate": round(perf.win_rate, 4),
                    "total_pnl": round(perf.total_pnl, 2),
                    "sharpe": round(perf.sharpe, 4),
                    "max_drawdown": round(perf.max_drawdown, 4),
                },
                "weight": ai_manager.agent_weights.get(name, 1.0),
            })
        return {"count": len(agents_info), "agents": agents_info}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `ai_analyze_symbol` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/ai/analyze/{symbol}")
async def ai_analyze_symbol(symbol: str):
    """Run full AI analysis on a symbol using all agents."""
    try:
        data = _prepare_market_data_for_agent(symbol.upper())
        analysis = ai_manager.analyze_market(symbol.upper(), data)
        return analysis
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `ai_consensus` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/ai/consensus/{symbol}")
async def ai_consensus(symbol: str):
    """Get consensus trading signal from all AI agents for a symbol."""
    try:
        data = _prepare_market_data_for_agent(symbol.upper())
        signal = ai_manager.generate_consensus(symbol.upper(), data)
        return {
            "symbol": symbol.upper(),
            "action": signal.action.value,
            "confidence": signal.confidence,
            "reasoning": signal.reasoning,
            "strategy": signal.strategy,
            "stop_loss": signal.stop_loss,
            "take_profit": signal.take_profit,
            "position_size": signal.position_size,
            "urgency": signal.urgency,
            "timestamp": signal.timestamp.isoformat() if signal.timestamp else None,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `ai_portfolio_allocation` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/ai/allocate")
async def ai_portfolio_allocation(req: RebalanceRequest):
    """Get AI-driven portfolio allocation."""
    try:
        symbols = [s for s in req.target_allocation.keys() if s != "cash"]
        market_data = {
            "symbols": symbols,
            "fear_greed_index": market_engine._fear_greed,
            "vix": market_engine._vix_level,
            "put_call_ratio": 1.0,
            "news_sentiment": 0.0,
        }
        for sym in symbols:
            snap = market_engine.get_snapshot(sym)
            candles = market_engine.get_historical(sym, "1d", 200)
            market_data[sym] = {
                "close": [c.close for c in candles] if candles else [100],
                "high": [c.high for c in candles] if candles else [100],
                "low": [c.low for c in candles] if candles else [100],
                "volume": [c.volume for c in candles] if candles else [1_000_000],
                "price": snap.price if snap else 100,
            }

        allocations = ai_manager.allocate_portfolio(market_data)
        return {
            "allocations": allocations,
            "total_symbols": len(allocations),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `ai_rebalance` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/ai/rebalance")
async def ai_rebalance():
    """Get AI rebalancing recommendations."""
    try:
        positions = portfolio.get_all_positions()
        if not positions:
            return {"message": "No positions to rebalance", "trades": []}

        symbols = [p.symbol for p in positions]
        all_data: Dict[str, Any] = {"symbols": symbols}
        for sym in symbols:
            snap = market_engine.get_snapshot(sym)
            candles = market_engine.get_historical(sym, "1d", 200)
            all_data[sym] = {
                "close": [c.close for c in candles] if candles else [snap.price if snap else 100],
                "high": [c.high for c in candles] if candles else [snap.price if snap else 100],
                "low": [c.low for c in candles] if candles else [snap.price if snap else 100],
                "volume": [c.volume for c in candles] if candles else [1_000_000],
                "price": snap.price if snap else 100,
            }

        allocations = ai_manager.allocate_portfolio(all_data)
        trades = []
        for sym, target_pct in allocations.items():
            if target_pct <= 0:
                continue
            pos = next((p for p in positions if p.symbol == sym), None)
            if pos and pos.weight > 0:
                diff = target_pct - pos.weight
                if abs(diff) > 0.01:
                    snap = market_engine.get_snapshot(sym)
                    price = snap.price if snap else pos.current_price
                    trade_value = portfolio.get_portfolio_value() * diff
                    qty = abs(trade_value / price) if price > 0 else 0
                    trades.append({
                        "symbol": sym,
                        "action": "BUY" if diff > 0 else "SELL",
                        "quantity": round(qty, 2),
                        "estimated_price": round(price, 2),
                        "current_weight": round(pos.weight, 4),
                        "target_weight": round(target_pct, 4),
                    })
        return {"trade_count": len(trades), "trades": trades}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `ai_performance` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/ai/performance")
async def ai_performance():
    """Get performance metrics for all AI agents."""
    try:
        performances = []
        for name, agent in ai_manager.agents.items():
            perf = agent.performance
            performances.append({
                "agent": name,
                "total_signals": perf.total_signals,
                "winning_signals": perf.winning_signals,
                "losing_signals": perf.losing_signals,
                "win_rate": round(perf.win_rate, 4),
                "total_pnl": round(perf.total_pnl, 2),
                "avg_return": round(perf.avg_return, 4),
                "sharpe": round(perf.sharpe, 4),
                "max_drawdown": round(perf.max_drawdown, 4),
                "returns_count": len(perf.returns),
            })

        best = max(performances, key=lambda x: x["win_rate"]) if performances else None
        worst = min(performances, key=lambda x: x["win_rate"]) if performances else None

        return {
            "agent_count": len(performances),
            "agents": performances,
            "best_performer": best["agent"] if best else None,
            "worst_performer": worst["agent"] if worst else None,
            "signal_history_count": len(ai_manager.signal_history),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `ai_market_outlook` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/ai/outlook")
async def ai_market_outlook():
    """Get AI-driven market outlook across sectors."""
    try:
        fear_greed = market_engine.get_fear_greed_index()
        vix = market_engine.get_vix()
        sectors = market_engine.get_sector_performance()

        sector_outlook: Dict[str, Dict[str, Any]] = {}
        for sector_name, sector_data in sectors.items():
            perf = sector_data.get("performance_pct", 0)
            if perf > 1:
                bias = "bullish"
            elif perf < -1:
                bias = "bearish"
            else:
                bias = "neutral"
            sector_outlook[sector_name] = {
                "performance": sector_data.get("performance_pct", 0),
                "bias": bias,
                "top_stock": sector_data.get("top_stock", ""),
                "stock_count": sector_data.get("num_stocks", 0),
            }

        fg_val = fear_greed.get("value", 50)
        if fg_val < 25:
            market_mood = "extreme_fear"
        elif fg_val < 45:
            market_mood = "fear"
        elif fg_val > 75:
            market_mood = "extreme_greed"
        elif fg_val > 55:
            market_mood = "greed"
        else:
            market_mood = "neutral"

        bullish_sectors = sum(
            1 for s in sector_outlook.values() if s["bias"] == "bullish"
        )
        bearish_sectors = sum(
            1 for s in sector_outlook.values() if s["bias"] == "bearish"
        )

        if bullish_sectors > bearish_sectors:
            overall = "bullish"
        elif bearish_sectors > bullish_sectors:
            overall = "bearish"
        else:
            overall = "neutral"

        return {
            "overall_outlook": overall,
            "market_mood": market_mood,
            "fear_greed_index": fear_greed.get("value", 50),
            "fear_greed_label": fear_greed.get("label", "Neutral"),
            "vix": vix.get("vix", 0),
            "vix_regime": vix.get("regime", "Unknown"),
            "sector_outlook": sector_outlook,
            "bullish_sectors": bullish_sectors,
            "bearish_sectors": bearish_sectors,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `ai_sector_rotation` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/ai/sector-rotation")
async def ai_sector_rotation():
    """Get sector rotation signal."""
    try:
        sectors = market_engine.get_sector_performance()
        sector_list = []
        for name, data in sectors.items():
            sector_list.append({
                "sector": name,
                "performance_pct": data.get("performance_pct", 0),
                "market_cap": data.get("total_market_cap", 0),
                "num_stocks": data.get("num_stocks", 0),
                "avg_volume": data.get("avg_volume", 0),
            })

        sector_list.sort(key=lambda x: x["performance_pct"], reverse=True)
        for i, s in enumerate(sector_list):
            s["rank"] = i + 1
            perf = s["performance_pct"]
            if perf > 2:
                s["signal"] = "strong_overweight"
            elif perf > 0.5:
                s["signal"] = "overweight"
            elif perf > -0.5:
                s["signal"] = "neutral"
            elif perf > -2:
                s["signal"] = "underweight"
            else:
                s["signal"] = "strong_underweight"

        defensive_sectors = {"Utilities", "Consumer Staples", "Healthcare"}
        cyclical_sectors = {"Technology", "Consumer Discretionary", "Industrials", "Financials"}

        def_avg = sum(
            s["performance_pct"]
            for s in sector_list
            if s["sector"] in defensive_sectors
        ) / max(1, len([s for s in sector_list if s["sector"] in defensive_sectors]))

        cyc_avg = sum(
            s["performance_pct"]
            for s in sector_list
            if s["sector"] in cyclical_sectors
        ) / max(1, len([s for s in sector_list if s["sector"] in cyclical_sectors]))

        if cyc_avg > def_avg + 0.5:
            rotation_signal = "risk_on"
        elif def_avg > cyc_avg + 0.5:
            rotation_signal = "risk_off"
        else:
            rotation_signal = "mixed"

        return {
            "rotation_signal": rotation_signal,
            "cyclical_avg_performance": round(cyc_avg, 2),
            "defensive_avg_performance": round(def_avg, 2),
            "sectors": sector_list,
            "leader": sector_list[0]["sector"] if sector_list else None,
            "laggard": sector_list[-1]["sector"] if sector_list else None,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ══════════════════════════════════════════════════════════════════════════════
#  RISK MANAGEMENT ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════


# Purpose: Define the async function `portfolio_var` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/risk/var")
async def portfolio_var(
    confidence: float = Query(0.95, ge=0.90, le=0.99),
    method: str = Query("historical", description="historical, parametric, monte_carlo"),
    days: int = Query(252, ge=30, le=1000),
):
    """Calculate portfolio Value at Risk."""
    try:
        snap = market_engine.get_snapshot("SPX")
        returns = []
        if snap:
            hist = market_engine.get_historical("SPX", "1d", days)
            for i in range(1, len(hist)):
                if hist[i - 1].close > 0:
                    returns.append((hist[i].close - hist[i - 1].close) / hist[i - 1].close)

        var_value = risk_mgr.calculate_var(returns, confidence, method)
        cvar_value = risk_mgr.calculate_cvar(returns, confidence)

        portfolio_value = portfolio.get_portfolio_value()
        var_dollar = var_value * portfolio_value

        return {
            "method": method,
            "confidence": confidence,
            "var_percent": round(var_value * 100, 4),
            "cvar_percent": round(cvar_value * 100, 4),
            "var_dollar": round(var_dollar, 2),
            "cvar_dollar": round(cvar_value * portfolio_value, 2),
            "portfolio_value": round(portfolio_value, 2),
            "data_points": len(returns),
            "period_days": days,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `risk_metrics` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/risk/metrics")
async def risk_metrics():
    """Get full risk metrics for the portfolio."""
    try:
        snap = market_engine.get_snapshot("SPX")
        returns = []
        market_returns = []
        equity_curve = []
        if snap:
            hist = market_engine.get_historical("SPX", "1d", 252)
            for i in range(1, len(hist)):
                if hist[i - 1].close > 0:
                    returns.append((hist[i].close - hist[i - 1].close) / hist[i - 1].close)
            market_returns = list(returns)

        port_history = portfolio.get_equity_curve()
        equity_curve = [s["value"] for s in port_history] if port_history else []

        positions = portfolio.get_all_positions()
        position_dicts = [
            {
                "symbol": p.symbol,
                "market_value": p.market_value,
                "sector": p.sector or "unknown",
            }
            for p in positions
        ]

        report = risk_mgr.generate_risk_report({
            "returns": returns,
            "market_returns": market_returns,
            "positions": position_dicts,
            "equity_curve": equity_curve,
            "weights": [],
            "covariance": [],
            "risk_free_rate": 0.05,
        })

        report["portfolio_value"] = round(portfolio.get_portfolio_value(), 2)
        report["position_count"] = len(positions)

        return report
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `stress_test` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/risk/stress-test")
async def stress_test(req: StressTestRequest):
    """Run stress test scenarios on the portfolio."""
    try:
        positions = portfolio.get_all_positions()
        position_dicts = [
            {
                "symbol": p.symbol,
                "market_value": p.market_value,
                "sector": p.sector or "unknown",
            }
            for p in positions
        ]

        total_value = portfolio.get_portfolio_value()

        default_scenarios = req.scenarios
        if not default_scenarios:
            default_scenarios = [
                {
                    "name": "Market Crash (-20%)",
                    "shocks": {p["sector"]: -0.20 for p in position_dicts},
                },
                {
                    "name": "Tech Selloff (-15%)",
                    "shocks": {"Technology": -0.15},
                },
                {
                    "name": "Interest Rate Hike",
                    "shocks": {"Financials": 0.05, "Real Estate": -0.10, "Utilities": -0.08},
                },
                {
                    "name": "Oil Spike",
                    "shocks": {"Energy": 0.20, "Consumer Discretionary": -0.05, "Industrials": -0.05},
                },
                {
                    "name": "Bull Market (+15%)",
                    "shocks": {p["sector"]: 0.15 for p in position_dicts},
                },
            ]

        portfolio_data = {"total_value": total_value, "positions": position_dicts}
        results = risk_mgr.stress_test(portfolio_data, default_scenarios)

        return {
            "portfolio_value": round(total_value, 2),
            "scenario_count": len(results),
            "results": results,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `risk_exposure` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/risk/exposure")
async def risk_exposure():
    """Get position exposure breakdown."""
    try:
        positions = portfolio.get_all_positions()
        total_value = portfolio.get_portfolio_value()

        exposures = []
        sector_exposure: Dict[str, float] = {}
        for p in positions:
            pct = p.market_value / total_value if total_value else 0
            sector = p.sector or "unknown"
            sector_exposure[sector] = sector_exposure.get(sector, 0) + abs(pct)

            exposures.append({
                "symbol": p.symbol,
                "market_value": round(p.market_value, 2),
                "weight": round(pct, 4),
                "sector": sector,
                "direction": "long" if p.quantity > 0 else "short",
                "unrealized_pnl": round(p.unrealized_pnl, 2),
                "risk_contribution": round(abs(pct) * abs(p.unrealized_pnl / p.market_value) if p.market_value else 0, 4),
            })

        exposures.sort(key=lambda x: abs(x["weight"]), reverse=True)

        max_position = max(exposures, key=lambda x: abs(x["weight"])) if exposures else None
        largest_sector = max(sector_exposure.items(), key=lambda x: x[1]) if sector_exposure else None

        return {
            "total_exposure": round(sum(abs(e["weight"]) for e in exposures), 4),
            "net_exposure": round(sum(e["weight"] for e in exposures), 4),
            "long_exposure": round(sum(e["weight"] for e in exposures if e["direction"] == "long"), 4),
            "short_exposure": round(sum(e["weight"] for e in exposures if e["direction"] == "short"), 4),
            "position_count": len(exposures),
            "max_single_position": max_position["weight"] if max_position else 0,
            "max_single_symbol": max_position["symbol"] if max_position else None,
            "sector_exposure": sector_exposure,
            "largest_sector": largest_sector[0] if largest_sector else None,
            "largest_sector_weight": round(largest_sector[1], 4) if largest_sector else 0,
            "positions": exposures,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `pre_trade_risk_check` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/risk/check-order")
async def pre_trade_risk_check(req: OrderCheckRequest):
    """Run pre-trade risk check for an order."""
    try:
        snap = market_engine.get_snapshot(req.symbol.upper())
        if snap:
            oms.set_market_price(req.symbol.upper(), snap.price)
            oms.set_avg_volume(req.symbol.upper(), snap.avg_volume)

        test_order = oms.place_order(
            symbol=req.symbol.upper(),
            side=OrderSide(req.side.upper()),
            order_type=OrderType.LIMIT,
            quantity=req.quantity,
            price=req.price or (snap.price if snap else 100),
        )

        violations = oms._check_risk_limits(test_order)

        positions = oms.get_positions()
        current_pos = next(
            (p for p in positions if p.symbol == req.symbol.upper()), None
        )

        order_value = req.quantity * (req.price or (snap.price if snap else 100))

        return {
            "approved": test_order.status.value != "REJECTED",
            "order_value": round(order_value, 2),
            "violations": violations,
            "risk_checks": {
                "max_order_value": oms._risk_config["max_order_value"],
                "max_position_value": oms._risk_config["max_position_value"],
                "max_open_orders": oms._risk_config["max_open_orders"],
                "daily_notional_used": round(oms._daily_notional, 2),
                "daily_notional_limit": oms._risk_config["max_daily_notional"],
            },
            "current_position": {
                "quantity": current_pos.quantity if current_pos else 0,
                "market_value": round(current_pos.market_value, 2) if current_pos else 0,
            } if current_pos else None,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ══════════════════════════════════════════════════════════════════════════════
#  ALERTS & WATCHLIST ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════


# Purpose: Define the async function `create_alert` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/alerts")
async def create_alert(req: AlertCreateRequest):
    """Create a new price/technical alert."""
    try:
        try:
            alert_type = AlertType(req.alert_type.lower())
        except ValueError:
            alert_type = AlertType.PRICE_ABOVE

        alert = alert_mgr.create_alert(
            symbol=req.symbol.upper(),
            alert_type=alert_type,
            condition_value=req.condition_value,
            message=req.message,
            repeat=req.repeat,
        )
        return {"status": "created", "alert": alert.to_dict()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `list_alerts` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/alerts")
async def list_alerts(symbol: Optional[str] = Query(None)):
    """List all alerts, optionally filtered by symbol."""
    try:
        alerts = alert_mgr.get_alerts(symbol=symbol.upper() if symbol else None)
        return {
            "count": len(alerts),
            "alerts": [a.to_dict() for a in alerts],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `delete_alert` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.delete("/alerts/{alert_id}")
async def delete_alert(alert_id: str):
    """Delete an alert."""
    try:
        deleted = alert_mgr.delete_alert(alert_id)
        if not deleted:
            raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found")
        return {"status": "deleted", "alert_id": alert_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `create_watchlist` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/watchlists")
async def create_watchlist(req: WatchlistCreateRequest):
    """Create a new watchlist."""
    try:
        wl = alert_mgr.create_watchlist(req.name, req.symbols)
        return {"status": "created", "watchlist": wl.to_dict()}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `list_watchlists` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/watchlists")
async def list_watchlists():
    """List all watchlists."""
    try:
        watchlists = alert_mgr.get_watchlists()
        return {
            "count": len(watchlists),
            "watchlists": [w.to_dict() for w in watchlists],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `add_to_watchlist` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/watchlists/{watchlist_id}/add/{symbol}")
async def add_to_watchlist(watchlist_id: str, symbol: str):
    """Add a symbol to a watchlist."""
    try:
        added = alert_mgr.add_to_watchlist(watchlist_id, symbol.upper())
        if not added:
            raise HTTPException(status_code=404, detail=f"Watchlist {watchlist_id} not found")

        wl = alert_mgr.get_watchlist(watchlist_id)
        return {
            "status": "added",
            "watchlist": wl.to_dict() if wl else None,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ══════════════════════════════════════════════════════════════════════════════
#  NEWS & SENTIMENT ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════


# Purpose: Define the async function `latest_news` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/news")
async def latest_news(
    symbols: Optional[str] = Query(None, description="Comma-separated symbols"),
    categories: Optional[str] = Query(None, description="Comma-separated categories"),
    limit: int = Query(50, ge=1, le=200),
):
    """Get latest news articles."""
    try:
        _ensure_news()
        sym_list = [s.strip() for s in symbols.split(",") if s.strip()] if symbols else None
        cat_list = [c.strip() for c in categories.split(",") if c.strip()] if categories else None

        articles = news_engine.get_news(
            symbols=sym_list,
            categories=cat_list,
            limit=limit,
        )
        return {
            "count": len(articles),
            "articles": [a.to_dict() for a in articles],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `symbol_sentiment` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/news/sentiment/{symbol}")
async def symbol_sentiment(symbol: str):
    """Get sentiment analysis for a specific symbol."""
    try:
        _ensure_news()
        sentiment = news_engine.get_sentiment(symbol.upper())
        trend = news_engine.get_sentiment_trend(symbol.upper())
        return {
            "sentiment": sentiment.to_dict(),
            "trend": trend,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `market_sentiment` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/news/market-sentiment")
async def market_sentiment():
    """Get overall market sentiment."""
    try:
        _ensure_news()
        sentiment = news_engine.get_market_sentiment()
        return sentiment
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `trending_topics` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/news/trending")
async def trending_topics(limit: int = Query(10, ge=1, le=50)):
    """Get trending topics from news."""
    try:
        _ensure_news()
        topics = news_engine.get_trending_topics(limit)
        return {"count": len(topics), "topics": topics}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ══════════════════════════════════════════════════════════════════════════════
#  OPTIONS ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════


# Purpose: Define the async function `options_chain` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/options/chain/{symbol}")
async def options_chain(symbol: str):
    """Get options chain for a symbol."""
    try:
        snap = market_engine.get_snapshot(symbol.upper())
        price = snap.price if snap else 100.0

        chain = options_engine.generate_options_chain(price, symbol.upper())
        return chain.to_dict()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `options_greeks` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/options/greeks/{symbol}")
async def options_greeks(symbol: str):
    """Get options Greeks for a symbol."""
    try:
        snap = market_engine.get_snapshot(symbol.upper())
        price = snap.price if snap else 100.0

        chain = options_engine.generate_options_chain(price, symbol.upper())
        greeks_summary: Dict[str, Any] = {
            "underlying": symbol.upper(),
            "underlying_price": price,
            "expiries": {},
        }

        for exp_str, chain_data in chain.chains.items():
            calls = chain_data.get("calls", [])
            puts = chain_data.get("puts", [])

            total_call_delta = sum(c.greeks.delta for c in calls)
            total_put_delta = sum(p.greeks.delta for p in puts)
            total_gamma = sum(c.greeks.gamma for c in calls) + sum(p.greeks.gamma for p in puts)
            total_theta = sum(c.greeks.theta for c in calls) + sum(p.greeks.theta for p in puts)
            total_vega = sum(c.greeks.vega for c in calls) + sum(p.greeks.vega for p in puts)
            total_rho = sum(c.greeks.rho for c in calls) + sum(p.greeks.rho for p in puts)

            avg_call_iv = sum(c.iv for c in calls) / len(calls) if calls else 0
            avg_put_iv = sum(p.iv for p in puts) / len(puts) if puts else 0

            greeks_summary["expiries"][exp_str] = {
                "days_to_expiry": calls[0].days_to_expiration if calls else 0,
                "net_delta": round(total_call_delta + total_put_delta, 4),
                "total_gamma": round(total_gamma, 6),
                "total_theta": round(total_theta, 4),
                "total_vega": round(total_vega, 4),
                "total_rho": round(total_rho, 4),
                "avg_call_iv": round(avg_call_iv, 4),
                "avg_put_iv": round(avg_put_iv, 4),
                "call_count": len(calls),
                "put_count": len(puts),
            }

        return greeks_summary
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `straddle_analysis` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/options/straddle/{symbol}")
async def straddle_analysis(symbol: str):
    """Get straddle analysis for a symbol."""
    try:
        snap = market_engine.get_snapshot(symbol.upper())
        price = snap.price if snap else 100.0

        chain = options_engine.generate_options_chain(price, symbol.upper())
        straddle = options_engine.suggest_straddle(chain, target_move=5.0)
        return straddle
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `put_call_ratio` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/options/put-call-ratio")
async def put_call_ratio():
    """Get put/call ratio from major indices."""
    try:
        symbols = ["SPX", "AAPL", "MSFT", "NVDA"]
        ratios: List[Dict[str, Any]] = []

        for sym in symbols:
            snap = market_engine.get_snapshot(sym)
            if snap:
                chain = options_engine.generate_options_chain(snap.price, sym)
                pcr = options_engine.calculate_put_call_ratio(chain)
                pcr["symbol"] = sym
                ratios.append(pcr)

        total_call_vol = sum(r.get("total_call_volume", 0) for r in ratios)
        total_put_vol = sum(r.get("total_put_volume", 0) for r in ratios)
        overall_ratio = total_put_vol / total_call_vol if total_call_vol > 0 else 1.0

        if overall_ratio > 1.2:
            signal = "bearish"
        elif overall_ratio < 0.8:
            signal = "bullish"
        else:
            signal = "neutral"

        return {
            "overall_put_call_ratio": round(overall_ratio, 3),
            "signal": signal,
            "total_call_volume": total_call_vol,
            "total_put_volume": total_put_vol,
            "by_symbol": ratios,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ══════════════════════════════════════════════════════════════════════════════
#  BACKTESTING ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════


# Purpose: Define the async function `run_backtest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/backtest/run")
async def run_backtest(req: BacktestRunRequest):
    """Run a backtest for a given strategy."""
    try:
        candles = market_engine.get_historical(
            req.symbol.upper(), req.timeframe, req.periods
        )
        if not candles:
            raise HTTPException(status_code=404, detail=f"No data for {req.symbol}")

        closes = [c.close for c in candles]
        volumes = [c.volume for c in candles]
        highs = [c.high for c in candles]
        lows = [c.low for c in candles]

        initial_capital = req.initial_capital
        capital = initial_capital
        position = 0.0
        entry_price = 0.0
        trades: List[Dict[str, Any]] = []
        equity_curve: List[Dict[str, Any]] = []

        def sma_local(vals: List[float], period: int) -> List[Optional[float]]:
            result: List[Optional[float]] = []
            for i in range(len(vals)):
                if i < period - 1:
                    result.append(None)
                else:
                    result.append(sum(vals[i - period + 1: i + 1]) / period)
            return result

        sma_fast = sma_local(closes, 20)
        sma_slow = sma_local(closes, 50)

        for i in range(len(candles)):
            price = closes[i]
            value = capital + position * price
            equity_curve.append({"timestamp": candles[i].timestamp, "value": round(value, 2)})

            if req.strategy == "trend" and sma_fast[i] is not None and sma_slow[i] is not None:
                if sma_fast[i] > sma_slow[i] and position == 0:
                    qty = (capital * req.risk_per_trade * 10) / price
                    if qty * price <= capital:
                        position = qty
                        entry_price = price
                        capital -= qty * price
                        trades.append({
                            "action": "BUY",
                            "price": round(price, 4),
                            "quantity": round(qty, 4),
                            "timestamp": candles[i].timestamp,
                        })
                elif sma_fast[i] < sma_slow[i] and position > 0:
                    proceeds = position * price
                    pnl = (price - entry_price) * position
                    capital += proceeds
                    trades.append({
                        "action": "SELL",
                        "price": round(price, 4),
                        "quantity": round(position, 4),
                        "pnl": round(pnl, 2),
                        "timestamp": candles[i].timestamp,
                    })
                    position = 0.0

        final_value = capital + position * closes[-1]
        total_return = (final_value - initial_capital) / initial_capital

        winning_trades = sum(1 for t in trades if t.get("pnl", 0) > 0)
        losing_trades = sum(1 for t in trades if t.get("pnl", 0) < 0)
        sell_trades = [t for t in trades if "pnl" in t]
        avg_pnl = statistics.mean([t["pnl"] for t in sell_trades]) if sell_trades else 0

        max_dd = 0.0
        peak = initial_capital
        for pt in equity_curve:
            if pt["value"] > peak:
                peak = pt["value"]
            dd = (peak - pt["value"]) / peak if peak else 0
            max_dd = max(max_dd, dd)

        return {
            "strategy": req.strategy,
            "symbol": req.symbol.upper(),
            "timeframe": req.timeframe,
            "periods": req.periods,
            "initial_capital": initial_capital,
            "final_value": round(final_value, 2),
            "total_return_pct": round(total_return * 100, 2),
            "total_return": round(total_return, 4),
            "max_drawdown_pct": round(max_dd * 100, 2),
            "trade_count": len(sell_trades),
            "winning_trades": winning_trades,
            "losing_trades": losing_trades,
            "win_rate": round(winning_trades / len(sell_trades) * 100, 2) if sell_trades else 0,
            "avg_trade_pnl": round(avg_pnl, 2),
            "open_position": round(position, 4),
            "trades": trades,
            "equity_curve": equity_curve[-50:],
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `get_backtest_results` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/backtest/results/{backtest_id}")
async def get_backtest_results(backtest_id: str):
    """Get cached backtest results by ID."""
    try:
        return {
            "backtest_id": backtest_id,
            "status": "completed",
            "message": "Use POST /backtest/run to generate new results. Caching is not yet implemented.",
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Purpose: Define the async function `list_strategies` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/backtest/strategies")
async def list_strategies():
    """List available backtesting strategies."""
    try:
        strategies = [
            {
                "name": "trend",
                "description": "SMA crossover trend following (SMA20/SMA50)",
                "category": "trend_following",
                "indicators": ["SMA_20", "SMA_50"],
                "default_params": {"fast_period": 20, "slow_period": 50},
            },
            {
                "name": "mean_reversion",
                "description": "Bollinger Band mean reversion strategy",
                "category": "mean_reversion",
                "indicators": ["Bollinger_Bands", "RSI"],
                "default_params": {"bb_period": 20, "bb_std": 2.0, "rsi_period": 14},
            },
            {
                "name": "momentum",
                "description": "RSI + MACD momentum strategy",
                "category": "momentum",
                "indicators": ["RSI", "MACD", "Volume"],
                "default_params": {"rsi_period": 14, "macd_fast": 12, "macd_slow": 26},
            },
            {
                "name": "breakout",
                "description": "Donchian channel breakout",
                "category": "breakout",
                "indicators": ["Donchian_Channel", "ATR"],
                "default_params": {"channel_period": 20, "atr_period": 14},
            },
            {
                "name": "sentiment",
                "description": "News sentiment + contrarian signals",
                "category": "sentiment",
                "indicators": ["News_Sentiment", "Fear_Greed"],
                "default_params": {"sentiment_threshold": 0.5},
            },
            {
                "name": "mean_reversion",
                "description": "Oversold/overbought mean reversion with RSI + BB",
                "category": "mean_reversion",
                "indicators": ["RSI", "Bollinger_Bands"],
                "default_params": {"rsi_oversold": 30, "rsi_overbought": 70},
            },
            {
                "name": "pair_trading",
                "description": "Statistical pair trading based on cointegration",
                "category": "market_neutral",
                "indicators": ["Z_Score", "Spread"],
                "default_params": {"entry_z": 2.0, "exit_z": 0.5},
            },
            {
                "name": "vwap",
                "description": "VWAP-based intraday strategy",
                "category": "intraday",
                "indicators": ["VWAP", "RSI"],
                "default_params": {"vwap_deviation": 0.01},
            },
        ]

        seen = set()
        unique: List[Dict[str, Any]] = []
        for s in strategies:
            if s["name"] not in seen:
                seen.add(s["name"])
                unique.append(s)

        return {"count": len(unique), "strategies": unique}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

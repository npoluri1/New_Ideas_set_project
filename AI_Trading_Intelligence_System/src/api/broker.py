"""
Broker Suite API routes — the moomoo/IBKR/Kite-style multi-market broker surface.

Endpoints are grouped under /api/v1/broker/* and cover account/funds (with currency
conversion), global markets & depth, screener, option chains with Greeks, futures F&O,
advanced order types (stop/stop-limit/bracket) with Indian segments, margin calculator,
positions/holdings, portfolio analytics, calendars (dividends/earnings/IPOs), watchlists
and price alerts. Everything is SIMULATED paper trading — no real-money execution.
"""
# AUTO-DOCUMENTATION: logical comments: src/api/broker.py
# Purpose: Expose the broker suite (src/broker/*) as thin FastAPI routes.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from src.broker import account, alerts, analytics, calendars, engine, futures, margin, options, orders, screener, universe

router = APIRouter(prefix="/broker", tags=["broker"])


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------
# Purpose: Define the model `OrderRequest` and its public responsibility: validated broker paper-order input.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class OrderRequest(BaseModel):
    symbol: str
    side: str = "buy"
    qty: float
    orderType: str = "market"
    price: Optional[float] = 0.0
    stopPrice: Optional[float] = 0.0
    tif: str = "DAY"
    segment: str = "CNC"
    takeProfit: Optional[float] = 0.0
    stopLoss: Optional[float] = 0.0
    notes: str = ""


# Purpose: Define the model `ScreenerRequest` and its public responsibility: filter bag for the screener.
class ScreenerRequest(BaseModel):
    filters: Dict[str, Any] = {}


# Purpose: Define the model `AlertRequest` and its public responsibility: price-alert rule input.
class AlertRequest(BaseModel):
    symbol: str
    condition: str = "above"
    price: float
    note: str = ""


# Purpose: Define the model `ConvertRequest` and its public responsibility: FX conversion input.
class ConvertRequest(BaseModel):
    amount: float
    fromCurrency: str
    toCurrency: str


# ---------------------------------------------------------------------------
# Account & funds
# ---------------------------------------------------------------------------
# Purpose: Define the function `get_account` and its public responsibility: account profile + KYC.
@router.get("/account")
async def get_account():
    return account.profile()


# Purpose: Define the function `get_funds` and its public responsibility: per-currency balances.
@router.get("/funds")
async def get_funds():
    return account.funds()


# Purpose: Define the function `post_convert` and its public responsibility: simulate FX conversion.
@router.post("/funds/convert")
async def post_convert(req: ConvertRequest):
    try:
        return {"ok": True, **account.convert(req.amount, req.fromCurrency.upper(), req.toCurrency.upper())}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Purpose: Define the function `get_currency_rates` and its public responsibility: FX reference table.
@router.get("/currencies/rates")
async def get_currency_rates():
    return account.rates()


# ---------------------------------------------------------------------------
# Markets, quotes, depth
# ---------------------------------------------------------------------------
# Purpose: Define the function `get_markets` and its public responsibility: global market rollup.
@router.get("/markets")
async def get_markets():
    return {"markets": universe.markets()}


# Purpose: Define the function `get_universe` and its public responsibility: full instrument board.
@router.get("/universe")
async def get_universe():
    return {"instruments": universe.all_instruments()}


# Purpose: Define the function `get_market_quote` and its public responsibility: live-style quote.
@router.get("/quote/{symbol}")
async def get_market_quote(symbol: str):
    try:
        return engine.quote(symbol)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown symbol: {symbol}")


# Purpose: Define the function `get_market_depth` and its public responsibility: Level-2 order book.
@router.get("/depth/{symbol}")
async def get_market_depth(symbol: str, levels: int = Query(10, ge=3, le=20)):
    try:
        return engine.depth(symbol, levels=levels)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown symbol: {symbol}")


# ---------------------------------------------------------------------------
# Screener
# ---------------------------------------------------------------------------
# Purpose: Define the function `get_screens` and its public responsibility: prebuilt screens list.
@router.get("/screener")
async def get_screens():
    return {"screens": screener.list_prebuilt()}


# Purpose: Define the function `post_screen` and its public responsibility: run filters against the universe.
@router.post("/screener/run")
async def post_screen(req: ScreenerRequest):
    return screener.run(req.filters)


# ---------------------------------------------------------------------------
# Derivatives: options chain + futures F&O
# ---------------------------------------------------------------------------
# Purpose: Define the function `get_options_chain` and its public responsibility: full chain with Greeks.
@router.get("/options/chain/{symbol}")
async def get_options_chain(symbol: str):
    try:
        return options.chain(symbol)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown symbol: {symbol}")


# Purpose: Define the function `get_futures_board` and its public responsibility: futures contract board.
@router.get("/futures")
async def get_futures_board():
    return {"futures": futures.contacts()}


# ---------------------------------------------------------------------------
# Margin
# ---------------------------------------------------------------------------
# Purpose: Define the function `get_margin_summary` and its public responsibility: whole-account margin snapshot.
@router.get("/margin")
async def get_margin_summary():
    return margin.margin_summary()


# Purpose: Define the function `get_margin_calc` and its public responsibility: per-trade margin estimate.
@router.get("/margin/calculator")
async def get_margin_calc(
    symbol: str,
    qty: float,
    side: str = "buy",
    price: float = 0.0,
    orderType: str = "market",
    segment: str = "CNC",
    strike: float = 0.0,
):
    try:
        return margin.calculate(symbol=symbol, qty=qty, side=side, price=price, order_type=orderType, segment=segment, strike=strike)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown symbol: {symbol}")


# ---------------------------------------------------------------------------
# Orders / positions / holdings
# ---------------------------------------------------------------------------
# Purpose: Define the function `post_order` and its public responsibility: place a paper order (all types).
@router.post("/orders")
async def post_order(req: OrderRequest):
    try:
        return {"ok": True, **orders.place_order(
            symbol=req.symbol, qty=req.qty, side=req.side.lower(), order_type=req.orderType,
            price=req.price or 0.0, stop_price=req.stopPrice or 0.0, tif=req.tif.upper(), segment=req.segment.upper(),
            take_profit=req.takeProfit or 0.0, stop_loss=req.stopLoss or 0.0, notes=req.notes,
        )}
    except orders.OrderValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except KeyError:
        raise HTTPException(status_code=404, detail="Unknown symbol")


# Purpose: Define the function `get_orders` and its public responsibility: order history.
@router.get("/orders")
async def get_orders(status: Optional[str] = Query(None)):
    return {"orders": orders.list_orders(status=status)}


# Purpose: Define the function `delete_order` and its public responsibility: cancel an open order.
@router.delete("/orders/{order_id}")
async def delete_order(order_id: str):
    try:
        return orders.cancel_order(order_id)
    except orders.OrderValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Purpose: Define the function `get_positions` and its public responsibility: live open positions.
@router.get("/positions")
async def get_positions():
    rows = list(engine.BROKER.positions.values())
    for p in rows:
        q = engine.quote(p["symbol"])
        p["last"] = q["last"]
        p["mtm"] = round(p["qty"] * q["last"] * p["fx"], 2)
        p["pnl"] = round((q["last"] - p["avgPrice"]) * p["qty"] * p["fx"], 2)
        p["pnlPct"] = round((q["last"] / p["avgPrice"] - 1) * 100, 2) if p["avgPrice"] else 0
    return {"positions": rows}


# Purpose: Define the function `get_holdings` and its public responsibility: cost-basis holdings.
@router.get("/holdings")
async def get_holdings():
    return analytics.portfolio().get("holdings", [])


# ---------------------------------------------------------------------------
# Portfolio analytics
# ---------------------------------------------------------------------------
# Purpose: Define the function `get_portfolio_analytics` and its public responsibility: allocations + rebalance.
@router.get("/portfolio/analytics")
async def get_portfolio_analytics():
    return analytics.portfolio()


# ---------------------------------------------------------------------------
# Calendars
# ---------------------------------------------------------------------------
# Purpose: Define the function `get_dividends` and its public responsibility: dividend calendar.
@router.get("/calendar/dividends")
async def get_dividends(status: str = "upcoming"):
    return calendars.dividends(status=status)


# Purpose: Define the function `get_earnings` and its public responsibility: earnings calendar.
@router.get("/calendar/earnings")
async def get_earnings():
    return calendars.earnings()


# Purpose: Define the function `get_ipos` and its public responsibility: IPO calendar.
@router.get("/calendar/ipos")
async def get_ipos():
    return calendars.ipos()


# ---------------------------------------------------------------------------
# Watchlists & alerts
# ---------------------------------------------------------------------------
# Purpose: Define the function `get_watchlists` and its public responsibility: all watchlists with quotes.
@router.get("/watchlists")
async def get_watchlists():
    return {"watchlists": alerts.watchlists()}


# Purpose: Define the function `post_watchlist` and its public responsibility: create a watchlist.
@router.post("/watchlists")
async def post_watchlist(name: str = Query(..., min_length=1)):
    try:
        return alerts.create_watchlist(name)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Purpose: Define the function `post_watchlist_symbol` and its public responsibility: add symbol to watchlist.
@router.post("/watchlists/{name}/symbols")
async def post_watchlist_symbol(name: str, symbol: str):
    try:
        return alerts.add_to_watchlist(name, symbol.upper())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Purpose: Define the function `delete_watchlist_symbol` and its public responsibility: remove symbol from watchlist.
@router.delete("/watchlists/{name}/symbols/{symbol}")
async def delete_watchlist_symbol(name: str, symbol: str):
    try:
        return alerts.remove_from_watchlist(name, symbol.upper())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Purpose: Define the function `get_alerts` and its public responsibility: list price alerts.
@router.get("/alerts")
async def get_alerts():
    return {"alerts": alerts.list_alerts()}


# Purpose: Define the function `post_alert` and its public responsibility: create an armed price alert.
@router.post("/alerts")
async def post_alert(req: AlertRequest):
    try:
        return alerts.create_alert(req.symbol.upper(), req.condition, req.price, req.note)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Purpose: Define the function `post_alerts_check` and its public responsibility: evaluate alert triggers.
@router.post("/alerts/check")
async def post_alerts_check():
    return alerts.check_alerts()


# Purpose: Define the function `delete_alert` and its public responsibility: remove an alert.
@router.delete("/alerts/{alert_id}")
async def delete_alert(alert_id: str):
    try:
        return alerts.delete_alert(alert_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# Purpose: Define the function `health` and its public responsibility: liveness probe for the broker surface.
@router.get("/health")
async def health():
    return {"ok": True, "service": "ai-trading-broker-suite", "paper": True, "ts": int(time.time() * 1000)}
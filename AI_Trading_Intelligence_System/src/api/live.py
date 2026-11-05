"""Live-data & AI-executor API routes — consumes MultiMarketProvider + OMS.

Adds under /api/v1/live:
- GET  /snapshot/{symbol}        — single live snapshot via whichever provider fan-out
- POST /snapshots                  — bulk snapshots for a list of symbols
- POST /ai/execute/{symbol}       — consensus signal → OMS place_order
- POST /strategy/execute          — registry-driven strategy run
- POST /portfolio/rebalance       — agent swarm rebalancing proposals
- GET  /data/status               — provider/cache stats

This module lives alongside src/api/trading.py so it can reuse the existing
OMS/portfolio singletons without touching the engine module-level state.
"""
# AUTO-DOCUMENTATION: logical comments: src/api/live.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import time
import json
import asyncio
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.data_providers.manager import get_data_provider_manager

log = logging.getLogger("live_api")

router = APIRouter(prefix="/live", tags=["live-data"])


# ── Reuse OMS/portfolio singletons from src/api/trading.py ──────────────────
# Lazy import inside helpers so we don't create a circular import between
# src/api/live.py and src/api/trading.py at module load.

# Purpose: Define the function `_trading` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _trading():
    from src.api import trading as t
    return t


# ── Pydantic models ────────────────────────────────────────────────────────

# Purpose: Define the class `BulkSnapshotRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class BulkSnapshotRequest(BaseModel):
    symbols: List[str]
    asset_types: Dict[str, str] = Field(default_factory=dict)


# Purpose: Define the class `ExecuteConsensusRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ExecuteConsensusRequest(BaseModel):
    user_id: str = "anonymous"
    quantity: Optional[float] = None  # if None, use signal.position_size
    allow_partial: bool = True
    max_position_size_pct: float = 0.10
    dry_run: bool = False


# Purpose: Define the class `StrategyRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class StrategyRequest(BaseModel):
    objective: str
    strategy_name: str
    symbols: List[str] = Field(default_factory=lambda: ["AAPL", "MSFT", "NVDA"])


# Purpose: Define the class `RebalanceRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RebalanceRequest(BaseModel):
    symbols: List[str] = Field(default_factory=lambda: ["AAPL", "MSFT", "NVDA", "GOOGL", "AMZN"])
    cash_pct: float = 0.05
    min_trade_pct: float = 0.01


# ── Routes ────────────────────────────────────────────────────────────────

# Purpose: Define the async function `live_snapshot` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/snapshot/{symbol}")
async def live_snapshot(symbol: str):
    snap = await get_data_provider_manager().get_snapshot(symbol.upper())
    if not snap:
        raise HTTPException(status_code=404, detail=f"No live data for {symbol}")
    return {"status": "live", "snapshot": snap.to_dict(), "timestamp": datetime.now().isoformat()}


# Purpose: Define the async function `live_snapshots_bulk` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/snapshots")
async def live_snapshots_bulk(req: BulkSnapshotRequest):
    snaps = await get_data_provider_manager().snapshots_bulk(req.symbols, req.asset_types)
    return {"status": "live", "count": len(snaps),
            "snapshots": {k: v.to_dict() for k, v in snaps.items()},
            "missing": [s for s in req.symbols if s.upper() not in snaps],
            "timestamp": datetime.now().isoformat()}


# Purpose: Define the async function `execute_ai_consensus` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/ai/execute/{symbol}")
async def execute_ai_consensus(symbol: str, req: ExecuteConsensusRequest):
    """Take AI consensus for `symbol` and place the resulting order via OMS."""
    t = _trading()
    oms = t.oms
    risk = t.risk_mgr
    portfolio = t.portfolio
    ai = t.ai_manager

    snap = market_engine_snap(t, symbol)
    if not snap:
        raise HTTPException(status_code=404, detail=f"No market data for {symbol}")

    md = _build_market_data_for_agent(symbol, snap)
    signal = ai.generate_consensus(symbol.upper(), md)

    if signal.action.value == "HOLD":
        return {"status": "skipped", "reason": "consensus=HOLD",
                "signal": signal_to_dict(signal), "timestamp": datetime.now().isoformat()}

    portfolio_value = portfolio.get_portfolio_value()
    target_size_pct = min(signal.position_size, req.max_position_size_pct)
    if not req.quantity:
        qty = (portfolio_value * target_size_pct) / max(snap.price, 0.01)
        qty = round(qty, 2)
    else:
        qty = float(req.quantity)

    if qty <= 0:
        raise HTTPException(status_code=400, detail="Computed quantity is non-positive")

    # Pre-trade risk check — inspect OMS risk-config without invoking
    # oms.place_order() ourselves. Avoids creating a phantom order entry that
    # would double-count against OMS internal accounting when the *real*
    # trade is placed immediately below.
    risk_ok = True
    risk_msg = "within_limits"
    violations: List[Dict[str, Any]] = []
    risk_checks: Dict[str, Any] = {}
    try:
        oms.set_market_price(symbol.upper(), snap.price)
        oms.set_avg_volume(symbol.upper(), snap.avg_volume)
        order_value = round(qty * snap.price, 2)
        cfg = getattr(oms, "_risk_config", {}) or {}
        daily_used = float(getattr(oms, "_daily_notional", 0.0) or 0.0)
        if cfg.get("max_order_value") and order_value > cfg["max_order_value"]:
            violations.append({"rule": "max_order_value", "limit": cfg["max_order_value"], "value": order_value})
        if cfg.get("max_position_value") and order_value > cfg["max_position_value"]:
            violations.append({"rule": "max_position_value", "limit": cfg["max_position_value"], "value": order_value})
        if cfg.get("max_daily_notional") and (daily_used + order_value) > cfg["max_daily_notional"]:
            violations.append({"rule": "max_daily_notional", "limit": cfg["max_daily_notional"],
                                "value": round(daily_used + order_value, 2)})
        risk_ok = len(violations) == 0
        risk_msg = "approved" if risk_ok else "violations_found"
        risk_checks = {
            "max_order_value": cfg.get("max_order_value"),
            "max_position_value": cfg.get("max_position_value"),
            "max_open_orders": cfg.get("max_open_orders"),
            "max_daily_notional": cfg.get("max_daily_notional"),
            "daily_notional_used": round(daily_used, 2),
            "order_value": order_value,
        }
    except Exception as e:
        log.warning(f"pre-trade risk check failed (treating as approved): {e}")
        risk_msg = f"check_error:{type(e).__name__}"

    if not risk_ok and not req.allow_partial:
        raise HTTPException(status_code=403, detail=f"Risk rejects the trade: {risk_msg}")

    if req.dry_run:
        return {"status": "dry_run", "would_place": {
            "symbol": symbol.upper(), "side": signal.action.value,
            "quantity": qty, "price": snap.price,
        }, "signal": signal_to_dict(signal),
            "risk": {"approved": risk_ok, "reason": risk_msg,
                     "violations": violations, "checks": risk_checks},
            "timestamp": datetime.now().isoformat()}

    from src.trading.order_management import OrderSide, OrderType, TimeInForce
    order = oms.place_order(
        symbol=symbol.upper(),
        side=OrderSide(signal.action.value),
        order_type=OrderType.MARKET,
        quantity=qty,
        time_in_force=TimeInForce.DAY,
        notes=f"AI consensus (conf={signal.confidence:.2f}, strat={signal.strategy})",
    )
    order_dict = order.model_dump(mode="json")

    # Persist
    try:
        from src.storage import save_order
        await save_order({
            **order_dict,
            "source": "ai_consensus",
            "side": str(order_dict.get("side") if order_dict.get("side") else ""),
        })
    except Exception as e:
        log.debug(f"persistence skipped: {e}")

    # Broadcast on agent feed
    try:
        from src.api.ws import publish_agent_event
        await publish_agent_event({
            "type": "trade_executed",
            "agent": "consensus",
            "symbol": symbol.upper(),
            "side": str(order_dict.get("side", "")),
            "quantity": qty,
            "price": snap.price,
            "confidence": signal.confidence,
            "strategy": signal.strategy,
        })
    except Exception as e:
        log.debug(f"agent event publish failed: {e}")

    return {"status": "placed", "order": order_dict,
            "signal": signal_to_dict(signal),
            "risk": {"approved": risk_ok, "reason": risk_msg,
                     "violations": violations, "checks": risk_checks},
            "quantity": qty,
            "timestamp": datetime.now().isoformat()}


# ── Strategy registry ─────────────────────────────────────────────────────

_STRATEGIES: Dict[str, Dict[str, Any]] = {
    "conservative":   {"name": "Conservative",   "agents": ["TrendFollowingAgent", "ValueAgent"], "weight": 0.5},
    "aggressive":     {"name": "Aggressive",     "agents": ["MomentumAgent", "ArbitrageAgent", "RiskParityAgent"], "weight": 1.0},
    "balanced_ai":    {"name": "Balanced AI",    "agents": ["TrendFollowingAgent", "MeanReversionAgent", "SentimentAgent", "ValueAgent"], "weight": 0.7},
    "all_in":         {"name": "All-In",         "agents": "all", "weight": 1.0},
}


# Purpose: Define the function `list_strategies` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def list_strategies() -> List[Dict[str, Any]]:
    return [{"id": k, **v} for k, v in _STRATEGIES.items()]


# Purpose: Define the async function `strategies` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/strategies")
async def strategies():
    return {"strategies": list_strategies()}


# Purpose: Define the async function `run_strategy` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/strategy/run")
async def run_strategy(req: StrategyRequest):
    strat = _STRATEGIES.get(req.strategy_name)
    if not strat:
        raise HTTPException(status_code=404, detail=f"Unknown strategy: {req.strategy_name}")

    t = _trading()
    md_list = []
    snapshots: Dict[str, Any] = {}
    for sym in req.symbols:
        snap = market_engine_snap(t, sym)
        if snap:
            snapshots[sym] = snap.to_dict()
            md_list.append(_build_market_data_for_agent(sym, snap))
    if not md_list:
        raise HTTPException(status_code=404, detail="No market data available for any requested symbol")

    signals = []
    for sym, md in zip([s for s in req.symbols if s in snapshots], md_list):
        sig = t.ai_manager.generate_consensus(sym.upper(), md)
        signals.append({"symbol": sym.upper(), **signal_to_dict(sig)})

    # Publish to agent feed
    try:
        from src.api.ws import publish_agent_event
        await publish_agent_event({
            "type": "strategy_run",
            "strategy": req.strategy_name,
            "objective": req.objective,
            "symbols": req.symbols,
            "signals": signals,
        })
    except Exception:
        pass

    return {"status": "completed", "objective": req.objective, "strategy": strat,
            "symbols": req.symbols, "signals": signals,
            "snapshots": snapshots, "timestamp": datetime.now().isoformat()}


# Purpose: Define the async function `rebalance` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/portfolio/rebalance")
async def rebalance(req: RebalanceRequest):
    """Agent swarm proposes rebalancing trades for the given symbol set."""
    t = _trading()
    ai = t.ai_manager

    md_all: Dict[str, Any] = {"symbols": req.symbols}
    for sym in req.symbols:
        snap = market_engine_snap(t, sym)
        if not snap:
            continue
        md_all[sym] = _build_market_data_for_agent(sym, snap)

    try:
        allocations = ai.allocate_portfolio(md_all)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"allocation failed: {e}")

    cash_pct = max(0.0, min(0.95, req.cash_pct))
    total_invested_pct = 1.0 - cash_pct
    trades: List[Dict[str, Any]] = []
    for sym, pct in allocations.items():
        target_invested = pct * total_invested_pct
        snap = market_engine_snap(t, sym)
        positions = t.portfolio.get_all_positions()
        cur = next((p for p in positions if p.symbol == sym), None)
        cur_pct = cur.weight if cur else 0.0
        diff = target_invested - cur_pct
        if abs(diff) < req.min_trade_pct:
            continue
        if snap:
            value_diff = t.portfolio.get_portfolio_value() * diff
            qty = abs(value_diff) / max(snap.price, 0.01)
            qty = round(qty, 4)
            trades.append({"symbol": sym, "side": "BUY" if diff > 0 else "SELL",
                            "quantity": qty, "target_pct": round(target_invested, 4),
                            "current_pct": round(cur_pct, 4),
                            "difference_pct": round(diff, 4)})

    try:
        from src.api.ws import publish_agent_event
        await publish_agent_event({"type": "rebalance_proposal", "cash_pct": cash_pct,
                                    "trade_count": len(trades), "trades": trades})
    except Exception:
        pass

    return {"status": "proposal", "cash_pct": cash_pct, "trade_count": len(trades),
            "allocations": allocations, "trades": trades,
            "timestamp": datetime.now().isoformat()}


# Purpose: Define the async function `data_status` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/data/status")
async def data_status():
    return get_data_provider_manager().stats()


# ── Helpers ────────────────────────────────────────────────────────────────

# Purpose: Define the function `market_engine_snap` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def market_engine_snap(t, symbol: str):
    snap = t.market_engine.get_snapshot(symbol.upper())
    if snap is None:
        snap = t.market_engine.get_snapshot(symbol)
    return snap


# Purpose: Define the function `_build_market_data_for_agent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _build_market_data_for_agent(symbol: str, snap) -> Dict[str, Any]:
    return {
        "symbol": symbol.upper(),
        "close": [snap.price],
        "high": [snap.high],
        "low": [snap.low],
        "volume": [snap.volume],
        "price": snap.price,
        "prev_price": snap.prev_close,
        "pe_ratio": snap.pe_ratio,
        "dividend_yield": snap.dividend_yield,
        "sector": getattr(snap, "sector", "") or "Technology",
        "news_sentiment": 0.0,
        "fear_greed_index": 50.0,
        "vix": 14.0,
        "put_call_ratio": 1.0,
    }


# Purpose: Define the function `signal_to_dict` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def signal_to_dict(sig) -> Dict[str, Any]:
    return {
        "action": sig.action.value if hasattr(sig.action, "value") else str(sig.action),
        "confidence": round(getattr(sig, "confidence", 0.0), 4),
        "reasoning": getattr(sig, "reasoning", ""),
        "strategy": getattr(sig, "strategy", "consensus"),
        "stop_loss": getattr(sig, "stop_loss", None),
        "take_profit": getattr(sig, "take_profit", None),
        "position_size": getattr(sig, "position_size", 0.0),
        "urgency": getattr(sig, "urgency", "normal"),
    }


# Purpose: Define the function `get_router` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def get_router():
    return router

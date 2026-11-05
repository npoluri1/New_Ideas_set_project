"""
Financial MCP Tools — Market, portfolio, and risk tools exposed via MCP.

These tools give agents governed access to the trading engine through the
standard MCP protocol. They are thin, safe adapters over the domain singletons
from ``src.trading``:

  - market_quote         → current snapshot for a symbol
  - market_top_movers    → top gainers/losers
  - portfolio_summary    → holdings + P&L
  - risk_check_order     → pre-trade risk validation (limits, exposure)
  - sentiment_summary    → aggregate news sentiment

Design notes:
  - All tools are READ-ONLY by default. Order submission is deliberately NOT
    exposed here — it must go through the OMS API with human approval
    (guide: human-in-the-loop for high-impact actions).
  - Lazy imports keep this module importable even when the trading engine is
    unavailable; tools return a structured error instead of crashing.
"""
# AUTO-DOCUMENTATION: logical comments: src/mcp/tools/financial.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

log = logging.getLogger("mcp_financial")


def _get_engine():
    """Lazily resolve the market data engine singleton (keeps imports light)."""
    try:
        from src.api import trading as _t
        return _t.market_engine
    except Exception:
        return None


def market_quote(symbol: str = "") -> Dict[str, Any]:
    """Return a current market snapshot for ``symbol`` (read-only)."""
    engine = _get_engine()
    if engine is None or not symbol:
        return {"symbol": symbol, "error": "market engine unavailable or symbol missing"}
    snap = engine.get_snapshot(symbol)
    if snap is None:
        return {"symbol": symbol, "error": "symbol not found"}
    return {
        "symbol": snap.symbol,
        "name": getattr(snap, "name", ""),
        "price": snap.price,
        "prev_close": snap.prev_close,
        "change_pct": round((snap.price - snap.prev_close) / snap.prev_close * 100, 4) if snap.prev_close else 0.0,
        "high": snap.high,
        "low": snap.low,
        "volume": snap.volume,
        "source": getattr(snap, "source", "sim"),
        "timestamp": getattr(snap, "timestamp", ""),
    }


def market_top_movers(limit: int = 5) -> Dict[str, Any]:
    """Return the top gainers and losers (read-only analytics)."""
    engine = _get_engine()
    if engine is None:
        return {"gainers": [], "losers": []}
    return {
        "gainers": engine.get_top_gainers(int(limit)),
        "losers": engine.get_top_losers(int(limit)),
    }


def portfolio_summary() -> Dict[str, Any]:
    """Return the current portfolio holdings summary (read-only)."""
    try:
        from src.api import trading as _t
        pm = _t.portfolio
        summary = pm.summary() if hasattr(pm, "summary") else {}
        return {"portfolio": summary}
    except Exception as exc:
        return {"error": f"portfolio unavailable: {exc}"}


def risk_check_order(symbol: str = "", quantity: float = 0.0, side: str = "BUY", price: float = 0.0) -> Dict[str, Any]:
    """Run pre-trade risk validation for a candidate order (read-only check).

    Returns a PASS/FAIL verdict — it never places the order (guide: agents must
    not override AML/credit/account-freeze decisions; order execution stays
    behind human-approved OMS flows).
    """
    try:
        from src.api import trading as _t
        risk = _t.risk_mgr
        checks = getattr(risk, "check_order", None)
        if checks is None:
            return {"symbol": symbol, "verdict": "unknown", "detail": "risk manager has no check_order"}
        verdict = checks(symbol=symbol, quantity=float(quantity), side=side, price=float(price))
        return {"symbol": symbol, "verdict": "PASS" if verdict else "FAIL", "quantity": quantity, "side": side}
    except Exception as exc:
        return {"symbol": symbol, "verdict": "error", "detail": str(exc)}


def sentiment_summary(symbol: str = "") -> Dict[str, Any]:
    """Return aggregate news sentiment for a symbol (read-only)."""
    try:
        from src.api import trading as _t
        news = _t.news_engine
        items = getattr(news, "get_recent_news", lambda s: [])(symbol)
        if not items:
            return {"symbol": symbol, "sentiment": 0.0, "articles": 0}
        scores = [float(i.get("sentiment", 0.0) if isinstance(i, dict) else 0.0) for i in items]
        return {"symbol": symbol, "sentiment": round(sum(scores) / len(scores), 4), "articles": len(items)}
    except Exception as exc:
        return {"symbol": symbol, "error": str(exc)}


# Purpose: Define the function `register_financial_tools` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def register_financial_tools(registry) -> None:
    """Register all financial tools into the given ``ToolRegistry``.

    Every tool declares a JSON-style input schema, an owner, a risk tier, and
    an idempotency flag so the registry can enforce the guide's governance.
    """
    registry.register(
        name="market_quote",
        description="Get the latest market snapshot for a stock symbol.",
        handler=market_quote,
        input_schema={"properties": {"symbol": "str"}, "required": ["symbol"]},
        owner="trading",
        risk_tier="low",
        idempotent=True,
        tags=["market", "read-only"],
    )
    registry.register(
        name="market_top_movers",
        description="List the top gaining and losing symbols.",
        handler=market_top_movers,
        input_schema={"properties": {"limit": "int"}},
        owner="trading",
        risk_tier="low",
        idempotent=True,
        tags=["market", "read-only"],
    )
    registry.register(
        name="portfolio_summary",
        description="Summarize current portfolio holdings and valuation.",
        handler=portfolio_summary,
        input_schema={},
        owner="trading",
        risk_tier="medium",
        idempotent=True,
        tags=["portfolio", "read-only"],
    )
    registry.register(
        name="risk_check_order",
        description="Pre-trade risk validation for a candidate order (never places orders).",
        handler=risk_check_order,
        input_schema={
            "properties": {"symbol": "str", "quantity": "float", "side": "str", "price": "float"},
            "required": ["symbol", "quantity", "side"],
        },
        owner="risk",
        risk_tier="medium",
        idempotent=True,
        tags=["risk", "read-only"],
    )
    registry.register(
        name="sentiment_summary",
        description="Aggregate news sentiment for a symbol.",
        handler=sentiment_summary,
        input_schema={"properties": {"symbol": "str"}, "required": ["symbol"]},
        owner="trading",
        risk_tier="low",
        idempotent=True,
        tags=["sentiment", "read-only"],
    )

"""
SPAN-style margin and buying-power engine for the broker suite.
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/margin.py
# Purpose: Compute initial/maintenance margin for equity, intraday (MIS), futures (NRML/F&amp;O)
# and option positions like moomoo/Kite/IBKR margin calculators, plus buying power and leverage.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

from typing import Any, Dict

from src.broker import engine, futures as futures_mod, universe

# Simplified SPAN margin rates by asset type (percent of notional).
_SPAN_RATES = {
    "stock": 0.20,        # US equity Reg-T margin (maintenance ~25% of long value)
    "etf": 0.20,
    "index": 0.15,
    "commodity": 0.12,
    "forex": 0.05,
    "crypto": 0.30,
    "future": 0.12,       # futures initial margin placeholder
    "option": 0.0,        # options priced by premium, see margin below
}
# Indian segments: MIS = intraday (5x leverage => 20%), NRML = F&O normal, CNC = delivery (100% upfront).
_INDIAN_RATES = {"MIS": 0.20, "NRML": 0.20, "CNC": 1.00}


def _inst_or_synthetic(symbol: str) -> Dict[str, Any]:
    """Resolve an instrument; unknown symbols are treated as synthetic futures/Olot contracts."""
    try:
        return universe.instrument(symbol)
    except KeyError:
        synthetic = {
            "symbol": symbol, "name": symbol, "exchange": "DERIV", "country": "IN", "currency": "INR",
            "type": "future_contract" if ("-FUT" in symbol) else "stock", "lot": 1, "tick": 0.05,
            "base": 1000, "fx": margin_fx_for(symbol), "sector": "Derivatives", "region": "apac",
            "shortable": True, "borrowFee": 0.0,
        }
        return synthetic


def margin_fx_for(symbol: str) -> float:
    """FX used for synthetic F&O contracts (NIFTY/BANKNIFTY pinned to INR)."""
    if symbol.startswith(("NIFTY", "BANKNIFTY")):
        return 0.012
    return 1.0


# Purpose: Estimate how much margin (in USD-equivalent) one new order would lock up.
def initial_margin(symbol: str, qty: float, side: str, order_type: str, price: float, segment: str = "CNC", strike_price: float = 0.0) -> float:
    inst = _inst_or_synthetic(symbol)
    notional = abs(qty) * price * inst["fx"]
    if inst["type"] == "option":
        premium = notional
        if side == "sell":
            underlying_notional = abs(qty) * strike_price * inst["fx"]
            return round(premium + underlying_notional * 0.20, 2)
        return round(premium, 2)
    if inst["type"] == "future_contract":
        return round(notional * _SPAN_RATES["future"], 2)
    if inst.get("country") == "IN" and inst["type"] == "stock":
        return round(notional * _INDIAN_RATES.get(segment, _INDIAN_RATES["CNC"]), 2)
    return round(notional * _SPAN_RATES.get(inst["type"], 0.20), 2)


# Purpose: Full account margin snapshot customers expect on the Funding / Margin screen.
def margin_summary() -> Dict[str, Any]:
    state = engine.BROKER
    cash_usd = usd_value_cash(state)
    pos_notional = sum(pos_value_usd(p) for p in state.positions.values())
    margin_used = state.margin_used
    maintenance = _maintenance_margin()
    buying_power = max(0.0, cash_usd * 2.0 - margin_used)   # Reg-T 50%: 2x cash
    available = max(0.0, cash_usd - margin_used)
    return {
        "cashUsd": round(cash_usd, 2),
        "marginUsed": round(margin_used, 2),
        "maintenanceMargin": round(maintenance, 2),
        "available": round(available, 2),
        "buyingPower": round(buying_power, 2),
        "initialRate": 0.20,
        "maintenanceRate": 0.25,
        "leverage": round(pos_notional / cash_usd, 2) if cash_usd else 0.0,
        "portfolioValue": round(cash_usd + pos_notional, 2),
        "exposure": round(pos_notional, 2),
    }


def usd_value_cash(state: engine.BrokerState) -> float:
    """Convert every cash bucket to USD via the fx table."""
    total = 0.0
    for cur, amt in state.cash.items():
        if cur == "USD":
            total += amt
            continue
        try:
            total += amt * fx_to_usd(cur)
        except KeyError:
            total += amt  # unknown currency assumed 1:1
    return total


def fx_to_usd(cur: str) -> float:
    """Simple cross-rate lookup: instrument fx values keyed by currency."""
    rates = {"USD": 1.0, "SGD": 0.74, "INR": 0.012, "HKD": 0.128, "JPY": 0.0067, "AUD": 0.65, "EUR": 1.08, "GBP": 1.27}
    if cur in rates:
        return rates[cur]
    raise KeyError(cur)


def pos_value_usd(pos: Dict[str, Any]) -> float:
    """Position MTM value converted to USD."""
    return pos["qty"] * pos["last"] * pos.get("fx", fx_to_usd(pos.get("currency", "USD")))


def _maintenance_margin() -> float:
    state = engine.BROKER
    total = 0.0
    for pos in state.positions.values():
        # Maintenance = 25% of long equity value (simplified SPAN).
        total += pos_value_usd(pos) * 0.25
    return round(total, 2)


# Purpose: Expose a user-invokable margin calculator over a prospective trade.
def calculate(symbol: str, qty: float, side: str = "buy", price: float = 0.0, order_type: str = "market", segment: str = "CNC", strike: float = 0.0) -> Dict[str, Any]:
    inst = _inst_or_synthetic(symbol)
    try:
        px = price or engine.quote(symbol)["last"]
    except KeyError:
        px = price or futures_mod.price_for(symbol)
    margin = initial_margin(symbol, qty, side, order_type, px, segment, strike)
    notional = qty * px * inst["fx"]
    return {
        "symbol": symbol,
        "name": inst["name"],
        "assetType": inst["type"],
        "currency": inst["currency"],
        "price": px,
        "qty": qty,
        "side": side,
        "segment": segment,
        "notionalUsd": round(notional, 2),
        "marginRequired": round(margin, 2),
        "leverage": round(notional / margin, 2) if margin else 0.0,
        "shortable": inst.get("shortable", False),
        "borrowFee": inst.get("borrowFee", 0.0),
    }
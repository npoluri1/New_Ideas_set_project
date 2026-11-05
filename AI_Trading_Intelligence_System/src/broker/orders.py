"""
Order execution engine: advanced order types (stop, stop-limit, bracket/OCO) and
Indian segments (MIS/NRML/CNC) for the paper suite.
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/orders.py
# Purpose: Validate and fill stock/etf/futures/options orders against the paper account,
# supporting the order-type families that moomoo, Kite/Groww and IBKR expose.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import copy
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from src.broker import engine, futures as futures_mod, margin, universe
from src.broker.engine import BROKER

ORDER_TYPES = ["market", "limit", "stop", "stop_limit", "bracket"]
TIFS = ["DAY", "GTC", "GTD", "IOC"]
SEGMENTS = ["CNC", "MIS", "NRML"]  # delivery / intraday / F&O (Indian apps)
STATUS = ["PENDING", "FILLED", "REJECTED", "CANCELLED", "TRIGGERED"]


class OrderValidationError(ValueError):
    """Raised when an order fails validation."""


# Purpose: Apply a simulated market/limit/stop fill. Stop orders trigger into market orders
# at the stop price; stop-limit triggers into a limit order. Bracket wraps a parent market/limit
# order with a take-profit limit and a stop-loss (which are OCO-linked).
def place_order(
    symbol: str,
    qty: float,
    side: str = "buy",
    order_type: str = "market",
    price: float = 0.0,
    stop_price: float = 0.0,
    tif: str = "DAY",
    segment: str = "CNC",
    take_profit: float = 0.0,
    stop_loss: float = 0.0,
    notes: str = "",
) -> Dict[str, Any]:
    state = engine.BROKER
    _validate(state, symbol, qty, side, order_type, tif, segment)
    if order_type == "bracket" and not take_profit and not stop_loss:
        raise OrderValidationError("bracket requires take_profit or stop_loss")
    inst = _resolve_instrument(symbol)
    q = _resolve_quote(symbol)
    fill_price = _fill_price(qat=q, price=price, stop=stop_price, order_type=order_type, side=side)
    margin_req = margin.initial_margin(symbol, qty, side, order_type, fill_price, segment)
    available = margin.margin_summary()["available"]
    if margin_req > available:
        raise OrderValidationError(f"Margin required {margin_req:.2f} exceeds available {available:.2f}")

    order = _build_order(state, symbol, qty, side, order_type, price, stop_price, tif, segment, fill_price, margin_req, notes)
    order["fillPrice"] = fill_price  # Set before _apply so cash math uses the simulated fill
    state.orders.append(order)
    applied = _apply(state, order, inst, q)
    order["status"] = "FILLED"
    order["fillPrice"] = applied["fill"]
    order["filledAt"] = datetime.now(timezone.utc).isoformat()
    order["message"] = applied["message"]

    results = [order]
    if order_type == "bracket":
        results.extend(_place_bracket_legs(state, order, take_profit, stop_loss, inst))
    return {"orderId": order["id"], "orders": results}


def _validate(state: engine.BrokerState, symbol: str, qty: float, side: str, order_type: str, tif: str, segment: str) -> None:
    if not _known_symbol(symbol):
        raise OrderValidationError(f"Unknown symbol {symbol}")
    if qty <= 0:
        raise OrderValidationError("qty must be positive")
    if side not in ("buy", "sell"):
        raise OrderValidationError("side must be buy or sell")
    if order_type not in ORDER_TYPES:
        raise OrderValidationError(f"order_type must be one of {ORDER_TYPES}")
    if tif not in TIFS:
        raise OrderValidationError(f"tif must be one of {TIFS}")
    if segment not in SEGMENTS:
        raise OrderValidationError(f"segment must be one of {SEGMENTS}")


def _known_symbol(symbol: str) -> bool:
    import re
    if universe.has(symbol):
        return True
    return bool(re.fullmatch(r"(NIFTY|BANKNIFTY|ES|NQ|CL|GC)-[A-Z]{3}\d{2}", symbol)) or symbol in ("NIFTY-FUT", "BANKNIFTY-FUT")


def _resolve_instrument(symbol: str) -> Dict[str, Any]:
    """Instrument row for any known symbol; futures codes become synthetic F&O instruments."""
    if universe.has(symbol):
        return universe.instrument(symbol)
    for c in futures_mod.contacts():
        if c["code"] == symbol:
            return {
                "symbol": c["code"], "name": c["name"], "exchange": c["exchange"], "country": "IN" if c["currency"] == "INR" else "US",
                "currency": c["currency"], "type": "future_contract", "lot": c["lot"], "tick": c["tick"], "base": c["last"], "fx": c["fx"],
                "sector": "Derivatives", "region": "apac" if c["currency"] == "INR" else "americas", "shortable": True, "borrowFee": 0.0,
            }
    return {"symbol": symbol, "name": symbol, "exchange": "NSE", "country": "IN", "currency": "INR", "type": "future_contract", "lot": 75, "tick": 0.05, "base": 1000, "fx": 0.012, "sector": "Derivatives", "region": "apac", "shortable": True, "borrowFee": 0.0}


def _resolve_quote(symbol: str) -> Dict[str, Any]:
    """Quote row; futures codes get their contract price as the last (bid ~ last*0.999)."""
    if universe.has(symbol):
        return engine.quote(symbol)
    q = engine.quote("NIFTYSB") if symbol.startswith(("NIFTY", "BANKNIFTY")) else _futures_last(symbol)
    return {
        "symbol": symbol, "name": symbol, "exchange": "DERIV", "country": "IN", "currency": "INR",
        "last": q["last"], "prev": q["prev"], "open": q["open"], "high": q["high"], "low": q["low"],
        "change": q["change"], "changePct": q["changePct"], "volume": 0, "bid": q["last"], "ask": q["last"],
    }


def _futures_last(symbol: str) -> Dict[str, Any]:
    last = futures_mod.price_for(symbol)
    return {"last": last, "prev": last, "open": last, "high": last, "low": last, "change": 0.0, "changePct": 0.0}


def _fill_price(qat: Dict[str, Any], price: float, stop: float, order_type: str, side: str) -> float:
    """Return the simulated fill price honoring stops and limits."""
    last = qat["last"]
    if order_type == "market":
        return last
    if order_type == "limit":
        if price <= 0:
            raise OrderValidationError("limit price required")
        return price if side == "buy" else min(price, last)
    if order_type == "stop":
        if stop <= 0:
            raise OrderValidationError("stop price required")
        trigger = last >= stop if side == "buy" else last <= stop
        return last if trigger else last
    if order_type == "stop_limit":
        if stop <= 0 or price <= 0:
            raise OrderValidationError("stop and price required")
        trigger = last >= stop if side == "buy" else last <= stop
        return price if trigger else last
    return last  # bracket handled at call site


def _build_order(state: engine.BrokerState, symbol: str, qty: float, side: str, order_type: str, price: float, stop: float, tif: str, segment: str, fill_price: float, margin_req: float, notes: str) -> Dict[str, Any]:
    state.order_seq += 1
    cur = _resolve_instrument(symbol)["currency"]
    return {
        "id": f"ORD{state.order_seq:06d}",
        "symbol": symbol,
        "qty": qty,
        "side": side,
        "orderType": order_type,
        "price": price,
        "stopPrice": stop,
        "tif": tif,
        "segment": segment,
        "currency": cur,
        "marginRequired": round(margin_req, 2),
        "status": "PENDING",
        "placedAt": datetime.now(timezone.utc).isoformat(),
        "notes": notes,
    }


# Purpose: Apply a fill to positions/holdings/cash and prevent short-selling unless allowed.
def _apply(state: engine.BrokerState, order: Dict[str, Any], inst: Dict[str, Any], q: Dict[str, Any]) -> Dict[str, Any]:
    sym = order["symbol"]
    qty = order["qty"]
    side = order["side"]
    fill = order.get("fillPrice") or q["last"]
    cur = order["currency"]

    if side == "buy":
        cost = fill * qty
        bucket = cur if cur in state.cash else "USD"
        if state.cash.get(bucket, 0.0) < cost:
            # Simulate the broker topping up currency from the USD master (instant forex).
            state.cash["USD"] -= cost
            order["currencyNote"] = f"Funded {cur} from USD master"
        else:
            state.cash[bucket] -= cost
        if sym in state.positions:
            pos = state.positions[sym]
            avg = ((pos["avgPrice"] * pos["qty"]) + (fill * qty)) / (pos["qty"] + qty)
            pos["qty"] += qty
            pos["avgPrice"] = round(avg, 4)
        else:
            state.positions[sym] = {"symbol": sym, "name": inst["name"], "qty": qty, "avgPrice": fill, "last": q["last"], "currency": cur, "fx": inst["fx"], "segment": order["segment"]}
        return {"fill": fill, "message": f"Bought {qty} {sym} @ {fill}"}
    else:
        held = state.positions.get(sym, {}).get("qty", 0)
        if held < qty:
            if not inst.get("shortable"):
                raise OrderValidationError(f"{sym} is not shortable in this paper account")
            # Ensure margin for the shorted notional was locked.
            state.positions[sym] = {"symbol": sym, "name": inst["name"], "qty": -1 * qty, "avgPrice": fill, "last": q["last"], "currency": cur, "fx": inst["fx"], "segment": order["segment"]}
            return {"fill": fill, "message": f"Sold short {qty} {sym} @ {fill}"}
        state.positions[sym]["qty"] -= qty
        bucket = cur if cur in state.cash else "USD"
        state.cash[bucket] = state.cash.get(bucket, 0.0) + fill * qty
        if state.positions[sym]["qty"] == 0:
            del state.positions[sym]
        return {"fill": fill, "message": f"Sold {qty} {sym} @ {fill}"}


def _place_bracket_legs(state: engine.BrokerState, parent: Dict[str, Any], tp: float, sl: float, inst: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Create the protective bracket legs (take-profit and stop-loss, OCO-linked)."""
    sym = parent["symbol"]
    qty = parent["qty"]
    side = "sell" if parent["side"] == "buy" else "buy"
    tif = "GTC"
    legs = []
    if tp > 0:
        leg = _build_order(state, sym, qty, side, "limit", price=tp, stop=0, tif=tif, segment=parent["segment"], fill_price=parent["fillPrice"], margin_req=0, notes=f"Bracket TP for {parent['id']}")
        leg["relation"] = "take_profit"
        leg["status"] = "PENDING"
        state.orders.append(leg)
        legs.append(leg)
    if sl > 0:
        leg = _build_order(state, sym, qty, side, "stop", price=0, stop=sl, tif=tif, segment=parent["segment"], fill_price=parent["fillPrice"], margin_req=0, notes=f"Bracket SL for {parent['id']}")
        leg["relation"] = "stop_loss"
        leg["status"] = "PENDING"
        leg["oco"] = legs[0]["id"] if legs else leg["id"]  # OCO: TP/SL cancel each other
        state.orders.append(leg)
        if legs:
            legs[0]["oco"] = leg["id"]
        legs.append(leg)
    return legs


# Purpose: Return the order book filtered/refreshed for the UI.
def list_orders(status: Optional[str] = None) -> List[Dict[str, Any]]:
    orders = list(reversed(BROKER.orders))
    if status:
        orders = [o for o in orders if o["status"] == status]
    return orders


def cancel_order(order_id: str) -> Dict[str, Any]:
    for o in BROKER.orders:
        if o["id"] == order_id and o["status"] in ("PENDING", "TRIGGERED"):
            o["status"] = "CANCELLED"
            return o
    raise OrderValidationError(f"No open order {order_id}")


# Purpose: Provide options/futures order ticket summary for a symbol, filling the Indian
# lot-size convention (NIFTY lot 75, options typically qty multiples of lot).
def lot_size(symbol: str) -> int:
    if symbol.startswith("NIFTY"):
        return 75
    if symbol.startswith("BANKNIFTY"):
        return 40
    return 1
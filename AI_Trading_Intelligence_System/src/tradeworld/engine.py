"""
TradeWorld paper-trading engine — deterministic quotes, portfolio, order execution.

Faithful Python port of the TradeWorld scaffold (C:\\AI-Trading-App\\apps\\api\\src\\core.service.ts).
Purpose: simulate a licensed-broker boundary for education/demo use. Every price is
SIMULATED; real execution would go through a locally licensed broker (FSD M11).
"""
# AUTO-DOCUMENTATION: logical comments: src/tradeworld/engine.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import math
import time
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Demo market universe. Real production replaces this with the market-data
# engine + broker adapter. Everything here is SIMULATED (education-only).
# ---------------------------------------------------------------------------

INSTRUMENTS: List[Dict[str, Any]] = [
    {"symbol": "AAPL", "name": "Apple Inc", "exchange": "NASDAQ", "currency": "USD", "type": "stock", "lot": 1, "tick": 0.01, "base": 232, "fx": 1},
    {"symbol": "MSFT", "name": "Microsoft Corp", "exchange": "NASDAQ", "currency": "USD", "type": "stock", "lot": 1, "tick": 0.01, "base": 428, "fx": 1},
    {"symbol": "NVDA", "name": "NVIDIA Corp", "exchange": "NASDAQ", "currency": "USD", "type": "stock", "lot": 1, "tick": 0.01, "base": 142, "fx": 1},
    {"symbol": "VOO", "name": "Vanguard S&P 500 ETF", "exchange": "NYSE Arca", "currency": "USD", "type": "etf", "lot": 1, "tick": 0.01, "base": 520, "fx": 1},
    {"symbol": "DBS", "name": "DBS Group Holdings", "exchange": "SGX", "currency": "SGD", "type": "stock", "lot": 100, "tick": 0.01, "base": 36.2, "fx": 0.74},
    {"symbol": "O39", "name": "OCBC Bank", "exchange": "SGX", "currency": "SGD", "type": "stock", "lot": 100, "tick": 0.01, "base": 14.9, "fx": 0.74},
    {"symbol": "0700.HK", "name": "Tencent Holdings", "exchange": "HKEX", "currency": "HKD", "type": "stock", "lot": 100, "tick": 0.01, "base": 380, "fx": 0.128},
    {"symbol": "RELIANCE", "name": "Reliance Industries", "exchange": "NSE", "currency": "INR", "type": "stock", "lot": 1, "tick": 0.05, "base": 2950, "fx": 0.012},
    {"symbol": "7203.T", "name": "Toyota Motor", "exchange": "TSE", "currency": "JPY", "type": "stock", "lot": 100, "tick": 1, "base": 2900, "fx": 0.0067},
    {"symbol": "005930.KS", "name": "Samsung Electronics", "exchange": "KRX", "currency": "KRW", "type": "stock", "lot": 10, "tick": 100, "base": 76000, "fx": 0.0007},
    {"symbol": "SAP.X", "name": "SAP SE", "exchange": "XETRA", "currency": "EUR", "type": "stock", "lot": 1, "tick": 0.01, "base": 235, "fx": 1.08},
    {"symbol": "SHEL.L", "name": "Shell plc", "exchange": "LSE", "currency": "GBP", "type": "stock", "lot": 1, "tick": 0.01, "base": 26.2, "fx": 1.27},
    {"symbol": "BHP.AX", "name": "BHP Group", "exchange": "ASX", "currency": "AUD", "type": "stock", "lot": 1, "tick": 0.01, "base": 42, "fx": 0.65},
    {"symbol": "VWRA.L", "name": "Vanguard FTSE All-World ETF", "exchange": "LSE", "currency": "USD", "type": "etf", "lot": 1, "tick": 0.01, "base": 128, "fx": 1},
    {"symbol": "XAU", "name": "Gold (spot)", "exchange": "Spot", "currency": "USD", "type": "commodity", "lot": 0.01, "tick": 0.1, "base": 2400, "fx": 1},
    {"symbol": "BTC-USD", "name": "Bitcoin", "exchange": "Crypto", "currency": "USD", "type": "crypto", "lot": 0.0001, "tick": 1, "base": 67000, "fx": 1},
    {"symbol": "EURUSD", "name": "Euro / US Dollar", "exchange": "FX", "currency": "USD", "type": "forex", "lot": 1000, "tick": 0.0001, "base": 1.08, "fx": 1},
]


# Purpose: Implement the 32-bit FNV-1a hash (matches the JavaScript engine) for seeded, deterministic quotes.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def fnv1a_32(text: str) -> int:
    h = 2166136261
    for ch in text:
        h ^= ord(ch)
        h = (h * 16777619) & 0xFFFFFFFF
    return h


# Purpose: Round a value to the nearest instrument tick (JS Math.round semantics).
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def round_to(value: float, tick: float) -> float:
    return math.floor(value / tick + 0.5) * tick


def _spread_for(instrument: Dict[str, Any]) -> float:
    if instrument["type"] == "crypto":
        return 0.0006
    if instrument["type"] == "forex":
        return 0.0001
    return 0.0005


# Purpose: Define the function `quote` and its public responsibility: deterministic simulated price snapshot.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def quote(symbol: str, at_ms: Optional[int] = None) -> Dict[str, Any]:
    instrument = next((i for i in INSTRUMENTS if i["symbol"] == symbol), None)
    if instrument is None:
        raise KeyError(f"Unknown instrument: {symbol}")

    at_ms = at_ms if at_ms is not None else int(time.time() * 1000)
    seed = fnv1a_32(symbol)
    t = at_ms / 60_000.0
    wiggle = (
        0.04 * math.sin(t / 19 + seed % 360)
        + 0.012 * math.sin(t / 7 + (seed % 97))
        + ((seed % 1000) / 1000 - 0.5) * 0.006
    )
    price = round_to(instrument["base"] * (1 + wiggle), instrument["tick"])

    spread = _spread_for(instrument)
    bid = round_to(price * (1 - spread), instrument["tick"])
    ask = round_to(price * (1 + spread), instrument["tick"])

    return {
        "symbol": symbol,
        "price": price,
        "bid": bid,
        "ask": ask,
        "currency": instrument["currency"],
        "exchange": instrument["exchange"],
        "ts": at_ms,
        "delayed": False,
    }


# ---------------------------------------------------------------------------
# Paper portfolio / execution state (in-memory for the demo, like the source).
# ---------------------------------------------------------------------------

cash_usd: float = 5000.0
holdings: List[Dict[str, Any]] = [
    {"symbol": "AAPL", "qty": 12, "costUsd": 2520},
    {"symbol": "VOO", "qty": 5, "costUsd": 2500},
    {"symbol": "DBS", "qty": 100, "costUsd": 2516},
    {"symbol": "O39", "qty": 200, "costUsd": 2132},
    {"symbol": "0700.HK", "qty": 20, "costUsd": 896},
]
orders: List[Dict[str, Any]] = []
order_seq: int = 0


# Purpose: Define the function `portfolio` and its public responsibility: paper positions marked to demo quotes.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def portfolio() -> Dict[str, Any]:
    at = int(time.time() * 1000)
    positions: List[Dict[str, Any]] = []
    equity_usd = 0.0
    unrealized_usd = 0.0
    for h in holdings:
        instrument = next(i for i in INSTRUMENTS if i["symbol"] == h["symbol"])
        q = quote(h["symbol"], at)
        mv = h["qty"] * q["price"] * instrument["fx"]
        pnl = mv - h["costUsd"]
        positions.append({
            "symbol": h["symbol"],
            "name": instrument["name"],
            "qty": h["qty"],
            "price": q["price"],
            "currency": instrument["currency"],
            "marketValueUsd": round_to(mv, 0.01),
            "costUsd": round_to(h["costUsd"], 0.01),
            "pnlUsd": round_to(pnl, 0.01),
            "pnlPct": (pnl / h["costUsd"]) * 100 if h["costUsd"] else 0,
        })
        equity_usd += positions[-1]["marketValueUsd"]
        unrealized_usd += positions[-1]["pnlUsd"]

    return {
        "cashUsd": cash_usd,
        "equityUsd": round_to(equity_usd, 2),
        "totalUsd": round_to(cash_usd + equity_usd, 2),
        "unrealizedUsd": round_to(unrealized_usd, 2),
        "positions": positions,
        "asOf": at,
    }


# Purpose: Define the function `place_order` and its public responsibility: validate + execute a paper order.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def place_order(
    symbol: str,
    side: str,
    qty: float,
    order_type: str = "market",
    limit_price: Optional[float] = None,
    at_ms: Optional[int] = None,
) -> Dict[str, Any]:
    global cash_usd, order_seq

    instrument = next((i for i in INSTRUMENTS if i["symbol"] == symbol), None)
    if instrument is None:
        return _reject("Unknown instrument", symbol, side, qty, order_type)

    qty = float(qty)
    if not math.isfinite(qty) or qty <= 0:
        return _reject("Quantity must be positive", symbol, side, qty, order_type)
    if abs(qty % instrument["lot"]) > 1e-9:
        return _reject(f"Quantity must be a multiple of lot size {instrument['lot']}", symbol, side, qty, order_type)

    q = quote(symbol, at_ms)
    now = int(time.time() * 1000) if at_ms is None else at_ms

    if order_type == "limit":
        limit = float(limit_price) if limit_price is not None else float("nan")
        if not math.isfinite(limit) or limit <= 0:
            return _reject("Valid limit price required", symbol, side, qty, order_type)
        crosses = limit >= q["ask"] if side == "buy" else limit <= q["bid"]
        if not crosses:
            return {
                "id": f"o{order_seq + 1}", "symbol": symbol, "side": side, "qty": qty,
                "type": "limit", "fillPrice": limit, "currency": instrument["currency"],
                "feesUsd": 0, "totalUsd": 0, "status": "rejected", "ts": now,
                "error": f"Limit order did not cross the book ({'limit < ask' if side == 'buy' else 'limit > bid'}).",
            }

    slip = 0.0005
    fill = q["ask"] * (1 + slip) if side == "buy" else q["bid"] * (1 - slip)
    notional = qty * fill * instrument["fx"]

    # Buy power check — prevents over-committing paper capital.
    if side == "buy" and notional + 1 > cash_usd:
        return _reject(
            f"Insufficient buy power: need ~${notional:.2f} USD, have ${cash_usd:.2f} USD",
            symbol, side, qty, order_type,
        )

    # Sell coverage check — cannot sell paper positions you do not hold.
    if side == "sell":
        held = next((h["qty"] for h in holdings if h["symbol"] == symbol), 0)
        if qty > held:
            return _reject(f"Only {held} {symbol} held", symbol, side, qty, order_type)

    # Fee engine — Singapore stamp duty (0.1%) on SGX equity buys (educational demo).
    stamp = notional * 0.001 if (instrument["exchange"] == "SGX" and side == "buy") else 0.0
    fees_usd = round_to(stamp, 2)
    total_usd = round_to(notional + fees_usd, 2)

    # Apply to paper state.
    if side == "buy":
        cash_usd -= total_usd
        row = next((h for h in holdings if h["symbol"] == symbol), None)
        if row:
            row["qty"] += qty
            row["costUsd"] += notional
        else:
            holdings.append({"symbol": symbol, "qty": qty, "costUsd": notional})
    else:
        cash_usd += notional - fees_usd
        row = next((h for h in holdings if h["symbol"] == symbol), None)
        if row is not None:
            row["costUsd"] = (row["costUsd"] * (row["qty"] - qty)) / row["qty"] if row["qty"] > qty else 0
            row["qty"] -= qty

    order_seq += 1
    order = {
        "id": f"o{order_seq}", "symbol": symbol, "side": side, "qty": qty,
        "type": order_type, "fillPrice": round_to(fill, instrument["tick"]),
        "currency": instrument["currency"], "feesUsd": fees_usd, "totalUsd": total_usd,
        "status": "filled", "ts": now,
    }
    orders.append(order)
    return order


# Purpose: Define the function `_reject` and its public responsibility: emit a consistent rejected-order payload.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _reject(error: str, symbol: str, side: str, qty: float, order_type: str) -> Dict[str, Any]:
    global order_seq
    order_seq += 1
    return {
        "id": f"o{order_seq}", "symbol": symbol, "side": side, "qty": qty or 0,
        "type": order_type, "fillPrice": 0, "currency": "USD", "feesUsd": 0,
        "totalUsd": 0, "status": "rejected", "error": error, "ts": int(time.time() * 1000),
    }
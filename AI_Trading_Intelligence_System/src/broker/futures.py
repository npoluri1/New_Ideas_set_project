"""
Futures & Options (F&O) contract market (Indian apps + IBKR).
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/futures.py
# Purpose: Provide a synthetic futures book on indices, equities and commodities across
# IN/US exchanges (NIFTY, BANKNIFTY, ES, NQ, CL, XAU) with contract-month roll schedule,
# lot sizes and margin so the F&O surface of Indian/Kite and IBKR has data.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

from src.broker import engine, universe
from src.broker.hashutil import hash32

# Contract roots: exchange, base price, lot size, currency, tick, expiry pattern (monthly).
_FUTURES = [
    {"symbol": "NIFTY", "name": "NIFTY 50 Index Futures", "index": "NIFTYSB", "lot": 75, "currency": "INR", "tick": 0.05, "exchange": "NSE", "fx": 0.012},
    {"symbol": "BANKNIFTY", "name": "Bank Nifty Index Futures", "index": "NIFTYSB", "lot": 40, "currency": "INR", "tick": 0.05, "exchange": "NSE", "fx": 0.012},
    {"symbol": "ES", "name": "E-mini S&P 500 Futures", "index": None, "base": 5200, "lot": 50, "currency": "USD", "tick": 0.25, "exchange": "CME", "fx": 1.0},
    {"symbol": "NQ", "name": "E-mini Nasdaq-100 Futures", "index": None, "base": 18200, "lot": 20, "currency": "USD", "tick": 0.25, "exchange": "CME", "fx": 1.0},
    {"symbol": "CL", "name": "Crude Oil Futures", "index": "CL", "lot": 1000, "currency": "USD", "tick": 0.01, "exchange": "NYMEX", "fx": 1.0},
    {"symbol": "GC", "name": "Gold Futures", "index": "XAU", "lot": 100, "currency": "USD", "tick": 0.1, "exchange": "COMEX", "fx": 1.0},
]


def contacts() -> List[Dict[str, Any]]:
    """Return the full futures board with 3 liquid contract months each."""
    now = datetime.now(timezone.utc)
    out: List[Dict[str, Any]] = []
    for spec in _FUTURES:
        for m in range(3):
            month = (now.month + m - 1) % 12 + 1
            year = now.year + (now.month + m - 1) // 12
            code = f"{spec['symbol']}-{_MONTHS[month - 1]}{year % 100}"
            base = spec.get("base", engine.quote(spec["index"])["last"] if spec.get("index") else 1000.0)
            h = hash32(code)
            last = base * (1.0 + ((h % 150) - 60) / 1000.0)  # slight premium to spot
            tick = spec["tick"]
            last = round(last / tick) * tick
            out.append({
                "code": code,
                "root": spec["symbol"],
                "name": spec["name"],
                "exchange": spec["exchange"],
                "currency": spec["currency"],
                "lot": spec["lot"],
                "tick": tick,
                "expiry": f"{year}-{month:02d}-{(now.day % 20) + 1:02d}",
                "last": last,
                "changePct": round(((h % 400) - 120) / 120, 2),
                "oi": int(10000 + (h % 900000)),
                "fx": spec["fx"],
            })
    return out


_MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


# Purpose: Resolve a synthetic futures code (e.g. NIFTY-SEP26) to a price for the quote/trade flow.
def price_for(code: str) -> float:
    for c in contacts():
        if c["code"] == code:
            return c["last"]
    raise KeyError(code)
"""
Corporate calendars: dividends, earnings and IPOs (moomoo/Kite watchlist feeds).
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/calendars.py
# Purpose: Generate deterministic corporate-action feeds across the universe so the
# calendar surfaces of moomoo/Kite (dividends, earnings, IPOs, ex-dates) have rows.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from src.broker import universe
from src.broker.hashutil import hash32

_IPO_POOL = [
    {"symbol": "KRNFEVER", "name": "KrnFever Diagnostics", "exchange": "NSE", "currency": "INR", "range": "285-300", "lot": 48},
    {"symbol": "AXLE", "name": "Axis Loaders", "exchange": "NSE", "currency": "INR", "range": "610-643", "lot": 23},
    {"symbol": "PACEX", "name": "Pace X Integrators", "exchange": "NSE", "currency": "INR", "range": "1510-1591", "lot": 9},
    {"symbol": "MOBICYB", "name": "Mobility Cyber", "exchange": "NASDAQ", "currency": "USD", "range": "17-20", "lot": 100},
]


def dividends(status: str = "upcoming") -> Dict[str, Any]:
    """Dividend calendar across the universe; upcoming has ex/record/payment dates."""
    today = datetime.now(timezone.utc).date()
    rows: List[Dict[str, Any]] = []
    for inst in universe.all_instruments():
        if inst.get("dividendYield", 0) <= 0:
            continue
        h = hash32(inst["symbol"])
        if status == "upcoming" and h % 3 != 0:
            continue
        off_ex = (h % 14) + 1
        ex = today + timedelta(days=off_ex) if status == "upcoming" else today - timedelta(days=off_ex)
        q = None
        try:
            from src.broker import engine
            q = engine.quote(inst["symbol"])
        except Exception:
            pass
        price = q["last"] if q else inst["base"]
        rows.append({
            "symbol": inst["symbol"], "name": inst["name"], "exchange": inst["exchange"], "currency": inst["currency"],
            "amount": round(inst["dividendYield"] * price / 100, 2),
            "yieldPct": inst["dividendYield"],
            "exDate": ex.isoformat(),
            "recordDate": (ex + timedelta(days=1)).isoformat(),
            "payDate": (ex + timedelta(days=14)).isoformat(),
            "status": status,
        })
    return {"calendar": sorted(rows, key=lambda r: r["exDate"])}


def earnings() -> Dict[str, Any]:
    """Earnings calendar with expected dates and deterministic consensus figures."""
    today = datetime.now(timezone.utc).date()
    rows: List[Dict[str, Any]] = []
    for inst in universe.all_instruments():
        if inst["type"] not in ("stock", "etf"):
            continue
        h = hash32(inst["symbol"])
        if h % 2 != 0:
            continue
        off = (h % 15) + 1
        rows.append({
            "symbol": inst["symbol"], "name": inst["name"], "exchange": inst["exchange"], "currency": inst["currency"],
            "date": (today + timedelta(days=off)).isoformat(),
            "consensusEps": round(inst["pe"] / 20.0 + 0.31 * (h % 40) / 10.0, 2),
            "revenueGrowth": round(inst["epsGrowth"], 1),
            "confidence": 40 + (h % 45),
        })
    return {"calendar": sorted(rows, key=lambda r: r["date"])}


def ipos() -> Dict[str, Any]:
    """IPO calendar from a fixed board covering IN and US listings."""
    today = datetime.now(timezone.utc).date()
    rows: List[Dict[str, Any]] = []
    for i, ipo in enumerate(_IPO_POOL):
        h = hash32(ipo["symbol"])
        rows.append({
            **ipo,
            "openDate": (today + timedelta(days=i * 3 + 1)).isoformat(),
            "closeDate": (today + timedelta(days=i * 3 + 3)).isoformat(),
            "listingDate": (today + timedelta(days=i * 3 + 6)).isoformat(),
            "subscribers": 3 + (h % 120),
            "status": "OPEN" if i < 2 else "UPCOMING",
        })
    return {"calendar": rows}
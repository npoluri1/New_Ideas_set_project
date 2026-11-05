"""
Screener engine with prebuilt watchlists and filters (moomoo/Kite screeners).
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/screener.py
# Purpose: Filter the global universe by region/type/metrics and produce prebuilt screens
# (gainers, most-active, oversold, high dividend, large-cap) for the screener UI.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

from typing import Any, Dict, List, Optional

from src.broker import engine, universe

PREBUILT = [
    {"id": "gainers", "name": "Top Gainers", "filters": {"sort": "changePct", "order": "desc", "limit": 15}},
    {"id": "losers", "name": "Top Losers", "filters": {"sort": "changePct", "order": "asc", "limit": 15}},
    {"id": "most-active", "name": "Most Active", "filters": {"sort": "volume", "order": "desc", "limit": 15}},
    {"id": "oversold", "name": "RSI Oversold", "filters": {"rsiMax": 35, "limit": 15}},
    {"id": "dividends", "name": "High Dividend Yield", "filters": {"dividendYieldMin": 2.5, "limit": 15}},
    {"id": "growth", "name": "High EPS Growth", "filters": {"epsGrowthMin": 10.0, "limit": 15}},
    {"id": "india-large", "name": "India Large Caps", "filters": {"region": "apac", "country": "IN", "type": "stock", "limit": 15}},
    {"id": "us-tech", "name": "US Tech", "filters": {"country": "US", "sector": "Technology", "limit": 15}},
    {"id": "sg-blue", "name": "Singapore Blue Chips", "filters": {"country": "SG", "limit": 10}},
]


def list_prebuilt() -> List[Dict[str, Any]]:
    return PREBUILT


# Purpose: Run the filter + sort pipeline. Each row carries live quote fields plus the
# synthetic fundamentals, matching the shape the frontend table renders.
def run(filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    f = filters or {}
    limit = int(f.get("limit", 100))
    rows: List[Dict[str, Any]] = []
    for inst in universe.all_instruments():
        if f.get("region") and inst["region"] != f["region"]:
            continue
        if f.get("country") and inst["country"] != f["country"]:
            continue
        if f.get("exchange") and inst["exchange"] != f["exchange"]:
            continue
        if f.get("type") and inst["type"] != f["type"]:
            continue
        if f.get("sector") and inst["sector"] != f["sector"]:
            continue
        if f.get("currency") and inst["currency"] != f["currency"]:
            continue
        if f.get("peMax") is not None and inst["pe"] > f["peMax"]:
            continue
        if f.get("peMin") is not None and inst["pe"] < f["peMin"]:
            continue
        if f.get("epsGrowthMin") is not None and inst["epsGrowth"] < f["epsGrowthMin"]:
            continue
        if f.get("dividendYieldMin") is not None and inst["dividendYield"] < f["dividendYieldMin"]:
            continue
        if f.get("rsiMax") is not None and inst["rsi"] > f["rsiMax"]:
            continue
        if f.get("rsiMin") is not None and inst["rsi"] < f["rsiMin"]:
            continue
        q = engine.quote(inst["symbol"])
        rows.append({**inst, **q})

    sort_key = f.get("sort")
    if sort_key and rows:
        reverse = str(f.get("order", "desc")).lower() == "desc"
        rows.sort(key=lambda r: r.get(sort_key, 0) or 0, reverse=reverse)
    rows = rows[:limit]
    return {"total": len(rows), "rows": rows}
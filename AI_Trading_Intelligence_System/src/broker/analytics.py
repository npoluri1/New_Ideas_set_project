"""
Portfolio analytics: allocation, P&L, performance and rebalancing (moomoo/IBKR analytics).
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/analytics.py
# Purpose: Compute summary stats over holdings/positions — asset-class, regional and
# currency allocation, unrealized P&L, simple performance, and a rebalance suggestion
# engine that nudges weights toward targets (moomoo/IBKR portfolio-analytics style).
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

from typing import Any, Dict, List

from src.broker import engine, margin, universe
from src.broker.engine import BROKER


def portfolio() -> Dict[str, Any]:
    """Full analytics payload: holdings with P&L, allocations, performance, rebalance ideas."""
    cash = margin.usd_value_cash(BROKER)
    holdings_val = 0.0
    allocation: Dict[str, Dict[str, float]] = {}   # group -> usd value
    asset_class: Dict[str, float] = {}
    region: Dict[str, float] = {}
    h_rows: List[Dict[str, Any]] = []
    for sym, h in BROKER.holdings.items():
        q = engine.quote(sym)
        val = h["qty"] * q["last"] * margin.fx_to_usd(h["currency"])
        cost = h["qty"] * h["avgCost"] * margin.fx_to_usd(h["currency"])
        pnl = val - cost
        pnl_pct = pnl / cost * 100 if cost else 0.0
        inst = universe.instrument(sym)
        asset_class[inst["type"]] = asset_class.get(inst["type"], 0.0) + val
        region[inst["region"]] = region.get(inst["region"], 0.0) + val
        if inst["type"] not in allocation:
            allocation[inst["type"]] = {"usd": 0.0}
        allocation[inst["type"]]["usd"] += val
        holdings_val += val
        h_rows.append({
            "symbol": sym, "name": h["name"], "qty": h["qty"], "avgCost": h["avgCost"], "last": q["last"],
            "currency": h["currency"], "marketValue": round(val, 2), "cost": round(cost, 2),
            "pnl": round(pnl, 2), "pnlPct": round(pnl_pct, 2),
            "assetClass": inst["type"], "region": inst["region"],
        })
    total = cash + holdings_val

    pos_rows = [{"symbol": p["symbol"], "qty": p["qty"], "avgPrice": p["avgPrice"], "last": p["last"], "mtm": round(p["qty"] * p["last"] * p["fx"], 2), "segment": p.get("segment", "CNC")} for p in BROKER.positions.values()]

    return {
        "totalValue": round(total, 2),
        "cashUsd": round(cash, 2),
        "holdingsValue": round(holdings_val, 2),
        "allocations": {k: round(v["usd"], 2) for k, v in allocation.items()},
        "assetClass": {k: round(v, 2) for k, v in asset_class.items()},
        "region": {k: round(v, 2) for k, v in region.items()},
        "currencyExposure": {k: round(v, 2) for k, v in asset_class.items()},
        "holdings": h_rows,
        "positions": pos_rows,
        "performance": {"dayChangePct": round(sum((q["last"] / p["avgPrice"] - 1) * 100 for p in BROKER.positions.values() for q in [engine.quote(p["symbol"])]) / max(len(BROKER.positions), 1), 2) if BROKER.positions else 0.0,
                        "totalReturn": round((total - 100000.0) / 100000.0 * 100, 2)},
        "rebalance": _rebalance(h_rows, total),
    }


def _rebalance(h_rows: List[Dict[str, Any]], total: float) -> List[Dict[str, Any]]:
    """
    Suggest rebalances: compare current asset-class weight to target weights and flag
    drifted classes with an order-of-magnitude adjustment suggestion.
    """
    target = {"stock": 0.6, "etf": 0.25, "commodity": 0.05, "crypto": 0.05, "forex": 0.05}
    by_class: Dict[str, float] = {}
    for r in h_rows:
        by_class[r["assetClass"]] = by_class.get(r["assetClass"], 0.0) + r["marketValue"]
    suggestions: List[Dict[str, Any]] = []
    for cls, tgt in target.items():
        cur_weight = by_class.get(cls, 0.0) / total if total else 0.0
        drift = cur_weight - tgt
        if abs(drift) > 0.02:
            suggestions.append({
                "assetClass": cls,
                "current": round(cur_weight, 3),
                "target": tgt,
                "drift": round(drift, 3),
                "action": "BUY to raise weight" if drift < 0 else "SELL to trim weight",
                "amountUsd": round(abs(drift) * total, 2),
            })
    return suggestions
"""
Watchlist and price-alert services (moomoo/Kite/IBKR alerts).
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/alerts.py
# Purpose: Manage named watchlists and price-alert rules; evaluate alert triggers against
# the simulated quote stream (above/below price moves) like the mobile apps do.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from src.broker import engine
from src.broker.engine import BROKER


def watchlist_names() -> List[str]:
    return list(BROKER.watchlists.keys())


def watchlists() -> Dict[str, Any]:
    """All watchlists with live quotes for each contained symbol."""
    out: Dict[str, Any] = {}
    for name, symbols in BROKER.watchlists.items():
        rows = []
        for s in symbols:
            try:
                q = engine.quote(s)
                rows.append({"symbol": s, "name": q["name"], "last": q["last"], "changePct": q["changePct"], "currency": q["currency"], "exchange": q["exchange"]})
            except Exception:
                rows.append({"symbol": s, "name": s, "last": 0, "changePct": 0, "currency": "USD", "exchange": "-"})
        out[name] = {"symbols": symbols, "quotes": rows}
    return out


def create_watchlist(name: str) -> Dict[str, Any]:
    if not name.strip():
        raise ValueError("watchlist name required")
    if name in BROKER.watchlists:
        raise ValueError(f"watchlist '{name}' exists")
    BROKER.watchlists[name] = []
    return {"name": name, "symbols": []}


def add_to_watchlist(name: str, symbol: str) -> Dict[str, Any]:
    if name not in BROKER.watchlists:
        raise ValueError(f"no watchlist '{name}'")
    if symbol not in BROKER.watchlists[name]:
        BROKER.watchlists[name].append(symbol)
    return {"name": name, "symbols": BROKER.watchlists[name]}


def remove_from_watchlist(name: str, symbol: str) -> Dict[str, Any]:
    if name not in BROKER.watchlists:
        raise ValueError(f"no watchlist '{name}'")
    if symbol in BROKER.watchlists[name]:
        BROKER.watchlists[name].remove(symbol)
    return {"name": name, "symbols": BROKER.watchlists[name]}


def delete_watchlist(name: str) -> Dict[str, Any]:
    if name not in BROKER.watchlists:
        raise ValueError(f"no watchlist '{name}'")
    del BROKER.watchlists[name]
    return {"deleted": name}


# ---------------------------------------------------------------------------
# Price alerts
# ---------------------------------------------------------------------------

def list_alerts() -> List[Dict[str, Any]]:
    return list(reversed(BROKER.alerts))


def create_alert(symbol: str, condition: str, price: float, note: str = "") -> Dict[str, Any]:
    if condition not in ("above", "below"):
        raise ValueError("condition must be above or below")
    if price <= 0:
        raise ValueError("price must be positive")
    q = engine.quote(symbol)
    alert = {
        "id": str(uuid4()),
        "symbol": symbol,
        "condition": condition,
        "price": price,
        "note": note or f"{symbol} {condition} {price}",
        "last": q["last"],
        "status": "ARMED",
        "createdAt": datetime.now(timezone.utc).isoformat(),
        "triggeredAt": None,
    }
    BROKER.alerts.append(alert)
    return alert


def check_alerts() -> Dict[str, Any]:
    """Advance the simulated price, evaluate armed alerts, return any newly triggered."""
    triggered: List[Dict[str, Any]] = []
    for alert in BROKER.alerts:
        if alert["status"] != "ARMED":
            continue
        q = engine.quote(alert["symbol"])
        alert["last"] = q["last"]
        hit = q["last"] >= alert["price"] if alert["condition"] == "above" else q["last"] <= alert["price"]
        if hit:
            alert["status"] = "TRIGGERED"
            alert["triggeredAt"] = datetime.now(timezone.utc).isoformat()
            triggered.append(alert)
    return {"checked": len(BROKER.alerts), "triggered": triggered}


def delete_alert(alert_id: str) -> Dict[str, Any]:
    for a in BROKER.alerts:
        if a["id"] == alert_id:
            BROKER.alerts.remove(a)
            return {"deleted": alert_id}
    raise ValueError(f"no alert {alert_id}")


def arm_alert(alert_id: str) -> Dict[str, Any]:
    for a in BROKER.alerts:
        if a["id"] == alert_id:
            a["status"] = "ARMED"
            a["triggeredAt"] = None
            return a
    raise ValueError(f"no alert {alert_id}")
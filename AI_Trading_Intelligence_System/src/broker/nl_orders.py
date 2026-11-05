"""
Natural-language conditional orders — "trade via conversation".

Implements the AGI-table "Natural Language Trading" feature in a paper-safe way:
  • Parse plain-English rules like:
      "buy 100 AAPL if RSI drops below 30"
      "sell 50 TSLA when price rises above 250"
      "buy 10 MSFT if price falls below 400 within 5 days"
  • Arm them as monitored conditions (persisted in the broker state)
  • A single evaluate() pass checks every armed rule against the live quote/engine
    and fills qualifying orders through the existing paper order pipeline
  • Rules expire by TTL (default 5 sessions) so nothing lingers forever

Grammar (case-insensitive):
    (buy|sell) <qty> <SYMBOL> (if|when|whenever) price|rsi (rises|drops|falls)? (above|below) <number> [within <n> days]
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/nl_orders.py
# Purpose: Conversational order rules: parse, arm, evaluate, and fill conditional paper
# orders from plain English. Wired into the AI chat tool "conditional_order" and
# /broker/nl-orders endpoints.
# Execution guide: regex parser first, then the armed-rule store, then evaluate()/arm().
from __future__ import annotations

import re
import time
import uuid
from typing import Any, Dict, List, Optional

from src.broker import engine, orders, universe
from src.broker.engine import BROKER

_RULE_RE = re.compile(
    r"(?P<side>buy|sell)\s+(?P<qty>\d+(?:\.\d+)?)\s+"
    r"(?P<symbol>[A-Z]{1,6}(?:[.-][A-Z0-9]{1,6})?)\s+"
    r"(?:if|when|whenever)\s+"
    r"(?:(?:the\s+)?(?P<metric>price|rsi)\s+)?"
    r"(?P<dirw>rises?|drops?|falls?|goes\s+above|goes\s+below|above|below|hits?|reaches?|touches?)\s+"
    r"(?P<dirw2>above|below)?\s*"
    r"(?P<level>\d+(?:\.\d+)?)"
    r"(?:\s*(?:%|pct(?:ent)?)?)?"
    r"(?:\s+within\s+(?P<ttl>\d+)\s*(?:days?|sessions?|d))?",
    re.IGNORECASE,
)

# Armed rules live on the broker state so engine.reset_state() clears them in tests too.
if not hasattr(BROKER, "nl_rules"):
    BROKER.nl_rules = {}  # type: ignore[attr-defined]


# Purpose: Normalize the parsed direction words into a clean comparator: 'above'|'below'
# and whether RSI was requested (price by default).
def _normalize(m: re.Match) -> Optional[Dict[str, Any]]:
    d = m.groupdict()
    symbol = d["symbol"].upper()
    if not universe.has(symbol):
        return None
    dirw = (d.get("dirw") or "").lower() + " " + (d.get("dirw2") or "").lower()
    above = ("above" in dirw) or ("rise" in dirw) or ("hit" in dirw) or ("reach" in dirw) or ("touch" in dirw)
    below = ("below" in dirw) or ("drop" in dirw) or ("fall" in dirw)
    if not (above or below):
        return None
    metric = (d.get("metric") or "price").lower()
    return {
        "side": d["side"].lower(),
        "qty": float(d["qty"]),
        "symbol": symbol,
        "metric": metric,
        "direction": "above" if above else "below",
        "level": float(d["level"]),
        "ttlDays": int(d.get("ttl") or 5),
    }


# Purpose: Parse a natural-language rule; returns a dict or None if unparseable/unknown symbol.
def parse_rule(text: str) -> Optional[Dict[str, Any]]:
    m = _RULE_RE.search(text or "")
    return _normalize(m) if m else None


# Purpose: Arm a rule: store it with metadata and return the confirmation payload.
def arm_rule(parsed: Dict[str, Any], note: str = "") -> Dict[str, Any]:
    rule_id = "nl_" + uuid.uuid4().hex[:8]
    rule = {
        **parsed,
        "id": rule_id,
        "armed": True,
        "createdAt": int(time.time() * 1000),
        "expiresAt": int(time.time() * 1000) + parsed["ttlDays"] * 86_400_000,
        "note": note,
        "triggered": False,
    }
    BROKER.nl_rules[rule_id] = rule  # type: ignore[attr-defined]
    return rule


# Purpose: Evaluate one rule against the live quote; returns (should_fire, current_value).
def _check(rule: Dict[str, Any]) -> (bool, float):  # type: ignore[name-defined]
    q = engine.quote(rule["symbol"])
    if rule["metric"] == "rsi":
        fund = universe.fundamentals(universe.instrument(rule["symbol"]))
        value = float(fund.get("rsi", 50.0) or 50.0)
    else:
        value = float(q["last"])
    if rule["direction"] == "below":
        return value <= rule["level"], value
    return value >= rule["level"], value


# Purpose: Evaluate all armed rules; fire qualifying ones through the paper order pipeline
# and return a summary the chat/endpoint can render.
def evaluate() -> Dict[str, Any]:
    now_ms = int(time.time() * 1000)
    fired: List[Dict[str, Any]] = []
    expired: List[str] = []
    checked = 0

    for rule in list(BROKER.nl_rules.values()):  # type: ignore[attr-defined]
        if not rule.get("armed"):
            continue
        rid = rule["id"]
        if now_ms > rule["expiresAt"]:
            BROKER.nl_rules[rid]["armed"] = False  # type: ignore[attr-defined]
            expired.append(rid)
            continue

        try:
            should, value = _check(rule)
        except Exception:
            continue
        checked += 1
        if not should:
            continue

        # Fire through the governed paper pipeline (validates margin, lot, shorting).
        try:
            res = orders.place_order(
                symbol=rule["symbol"], qty=rule["qty"], side=rule["side"],
                order_type="market", price=0.0, stop_price=0.0, tif="DAY",
                segment="CNC" if rule["side"] == "buy" else "MIS",
            )
            outcome = {"ok": bool(res.get("ok")), "detail": res.get("status", ""), "orderId": res.get("orderId")}
        except Exception as e:
            outcome = {"ok": False, "detail": str(e), "orderId": None}

        BROKER.nl_rules[rid]["triggered"] = True  # type: ignore[attr-defined]
        BROKER.nl_rules[rid]["armed"] = False  # type: ignore[attr-defined]
        fired.append({
            "id": rid, "rule": rule, "observedValue": round(value, 2), "outcome": outcome,
        })

    return {"checked": checked, "fired": fired, "expired": expired}


# Purpose: List armed (and recent) rules for the UI/history.
def list_rules(active_only: bool = False) -> List[Dict[str, Any]]:
    rules = list(BROKER.nl_rules.values())  # type: ignore[attr-defined]
    if active_only:
        rules = [r for r in rules if r.get("armed")]
    return sorted(rules, key=lambda r: -r["createdAt"])


# Purpose: Disarm/delete a rule by id.
def cancel_rule(rule_id: str) -> Dict[str, Any]:
    rule = BROKER.nl_rules.pop(rule_id, None)  # type: ignore[attr-defined]
    if not rule:
        raise ValueError(f"Unknown rule: {rule_id}")
    return {"cancelled": True, "id": rule_id, "rule": rule}

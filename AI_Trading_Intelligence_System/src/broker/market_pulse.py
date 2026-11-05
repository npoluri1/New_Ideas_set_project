"""
MarketPulse — the app's dynamic real-time core.

One rolling engine, recomputed every tick, that turns the paper market's raw
tape into a streaming Situational picture:
  * order-flow toxicity (VPIN-style) from the live Level-2 book — wall / spoof /
    iceberg / liquidity-flip detectors (the "Monitor order book imbalance" prompt)
  * cross-venue arbitrage scanner over a 5-venue synthetic microstructure — net
    edge after fees+slippage, executable sizes, confidence scores (the
    "real-time arbitrage scanner" prompt)
  * live risk-frame recomputed every second (VaR / band / breaches) so the
    dashboard reacts within a tick, not a page load (the "real-time risk
    dashboard" prompt)
  * rolling print tape + threshold alert log

Everything is deterministic-seeded per (symbol, venue) so frames are stable
across recomputes for the same book state, but the underlying quotes drift —
so the stream is live, not canned.
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/market_pulse.py
# Purpose: Compute the 1-second market pulse: order-flow imbalance/toxicity,
# cross-venue arbitrage, live risk frame, rolling tape, and pulse alerts.
# Execution guide: venue model first, then per-symbol book analysis, then the
# portfolio risk frame, then the alert evaluator, and finally the frame builder.
from __future__ import annotations

import hashlib
import time
from typing import Any, Dict, List, Optional

from src.broker import engine, risk_analytics

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

PULSE_SYMBOLS = ["AAPL", "NVDA", "TSLA", "MSFT", "RELIANCE", "INFY", "DBS", "BTC-USD"]
VENUES = ["NYSE", "NASDAQ", "ARCA", "IEX", "BATS"]
FEE_BPS = 2.0          # round-trip fee assumption per venue arb
SLIPPAGE_BPS = 1.5     # expected slippage walking the book
ALERT_COOLDOWN_S = 8.0 # per (kind, symbol) alert dedup window
TAPE_MAX = 40

# ---------------------------------------------------------------------------
# Deterministic venue microstructure (stable per symbol+venue, drifts with quote)
# ---------------------------------------------------------------------------

def _h32(key: str) -> int:
    return int(hashlib.md5(key.encode()).hexdigest()[:8], 16)


# Purpose: Define the function `_venues_for` and its public responsibility.
# Important: Venue set is stable per symbol so arb edges don't flicker on/off
# frame to frame; edges move with prices instead.
def _venues_for(symbol: str) -> List[str]:
    if symbol.endswith("-USD") or symbol in ("XAU", "XAG"):
        return ["BINANCE", "COINBASE", "OKX", "DERIBIT", "KRAKEN"]
    return VENUES


# ---------------------------------------------------------------------------
# Order-flow analysis (VPIN-style toxicity from the L2 book)
# ---------------------------------------------------------------------------

# Purpose: Define the function `_order_flow` and its public responsibility.
# Important: Returns the imbalance/toxicity block consumed by both the WS frame
# and the /broker/pulse REST snapshot; keep keys stable for the UI.
def _order_flow(symbol: str) -> Dict[str, Any]:
    try:
        book = engine.depth(symbol, levels=10)
    except Exception:
        return {"symbol": symbol}
    levels = book.get("levels", [])
    bid_vol = sum(l["bidQty"] for l in levels)
    ask_vol = sum(l["askQty"] for l in levels)
    total = max(bid_vol + ask_vol, 1)
    imb = (bid_vol - ask_vol) / total          # +1 = all bids, -1 = all asks
    spread_bps = book.get("spread", 0.0) / max(book["levels"][0]["bid"], 1e-9) * 1e4

    q = engine.quote(symbol, advance=False)
    last = float(q["last"])
    # Bucket classification: signed volume proxy per level (VPIN buckets)
    bid_bulk = max(l["bidQty"] for l in levels)
    ask_bulk = max(l["askQty"] for l in levels)
    # Wall = top level >> average depth; spoof = big far level vs small near;
    # iceberg = displayed size tiny vs typical venue lot.
    near_bid, far_bid = levels[0]["bidQty"], levels[-1]["bidQty"]
    near_ask, far_ask = levels[0]["askQty"], levels[-1]["askQty"]
    flags: List[Dict[str, Any]] = []
    if bid_bulk > 2.2 * (bid_vol / max(len(levels), 1)):
        flags.append({"kind": "wall", "side": "bid", "detail": f"bid wall {bid_bulk:,} @ {levels[0]['bid']}"})
    if ask_bulk > 2.2 * (ask_vol / max(len(levels), 1)):
        flags.append({"kind": "wall", "side": "ask", "detail": f"ask wall {ask_bulk:,} @ {levels[0]['ask']}"})
    if far_bid > 2.5 * max(near_bid, 1):
        flags.append({"kind": "spoof", "side": "bid", "detail": f"deep bid {far_bid:,} vs top {near_bid:,}"})
    if far_ask > 2.5 * max(near_ask, 1):
        flags.append({"kind": "spoof", "side": "ask", "detail": "deep ask vs thin top"})
    if near_bid < 0.25 * (bid_vol / max(len(levels), 1)) or near_ask < 0.25 * (ask_vol / max(len(levels), 1)):
        flags.append({"kind": "iceberg", "side": "both", "detail": "thin displayed top vs deep book"})
    if abs(imb) > 0.55:
        flags.append({"kind": "imbalance", "side": "bid" if imb > 0 else "ask",
                      "detail": f"order book {imb:+.0%} skewed"})

    # Toxicity: how much of the book is one-sided + how wide the spread is,
    # normalized to 0..1 (VPIN-inspired probability of informed flow).
    toxicity = max(0.0, min(1.0, 0.5 * abs(imb) + min(spread_bps / 40.0, 0.5)))
    # Fair value = volume-weighted midpoint of the book.
    mid = (levels[0]["bid"] * ask_vol + levels[0]["ask"] * bid_vol) / total
    edge_bps = (mid - last) / max(last, 1e-9) * 1e4

    return {
        "symbol": symbol,
        "last": round(last, 4),
        "imbalance": round(imb, 3),
        "spreadBps": round(spread_bps, 2),
        "toxicity": round(toxicity, 3),
        "vwapMid": round(mid, 4),
        "edgeBps": round(edge_bps, 2),
        "flags": flags,
        "bidVol": bid_vol,
        "askVol": ask_vol,
    }


# ---------------------------------------------------------------------------
# Cross-venue arbitrage scanner
# ---------------------------------------------------------------------------

# Purpose: Define the function `_venue_price` and its public responsibility.
# Important: Deterministic per (symbol, venue, integer price tick) so quotes
# across venues differ realistically but don't jitter within the same book state.
def _venue_price(symbol: str, venue: str, last: float, tick_i: int) -> float:
    h = _h32(f"{symbol}:{venue}")
    venue_bps = ((h % 31) - 15)                      # venue-specific skew in [-15, +15] bps
    drift = (((h >> 8) % 9) - 4) * 0.4               # small static drift term
    phase = ((tick_i + (h % 7)) % 11 - 5) * 0.6      # slow rotation with the tape
    px = last * (1 + (venue_bps + drift + phase) / 1e4)
    return round(px, 6 if last < 5 else 4)


def _arbitrage(symbol: str, last: float, tick_i: int) -> Dict[str, Any]:
    venues = _venues_for(symbol)
    quotes = []
    for v in venues:
        h = _h32(f"{symbol}:{v}")
        size_lots = 200 + (h % 1800)                 # executable size at that venue
        quotes.append({"venue": v, "price": _venue_price(symbol, v, last, tick_i), "size": size_lots})
    bids = sorted(quotes, key=lambda q: -q["price"])  # best bid = highest
    asks = sorted(quotes, key=lambda q: q["price"])   # best ask = lowest
    best_bid, best_ask = bids[0], asks[0]
    gross_bps = (best_bid["price"] - best_ask["price"]) / max(best_ask["price"], 1e-9) * 1e4
    net_bps = gross_bps - FEE_BPS - SLIPPAGE_BPS
    size = min(best_bid["size"], best_ask["size"])
    return {
        "symbol": symbol,
        "venues": len(venues),
        "bestBid": {"venue": best_bid["venue"], "price": best_bid["price"]},
        "bestAsk": {"venue": best_ask["venue"], "price": best_ask["price"]},
        "grossBps": round(gross_bps, 2),
        "netBps": round(net_bps, 2),
        "executableSize": size,
        "confidence": round(max(0.0, min(0.99, 0.35 + abs(net_bps) / 25.0)), 2),
        "profitable": net_bps > 0,
    }


# ---------------------------------------------------------------------------
# Live risk frame (recomputed every second — breaches surface within a tick)
# ---------------------------------------------------------------------------

def _risk_frame() -> Dict[str, Any]:
    try:
        r = risk_analytics.risk_report()
    except Exception:
        return {"riskScore": None, "riskBand": "UNKNOWN", "breaches": []}
    band = str(r.get("riskBand", "UNKNOWN")).upper()
    score = r.get("riskScore")
    breaches: List[Dict[str, Any]] = []
    var95 = (r.get("var") or {}).get("p95")
    es = (r.get("expectedShortfall") or {}).get("p95")
    if isinstance(var95, (int, float)) and var95 > 8.0:
        breaches.append({"kind": "VAR", "level": "warn", "detail": f"VaR95 {var95:.1f}% above 8% limit"})
    if isinstance(es, (int, float)) and es > 11.0:
        breaches.append({"kind": "ES", "level": "warn", "detail": f"Expected shortfall {es:.1f}% above 11% limit"})
    conc = r.get("concentration") or {}
    hhi = conc.get("herfindahl") or conc.get("hhi")
    if isinstance(hhi, (int, float)) and hhi > 0.45:
        breaches.append({"kind": "CONCENTRATION", "level": "warn", "detail": f"HHI {hhi:.2f} above 0.45 limit"})
    if band in ("HIGH", "EXTREME"):
        breaches.append({"kind": "BAND", "level": "critical" if band == "EXTREME" else "warn",
                         "detail": f"risk band {band} (score {score})"})
    return {"riskScore": score, "riskBand": band, "var95": var95, "breaches": breaches}


# ---------------------------------------------------------------------------
# Alert evaluator (deduped, cooldown per kind+symbol)
# ---------------------------------------------------------------------------

_last_alert: Dict[str, float] = {}


def _maybe_alert(kind: str, symbol: str, level: str, detail: str, alerts: List[Dict[str, Any]]) -> None:
    now = time.time()
    key = f"{kind}:{symbol}"
    if now - _last_alert.get(key, 0) < ALERT_COOLDOWN_S:
        return
    _last_alert[key] = now
    alerts.append({"ts": int(now * 1000), "kind": kind, "symbol": symbol,
                   "level": level, "detail": detail})


# ---------------------------------------------------------------------------
# Frame builder — the single object streamed over /ws/market-pulse
# ---------------------------------------------------------------------------

_tape: List[Dict[str, Any]] = []
_tick_i = 0


# Purpose: Define the function `build_frame` and its public responsibility.
# Important: This is the ONLY payload shape the /ws/market-pulse endpoint sends
# and the frontend renders; keep field names stable.
def build_frame() -> Dict[str, Any]:
    global _tick_i
    _tick_i += 1
    flows: List[Dict[str, Any]] = []
    arbs: List[Dict[str, Any]] = []
    alerts: List[Dict[str, Any]] = []
    for sym in PULSE_SYMBOLS:
        try:
            flow = _order_flow(sym)
        except Exception:
            continue
        if "imbalance" not in flow:
            continue
        flows.append(flow)
        arb = _arbitrage(sym, flow["last"], _tick_i)
        arbs.append(arb)
        # Alerts from flow + arb + risk
        if flow["toxicity"] > 0.55:
            _maybe_alert("TOXIC_FLOW", sym, "warn", f"toxicity {flow['toxicity']:.0%} — informed flow likely", alerts)
        for f in flow["flags"]:
            if f["kind"] in ("wall", "spoof", "imbalance"):
                _maybe_alert(f["kind"].upper(), sym, "info", f["detail"], alerts)
        if arb["profitable"] and arb["netBps"] > 3.0:
            _maybe_alert("ARB", sym, "info",
                         f"{arb['bestBid']['venue']}→{arb['bestAsk']['venue']} net {arb['netBps']:+.1f} bps · size {arb['executableSize']:,}",
                         alerts)
    rf = _risk_frame()
    for b in rf["breaches"]:
        _maybe_alert(f"RISK_{b['kind']}", "PORTFOLIO", b["level"], b["detail"], alerts)

    # Rolling print tape (one row per symbol per frame)
    for f in flows:
        _tape.append({"ts": int(time.time() * 1000), "symbol": f["symbol"], "last": f["last"],
                      "imbalance": f["imbalance"]})
    del _tape[:-TAPE_MAX]

    toxic = max(flows, key=lambda f: f["toxicity"], default=None)
    best_arb = max(arbs, key=lambda a: a["netBps"], default=None)
    return {
        "type": "pulse",
        "ts": int(time.time() * 1000),
        "seq": _tick_i,
        "computeMs": None,  # filled by the endpoint
        "flows": flows,
        "arbitrage": arbs,
        "risk": rf,
        "alerts": alerts,
        "tape": list(reversed(_tape[-12:])),
        "headline": {
            "mostToxic": {"symbol": toxic["symbol"], "toxicity": toxic["toxicity"]} if toxic else None,
            "bestArb": {"symbol": best_arb["symbol"], "netBps": best_arb["netBps"],
                        "route": f"{best_arb['bestBid']['venue']}→{best_arb['bestAsk']['venue']}"} if best_arb else None,
        },
    }


def snapshot() -> Dict[str, Any]:
    """REST-friendly one-shot pulse (same shape as the WS frame minus the type field)."""
    frame = build_frame()
    frame.pop("type", None)
    return frame


def reset_pulse() -> None:
    """Clear rolling state (tape + alert cooldowns) — used by tests and resets."""
    global _tick_i
    _tape.clear()
    _last_alert.clear()
    _tick_i = 0

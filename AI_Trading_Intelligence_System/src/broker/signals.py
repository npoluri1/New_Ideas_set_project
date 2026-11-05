"""
Consensus Signals Engine — real-time BUY/SELL/HOLD suggestions.

Fuses five independent evidence sources into one ranked recommendation list:
  1. Companies data   — synthetic fundamentals from the broker universe (P/E, growth,
                        dividend yield, RSI screen rows, shortable/borrow state)
  2. AI news          — per-symbol news sentiment from news_ai (day-seeded, deterministic)
  3. Technicals       — momentum/RSI/value scoring from the quote+depth engines
  4. Senior brokers   — weighted analyst personas (exchange desks) each with a house view
                        derived from fundamentals + sentiment + their risk style
  5. Go tick engine   — live tick-level momentum signals from tickcore (:9191)

Optional 6th source: live Yahoo Finance quotes for US-listed symbols via the existing
data-provider manager (adds real momentum context when the network allows).

Output: one Signal dict per symbol with a -1..1 composite score, side, strength, target,
stop, per-source breakdown, and named analyst opinions. Fully offline-capable.
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/signals.py
# Purpose: Multi-source consensus BUY/SELL/HOLD engine used by /broker/signals/* and the
# Live Signals UI: deterministic scoring, explainable reasons, ranked output.
# Execution guide: imports/configuration load first, persona table next, then scoring
# helpers, then the public generate_signals()/consensus_for_symbol() entry points.
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from src.broker import engine, news_ai, screener, universe
from src.broker.hashutil import hash32

# ── Senior broker personas ──────────────────────────────────────────────────
# Each persona is a "senior broker desk" with its own weighting style. Their house view
# is computed from the same evidence but weighted by their style, so the consensus panel
# behaves like a research desk with value / momentum / income / risk-book biases.
BROKER_PERSONAS: List[Dict[str, Any]] = [
    {
        "name": "Morgan Value Desk",
        "style": "VALUE",
        "weight": 0.30,
        "desc": "Deep-value book: cheap P/E, dividends, sells froth",
    },
    {
        "name": "Apex Momentum Partners",
        "style": "MOMENTUM",
        "weight": 0.30,
        "desc": "Momentum desk: rides strength, cuts weakness fast",
    },
    {
        "name": "Helios Income Advisory",
        "style": "INCOME",
        "weight": 0.20,
        "desc": "Income advisory: yield stability over price action",
    },
    {
        "name": "Sentinel Risk Advisory",
        "style": "RISK",
        "weight": 0.20,
        "desc": "Risk book: downside protection and positioning quality",
    },
]

_BUY_THRESHOLD = 0.15


# Purpose: Technical evidence (momentum + RSI + value distance) for one symbol as a
# -1..1 score with reasons, from the deterministic quote engine.
def _technical_score(symbol: str, fundamentals: Dict[str, Any]) -> Dict[str, Any]:
    q = engine.quote(symbol)
    reasons: List[str] = []
    score = 0.0

    rsi = float(fundamentals.get("rsi", 50.0) or 50.0)
    if rsi >= 70.0:
        score -= 0.2
        reasons.append(f"RSI {rsi:.0f} overbought")
    elif rsi <= 30.0:
        score += 0.25
        reasons.append(f"RSI {rsi:.0f} oversold")
    elif rsi > 55.0:
        score += 0.1
        reasons.append(f"RSI {rsi:.0f} bullish zone")
    elif rsi < 45.0:
        score -= 0.1
        reasons.append(f"RSI {rsi:.0f} bearish zone")

    chg = float(q.get("changePct", 0.0) or 0.0)
    if chg >= 1.0:
        score += 0.2
        reasons.append(f"intraday +{chg:.2f}% momentum")
    elif chg <= -1.0:
        score -= 0.2
        reasons.append(f"intraday {chg:.2f}% pressure")

    # Position inside today's range: near highs = strength, near lows = either value or weakness.
    low, high, last = float(q.get("low", q["last"])), float(q.get("high", q["last"])), float(q["last"])
    if high > low:
        pos = (last - low) / (high - low)  # 0..1
        if pos >= 0.85:
            score += 0.1
            reasons.append("trading near session high")
        elif pos <= 0.15:
            score -= 0.1
            reasons.append("trading near session low")

    return {"score": max(-1.0, min(1.0, score)), "reasons": reasons, "quote": q}


# Purpose: Company-quality evidence (P/E vs growth, dividend support, borrow state).
def _fundamental_score(symbol: str, fundamentals: Dict[str, Any]) -> Dict[str, Any]:
    reasons: List[str] = []
    score = 0.0

    pe = fundamentals.get("pe")
    growth = fundamentals.get("epsGrowth")
    if isinstance(pe, (int, float)) and isinstance(growth, (int, float)) and pe > 0:
        # PEG-style: growth deserves multiple; < 1.5 is attractive, > 3 stretched.
        peg = pe / max(growth, 0.5)
        if peg < 1.5:
            score += 0.2
            reasons.append(f"attractive PEG {peg:.2f}")
        elif peg > 3.0:
            score -= 0.2
            reasons.append(f"rich valuation (PEG {peg:.2f})")

    dy = fundamentals.get("dividendYield")
    if isinstance(dy, (int, float)) and dy >= 3.0:
        score += 0.15
        reasons.append(f"dividend yield {dy:.1f}%")

    if fundamentals.get("shortable") and isinstance(growth, (int, float)) and growth < 0:
        score -= 0.1
        reasons.append("heavily shorted with negative growth")

    return {"score": max(-1.0, min(1.0, score)), "reasons": reasons}


# Purpose: News evidence — per-symbol AI sentiment, scaled and explained.
def _news_score(symbol: str) -> Dict[str, Any]:
    try:
        s = news_ai.symbol_sentiment(symbol)
        score = float(s.get("sentiment", 0.0) or 0.0)
        label = "positive" if score > 0.15 else ("negative" if score < -0.15 else "mixed")
        return {
            "score": max(-1.0, min(1.0, score)),
            "reasons": [f"news sentiment {score:+.2f} ({label})"],
        }
    except Exception:
        return {"score": 0.0, "reasons": []}


# Purpose: One persona's house view on a symbol, weighted by its desk style.
def _persona_vote(persona: Dict[str, Any], tech: float, fund: float, news: float) -> Dict[str, Any]:
    style = persona["style"]
    if style == "VALUE":
        raw = 0.6 * fund + 0.2 * tech + 0.2 * news
    elif style == "MOMENTUM":
        raw = 0.7 * tech + 0.15 * fund + 0.15 * news
    elif style == "INCOME":
        raw = 0.5 * fund + 0.2 * tech + 0.3 * news
    else:  # RISK
        # Risk desk leans contrarian on extremes: fades overbought froth.
        raw = 0.4 * fund + 0.35 * tech + 0.25 * news
    side = "BUY" if raw >= _BUY_THRESHOLD else ("SELL" if raw <= -_BUY_THRESHOLD else "HOLD")
    return {
        "broker": persona["name"],
        "style": style,
        "side": side,
        "conviction": round(abs(raw), 2),
        "note": persona["desc"],
    }


# Purpose: Build the full consensus record for one symbol (all sources + personas).
def consensus_for_symbol(symbol: str, go_signal: Optional[Dict[str, Any]] = None,
                         live_ctx: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    inst = universe.instrument(symbol)
    fundamentals = universe.fundamentals(inst)
    q = engine.quote(symbol)

    tech = _technical_score(symbol, fundamentals)
    fund = _fundamental_score(symbol, fundamentals)
    news = _news_score(symbol)

    # Weighted composite: technicals lead, fundamentals and news support.
    composite = 0.40 * tech["score"] + 0.35 * fund["score"] + 0.25 * news["score"]

    # Go engine signal (tick-level momentum) blended at 30% of the remaining weight.
    go_reason = None
    if go_signal:
        g = float(go_signal.get("score", 0.0) or 0.0)
        composite = 0.75 * composite + 0.25 * g
        if go_signal.get("side") in ("BUY", "SELL"):
            go_reason = f"tick engine {go_signal['side'].lower()} (score {g:+.2f})"

    # Optional live-market context from Yahoo (real momentum for US names).
    live_reason = None
    if live_ctx:
        lchg = float(live_ctx.get("changePct", 0.0) or 0.0)
        nudge = max(-0.1, min(0.1, lchg / 50.0))
        composite += nudge
        live_reason = f"live market {live_ctx.get('market', '')} {lchg:+.2f}%"

    composite = max(-1.0, min(1.0, composite))

    reasons = list(tech["reasons"]) + list(fund["reasons"]) + list(news["reasons"])
    if go_reason:
        reasons.append(go_reason)
    if live_reason:
        reasons.append(live_reason)

    side = "BUY" if composite >= _BUY_THRESHOLD else ("SELL" if composite <= -_BUY_THRESHOLD else "HOLD")

    personas = [_persona_vote(p, tech["score"], fund["score"], news["score"]) for p in BROKER_PERSONAS]
    buys = sum(1 for p in personas if p["side"] == "BUY")
    sells = sum(1 for p in personas if p["side"] == "SELL")

    last = float(q["last"])
    sig = {
        "symbol": symbol,
        "name": inst["name"],
        "country": inst["country"],
        "currency": inst["currency"],
        "side": side,
        "score": round(composite, 3),
        "strength": round(abs(composite), 3),
        "price": last,
        "changePct": float(q.get("changePct", 0.0)),
        "target": round(last * (1.04 if side == "BUY" else 0.96), 2) if side != "HOLD" else None,
        "stop": round(last * (0.97 if side == "BUY" else 1.03), 2) if side != "HOLD" else None,
        "reasons": reasons,
        "analystConsensus": {
            "buys": buys,
            "sells": sells,
            "holds": len(personas) - buys - sells,
            "label": f"{buys}/{len(personas)} desks bullish",
        },
        "analysts": personas,
        "fundamentals": {
            "pe": fundamentals.get("pe"),
            "epsGrowth": fundamentals.get("epsGrowth"),
            "divYield": fundamentals.get("dividendYield"),
            "rsi": fundamentals.get("rsi"),
        },
        "sources": ["technicals", "fundamentals", "news-ai", "broker-personas"]
                   + (["go-tickcore"] if go_signal else [])
                   + (["live-yahoo"] if live_ctx else []),
        "source": "python-consensus",
        "paper": True,
        "ts": int(time.time() * 1000),
    }
    return sig


# Purpose: Rank the whole board and return the top BUY / SELL / WATCH suggestions.
def generate_signals(limit: int = 12, side: Optional[str] = None,
                     include_go: bool = True, include_live: bool = True) -> Dict[str, Any]:
    started = time.time()

    go_map: Dict[str, Dict[str, Any]] = {}
    if include_go:
        go_map = _fetch_go_signals()
    live_map: Dict[str, Dict[str, Any]] = {}
    if include_live:
        live_map = _fetch_live_context()

    rows = screener.run({"limit": 0}) if hasattr(screener, "run") else {"rows": []}
    symbols = [r["symbol"] for r in rows.get("rows", [])] or [
        i["symbol"] for i in universe.all_instruments()
    ]

    signals: List[Dict[str, Any]] = []
    for sym in symbols:
        try:
            sig = consensus_for_symbol(sym, go_map.get(sym), live_map.get(sym))
            if sig:
                signals.append(sig)
        except KeyError:
            continue

    signals.sort(key=lambda s: s["score"], reverse=True)
    total = len(signals)
    buys = [s for s in signals if s["side"] == "BUY"]
    sells = [s for s in signals if s["side"] == "SELL"]
    holds = [s for s in signals if s["side"] == "HOLD"]

    if side and side.upper() in ("BUY", "SELL", "HOLD"):
        wanted = side.upper()
        picks = [s for s in signals if s["side"] == wanted]
    else:
        # Balanced top list: strongest longs, then strongest shorts, then top movers to watch.
        picks = buys[:limit] + sells[:max(2, limit // 3)] + holds[:3]

    return {
        "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + "Z",
        "latencyMs": round((time.time() - started) * 1000.0, 1),
        "scanned": total,
        "counts": {"buy": len(buys), "sell": len(sells), "hold": len(holds)},
        "sourcesActive": sorted({src for s in signals for src in s["sources"]}),
        "disclaimer": "Simulated paper-trading research — not investment advice. All prices are deterministic simulations.",
        "signals": picks[: max(limit, 6)],
        "all": signals,
    }


# Purpose: Pull tick-engine signals from the Go service when it is running (best effort).
def _fetch_go_signals() -> Dict[str, Dict[str, Any]]:
    import json as _json
    import urllib.request
    try:
        with urllib.request.urlopen("http://localhost:9191/signals", timeout=1.5) as resp:
            data = _json.loads(resp.read().decode("utf-8"))
        return {s["symbol"]: s for s in data.get("signals", [])}
    except Exception:
        return {}


# Purpose: Optional real-market context for US symbols via the live provider manager.
# Important: snapshots_bulk is async and sequential (rate-limit friendly) — we cap the
# symbol list at 6 so a refresh stays under ~3s even when Yahoo is slow, and degrade
# silently to pure-simulation mode when offline.
def _fetch_live_context() -> Dict[str, Dict[str, Any]]:
    try:
        import asyncio
        from src.data_providers.manager import get_data_provider_manager
        dpm = get_data_provider_manager()
        us_symbols = [i["symbol"] for i in universe.all_instruments()
                      if i.get("country") == "US"][:6]
        snaps = asyncio.get_event_loop().run_until_complete(dpm.snapshots_bulk(us_symbols))
        return {
            sym: {"market": "live", "changePct": float(getattr(s, "changePct", 0.0) or 0.0)}
            for sym, s in (snaps or {}).items() if s is not None
        }
    except Exception:
        return {}

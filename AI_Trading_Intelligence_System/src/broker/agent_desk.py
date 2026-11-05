"""
Autonomous AI agent trading desk — multiple specialized agents trading live.

Each agent has a distinct persona/strategy and runs on the shared signals
consensus engine, executing REAL paper trades through the order pipeline:
  * momentum   — rides strong consensus buys/sells, exits on signal reversal
  * contrarian — fades extremes: buys RSI fear / sells RSI greed
  * scalper    — fast in/out on intraday micro-moves, small size, tight exits
  * macro      — country rotation toward a target US/IN/SG/HK mix
  * risk       — defensive: trims winners into strength, raises cash
  * news       — sentiment-driven entries/exits on sharp news-score shifts

Desk positions MIRROR the shared broker book (BROKER.positions, symbol-keyed,
negative qty = short) so the portfolio, margin, and analytics screens stay
consistent with what the agents do. Every decision is logged with structured
reasoning (so the UI can explain WHY) and every fill is pushed to
/ws/agent-feed as an agent_trade event.
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/agent_desk.py
# Purpose: Multi-agent autonomous paper trading with per-agent strategies, positions,
# reasoning logs, risk guards, and control surface (pause/resume/risk-tune/reset).
# Execution guide: agent specs first, desk state next, then per-agent decision logic,
# the execution layer, the cycle runner, and finally the public control/state API.
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from src.broker import engine, margin, orders, signals, universe
from src.broker.engine import BROKER

# ---------------------------------------------------------------------------
# Agent specifications
# ---------------------------------------------------------------------------

AGENTS: List[Dict[str, Any]] = [
    {
        "id": "momentum",
        "name": "Momentum Desk",
        "emoji": "🚀",
        "strategy": "Rides strong consensus moves (score >= 0.55). Exits on signal reversal.",
        "color": "#22c55e",
        "default_enabled": True,
        "max_positions": 4,
        "max_weight": 0.08,       # fraction of portfolio value per position
        "cycle_offset": 0,        # scans every cycle
        "min_strength": 0.30,     # calibrated to the consensus engine's strength range
    },
    {
        "id": "contrarian",
        "name": "Contrarian Desk",
        "emoji": "🎯",
        "strategy": "Fades extremes: buys RSI<35 fear, sells RSI>65 greed. Exits on RSI reversion to 50.",
        "color": "#a78bfa",
        "default_enabled": True,
        "max_positions": 3,
        "max_weight": 0.06,
        "cycle_offset": 1,        # scans every 2nd cycle (staggered)
        "min_strength": 0.0,
    },
    {
        "id": "scalper",
        "name": "Scalper Desk",
        "emoji": "⚡",
        "strategy": "Fast in/out on intraday micro-moves (+/-1.2% threshold), tight exits, small size.",
        "color": "#f59e0b",
        "default_enabled": True,
        "max_positions": 5,
        "max_weight": 0.04,
        "cycle_offset": 0,
        "min_strength": 0.0,
    },
    {
        "id": "macro",
        "name": "Macro Desk",
        "emoji": "🌍",
        "strategy": "Country rotation toward target mix US 50% / IN 25% / SG 15% / HK 10%.",
        "color": "#f472b6",
        "default_enabled": True,
        "max_positions": 4,
        "max_weight": 0.07,
        "cycle_offset": 2,        # every 3rd cycle
        "min_strength": 0.0,
    },
    {
        "id": "risk",
        "name": "Risk Desk",
        "emoji": "🛡️",
        "strategy": "Defensive: trims positions into strength when portfolio risk band is HIGH; raises cash.",
        "color": "#ef4444",
        "default_enabled": True,
        "max_positions": 0,       # never opens positions, only trims
        "max_weight": 0.0,
        "cycle_offset": 3,
        "min_strength": 0.0,
    },
    {
        "id": "news",
        "name": "News Sentiment Desk",
        "emoji": "📰",
        "strategy": "Acts on sharp news-sentiment shifts: buys strong positive scores, exits negative.",
        "color": "#38bdf8",
        "default_enabled": False,  # opt-in: noisier strategy
        "max_positions": 3,
        "max_weight": 0.05,
        "cycle_offset": 1,
        "min_strength": 0.0,
    },
]

# ---------------------------------------------------------------------------
# Desk state — lives on the broker state so it survives module reloads and is
# wiped together with the account by reset_desk()/engine tests.
# ---------------------------------------------------------------------------

if not hasattr(BROKER, "agent_desk"):
    BROKER.agent_desk = {  # type: ignore[attr-defined]
        "agents": {},        # id -> runtime record
        "cycle": 0,
        "last_cycle_ts": 0.0,
        "last_cycle_ms": 0.0,
        "started_at": None,
        "global_risk": 1.0,  # multiplier on position sizes (control surface)
        "fees_bps": 5.0,     # simulated transaction cost applied on fills
        "total_trades": 0,
        "decisions": [],     # recent decisions across agents (ring buffer)
        "trade_log": [],     # recent fills across agents (ring buffer)
    }

MAX_LOG = 200
MAX_TRADES = 200
MAX_DECISIONS = 300
TARGET_COUNTRY_MIX = {"US": 0.50, "IN": 0.25, "SG": 0.15, "HK": 0.10}


def _desk() -> Dict[str, Any]:
    return BROKER.agent_desk  # type: ignore[attr-defined]


def _agent_state(agent_id: str) -> Dict[str, Any]:
    return _desk()["agents"].setdefault(agent_id, {
        "enabled": None,     # None = use spec default
        "positions": {},     # symbol -> {side, qty, avgPrice, openedTs, entryReason}
        "realized": 0.0,
        "trades": 0,
        "decisions": 0,
        "last_action": None,
        "log": [],           # ring of decision/fill entries
    })


def _is_enabled(agent: Dict[str, Any]) -> bool:
    st = _agent_state(agent["id"])
    flag = st.get("enabled")
    return agent["default_enabled"] if flag is None else bool(flag)


def _agent_by_id(agent_id: str) -> Optional[Dict[str, Any]]:
    for a in AGENTS:
        if a["id"] == agent_id:
            return a
    return None


def _log_decision(agent_id: str, agent: Dict[str, Any], entry: Dict[str, Any]) -> None:
    st = _agent_state(agent_id)
    st["decisions"] += 1
    entry = {"ts": int(time.time() * 1000), "agent": agent_id, "agentName": agent["name"], **entry}
    st["log"].append(entry)
    if len(st["log"]) > MAX_LOG:
        del st["log"][: len(st["log"]) - MAX_LOG]
    _desk()["decisions"].append(entry)
    if len(_desk()["decisions"]) > MAX_DECISIONS:
        del _desk()["decisions"][: len(_desk()["decisions"]) - MAX_DECISIONS]


def _record_fill(agent_id: str, agent: Dict[str, Any], fill: Dict[str, Any]) -> None:
    st = _agent_state(agent_id)
    st["trades"] += 1
    _desk()["total_trades"] += 1
    entry = {"ts": int(time.time() * 1000), "agent": agent_id, "agentName": agent["name"],
             "color": agent["color"], **fill}
    st["log"].append({**entry, "kind": "fill"})
    if len(st["log"]) > MAX_LOG:
        del st["log"][: len(st["log"]) - MAX_LOG]
    _desk()["trade_log"].append(entry)
    if len(_desk()["trade_log"]) > MAX_TRADES:
        del _desk()["trade_log"][: len(_desk()["trade_log"]) - MAX_TRADES]


# ---------------------------------------------------------------------------
# Market/account helpers
# ---------------------------------------------------------------------------

def _price(sym: str) -> float:
    return float(engine.quote(sym, advance=False)["last"])


def _portfolio_value() -> float:
    """USD-equivalent net liquidation value: cash buckets + open positions MTM."""
    pv = margin.usd_value_cash(BROKER)
    for pos in BROKER.positions.values():
        try:
            pv += margin.pos_value_usd(pos)
        except Exception:
            continue
    return pv


def _rsi_of(sym: str) -> Optional[float]:
    """RSI from the universe fundamentals probe when available; None otherwise."""
    try:
        inst = universe.instrument(sym)
        f = universe.fundamentals(inst)
        rsi = f.get("rsi")
        return float(rsi) if rsi is not None else None
    except Exception:
        return None


def _news_score(sym: str) -> Optional[float]:
    """Per-symbol news sentiment in [-1, 1] when the news_ai module provides it."""
    try:
        from src.broker import news_ai
        out = news_ai.symbol_sentiment(sym)
        if isinstance(out, dict):
            return float(out.get("sentiment", 0.0))
        return float(out)
    except Exception:
        return None


def _country_of(sym: str) -> str:
    try:
        return universe.instrument(sym).get("country", "US")
    except Exception:
        return "US"


def _shortable(sym: str) -> bool:
    try:
        return bool(universe.instrument(sym).get("shortable"))
    except Exception:
        return False


def _push_event(event: Dict[str, Any]) -> None:
    """Fire-and-forget publish to /ws/agent-feed (no-op without a running loop)."""
    try:
        import asyncio
        from src.api.ws import publish_agent_event
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(publish_agent_event(event))
        except RuntimeError:
            pass  # no running loop (tests, threads) — skip quietly
    except Exception:
        pass


def _country_weights(pv: float) -> Dict[str, float]:
    """Open-position weight per country relative to portfolio value (all desks' book)."""
    weights: Dict[str, float] = {}
    if pv <= 0:
        return weights
    for sym, pos in BROKER.positions.items():
        cc = _country_of(sym)
        try:
            weights[cc] = weights.get(cc, 0.0) + abs(margin.pos_value_usd(pos)) / pv
        except Exception:
            continue
    return weights


# ---------------------------------------------------------------------------
# Per-agent decision logic — each returns a list of action dicts:
#   {"act": "open_long"|"open_short"|"close"|"trim", "symbol": ..., "reason": ...}
# ---------------------------------------------------------------------------

def _decide_momentum(agent: Dict[str, Any], st: Dict[str, Any],
                     candidates: Dict[str, Dict[str, Any]], pv: float) -> List[Dict[str, Any]]:
    acts: List[Dict[str, Any]] = []
    # Exits first: consensus reversal on held names
    for sym in list(st["positions"]):
        sig = candidates.get(sym)
        if not sig:
            continue
        held = st["positions"][sym]["side"]
        if held == "long" and sig["score"] < -0.15:
            acts.append({"act": "close", "symbol": sym,
                         "reason": f"consensus reversed to {sig['score']:+.2f}"})
        elif held == "short" and sig["score"] > 0.15:
            acts.append({"act": "close", "symbol": sym,
                         "reason": f"consensus reversed to {sig['score']:+.2f}"})
    # Entries: strongest consensus buys, plus high-conviction sells (shorts, shortable only)
    if len(st["positions"]) >= agent["max_positions"]:
        return acts
    ranked = sorted(candidates.values(), key=lambda s: s["score"], reverse=True)
    for sig in ranked:
        if len(st["positions"]) >= agent["max_positions"]:
            break
        sym = sig["symbol"]
        if sym in st["positions"] or any(a.get("symbol") == sym for a in acts):
            continue
        if sig["side"] == "BUY" and sig["strength"] >= agent["min_strength"]:
            acts.append({"act": "open_long", "symbol": sym,
                         "reason": f"consensus BUY {sig['score']:+.2f} strength {sig['strength']:.2f}"})
        elif sig["side"] == "SELL" and sig["strength"] >= agent["min_strength"] and _shortable(sym):
            acts.append({"act": "open_short", "symbol": sym,
                         "reason": f"consensus SELL {sig['score']:+.2f} strength {sig['strength']:.2f}"})
    return acts


def _decide_contrarian(agent: Dict[str, Any], st: Dict[str, Any],
                       candidates: Dict[str, Dict[str, Any]], pv: float) -> List[Dict[str, Any]]:
    acts: List[Dict[str, Any]] = []
    # Exits: RSI reversion to neutral
    for sym in list(st["positions"]):
        rsi = _rsi_of(sym)
        if rsi is None:
            continue
        if st["positions"][sym]["side"] == "long" and rsi > 50:
            acts.append({"act": "close", "symbol": sym, "reason": f"RSI reverted to {rsi:.0f} — take profit"})
        elif st["positions"][sym]["side"] == "short" and rsi < 50:
            acts.append({"act": "close", "symbol": sym, "reason": f"RSI reverted to {rsi:.0f} — cover"})
    # Entries: RSI extremes regardless of consensus direction
    for sym, sig in candidates.items():
        if len(st["positions"]) >= agent["max_positions"]:
            break
        if sym in st["positions"] or any(a.get("symbol") == sym for a in acts):
            continue
        rsi = _rsi_of(sym)
        if rsi is None:
            continue
        if rsi < 35:
            acts.append({"act": "open_long", "symbol": sym, "reason": f"RSI {rsi:.0f} oversold — fade the fear"})
        elif rsi > 65 and _shortable(sym):
            acts.append({"act": "open_short", "symbol": sym, "reason": f"RSI {rsi:.0f} overbought — fade the greed"})
    return acts


def _decide_scalper(agent: Dict[str, Any], st: Dict[str, Any],
                    candidates: Dict[str, Dict[str, Any]], pv: float) -> List[Dict[str, Any]]:
    acts: List[Dict[str, Any]] = []
    # Exits: +/-1.2% from entry (target/stop)
    for sym, pos in list(st["positions"].items()):
        try:
            px = _price(sym)
        except Exception:
            continue
        move = (px - pos["avgPrice"]) / pos["avgPrice"]
        if pos["side"] == "long":
            if move >= 0.012:
                acts.append({"act": "close", "symbol": sym, "reason": f"scalp target hit +{move * 100:.1f}%"})
            elif move <= -0.008:
                acts.append({"act": "close", "symbol": sym, "reason": f"scalp stop hit {move * 100:.1f}%"})
        else:
            if move <= -0.012:
                acts.append({"act": "close", "symbol": sym, "reason": f"scalp target hit {move * 100:.1f}%"})
            elif move >= 0.008:
                acts.append({"act": "close", "symbol": sym, "reason": f"scalp stop hit +{move * 100:.1f}%"})
    # Entries: strongest intraday movers among candidates not yet held
    movers = sorted(candidates.values(), key=lambda s: abs(float(s.get("changePct", 0))), reverse=True)
    for sig in movers[:5]:
        if len(st["positions"]) >= agent["max_positions"]:
            break
        sym = sig["symbol"]
        if sym in st["positions"] or any(a.get("symbol") == sym for a in acts):
            continue
        cpct = float(sig.get("changePct", 0))
        if abs(cpct) >= 1.2:
            if cpct > 0:
                acts.append({"act": "open_long", "symbol": sym,
                             "reason": f"intraday mover {cpct:+.2f}% — ride the tape"})
            elif _shortable(sym):
                acts.append({"act": "open_short", "symbol": sym,
                             "reason": f"intraday mover {cpct:+.2f}% — fade the spike"})
    return acts


def _decide_macro(agent: Dict[str, Any], st: Dict[str, Any],
                  candidates: Dict[str, Dict[str, Any]], pv: float) -> List[Dict[str, Any]]:
    acts: List[Dict[str, Any]] = []
    weights = _country_weights(pv)
    gaps = [(TARGET_COUNTRY_MIX[c] - weights.get(c, 0.0), c) for c in TARGET_COUNTRY_MIX]
    # Trim the most overweight bucket first (weakest held name by P&L)
    for gap, cc in sorted(gaps):
        if gap >= -0.03:
            break  # nothing meaningfully overweight
        held = [s for s in st["positions"] if _country_of(s) == cc]
        if held:
            sym = min(held, key=lambda s: _price(s) / max(st["positions"][s]["avgPrice"], 1e-9))
            acts.append({"act": "close", "symbol": sym,
                         "reason": f"{cc} bucket overweight vs target {TARGET_COUNTRY_MIX[cc]:.0%} — cutting laggard"})
            break
    if len(st["positions"]) >= agent["max_positions"]:
        return acts
    # Open the most underweight bucket with its strongest BUY candidate
    for gap, cc in sorted(gaps, reverse=True):
        if gap <= 0.01:
            continue
        pool = [s for s in candidates.values()
                if s.get("country") == cc and s["side"] == "BUY"
                and s["symbol"] not in st["positions"]
                and not any(a.get("symbol") == s["symbol"] for a in acts)]
        if pool:
            best = max(pool, key=lambda s: s["score"])
            acts.append({"act": "open_long", "symbol": best["symbol"],
                         "reason": f"{cc} underweight (gap {gap:.0%}) — strongest BUY {best['score']:+.2f}"})
            break
    return acts


def _decide_risk(agent: Dict[str, Any], st: Dict[str, Any],
                 candidates: Dict[str, Dict[str, Any]], pv: float) -> List[Dict[str, Any]]:
    acts: List[Dict[str, Any]] = []
    if not BROKER.positions:
        return acts
    hot = False
    try:
        from src.broker import risk_analytics
        rep = risk_analytics.report()
        band = str((rep or {}).get("band") or (rep or {}).get("riskBand") or "").upper()
        hot = band in ("HIGH", "EXTREME")
    except Exception:
        pass
    if not hot:
        return acts
    # The risk desk trims the WHOLE shared book (any agent's or manual positions).
    for sym, pos in list(BROKER.positions.items()):
        try:
            px = _price(sym)
        except Exception:
            continue
        qty = abs(float(pos["qty"]))
        avg = float(pos["avgPrice"])
        if qty <= 0 or avg <= 0:
            continue
        up = (px - avg) / avg
        if up > 0.04 and pos["qty"] > 0:  # long winners only
            acts.append({"act": "trim", "symbol": sym, "fraction": 0.5,
                         "reason": f"risk band HIGH — trimming long winner +{up * 100:.1f}% into strength"})
    return acts


def _decide_news(agent: Dict[str, Any], st: Dict[str, Any],
                 candidates: Dict[str, Dict[str, Any]], pv: float) -> List[Dict[str, Any]]:
    acts: List[Dict[str, Any]] = []
    # Exits: negative sentiment shift on held names
    for sym in list(st["positions"]):
        ns = _news_score(sym)
        if ns is not None and ns < -0.35:
            acts.append({"act": "close", "symbol": sym, "reason": f"news sentiment {ns:+.2f} — exit"})
    if len(st["positions"]) >= agent["max_positions"]:
        return acts
    # Entries: strong positive sentiment
    for sym in candidates:
        if len(st["positions"]) >= agent["max_positions"]:
            break
        if sym in st["positions"] or any(a.get("symbol") == sym for a in acts):
            continue
        ns = _news_score(sym)
        if ns is not None and ns > 0.45:
            acts.append({"act": "open_long", "symbol": sym, "reason": f"news sentiment {ns:+.2f} — momentum headline"})
    return acts


_DECIDERS = {
    "momentum": _decide_momentum,
    "contrarian": _decide_contrarian,
    "scalper": _decide_scalper,
    "macro": _decide_macro,
    "risk": _decide_risk,
    "news": _decide_news,
}


# ---------------------------------------------------------------------------
# Execution: turn decisions into real paper orders + mirror the shared book
# ---------------------------------------------------------------------------

def _mirror_position(st: Dict[str, Any], sym: str, entry_reason: str) -> None:
    """Sync the desk's per-agent view with the shared broker book after a fill."""
    pos = BROKER.positions.get(sym)
    if pos is None or float(pos["qty"]) == 0:
        st["positions"].pop(sym, None)
        return
    qty = abs(float(pos["qty"]))
    st["positions"][sym] = {
        "side": "long" if float(pos["qty"]) > 0 else "short",
        "qty": qty,
        "avgPrice": float(pos["avgPrice"]),
        "openedTs": int(time.time() * 1000),
        "entryReason": entry_reason,
    }


def _open(agent_id: str, agent: Dict[str, Any], st: Dict[str, Any], action: Dict[str, Any],
          desk: Dict[str, Any]) -> None:
    sym = action["symbol"]
    short = action["act"] == "open_short"
    side = "sell" if short else "buy"
    try:
        px = _price(sym)
    except Exception as e:
        _log_decision(agent_id, agent, {"kind": "decision", "action": action["act"], "symbol": sym,
                                        "reason": action["reason"], "status": f"quote-failed: {e}"})
        return
    pv = _portfolio_value()
    max_notional = pv * agent["max_weight"] * desk["global_risk"]
    qty = max(1, int(max_notional / px)) if max_notional > 0 else 0
    if qty <= 0:
        return
    segment = "NRML" if short else "CNC"
    try:
        res = orders.place_order(symbol=sym, qty=qty, side=side, order_type="market",
                                 segment=segment, notes=f"[agent:{agent_id}] {action['reason']}")
        fill_px = float(res["orders"][0].get("fillPrice") or px)
        _mirror_position(st, sym, action["reason"])
        _record_fill(agent_id, agent, {
            "kind": "fill", "action": action["act"], "symbol": sym, "side": side,
            "qty": qty, "price": round(fill_px, 4), "orderId": res["orderId"],
            "reason": action["reason"], "paper": True,
        })
        _push_event({"type": "agent_trade", "agent": agent_id, "agentName": agent["name"],
                     "action": action["act"], "symbol": sym, "side": side, "qty": qty,
                     "price": round(fill_px, 4), "reason": action["reason"], "paper": True})
        st["last_action"] = {"ts": int(time.time() * 1000), "symbol": sym, "act": action["act"]}
    except Exception as e:
        _log_decision(agent_id, agent, {"kind": "decision", "action": action["act"], "symbol": sym,
                                        "reason": action["reason"], "status": f"rejected: {e}"})


def _close(agent_id: str, agent: Dict[str, Any], st: Dict[str, Any], sym: str,
           reason: str, fraction: float = 1.0) -> None:
    """Close (or trim) a symbol held by this agent through the real order pipeline."""
    tracked = st["positions"].get(sym)
    book_pos = BROKER.positions.get(sym)
    if tracked is None or book_pos is None:
        # Nothing to close — drop stale tracking quietly.
        st["positions"].pop(sym, None)
        return
    book_qty = float(book_pos["qty"])
    close_side = "buy" if book_qty < 0 else "sell"      # opposite of the held direction
    segment = "NRML" if book_qty < 0 else "CNC"
    held_qty = abs(book_qty)
    qty = max(1, int(held_qty * fraction))
    try:
        px = _price(sym)
    except Exception as e:
        _log_decision(agent_id, agent, {"kind": "decision", "action": "close", "symbol": sym,
                                        "reason": reason, "status": f"quote-failed: {e}"})
        return
    entry_px = float(tracked["avgPrice"]) if tracked["side"] == ("short" if book_qty < 0 else "long") \
        else float(book_pos["avgPrice"])
    try:
        res = orders.place_order(symbol=sym, qty=qty, side=close_side, order_type="market",
                                 segment=segment, notes=f"[agent:{agent_id}] exit: {reason}")
        fill_px = float(res["orders"][0].get("fillPrice") or px)
        # Realized P&L (agent-attributed)
        if book_qty < 0:
            pnl = (entry_px - fill_px) * qty
        else:
            pnl = (fill_px - entry_px) * qty
        st["realized"] += pnl
        _record_fill(agent_id, agent, {
            "kind": "fill", "action": "close", "symbol": sym, "side": close_side,
            "qty": qty, "price": round(fill_px, 4), "orderId": res["orderId"],
            "pnl": round(pnl, 2), "reason": reason, "paper": True,
        })
        _push_event({"type": "agent_trade", "agent": agent_id, "agentName": agent["name"],
                     "action": "close", "symbol": sym, "side": close_side, "qty": qty,
                     "price": round(fill_px, 4), "pnl": round(pnl, 2), "reason": reason,
                     "paper": True})
        if fraction >= 1.0 or qty >= held_qty:
            st["positions"].pop(sym, None)
            # Clean up the shared book when fully flat (the buy-branch leaves qty=0 rows).
            if abs(float(BROKER.positions.get(sym, {}).get("qty", 1))) == 0:
                BROKER.positions.pop(sym, None)
        else:
            _mirror_position(st, sym, tracked.get("entryReason", ""))
        st["last_action"] = {"ts": int(time.time() * 1000), "symbol": sym, "act": "close"}
    except Exception as e:
        _log_decision(agent_id, agent, {"kind": "decision", "action": "close", "symbol": sym,
                                        "reason": reason, "status": f"rejected: {e}"})


# ---------------------------------------------------------------------------
# Cycle runner
# ---------------------------------------------------------------------------

def _candidate_window() -> Dict[str, Dict[str, Any]]:
    """Rotating candidate window from the signals screener (top slice each cycle)."""
    try:
        res = signals.generate_signals(limit=12, include_go=False, include_live=False)
        rows = res.get("signals", res.get("top", []))
    except Exception:
        rows = []
    out: Dict[str, Dict[str, Any]] = {}
    for s in rows:
        if isinstance(s, dict) and s.get("symbol"):
            out[s["symbol"]] = s
    return out


def run_cycle() -> Dict[str, Any]:
    """One full desk cycle: refresh candidates, let each enabled agent decide, execute."""
    desk = _desk()
    started = time.time()
    desk["cycle"] += 1
    cycle_no = desk["cycle"]
    if desk["started_at"] is None:
        desk["started_at"] = int(started * 1000)
    candidates = _candidate_window()
    pv = _portfolio_value()
    executed = 0
    # Desk-level symbol exclusivity: the agents share ONE broker book, so only the
    # first agent to open a symbol may hold it — otherwise two agents could each
    # later close "their" position and double-sell the shared quantity.
    held_globally = {sym for st in desk["agents"].values() for sym in st.get("positions", {})}
    for agent in AGENTS:
        aid = agent["id"]
        if not _is_enabled(agent):
            continue
        offset = agent.get("cycle_offset", 0)
        if offset > 0 and cycle_no % (offset + 1) != 0:
            continue  # staggered cadence: contrarian every 2nd, macro every 3rd, risk every 4th
        st = _agent_state(aid)
        try:
            actions = _DECIDERS[aid](agent, st, candidates, pv)
        except Exception as e:
            _log_decision(aid, agent, {"kind": "decision", "action": "cycle", "symbol": "",
                                       "reason": "cycle error", "status": f"error: {e}"})
            continue
        for action in actions:
            act = action.get("act")
            sym = action.get("symbol", "")
            if act in ("open_long", "open_short"):
                if sym in st["positions"]:
                    continue  # already held by this agent
                if sym in held_globally:
                    _log_decision(aid, agent, {"kind": "decision", "action": act, "symbol": sym,
                                               "reason": action.get("reason", ""),
                                               "status": "skipped: symbol already held by another desk agent"})
                    continue
                _open(aid, agent, st, action, desk)
                if sym in st["positions"]:
                    held_globally.add(sym)
                executed += 1
            elif act == "close":
                if sym in st["positions"]:
                    _close(aid, agent, st, sym, action.get("reason", "signal"))
                    executed += 1
            elif act == "trim":
                if sym in st["positions"]:
                    _close(aid, agent, st, sym, action.get("reason", "risk trim"),
                           fraction=float(action.get("fraction", 0.5)))
                    executed += 1
    desk["last_cycle_ts"] = int(time.time() * 1000)
    desk["last_cycle_ms"] = round((time.time() - started) * 1000, 1)
    return {"cycle": cycle_no, "candidates": len(candidates), "executed": executed,
            "ms": desk["last_cycle_ms"]}


# ---------------------------------------------------------------------------
# Public state & control API (used by routes + monitor loop)
# ---------------------------------------------------------------------------

def list_agents() -> Dict[str, Any]:
    desk = _desk()
    pv = _portfolio_value()
    agents_out = []
    for agent in AGENTS:
        st = _agent_state(agent["id"])
        open_pnl = 0.0
        positions_out = []
        for sym, pos in st["positions"].items():
            try:
                px = _price(sym)
            except Exception:
                px = pos["avgPrice"]
            if pos["side"] == "short":
                pnl = (pos["avgPrice"] - px) * pos["qty"]
            else:
                pnl = (px - pos["avgPrice"]) * pos["qty"]
            open_pnl += pnl
            positions_out.append({
                "symbol": sym, "side": pos["side"], "qty": pos["qty"],
                "avgPrice": pos["avgPrice"], "last": px,
                "pnl": round(pnl, 2), "entryReason": pos.get("entryReason"),
                "openedTs": pos.get("openedTs"),
            })
        agents_out.append({
            "id": agent["id"],
            "name": agent["name"],
            "emoji": agent["emoji"],
            "color": agent["color"],
            "strategy": agent["strategy"],
            "enabled": _is_enabled(agent),
            "maxPositions": agent["max_positions"],
            "maxWeight": agent["max_weight"],
            "positions": positions_out,
            "openPnl": round(open_pnl, 2),
            "realizedPnl": round(st["realized"], 2),
            "totalPnl": round(open_pnl + st["realized"], 2),
            "trades": st["trades"],
            "decisions": st["decisions"],
            "lastAction": st.get("last_action"),
            "log": list(reversed(st["log"][-25:])),  # newest first for the UI
        })
    return {
        "agents": agents_out,
        "cycle": desk["cycle"],
        "lastCycleTs": desk["last_cycle_ts"],
        "lastCycleMs": desk["last_cycle_ms"],
        "totalTrades": desk["total_trades"],
        "globalRisk": desk["global_risk"],
        "portfolioValue": round(pv, 2),
        "decisions": list(reversed(desk["decisions"][-60:])),
        "tradeLog": list(reversed(desk["trade_log"][-40:])),
        "paper": True,
    }


def set_agent_enabled(agent_id: str, enabled: bool) -> Dict[str, Any]:
    agent = _agent_by_id(agent_id)
    if not agent:
        raise KeyError(f"unknown agent {agent_id}")
    st = _agent_state(agent_id)
    st["enabled"] = bool(enabled)
    return {"agent": agent_id, "enabled": bool(enabled)}


def set_global_risk(risk: float) -> Dict[str, Any]:
    desk = _desk()
    desk["global_risk"] = max(0.1, min(2.0, float(risk)))
    return {"globalRisk": desk["global_risk"]}


def flatten_agent(agent_id: str) -> Dict[str, Any]:
    """Close every position held by one agent (market orders, real fills)."""
    agent = _agent_by_id(agent_id)
    if not agent:
        raise KeyError(f"unknown agent {agent_id}")
    st = _agent_state(agent_id)
    closed = 0
    for sym in list(st["positions"]):
        _close(agent_id, agent, st, sym, "flatten requested by user")
        closed += 1
    return {"agent": agent_id, "closed": closed}


def reset_desk() -> Dict[str, Any]:
    desk = _desk()
    desk["agents"] = {}
    desk["cycle"] = 0
    desk["total_trades"] = 0
    desk["decisions"] = []
    desk["trade_log"] = []
    desk["started_at"] = None
    return {"reset": True}

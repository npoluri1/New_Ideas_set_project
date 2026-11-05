"""
Broker AI & Analytics API routes — moomoo/Kite/IBKR-style AI surfaces.

Wires the previously build-only broker modules into HTTP:
  • ai_chat         → /broker/ai/chat (+sessions, quick prompts)  [ChatGPT-style trading assistant]
  • news_ai         → /broker/news, /broker/news/sentiment        [AI newswire + sentiment engine]
  • strategies      → /broker/strategies (+analyze/suggest)       [multi-leg options strategy lab]
  • risk_analytics  → /broker/risk/*                              [VaR, ES, beta, stress, concentration]
  • equity          → /broker/performance/*                        [equity curve, drawdown, monthly returns]

Everything is SIMULATED paper trading — no real-money execution.
"""
# AUTO-DOCUMENTATION: logical comments: src/api/broker_ai.py
# Purpose: Expose the broker AI & analytics engines (src/broker/*) as thin FastAPI routes.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from src.broker import equity, news_ai, risk_analytics, strategies

# Purpose: Lazy signals-engine import so the router mounts even if the module is absent.
def _signals_mod():
    from src.broker import signals as _s
    return _s

router = APIRouter(prefix="/broker", tags=["broker-ai"])

# Purpose: Module-level singleton so chat sessions persist for the process lifetime.
# Important: ChatEngine accepts any provider exposing complete(prompt, system=...); we bind
# the gateway MultiProvider lazily at first request so startup ordering stays unchanged.
_chat_engine = None


# Purpose: Define the function `_chat_engine_instance` and its public responsibility: lazily
# build the ChatEngine with a settings-driven MultiProvider (Anthropic/OpenAI/Groq when keys
# are configured, LocalProvider always) for LLM-backed replies; deterministic template
# fallback when provider construction fails.
def _chat_engine_instance():
    global _chat_engine
    if _chat_engine is None:
        from src.broker.ai_chat import ChatEngine
        try:
            from src.core.config import settings
            from src.llm.provider import (
                MultiProvider, AnthropicProvider, OpenAIProvider, GroqProvider, LocalProvider,
            )
            mp = MultiProvider()
            if settings.ANTHROPIC_API_KEY:
                mp.add_provider(AnthropicProvider(settings.ANTHROPIC_API_KEY, settings.CLAUDE_MODEL, settings.CLAUDE_EFFORT))
            if settings.OPENAI_API_KEY:
                mp.add_provider(OpenAIProvider(settings.OPENAI_API_KEY, settings.OPENAI_MODEL))
            if settings.GROQ_API_KEY:
                mp.add_provider(GroqProvider(settings.GROQ_API_KEY, settings.GROQ_MODEL))
            mp.add_provider(LocalProvider())
            _chat_engine = ChatEngine(llm_provider=mp)
        except Exception:
            # Provider construction failed — deterministic template responses still work offline.
            _chat_engine = ChatEngine(llm_provider=None)
    return _chat_engine


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------
# Purpose: Define the model `BrokerChatRequest` and its public responsibility: AI chat input.
class BrokerChatRequest(BaseModel):
    message: str
    sessionId: Optional[str] = None
    useLLM: bool = True


# Purpose: Define the model `StrategyAnalyzeBody` and its public responsibility: strategy-lab input.
class StrategyAnalyzeBody(BaseModel):
    strategy: str
    symbol: str
    strike1: Optional[float] = None
    strike2: Optional[float] = None
    expiry: Optional[str] = None


# Purpose: Define the model `NewsRequest` and its public responsibility: newswire filter input.
class NewsRequest(BaseModel):
    symbols: Optional[List[str]] = None
    count: int = 20


# ---------------------------------------------------------------------------
# AI chat assistant (ChatGPT-style, tool-calling over live broker state)
# ---------------------------------------------------------------------------
# Purpose: Define the async function `post_broker_chat` and its public responsibility: one-turn
# AI assistant reply with tool-calling over quotes/portfolio/screener/options/futures state.
@router.post("/ai/chat")
async def post_broker_chat(req: BrokerChatRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="message must not be empty")
    eng = _chat_engine_instance()
    started = time.time()
    result = await eng.chat(req.message, session_id=req.sessionId, use_llm=req.useLLM)
    result["latencyMs"] = round((time.time() - started) * 1000.0, 1)
    return result


# Purpose: Define the async function `get_broker_chat_quick_prompts` and its public responsibility:
# prebuilt prompts for the chat UI plus the live session list.
@router.get("/ai/chat/quick-prompts")
async def get_broker_chat_quick_prompts():
    eng = _chat_engine_instance()
    return {"prompts": eng.quick_prompts(), "sessions": eng.list_sessions()}


# Purpose: Define the async function `get_broker_chat_history` and its public responsibility:
# full transcript for one chat session (multi-turn continuity).
@router.get("/ai/chat/history")
async def get_broker_chat_history(sessionId: str = Query(...)):
    eng = _chat_engine_instance()
    session = eng.get_session(sessionId)
    return {"sessionId": session.session_id, "messages": session.history()}


# ---------------------------------------------------------------------------
# AI news + sentiment (deterministic simulated newswire)
# ---------------------------------------------------------------------------
# Purpose: Define the async function `get_broker_news` and its public responsibility: latest
# newswire items with per-item sentiment, optionally filtered by symbols.
@router.get("/news")
async def get_broker_news(symbols: Optional[str] = Query(None), count: int = Query(20, ge=1, le=100)):
    sym_list = [s.strip().upper() for s in symbols.split(",") if s.strip()] if symbols else None
    return news_ai.generate_news(symbols=sym_list, count=count)


# Purpose: Define the async function `post_broker_news` and its public responsibility: POST-style
# newswire generation for clients that pass a symbol list in a body.
@router.post("/news")
async def post_broker_news(req: NewsRequest):
    return news_ai.generate_news(symbols=req.symbols, count=req.count)


@router.get("/news/archive")
async def get_news_archive(
    symbols: Optional[str] = Query(None),
    count: int = Query(30, ge=1, le=200),
    days: int = Query(1, ge=1, le=92),
    country: Optional[str] = Query(None),
    fromDate: Optional[str] = Query(None),
    toDate: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
):
    """Date-range + country + company filtered newswire, incl. reproducible OLD news."""
    sym_list = [s.strip().upper() for s in symbols.split(",") if s.strip()] if symbols else None
    try:
        return news_ai.generate_archive(
            symbols=sym_list, count=count, days=days, country=country,
            from_date=fromDate, to_date=toDate, category=category,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


# Purpose: Define the route `GET /broker/news/filters` and its public responsibility:
# selectable countries / companies / categories for the news filter bar.
@router.get("/news/filters")
async def get_news_filters():
    return news_ai.archive_filters()


# Purpose: Define the async function `get_broker_news_sentiment` and its public responsibility:
# market-wide sentiment rollup for the sentiment gauge.
@router.get("/news/sentiment")
async def get_broker_news_sentiment(symbols: Optional[str] = Query(None)):
    sym_list = [s.strip().upper() for s in symbols.split(",") if s.strip()] if symbols else None
    return news_ai.sentiment_summary(symbols=sym_list)


# Purpose: Define the async function `get_broker_symbol_sentiment` and its public responsibility:
# per-symbol sentiment detail for the symbol drawer.
@router.get("/news/sentiment/{symbol}")
async def get_broker_symbol_sentiment(symbol: str):
    try:
        return news_ai.symbol_sentiment(symbol.upper())
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown symbol: {symbol}")


# ---------------------------------------------------------------------------
# Options strategy lab (moomoo-style multi-leg builder)
# ---------------------------------------------------------------------------
# Purpose: Define the async function `get_broker_strategies` and its public responsibility:
# catalog of supported multi-leg strategies for the picker UI.
@router.get("/strategies")
async def get_broker_strategies():
    return strategies.available_strategies()


# Purpose: Define the async function `post_broker_strategy_analyze` and its public responsibility:
# full P&L profile (max profit/loss, breakevens, margin, payoff table) for one strategy.
@router.post("/strategies/analyze")
async def post_broker_strategy_analyze(req: StrategyAnalyzeBody):
    try:
        return strategies.analyze_strategy(
            strategy_type=req.strategy, symbol=req.symbol.upper(),
            strike1=req.strike1, strike2=req.strike2, expiry=req.expiry,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown symbol: {req.symbol}")


# Purpose: Define the async function `get_broker_strategy_suggest` and its public responsibility:
# suggest a strategy for a symbol given a market bias.
@router.get("/strategies/suggest/{symbol}")
async def get_broker_strategy_suggest(symbol: str, bias: str = Query("neutral")):
    try:
        return strategies.strategy_suggest(symbol.upper(), bias=bias)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown symbol: {symbol}")


# ---------------------------------------------------------------------------
# Risk lab (IBKR RiskLab-style: VaR / ES / beta / stress / concentration)
# ---------------------------------------------------------------------------
# Purpose: Define the async function `get_broker_risk_report` and its public responsibility:
# combined one-stop risk report with weighted risk score.
@router.get("/risk/report")
async def get_broker_risk_report():
    return risk_analytics.risk_report()


# Purpose: Define the async function `get_broker_risk_var` and its public responsibility:
# parametric Value at Risk at a confidence level and horizon.
@router.get("/risk/var")
async def get_broker_risk_var(confidence: float = Query(0.95, gt=0.5, lt=1.0), horizonDays: int = Query(1, ge=1, le=30)):
    return risk_analytics.portfolio_var(confidence=confidence, horizon_days=horizonDays)


# Purpose: Define the async function `get_broker_risk_stress` and its public responsibility:
# predefined stress scenarios with estimated portfolio impact and hedges.
@router.get("/risk/stress")
async def get_broker_risk_stress():
    return risk_analytics.stress_test()


# Purpose: Define the async function `get_broker_risk_concentration` and its public responsibility:
# Herfindahl concentration breakdown with classification.
@router.get("/risk/concentration")
async def get_broker_risk_concentration():
    return risk_analytics.concentration_risk()


# Purpose: Define the async function `get_broker_risk_es` and its public responsibility:
# expected shortfall (CVaR) beyond the VaR threshold.
@router.get("/risk/expected-shortfall")
async def get_broker_risk_es(confidence: float = Query(0.95, gt=0.5, lt=1.0)):
    return risk_analytics.expected_shortfall(confidence=confidence)


# Purpose: Define the async function `get_broker_risk_beta` and its public responsibility:
# weighted portfolio beta vs the market benchmark.
@router.get("/risk/beta")
async def get_broker_risk_beta():
    return risk_analytics.portfolio_beta()


# ---------------------------------------------------------------------------
# Performance / equity curve (Kite-style console analytics)
# ---------------------------------------------------------------------------
# Purpose: Define the async function `get_broker_equity_curve` and its public responsibility:
# account equity curve over the last N trading days (anchored to live account value).
@router.get("/performance/equity-curve")
async def get_broker_equity_curve(days: int = Query(90, ge=10, le=365)):
    return equity.equity_curve(num_points=days)


# Purpose: Define the async function `get_broker_drawdown` and its public responsibility:
# max drawdown and underwater analysis for the account.
@router.get("/performance/drawdown")
async def get_broker_drawdown():
    return equity.drawdown_analysis()


# Purpose: Define the async function `get_broker_daily_pnl` and its public responsibility:
# daily P&L history (currency + percent) for the last N days.
@router.get("/performance/daily-pnl")
async def get_broker_daily_pnl(days: int = Query(30, ge=5, le=120)):
    return equity.daily_pnl_history(num_days=days)


# Purpose: Define the async function `get_broker_performance_metrics` and its public responsibility:
# Sharpe/vol/win-rate style performance metrics table.
@router.get("/performance/metrics")
async def get_broker_performance_metrics():
    return equity.performance_metrics()


# Purpose: Define the async function `get_broker_monthly_returns` and its public responsibility:
# monthly return heatmap data for the account.
@router.get("/performance/monthly-returns")
async def get_broker_monthly_returns():
    return equity.monthly_returns()


# ---------------------------------------------------------------------------
# Real-time signals: consensus BUY/SELL/HOLD from companies data + news AI +
# technicals + senior broker personas + Go tick engine (+ live Yahoo context)
# ---------------------------------------------------------------------------
# Purpose: Define the async function `get_broker_signals` and its public responsibility:
# ranked board-wide BUY/SELL/HOLD consensus with per-source reasons.
@router.get("/signals")
async def get_broker_signals(
    limit: int = Query(12, ge=1, le=50),
    side: Optional[str] = Query(None),
    includeGo: bool = Query(True),
    includeLive: bool = Query(True),
):
    s = _signals_mod()
    try:
        return s.generate_signals(limit=limit, side=side, include_go=includeGo, include_live=includeLive)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"signals engine failed: {e}")


# Purpose: Define the async function `get_broker_signals_symbol` and its public responsibility:
# deep consensus breakdown for one symbol (analyst panel + all source scores).
@router.get("/signals/{symbol}")
async def get_broker_signals_symbol(symbol: str, includeGo: bool = Query(True), includeLive: bool = Query(True)):
    s = _signals_mod()
    sym = symbol.upper()
    try:
        from src.broker import universe as _u
        if not _u.has(sym):
            raise HTTPException(status_code=404, detail=f"Unknown symbol: {sym}")
        go_map = s._fetch_go_signals() if includeGo else {}
        live_map = s._fetch_live_context() if includeLive else {}
        sig = s.consensus_for_symbol(sym, go_map.get(sym), live_map.get(sym))
        if sig is None:
            raise HTTPException(status_code=404, detail=f"No signal for {sym}")
        return sig
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"signals engine failed: {e}")


# Purpose: Define the async function `get_broker_tickengine_status` and its public responsibility:
# Go tick engine health/signal summary for the UI status chip.
@router.get("/tickengine/status")
async def get_broker_tickengine_status():
    import json as _json
    import urllib.request
    try:
        with urllib.request.urlopen("http://localhost:9191/stats", timeout=1.5) as resp:
            stats = _json.loads(resp.read().decode("utf-8"))
        with urllib.request.urlopen("http://localhost:9191/signals", timeout=2.5) as resp:
            sigs = _json.loads(resp.read().decode("utf-8"))
        counts = {"BUY": 0, "SELL": 0, "HOLD": 0}
        for x in sigs.get("signals", []):
            counts[x.get("side", "HOLD")] = counts.get(x.get("side", "HOLD"), 0) + 1
        return {"ok": True, "engine": "go-tickcore", **stats, "sideCounts": counts}
    except Exception:
        return {"ok": False, "engine": "go-tickcore", "note": "Go tick engine not running — Python consensus only"}


# ---------------------------------------------------------------------------
# Advanced risk: Monte Carlo + Kelly sizing
# ---------------------------------------------------------------------------
# Purpose: Define the async function `get_broker_montecarlo` and its public responsibility:
# 3-scenario Monte Carlo study (VaR/CVaR/drawdown distribution/margin-call probability).
@router.get("/risk/montecarlo")
async def get_broker_montecarlo(paths: int = Query(10000, ge=200, le=200000), horizonDays: int = Query(10, ge=1, le=90)):
    from src.broker import montecarlo as mc
    return mc.simulate_portfolio_risk(paths=paths, horizonDays=horizonDays)


# Purpose: Define the async function `get_broker_kelly` and its public responsibility:
# Kelly criterion optimal + fractional position sizing.
@router.get("/risk/kelly")
async def get_broker_kelly(winRate: float = Query(0.55, gt=0.0, lt=1.0), avgWin: float = Query(1.8, gt=0), avgLoss: float = Query(1.0, gt=0)):
    from src.broker import montecarlo as mc
    try:
        return mc.kelly_position_size(winRate, avgWin, avgLoss)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ---------------------------------------------------------------------------
# Stat-arb pairs scanner
# ---------------------------------------------------------------------------
# Purpose: Define the async function `get_broker_statarb` and its public responsibility:
# ranked cointegration-style pairs with z-scores and half-life.
@router.get("/statarb/pairs")
async def get_broker_statarb(maxPairs: int = Query(12, ge=1, le=30), minCorrelation: float = Query(0.6, ge=0.0, le=1.0)):
    from src.broker import stat_arb
    return stat_arb.scan_pairs(maxPairs=maxPairs, minCorrelation=minCorrelation)


# ---------------------------------------------------------------------------
# Natural-language conditional orders
# ---------------------------------------------------------------------------
# Purpose: Define the model `NLRuleRequest` and its public responsibility: a plain-English
# conditional order (e.g. 'buy 10 AAPL if RSI drops below 30').
class NLRuleRequest(BaseModel):
    text: str
    note: str = ""


# Purpose: Define the async function `post_broker_nl_rule` and its public responsibility:
# parse + arm a conditional rule; 400 when the text isn't a recognizable rule.
@router.post("/nl-orders")
async def post_broker_nl_rule(req: NLRuleRequest):
    from src.broker import nl_orders
    parsed = nl_orders.parse_rule(req.text)
    if not parsed:
        raise HTTPException(status_code=400, detail=(
            "Could not parse a rule. Try: 'buy 10 AAPL if RSI drops below 30' or "
            "'sell 50 TSLA when price rises above 250'."
        ))
    rule = nl_orders.arm_rule(parsed, note=req.note)
    return {"armed": True, "rule": rule, "evaluateHint": "POST /broker/nl-orders/evaluate"}


# Purpose: Define the async function `get_broker_nl_rules` and its public responsibility:
# list armed (and recent) conditional rules.
@router.get("/nl-orders")
async def get_broker_nl_rules(activeOnly: bool = Query(False)):
    from src.broker import nl_orders
    return {"rules": nl_orders.list_rules(active_only=activeOnly)}


# Purpose: Define the async function `post_broker_nl_evaluate` and its public responsibility:
# run one monitoring pass — fire qualifying rules through the paper pipeline.
@router.post("/nl-orders/evaluate")
async def post_broker_nl_evaluate():
    from src.broker import nl_orders
    return nl_orders.evaluate()


# Purpose: Define the async function `delete_broker_nl_rule` and its public responsibility:
# cancel/disarm a rule by id.
@router.delete("/nl-orders/{rule_id}")
async def delete_broker_nl_rule(rule_id: str):
    from src.broker import nl_orders
    try:
        return nl_orders.cancel_rule(rule_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ---------------------------------------------------------------------------
# Prompt library
# ---------------------------------------------------------------------------
# Purpose: Define the async function `get_broker_ai_prompts` and its public responsibility:
# the 25-prompt professional catalog grouped by category.
@router.get("/ai/prompts")
async def get_broker_ai_prompts():
    from src.broker import prompt_library as pl
    return pl.library()


# Purpose: Define the async function `post_broker_ai_prompt_render` and its public responsibility:
# render one prompt template into a ready-to-send chat message.
class PromptRenderRequest(BaseModel):
    id: str
    overrides: Dict[str, str] = {}


@router.post("/ai/prompts/render")
async def post_broker_ai_prompt_render(req: PromptRenderRequest):
    from src.broker import prompt_library as pl
    try:
        return pl.render(req.id, req.overrides)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown prompt: {req.id}")


# Purpose: Define the async function `get_broker_ai_health` and its public responsibility:
# liveness probe for the broker AI surface.
@router.get("/ai/health")
async def get_broker_ai_health():
    eng = _chat_engine_instance()
    return {
        "ok": True,
        "service": "broker-ai",
        "chatSessions": len(eng.list_sessions()),
        "llmBound": getattr(eng, "_llm", None) is not None,
        "paper": True,
        "ts": int(time.time() * 1000),
    }


# ===========================================================================
# AUTONOMOUS AI AGENT TRADING DESK — live multi-agent paper trading
# ===========================================================================

# Purpose: Define the async function `get_agent_desk` and its public responsibility:
# full desk snapshot — per-agent state, open positions with live P&L, reasoning logs,
# trade log, and cycle telemetry. Polled by the /broker/agents UI every 5s.
@router.get("/agents")
async def get_agent_desk():
    from src.broker import agent_desk
    return agent_desk.list_agents()


# Purpose: Define the async function `run_agent_desk_cycle` and its public responsibility:
# manual desk cycle trigger so users (and tests) can force an immediate decision pass
# without waiting for the 20s background loop.
@router.post("/agents/run-cycle")
async def run_agent_desk_cycle():
    from src.broker import agent_desk
    res = agent_desk.run_cycle()
    return {"ok": True, **res}


# Purpose: Define the async function `toggle_agent` and its public responsibility:
# enable/disable one trading desk at runtime (its loop skips disabled agents).
@router.post("/agents/{agent_id}/toggle")
async def toggle_agent(agent_id: str, body: Dict[str, Any]):
    from src.broker import agent_desk
    try:
        return agent_desk.set_agent_enabled(agent_id, bool(body.get("enabled", True)))
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))


# Purpose: Define the async function `set_desk_risk` and its public responsibility:
# global risk multiplier (0.1x - 2.0x) applied to every agent's position sizing.
@router.post("/agents/risk")
async def set_desk_risk(body: Dict[str, Any]):
    from src.broker import agent_desk
    return agent_desk.set_global_risk(float(body.get("risk", 1.0)))


# Purpose: Define the async function `flatten_one_agent` and its public responsibility:
# close all open positions held by a single agent through the real paper pipeline.
@router.post("/agents/{agent_id}/flatten")
async def flatten_one_agent(agent_id: str):
    from src.broker import agent_desk
    try:
        return agent_desk.flatten_agent(agent_id)
    except KeyError as e:
        raise HTTPException(status_code=404, detail=str(e))


# Purpose: Define the async function `reset_agent_desk` and its public responsibility:
# wipe desk state (positions bookkeeping, logs, cycle counters) without touching cash.
@router.post("/agents/reset")


# ---------------------------------------------------------------------------
# MarketPulse — the dynamic real-time backbone (REST snapshot of the 1s WS frame)
# ---------------------------------------------------------------------------
# Purpose: Define the route `GET /broker/pulse` and its public responsibility:
# one-shot MarketPulse frame (order-flow toxicity, venue arbitrage, live risk,
# alerts, tape) mirroring the /ws/market-pulse payload for tests and fallbacks.
@router.get("/pulse")
async def api_pulse_snapshot():
    from src.broker import market_pulse as _pulse
    return _pulse.snapshot()
async def reset_agent_desk():
    from src.broker import agent_desk
    return agent_desk.reset_desk()

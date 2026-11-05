"""
AI Trading Intelligence System — Main Application Entry Point
Complete end-to-end AI Agent system with multi-agents, RAG, MCP, guardrails,
observability, evaluations, and fine-tuning.
"""
# AUTO-DOCUMENTATION: logical comments: main.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

# STEP 1: Load standard-library modules needed for paths, concurrency, logging, and environment access.
import os
import sys
import asyncio
import logging
from pathlib import Path
from datetime import datetime

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Any, Dict, Optional

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

# STEP 2: Load shared configuration and the platform subsystems used by the application.
from src.core.config import settings, DATA_DIR
from src.core.gateway import AIGateway, GatewayRequest, GatewayResponse
from src.core.memory.store import MemoryManager
from src.core.guardrails.pipeline import GuardrailPipeline
from src.llm.provider import (
    MultiProvider, AnthropicProvider, OpenAIProvider, GroqProvider, LocalProvider,
)
from src.agents.orchestrator import AgentOrchestrator, CoordinationPattern
from src.agents.planner_agent import PlannerAgent
from src.agents.researcher_agent import ResearcherAgent
from src.agents.analyst_agent import AnalystAgent
from src.agents.executor_agent import ExecutorAgent
from src.agents.critic_agent import CriticAgent
from src.agents.subagents.code_agent import CodeAgent
from src.agents.subagents.data_agent import DataAgent
from src.agents.subagents.validation_agent import ValidationAgent
from src.mcp.server import MCPServer
from src.rag.pipeline import RAGPipeline
from src.workflows.graphs.research_graph import ResearchGraph
from src.workflows.graphs.trading_graph import TradingGraph
from src.workflows.graphs.analysis_graph import AnalysisGraph
from src.observability.tracing import Tracer
from src.observability.metrics import MetricsCollector
from src.observability.logging_config import setup_logging
from src.evaluation.evaluator import Evaluator
from src.evaluation.benchmarks import BenchmarkSuite
from src.fine_tuning.trainer import FineTuningTrainer
from src.data_providers.manager import get_data_provider_manager as _get_data_mgr
import src.storage as _storage  # noqa: F401  (initializes schema on first call)

# Cloud deployment + MLOps (new in v2.0 — see src/cloud/*.py and src/mlops/*.py)
from src.cloud import aws as _cloud_aws, azure as _cloud_azure, gcp as _cloud_gcp
from src.mlops import stats as _mlops_stats
from src.api.deploy import router as deploy_router
from src.api.dashboard import router as dashboard_router, init_dashboard_routes
# Security middleware — production hardening (HSTS, rate limit, request-id,
# CORS preflight, blocked UA). Loaded only when env flag is set so dev still
# gets permissive defaults from main.py's existing CORSMiddleware.
from src.api.security import (
    BlockedUserAgentMiddleware, SimpleRateLimiter, RequestIDMiddleware,
    SecurityHeadersMiddleware,
)

# STEP 3: Configure logging before creating services so initialization failures are observable.
setup_logging(level=settings.LOG_LEVEL)
log = logging.getLogger("main")

# STEP 4: Initialize all subsystems in dependency order: memory/guardrails first,
# then providers, agents, tools, retrieval, workflows, evaluation, and training.
# ===== Initialize all subsystems =====
log.info("=" * 70)
log.info("  AI Trading Intelligence System — Starting")
log.info("=" * 70)

# STEP 4a: Create shared memory and input/output safety services.
memory = MemoryManager()
guardrails = GuardrailPipeline(
    pii_detection=settings.PII_DETECTION,
    injection_detection=settings.INJECTION_DETECTION,
    output_moderation=settings.OUTPUT_MODERATION,
    max_input_length=settings.MAX_INPUT_TOKENS,
)
# STEP 4b: Create observability collectors and the model gateway used by request handlers.
tracer = Tracer()
metrics = MetricsCollector()
gateway = AIGateway(
    max_requests=settings.RATE_LIMIT_REQUESTS,
    rate_window=settings.RATE_LIMIT_WINDOW_SECONDS,
    cache_ttl=settings.CACHE_TTL_SECONDS,
)
# STEP 4c: Build the provider fallback chain; local generation remains available when no API key is configured.
llm_provider = MultiProvider()
if settings.ANTHROPIC_API_KEY:
    llm_provider.add_provider(AnthropicProvider(settings.ANTHROPIC_API_KEY, settings.CLAUDE_MODEL, settings.CLAUDE_EFFORT))
if settings.OPENAI_API_KEY:
    llm_provider.add_provider(OpenAIProvider(settings.OPENAI_API_KEY, settings.OPENAI_MODEL))
if settings.GROQ_API_KEY:
    llm_provider.add_provider(GroqProvider(settings.GROQ_API_KEY, settings.GROQ_MODEL))
llm_provider.add_provider(LocalProvider())
llm_caller = llm_provider.as_llm_caller

# STEP 4d: Create the orchestrator and register each specialized agent against shared services.
orchestrator = AgentOrchestrator(llm_caller, memory, guardrails, tracer)
orchestrator.register_agent(PlannerAgent(llm_caller=llm_caller, memory_manager=memory, guardrails=guardrails, observability=tracer))
orchestrator.register_agent(ResearcherAgent(llm_caller=llm_caller, memory_manager=memory, guardrails=guardrails, observability=tracer))
orchestrator.register_agent(AnalystAgent(llm_caller=llm_caller, memory_manager=memory, guardrails=guardrails, observability=tracer))
orchestrator.register_agent(ExecutorAgent(llm_caller=llm_caller, memory_manager=memory, guardrails=guardrails, observability=tracer))
orchestrator.register_agent(CriticAgent(llm_caller=llm_caller, memory_manager=memory, guardrails=guardrails, observability=tracer))
orchestrator.register_agent(CodeAgent(llm_caller=llm_caller, memory_manager=memory, guardrails=guardrails))
orchestrator.register_agent(DataAgent(llm_caller=llm_caller, memory_manager=memory, guardrails=guardrails))
orchestrator.register_agent(ValidationAgent(llm_caller=llm_caller, memory_manager=memory, guardrails=guardrails))

# STEP 4e: Register the MCP tools that agents can call through the standardized tool layer.
mcp_server = MCPServer()
mcp_server.register_tool("web_search", "Search the web", lambda query="": {"results": [f"Search results for: {query}"]})
mcp_server.register_tool("calculator", "Perform calculations", lambda expression="": {"result": eval(expression) if expression else 0})
mcp_server.register_tool("database_query", "Query the database", lambda query="": {"results": []})
mcp_server.register_tool("file_read", "Read a file", lambda path="": {"content": f"File content of {path}"})
mcp_server.register_tool("api_call", "Make an API call", lambda endpoint="", method="GET": {"status": "ok"})

# STEP 4f: Construct retrieval-augmented generation and workflow services.
rag_pipeline = RAGPipeline(llm_caller=llm_caller, embedding_model=settings.EMBEDDING_MODEL)

workflows = {
    "research": ResearchGraph(llm_caller),
    "trading": TradingGraph(llm_caller),
    "analysis": AnalysisGraph(llm_caller),
}

# STEP 4g: Prepare evaluation benchmarks and the optional fine-tuning service.
evaluator = Evaluator(llm_caller)
benchmarks = BenchmarkSuite(evaluator)
benchmarks.setup_default_benchmarks()
ft_trainer = FineTuningTrainer(settings.FT_OUTPUT_DIR)

log.info(f"  Active model: {llm_provider._get_available()[0].name if llm_provider._get_available() else 'local'}")
log.info(f"  Agents registered: {len(orchestrator._agent_registry)}")
log.info(f"  MCP tools: {len(mcp_server.protocol._tools)}")
log.info(f"  Guardrails: pii={settings.PII_DETECTION}, injection={settings.INJECTION_DETECTION}")
log.info("=" * 70)

# STEP 5: Create the FastAPI application and declare its public metadata.
# ===== FastAPI Application =====
app = FastAPI(
    title="AI Trading Intelligence System",
    description=(
        "Complete end-to-end AI Agent application with multi-agents, RAG, MCP, "
        "guardrails, observability, evaluations, and fine-tuning. "
        "Technologies: LangChain, LangGraph, CrewAI, VectorDB, Tool/Function Calling, "
        "Memory Management, Agent Gateway, Agent Loops, AI Graphs / Graph Engineering "
        "(10 topologies), REAct Patterns, All Prompting Types, LoRA/QLoRA, and Governance."
    ),
    version="2.0.0",
)

# STEP 6: Install cross-origin policy first, then optionally add production security middleware.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# ===== Security middleware (added in v2.0 followups) =====
# In production set ENABLE_SECURITY_MIDDLEWARE=true; the static-blocked
# UAs (sqlmap/nikto/...) and the 240 req/min/IP+route rate limit protect the
# FastAPI surface without changing the existing endpoints.
if os.getenv("ENABLE_SECURITY_MIDDLEWARE", "true").lower() in ("1", "true", "yes"):
    # Starlette add_middleware is LIFO so the LAST call here becomes the
    # OUTERMOST layer (first to see a request). We deliberately add in the
    # reverse of the natural request flow so banned UAs are dropped BEFORE
    # we burn a request-id allocation + a rate-limit token on them.
    app.add_middleware(SecurityHeadersMiddleware)       # innermost on request (adds response headers)
    app.add_middleware(RequestIDMiddleware)              # counter, then echo
    app.add_middleware(SimpleRateLimiter,
                       max_requests=int(os.getenv("RATE_LIMIT_PER_ROUTE", "240")),
                       window_seconds=int(os.getenv("RATE_LIMIT_WINDOW", "60")))
    app.add_middleware(BlockedUserAgentMiddleware)       # outermost on request (cheapest reject)

# STEP 7: Import route modules, inject their runtime dependencies, and mount the stable API prefix.
from src.api.agents import router as agents_router, init_agents_routes
from src.api.rag import router as rag_router, init_rag_routes
from src.api.gateway import router as gateway_router, init_gateway_routes
from src.api.workflows import router as workflows_router, init_workflows_routes
from src.api.evaluations import router as eval_router, init_eval_routes
from src.api.observability import router as obs_router, init_obs_routes
from src.api.fine_tuning import router as ft_router, init_ft_routes

init_agents_routes(orchestrator)
init_rag_routes(rag_pipeline)
init_gateway_routes(gateway)
init_workflows_routes(workflows)
init_eval_routes(evaluator, benchmarks)
init_obs_routes(tracer, metrics)
init_ft_routes(ft_trainer)

# STEP 7a: Keep all versioned HTTP routers under one explicit prefix for client compatibility.
API_PREFIX = "/api/v1"
app.include_router(agents_router, prefix=API_PREFIX)
app.include_router(rag_router, prefix=API_PREFIX)
app.include_router(gateway_router, prefix=API_PREFIX)
app.include_router(workflows_router, prefix=API_PREFIX)
app.include_router(eval_router, prefix=API_PREFIX)
app.include_router(obs_router, prefix=API_PREFIX)
app.include_router(ft_router, prefix=API_PREFIX)
app.include_router(mcp_server.get_router(), prefix=API_PREFIX)

# STEP 8: Mount optional live trading, websocket, analytics, and feature routers without preventing startup.
try:
    from src.api.trading import router as trading_router
    app.include_router(trading_router, prefix=API_PREFIX)
    log.info("  Trading engine: 300+ assets, OMS, Portfolio, Scanner, AI Agents, Options, Risk")
except ImportError as e:
    log.warning(f"Trading module import failed: {e}")

# Live-data + AI executor + WebSocket routes (new in v2.0)
try:
    from src.api.live import router as live_router
    app.include_router(live_router, prefix=API_PREFIX)
    log.info("  Live data: Yahoo Finance + CoinGecko + AlphaVantage (TTL cache)")
except ImportError as e:
    log.warning(f"Live data module import failed: {e}")

try:
    from src.api.ws import router as ws_router
    app.include_router(ws_router)
    log.info("  WebSocket: /ws/prices/{symbol}, /ws/prices, /ws/agent-feed")
except ImportError as e:
    log.warning(f"WebSocket module import failed: {e}")

# Analytics + universe + free data providers (10k-feature expansion: 11 endpoints).
try:
    from src.api.analytics import router as analytics_router
    app.include_router(analytics_router, prefix=API_PREFIX)
    log.info(
        "  Analytics: /universe/*, /ta/*, /risk/*, /data/{fred,edgar,stooq}/* (%d routes)",
        len(analytics_router.routes),
    )
except ImportError as e:
    log.warning(f"Analytics module import failed: {e}")

# Features Plus: 13 additional robust real-time features (GEX, correlation-network, ...).
try:
    from src.api.features_plus import router as features_plus_router
    app.include_router(features_plus_router, prefix=API_PREFIX)
    log.info(
        "  Features Plus: /features/options/gex, /features/risk/correlation-network, "
        "/features/portfolio/health, /features/market/sentiment-matrix, "
        "/features/options/vol-surface-3d, /features/regime/transitions, "
        "/features/market/liquidity, /features/flow/vpin+whales, "
        "/features/data/alternative/insider+congress+darkpool, /features/macro/cycle-clock (%d routes)",
        len(features_plus_router.routes),
    )
except ImportError as e:
    log.warning(f"Features Plus module import failed: {e}")

# ============================================================================
# STEP 7g: Mount the globalisation surface (196-country regime registry).
# Serves the TradeWorld regime data (src/globalization/countries_data.py) so
# jurisdiction gating (sanctions risk, EU, crypto allowance, education-only)
# is available to every service from one source of truth.
# ============================================================================
try:
    from src.api.globalization import router as global_router
    app.include_router(global_router, prefix=API_PREFIX)
    log.info(
        "  Global: /global/countries, /global/countries/{iso2}, /global/regions, "
        "/global/locales, /global/disclaimer, /global/stats (%d routes)",
        len(global_router.routes),
    )
except ImportError as e:
    log.warning(f"Globalisation module import failed: {e}")

# ============================================================================
# STEP 7g2: Mount the TradeWorld paper-trading + advisor surface.
# Ports the TradeWorld scaffold endpoints (src/tradeworld + src/api/tradeworld):
# deterministic paper quotes, order validation/fills (lot/tick, buy power,
# SGX stamp duty), portfolio P&L, and the mock advisor card with
# prompt-injection refusal.
# ============================================================================
try:
    from src.api.tradeworld import router as tradeworld_router
    app.include_router(tradeworld_router, prefix=API_PREFIX)
    log.info(
        "  TradeWorld: /tradeworld/countries, /instruments, /quote/{symbol}, "
        "/portfolio, /orders, /advisor (%d routes)",
        len(tradeworld_router.routes),
    )
except ImportError as e:
    log.warning(f"TradeWorld module import failed: {e}")

# ============================================================================
# STEP 7g3: Mount the Broker Suite surface (moomoo / IBKR Mobile / Kite-style).
# Adds the multi-market broker features on top of the existing tradeworld surface:
#   /broker/account, /funds (+currency conversion), /currencies/rates
#   /broker/markets, /universe, /quote/{symbol}, /depth/{symbol}   (multi-market + Level-2)
#   /broker/screener (+/run)                                       (prebuilt screens)
#   /broker/options/chain/{symbol}                                 (strikes + Greeks)
#   /broker/futures                                                (NSE/CME blocks)
#   /broker/margin (+/calculator)                                  (SPAN-style buying power)
#   /broker/orders                                                 (market/limit/stop/stop_limit/bracket)
#   /broker/positions, /holdings, /portfolio/analytics             (PnL, allocations, rebalance)
#   /broker/calendar/{dividends,earnings,ipos}                     (corporate calendars)
#   /broker/watchlists, /alerts (+create/delete/check)             (watchlists + price alerts)
# ============================================================================
try:
    from src.api.broker import router as broker_router
    app.include_router(broker_router, prefix=API_PREFIX)
    log.info(
        "  BrokerSuite: /broker/markets, /quote, /depth, /screener, /options/chain, "
        "/futures, /margin, /orders, /positions, /portfolio/analytics, /calendar, "
        "/watchlists, /alerts (%d routes)",
        len(broker_router.routes),
    )
except ImportError as e:
    log.warning(f"BrokerSuite module import failed: {e}")

# ============================================================================
# STEP 7g4: Mount the Broker AI & Analytics surface (v2.1).
# Wires the previously build-only broker modules over REST:
#   /broker/ai/chat (+quick-prompts, history)   — ChatGPT-style assistant with
#                                                 tool-calling over broker state
#   /broker/news, /broker/news/sentiment[/{sym}]— AI newswire + sentiment gauge
#   /broker/strategies (+analyze, suggest)      — multi-leg options strategy lab
#   /broker/risk/{report,var,es,beta,stress,concentration} — RiskLab suite
#   /broker/performance/{equity-curve,drawdown,daily-pnl,metrics,monthly-returns}
# The broker WebSocket quote streamer (/ws/quotes, /ws/stats) is mounted too so
# the frontend gets moomoo-style live tick streaming.
# ============================================================================
try:
    from src.api.broker_ai import router as broker_ai_router
    app.include_router(broker_ai_router, prefix=API_PREFIX)
    # NOTE: mounted WITHOUT the /api/v1 prefix so /ws/quotes aligns with the existing
    # /ws/prices + /ws/agent-feed family (the frontend WS base is host-root /ws).
    from src.broker.ws import router as broker_ws_router
    app.include_router(broker_ws_router)
    log.info(
        "  BrokerAI: /broker/ai/chat, /broker/news, /broker/strategies, "
        "/broker/risk/*, /broker/performance/* + WS /ws/quotes (%d routes)",
        len(broker_ai_router.routes) + len(broker_ws_router.routes),
    )
except ImportError as e:
    log.warning(f"BrokerAI module import failed: {e}")


# ============================================================================
# STEP 7b: Mount the enterprise AI engine control surface.
try:
    from src.api.platform import router as platform_router
    app.include_router(platform_router, prefix=API_PREFIX)
    log.info(
        "  Platform: /platform/awareness/*, /platform/loops/*, /platform/react/*, "
        "/platform/patterns/*, /platform/graphs/*, /platform/mcp-tools, "
        "/platform/status (%d routes)",
        len(platform_router.routes),
    )
except ImportError as e:
    # Optional surface: never fail startup if the platform module is unavailable.
    log.warning(f"Platform module import failed: {e}")

# ============================================================================
# STEP 7c: Mount the Graph Engineering control surface.
# Exposes the complete AI graph catalogue (src/core/graph/) over REST:
#   10 topology types (chain, DAG, cyclic, conditional, parallel map-reduce,
#   supervisor, state-machine, streaming, consensus, retry), 11 production
#   presets, design-diagram generation (Mermaid / Graphviz DOT / ASCII / JSON),
#   checkpointed runs, human-in-the-loop approval + resume, and run history.
# ============================================================================
try:
    from src.api.graph_engineering import router as graph_engineering_router
    app.include_router(graph_engineering_router, prefix=API_PREFIX)
    log.info(
        "  Graph Engineering: /graph-engineering/topologies, /presets, /run, "
        "/runs, /visualize, /stats (%d routes)",
        len(graph_engineering_router.routes),
    )
except ImportError as e:
    # Optional surface: never fail startup if graph engineering is unavailable.
    log.warning(f"Graph Engineering module import failed: {e}")

# STEP 9: Mount cloud deployment and MLOps capabilities after the core API is ready.
# ===== Cloud deployment + MLOps routers (AWS/Azure/GCP + full MLOps stack) =====
# src/cloud/aws.py       -> AWS services catalogue + CFN templates
# src/cloud/azure.py     -> Azure services catalogue + ARM templates
# src/cloud/gcp.py       -> GCP services catalogue + deployment instructions
# src/mlops/tracking.py  -> ExperimentTracker + ModelRegistry + FeatureStore
#                           + PipelineOrchestrator + DeploymentOrchestrator
# src/api/deploy.py      -> /api/v1/deploy/* and /api/v1/mlops/* endpoints
# src/api/dashboard.py   -> /dashboard/* serves unified HTML dashboard
try:
    app.include_router(deploy_router, prefix=API_PREFIX)
    log.info(
        "  Cloud+MLOps: AWS(%d) + Azure(%d) + GCP(%d) = %d services + "
        "ExperimentTracker/ModelRegistry/FeatureStore/PipelineOrchestrator/DeploymentOrchestrator",
        _cloud_aws.stats()["services_supported"],
        _cloud_azure.stats()["services_supported"],
        _cloud_gcp.stats()["services_supported"],
        _cloud_aws.stats()["services_supported"]
        + _cloud_azure.stats()["services_supported"]
        + _cloud_gcp.stats()["services_supported"],
    )
except Exception as e:
    log.warning(f"Cloud/MLOps router mount failed: {e}")

# STEP 10: Expose the unified dashboard after API routers so the UI can consume the mounted endpoints.
# Dashboard router serves the unified HTML one-pager at /dashboard/
try:
    init_dashboard_routes(app)
    log.info("  Dashboard: GET /dashboard/ — unified 23-module HTML one-pager (html_v1/DASHBOARD.html)")
except Exception as e:
    log.warning(f"Dashboard router mount failed: {e}")

# Background scheduler state
_scheduler_task: Optional[asyncio.Task] = None
_nl_monitor_task: Optional[asyncio.Task] = None
_agent_desk_task: Optional[asyncio.Task] = None
_scheduler_stop = asyncio.Event() if hasattr(asyncio, "Event") else None
_nl_watch_state = {"last": -1}  # arm-count transition tracker (no feed spam)

# Purpose: Define the async function `_agent_desk_loop` and its public responsibility:
# DYNAMIC LIVE AI TRADING — runs the autonomous agent desk cycle every 20s. Six
# specialized agents (momentum, contrarian, scalper, macro, risk, news) scan the
# live signals board, decide, and execute REAL paper trades; every fill streams to
# /ws/agent-feed and the /broker/agents UI. Controlled by settings.AGENT_DESK_ENABLED.
async def _agent_desk_loop():
    try:
        from src.broker import agent_desk
        from src.api.ws import publish_agent_event
    except Exception as e:
        log.warning(f"Agent desk unavailable: {e}")
        return
    log.info("Agent desk: autonomous AI trading every 20s (6 desks)")
    interval = int(getattr(settings, "AGENT_DESK_INTERVAL_SECONDS", 20))
    # Announce the desk going live once, so the feed shows a clear start marker.
    await publish_agent_event({"type": "agent_desk_live", "agents": 6, "interval_s": interval, "paper": True})
    while True:
        try:
            res = agent_desk.run_cycle()
            if res.get("executed"):
                log.info(f"[agent-desk] cycle {res['cycle']}: {res['executed']} actions "
                         f"in {res['ms']}ms ({res['candidates']} candidates)")
            await publish_agent_event({
                "type": "agent_desk_cycle",
                "cycle": res["cycle"],
                "candidates": res["candidates"],
                "actions": res["executed"],
                "ms": res["ms"],
                "paper": True,
            })
        except asyncio.CancelledError:
            raise
        except Exception as e:
            log.warning(f"[agent-desk] loop error: {e}")
        try:
            await asyncio.sleep(interval)
        except asyncio.CancelledError:
            raise

# Purpose: Define the async function `_nl_rule_monitor` and its public responsibility:
# REAL-TIME conditional-order execution — every 5s, evaluate all armed natural-language
# rules ("buy 10 AAPL if RSI drops below 30") against the live quote engine, fire
# qualifying ones through the paper pipeline, and push both trigger and arm events to
# the agent feed so the UI shows them live.
async def _nl_rule_monitor():
    try:
        from src.broker import nl_orders
        from src.api.ws import publish_agent_event
    except Exception as e:
        log.warning(f"NL rule monitor unavailable: {e}")
        return
    log.info("NL rule monitor: watching armed conditional orders every 5s")
    while True:
        try:
            # Heartbeat is NOT broadcast every tick — that flooded the agent feed.
            # Only arm/disarm transitions are announced; fills announce themselves.
            armed = nl_orders.list_rules(active_only=True)
            count = len(armed)
            if count != _nl_watch_state["last"]:
                _nl_watch_state["last"] = count
                await publish_agent_event({
                    "type": "nl_rules_watch",
                    "watching": count,
                    "symbols": sorted({r["symbol"] for r in armed}),
                })
            result = nl_orders.evaluate()
            for f in result.get("fired", []):
                rule = f.get("rule", {})
                await publish_agent_event({
                    "type": "nl_rule_triggered",
                    "ruleId": f["id"],
                    "symbol": rule.get("symbol"),
                    "side": rule.get("side"),
                    "qty": rule.get("qty"),
                    "condition": f"{rule.get('metric')} {rule.get('direction')} {rule.get('level')}",
                    "observedValue": f.get("observedValue"),
                    "outcome": f.get("outcome", {}),
                    "paper": True,
                })
                log.info(f"[nl-monitor] FIRED {rule.get('side')} {rule.get('qty')} {rule.get('symbol')} "
                         f"({rule.get('metric')} {rule.get('direction')} {rule.get('level')}) "
                         f"observed={f.get('observedValue')} outcome={f.get('outcome')}")
        except asyncio.CancelledError:
            raise
        except Exception as e:
            log.warning(f"[nl-monitor] loop error: {e}")
        try:
            await asyncio.sleep(5)
        except asyncio.CancelledError:
            raise

# STEP 11: Define core health, chat, websocket, and system-status endpoints.
# ===== Core Endpoints =====

# Purpose: Define the class `ChatRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ChatRequest(BaseModel):
    message: str
    model: str = ""
    system: str = ""
    effort: str = "high"
    user_id: str = "anonymous"
    use_agents: bool = False
    use_rag: bool = False


# Purpose: Define the async function `health_check` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@app.get("/health")
async def health_check():
    try:
        dpm = _get_data_mgr()
        data_status = dpm.stats()
    except Exception:
        data_status = {"providers": [], "cache": {"entries": 0}}
    return {
        "status": "healthy",
        "service": "AI Trading Intelligence System",
        "version": "2.0.0",
        "subsystems": {
            "gateway": "active", "agents": f"{len(orchestrator._agent_registry)} registered",
            "mcp": f"{len(mcp_server.protocol._tools)} tools", "rag": f"{rag_pipeline.retriever.count()} docs indexed",
            "memory": "active", "guardrails": "active",
            "observability": "active", "evaluations": "active",
            "fine_tuning": "active",
            "graph_engineering": "active",
            "live_data": data_status,
            "scheduler": f"{'active ' + str(settings.SCHEDULER_INTERVAL_SECONDS) + 's interval' if settings.SCHEDULER_ENABLED else 'disabled'}",
            "cloud": {
                "aws": _cloud_aws.stats(),
                "azure": _cloud_azure.stats(),
                "gcp": _cloud_gcp.stats(),
                "total_services": (
                    _cloud_aws.stats()["services_supported"]
                    + _cloud_azure.stats()["services_supported"]
                    + _cloud_gcp.stats()["services_supported"]
                ),
            },
            "mlops": _mlops_stats(),
        },
        "llm_providers": [p.name for p in llm_provider._providers if p.is_available()],
        "dashboard_url": "/dashboard/",
        "timestamp": datetime.now().isoformat(),
    }


# Purpose: Define the async function `chat` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@app.post("/api/v1/chat")
async def chat(req: ChatRequest):
    trace_id = tracer.start_trace("chat", attributes={"user_id": req.user_id})

    guard_result = await guardrails.validate_input(req.message, req.user_id)
    if not guard_result.get("passed", True):
        tracer.end_trace(trace_id)
        return {"status": "blocked", "reason": guard_result.get("results", []),
                "timestamp": datetime.now().isoformat()}

    if req.use_agents:
        agent = list(orchestrator._agent_registry.values())[0]
        state = await agent.execute(req.message, context={"user_id": req.user_id})
        tracer.end_trace(trace_id)
        return {"status": "success", "response": state.result, "confidence": state.confidence,
                "agent": state.agent_id, "steps": len(state.steps),
                "timestamp": datetime.now().isoformat()}

    if req.use_rag:
        rag_result = await rag_pipeline.query(req.message)
        tracer.end_trace(trace_id)
        return {"status": "success", **rag_result, "timestamp": datetime.now().isoformat()}

    llm_result = await llm_provider.complete(req.message, req.system)
    tracer.end_trace(trace_id)
    metrics.record_llm_call(llm_result.get("model", ""), llm_result.get("provider", ""),
                            llm_result.get("tokens", 0), 0.0)
    return {"status": "success", "response": llm_result.get("content", ""),
            "model": llm_result.get("model", ""), "provider": llm_result.get("provider", ""),
            "timestamp": datetime.now().isoformat()}


# Purpose: Define the async function `websocket_chat` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@app.websocket("/ws/chat")
async def websocket_chat(ws: WebSocket):
    await ws.accept()
    try:
        while True:
            data = await ws.receive_text()
            guard_result = await guardrails.validate_input(data)
            if not guard_result.get("passed", True):
                await ws.send_json({"status": "blocked", "reason": guard_result})
                continue
            result = await llm_provider.complete(data)
            await ws.send_json({"response": result.get("content", ""), "model": result.get("model", ""),
                                "timestamp": datetime.now().isoformat()})
    except WebSocketDisconnect:
        pass


# Purpose: Define the async function `system_status` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@app.get("/api/v1/system/status")
async def system_status():
    try:
        storage_stats = await _storage.stats()
    except Exception as e:
        storage_stats = {"error": str(e)}
    try:
        dpm = _get_data_mgr()
        data_status = dpm.stats()
    except Exception:
        data_status = {}
    return {
        "status": "operational",
        "version": "2.0.0",
        "subsystems": {
            "gateway": gateway.stats(),
            "agents": orchestrator.stats(),
            "mcp": mcp_server.protocol.get_stats(),
            "rag": rag_pipeline.stats(),
            "memory": memory.stats(),
            "guardrails": guardrails.get_stats(),
            "observability": {"tracing": tracer.stats(), "metrics": metrics.summary()},
            "evaluations": evaluator.stats(),
            "fine_tuning": {"runs": len(ft_trainer.get_runs())},
            "storage": storage_stats,
            "live_data": data_status,
        },
        "llm_providers": llm_provider.stats(),
        "timestamp": datetime.now().isoformat(),
    }


# STEP 12: Define application lifecycle hooks for seed data, storage, live providers, and scheduler cleanup.
# ===== Startup/Shutdown Events =====

# Purpose: Define the async function `startup` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@app.on_event("startup")
async def startup():
    # STEP 12a: Seed retrieval data, initialize durable storage, initialize providers, and start scheduling.
    log.info("System started successfully")
    sample_docs = [
        {"content": "AI agents are autonomous systems that perceive, reason, and act in their environment.", "doc_id": "ai_agents_1"},
        {"content": "RAG combines retrieval from external knowledge bases with LLM generation for grounded responses.", "doc_id": "rag_1"},
        {"content": "MCP provides a standardized protocol for AI models to access tools and resources.", "doc_id": "mcp_1"},
        {"content": "Fine-tuning with LoRA enables efficient model adaptation by training low-rank matrices.", "doc_id": "lora_1"},
        {"content": "Guardrails protect AI systems through input validation, PII detection, and output moderation.", "doc_id": "guardrails_1"},
    ]
    rag_pipeline.ingest_batch(sample_docs)
    log.info(f"Seeded {len(sample_docs)} documents into RAG pipeline")

    # Initialize storage schema (idempotent)
    try:
        async with _sqlite_connect() as _conn:
            for _stmt in _SCHEMA:
                await _conn.execute(_stmt)
            await _conn.commit()
        log.info("Storage: SQLite schema ready")
    except Exception as e:
        log.warning(f"Storage init failed (will retry on first call): {e}")

    # Initialize live-data provider singleton
    try:
        dpm = _get_data_mgr()
        log.info(f"Live data providers: {[p.name for p in dpm.providers]}")
    except Exception as e:
        log.warning(f"Live data init failed: {e}")

    # Schedule the periodic agent loop if enabled
    global _scheduler_task, _nl_monitor_task, _agent_desk_task
    if settings.SCHEDULER_ENABLED:
        _scheduler_task = asyncio.create_task(_scheduled_agent_loop(), name="scheduled-agent-loop")
        log.info(f"Scheduled agent loop: every {settings.SCHEDULER_INTERVAL_SECONDS}s, "
                 f"top {settings.SCHEDULER_TOP_MOVERS_LIMIT} movers")
    # Real-time conditional-order monitor ("buy X if RSI < 30" rules execute live).
    _nl_monitor_task = asyncio.create_task(_nl_rule_monitor(), name="nl-rule-monitor")
    # Autonomous AI agent trading desk (6 desks, real paper fills, 20s cadence).
    if getattr(settings, "AGENT_DESK_ENABLED", True):
        _agent_desk_task = asyncio.create_task(_agent_desk_loop(), name="agent-desk-loop")
        log.info("Agent desk: enabled (toggle per-desk via /broker/agents UI)")


# Purpose: Define the async function `shutdown` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@app.on_event("shutdown")
async def shutdown():
    # STEP 12b: Cancel background work cleanly before allowing the process to exit.
    global _scheduler_task, _nl_monitor_task, _agent_desk_task
    for task, name in ((_scheduler_task, "scheduled agent loop"), (_nl_monitor_task, "NL rule monitor"), (_agent_desk_task, "agent desk loop")):
        if task is not None and not task.done():
            task.cancel()
            try:
                await task
            except (asyncio.CancelledError, Exception):
                pass
            log.info(f"{name} cancelled")
    log.info("System shutdown complete")


# Purpose: Define the async function `_scheduled_agent_loop` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def _scheduled_agent_loop():
    # STEP 12c: Repeatedly fetch movers, generate consensus signals, and publish feed events.
    """Periodically analyse top movers via the live-data provider + publish to agent feed."""
    try:
        from src.api.ws import publish_agent_event
        from src.api import trading as _t
    except Exception:
        _t = None

    while True:
        try:
            dpm = _get_data_mgr()
            if _t is not None:
                candidates = _t.market_engine.get_top_gainers(settings.SCHEDULER_TOP_MOVERS_LIMIT) + \
                              _t.market_engine.get_top_losers(settings.SCHEDULER_TOP_MOVERS_LIMIT)
                symbols = list({c["symbol"] for c in candidates})[:settings.SCHEDULER_TOP_MOVERS_LIMIT]
                if symbols:
                    snapshots = await dpm.snapshots_bulk(symbols)
                    events = []
                    for sym in symbols:
                        snap = snapshots.get(sym) or _t.market_engine.get_snapshot(sym)
                        if not snap:
                            continue
                        md = {
                            "symbol": sym, "close": [snap.price], "high": [snap.high], "low": [snap.low],
                            "volume": [snap.volume], "price": snap.price, "prev_price": snap.prev_close,
                            "pe_ratio": getattr(snap, "pe_ratio", 0.0) or 20.0,
                            "dividend_yield": getattr(snap, "dividend_yield", 0.0) or 0.02,
                            "sector": getattr(snap, "sector", "") or "Technology",
                            "news_sentiment": 0.0, "fear_greed_index": 50.0, "vix": 14.0, "put_call_ratio": 1.0,
                        }
                        try:
                            sig = _t.ai_manager.generate_consensus(sym, md)
                            events.append({
                                "symbol": sym,
                                "action": sig.action.value if hasattr(sig.action, "value") else str(sig.action),
                                "confidence": round(getattr(sig, "confidence", 0.0), 4),
                                "reasoning": getattr(sig, "reasoning", ""),
                                "price": snap.price,
                                "source": getattr(snap, "source", "sim"),
                            })
                        except Exception as e:
                            log.debug(f"[scheduler] consensus failed for {sym}: {e}")
                    await publish_agent_event({"type": "scheduled_scan", "count": len(events),
                                                "symbols": [e["symbol"] for e in events],
                                                "events": events,
                                                "interval_s": settings.SCHEDULER_INTERVAL_SECONDS})
                    log.info(f"[scheduler] scanned {len(events)} symbols, broadcast to feed")
        except asyncio.CancelledError:
            raise
        except Exception as e:
            log.warning(f"[scheduler] loop error: {e}")
        try:
            await asyncio.sleep(settings.SCHEDULER_INTERVAL_SECONDS)
        except asyncio.CancelledError:
            raise


# STEP 13: Define lazy database helpers and schema constants used by the startup hook.
# Lazy import helpers used in startup so they don't break module-level chain
import aiosqlite as _aiosqlite
_db_path_attr = "DATABASE_URL"
_db_path_str = str(getattr(settings, _db_path_attr, str(DATA_DIR / "trading.db")).replace("sqlite+aiosqlite:///", ""))
# Purpose: Define the function `_sqlite_connect` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _sqlite_connect():
    return _aiosqlite.connect(_db_path_str)
_SCHEMA = [
    "CREATE TABLE IF NOT EXISTS orders (order_id TEXT PRIMARY KEY, symbol TEXT NOT NULL, side TEXT NOT NULL, order_type TEXT NOT NULL, quantity REAL NOT NULL, price REAL, stop_price REAL, status TEXT NOT NULL, time_in_force TEXT, notes TEXT, source TEXT, created_at REAL NOT NULL, updated_at REAL NOT NULL, payload TEXT)",
    "CREATE INDEX IF NOT EXISTS idx_orders_symbol_status ON orders(symbol, status)",
    "CREATE TABLE IF NOT EXISTS positions (symbol TEXT PRIMARY KEY, quantity REAL NOT NULL, avg_entry REAL NOT NULL, current_price REAL NOT NULL, sector TEXT, asset_class TEXT, updated_at REAL NOT NULL, payload TEXT)",
    "CREATE TABLE IF NOT EXISTS alerts (id TEXT PRIMARY KEY, symbol TEXT NOT NULL, alert_type TEXT NOT NULL, condition_value REAL, message TEXT, is_active INTEGER NOT NULL DEFAULT 1, created_at REAL NOT NULL, payload TEXT)",
    "CREATE TABLE IF NOT EXISTS agent_checkpoints (checkpoint_id TEXT PRIMARY KEY, agent_name TEXT NOT NULL, task TEXT NOT NULL, step INTEGER NOT NULL, status TEXT NOT NULL, created_at REAL NOT NULL, payload TEXT NOT NULL)",
    "CREATE INDEX IF NOT EXISTS idx_checkpoints_agent ON agent_checkpoints(agent_name, created_at)",
    "CREATE TABLE IF NOT EXISTS rag_documents (doc_id TEXT PRIMARY KEY, source TEXT, doc_type TEXT, created_at REAL NOT NULL, payload TEXT)",
]  # type: ignore[name-defined]  # noqa: E501


# STEP 14: When executed directly, hand the fully configured application to Uvicorn.
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.APP_HOST, port=settings.APP_PORT, log_level=settings.LOG_LEVEL.lower())

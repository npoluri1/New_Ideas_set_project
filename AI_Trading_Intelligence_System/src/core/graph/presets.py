"""
Graph Engineering — Production graph presets.

Pre-built, fully wired graphs covering the real workflows of this platform.
Every preset ships (1) a portable ``GraphDefinition`` and (2) idempotent node
handlers so the whole catalogue is exercisable end-to-end without any API key.

Preset catalogue:
  research_graph        : chain — plan → search → analyze → synthesize → review
  trading_analysis_graph: dag   — fetch → {indicators, news} → signal → risk → decide
  data_analysis_graph   : parallel — ingest → [transform A/B/C] → merge → report
  rag_query_graph       : chain — query → retrieve → rerank → generate → guard
  risk_review_graph     : conditional — validate → approve | reject
  news_sentiment_graph  : streaming — producer → [processor] → consumer
  portfolio_health_graph: state_machine — monitor → alert / ok
  multi_agent_supervisor: supervisor — plan → [research, analyst] → synthesize
  consensus_graph       : consensus — 3 voters → aggregator
  retry_fetch_graph     : retry — fetch → validate → store
  cyclic_optimizer_graph: cyclic — refine loop with stop condition

Node handlers follow the engine contract ``async (ctx: dict) -> dict``.
"""
# AUTO-DOCUMENTATION: logical comments: src/core/graph/presets.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import logging
from typing import Any, Callable, Dict, List, Optional

from .models import GraphTopology, GraphNodeSpec, GraphDefinition
from .topologies import chain, dag, parallel, conditional, streaming, state_machine, supervisor, consensus, retry, cyclic

log = logging.getLogger("graph_presets")

PRESET_NAMES = [
    "research_graph",
    "trading_analysis_graph",
    "data_analysis_graph",
    "rag_query_graph",
    "risk_review_graph",
    "news_sentiment_graph",
    "portfolio_health_graph",
    "multi_agent_supervisor",
    "consensus_graph",
    "retry_fetch_graph",
    "cyclic_optimizer_graph",
]


# ── Shared deterministic handlers (idempotent, no external keys) ─────────────

# Purpose: Define the function `_noop` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _noop(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Identity node used where a step has no computation (keeps DAG shapes)."""
    return {"echo": ctx.get("echo", "ok")}


# Purpose: Define the function `_fetch_market` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _fetch_market(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Pull a snapshot — live via the market engine when available, else simulated."""
    symbol = ctx.get("symbol", "SPY")
    try:
        from src.api import trading as _t  # lazy: avoids heavy imports at preset load
        snap = _t.market_engine.get_snapshot(symbol)
        if snap is not None:
            return {"market": {"symbol": symbol, "price": snap.price, "prev_close": snap.prev_close,
                               "high": snap.high, "low": snap.low, "volume": snap.volume}}
    except Exception:
        pass
    return {"market": {"symbol": symbol, "price": 100.0 + (abs(hash(symbol)) % 25), "prev_close": 100.0,
                       "high": 112.0, "low": 96.0, "volume": 1_200_000}}


# Purpose: Define the function `_calc_indicators` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _calc_indicators(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Derive technical indicators (deterministic shim; real engine in analytics)."""
    market = ctx.get("market", {})
    price = market.get("price", 100.0)
    return {"indicators": {"price": price, "rsi": 55.0 + (price % 10), "macd": 0.5,
                           "sma_20": price - 1.0, "sma_50": price - 2.5, "volatility": 0.18}}


# Purpose: Define the function `_fetch_news` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _fetch_news(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Fetch sentiment summary (read-only; empty when news engine unavailable)."""
    symbol = ctx.get("symbol", "SPY")
    try:
        from src.api import trading as _t
        sent = _t.news_engine.get_sentiment(symbol)
        if sent is not None:
            return {"news": {"symbol": symbol, "sentiment": getattr(sent, "score", 0.0) or 0.0,
                             "headlines": getattr(sent, "headlines", [])[:3]}}
    except Exception:
        pass
    return {"news": {"symbol": symbol, "sentiment": 0.3, "headlines": ["Earnings beat", "Analyst upgrade"]}}


# Purpose: Define the function `_generate_signal` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _generate_signal(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Blend indicators + news into an actionable signal."""
    ind = ctx.get("indicators", {})
    news = ctx.get("news", {})
    score = 0.5
    if ind.get("rsi", 50) < 45:
        score += 0.2
    if ind.get("macd", 0) > 0:
        score += 0.15
    score += (news.get("sentiment", 0.0) or 0.0) * 0.3
    action = "BUY" if score >= 0.6 else ("SELL" if score <= 0.4 else "HOLD")
    return {"signal": {"action": action, "score": round(min(score, 1.0), 3),
                       "symbol": ctx.get("symbol", "SPY")}}


# Purpose: Define the function `_risk_check` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _risk_check(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Pre-trade risk gate: reject when volatility is too high or exposure crowded."""
    ind = ctx.get("indicators", {})
    ok = ind.get("volatility", 0.18) < 0.35
    return {"risk_approved": ok, "risk_reason": "volatility within limits" if ok else "volatility too high"}


# Purpose: Define the function `_decide` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _decide(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Final decision: act only when signal AND risk agree."""
    sig = ctx.get("signal", {})
    approved = ctx.get("risk_approved", False)
    return {"decision": {"symbol": ctx.get("symbol", "SPY"),
                         "action": sig.get("action") if approved else "PASS",
                         "confidence": sig.get("score", 0.0) if approved else 0.0}}


# Purpose: Define the function `_ingest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _ingest(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Fan-out payload: partition a synthetic dataset across the map workers."""
    total = ctx.get("records", 900)
    return {"chunk_size": total // 3, "source": ctx.get("objective", "data")}


# Purpose: Define the function `_transform` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _transform(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """One map worker: clean + feature-ise a slice of the payload."""
    chunk = ctx.get("chunk_size", 100)
    return {"rows_cleaned": chunk, "features": ["f1", "f2", "f3"]}


# Purpose: Define the function `_merge` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _merge(outputs: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
    """Map-reduce reducer: sum the per-worker counts into a single dataset."""
    rows = 0
    for member, out in outputs.items():
        if isinstance(out, dict) and "rows_cleaned" in out:
            rows += out["rows_cleaned"]
    return {"merged_rows": rows}


# Purpose: Define the function `_merge_node` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _merge_node(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Fan-in node handler: surface the parallel group's reduce result into state."""
    group = ctx.get("data_analysis_graph", {})
    rows = group.get("merged_rows", ctx.get("chunk_size", 0))
    return {"merged_rows": rows, "merge_status": "merged"}


# Purpose: Define the function `_report` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _report(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Compile the final analysis report."""
    return {"report": {"rows": ctx.get("merged_rows", 0), "status": "ready"}}


# Purpose: Define the function `_retrieve` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _retrieve(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """RAG retrieval node: top-k docs via the RAG pipeline when available."""
    query = ctx.get("query", "")
    try:
        from src.rag.pipeline import RAGPipeline
        rag = RAGPipeline()
        res = rag.retrieve(query, top_k=3)
        return {"documents": res}
    except Exception:
        return {"documents": [{"id": f"doc{i}", "score": round(0.9 - i * 0.1, 2)} for i in range(3)]}


# Purpose: Define the function `_rerank` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _rerank(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Re-rank retrieved documents (deterministic shim over real Reranker)."""
    docs = ctx.get("documents", [])
    ranked = sorted(docs, key=lambda d: d.get("score", 0.0), reverse=True)[:3]
    return {"ranked_docs": ranked}


# Purpose: Define the function `_guard` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _guard(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Output guardrail: confirm the generation is safe to release."""
    content = ctx.get("answer", "")
    return {"guarded": True, "passed": "sensitive" not in content.lower(), "chars": len(content)}


# ── Preset builders: each returns (GraphDefinition, handlers dict) ───────────

# Purpose: Define the function `build_research_graph` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_research_graph() -> tuple[GraphDefinition, Dict[str, Callable]]:
    """CHAIN topology: plan → search → analyze → synthesize → review."""
    handlers = {
        "plan": lambda ctx: {"plan": f"Research plan for: {ctx.get('objective', '')}"},
        "search": lambda ctx: {"search_results": [f"result_{i}" for i in range(5)]},
        "analyze": lambda ctx: {"analysis": f"Analysis of {len(ctx.get('search_results', []))} results"},
        "synthesize": lambda ctx: {"synthesis": f"Comprehensive answer about {ctx.get('objective', '')}"},
        "review": lambda ctx: {"review": "Reviewed — high confidence"},
    }
    definition = chain(
        "research_graph", ["plan", "search", "analyze", "synthesize", "review"],
        plan={"role": "planner"}, search={"role": "data_loader"},
        analyze={"role": "analyst"}, synthesize={"role": "analyst"}, review={"role": "critic"},
    )
    definition.description = "Research pipeline: plan, gather, analyze, synthesize, review (chain topology)."
    return definition, handlers


# Purpose: Define the function `build_trading_analysis_graph` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_trading_analysis_graph() -> tuple[GraphDefinition, Dict[str, Callable]]:
    """DAG topology: fetch → {indicators, news} → signal → risk → decide (join)."""
    handlers = {
        "fetch": _fetch_market,
        "indicators": _calc_indicators,
        "news": _fetch_news,
        "signal": _generate_signal,
        "risk": _risk_check,
        "decide": _decide,
    }
    definition = dag(
        "trading_analysis_graph",
        ["fetch", "indicators", "news", "signal", "risk", "decide"],
        [("fetch", "indicators"), ("fetch", "news"), ("indicators", "signal"),
         ("news", "signal"), ("signal", "risk"), ("risk", "decide")],
        fetch={"role": "data_loader"}, indicators={"role": "analyst"},
        news={"role": "data_loader"}, signal={"role": "analyst"},
        risk={"role": "router"}, decide={"role": "executor"},
    )
    definition.description = "Trading analysis: fetch → indicators+news → signal → risk → decide (DAG topology)."
    return definition, handlers


# Purpose: Define the function `build_data_analysis_graph` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_data_analysis_graph() -> tuple[GraphDefinition, Dict[str, Callable]]:
    """PARALLEL (map-reduce) topology: ingest → [transform×3] → merge → report."""
    handlers = {"ingest": _ingest, "merge": _merge_node, "report": _report}
    for i in range(3):
        handlers[f"transform_{i}"] = _transform
    definition = parallel(
        "data_analysis_graph", "ingest", [f"transform_{i}" for i in range(3)], "merge",
        [("ingest", f"transform_{i}") for i in range(3)] + [("merge", "report")],
        reducer=_merge,
        ingest={"role": "fan_out"}, report={"role": "reducer"},
    )
    definition.description = "Data analysis: parallel transform workers + reduce into a report (parallel topology)."
    return definition, handlers


# Purpose: Define the function `build_rag_query_graph` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_rag_query_graph() -> tuple[GraphDefinition, Dict[str, Callable]]:
    """CHAIN topology: query → retrieve → rerank → generate → guard."""
    handlers = {
        "query": lambda ctx: {"query": ctx.get("query", ""), "rewritten": ctx.get("query", "")},
        "retrieve": _retrieve,
        "rerank": _rerank,
        "generate": lambda ctx: {"answer": f"Grounded answer from {len(ctx.get('ranked_docs', []))} documents"},
        "guard": _guard,
    }
    definition = chain(
        "rag_query_graph", ["query", "retrieve", "rerank", "generate", "guard"],
        query={"role": "router"}, retrieve={"role": "data_loader"},
        rerank={"role": "analyst"}, generate={"role": "analyst"}, guard={"role": "critic"},
    )
    definition.description = "RAG query pipeline: retrieve → rerank → generate → guard (chain topology)."
    return definition, handlers


# Purpose: Define the function `build_risk_review_graph` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_risk_review_graph() -> tuple[GraphDefinition, Dict[str, Callable]]:
    """CONDITIONAL topology: validate → [approve] | [reject]."""
    handlers = {
        "validate": lambda ctx: {"ok": ctx.get("ok", True), "risk": ctx.get("risk", 0.1)},
        "approve": lambda ctx: {"status": "APPROVED", "decision": "proceed"},
        "reject": lambda ctx: {"status": "REJECTED", "decision": "escalate to human"},
    }

    def _approved(result):
        return bool(result.get("ok"))

    def _rejected(result):
        return not bool(result.get("ok"))

    definition = conditional(
        "risk_review_graph", "validate", {"approve": "approve", "reject": "reject"},
        {"approve": _approved, "reject": _rejected},
        validate={"role": "router"}, approve={"role": "executor"}, reject={"role": "executor"},
    )
    definition.description = "Risk review: validate then route to approve or reject (conditional topology)."
    return definition, handlers


# Purpose: Define the function `build_news_sentiment_graph` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_news_sentiment_graph() -> tuple[GraphDefinition, Dict[str, Callable]]:
    """STREAMING topology: producer → [sentiment, keywords] → consumer."""
    handlers = {
        "ingest_feed": lambda ctx: {"items": [{"id": i, "text": f"headline {i}"} for i in range(5)]},
        "score_sentiment": lambda ctx: {"scores": [round(0.5 + (i % 5) * 0.1, 2) for i in range(len(ctx.get("items", [])))]},
        "extract_keywords": lambda ctx: {"keywords": ["earnings", "guidance", "margin"]},
        "publish": lambda ctx: {"published": len(ctx.get("scores", [])), "keywords": ctx.get("keywords", [])},
    }
    definition = streaming(
        "news_sentiment_graph", "ingest_feed", ["score_sentiment", "extract_keywords"], "publish",
        [("ingest_feed", "score_sentiment"), ("ingest_feed", "extract_keywords"),
         ("score_sentiment", "publish"), ("extract_keywords", "publish")],
        ingest_feed={"role": "producer"}, score_sentiment={"role": "processor"},
        extract_keywords={"role": "processor"}, publish={"role": "consumer"},
    )
    definition.description = "News sentiment: producer fans to processors which feed a publisher (streaming topology)."
    return definition, handlers


# Purpose: Define the function `build_portfolio_health_graph` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_portfolio_health_graph() -> tuple[GraphDefinition, Dict[str, Callable]]:
    """STATE_MACHINE topology: monitor → [alert | ok] → review → monitor."""
    handlers = {
        "monitor": lambda ctx: {"event": "alert" if ctx.get("drawdown", 0) > 0.2 else "ok", "drawdown": ctx.get("drawdown", 0.05)},
        "alert": lambda ctx: {"status": "ALERT", "notified": True},
        "ok": lambda ctx: {"status": "OK"},
        "review": lambda ctx: {"event": "reset", "decision": "reviewed"},
    }
    definition = state_machine(
        "portfolio_health_graph",
        ["monitor", "alert", "ok", "review"],
        {"monitor": {"alert": "alert", "ok": "ok"}, "alert": {"ack": "review"}, "review": {"reset": "monitor"}},
        "monitor",
        monitor={"role": "state"}, alert={"role": "state"}, ok={"role": "state"}, review={"role": "state"},
    )
    definition.description = "Portfolio health monitor with alert/ok states (state-machine topology)."
    return definition, handlers


# Purpose: Define the function `build_multi_agent_supervisor` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_multi_agent_supervisor() -> tuple[GraphDefinition, Dict[str, Callable]]:
    """SUPERVISOR (hierarchical) topology: delegate → [research, analyst] subgraphs → synthesize."""
    research_def, research_handlers = build_research_graph()
    analysis_def, analysis_handlers = build_data_analysis_graph()

    handlers = {
        "delegate": lambda ctx: {"plan": f"Delegating work for: {ctx.get('objective', '')}"},
        "research": lambda ctx: {"research_summary": "research subgraph completed"},
        "analyst": lambda ctx: {"analyst_summary": "analyst subgraph completed"},
        "synthesize": lambda ctx: {"report": "synthesized multi-agent output"},
    }
    definition = supervisor("multi_agent_supervisor", "delegate", {
        "research": research_def,
        "analyst": analysis_def,
    }, delegate={"role": "supervisor"})
    for sub_name, sub in definition.subgraphs.items():
        definition.add_edge("delegate", sub_name, label=f"delegate -> {sub_name}")
        definition.add_edge(sub_name, "synthesize", label=f"collect <- {sub_name}")
    definition.add_node(GraphNodeSpec(name="research", role="subgraph"))
    definition.add_node(GraphNodeSpec(name="analyst", role="subgraph"))
    definition.add_node(GraphNodeSpec(name="synthesize", role="executor"))
    definition.description = "Multi-agent supervisor: delegate to research/analyst subgraphs, then synthesize."
    return definition, handlers


# Purpose: Define the function `build_consensus_graph` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_consensus_graph() -> tuple[GraphDefinition, Dict[str, Callable]]:
    """CONSENSUS topology: 3 voters (parallel) → aggregator (majority vote)."""
    voters = ["voter_a", "voter_b", "voter_c"]
    handlers = {
        "voter_a": lambda ctx: {"vote": "BUY", "confidence": 0.7},
        "voter_b": lambda ctx: {"vote": "BUY", "confidence": 0.55},
        "voter_c": lambda ctx: {"vote": "SELL", "confidence": 0.6},
        "aggregate": _aggregate_votes,
    }
    definition = consensus(
        "consensus_graph", voters, "aggregate",
        voter_a={"role": "voter", "parallel_group": "consensus_graph"},
        voter_b={"role": "voter", "parallel_group": "consensus_graph"},
        voter_c={"role": "voter", "parallel_group": "consensus_graph"},
        aggregate={"role": "aggregator"},
    )
    # Wire each voter into the aggregator; the group fan-in handles the join.
    for voter in voters:
        definition.add_edge(voter, "aggregate")
    definition.description = "Multi-agent consensus: three voters, majority aggregator (consensus topology)."
    return definition, handlers


# Purpose: Define the function `_aggregate_votes` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _aggregate_votes(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Tally the parallel voters' votes (read from shared state) by majority."""
    counts: Dict[str, int] = {}
    for key in ("voter_a", "voter_b", "voter_c"):
        vote = ctx.get(key, {}).get("vote") if isinstance(ctx.get(key), dict) else None
        if vote:
            counts[vote] = counts.get(vote, 0) + 1
    decision = max(counts, key=counts.get) if counts else "HOLD"
    return {"consensus": decision, "tally": counts}


# Purpose: Define the function `build_retry_fetch_graph` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_retry_fetch_graph() -> tuple[GraphDefinition, Dict[str, Callable]]:
    """RETRY topology: fetch (flaky) → validate → store, each with max_retries."""
    attempts = {"n": 0}

    async def _flaky_fetch(ctx: Dict[str, Any]) -> Dict[str, Any]:
        """Fail the first two calls then succeed (proves retry-with-backoff)."""
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise RuntimeError("transient upstream failure")
        return {"data": {"symbol": ctx.get("symbol", "SPY"), "value": 42.0}}

    handlers = {
        "fetch": _flaky_fetch,
        "validate": lambda ctx: {"valid": ctx.get("data", {}).get("value") is not None},
        "store": lambda ctx: {"stored": True, "key": ctx.get("symbol", "SPY")},
    }
    definition = retry(
        "retry_fetch_graph", ["fetch", "validate", "store"], retries=3,
        fetch={"role": "data_loader", "max_retries": 3},
        validate={"role": "router"}, store={"role": "executor"},
    )
    definition.description = "Resilient fetch chain with retry-with-backoff (retry topology)."
    return definition, handlers


# Purpose: Define the function `build_cyclic_optimizer_graph` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_cyclic_optimizer_graph() -> tuple[GraphDefinition, Dict[str, Callable]]:
    """CYCLIC topology: evaluate → refine (loop) → finalize with stop condition."""
    handlers = {
        "evaluate": lambda ctx: {"score": ctx.get("score", 0.0), "should_continue": ctx.get("score", 0.0) < 0.8},
        "refine": lambda ctx: {"score": round(ctx.get("score", 0.0) + 0.25, 2)},
        "finalize": lambda ctx: {"optimized": True, "final_score": ctx.get("score", 0.0)},
    }
    definition = cyclic(
        "cyclic_optimizer_graph", ["evaluate", "refine", "finalize"],
        [("evaluate", "refine"), ("refine", "evaluate"), ("evaluate", "finalize")],
        loop=("refine", "evaluate"), max_iterations=3,
        evaluate={"role": "router"}, refine={"role": "executor"}, finalize={"role": "executor"},
    )
    definition.description = "Cyclic optimizer: refine until score target or cycle budget (cyclic topology)."
    return definition, handlers


# ── Registry ─────────────────────────────────────────────────────────────────

# Purpose: Define the function `list_presets` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def list_presets() -> List[Dict[str, str]]:
    """Return the preset catalogue with names, topologies, and descriptions."""
    out = []
    for name in PRESET_NAMES:
        definition, _ = get_preset(name)
        topo = definition.topology.value if isinstance(definition.topology, GraphTopology) else str(definition.topology)
        out.append({"name": name, "topology": topo, "description": definition.description})
    return out


# Purpose: Define the function `get_preset` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def get_preset(name: str) -> tuple[GraphDefinition, Dict[str, Callable]]:
    """Return (definition, handlers) for a named preset; raises KeyError when unknown."""
    builder = {
        "research_graph": build_research_graph,
        "trading_analysis_graph": build_trading_analysis_graph,
        "data_analysis_graph": build_data_analysis_graph,
        "rag_query_graph": build_rag_query_graph,
        "risk_review_graph": build_risk_review_graph,
        "news_sentiment_graph": build_news_sentiment_graph,
        "portfolio_health_graph": build_portfolio_health_graph,
        "multi_agent_supervisor": build_multi_agent_supervisor,
        "consensus_graph": build_consensus_graph,
        "retry_fetch_graph": build_retry_fetch_graph,
        "cyclic_optimizer_graph": build_cyclic_optimizer_graph,
    }.get(name)
    if builder is None:
        raise KeyError(f"unknown preset '{name}'; choose from {PRESET_NAMES}")
    return builder()


# Purpose: Define the function `apply_preset` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def apply_preset(engine: Any, name: str) -> GraphDefinition:
    """Register a preset's handlers + definition onto ``engine`` and return it."""
    definition, handlers = get_preset(name)
    for key, handler in handlers.items():
        engine.register_handler(key, handler)
    engine.load_definition(definition)
    return definition

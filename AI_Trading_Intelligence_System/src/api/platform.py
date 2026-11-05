"""Platform API — Management surface for the enterprise AI engine modules.

Exposes the guide's core agent engineering controls as REST endpoints:

  • /platform/awareness/...  — Agent Awareness engine (scope, holds, decisions)
  • /platform/loops/...      — Agent Loops controller (budgeted iterative runs)
  • /platform/react/...      — REAct engine (tool-augmented reasoning)
  • /platform/patterns/...   — AI Design Patterns catalog + activation
  • /platform/graphs/...     — AI Graphs / Graph Engineering (DAG + HITL)
  • /platform/mcp-tools/...  — Governed MCP ToolRegistry surface
  • /platform/status         — aggregate health/status across all modules

Every module is instantiated lazily (module-level singletons) so importing this
router never spins up heavy subsystems at import time.
"""
# AUTO-DOCUMENTATION: logical comments: src/api/platform.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from src.core import config
from src.core.config import settings

log = logging.getLogger("api.platform")

router = APIRouter(tags=["platform"])

# ── Module singletons (lazy: constructed on first use) ──────────────────────

# Purpose: Define the function `_awareness` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _awareness():
    from src.core.awareness import AgentAwarenessEngine, AgentIdentity, ScopePolicy, UserContext
    return AgentAwarenessEngine(
        org=settings.AWARENESS_DEFAULT_ORG,
        region=settings.AWARENESS_DEFAULT_REGION,
        max_escalation_depth=settings.AWARENESS_MAX_ESCALATION_DEPTH,
        enabled=settings.AWARENESS_ENABLED,
    )


# Purpose: Define the function `_loops` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _loops():
    from src.core.loops import LoopBudget, LoopController
    return LoopController(
        budget=LoopBudget(
            max_iterations=settings.LOOP_MAX_ITERATIONS,
            max_time_seconds=settings.LOOP_MAX_TIME_SECONDS,
            max_tokens=settings.LOOP_MAX_TOKENS,
            max_cost_usd=settings.LOOP_MAX_COST_USD,
        ),
        backoff_seconds=settings.LOOP_DEFAULT_BACKOFF_SECONDS,
        oscillation_window=settings.LOOP_OSCILLATION_WINDOW,
    )


# Purpose: Define the function `_patterns` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _patterns():
    from src.core.patterns import PatternRegistry
    return PatternRegistry(allowlist=settings.PATTERN_ALLOWLIST)


# Purpose: Define the function `_graphs` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _graphs():
    from src.core.graph_engine import GraphBudget, GraphEngine
    return GraphEngine(
        budget=GraphBudget(
            max_nodes=settings.GRAPH_MAX_NODES,
            max_cycles=settings.GRAPH_MAX_CYCLES,
            max_time_seconds=settings.GRAPH_MAX_TIME_SECONDS,
            max_parallel=settings.GRAPH_MAX_PARALLEL,
        ),
        checkpoint_enabled=settings.GRAPH_CHECKPOINT_ENABLED,
        keep_recent_runs=settings.GRAPH_KEEP_RECENT_RUNS,
    )


# Purpose: Define the function `_registry` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _registry():
    from src.mcp.tools import build_default_registry
    return build_default_registry()


# ── Request models ───────────────────────────────────────────────────────────

# Purpose: Define the class `AwarenessPolicyRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AwarenessPolicyRequest(BaseModel):
    tenant_id: str = "default"
    role: str = "analyst"
    allowed_actions: List[str] = []
    forbidden_actions: List[str] = []
    read_only: bool = False


# Purpose: Define the class `ScopeCheckRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ScopeCheckRequest(BaseModel):
    tenant_id: str = "default"
    role: str = "analyst"
    action: str = "read_market_data"


# Purpose: Define the class `LoopRunRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class LoopRunRequest(BaseModel):
    task: str = "iterate"
    iterations: int = Query(1, ge=1, le=20)
    increment: float = 1.0


# Purpose: Define the class `ReactRunRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ReactRunRequest(BaseModel):
    task: str
    system: str = "You are a financial research agent."


# Purpose: Define the class `PatternActivateRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class PatternActivateRequest(BaseModel):
    pattern: str
    context: str = ""
    outcome: str = ""


# Purpose: Define the class `GraphRunRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GraphRunRequest(BaseModel):
    graph_name: str
    start_nodes: List[str] = []
    preset: str = ""            # optional: run a production preset by name
    state: Dict[str, Any] = {}  # optional initial state for the run


# Purpose: Define the class `GraphApproveRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GraphApproveRequest(BaseModel):
    run_id: str
    node: str


# Purpose: Define the class `GraphVisualizeRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GraphVisualizeRequest(BaseModel):
    preset: str = ""
    fmt: str = "mermaid"        # mermaid | dot | ascii | json


# ── Awareness endpoints ──────────────────────────────────────────────────────

# Purpose: Define the function `awareness_register_policy` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/platform/awareness/policy")
async def awareness_register_policy(req: AwarenessPolicyRequest):
    """Register (or replace) a scope policy for a (tenant, role) pair."""
    from src.core.awareness import ScopePolicy
    engine = _awareness()
    engine.register_policy(req.tenant_id, req.role, ScopePolicy(
        allowed_actions=req.allowed_actions,
        forbidden_actions=req.forbidden_actions,
        read_only=req.read_only,
    ))
    return {"registered": True, "tenant_id": req.tenant_id, "role": req.role}


# Purpose: Define the function `awareness_scope_check` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/platform/awareness/scope-check")
async def awareness_scope_check(req: ScopeCheckRequest):
    """Evaluate whether an action is in scope for the effective policy."""
    from src.core.awareness import AgentIdentity, UserContext
    engine = _awareness()
    identity = AgentIdentity(agent_id=f"{req.role}-agent-001", name=f"{req.role}-agent", role=req.role)
    user = UserContext(tenant_id=req.tenant_id, user_ref="api-caller")
    ctx = engine.build_context(identity, user)
    decision = engine.assert_scope(ctx, req.action)
    return decision.model_dump()


# Purpose: Define the function `awareness_holds` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/platform/awareness/holds")
async def awareness_holds():
    """Return the engine's statistics and module state."""
    return _awareness().stats()


# ── Loop endpoints ───────────────────────────────────────────────────────────

# Purpose: Define the function `loops_run` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/platform/loops/run")
async def loops_run(req: LoopRunRequest):
    """Run a budgeted iterative loop (demonstration step function)."""
    loop = _loops()

    async def step_fn(iteration: int, args: Dict[str, Any]):
        current = args.get("value", 0.0)
        return False, {"value": current + req.increment, "iteration": iteration}

    state = await loop.run(req.task, step_fn, step_args={"value": 0.0})
    return state.to_dict()


# Purpose: Define the function `loops_stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/platform/loops/stats")
async def loops_stats():
    return _loops().stats()


# ── REAct endpoints ──────────────────────────────────────────────────────────

# Purpose: Define the function `react_run` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/platform/react/run")
async def react_run(req: ReactRunRequest):
    """Run a REAct loop over a small, governed tool set.

    The demo wiring connects the REAct engine to the governed MCP tool registry
    so every ACTION is validated, rate-limited, and audited. The model caller is
    a deterministic stub (echoes the observation) so the endpoint is fully
    exercisable without an API key.
    """
    from src.core.react_engine import ReactEngine

    registry = _registry()

    async def llm_caller(prompt: str, system: str) -> Dict[str, Any]:
        # Deterministic stub: never emits ACTION, always answers to close the loop.
        return {"content": f"FINAL: analyzed request; observed the most recent tool result.",
                "tokens": 32}

    async def quote_handler(symbol: str = "SPY") -> Dict[str, Any]:
        result = await registry.call("market_quote", {"symbol": symbol})
        return result.model_dump() if hasattr(result, "model_dump") else result

    engine = ReactEngine(
        llm_caller=llm_caller,
        tool_handlers={"market_quote": quote_handler},
        max_iterations=settings.REACT_MAX_ITERATIONS,
        strict_parse=settings.REACT_STRICT_ACTION_PARSE,
    )
    result = await engine.run(req.task, req.system)
    return result.model_dump()


# Purpose: Define the function `react_stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/platform/react/stats")
async def react_stats():
    return {"note": "stats are per-instance; engine instances are request-scoped"}


# ── Patterns endpoints ───────────────────────────────────────────────────────

# Purpose: Define the function `patterns_catalog` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/platform/patterns/catalog")
async def patterns_catalog():
    """Return the enterprise-approved AI design pattern catalog."""
    cat = [p.model_dump() for p in _patterns().list_catalog()]
    return {"count": len(cat), "catalog": cat}


# Purpose: Define the function `patterns_activate` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/platform/patterns/activate")
async def patterns_activate(req: PatternActivateRequest):
    """Activate (or deny) a pattern against the enterprise allowlist."""
    try:
        activation = _patterns().activate(req.pattern, req.context, req.outcome)
        return activation.model_dump()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


# ── Graph endpoints ──────────────────────────────────────────────────────────

# Purpose: Define the function `graphs_presets` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/platform/graphs/presets")
async def graphs_presets():
    """List the production graph presets with their topology and description."""
    from src.core.graph import presets
    return {"count": len(presets.PRESET_NAMES), "presets": presets.list_presets()}


# Purpose: Define the function `graphs_run` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/platform/graphs/run")
async def graphs_run(req: GraphRunRequest):
    """Execute a registered graph (or a production preset by name).

    ``preset`` takes priority: it registers the preset's handlers + definition
    and runs it with ``req.state``. Otherwise a demo 2-node pipeline runs using
    ``start_nodes`` (kept for backward compatibility).
    """
    from src.core.graph import presets
    from src.core.graph_engine import GraphNodeSpec

    engine = _graphs()
    if req.preset:
        definition = presets.apply_preset(engine, req.preset)
        start = definition.start_nodes or list(definition.nodes.keys())
        graph = await engine.run(definition.name, start, req.state, topology=definition.topology)
        return graph.model_dump()

    engine.register_handler(
        "fetch", lambda ctx: {"price": 100.0, "symbol": ctx.get("symbol", "SPY")},
        spec=GraphNodeSpec(name="fetch", role="data_loader"),
    )
    engine.register_handler(
        "score", lambda ctx: {"score": 0.75, "basis": ctx.get("price")},
        spec=GraphNodeSpec(name="score", role="analyst"),
    )
    engine.add_edge("fetch", "score")

    start = req.start_nodes or ["fetch"]
    graph = await engine.run(req.graph_name, start, req.state or {"symbol": "SPY"})
    return graph.model_dump()


# Purpose: Define the function `graphs_visualize` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/platform/graphs/visualize")
async def graphs_visualize(req: GraphVisualizeRequest):
    """Render a preset (or the engine's current graph) as a design diagram."""
    from src.core.graph import presets
    from src.core.graph.visualization import to_mermaid, to_dot, to_ascii, to_json_schema

    engine = _graphs()
    if req.preset:
        definition = presets.apply_preset(engine, req.preset)
    else:
        definition = engine.describe()
    if req.fmt == "dot":
        return {"preset": req.preset or "engine", "format": "dot", "diagram": to_dot(definition)}
    if req.fmt == "ascii":
        return {"preset": req.preset or "engine", "format": "ascii", "diagram": to_ascii(definition)}
    if req.fmt == "json":
        return {"preset": req.preset or "engine", "format": "json", "schema": to_json_schema(definition)}
    return {"preset": req.preset or "engine", "format": "mermaid", "diagram": to_mermaid(definition)}


# Purpose: Define the function `graphs_approve` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/platform/graphs/approve")
async def graphs_approve(req: GraphApproveRequest):
    """Grant human approval for a paused HITL node (guide #16)."""
    try:
        graph = _graphs().approve_node(req.run_id, req.node)
        return {"run_id": req.run_id, "node": req.node, "status": graph.status}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


# Purpose: Define the function `graphs_resume` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/platform/graphs/resume")
async def graphs_resume(req: GraphApproveRequest):
    """Resume a paused run from its checkpoint after approval."""
    from src.core.graph import presets as _presets
    engine = _graphs()
    try:
        coro = engine.resume(req.run_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    graph = await coro
    return graph.model_dump()


# Purpose: Define the function `graphs_stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/platform/graphs/stats")
async def graphs_stats():
    return _graphs().stats()


# ── MCP tools endpoints ──────────────────────────────────────────────────────

# Purpose: Define the function `mcp_tools_list` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/platform/mcp-tools")
async def mcp_tools_list():
    """List all governed MCP tools with their metadata."""
    reg = _registry()
    return {"tools": reg.list(), "count": len(reg._tools), "stats": reg.stats()}


# ── Status ───────────────────────────────────────────────────────────────────

# Purpose: Define the function `platform_status` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/platform/status")
async def platform_status():
    """Aggregate health/status across all enterprise engine modules."""
    modules = {}
    for name, factory in (("awareness", _awareness), ("loops", _loops),
                          ("patterns", _patterns), ("graphs", _graphs),
                          ("mcp_tools", _registry)):
        try:
            modules[name] = factory().stats()
        except Exception as exc:
            modules[name] = {"error": str(exc)}
    return {"status": "ok", "modules": modules, "generated_at": __import__("datetime").datetime.now().isoformat()}

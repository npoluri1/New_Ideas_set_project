"""Graph Engineering API — Full REST surface for the AI graph catalogue.

Exposes every graph-engineering capability as endpoints:

  • GET    /graph-engineering/topologies        — the topology catalogue
  • GET    /graph-engineering/presets           — production graph presets
  • GET    /graph-engineering/presets/{name}    — preset definition + diagram
  • POST   /graph-engineering/run               — run a preset or custom definition
  • POST   /graph-engineering/run/{id}/approve  — human-in-the-loop approval
  • POST   /graph-engineering/run/{id}/resume   — resume from a checkpoint
  • GET    /graph-engineering/runs              — retained run history
  • GET    /graph-engineering/runs/{id}         — run detail incl. execution trace
  • POST   /graph-engineering/visualize         — mermaid / dot / ascii / json diagram
  • GET    /graph-engineering/stats             — engine statistics

The engine is a lazy module-level singleton so runs persist across requests
(HITL approve → resume requires the same engine instance).
"""
# AUTO-DOCUMENTATION: logical comments: src/api/graph_engineering.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from src.core.config import settings

log = logging.getLogger("api.graph_engineering")

router = APIRouter(prefix="/graph-engineering", tags=["graph-engineering"])

# ── Lazy module-level engine singleton (runs persist across requests) ────────
_engine = None


# Purpose: Define the function `_get_engine` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _get_engine():
    """Return the shared GraphEngine, registering all preset handlers once."""
    global _engine
    if _engine is None:
        from src.core.graph.engine import GraphEngine
        from src.core.graph.models import GraphBudget
        from src.core.graph import presets

        _engine = GraphEngine(
            budget=GraphBudget(
                max_nodes=settings.GRAPH_MAX_NODES,
                max_cycles=settings.GRAPH_MAX_CYCLES,
                max_time_seconds=settings.GRAPH_MAX_TIME_SECONDS,
                max_parallel=settings.GRAPH_MAX_PARALLEL,
            ),
            checkpoint_enabled=settings.GRAPH_CHECKPOINT_ENABLED,
            keep_recent_runs=settings.GRAPH_KEEP_RECENT_RUNS,
        )
        # Register every preset's handlers once so custom definitions can
        # reference any preset node by name.
        for name in presets.PRESET_NAMES:
            _, handlers = presets.get_preset(name)
            for key, handler in handlers.items():
                _engine.register_handler(key, handler)
    return _engine


# ── Request models ───────────────────────────────────────────────────────────

# Purpose: Define the class `GraphRunBody` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GraphRunBody(BaseModel):
    preset: str = ""                      # run a production preset by name
    definition: Optional[Dict[str, Any]] = None   # or a custom JSON definition
    state: Dict[str, Any] = Field(default_factory=dict)
    run_id: str = ""


# Purpose: Define the class `ApproveBody` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ApproveBody(BaseModel):
    node: str


# Purpose: Define the class `VisualizeBody` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class VisualizeBody(BaseModel):
    preset: str = ""
    definition: Optional[Dict[str, Any]] = None
    fmt: str = "mermaid"                  # mermaid | dot | ascii | json


# ── Topology catalogue ───────────────────────────────────────────────────────

# Purpose: Define the function `topologies_catalogue` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/topologies")
async def topologies_catalogue():
    """Return the full graph-engineering topology catalogue with descriptions."""
    from src.core.graph.models import GraphTopology

    catalogue = [
        {
            "topology": GraphTopology.CHAIN.value,
            "name": "Chain / Linear Pipeline",
            "description": "Single-path linear execution: n1 -> n2 -> ... -> nk.",
            "use_when": "Fixed ordered steps with no branching (LLM pipelines, ETL).",
        },
        {
            "topology": GraphTopology.DAG.value,
            "name": "Directed Acyclic Graph",
            "description": "Dependency graph with fan-out and join nodes.",
            "use_when": "Steps with dependencies + shared data (trading analysis).",
        },
        {
            "topology": GraphTopology.CYCLIC.value,
            "name": "Cyclic / Recurrent",
            "description": "Feedback loops with cycle guards and exit conditions.",
            "use_when": "Iterative refinement, self-critique loops, optimizers.",
        },
        {
            "topology": GraphTopology.CONDITIONAL.value,
            "name": "Conditional / Branch / Switch",
            "description": "Router node dispatches to exactly one branch.",
            "use_when": "If/else routing, approvals, policy gates.",
        },
        {
            "topology": GraphTopology.PARALLEL.value,
            "name": "Parallel / Map-Reduce",
            "description": "Fan-out, concurrent member execution, fan-in reduce.",
            "use_when": "Embarrassingly parallel workloads, batch scoring, data transforms.",
        },
        {
            "topology": GraphTopology.SUPERVISOR.value,
            "name": "Supervisor / Hierarchical",
            "description": "Supervisor delegates to nested subgraphs.",
            "use_when": "Multi-agent teams, task decomposition, crew orchestration.",
        },
        {
            "topology": GraphTopology.STATE_MACHINE.value,
            "name": "Finite-State Machine",
            "description": "States are nodes; events drive transitions.",
            "use_when": "Long-running stateful processes (order lifecycle, alerts).",
        },
        {
            "topology": GraphTopology.STREAMING.value,
            "name": "Streaming / Event-Driven",
            "description": "Producer emits events; processors consume; consumer sinks.",
            "use_when": "Live data feeds, event processing, real-time dashboards.",
        },
        {
            "topology": GraphTopology.CONSENSUS.value,
            "name": "Consensus / Multi-Agent Voting",
            "description": "Parallel voters + majority aggregator.",
            "use_when": "Ensemble signals, multi-model agreement, risk committees.",
        },
        {
            "topology": GraphTopology.RETRY.value,
            "name": "Retry / Resilient Chain",
            "description": "Chain where every node retries transient failures with backoff.",
            "use_when": "Flaky upstreams, rate-limited APIs, idempotent steps.",
        },
    ]
    return {"count": len(catalogue), "topologies": catalogue}


# ── Presets ──────────────────────────────────────────────────────────────────

# Purpose: Define the function `presets_list` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/presets")
async def presets_list():
    """List production graph presets."""
    from src.core.graph import presets
    return {"count": len(presets.PRESET_NAMES), "presets": presets.list_presets()}


# Purpose: Define the function `presets_detail` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/presets/{name}")
async def presets_detail(name: str):
    """Return a preset's definition plus a Mermaid design diagram."""
    from src.core.graph import presets
    from src.core.graph.visualization import to_mermaid, to_json_schema
    try:
        definition, _ = presets.get_preset(name)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {
        "name": name,
        "definition": definition.to_dict(),
        "schema": to_json_schema(definition),
        "mermaid": to_mermaid(definition),
    }


# ── Run / lifecycle ──────────────────────────────────────────────────────────

# Purpose: Define the function `graphs_run` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/run")
async def graphs_run(body: GraphRunBody):
    """Execute a preset or a custom JSON definition.

    ``preset`` takes priority; otherwise ``definition`` (a JSON-serialisable
    GraphDefinition) is loaded. Node handlers referenced by a custom definition
    must match registered preset handler names or the run fails fast.
    """
    from src.core.graph import presets
    from src.core.graph.models import GraphDefinition

    engine = _get_engine()
    if body.preset:
        definition = presets.apply_preset(engine, body.preset)
        start = definition.start_nodes or list(definition.nodes.keys())
        run = await engine.run(definition.name, start, body.state, run_id=body.run_id,
                               topology=definition.topology,
                               on_event=None if not settings.GRAPH_STREAM_EVENTS else _log_event)
        return run.model_dump()
    if body.definition:
        definition = GraphDefinition.from_dict(body.definition)
        engine.load_definition(definition)
        start = definition.start_nodes or [n for n in definition.nodes]
        run = await engine.run(definition.name, start, body.state, run_id=body.run_id,
                               topology=definition.topology)
        return run.model_dump()
    raise HTTPException(status_code=400, detail="provide 'preset' or 'definition'")


# Purpose: Define the function `_log_event` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _log_event(event: Dict[str, Any]) -> None:
    """Streaming hook: emit a compact log line per graph event."""
    log.info("[graph-events] %s", event.get("type"))


# Purpose: Define the function `graphs_approve` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/run/{run_id}/approve")
async def graphs_approve(run_id: str, body: ApproveBody):
    """Grant human approval for a paused HITL node."""
    try:
        graph = _get_engine().approve_node(run_id, body.node)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return {"run_id": run_id, "node": body.node, "status": graph.status}


# Purpose: Define the function `graphs_resume` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/run/{run_id}/resume")
async def graphs_resume(run_id: str):
    """Resume a paused/finished run from its checkpoint."""
    try:
        coro = _get_engine().resume(run_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    run = await coro
    return run.model_dump()


# ── Runs ─────────────────────────────────────────────────────────────────────

# Purpose: Define the function `graphs_runs` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/runs")
async def graphs_runs(limit: int = Query(20, ge=1, le=200)):
    """Return retained run history (newest first)."""
    return {"count": min(limit, len(_get_engine().list_runs())), "runs": _get_engine().list_runs()[:limit]}


# Purpose: Define the function `graphs_run_detail` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/runs/{run_id}")
async def graphs_run_detail(run_id: str):
    """Return one run's record including the full execution trace."""
    run = _get_engine().get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=f"run {run_id} not found")
    data = run.model_dump()
    data["path"] = " -> ".join(run.nodes_executed)
    return data


# ── Visualize ────────────────────────────────────────────────────────────────

# Purpose: Define the function `graphs_visualize` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/visualize")
async def graphs_visualize(body: VisualizeBody):
    """Render a preset or custom definition as a design diagram."""
    from src.core.graph import presets
    from src.core.graph.models import GraphDefinition
    from src.core.graph.visualization import to_mermaid, to_dot, to_ascii, to_json_schema

    engine = _get_engine()
    if body.preset:
        definition = presets.apply_preset(engine, body.preset)
    elif body.definition:
        definition = GraphDefinition.from_dict(body.definition)
    else:
        definition = engine.describe()

    if body.fmt == "dot":
        return {"format": "dot", "diagram": to_dot(definition)}
    if body.fmt == "ascii":
        return {"format": "ascii", "diagram": to_ascii(definition)}
    if body.fmt == "json":
        return {"format": "json", "schema": to_json_schema(definition)}
    if body.fmt == "mermaid":
        return {"format": "mermaid", "diagram": to_mermaid(definition)}
    raise HTTPException(status_code=400, detail="fmt must be mermaid|dot|ascii|json")


# ── Stats ────────────────────────────────────────────────────────────────────

# Purpose: Define the function `graphs_stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/stats")
async def graphs_stats():
    """Return engine statistics for dashboards."""
    return _get_engine().stats()

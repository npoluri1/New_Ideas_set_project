"""
Graph Engineering MCP Tools — Governed, read-only graph capabilities.

These tools expose the graph-engineering catalogue (src/core/graph/) to agents
through the governed ``ToolRegistry`` surface, so every call is schema-validated,
rate-limited, and audited. They are READ-ONLY analysis tools: they build and run
*analysis* graphs (signals, RAG, research, consensus) — they never place orders
or mutate portfolio state. High-impact graph actions stay behind the REST API
with human approval (guide: human-in-the-loop for high-impact actions).
"""
# AUTO-DOCUMENTATION: logical comments: src/mcp/tools/graphs.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

log = logging.getLogger("mcp_graphs")


def _lazy_presets():
    """Lazily import the preset catalogue (keeps imports light)."""
    from src.core.graph import presets
    return presets


def _lazy_engine():
    """Build a throwaway engine for a single read-only run."""
    from src.core.graph.engine import GraphEngine
    from src.core.graph.models import GraphBudget
    return GraphEngine(budget=GraphBudget(max_nodes=64, max_cycles=5))


def graph_list_presets() -> Dict[str, Any]:
    """List the production graph presets (read-only catalogue)."""
    presets = _lazy_presets()
    return {"count": len(presets.PRESET_NAMES), "presets": presets.list_presets()}


def graph_list_topologies() -> Dict[str, Any]:
    """List the graph-engineering topology catalogue (read-only)."""
    from src.core.graph.models import GraphTopology
    return {"count": len(GraphTopology), "topologies": [t.value for t in GraphTopology]}


def graph_schema(preset: str = "trading_analysis_graph") -> Dict[str, Any]:
    """Return a preset's JSON schema (nodes/edges) for validation."""
    presets = _lazy_presets()
    from src.core.graph.visualization import to_json_schema
    try:
        definition, _ = presets.get_preset(preset)
    except KeyError:
        return {"ok": False, "error": f"unknown preset '{preset}'"}
    return {"ok": True, "preset": preset, "schema": to_json_schema(definition)}


def graph_visualize(preset: str = "trading_analysis_graph", fmt: str = "mermaid") -> Dict[str, Any]:
    """Render a preset as a design diagram (mermaid | dot | ascii)."""
    presets = _lazy_presets()
    from src.core.graph.visualization import to_mermaid, to_dot, to_ascii
    try:
        definition, _ = presets.get_preset(preset)
    except KeyError:
        return {"ok": False, "error": f"unknown preset '{preset}'"}
    if fmt == "dot":
        return {"ok": True, "preset": preset, "format": "dot", "diagram": to_dot(definition)}
    if fmt == "ascii":
        return {"ok": True, "preset": preset, "format": "ascii", "diagram": to_ascii(definition)}
    return {"ok": True, "preset": preset, "format": "mermaid", "diagram": to_mermaid(definition)}


async def graph_run(preset: str = "trading_analysis_graph", state: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Execute a read-only analysis graph preset and return its final state."""
    presets = _lazy_presets()
    try:
        definition, handlers = presets.get_preset(preset)
    except KeyError:
        return {"ok": False, "error": f"unknown preset '{preset}'"}
    engine = _lazy_engine()
    for key, handler in handlers.items():
        engine.register_handler(key, handler)
    engine.load_definition(definition)
    start = definition.start_nodes or list(definition.nodes.keys())
    run = await engine.run(definition.name, start, dict(state or {}), topology=definition.topology)
    return {
        "ok": run.status == "completed",
        "preset": preset,
        "status": run.status,
        "reason": run.reason,
        "nodes_executed": run.nodes_executed,
        "result": {k: v for k, v in run.checkpoint.items() if not k.startswith("_")},
    }


# Purpose: Define the function `register_graph_tools` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def register_graph_tools(registry: Any) -> None:
    """Register the read-only graph-engineering tools on a governed registry."""
    registry.register(
        "graph_list_presets",
        "List the production AI graph presets (read-only catalogue).",
        graph_list_presets,
        input_schema={"query": "str"},
        owner="graph-engineering",
        risk_tier="low",
        rate_limit_per_minute=60,
        idempotent=True,
        tags=["graph", "catalogue"],
    )
    registry.register(
        "graph_list_topologies",
        "List the AI graph-engineering topology types (read-only).",
        graph_list_topologies,
        input_schema={"query": "str"},
        owner="graph-engineering",
        risk_tier="low",
        rate_limit_per_minute=60,
        idempotent=True,
        tags=["graph", "topology"],
    )
    registry.register(
        "graph_schema",
        "Return a graph preset's JSON schema for validation.",
        graph_schema,
        input_schema={"preset": "str"},
        owner="graph-engineering",
        risk_tier="low",
        rate_limit_per_minute=60,
        idempotent=True,
        tags=["graph", "schema"],
    )
    registry.register(
        "graph_visualize",
        "Render a graph preset as a design diagram (mermaid/dot/ascii).",
        graph_visualize,
        input_schema={"preset": "str", "fmt": "str"},
        owner="graph-engineering",
        risk_tier="low",
        rate_limit_per_minute=60,
        idempotent=True,
        tags=["graph", "diagram"],
    )
    registry.register(
        "graph_run",
        "Execute a read-only analysis graph preset and return its final state.",
        graph_run,
        input_schema={"preset": "str", "state": "dict"},
        owner="graph-engineering",
        risk_tier="low",
        rate_limit_per_minute=30,
        idempotent=False,
        tags=["graph", "analysis"],
    )

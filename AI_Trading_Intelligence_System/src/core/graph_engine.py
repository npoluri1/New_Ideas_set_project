"""
Graph Engine — Backward-compatible facade for the graph engineering package.

This module is kept as a stable import point: ``main.py``, ``src/api/platform.py``
and existing tests import ``GraphEngine`` / ``GraphBudget`` / ``GraphNodeSpec`` /
``GraphRun`` from here. The implementation now lives in ``src/core/graph/``
(models, engine, topologies, runtime, visualization, presets, factory) which
implements the full AI Graphs / Graph Engineering technology — every topology
type (chain, DAG, cyclic, conditional, parallel map-reduce, supervisor,
state-machine, streaming, consensus, retry) with enterprise governance rails
(budgets, checkpoints, HITL, compensation, kill switch, tracing).

See ``docs/GRAPH_ENGINEERING.md`` for the design diagrams and architecture.
"""
# AUTO-DOCUMENTATION: logical comments: src/core/graph_engine.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

# Purpose: Re-export the public graph engineering surface for existing callers.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
from src.core.graph.models import (  # noqa: F401
    GraphTopology,
    GraphNodeSpec,
    GraphEdgeSpec,
    GraphBudget,
    GraphRun,
    GraphDefinition,
    NodeExecutionRecord,
)
from src.core.graph.engine import GraphEngine  # noqa: F401
from src.core.graph.factory import build_graph, detect_topology  # noqa: F401

__all__ = [
    "GraphTopology",
    "GraphNodeSpec",
    "GraphEdgeSpec",
    "GraphBudget",
    "GraphRun",
    "GraphDefinition",
    "NodeExecutionRecord",
    "GraphEngine",
    "build_graph",
    "detect_topology",
]

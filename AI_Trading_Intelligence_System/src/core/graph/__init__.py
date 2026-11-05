"""
Graph Engineering — The governed, multi-topology AI graph package.

This package implements the *AI Graphs / Graph Engineering* technology from
the Enterprise & Banking AI Implementation Guide (checklist #14) as a complete,
end-to-end engineering surface. It replaces the single-file engine with a full
catalogue of the modern graph engineering topologies and their runtime,
including:

  - ``models``        : typed node/edge/budget/run/definition models
  - ``topologies``    : declarative builders for every graph topology type
  - ``engine``        : the universal ``GraphEngine`` executor (backward compatible)
  - ``runtime``       : scheduling strategies (topological / BFS / DFS / parallel)
  - ``visualization`` : design diagrams (Mermaid, Graphviz DOT, ASCII, JSON schema)
  - ``presets``       : production graph definitions (research, trading, RAG, …)
  - ``factory``       : topology auto-detection + graph construction helpers

The public surface is re-exported from ``src/core/graph_engine.py`` so existing
imports (``main.py``, ``src/api/platform.py``, tests) keep working unchanged.
"""
# AUTO-DOCUMENTATION: logical comments: src/core/graph/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from .models import (
    GraphTopology,
    GraphNodeSpec,
    GraphEdgeSpec,
    GraphBudget,
    GraphRun,
    GraphDefinition,
    NodeExecutionRecord,
)
from .engine import GraphEngine
from .factory import build_graph, detect_topology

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

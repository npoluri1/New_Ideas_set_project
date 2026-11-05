"""
Graph Engineering — Construction factory and topology auto-detection.

``build_graph`` turns any declarative input (definition dict, preset name, or a
raw node/edge spec) into a loaded ``GraphEngine`` with handlers registered.
``detect_topology`` classifies an arbitrary node/edge set into one of the
catalogue topologies — useful for validating user-supplied graphs before run.
"""
# AUTO-DOCUMENTATION: logical comments: src/core/graph/factory.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from .models import GraphTopology, GraphDefinition, GraphNodeSpec, GraphEdgeSpec, GraphBudget
from .engine import GraphEngine
from .presets import get_preset, apply_preset, list_presets


# Purpose: Define the function `detect_topology` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def detect_topology(nodes: List[str], edges: List[tuple], conditions: Optional[Dict[tuple, Callable]] = None,
                    parallel_groups: Optional[Dict[str, list]] = None,
                    subgraphs: Optional[Dict[str, Any]] = None,
                    transitions: Optional[Dict[str, Dict[str, str]]] = None) -> GraphTopology:
    """Classify a node/edge set into the most specific catalogue topology.

    Precedence: state_machine > supervisor > parallel > conditional > cyclic >
    chain > dag. Falls back to ``dag`` for any non-trivial shape.
    """
    if transitions:
        return GraphTopology.STATE_MACHINE
    if subgraphs:
        return GraphTopology.SUPERVISOR
    if parallel_groups:
        return GraphTopology.PARALLEL
    if conditions:
        return GraphTopology.CONDITIONAL
    if not edges:
        return GraphTopology.DAG
    sources = {s for s, _ in edges}
    targets = {t for _, t in edges}
    if targets <= sources:  # every target also has outgoing edges → a cycle exists
        return GraphTopology.CYCLIC
    roots = [n for n in nodes if n not in targets]
    if len(roots) == 1 and len(nodes) > 0:
        fan_out = sum(1 for s, _ in edges if sum(1 for e in edges if e[0] == s) > 1)
        if fan_out == 0:
            return GraphTopology.CHAIN
    return GraphTopology.DAG


# Purpose: Define the function `build_graph` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_graph(
    source: Any,
    handlers: Optional[Dict[str, Callable]] = None,
    budget: Optional[GraphBudget] = None,
    **kwargs: Any,
) -> GraphEngine:
    """Build a fully-wired ``GraphEngine`` from flexible input forms.

    ``source`` may be:
      - a preset name string (e.g. ``"trading_analysis_graph"``)
      - a ``GraphDefinition`` instance
      - a JSON-serialisable definition dict (``GraphDefinition.from_dict``)
    Extra ``kwargs`` are passed through to ``GraphEngine``.
    """
    engine = GraphEngine(budget=budget or GraphBudget(), **kwargs)

    if isinstance(source, str):
        # Preset name: register its handlers + definition onto the engine.
        apply_preset(engine, source)
        return engine

    if isinstance(source, GraphDefinition):
        definition = source
    elif isinstance(source, dict):
        definition = GraphDefinition.from_dict(source)
    else:
        raise TypeError(f"cannot build graph from {type(source)}; use a preset name, GraphDefinition, or dict")

    for key, handler in (handlers or {}).items():
        engine.register_handler(key, handler)
    engine.load_definition(definition)
    return engine


__all__ = ["build_graph", "detect_topology", "list_presets", "get_preset", "apply_preset"]

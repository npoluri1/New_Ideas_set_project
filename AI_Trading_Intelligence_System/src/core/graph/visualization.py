"""
Graph Engineering — Design diagram generation.

Renders any ``GraphDefinition`` (and run traces) as developer-facing diagrams:

  - ``to_mermaid``  : GitHub/Markdown-renderable Mermaid flowchart
  - ``to_dot``      : Graphviz DOT source (renders via `dot -Tpng`)
  - ``to_ascii``    : terminal-friendly ASCII box diagram
  - ``to_json_schema`` : JSON contract of the graph for tooling validation

Subgraphs, parallel groups, and the topology are annotated so the diagrams are
an accurate map of what the engine executes — not a hand-drawn approximation.
"""
# AUTO-DOCUMENTATION: logical comments: src/core/graph/visualization.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from .models import GraphDefinition, GraphTopology, GraphRun


def _role_icon(role: str) -> str:
    return {
        "data_loader": "🛰️",
        "analyst": "🧠",
        "executor": "⚙️",
        "router": "🔀",
        "reducer": "🧮",
        "fan_out": "📤",
        "fan_in": "📥",
        "map": "🗺️",
        "supervisor": "👑",
        "state": "🎯",
        "producer": "📡",
        "consumer": "🏁",
        "aggregator": "⚖️",
        "voter": "🗳️",
        "processor": "🔄",
        "branch": "🌿",
    }.get(role, "▫️")


# Purpose: Define the function `to_mermaid` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def to_mermaid(definition: GraphDefinition, title: str = "") -> str:
    """Render a GraphDefinition as a Mermaid flowchart (LR for readability)."""
    lines = ["```mermaid", "flowchart LR"]
    if title:
        lines.append(f"    %% {title}")
    lines.append(f"    %% topology: {definition.topology.value if isinstance(definition.topology, GraphTopology) else definition.topology}")

    # Declare nodes with role icons + approval/retry markers.
    for name, spec in definition.nodes.items():
        icon = _role_icon(spec.role)
        markers = []
        if spec.requires_human_approval:
            markers.append("HITL")
        if spec.max_retries:
            markers.append(f"retry×{spec.max_retries}")
        suffix = f" <br/> ({', '.join(markers)})" if markers else ""
        label = f"{icon} {spec.name}" + suffix
        lines.append(f'    {spec.name}["{label}"]')

    # Nested subgraphs (supervisor topology).
    for sub_name, sub in definition.subgraphs.items():
        lines.append(f"    subgraph {sub_name}[{sub_name} · {sub.topology.value if isinstance(sub.topology, GraphTopology) else sub.topology}]")
        for name, spec in sub.nodes.items():
            lines.append(f'        {name}["{_role_icon(spec.role)} {spec.name}"]')
        for edge in sub.edges:
            lines.append(f"        {edge.source} --> {edge.target}")
        lines.append("    end")

    # Parallel groups annotated as a mermaid subgraph cluster.
    grouped: Dict[str, List[str]] = {}
    for name, spec in definition.nodes.items():
        if spec.parallel_group:
            grouped.setdefault(spec.parallel_group, []).append(name)
    for gid, members in grouped.items():
        lines.append(f"    subgraph {gid}[{gid} · parallel fan-out]")
        for m in members:
            lines.append(f'        {m}["{_role_icon(definition.nodes[m].role)} {m}"]')
        lines.append("    end")

    for edge in definition.edges:
        cond = f" --\"{edge.condition}\"-- " if edge.condition else " --> "
        lines.append(f"    {edge.source}{cond}{edge.target}")

    for state, events in definition.transitions.items():
        for event, nxt in events.items():
            lines.append(f'    {state} --"{event}"--> {nxt}')

    lines.append("```")
    return "\n".join(lines)


# Purpose: Define the function `to_dot` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def to_dot(definition: GraphDefinition) -> str:
    """Render a GraphDefinition as Graphviz DOT source."""
    topo = definition.topology.value if isinstance(definition.topology, GraphTopology) else definition.topology
    lines = [f"digraph {definition.name.replace('-', '_').replace(' ', '_')} {{",
             f"    label=\"{definition.name} [{topo}]\"; rankdir=LR;"]
    for name, spec in definition.nodes.items():
        shape = "doubleoctagon" if spec.requires_human_approval else "box"
        lines.append(f'    "{name}" [shape={shape}, label="{name}\\n({spec.role})"];')
    for edge in definition.edges:
        cond = f' [label="{edge.condition}"]' if edge.condition else ""
        lines.append(f'    "{edge.source}" -> "{edge.target}"{cond};')
    for state, events in definition.transitions.items():
        for event, nxt in events.items():
            lines.append(f'    "{state}" -> "{nxt}" [label="{event}", style=dashed];')
    lines.append("}")
    return "\n".join(lines)


# Purpose: Define the function `to_ascii` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def to_ascii(definition: GraphDefinition) -> str:
    """Render a GraphDefinition as a terminal-friendly ASCII diagram."""
    topo = definition.topology.value if isinstance(definition.topology, GraphTopology) else definition.topology
    out = [f"Graph: {definition.name}  [{topo}]", "-" * 50]
    if definition.start_nodes:
        out.append(f"START: {', '.join(definition.start_nodes)}")
    for name, spec in definition.nodes.items():
        hitl = " [HITL]" if spec.requires_human_approval else ""
        retry = f" [retry×{spec.max_retries}]" if spec.max_retries else ""
        out.append(f"  • {name} ({spec.role}){hitl}{retry}")
    if definition.edges:
        out.append("EDGES:")
        for edge in definition.edges:
            cond = f"  if {edge.condition}" if edge.condition else ""
            out.append(f"    {edge.source} --> {edge.target}{cond}")
    if definition.subgraphs:
        out.append("SUBGRAPHS:")
        for sub_name, sub in definition.subgraphs.items():
            out.append(f"    {sub_name}: {', '.join(sub.nodes.keys())}")
    if definition.transitions:
        out.append("TRANSITIONS (state machine):")
        for state, events in definition.transitions.items():
            out.append(f"    {state}: {', '.join(f'{e}->{n}' for e, n in events.items())}")
    return "\n".join(out)


# Purpose: Define the function `to_json_schema` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def to_json_schema(definition: GraphDefinition) -> Dict[str, Any]:
    """Return a JSON contract of the graph for tooling/validation."""
    return {
        "name": definition.name,
        "topology": definition.topology.value if isinstance(definition.topology, GraphTopology) else definition.topology,
        "start_nodes": definition.start_nodes,
        "nodes": [spec.model_dump() for spec in definition.nodes.values()],
        "edges": [e.model_dump() for e in definition.edges],
        "transitions": definition.transitions,
        "subgraphs": {k: to_json_schema(v) for k, v in definition.subgraphs.items()},
        "metadata": definition.metadata,
    }


# Purpose: Define the function `render_run_path` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def render_run_path(run: GraphRun) -> str:
    """Render an executed run as a compact path string (execution trace)."""
    if not run.nodes_executed:
        return f"{run.graph_name}: (no nodes executed — {run.status})"
    return " -> ".join(run.nodes_executed)


# Purpose: Define the function `save_diagrams` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def save_diagrams(definition: GraphDefinition, directory: str) -> Dict[str, str]:
    """Persist mermaid/dot/ascii/json artifacts to ``directory`` (returns paths)."""
    from pathlib import Path

    out = Path(directory)
    out.mkdir(parents=True, exist_ok=True)
    base = out / definition.name.replace(" ", "_")
    paths = {}
    paths["mermaid"] = str(base.with_suffix(".mmd"))
    paths["dot"] = str(base.with_suffix(".dot"))
    paths["ascii"] = str(base.with_suffix(".txt"))
    paths["json"] = str(base.with_suffix(".json"))
    with open(paths["mermaid"], "w", encoding="utf-8") as fh:
        fh.write(to_mermaid(definition))
    with open(paths["dot"], "w", encoding="utf-8") as fh:
        fh.write(to_dot(definition))
    with open(paths["ascii"], "w", encoding="utf-8") as fh:
        fh.write(to_ascii(definition))
    with open(paths["json"], "w", encoding="utf-8") as fh:
        json.dump(to_json_schema(definition), fh, indent=2, default=str)
    return paths

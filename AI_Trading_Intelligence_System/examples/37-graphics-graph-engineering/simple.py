# AUTO-DOCUMENTATION: logical comments: examples/37-graphics-graph-engineering/simple.py
# Purpose: Level 1 graphics graph engineering — render any node/edge set as four
#          developer-facing diagrams: Mermaid flowchart, Graphviz DOT, ASCII box
#          diagram, and a JSON contract. These are the same four renderers as
#          src/core/graph/visualization.py (to_mermaid/to_dot/to_ascii/to_json).
# Execution guide: imports first, declarations define reusable behavior, and the
#          `main()` entry point prints all four renderings of a trading DAG.
from __future__ import annotations

import json
from typing import Any, Dict, List, Tuple


# Purpose: Define the function `to_mermaid` and its public responsibility.
# Important: Mermaid renders natively on GitHub/READMEs — the diagram is the
#            documented execution plan of the graph (edge labels carry conditions).
def to_mermaid(nodes: List[str], edges: List[Tuple[str, str, str]]) -> str:
    lines = ["```mermaid", "flowchart LR", "    %% topology: dag"]
    for node in nodes:
        lines.append(f'    {node}["{node}"]')
    for source, target, label in edges:
        arrow = f' --"{label}"--> ' if label else " --> "
        lines.append(f"    {source}{arrow}{target}")
    lines.append("```")
    return "\n".join(lines)


# Purpose: Define the function `to_dot` and its public responsibility.
# Important: Graphviz DOT feeds `dot -Tpng graph.dot` for high-fidelity
#            publication diagrams — useful for audit packs and presentations.
def to_dot(name: str, nodes: List[str], edges: List[Tuple[str, str, str]]) -> str:
    lines = [f"digraph {name} {{", "    rankdir=LR;"]
    for node in nodes:
        lines.append(f'    "{node}" [shape=box, label="{node}"];')
    for source, target, label in edges:
        attr = f' [label="{label}"]' if label else ""
        lines.append(f'    "{source}" -> "{target}"{attr};')
    lines.append("}")
    return "\n".join(lines)


# Purpose: Define the function `to_ascii` and its public responsibility.
# Important: Terminal-friendly box diagram for REPL/debug sessions; mirrors the
#            output shape of GraphEngine.visualize(fmt="ascii").
def to_ascii(nodes: List[str], edges: List[Tuple[str, str, str]]) -> str:
    out = ["Graph: trading_analysis_graph  [dag]", "-" * 50]
    for node in nodes:
        out.append(f"  • {node}")
    out.append("EDGES:")
    for source, target, label in edges:
        cond = f"  [{label}]" if label else ""
        out.append(f"    {source} --> {target}{cond}")
    return "\n".join(out)


# Purpose: Define the function `to_json` and its public responsibility.
# Important: The JSON contract is the machine-readable schema that tooling and
#            the MCP graph tools validate against (graph_schema / graph_visualize).
def to_json(nodes: List[str], edges: List[Tuple[str, str, str]]) -> Dict[str, Any]:
    return {
        "name": "trading_analysis_graph",
        "topology": "dag",
        "nodes": [{"name": n, "role": "process"} for n in nodes],
        "edges": [{"source": s, "target": t, "label": l} for s, t, l in edges],
    }


def main() -> None:
    # Purpose: Trading analysis DAG — mirrors the trading_analysis_graph preset.
    nodes = ["fetch", "indicators", "news", "signal", "risk", "decide"]
    edges: List[Tuple[str, str, str]] = [
        ("fetch", "indicators", ""),
        ("fetch", "news", ""),
        ("indicators", "signal", ""),
        ("news", "signal", ""),
        ("signal", "risk", ""),
        ("risk", "decide", ""),
    ]
    print(to_mermaid(nodes, edges))
    print(to_dot("trading_analysis_graph", nodes, edges))
    print(to_ascii(nodes, edges))
    print(json.dumps(to_json(nodes, edges), indent=2))


if __name__ == "__main__":
    main()

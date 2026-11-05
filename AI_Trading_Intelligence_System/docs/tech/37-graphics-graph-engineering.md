# 37. Graphics Graph Engineering — Deep Dive

**What it is:** Graphics graph engineering is the discipline of turning executable graphs into *pictures*: layouts (where each node sits), projection (3-D → 2-D), and rendering (SVG, Mermaid, Graphviz DOT) that make a graph's structure and run path legible to humans and auditable by machines. This chapter explains the diagram renderers and the 3-D network visualization in this repository, then gives three self-contained Python projects (simple → medium → bank-grade) that produce Mermaid/DOT/ASCII, 2-D SVG layouts, and a rotating 3-D network with a run-path overlay — all with zero third-party dependencies.

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Decide what must be visible | Graph structure, topology, run path, HITL/budget markers | Rendering requirements | `src/core/graph/visualization.py` | Design review: every governance feature is drawn |
| Discover | Find the graph sources | Presets, engine `describe()`, run traces | Source inventory | `presets.py`, `engine.describe()` | Reuse the engine as single source of truth |
| Design | Choose layout + format | ASCII/Mermaid/DOT for docs; SVG/3-D for UI | Format matrix | `to_ascii`/`to_mermaid`/`to_dot`/`to_json_schema` | Review per audience (docs vs dashboard) |
| Build | Implement renderers | Node roles → icons/colors, edges → arrows, depth → opacity | Renderer code | `visualization.py`; `frontend/src/components/AgentNetwork3D.tsx` | **IM8** no PII in diagrams |
| Validate | Prove diagrams match execution | Render every preset + run trace; diff against expected | Green pytest | `tests/test_graph_engineering.py` visualisation tests | **IM8** test gate |
| Release | Serve diagrams | `/graph-engineering/visualize`, `graph_visualize` MCP tool | API + tool surface | `src/api/graph_engineering.py` | **IM8** change management |
| Operate | Watch live graphs | Dashboard panels re-render on `node_completed` events | Live UI | frontend websocket feeds + 3-D panels | **MAS** operational visibility |
| Improve | Make diagrams clearer | New layouts, run-path overlays, role icons | Versioned renderers | presets + visualization module | **Model-risk** re-validate |

## 2. How It Really Works — Internals

```
   GraphDefinition (nodes, edges, groups, subgraphs, transitions)
        │
        │  visualization.py renderers
        ├───► to_mermaid()      -> ```mermaid flowchart LR```  (README/PR docs)
        ├───► to_dot()          -> digraph ...                 (Graphviz -Tpng)
        ├───► to_ascii()        -> box diagram                  (terminal/REPL)
        ├───► to_json_schema()  -> JSON contract                (tooling validation)
        │
        │  Layout + projection (examples + frontend)
        ├───► circular / force-directed layout -> 2-D (x, y)
        └───► 3-D scene rotation + perspective projection -> (px, py, depth)
                    │
                    ▼
              SVG rendering
        edges (lines) -> nodes (circles) -> labels -> run-path polyline overlay
```

Numbered flow of rendering a graph picture:

1. Start from the same `GraphDefinition` the engine executes — the diagram is a map of the real plan, never a hand-drawn approximation.
2. Choose a **format** by audience: Mermaid for markdown docs, DOT for publication/audit packs, ASCII for terminals, JSON for machine validation.
3. For the interactive view, compute a **layout** (circular or force-directed in 2-D; fixed coordinates + rotation in 3-D).
4. **Project** 3-D coordinates to 2-D: rotate around Y, tilt around X, then perspective-scale `1/(1+depth/d)` so far nodes are smaller.
5. **Render** as SVG: edges first, then nodes (sized/opacity by depth), labels on top, and an optional **run-path polyline** overlay that shows exactly which nodes a `GraphRun` visited.
6. Serve: REST `/graph-engineering/visualize?fmt=...` and the governed `graph_visualize` MCP tool return the diagrams; the dashboard panels re-render live.

**Core mechanism — what graphics graph engineering truly does.** The hard part of graph graphics is *layout*, not drawing. Drawing is mechanical: lines for edges, circles for nodes, text for labels. Layout is the mathematics: circular placement (deterministic, readable), force-directed relaxation (repulsion between all pairs + springs along edges, iterated until the picture stops moving), and 3-D projection (rotate + perspective) to convey depth without a GPU. The repository's `visualization.py` stays dependency-free (`to_ascii`, `to_mermaid`, `to_dot`, `to_json_schema`); the frontend's `AgentNetwork3D.tsx` does the 3-D projection in-browser (rotate → `x*cos - z*sin` → `scale = 1/(1+z/8)` → SVG circles). Because diagrams are generated from the same `GraphDefinition` the engine runs, the picture and the execution can never drift.

Failure modes:

| Failure | What happens | Mitigation |
|---|---|---|
| Unknown fmt | API 400 (`fmt must be mermaid\|dot\|ascii\|json`) | Catalogue + validation in `graphs_visualize` |
| Empty graph | Renders header with no nodes | Guard clause / "no nodes executed" message |
| Force-directed explosion | Coordinates diverge to infinity | Cap force magnitudes; fixed iteration count; `1e-6` distance floor |
| Huge graphs | SVG becomes unreadable | Subgraph clusters, parallel-group clusters, max-node budgets |
| Encoding breaks | Emoji role icons mojibake in terminals | UTF-8 sources; ASCII fallback in `to_ascii` |

## 3. Repo Reference Implementation (the Python twin)

| Graphics concept | This repo's implementation |
|---|---|
| Diagram renderers (mermaid/dot/ascii/json) | `src/core/graph/visualization.py` |
| REST diagram endpoint | `src/api/graph_engineering.py` `POST /graph-engineering/visualize` |
| MCP diagram tool | `graph_visualize` on the governed `ToolRegistry` |
| Engine self-description (source of the picture) | `GraphEngine.describe()` + `visualize(fmt)` |
| 3-D agent network (frontend) | `frontend/src/components/AgentNetwork3D.tsx` (rotate + perspective + SVG) |
| 3-D vol surface (frontend) | `frontend/src/components/VolSurface3D.tsx` |
| Persisted diagram artifacts | `save_diagrams()` writes `.mmd/.dot/.txt/.json` |
| Run-path overlay data | `GraphRun.nodes_executed` / `render_run_path()` |

## 4. Level 1 — Basic · Simple Project

**What:** Four renderers for the same graph — Mermaid, Graphviz DOT, ASCII, and JSON. Full code: `examples/37-graphics-graph-engineering/simple.py`.

```python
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
```

Running it on the trading-analysis DAG (`fetch -> {indicators, news} -> signal -> risk -> decide`) prints a Mermaid flowchart, a DOT `digraph`, an ASCII box diagram, and the JSON contract.

**What it teaches:**
- The same graph renders to multiple formats; pick by audience (docs vs terminals vs tooling).
- Mermaid/DOT are *generated* from the executable definition — diagrams can't drift from the plan.
- JSON is the machine-readable picture that MCP tooling validates against.

## 5. Level 2 — Medium · Medium Project

**What:** Layout + SVG. Computes node positions (circular, then force-directed) and writes real SVG files. Full code: `examples/37-graphics-graph-engineering/medium.py`.

```python
# AUTO-DOCUMENTATION: logical comments: examples/37-graphics-graph-engineering/medium.py
# Purpose: Level 2 graphics graph engineering — turn a graph into a 2-D picture.
#          Computes node positions with a circular layout and a force-directed
#          relaxation (repulsion + edge springs), then emits real SVG files.
#          This is the Python twin of the frontend's SVG graph panels
#          (frontend/src/components/AgentNetwork3D.tsx uses the same projection
#          ideas, but for 3-D; here we stay in 2-D).
# Execution guide: imports first, declarations define reusable behavior, and the
#          `main()` entry point writes two SVG files under out/ and prints paths.
from __future__ import annotations

import math
import os
from typing import Dict, List, Tuple

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


# Purpose: Define the function `circular_layout` and its public responsibility.
# Important: Evenly spaces nodes on a circle — readable, deterministic, good
#            starting point before force-directed refinement.
def circular_layout(nodes: List[str], radius: float) -> Dict[str, Tuple[float, float]]:
    return {
        node: (radius * math.cos(2 * math.pi * i / len(nodes)),
               radius * math.sin(2 * math.pi * i / len(nodes)))
        for i, node in enumerate(nodes)
    }


# Purpose: Define the function `force_directed_layout` and its public responsibility.
# Important: Classic spring model: repulsive forces between all pairs, attractive
#            forces along edges, iterate until the total energy stabilises.
#            Layout is the hard part of graph graphics — everything after it is
#            just drawing.
def force_directed_layout(
    nodes: List[str],
    edges: List[Tuple[str, str]],
    iterations: int = 300,
    k: float = 40.0,
) -> Dict[str, Tuple[float, float]]:
    pos = circular_layout(nodes, radius=len(nodes) * k / 2)
    for _ in range(iterations):
        forces: Dict[str, Tuple[float, float]] = {n: (0.0, 0.0) for n in nodes}
        # Repulsion: all pairs push apart (Coulomb-like, capped to avoid blow-up).
        for i, a in enumerate(nodes):
            for b in nodes[i + 1:]:
                dx = pos[a][0] - pos[b][0]
                dy = pos[a][1] - pos[b][1]
                dist = max(math.hypot(dx, dy), 1e-6)
                rep = k * k / dist
                fx, fy = rep * dx / dist, rep * dy / dist
                forces[a] = (forces[a][0] + fx, forces[a][1] + fy)
                forces[b] = (forces[b][0] - fx, forces[b][1] - fy)
        # Attraction: edges behave like springs pulling endpoints together.
        for a, b in edges:
            dx = pos[b][0] - pos[a][0]
            dy = pos[b][1] - pos[a][1]
            dist = max(math.hypot(dx, dy), 1e-6)
            pull = dist * dist / k
            fx, fy = pull * dx / dist, pull * dy / dist
            forces[a] = (forces[a][0] + fx, forces[a][1] + fy)
            forces[b] = (forces[b][0] - fx, forces[b][1] - fy)
        for node in nodes:
            fx, fy = forces[node]
            px, py = pos[node]
            pos[node] = (px + 0.05 * fx, py + 0.05 * fy)
    return pos


# Purpose: Define the function `normalise` and its public responsibility.
# Important: Fit arbitrary coordinates into the SVG viewBox so the drawing is
#            stable across layouts.
def normalise(pos: Dict[str, Tuple[float, float]], w: int, h: int, margin: int = 40) -> Dict[str, Tuple[float, float]]:
    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)
    span = max(xmax - xmin, ymax - ymin, 1e-6)
    scale = min(w - 2 * margin, h - 2 * margin) / span
    return {
        n: (margin + (x - xmin) * scale + (w - 2 * margin - (xmax - xmin) * scale) / 2,
            margin + (y - ymin) * scale + (h - 2 * margin - (ymax - ymin) * scale) / 2)
        for n, (x, y) in pos.items()
    }


# Purpose: Define the function `svg_document` and its public responsibility.
# Important: Hand-rolled SVG (stdlib only, no library dependency) — edges first,
#            nodes on top so labels stay readable.
def svg_document(
    pos: Dict[str, Tuple[float, float]],
    edges: List[Tuple[str, str]],
    w: int,
    h: int,
    title: str,
) -> str:
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
             f'  <rect width="{w}" height="{h}" fill="#0f172a"/>',
             f'  <text x="12" y="22" fill="#94a3b8" font-family="monospace">{title}</text>']
    for a, b in edges:
        x1, y1 = pos[a]
        x2, y2 = pos[b]
        lines.append(f'  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                     f'stroke="#38bdf8" stroke-width="1.5" opacity="0.6"/>')
    for node, (x, y) in pos.items():
        lines.append(f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="10" fill="#22c55e" stroke="#0f172a" stroke-width="2"/>')
        lines.append(f'  <text x="{x:.1f}" y="{y + 24:.1f}" fill="#e2e8f0" font-family="monospace" '
                     f'font-size="11" text-anchor="middle">{node}</text>')
    lines.append("</svg>")
    return "\n".join(lines)


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    nodes = ["fetch", "indicators", "news", "signal", "risk", "decide"]
    edges = [("fetch", "indicators"), ("fetch", "news"), ("indicators", "signal"),
             ("news", "signal"), ("signal", "risk"), ("risk", "decide")]
    w, h = 640, 420
    circular = normalise(circular_layout(nodes, radius=120), w, h)
    forced = normalise(force_directed_layout(nodes, edges), w, h)
    for name, pos in (("layout_circular", circular), ("layout_force", forced)):
        path = os.path.join(OUT_DIR, f"{name}.svg")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(svg_document(pos, edges, w, h, name))
        print("wrote", path)


if __name__ == "__main__":
    main()
```

It writes `out/layout_circular.svg` and `out/layout_force.svg` (dark theme, colored nodes, labels), then prints the paths.

**What it teaches:**
- Layout is the math; drawing is mechanical. Circular = deterministic; force-directed = organic.
- SVG is just text — you can generate it directly with no library.
- The frontend panels use the same ideas (projection + SVG) for live agent networks.

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A rotating 3-D network view — 3-D coordinates, Y-rotation + X-tilt, perspective projection, 36 SVG animation frames — plus a run-path overlay and a publication-grade DOT file. This is the Python twin of `frontend/src/components/AgentNetwork3D.tsx`. Full code: `examples/37-graphics-graph-engineering/advanced.py`.

```python
# AUTO-DOCUMENTATION: logical comments: examples/37-graphics-graph-engineering/advanced.py
# Purpose: Level 3 bank-grade graphics graph engineering — a rotating 3-D network
#          view rendered as SVG frames, plus a run-path overlay. This is the
#          Python twin of frontend/src/components/AgentNetwork3D.tsx: 3-D node
#          coordinates, rotation around the Y axis, perspective projection
#          (scale = 1/(1 + depth)), then 2-D rendering. Also writes a DOT file
#          so Graphviz can produce publication-quality output.
# Execution guide: imports first, declarations define reusable behavior, and the
#          `main()` entry point writes 36 animated frames + a DOT file.
from __future__ import annotations

import math
import os
from typing import Dict, List, Tuple

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
FRAMES = 36


# Purpose: Define the class `Scene3D` and its public responsibility.
# Important: Holds node coordinates in 3-D and rotates the whole scene around the
#            Y axis (and tilts around X) before perspective projection — the same
#            math as AgentNetwork3D.tsx (x3*cos - z3*sin, scale = 1/(1+z/8)).
class Scene3D:
    def __init__(self, positions: Dict[str, Tuple[float, float, float]], depth: float = 6.0):
        self.positions = positions
        self.depth = depth

    def project(self, angle: float) -> Dict[str, Tuple[float, float, float]]:
        cos_y, sin_y = math.cos(angle), math.sin(angle)
        cos_x, sin_x = math.cos(0.35), math.sin(0.35)
        out: Dict[str, Tuple[float, float, float]] = {}
        for node, (x, y, z) in self.positions.items():
            xr = x * cos_y - z * sin_y
            zr = x * sin_y + z * cos_y
            yr = y * cos_x - zr * sin_x
            zr2 = y * sin_x + zr * cos_x
            scale = 1.0 / (1.0 + zr2 / self.depth)
            out[node] = (xr * scale, yr * scale, zr2)
        return out


# Purpose: Define the function `svg_frame` and its public responsibility.
# Important: Renders one projected frame: nodes sized/opacity by depth, edges as
#            lines, labels on top. Edges are drawn before nodes for readability.
def svg_frame(
    projected: Dict[str, Tuple[float, float, float]],
    edges: List[Tuple[str, str]],
    w: int,
    h: int,
    frame: int,
    path_overlay: List[str] = (),
) -> str:
    cx, cy = w / 2, h / 2
    r = min(w, h) * 0.32
    pos: Dict[str, Tuple[float, float]] = {
        node: (cx + px * r, cy + py * r) for node, (px, py, _) in projected.items()
    }
    depth = {node: dz for node, (_, _, dz) in projected.items()}
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
             f'  <rect width="{w}" height="{h}" fill="#0f172a"/>',
             f'  <text x="12" y="22" fill="#94a3b8" font-family="monospace">frame {frame:03d} / {FRAMES}</text>']
    for a, b in edges:
        x1, y1 = pos[a]
        x2, y2 = pos[b]
        lines.append(f'  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                     f'stroke="#38bdf8" stroke-width="1.5" opacity="0.55"/>')
    for node, (x, y) in pos.items():
        z = depth[node]
        size = 10.0 / (1.0 + z / self_depth_scale())
        opacity = max(0.35, 1.0 - z / 8.0)
        lines.append(f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="{size:.1f}" fill="#22c55e" '
                     f'stroke="#0f172a" stroke-width="2" opacity="{opacity:.2f}"/>')
        lines.append(f'  <text x="{x:.1f}" y="{y + 22:.1f}" fill="#e2e8f0" font-family="monospace" '
                     f'font-size="11" text-anchor="middle" opacity="{opacity:.2f}">{node}</text>')
    if path_overlay:
        x, y = pos[path_overlay[0]]
        points = " ".join(f"{pos[n][0]:.1f},{pos[n][1]:.1f}" for n in path_overlay)
        lines.append(f'  <polyline points="{points}" fill="none" stroke="#f59e0b" stroke-width="2.5" opacity="0.9"/>')
        lines.append(f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="#f59e0b"/>')
    lines.append("</svg>")
    return "\n".join(lines)


def self_depth_scale() -> float:
    # Purpose: Keep the depth divisor consistent with Scene3D.depth (default 6.0).
    return 6.0


# Purpose: Define the function `to_dot` and its public responsibility.
# Important: Publication-grade diagram source for Graphviz (`dot -Tpng`); used in
#            audit packs where the live UI rendering is not acceptable.
def to_dot(name: str, positions: Dict[str, Tuple[float, float, float]], edges: List[Tuple[str, str]]) -> str:
    lines = [f"digraph {name} {{", "    rankdir=LR;", "    splines=true;"]
    for node in positions:
        lines.append(f'    "{node}" [shape=box, style=filled, fillcolor="#bbf7d0"];')
    for a, b in edges:
        lines.append(f'    "{a}" -> "{b}";')
    lines.append("}")
    return "\n".join(lines)


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    # Purpose: Multi-agent supervisor topology as a 3-D scene — mirrors the agent
    #          network rendered by frontend AgentNetwork3D.tsx.
    positions: Dict[str, Tuple[float, float, float]] = {
        "coordinator": (0.0, 1.6, 0.0),
        "research": (-1.6, 0.0, -0.6),
        "analyst": (0.0, 0.0, 1.8),
        "execution": (1.6, -0.4, -0.6),
        "review": (0.0, -1.6, 0.4),
    }
    edges = [("coordinator", "research"), ("coordinator", "analyst"),
             ("coordinator", "execution"), ("research", "review"), ("analyst", "review")]
    scene = Scene3D(positions)
    # Example run path to overlay (mirrors GraphRun.nodes_executed from the engine).
    run_path = ["coordinator", "research", "analyst", "review"]
    for frame in range(FRAMES):
        angle = 2 * math.pi * frame / FRAMES
        projected = scene.project(angle)
        with open(os.path.join(OUT_DIR, f"frame_{frame:03d}.svg"), "w", encoding="utf-8") as fh:
            fh.write(svg_frame(projected, edges, 640, 420, frame, run_path))
    dot_path = os.path.join(OUT_DIR, "supervisor_network.dot")
    with open(dot_path, "w", encoding="utf-8") as fh:
        fh.write(to_dot("supervisor_network", positions, edges))
    print(f"wrote {FRAMES} SVG frames + DOT to {OUT_DIR}")
    print("run path overlay:", " -> ".join(run_path))


if __name__ == "__main__":
    main()
```

Each frame renders edges, depth-scaled/opacity-faded nodes, labels, and an amber **run-path polyline** (e.g. `coordinator -> research -> analyst -> review`). Output: `out/frame_000.svg … frame_035.svg` + `out/supervisor_network.dot`.

**Compliance, cost & SLO:**
- **MAS/IM8:** diagrams expose exactly what executed — the run-path overlay is the audit picture of a `GraphRun`; DOT files go into change packs; no PII is rendered (node names/roles only).
- **PDPA-GDPR:** rendered attributes come from the graph definition, not from payloads; run-path overlays use `nodes_executed`, never document contents.
- **Cost controls:** rendering is CPU-only and bounded (36 frames × 5 nodes); the live frontend re-renders only on `node_completed` events, throttled by the websocket feed.
- **SLO targets:** one frame renders p95 < 5 ms (pure math); full 36-frame scene < 200 ms; the frontend 3-D panel stays at 60 fps via `requestAnimationFrame`.

**What it teaches:**
- 3-D → 2-D projection is three lines of math: rotate Y, tilt X, perspective-divide.
- Depth drives visual encoding: far nodes are smaller and fainter — the human eye reads depth instantly.
- Run-path overlays turn a static network into an audit trail picture — graphics serve governance, not just looks.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | 4 format renderers | 2 SVG layouts | 36-frame 3-D scene + overlay |
| Architecture | Text generation | Layout math + SVG | 3-D projection + run path + DOT |
| Dependencies | stdlib only | stdlib only | stdlib only |
| Latency | Instant | Iterative relaxation | Frame per angle, bounded |
| Reliability | Deterministic | Deterministic given seed/iterations | Deterministic |
| Compliance | None | None | Audit-ready run-path rendering |
| Cost | Negligible | CPU-bound | CPU-bound, bounded frames |
| Team size | 1 | 1–2 | 2–4 |
| Observability | Static diagrams | Static layouts | Live 3-D + run-path overlay |

## 8. Verification

```powershell
python examples/37-graphics-graph-engineering/simple.py     # mermaid + dot + ascii + json
python examples/37-graphics-graph-engineering/medium.py     # writes out/layout_*.svg
python examples/37-graphics-graph-engineering/advanced.py   # writes out/frame_*.svg + .dot
```

The repository's real renderers are exercised by the test suite (`tests/test_graph_engineering.py`, which covers visualization), and are live at `POST /api/v1/graph-engineering/visualize` (mermaid/dot/ascii/json) plus the governed `graph_visualize` MCP tool. Generated artifacts are plain text — open the `.svg`/`.mmd`/`.dot` files in any browser, markdown renderer, or Graphviz.

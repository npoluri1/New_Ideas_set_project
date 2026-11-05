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

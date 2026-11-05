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

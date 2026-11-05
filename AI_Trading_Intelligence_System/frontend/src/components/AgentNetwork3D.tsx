"use client";
// AUTO-DOCUMENTATION: logical comments: frontend/src/components/AgentNetwork3D.tsx
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import React from "react";

const API = "/api/v1";

function useFetch<T = any>(url: string, deps: React.DependencyList = []): { data: T | null } {
  const [data, setData] = React.useState<T | null>(null);
  React.useEffect(() => {
    let cancelled = false;
    fetch(`${API}${url}`)
      .then((r) => r.json())
      .then((d) => { if (!cancelled) setData(d); })
      .catch(() => {});
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return { data };
}

const TYPE_COLOR: Record<string, string> = {
  coordinator: "#60a5fa",
  research: "#8b5cf6",
  analysis: "#22c55e",
  execution: "#f59e0b",
  review: "#ec4899",
  subagent: "#06b6d4",
  specialist: "#a3e635",
};

export default function AgentNetwork3D({ height = 320 }: { height?: number }) {
  const { data } = useFetch<any>("/agents/topology", []);

  const agents = React.useMemo(() => (Array.isArray(data?.agents) ? data.agents : []), [data]);
  const edges: string[][] = React.useMemo(() => (Array.isArray(data?.edges) ? data.edges : []), [data]);
  const edgeTypes = React.useMemo(() => (Array.isArray(data?.edge_types) ? data.edge_types : []), [data]);

  // Project 3D coords (y up, x right, z depth) -> 2D via rotating frame.
  const W = 560;
  const H = height;
  const cx = W / 2;
  const cy = H / 2;
  const r = Math.min(W, H) * 0.32;
  const ROTATE_MS = 18000;

  const [t, setT] = React.useState(0);
  React.useEffect(() => {
    let rafId: number;
    let start = performance.now();
    const tick = (now: number) => {
      setT(((now - start) % ROTATE_MS) / ROTATE_MS);
      rafId = requestAnimationFrame(tick);
    };
    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
  }, []);

  const angle = t * Math.PI * 2;
  const cos = Math.cos(angle), sin = Math.sin(angle);

  const projected = React.useMemo(
    () =>
      agents.map((a: any) => {
        const x3 = a.x ?? 0, y3 = a.y ?? 0, z3 = a.z ?? 0;
        const xr = x3 * cos - z3 * sin;
        const zr = x3 * sin + z3 * cos;
        const scale = 1 / (1 + zr / 8);
        const px = cx + xr * r * scale;
        const py = cy + y3 * r * scale;
        return { ...a, px, py, depth: zr, scale };
      }),
    [agents, angle, r, cx, cy],
  );

  const agentMap = React.useMemo(() => {
    const m: Record<string, any> = {};
    for (const a of projected) m[a.id] = a;
    return m;
  }, [projected]);

  const drawnEdges = React.useMemo(
    () =>
      edges.map((pair: string[], i: number) => {
        const a = agentMap[pair[0]];
        const b = agentMap[pair[1]];
        if (!a || !b) return null;
        const typeEntry = edgeTypes.find((et: any[]) => et[0] === pair[0] && et[1] === pair[1]);
        const edgeType = typeEntry?.[2] ?? "weak";
        return { a, b, key: `${pair[0]}-${pair[1]}`, i, edgeType };
      }).filter(Boolean),
    [edges, agentMap, edgeTypes],
  );

  return (
    <div
      style={{
        background: "linear-gradient(135deg, #0d1421, #111827)",
        borderRadius: 12,
        border: "1px solid #1f2937",
        padding: 16,
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 8 }}>
        <div style={{ fontSize: "0.85rem", color: "#9ca3af", fontWeight: 600 }}>
          Multi-Agent Coordination Network
        </div>
        <div style={{ fontSize: "0.7rem", color: "#6b7280" }}>
          {agents.length} agents · {edges.length} edges · rotating
        </div>
      </div>

      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} style={{ background: "#0a0e17", borderRadius: 8 }}>
        <defs>
          <radialGradient id="haze" cx="50%" cy="50%" r="60%">
            <stop offset="0%" stopColor="rgba(96,165,250,0.06)" />
            <stop offset="100%" stopColor="rgba(0,0,0,0)" />
          </radialGradient>
          <filter id="glow">
            <feGaussianBlur stdDeviation="2" result="b" />
            <feMerge>
              <feMergeNode in="b" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>

        <rect x={0} y={0} width={W} height={H} fill="url(#haze)" />

        {/* Edges (sorted by average depth so back edges draw first) */}
        {drawnEdges
          .slice()
          .sort((a: any, b: any) => (a.a.depth + a.b.depth) - (b.a.depth + b.b.depth))
          .map((e: any) => {
            const { a, b, key, edgeType } = e;
            const dasharray = edgeType === "strong" ? "0" : "4 4";
            return (
              <line
                key={key}
                x1={a.px}
                y1={a.py}
                x2={b.px}
                y2={b.py}
                stroke={edgeType === "strong" ? "rgba(96, 165, 250, 0.45)" : "rgba(156, 163, 175, 0.25)"}
                strokeWidth={edgeType === "strong" ? 1.4 : 0.8}
                strokeDasharray={dasharray}
              />
            );
          })}

        {/* Animated activity pulse on first edge */}
        {drawnEdges[0] && (
          <circle r="3" fill="#22c55e" filter="url(#glow)">
            <animateMotion dur={drawnEdges[0] ? "2.4s" : "0s"} repeatCount="indefinite" path={`M ${drawnEdges[0].a.px} ${drawnEdges[0].a.py} L ${drawnEdges[0].b.px} ${drawnEdges[0].b.py}`} />
          </circle>
        )}

        {/* Nodes */}
        {projected
          .slice()
          .sort((a: any, b: any) => a.depth - b.depth)
          .map((a: any) => {
            const r = 6 + (a.load || 0) * 8;
            return (
              <g key={a.id}>
                <circle
                  cx={a.px}
                  cy={a.py}
                  r={r * a.scale}
                  fill={TYPE_COLOR[a.type] || "#9ca3af"}
                  stroke="#0a0e17"
                  strokeWidth={1}
                  opacity={0.55 + 0.4 * a.scale}
                  filter={a.type === "coordinator" ? "url(#glow)" : undefined}
                />
                <text x={a.px} y={a.py + r * a.scale + 11} textAnchor="middle" fontSize="9.5" fill="#9ca3af">
                  {a.id}
                </text>
                <text x={a.px} y={a.py - r * a.scale - 4} textAnchor="middle" fontSize="7.5" fill="#6b7280">
                  {Math.round((a.load || 0) * 100)}%
                </text>
              </g>
            );
          })}
      </svg>

      <div style={{ marginTop: 8, display: "flex", flexWrap: "wrap", gap: 8, fontSize: "0.65rem" }}>
        {Object.entries(TYPE_COLOR).map(([k, c]) => (
          <span key={k} style={{ display: "flex", alignItems: "center", gap: 4, color: "#9ca3af" }}>
            <span style={{ width: 8, height: 8, borderRadius: 4, background: c, display: "inline-block" }} />
            {k}
          </span>
        ))}
      </div>
    </div>
  );
}

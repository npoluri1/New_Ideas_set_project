"use client";
// AUTO-DOCUMENTATION: logical comments: frontend/src/components/CorrelationHeatmap.tsx
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import React from "react";

const API = "/api/v1";
const DEFAULT_BASKET = ["AAPL", "MSFT", "GOOGL", "NVDA", "META", "AMZN", "TSLA", "SPY"];

function useFetch<T = any>(): { data: T | null; post: (url: string, body: any, deps: any[]) => void } {
  const [data, setData] = React.useState<T | null>(null);
  const post = React.useCallback((url: string, body: any, deps: any[]) => {
    let cancelled = false;
    fetch(`${API}${url}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    })
      .then((r) => r.json())
      .then((d) => { if (!cancelled) setData(d); })
      .catch(() => {});
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  return { data, post };
}

function corrColor(c: number): string {
  // Diverging: -1 red, 0 grey, +1 green
  const intensity = Math.min(1, Math.abs(c));
  if (c >= 0) {
    // green
    return `rgba(34, 197, 94, ${intensity})`;
  } else {
    // red
    return `rgba(239, 68, 68, ${intensity})`;
  }
}

export default function CorrelationHeatmap({
  symbols = DEFAULT_BASKET,
  hours = 1, // dummy for refresh-key; would call metrics here in a fuller impl
}: {
  symbols?: string[];
  hours?: number;
}) {
  const { data, post } = useFetch<any>();
  const [hovered, setHovered] = React.useState<{ a: string; b: string; v: number } | null>(null);

  React.useEffect(() => {
    const cleanup = post("/risk/correlation", symbols, [symbols.join(","), hours]);
    return cleanup;
  }, [symbols.join(","), hours, post]);

  const xs = Array.isArray(data?.symbols) ? data.symbols : symbols;
  const matrix: Record<string, Record<string, number>> = data?.matrix ?? {};

  const size = Math.min(72, Math.max(28, Math.floor(540 / Math.max(xs.length, 1))));

  return (
    <div
      style={{
        background: "linear-gradient(135deg, #0d1421, #111827)",
        borderRadius: 12,
        border: "1px solid #1f2937",
        padding: 16,
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline", marginBottom: 12 }}>
        <div style={{ fontSize: "0.85rem", color: "#9ca3af", fontWeight: 600 }}>
          Correlation Matrix
        </div>
        <div style={{ fontSize: "0.7rem", color: "#6b7280" }}>
          {xs.length} symbols · 252-day log returns
        </div>
      </div>

      <div style={{ overflow: "auto" }}>
        <div
          style={{
            display: "grid",
            gridTemplateColumns: `repeat(${xs.length + 1}, ${size}px)`,
            gap: 2,
            fontSize: "0.65rem",
            width: "fit-content",
          }}
        >
          <div />
          {xs.map((s: string) => (
            <div key={`h-${s}`} style={{ textAlign: "center", color: "#60a5fa", padding: 4, fontWeight: 600 }}>
              {s.slice(0, 6)}
            </div>
          ))}
          {xs.map((rowS: string) => (
            <React.Fragment key={rowS}>
              <div style={{ color: "#60a5fa", padding: 4, textAlign: "right", fontWeight: 600 }}>{rowS.slice(0, 6)}</div>
              {xs.map((colS: string) => {
                const v = matrix[rowS]?.[colS];
                if (v == null) return <div key={`${rowS}-${colS}`} style={{ background: "#0a0e17" }} />;
                const bg = corrColor(v);
                return (
                  <div
                    key={`${rowS}-${colS}`}
                    onMouseEnter={() => setHovered({ a: rowS, b: colS, v })}
                    onMouseLeave={() => setHovered(null)}
                    title={`${rowS} ↔ ${colS}: ${v.toFixed(3)}`}
                    style={{
                      background: bg,
                      padding: 4,
                      textAlign: "center",
                      color: Math.abs(v) > 0.6 ? "#0a0e17" : "#e2e8f0",
                      fontWeight: rowS === colS ? 700 : 400,
                      cursor: rowS === colS ? "default" : "pointer",
                      border: rowS === colS ? "1px solid #374151" : "none",
                    }}
                  >
                    {v.toFixed(2)}
                  </div>
                );
              })}
            </React.Fragment>
          ))}
        </div>
      </div>

      <div style={{ marginTop: 10, fontSize: "0.7rem", color: "#9ca3af", minHeight: 14 }}>
        {hovered ? (
          <>
            <span style={{ color: "#60a5fa" }}>{hovered.a}</span> ↔ <span style={{ color: "#60a5fa" }}>{hovered.b}</span>
            <span style={{ marginLeft: 8, fontWeight: 700, color: hovered.v >= 0 ? "#22c55e" : "#ef4444" }}>
              ρ = {hovered.v.toFixed(3)}
            </span>
          </>
        ) : (
          <>Hover a cell to inspect · darker = stronger</>
        )}
      </div>
    </div>
  );
}

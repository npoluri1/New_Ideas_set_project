"use client";
// AUTO-DOCUMENTATION: logical comments: frontend/src/components/VolSurface3D.tsx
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

/** Map IV (in pct, e.g. 25 for 25%) to a red→yellow→white gradient. */
function ivColor(iv: number, min: number, max: number): string {
  const t = Math.max(0, Math.min(1, (iv - min) / Math.max(max - min, 0.1)));
  // RGB interpolate: red(180,40,40) -> yellow(245,200,80) -> green(120,200,120)
  if (t < 0.5) {
    const u = t / 0.5;
    const r = Math.round(180 + (245 - 180) * u);
    const g = Math.round(40 + (200 - 40) * u);
    const b = Math.round(40 + (80 - 40) * u);
    return `rgb(${r}, ${g}, ${b})`;
  } else {
    const u = (t - 0.5) / 0.5;
    const r = Math.round(245 + (120 - 245) * u);
    const g = Math.round(200 + (200 - 200) * u);
    const b = Math.round(80 + (120 - 80) * u);
    return `rgb(${r}, ${g}, ${b})`;
  }
}

export default function VolSurface3D({ symbol = "AAPL", strikes = 9, expiries = 6 }: { symbol?: string; strikes?: number; expiries?: number }) {
  const { data } = useFetch<any>(`/options/vol-surface/${symbol}?strikes=${strikes}&expiries=${expiries}`, [symbol, strikes, expiries]);

  const rows: any[] = Array.isArray(data?.surface) ? data.surface : [];
  const ks: number[] = Array.isArray(data?.strikes_pct) ? data.strikes_pct : [];
  const expiriesDays: number[] = Array.isArray(data?.expiries_days) ? data.expiries_days : [];
  const spot = data?.spot;
  const skew = data?.skew;
  const term = data?.term;
  const smile = data?.smile;

  // Cell size derived from row/col count.
  const cellSize = Math.min(54, Math.floor(420 / Math.max(ks.length + 1, 1)));
  const depthPx = 12;

  // Compute IV min/max for normalization.
  const allIv: number[] = [];
  for (const r of rows) {
    for (const p of (r.points ?? [])) allIv.push(p.iv_pct ?? 0);
  }
  const minIv = allIv.length ? Math.min(...allIv) : 10;
  const maxIv = allIv.length ? Math.max(...allIv) : 50;
  const sweepName = `surf-sweep-${(symbol || "x").replace(/[^a-z0-9]/gi, "")}`;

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
        <div>
          <div style={{ fontSize: "0.85rem", color: "#9ca3af", fontWeight: 600 }}>
            Implied Volatility Surface
          </div>
          {spot != null && (
            <div style={{ fontSize: "0.7rem", color: "#6b7280" }}>
              Spot ${spot} · skew {skew?.toFixed?.(3) ?? "—"} · smile {smile?.toFixed?.(3) ?? "—"} · term {term?.toFixed?.(3) ?? "—"}
            </div>
          )}
        </div>
        <div style={{ fontSize: "0.7rem", color: "#6b7280" }}>
          {ks.length} strikes × {expiriesDays.length} expiries
        </div>
      </div>

      {rows.length === 0 ? (
        <div style={{ padding: 40, textAlign: "center", color: "#6b7280" }}>Loading vol surface…</div>
      ) : (
        <div style={{ display: "flex", justifyContent: "center" }}>
          <div style={{ position: "relative" }}>
            {/* iso "depth" by stacking offset rows */}
            <div style={{ display: "flex", flexDirection: "column", gap: 4, alignItems: "center" }}>
              {/* header row of strikes */}
              <div style={{ display: "flex", gap: 2, marginLeft: depthPx * (rows.length - 1) }}>
                <div style={{ width: cellSize, fontSize: "0.62rem", color: "#6b7280" }}>DTE \\ K%</div>
                {ks.map((k: number, i: number) => (
                  <div
                    key={`k-${i}`}
                    style={{
                      width: cellSize,
                      fontSize: "0.62rem",
                      color: i === Math.floor(ks.length / 2) ? "#22c55e" : "#9ca3af",
                      textAlign: "center",
                      fontWeight: i === Math.floor(ks.length / 2) ? 700 : 400,
                    }}
                  >
                    {(k * 100).toFixed(1)}%
                  </div>
                ))}
              </div>

              {rows.map((row, rowIdx) => {
                const offset = depthPx * (rows.length - 1 - rowIdx);
                return (
                  <div
                    key={`row-${rowIdx}`}
                    style={{
                      display: "flex",
                      gap: 2,
                      transform: `translate(${offset}px, ${-offset}px)`,
                      transition: "transform 200ms ease",
                    }}
                  >
                    <div
                      style={{
                        width: cellSize,
                        fontSize: "0.62rem",
                        color: "#9ca3af",
                        fontWeight: 600,
                        display: "flex",
                        alignItems: "center",
                      }}
                    >
                      {row.dte}d
                    </div>
                    {(row.points ?? []).map((p: any, i: number) => {
                      const isAtm = i === Math.floor(ks.length / 2);
                      const bg = ivColor(p.iv_pct ?? 0, minIv, maxIv);
                      return (
                        <div
                          key={`cell-${rowIdx}-${i}`}
                          title={`${row.dte}d · ${(p.strike_pct * 100).toFixed(1)}% strike · IV ${p.iv_pct}% · $${p.strike}`}
                          style={{
                            width: cellSize,
                            height: cellSize,
                            background: bg,
                            borderRadius: 3,
                            display: "flex",
                            alignItems: "center",
                            justifyContent: "center",
                            fontSize: "0.6rem",
                            color: Math.abs((p.iv_pct ?? 0) - (minIv + maxIv) / 2) < (maxIv - minIv) / 4 ? "#0a0e17" : "#e2e8f0",
                            fontWeight: isAtm ? 700 : 400,
                            border: isAtm ? "1px solid #22c55e" : "none",
                          }}
                        >
                          {(p.iv_pct ?? 0).toFixed(1)}
                        </div>
                      );
                    })}
                  </div>
                );
              })}
            </div>

            {/* 4D time-sweep overlay: animated cyan highlight moving top→bottom */}
            <div
              aria-hidden
              style={{
                position: "absolute",
                inset: 0,
                pointerEvents: "none",
                background:
                  "linear-gradient(180deg, transparent 0%, rgba(34, 211, 238, 0.15) 50%, transparent 100%)",
                backgroundSize: "100% 200%",
                animation: `${sweepName} 4s linear infinite`,
              }}
            />
            <style>{`@keyframes ${sweepName} { 0% { background-position: 0% -100%; } 100% { background-position: 0% 100%; } }`}</style>
          </div>
        </div>
      )}

      <div style={{ marginTop: 10, display: "flex", justifyContent: "space-between", fontSize: "0.65rem", color: "#6b7280" }}>
        <span>IV min: {minIv.toFixed(1)}%</span>
        <span>IV max: {maxIv.toFixed(1)}%</span>
      </div>
    </div>
  );
}

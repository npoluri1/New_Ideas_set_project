"use client";
// AUTO-DOCUMENTATION: logical comments: frontend/src/components/RegimeCard.tsx
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import React from "react";

const API = "/api/v1";

const STATES = ["bull_trend", "bear_trend", "sideways", "high_volatility"] as const;
type Regime = typeof STATES[number];

const STATE_LABEL: Record<Regime, string> = {
  bull_trend: "Bull Trend",
  bear_trend: "Bear Trend",
  sideways: "Sideways",
  high_volatility: "High Vol",
};
const STATE_COLOR: Record<Regime, string> = {
  bull_trend: "#22c55e",
  bear_trend: "#ef4444",
  sideways: "#9ca3af",
  high_volatility: "#f59e0b",
};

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

export default function RegimeCard({ symbol = "SPY", compact = false }: { symbol?: string; compact?: boolean }) {
  const { data } = useFetch<any>(`/regime/detect?symbol=${symbol}`, [symbol]);
  const regime = data?.regime as Regime | undefined;
  const confidence = data?.confidence ?? 0;
  const metrics = data?.metrics ?? {};
  const transitions = data?.transitions ?? {};
  const regimes: Regime[] = data?.regimes ?? STATES as unknown as Regime[];

  const bg = regime ? STATE_COLOR[regime] : "#9ca3af";

  if (compact) {
    return (
      <div
        title={`Regime: ${regime ? STATE_LABEL[regime] : "—"} (conf ${(confidence * 100).toFixed(0)}%)`}
        style={{
          padding: "4px 0",
        }}
      >
        <div style={{ fontSize: "0.62rem", color: "#6b7280", textTransform: "uppercase", letterSpacing: 0.4 }}>
          Regime
        </div>
        <div style={{ fontSize: "0.95rem", fontWeight: 700, color: bg }}>
          {regime ? STATE_LABEL[regime] : "—"}
        </div>
        <div style={{ fontSize: "0.6rem", color: "#4b5563" }}>
          {regime ? `${(confidence * 100).toFixed(0)}% conf` : ""}
        </div>
      </div>
    );
  }

  return (
    <div
      style={{
        background: "linear-gradient(135deg, #0d1421, #111827)",
        borderRadius: 12,
        border: `1px solid ${regime ? STATE_COLOR[regime] : "#1f2937"}`,
        padding: 16,
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
        <div>
          <div style={{ fontSize: "0.7rem", color: "#6b7280", textTransform: "uppercase", letterSpacing: 0.4 }}>
            Market Regime · {symbol}
          </div>
          <div style={{ fontSize: "1.5rem", fontWeight: 800, color: bg, marginTop: 2 }}>
            {regime ? STATE_LABEL[regime] : "—"}
          </div>
        </div>
        {regime && (
          <div style={{ textAlign: "right" }}>
            <div style={{ fontSize: "0.7rem", color: "#6b7280" }}>Confidence</div>
            <div style={{ fontSize: "1.5rem", fontWeight: 700, color: bg }}>{(confidence * 100).toFixed(0)}%</div>
          </div>
        )}
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 8, marginBottom: 14 }}>
        <Stat label="30d Ret" value={`${metrics.recent_return_30d_pct ?? 0}%`} color={pnl(metrics.recent_return_30d_pct)} />
        <Stat label="30d Vol" value={`${metrics.vol_30d_pct ?? 0}%`} color="#f59e0b" />
        <Stat label="Vol Ratio" value={`${metrics.vol_ratio ?? 0}×`} color={(metrics.vol_ratio ?? 0) > 1.5 ? "#f59e0b" : "#9ca3af"} />
        <Stat label="ADX" value={`${metrics.adx_proxy ?? 0}`} color={(metrics.adx_proxy ?? 0) > 25 ? "#22c55e" : "#9ca3af"} />
      </div>

      <div style={{ marginTop: 8 }}>
        <div style={{ fontSize: "0.7rem", color: "#6b7280", marginBottom: 6 }}>Transition probability matrix</div>
        <div style={{ display: "grid", gridTemplateColumns: `repeat(${regimes.length + 1}, 1fr)`, gap: 2, fontSize: "0.65rem" }}>
          <div />
          {regimes.map((r) => (
            <div key={`h-${r}`} style={{ textAlign: "center", color: "#9ca3af", padding: 4 }}>{STATE_LABEL[r]}</div>
          ))}
          {regimes.map((fromR) => (
            <React.Fragment key={fromR}>
              <div style={{ color: STATE_COLOR[fromR], fontWeight: 600, padding: 4 }}>{STATE_LABEL[fromR]}</div>
              {regimes.map((toR) => {
                const p = transitions[fromR]?.[toR] ?? 0;
                const intensity = Math.min(1, p * 1.5);
                return (
                  <div
                    key={`${fromR}-${toR}`}
                    title={`${STATE_LABEL[fromR]} → ${STATE_LABEL[toR]}: ${(p * 100).toFixed(0)}%`}
                    style={{
                      background: `rgba(96, 165, 250, ${intensity})`,
                      padding: 4,
                      textAlign: "center",
                      color: intensity > 0.5 ? "#0a0e17" : "#e2e8f0",
                      fontWeight: fromR === toR ? 700 : 400,
                    }}
                  >
                    {(p * 100).toFixed(0)}%
                  </div>
                );
              })}
            </React.Fragment>
          ))}
        </div>
      </div>
    </div>
  );
}

function Stat({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div style={{ padding: "6px 8px", background: "#0a0e17", borderRadius: 6 }}>
      <div style={{ fontSize: "0.62rem", color: "#6b7280", textTransform: "uppercase" }}>{label}</div>
      <div style={{ fontSize: "0.95rem", fontWeight: 700, color }}>{value}</div>
    </div>
  );
}

function pnl(n: number | undefined): string {
  if (n == null) return "#9ca3af";
  return n >= 0 ? "#22c55e" : "#ef4444";
}

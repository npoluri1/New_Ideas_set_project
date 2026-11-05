"use client";
// AUTO-DOCUMENTATION: logical comments: frontend/src/components/LiveAnalyticsBar.tsx
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import React from "react";

const API = "/api/v1";

type FetchState<T> = { data: T | null; loading: boolean; error: string | null };
function useFetch<T = any>(url: string, deps: React.DependencyList = [], pollMs: number | null = null): FetchState<T> {
  const [data, setData] = React.useState<T | null>(null);
  const [loading, setLoading] = React.useState(true);
  const [error, setError] = React.useState<string | null>(null);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  React.useEffect(() => {
    let cancelled = false;
    const fetchOnce = () => {
      setLoading(true);
      fetch(`${API}${url}`)
        .then((r) => r.json())
        .then((d) => { if (!cancelled) { setData(d); setLoading(false); } })
        .catch((e) => { if (!cancelled) { setError(String(e?.message || e)); setLoading(false); } });
    };
    fetchOnce();
    let intervalId: ReturnType<typeof setInterval> | null = null;
    if (typeof pollMs === "number" && pollMs > 0) {
      intervalId = setInterval(fetchOnce, pollMs);
    }
    return () => {
      cancelled = true;
      if (intervalId) clearInterval(intervalId);
    };
  }, deps);
  return { data, loading, error };
}

/** Compact 8-pill bar shown at top of dashboard:
 *   [Universe stats] [FEDFUNDS] [CPI] [UNRATE]
 *   [{symbol} RSI] [{symbol} MACD-H] [{symbol} ADX] [{symbol} vs SMA20].
 *  Fails open \u2014 missing fetches render \u2014.
 */
export default function LiveAnalyticsBar({ symbol }: { symbol: string }) {
  const ust = useFetch<any>("/universe/stats", []);
  const fred = useFetch<any>("/data/fred/FEDFUNDS", []);
  const cpi = useFetch<any>("/data/fred/CPIAUCSL", []);
  const unrate = useFetch<any>("/data/fred/UNRATE", []);
  const ta = useFetch<any>(`/ta/${symbol}`, [symbol]);
  const regime = useFetch<any>("/regime/detect?symbol=SPY", []);
  const cacheStats = useFetch<any>("/system/cache-stats", [], 30000);

const REGIME_COLOR: Record<string, string> = {
  bull_trend: "#22c55e",
  bear_trend: "#ef4444",
  sideways: "#9ca3af",
  high_volatility: "#f59e0b",
};
const REGIME_LABEL: Record<string, string> = {
  bull_trend: "Bull Trend",
  bear_trend: "Bear Trend",
  sideways: "Sideways",
  high_volatility: "High Vol",
};
const regimeState: string | undefined = regime.data?.regime;
const regimeConf: number = regime.data?.confidence ?? 0;
const regimeColor = regimeState ? (REGIME_COLOR[regimeState] ?? "#9ca3af") : "#9ca3af";
const regimeLabel = regimeState ? (REGIME_LABEL[regimeState] ?? regimeState) : "—";

// Data-quality pill derivation
const analyticsFallbacks: number = cacheStats.data?.analytics_synthetic_fallbacks ?? 0;
const totalReqs: number = cacheStats.data?.aggregates?.total_requests ?? 0;
const totalErrs: number = cacheStats.data?.aggregates?.total_errors ?? 0;
const errRate: number = totalReqs > 0 ? totalErrs / totalReqs : 0;
const dataHealth: "live" | "mixed" | "degraded" =
  analyticsFallbacks === 0 && errRate < 0.05
    ? "live"
    : analyticsFallbacks > 5 || errRate > 0.5
      ? "degraded"
      : "mixed";
const dataColor =
  dataHealth === "live" ? "#22c55e" : dataHealth === "mixed" ? "#f59e0b" : "#ef4444";
const dataLabel =
  dataHealth === "live" ? "LIVE" : dataHealth === "mixed" ? "MIXED" : "SYNTH";
const dataSub =
  totalReqs > 0
    ? `${totalReqs}req · ${(errRate * 100).toFixed(1)}%err`
    : analyticsFallbacks > 0
      ? `${analyticsFallbacks} fallback`
      : "warming up";

  const stats = ust.data?.stats || {};
  const last = (s: any) => s?.series?.observations?.[s?.series?.observations?.length - 1] || s?.observations?.[s?.observations?.length - 1];
  const fedVal = last(fred.data);
  const cpiVal = last(cpi.data);
  const unrateVal = last(unrate.data);

  const rsi = ta.data?.indicators?.rsi_14;
  const macdHist = ta.data?.indicators?.macd_hist;
  const adx = ta.data?.indicators?.adx;
  const sma20 = ta.data?.indicators?.sma_20;
  const lastClose = ta.data?.indicators?._meta?.last_close;
  const bias = (lastClose != null && sma20 != null)
    ? (lastClose > sma20 ? "Above 20-SMA" : "Below 20-SMA")
    : "\u2014";
  const biasColor = (lastClose != null && sma20 != null)
    ? (lastClose > sma20 ? "#22c55e" : "#ef4444")
    : "#9ca3af";

  return (
    <div
      style={{
        display: "grid",
        gridTemplateColumns: "repeat(10, 1fr)",
        gap: 8,
        marginBottom: 16,
        padding: "10px 14px",
        background: "linear-gradient(135deg, #0d1421, #111827)",
        borderRadius: 10,
        border: "1px solid #1f2937",
      }}
      title={`Powered by src/api/analytics.py \u2014 ${symbol}`}
    >
      <Pill
        label="Universe"
        value={`${stats.total ?? "\u2026"} symbols`}
        sub={`${stats.sectors ?? 0} sectors \u00b7 6 asset classes`}
        color="#60a5fa"
      />
      <Pill
        label="FEDFUNDS"
        value={typeof fedVal?.value === "number" ? `${Number(fedVal.value).toFixed(2)}%` : "\u2014"}
        sub={fedVal?.date ?? ""}
        color="#f59e0b"
      />
      <Pill
        label="CPI"
        value={typeof cpiVal?.value === "number" ? Number(cpiVal.value).toFixed(1) : "\u2014"}
        sub={cpiVal?.date ?? ""}
        color="#8b5cf6"
      />
      <Pill
        label="UNRATE"
        value={typeof unrateVal?.value === "number" ? `${Number(unrateVal.value).toFixed(1)}%` : "\u2014"}
        sub={unrateVal?.date ?? ""}
        color="#22c55e"
      />
      <Pill
        label={`${symbol} RSI`}
        value={typeof rsi === "number" ? Number(rsi).toFixed(1) : "\u2014"}
        sub="14-period"
        color={typeof rsi === "number" ? (rsi > 70 ? "#ef4444" : rsi < 30 ? "#22c55e" : "#60a5fa") : "#9ca3af"}
      />
      <Pill
        label={`${symbol} MACD-H`}
        value={typeof macdHist === "number" ? Number(macdHist).toFixed(3) : "\u2014"}
        sub="histogram"
        color={typeof macdHist === "number" ? (macdHist >= 0 ? "#22c55e" : "#ef4444") : "#9ca3af"}
      />
      <Pill
        label={`${symbol} ADX`}
        value={typeof adx === "number" ? Number(adx).toFixed(1) : "\u2014"}
        sub="trend strength"
        color={typeof adx === "number" ? (adx > 25 ? "#22c55e" : "#9ca3af") : "#9ca3af"}
      />
      <Pill
        label={`${symbol} vs SMA20`}
        value={bias}
        sub={lastClose && sma20 ? `@$${lastClose.toFixed(2)}` : ""}
        color={biasColor}
      />
      <Pill
        label="Regime (SPY)"
        value={regimeLabel}
        sub={regimeState ? `${(regimeConf * 100).toFixed(0)}% conf` : ""}
        color={regimeColor}
      />
      <Pill
        label="Data Src"
        value={dataLabel}
        sub={dataSub}
        color={dataColor}
      />
    </div>
  );
}

function Pill({ label, value, sub, color }: { label: string; value: string; sub?: string; color?: string }) {
  return (
    <div style={{ padding: "4px 0" }}>
      <div
        style={{
          fontSize: "0.62rem",
          color: "#6b7280",
          textTransform: "uppercase",
          letterSpacing: 0.4,
          whiteSpace: "nowrap",
          overflow: "hidden",
          textOverflow: "ellipsis",
        }}
      >
        {label}
      </div>
      <div
        style={{
          fontSize: "0.95rem",
          fontWeight: 700,
          color: color || "#e2e8f0",
          marginTop: 1,
          whiteSpace: "nowrap",
          overflow: "hidden",
          textOverflow: "ellipsis",
        }}
      >
        {value}
      </div>
      <div style={{ fontSize: "0.6rem", color: "#4b5563", whiteSpace: "nowrap" }}>{sub || " "}</div>
    </div>
  );
}

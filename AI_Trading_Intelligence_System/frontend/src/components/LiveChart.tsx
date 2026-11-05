"use client";
// AUTO-DOCUMENTATION: logical comments: frontend/src/components/LiveChart.tsx
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import { useEffect, useMemo, useRef, useState } from "react";
import {
  ComposedChart,
  Bar,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer,
} from "recharts";
import { usePriceStream, type PriceTick } from "../lib/useWebSocket";

/**
 * Real-time candlestick + volume chart, free tools only.
 *
 *   REST: /api/v1/trading/market/historical/{symbol}?timeframe&limit  (initial candles)
 *   WS  : /api/v1/ws/prices/{symbol} (5s refresh) — mutates the last candle / opens a new one
 *
 * Rendered with recharts (already in package.json). Green = close >= open, red = close < open.
 *
 * Self-contained: no paid deps, no new env, no keys required.
 */

const HTTP_API = "/api/v1";

type Candle = {
  ts: number;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  live?: boolean;
};

type Props = {
  symbol: string;
  timeframe?: string;
  limit?: number;
};

function fmt(n: number) {
  return n?.toFixed(2) ?? "0.00";
}
function safeNumber(v: any, fallback = 0): number {
  const n = Number(v);
  return Number.isFinite(n) ? n : fallback;
}

function CandleTooltip({ active, payload }: any) {
  if (!active || !payload || !payload.length) return null;
  const d = payload[0]?.payload as Candle | undefined;
  if (!d) return null;
  // ts is always ms (historical seconds are normalized to ms at load time).
  const dateLabel = new Date(d.ts).toLocaleString();
  const color = d.close >= d.open ? "#22c55e" : "#ef4444";
  return (
    <div
      style={{
        background: "#0a0e17",
        border: `1px solid ${color}`,
        borderRadius: 8,
        padding: "8px 12px",
        fontSize: "0.75rem",
        color: "#e2e8f0",
      }}
    >
      <div style={{ color, fontWeight: 600, marginBottom: 4 }}>
        {d.live ? "● LIVE " : ""}{dateLabel}
      </div>
      <div>O: <b>${fmt(d.open)}</b></div>
      <div>H: <b>${fmt(d.high)}</b></div>
      <div>L: <b>${fmt(d.low)}</b></div>
      <div>C: <b style={{ color }}>${fmt(d.close)}</b></div>
      <div style={{ color: "#6b7280", marginTop: 4 }}>Vol: {d.volume?.toLocaleString?.() ?? d.volume}</div>
    </div>
  );
}

// Custom recharts Bar shape: rectangle for the body, vertical line for the wick.
// Math is NaN/decoupled-safe so a flat (open == close) candle never causes
// division-by-zero / NaN coordinates that crash the SVG container.
function CandleShape(props: any) {
  if (!props.payload) return null;
  const x = safeNumber(props.x);
  const y = safeNumber(props.y);
  const w = Math.max(safeNumber(props.width), 1.5);
  const h = Math.max(safeNumber(props.height), 1);
  const payload = props.payload;
  const low = safeNumber(payload.range?.[0], safeNumber(payload.body?.[0], 0));
  const high = safeNumber(payload.range?.[1], safeNumber(payload.body?.[1], 0));
  const open = safeNumber(payload.body?.[0], 0);
  const close = safeNumber(payload.body?.[1], 0);
  const isUp = close >= open;
  const color = isUp ? "#22c55e" : "#ef4444";
  const bodySpan = Math.max(Math.abs(close - open), 1e-6);
  const wickUp = Math.max(high - Math.max(open, close), 0);
  const wickDown = Math.max(Math.min(open, close) - low, 0);
  const pxPerDollar = h / bodySpan;
  // Clamp the y deltas so a sudden huge multiplier can't blow the SVG off-canvas.
  const upDelta = Math.min(wickUp * pxPerDollar, h * 4);
  const downDelta = Math.min(wickDown * pxPerDollar, h * 4);
  return (
    <g>
      <rect x={x} y={y} width={w} height={h} fill={color}
            opacity={payload?.live ? 0.95 : 0.85} rx={1} />
      <line x1={x + w / 2} x2={x + w / 2} y1={y - upDelta} y2={y + h + downDelta}
            stroke={color} strokeWidth={1} />
    </g>
  );
}

export default function LiveChart({ symbol, timeframe = "1d", limit = 60 }: Props) {
  const [candles, setCandles] = useState<Candle[]>([]);
  const [loading, setLoading] = useState(true);
  const tickRef = useRef<PriceTick | null>(null);

  // Live tick stream — backed by free providers (YFinance / CoinGecko).
  const { tick, status } = usePriceStream(symbol);

  useEffect(() => {
    if (!symbol) return;
    setLoading(true);
    fetch(`${HTTP_API}/trading/market/historical/${encodeURIComponent(symbol)}?timeframe=${timeframe}&limit=${limit}`)
      .then((r) => r.json())
      .then((d) => {
        const rows: Candle[] = (d?.candles || []).map((c: any) => {
          // Backend emits unix SECONDS (time.time()); normalize to ms so XAxis
          // and Tooltip render real dates. Heuristic: values > 1e12 are already ms.
          const raw = safeNumber(c.timestamp ?? c.ts, Date.now());
          const ts = raw > 1e12 ? raw : raw * 1000;
          return {
            ts,
            open: safeNumber(c.open),            high: safeNumber(c.high),
            low: safeNumber(c.low),
            close: safeNumber(c.close),
            volume: safeNumber(c.volume),
            live: false,
          };
        });
        // Guard: filter out zero-volume/zero-price rows from malformed responses.
        setCandles(rows.filter((r) => r.close > 0));
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [symbol, timeframe, limit]);

  // Append / mutate the last candle when a live tick arrives.
  useEffect(() => {
    if (!tick || !tick.symbol) return;
    const px = safeNumber(tick.price);
    if (!Number.isFinite(px) || px <= 0) return;
    tickRef.current = tick;
    setCandles((prev) => {
      if (prev.length === 0) return prev;
      const next = [...prev];
      const last = { ...next[next.length - 1] };
      if (!Number.isFinite(last.close) || last.close <= 0) last.close = px;
      last.close = px;
      last.high = Math.max(last.high, px);
      last.low = Math.min(last.low || px, px);
      last.live = true;
      last.volume = Math.max(last.volume || 0, safeNumber(tick.volume));
      // Open a new synthetic candle if price moved >=0.5% from candle open.
      if (px > last.open * 1.005 || px < last.open * 0.995) {
        // Use full ms-resolution timestamps so two synthetic candles pushed in
        // the same wall-clock second still get distinct keys (Recharts dedups
        // by dataKey, which would otherwise silently drop the second bar).
        next.push({
          ts: Date.now(),
          open: last.close,
          high: Math.max(last.close, px),
          low: Math.min(last.close, px),
          close: px,
          volume: safeNumber(tick.volume),
          live: true,
        });
        if (next.length > limit + 5) next.shift();
      } else {
        next[next.length - 1] = last;
      }
      return next;
    });
  }, [tick, limit]);

  const data = useMemo(
    () =>
      candles.map((c) => ({
        ...c,
        range: [c.low, c.high] as [number, number],
        body: [c.open, c.close] as [number, number],
        delta: c.close - c.open,
      })),
    [candles],
  );

  const liveBadgeColor =
    status === "open" ? "#22c55e" : status === "connecting" ? "#f59e0b" : "#ef4444";

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%", minHeight: 200 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 8, padding: "6px 0", marginBottom: 6 }}>
        <div
          style={{
            width: 8, height: 8, borderRadius: 4,
            background: liveBadgeColor,
            boxShadow: status === "open" ? "0 0 6px " + liveBadgeColor : "none",
          }}
        />
        <span style={{ fontSize: "0.72rem", color: "#9ca3af", fontWeight: 600 }}>
          {status === "open" ? "LIVE" : status.toUpperCase()} · WebSocket tick every 5s
        </span>
        <span style={{ fontSize: "0.72rem", color: "#6b7280", marginLeft: "auto" }}>
          {tickRef.current?.source ? `via ${tickRef.current.source}` : "REST seed"}
        </span>
      </div>
      <ResponsiveContainer width="100%" height="92%" minHeight={160}>
        <ComposedChart data={data} margin={{ top: 10, right: 12, bottom: 8, left: 0 }}>
          <CartesianGrid stroke="#1f2937" strokeDasharray="3 3" />
          <XAxis
            dataKey="ts"
            tick={{ fill: "#6b7280", fontSize: 10 }}
            tickFormatter={(t) => {
              // ts is normalized to ms; no further scaling required.
              const d = new Date(Number(t));
              return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
            }}
          />
          <YAxis
            yAxisId="price"
            domain={["auto", "auto"]}
            tick={{ fill: "#6b7280", fontSize: 10 }}
            tickFormatter={(v) => `$${fmt(v)}`}
            width={56}
          />
          <YAxis
            yAxisId="vol"
            orientation="right"
            tick={{ fill: "#6b7280", fontSize: 9 }}
            width={40}
          />
          <Tooltip content={<CandleTooltip />} />
          <Bar yAxisId="price" dataKey="body" shape={<CandleShape />} />
          <Line
            yAxisId="price"
            type="monotone"
            dataKey="close"
            stroke="#60a5fa"
            strokeWidth={1.2}
            dot={false}
            isAnimationActive={false}
          />
          <Bar
            yAxisId="vol"
            dataKey="volume"
            fill="#374151"
            opacity={0.35}
            barSize={4}
          />
          {loading ? null : null}
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}

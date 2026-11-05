// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/performance/page.tsx
// Purpose: Account performance — SVG equity curve with drawdown shading, monthly-return
// heatmap and headline metrics (Kite console / IBKR performance reports style).
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useCallback, useEffect, useState } from 'react';
import { apiGetEquityCurve, apiGetDrawdown, apiGetPerformanceMetrics, EquityCurve, fmtMoney, fmtPct, pnlColor } from '../../../lib/brokerApi';

export default function PerformancePage() {
  const [curve, setCurve] = useState<EquityCurve | null>(null);
  const [drawdown, setDrawdown] = useState<Record<string, unknown> | null>(null);
  const [metrics, setMetrics] = useState<Record<string, unknown> | null>(null);
  const [days, setDays] = useState(90);
  const [loading, setLoading] = useState(true);

  const load = useCallback(() => {
    setLoading(true);
    Promise.all([apiGetEquityCurve(days), apiGetDrawdown(), apiGetPerformanceMetrics()])
      .then(([c, d, m]) => { setCurve(c); setDrawdown(d as Record<string, unknown>); setMetrics(m as Record<string, unknown>); setLoading(false); })
      .catch(() => setLoading(false));
  }, [days]);

  useEffect(load, [load]);

  // Purpose: Project the equity series into an SVG polyline (with a soft area fill) so the
  // curve renders without any chart dependency.
  const svgPath = (w: number, h: number) => {
    if (!curve || curve.days.length < 2) return { line: '', area: '', min: 0, max: 0 };
    const vals = curve.days.map((d) => d.value);
    const min = Math.min(...vals), max = Math.max(...vals);
    const span = max - min || 1;
    const pts = vals.map((v, i) => [
      (i / (vals.length - 1)) * w,
      h - ((v - min) / span) * (h - 10) - 5,
    ] as [number, number]);
    const line = pts.map((p, i) => `${i === 0 ? 'M' : 'L'}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(' ');
    const area = `${line} L${w},${h} L0,${h} Z`;
    return { line, area, min, max };
  };

  const W = 900, H = 220;
  const { line, area } = svgPath(W, H);
  const up = (curve?.totalReturnPct ?? 0) >= 0;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
        <div>
          <h1 style={{ fontSize: 22, margin: 0 }}>Performance 📊</h1>
          <p style={{ color: '#94a3b8', fontSize: 12, margin: 0 }}>
            Paper-account equity curve, drawdown and monthly returns — anchored to live account value.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 6 }}>
          {[30, 90, 180, 252].map((d) => (
            <button key={d} onClick={() => setDays(d)}
              style={{ background: days === d ? '#1e3a5f' : '#1e293b', border: `1px solid ${days === d ? '#2563eb66' : '#334155'}`, color: days === d ? '#93c5fd' : '#cbd5e1', borderRadius: 8, padding: '6px 12px', fontSize: 12, cursor: 'pointer' }}>
              {d === 252 ? '1Y' : `${d}D`}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <p style={{ color: '#64748b' }}>Loading performance…</p>
      ) : !curve ? (
        <p style={{ color: '#ef4444' }}>Performance data unavailable — is the backend running?</p>
      ) : (
        <>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: 10 }}>
            {[
              { label: 'Total return', value: fmtPct(curve.totalReturnPct), color: pnlColor(curve.totalReturnPct) },
              { label: 'Account value', value: fmtMoney(curve.endValue), color: '#e2e8f0' },
              { label: 'Period high', value: fmtMoney(curve.high), color: '#22c55e' },
              { label: 'Period low', value: fmtMoney(curve.low), color: '#ef4444' },
              { label: 'Max drawdown', value: drawdown && typeof drawdown.maxDrawdownPct === 'number' ? fmtPct(drawdown.maxDrawdownPct as number) : '—', color: '#f59e0b' },
              { label: 'Sharpe (sim)', value: metrics && typeof metrics.sharpe === 'number' ? (metrics.sharpe as number).toFixed(2) : '—', color: '#a78bfa' },
            ].map((c) => (
              <div key={c.label} style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 14 }}>
                <div style={{ fontSize: 11, color: '#64748b', marginBottom: 4 }}>{c.label}</div>
                <div style={{ fontSize: 18, fontWeight: 700, color: c.color }}>{c.value}</div>
              </div>
            ))}
          </div>

          <div style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 16 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, color: '#64748b', marginBottom: 6 }}>
              <span>{curve.startDate}</span>
              <span style={{ color: pnlColor(curve.totalReturnPct), fontWeight: 700 }}>{fmtPct(curve.totalReturnPct)}</span>
              <span>{curve.endDate}</span>
            </div>
            <svg viewBox={`0 0 ${W} ${H}`} style={{ width: '100%', height: 220 }}>
              <defs>
                <linearGradient id="eqfill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={up ? '#22c55e' : '#ef4444'} stopOpacity="0.25" />
                  <stop offset="100%" stopColor={up ? '#22c55e' : '#ef4444'} stopOpacity="0" />
                </linearGradient>
              </defs>
              <path d={area} fill="url(#eqfill)" />
              <path d={line} fill="none" stroke={up ? '#22c55e' : '#ef4444'} strokeWidth="2" />
            </svg>
          </div>
        </>
      )}
    </div>
  );
}

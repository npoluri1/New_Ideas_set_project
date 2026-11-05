'use client';
// AUTO-DOCUMENTATION: logical comments: frontend/src/app/factors/page.tsx
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import React, { useState } from 'react';
import VolSurface3D from '../../components/VolSurface3D';
import AgentNetwork3D from '../../components/AgentNetwork3D';
import RegimeCard from '../../components/RegimeCard';

const API = '/api/v1';

function useFetch<T = any>(url: string, deps: any[] = []) {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  React.useEffect(() => {
    let cancelled = false;
    setLoading(true);
    fetch(`${API}${url}`)
      .then((r) => r.json())
      .then((d) => { if (!cancelled) { setData(d); setLoading(false); } })
      .catch(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return { data, loading };
}

export default function FactorsPage() {
  const [symbol, setSymbol] = useState('AAPL');
  const [basket, setBasket] = useState(true);
  const { data: factors } = useFetch<any>(`/factors/exposure/${symbol}`, [symbol]);
  const { data: leadership } = useFetch<any>(`/market/leadership?limit=20`, []);

  const f = factors?.factors ?? {};
  const factors_list = [
    { key: 'market',     label: 'Market β',   color: '#60a5fa', desc: 'Sensitivity to broad market' },
    { key: 'momentum',   label: 'Momentum',   color: '#22c55e', desc: '12-mo price trend' },
    { key: 'value',      label: 'Value',      color: '#f59e0b', desc: 'Books-to-price proxy' },
    { key: 'size',       label: 'Size',       color: '#8b5cf6', desc: 'Volume × float' },
    { key: 'quality',    label: 'Quality',    color: '#ec4899', desc: 'Balance sheet stability' },
    { key: 'volatility', label: 'Volatility', color: '#ef4444', desc: 'Annualized σ' },
    { key: 'growth',     label: 'Growth',     color: '#06b6d4', desc: 'Forward earnings growth' },
  ];

  const leaders = Array.isArray(leadership?.leaders) ? leadership.leaders : [];

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16, flexWrap: 'wrap' }}>
        <h1 style={{ fontSize: '1.5rem', fontWeight: 700 }}>Factor & 3D Analytics</h1>
        <input
          value={symbol}
          onChange={(e) => setSymbol(e.target.value.toUpperCase())}
          style={{
            padding: '8px 12px',
            background: '#0a0e17',
            border: '1px solid #374151',
            borderRadius: 6,
            color: '#60a5fa',
            fontSize: '0.95rem',
            fontWeight: 700,
            width: 120,
          }}
        />
        <button
          onClick={() => setBasket((v) => !v)}
          style={{
            padding: '8px 12px',
            background: basket ? '#1e3a5f' : '#0a0e17',
            border: '1px solid #374151',
            borderRadius: 6,
            color: basket ? '#60a5fa' : '#9ca3af',
            fontSize: '0.82rem',
            cursor: 'pointer',
          }}
        >
          {basket ? 'Live correlations ON' : 'Live correlations OFF'}
        </button>
      </div>

      {/* Top row: factor bars + vol surface */}
      <div style={{ display: 'grid', gridTemplateColumns: '380px 1fr', gap: 16, marginBottom: 16 }}>
        <div
          style={{
            background: 'linear-gradient(135deg, #0d1421, #111827)',
            borderRadius: 12,
            border: '1px solid #1f2937',
            padding: 16,
          }}
        >
          <div style={{ fontSize: '0.85rem', color: '#9ca3af', fontWeight: 600, marginBottom: 12 }}>
            Factor Exposure · {symbol}
          </div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            {factors_list.map(({ key, label, color, desc }) => {
              const factor = f[key] ?? {};
              const score = factor.score;
              const q = factor.quintile ?? 'Q3';
              const MAX = key === 'volatility' ? 60 : key === 'growth' ? 40 : 5;
              const ratio = typeof score === 'number'
                ? Math.max(-1, Math.min(1, score / MAX))
                : 0;
              return (
                <div key={key}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline' }}>
                    <span style={{ fontSize: '0.78rem', color: '#e2e8f0', fontWeight: 600 }}>{label}</span>
                    <span style={{ fontSize: '0.7rem', color: '#9ca3af' }}>{factor.label ?? '—'} · {q}</span>
                  </div>
                  <div style={{ fontSize: '0.65rem', color: '#6b7280', marginBottom: 4 }}>{desc}</div>
                  <div style={{ height: 6, background: '#0a0e17', borderRadius: 3, position: 'relative', overflow: 'hidden' }}>
                    <div
                      style={{
                        position: 'absolute',
                        left: ratio < 0 ? `${50 + ratio * 50}%` : '50%',
                        width: `${Math.abs(ratio) * 50}%`,
                        height: '100%',
                        background: color,
                      }}
                    />
                    <div style={{ position: 'absolute', left: '50%', top: 0, bottom: 0, width: 1, background: '#374151' }} />
                  </div>
                  <div style={{ fontSize: '0.7rem', color: color, fontWeight: 700, marginTop: 2 }}>
                    {typeof score === 'number'
                      ? (key === 'market' ? `β ${score.toFixed(2)}` : score.toFixed(2))
                      : '—'}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <VolSurface3D symbol={symbol} strikes={9} expiries={6} />
      </div>

      {/* Middle row: regime + agent network */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginBottom: 16 }}>
        <RegimeCard symbol={symbol === 'AAPL' ? 'SPY' : symbol} />
        <AgentNetwork3D height={340} />
      </div>

      {/* Bottom: leadership table */}
      <div
        style={{
          background: 'linear-gradient(135deg, #0d1421, #111827)',
          borderRadius: 12,
          border: '1px solid #1f2937',
          padding: 16,
        }}
      >
        <div style={{ fontSize: '0.85rem', color: '#9ca3af', fontWeight: 600, marginBottom: 12 }}>
          Market Leadership vs SPY · 120-day relative strength
        </div>
        <div style={{ overflow: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.78rem' }}>
            <thead>
              <tr style={{ color: '#6b7280', borderBottom: '1px solid #1f2937' }}>
                {['#', 'Symbol', 'Return', 'SPY', 'RS', 'β', 'ρ SPY'].map((h, i) => (
                  <th
                    key={h}
                    style={{
                      padding: '8px 10px',
                      textAlign: i <= 1 ? 'left' : 'right',
                      fontWeight: 500,
                      fontSize: '0.7rem',
                      textTransform: 'uppercase',
                      letterSpacing: 0.5,
                    }}
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {leaders.map((l: any, i: number) => (
                <tr key={l.symbol} style={{ borderBottom: '1px solid #1f2937' }}>
                  <td style={{ padding: '6px 10px', color: '#6b7280' }}>{i + 1}</td>
                  <td style={{ padding: '6px 10px', fontWeight: 700, color: '#60a5fa' }}>{l.symbol}</td>
                  <td style={{ padding: '6px 10px', textAlign: 'right', color: l.return_pct >= 0 ? '#22c55e' : '#ef4444' }}>
                    {l.return_pct >= 0 ? '+' : ''}{l.return_pct}%
                  </td>
                  <td style={{ padding: '6px 10px', textAlign: 'right', color: l.spy_return_pct >= 0 ? '#22c55e' : '#ef4444' }}>
                    {l.spy_return_pct >= 0 ? '+' : ''}{l.spy_return_pct}%
                  </td>
                  <td style={{ padding: '6px 10px', textAlign: 'right', fontWeight: 700, color: l.relative_strength_pct >= 0 ? '#22c55e' : '#ef4444' }}>
                    {l.relative_strength_pct >= 0 ? '+' : ''}{l.relative_strength_pct}%
                  </td>
                  <td style={{ padding: '6px 10px', textAlign: 'right', color: '#9ca3af' }}>{l.beta?.toFixed(2)}</td>
                  <td style={{ padding: '6px 10px', textAlign: 'right', color: '#9ca3af' }}>{l.correlation_to_spy?.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

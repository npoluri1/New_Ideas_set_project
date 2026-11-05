// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/portfolio/page.tsx
// Purpose: Portfolio analytics — holdings with P&L, allocations by asset class/region and
// rebalancing suggestions (moomoo / IBKR portfolio-analytics style).
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useCallback, useEffect, useState } from 'react';
import { apiGetAnalytics, PortfolioAnalytics, fmtMoney, fmtPct, pnlColor } from '../../../lib/brokerApi';

export default function PortfolioPage() {
  const [data, setData] = useState<PortfolioAnalytics | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(() => {
    apiGetAnalytics().then((d) => { setData(d); setLoading(false); }).catch(() => setLoading(false));
  }, []);

  useEffect(() => { load(); }, [load]);

  const allocTotal = data ? Object.values(data.allocations).reduce((a, b) => a + b, 0) : 0;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between' }}>
        <div>
          <h1 style={{ fontSize: 24, margin: '0 0 6px' }}>Portfolio Analytics</h1>
          <p style={{ color: '#94a3b8', fontSize: 13, margin: 0 }}>Allocation, performance and rebalancing on the paper account.</p>
        </div>
        <button onClick={load} style={{ background: '#1e293b', border: '1px solid #334155', color: '#cbd5e1', borderRadius: 10, padding: '8px 14px', fontSize: 13, cursor: 'pointer' }}>↻</button>
      </div>

      {loading || !data ? <p style={{ color: '#64748b' }}>Loading…</p> : (
        <>
          <section style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(160px, 1fr))', gap: 12 }}>
            {[
              { label: 'Total value', v: fmtMoney(data.totalValue), c: '#e2e8f0' },
              { label: 'Cash', v: fmtMoney(data.cashUsd), c: '#38bdf8' },
              { label: 'Holdings', v: fmtMoney(data.holdingsValue), c: '#a78bfa' },
              { label: 'Total return', v: fmtPct(data.performance.totalReturn), c: pnlColor(data.performance.totalReturn) },
            ].map((k, i) => (
              <div key={i} style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: '16px 18px' }}>
                <div style={{ fontSize: 11, color: '#64748b', marginBottom: 6, textTransform: 'uppercase' }}>{k.label}</div>
                <div style={{ fontSize: 20, fontWeight: 800, color: k.c }}>{k.v}</div>
              </div>
            ))}
          </section>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: 14 }}>
            <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 18 }}>
              <h3 style={{ margin: '0 0 10px', fontSize: 15 }}>Allocation</h3>
              {Object.entries(data.allocations).map(([cls, usd]) => (
                <div key={cls}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, color: '#94a3b8', marginBottom: 3 }}>
                    <span style={{ textTransform: 'capitalize' }}>{cls}</span>
                    <span>{fmtMoney(usd)} · {allocTotal ? ((usd / allocTotal) * 100).toFixed(1) : 0}%</span>
                  </div>
                  <div style={{ background: '#0f172a', borderRadius: 6, height: 6, marginBottom: 8 }}>
                    <div style={{ width: `${allocTotal ? (usd / allocTotal) * 100 : 0}%`, background: '#38bdf8', height: 6, borderRadius: 6 }} />
                  </div>
                </div>
              ))}

              <h3 style={{ margin: '16px 0 10px', fontSize: 15 }}>Region exposure</h3>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                {Object.entries(data.region).map(([r, usd]) => (
                  <span key={r} style={{ background: '#0a0e17', border: '1px solid #1f2937', borderRadius: 999, padding: '4px 10px', fontSize: 11 }}>
                    {r.toUpperCase()} {((usd / (data.holdingsValue || 1)) * 100).toFixed(0)}%
                  </span>
                ))}
              </div>
            </section>

            <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 18 }}>
              <h3 style={{ margin: '0 0 10px', fontSize: 15 }}>Rebalancing suggestions</h3>
              {data.rebalance.length === 0 ? (
                <p style={{ color: '#94a3b8', fontSize: 13 }}>Portfolio is within targets.</p>
              ) : (
                data.rebalance.map((r) => (
                  <div key={r.assetClass} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '8px 0', borderBottom: '1px solid #1f2937', fontSize: 12 }}>
                    <div>
                      <b style={{ textTransform: 'capitalize' }}>{r.assetClass}</b>
                      <div style={{ color: '#64748b', fontSize: 11 }}>{r.action} · {fmtMoney(r.amountUsd)}</div>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ color: '#94a3b8' }}>{(r.current * 100).toFixed(0)}% → target {(r.target * 100).toFixed(0)}%</div>
                      <div style={{ color: r.drift < 0 ? '#22c55e' : '#ef4444' }}>{r.drift >= 0 ? '+' : ''}{(r.drift * 100).toFixed(1)}% drift</div>
                    </div>
                  </div>
                ))
              )}
            </section>
          </div>

          {data.holdings.length > 0 && (
            <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 16 }}>
              <h3 style={{ margin: '0 0 10px', fontSize: 14 }}>Holdings</h3>
              <div style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12.5 }}>
                  <thead><tr style={{ color: '#64748b', textAlign: 'left' }}>
                    {['Symbol', 'Qty', 'Avg cost', 'Last', 'Market value', 'P&L', 'P&L %'].map((h) => (<th key={h} style={{ padding: '6px 10px', borderBottom: '1px solid #1f2937' }}>{h}</th>))}
                  </tr></thead>
                  <tbody>
                    {data.holdings.map((h) => (
                      <tr key={h.symbol} style={{ borderBottom: '1px solid #0f172a' }}>
                        <td style={{ padding: '6px 10px' }}><b>{h.symbol}</b></td>
                        <td style={{ padding: '6px 10px' }}>{h.qty}</td>
                        <td style={{ padding: '6px 10px' }}>{h.avgCost.toLocaleString()}</td>
                        <td style={{ padding: '6px 10px' }}>{h.last.toLocaleString()}</td>
                        <td style={{ padding: '6px 10px' }}>{fmtMoney(h.marketValue)}</td>
                        <td style={{ padding: '6px 10px', color: pnlColor(h.pnl), fontWeight: 600 }}>{fmtMoney(h.pnl)}</td>
                        <td style={{ padding: '6px 10px', color: pnlColor(h.pnlPct) }}>{fmtPct(h.pnlPct)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}
        </>
      )}
    </div>
  );
}
// AUTO-DOCUMENTATION: logical comments: frontend/src/app/tradeworld/portfolio/page.tsx
// Purpose: Paper portfolio view — cash/equity/unrealized P&L summary cards and
// a holdings table marked to live demo quotes.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useCallback, useEffect, useState } from 'react';
import { useDict } from '../../../components/tradeworld/locale';
import { apiGetPortfolio, fmtMoney, fmtPct, pnlColor, Portfolio } from '../../../lib/tradeworldApi';

export default function PortfolioPage() {
  const { dict } = useDict();
  const [data, setData] = useState<Portfolio | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(() => {
    apiGetPortfolio().then((p) => { setData(p); setLoading(false); }).catch(() => setLoading(false));
  }, []);

  useEffect(() => { load(); }, [load]);

  const cards = data
    ? [
        { label: dict.portfolio.cash, value: fmtMoney(data.cashUsd), color: '#e2e8f0' },
        { label: dict.portfolio.equity, value: fmtMoney(data.equityUsd), color: '#38bdf8' },
        { label: dict.portfolio.pnl, value: fmtMoney(data.unrealizedUsd), color: pnlColor(data.unrealizedUsd) },
        { label: dict.portfolio.total, value: fmtMoney(data.totalUsd), color: '#a78bfa' },
      ]
    : [];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between', gap: 10 }}>
        <div>
          <h1 style={{ fontSize: 24, margin: '0 0 6px' }}>{dict.portfolio.title}</h1>
          <p style={{ color: '#94a3b8', fontSize: 13, margin: 0 }}>{dict.portfolio.sub}</p>
        </div>
        <button onClick={load} style={{ background: '#1e293b', border: '1px solid #334155', color: '#cbd5e1', borderRadius: 10, padding: '8px 14px', fontSize: 13, cursor: 'pointer' }}>
          ↻ {dict.portfolio.refresh}
        </button>
      </div>

      {loading || !data ? (
        <p style={{ color: '#64748b' }}>Loading…</p>
      ) : (
        <>
          <section style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 12 }}>
            {cards.map((c, i) => (
              <div key={i} style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: '18px 20px' }}>
                <div style={{ fontSize: 12, color: '#64748b', marginBottom: 6 }}>{c.label}</div>
                <div style={{ fontSize: 24, fontWeight: 800, color: c.color }}>{c.value}</div>
              </div>
            ))}
          </section>

          {data.positions.length === 0 ? (
            <p style={{ color: '#64748b' }}>{dict.portfolio.empty}</p>
          ) : (
            <div style={{ overflowX: 'auto', borderRadius: 12, border: '1px solid #1f2937' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
                <thead>
                  <tr style={{ background: '#111827', color: '#64748b', textAlign: 'left' }}>
                    {['Symbol', dict.portfolio.holdings, dict.trade.price, 'Currency', 'Market value', 'Cost', 'P&L', 'P&L %'].map((h, i) => (
                      <th key={i} style={{ padding: '10px 14px', borderBottom: '1px solid #1f2937', whiteSpace: 'nowrap' }}>{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.positions.map((p) => (
                    <tr key={p.symbol} style={{ borderBottom: '1px solid #111827' }}>
                      <td style={{ padding: '8px 14px' }}><b>{p.symbol}</b><div style={{ color: '#64748b', fontSize: 11 }}>{p.name}</div></td>
                      <td style={{ padding: '8px 14px' }}>{p.qty}</td>
                      <td style={{ padding: '8px 14px' }}>{p.price.toLocaleString()}</td>
                      <td style={{ padding: '8px 14px', color: '#94a3b8' }}>{p.currency}</td>
                      <td style={{ padding: '8px 14px' }}>{fmtMoney(p.marketValueUsd)}</td>
                      <td style={{ padding: '8px 14px', color: '#94a3b8' }}>{fmtMoney(p.costUsd)}</td>
                      <td style={{ padding: '8px 14px', color: pnlColor(p.pnlUsd), fontWeight: 600 }}>{fmtMoney(p.pnlUsd)}</td>
                      <td style={{ padding: '8px 14px', color: pnlColor(p.pnlPct) }}>{fmtPct(p.pnlPct)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </div>
  );
}
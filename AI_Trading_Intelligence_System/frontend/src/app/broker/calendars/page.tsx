// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/calendars/page.tsx
// Purpose: Corporate-action calendars — dividends, earnings and IPOs across the global
// universe (moomoo / Kite calendar feed).
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useCallback, useEffect, useState } from 'react';
import { apiGetDividends, apiGetEarnings, apiGetIpos, CalendarRow } from '../../../lib/brokerApi';

type Tab = 'dividends' | 'earnings' | 'ipos';

export default function CalendarsPage() {
  const [tab, setTab] = useState<Tab>('dividends');
  const [rows, setRows] = useState<CalendarRow[]>([]);
  const [loading, setLoading] = useState(true);

  const load = useCallback((t: Tab) => {
    setLoading(true);
    const p = t === 'dividends' ? apiGetDividends() : t === 'earnings' ? apiGetEarnings() : apiGetIpos();
    p.then((r) => { setRows(r.calendar); setLoading(false); }).catch(() => setLoading(false));
  }, []);

  useEffect(() => { load(tab); }, [tab, load]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div>
        <h1 style={{ fontSize: 24, margin: '0 0 6px' }}>Market Calendars</h1>
        <p style={{ color: '#94a3b8', fontSize: 13, margin: 0 }}>Dividends, earnings and IPOs across the global universe.</p>
      </div>

      <div style={{ display: 'flex', gap: 8 }}>
        {(['dividends', 'earnings', 'ipos'] as Tab[]).map((t) => (
          <button key={t} onClick={() => setTab(t)}
            style={{ background: tab === t ? '#2563eb' : '#1e293b', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 999, padding: '7px 16px', fontSize: 13, cursor: 'pointer', fontWeight: 600 }}>
            {t[0].toUpperCase() + t.slice(1)}
          </button>
        ))}
      </div>

      {loading ? <p style={{ color: '#64748b' }}>Loading…</p> : (
        <div style={{ overflowX: 'auto', borderRadius: 12, border: '1px solid #1f2937', background: '#111827' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
            <thead>
              <tr style={{ background: '#0f172a', color: '#64748b', textAlign: 'left' }}>
                {tab === 'dividends' && ['Symbol', 'Exchange', 'Amount', 'Yield %', 'Ex-date', 'Record', 'Pay date'].map((h) => <th key={h} style={{ padding: '8px 12px', borderBottom: '1px solid #1f2937' }}>{h}</th>)}
                {tab === 'earnings' && ['Symbol', 'Exchange', 'Date', 'Consensus EPS', 'Revenue growth %'].map((h) => <th key={h} style={{ padding: '8px 12px', borderBottom: '1px solid #1f2937' }}>{h}</th>)}
                {tab === 'ipos' && ['Company', 'Exchange', 'Price range', 'Lot', 'Open — Close', 'Listing', 'Subs (×)'].map((h) => <th key={h} style={{ padding: '8px 12px', borderBottom: '1px solid #1f2937' }}>{h}</th>)}
              </tr>
            </thead>
            <tbody>
              {rows.map((r, i) => (
                <tr key={i} style={{ borderBottom: '1px solid #0f172a' }}>
                  {tab === 'dividends' && <>
                    <Td><b>{r.symbol}</b><div style={{ color: '#64748b', fontSize: 11 }}>{r.name}</div></Td>
                    <Td>{r.exchange}</Td>
                    <Td>{r.amount} {r.currency}</Td>
                    <Td>{r.yieldPct}%</Td>
                    <Td>{r.exDate}</Td>
                    <Td>{r.recordDate}</Td>
                    <Td>{r.payDate}</Td>
                  </>}
                  {tab === 'earnings' && <>
                    <Td><b>{r.symbol}</b><div style={{ color: '#64748b', fontSize: 11 }}>{r.name}</div></Td>
                    <Td>{r.exchange}</Td>
                    <Td>{r.date}</Td>
                    <Td>{r.consensusEps}</Td>
                    <Td>{r.revenueGrowth}%</Td>
                  </>}
                  {tab === 'ipos' && <>
                    <Td><b>{r.symbol}</b><div style={{ color: '#64748b', fontSize: 11 }}>{r.name}</div></Td>
                    <Td>{r.exchange}</Td>
                    <Td>{r.range} {r.currency}</Td>
                    <Td>{r.lot}</Td>
                    <Td>{r.openDate} → {r.closeDate}</Td>
                    <Td>{r.listingDate}</Td>
                    <Td>{r.subscribers}×</Td>
                  </>}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function Td({ children }: { children: React.ReactNode }) {
  return <td style={{ padding: '8px 12px', whiteSpace: 'nowrap' }}>{children}</td>;
}
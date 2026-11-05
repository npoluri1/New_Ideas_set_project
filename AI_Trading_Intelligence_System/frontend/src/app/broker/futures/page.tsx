// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/futures/page.tsx
// Purpose: Futures & Options (F&O) board — NSE index futures & CME/US commodity futures
// with lot sizes, contract months and open interest, ibkr/Kite style.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useCallback, useEffect, useState } from 'react';
import { apiGetFutures, FutureContract } from '../../../lib/brokerApi';
import { fmtPrice, fmtPct, pnlColor } from '../../../lib/brokerApi_futures';

export default function FuturesPage() {
  const [fut, setFut] = useState<FutureContract[]>([]);
  const [loading, setLoading] = useState(true);

  const load = useCallback(() => {
    apiGetFutures().then((r) => { setFut(r.futures); setLoading(false); }).catch(() => setLoading(false));
  }, []);

  useEffect(() => { load(); }, [load]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div>
        <h1 style={{ fontSize: 24, margin: '0 0 6px' }}>Futures & Options (F&O)</h1>
        <p style={{ color: '#94a3b8', fontSize: 13, margin: 0 }}>
          Index, equity and commodity futures across NSE (IN) and CME (US) with lot sizes and contract months.
        </p>
      </div>

      {loading ? (
        <p style={{ color: '#64748b' }}>Loading…</p>
      ) : (
        <div style={{ overflowX: 'auto', borderRadius: 12, border: '1px solid #1f2937' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
            <thead>
              <tr style={{ background: '#111827', color: '#64748b', textAlign: 'left' }}>
                {['Contract', 'Root', 'Exchange', 'Expiry', 'Lot', 'Tick', 'Last', 'Chg %', 'OI'].map((h) => (
                  <th key={h} style={{ padding: '10px 14px', borderBottom: '1px solid #1f2937', whiteSpace: 'nowrap' }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {fut.map((f, i) => (
                <tr key={i} style={{ borderBottom: '1px solid #0f172a' }}>
                  <td style={{ padding: '8px 14px' }}><b>{f.code}</b></td>
                  <td style={{ padding: '8px 14px', color: '#94a3b8' }}>{f.root}</td>
                  <td style={{ padding: '8px 14px', color: '#94a3b8' }}>{f.exchange}</td>
                  <td style={{ padding: '8px 14px' }}>{f.expiry}</td>
                  <td style={{ padding: '8px 14px' }}>{f.lot}</td>
                  <td style={{ padding: '8px 14px' }}>{f.tick}</td>
                  <td style={{ padding: '8px 14px', fontWeight: 600 }}>{fmtPrice(f.last, f.currency)}</td>
                  <td style={{ padding: '8px 14px', color: pnlColor(f.changePct), fontWeight: 600 }}>{fmtPct(f.changePct)}</td>
                  <td style={{ padding: '8px 14px', color: '#94a3b8' }}>{(f.oi / 1000).toFixed(1)}k</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 16, fontSize: 13, color: '#94a3b8' }}>
        <b style={{ color: '#e2e8f0' }}>Instruments:</b> NIFTY & BANKNIFTY trade on the NSE F&O segment (lot 75/40 with margin at ~12% of notional);
        ES/NQ are CME E-mini contracts (lot 50/20); CL and GC are NYMEX/COMEX commodity futures.
      </section>
    </div>
  );
}
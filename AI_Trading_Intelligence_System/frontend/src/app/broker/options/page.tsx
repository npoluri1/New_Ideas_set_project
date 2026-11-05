// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/options/page.tsx
// Purpose: Option chain with Greeks (delta/gamma/theta/vega + IV) for any stock index
// symbol — moomoo / Kite / IBKR option-chain style.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useCallback, useEffect, useState } from 'react';
import { apiGetChain, Chain, fmtMoney, fmtNum } from '../../../lib/brokerApi';

const SYMBOLS = ['AAPL', 'NVDA', 'TSLA', 'RELIANCE', 'TCS', 'HDFCBANK', 'INFY'];

export default function OptionsPage() {
  const [symbol, setSymbol] = useState('AAPL');
  const [chain, setChain] = useState<Chain | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback((s: string) => {
    setLoading(true);
    apiGetChain(s).then((c) => { setChain(c); setLoading(false); }).catch(() => setLoading(false));
  }, []);

  useEffect(() => { load(symbol); }, [symbol, load]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div>
        <h1 style={{ fontSize: 24, margin: '0 0 6px' }}>Options Chain</h1>
        <p style={{ color: '#94a3b8', fontSize: 13, margin: 0 }}>Strikes with implied volatility and the Greek surface.</p>
      </div>

      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        {SYMBOLS.map((s) => (
          <button key={s} onClick={() => setSymbol(s)}
            style={{ background: symbol === s ? '#2563eb' : '#1e293b', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 999, padding: '6px 14px', fontSize: 13, cursor: 'pointer' }}>
            {s}
          </button>
        ))}
      </div>

      {chain && (
        <div style={{ marginBottom: 4, fontSize: 13, color: '#94a3b8' }}>
          <b style={{ color: '#e2e8f0' }}>{chain.name}</b> · Underlying{' '}
          <b style={{ color: '#38bdf8' }}>{fmtMoney(chain.underlying)}</b> · Expiry {chain.expiries[0]}
        </div>
      )}

      {loading ? (
        <p style={{ color: '#64748b' }}>Loading…</p>
      ) : chain ? (
        <div style={{ overflowX: 'auto', borderRadius: 12, border: '1px solid #1f2937' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12 }}>
            <thead>
              <tr style={{ background: '#111827', color: '#64748b' }}>
                <th colSpan={7} style={{ padding: '8px 12px', borderBottom: '1px solid #1f2937', textAlign: 'left', color: '#22c55e' }}>CALLS</th>
                <th colSpan={2} style={{ padding: '8px 12px', borderBottom: '1px solid #1f2937', color: '#94a3b8' }}></th>
                <th colSpan={7} style={{ padding: '8px 12px', borderBottom: '1px solid #1f2937', textAlign: 'right', color: '#ef4444' }}>PUTS</th>
              </tr>
              <tr style={{ background: '#0f172a', color: '#64748b' }}>
                {['Bid', 'Ask', 'IV %', 'Δ', 'Γ', 'Θ', 'Vega', 'OI', 'Volume', 'Strike', 'IV %', 'Δ', 'Γ', 'Θ', 'Vega', 'Bid', 'Ask'].map((h) => (
                  <th key={h} style={{ padding: '6px 8px', borderBottom: '1px solid #1f2937', whiteSpace: 'nowrap', textAlign: h === 'Strike' ? 'center' : 'right' }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {chain.contracts.map((r, i) => (
                <tr key={i} style={{ borderBottom: '1px solid #0f172a', background: r.moneyness === 'ATM' ? '#1e3a5f22' : undefined }}>
                  <Td v={fmtMoney(r.call.bid)} />
                  <Td v={fmtMoney(r.call.ask)} />
                  <Td v={`${r.call.iv}`} c="#f59e0b" />
                  <Td v={fmtNum(r.call.delta, 2)} c={r.call.delta > 0.5 ? '#22c55e' : '#a7f3d0'} />
                  <Td v={fmtNum(r.call.gamma, 4)} c="#94a3b8" />
                  <Td v={fmtNum(r.call.theta, 3)} c={r.call.theta > 0 ? '#22c55e' : '#ef4444'} />
                  <Td v={fmtNum(r.call.vega, 3)} c="#94a3b8" />
                  <Td v={(r.call.oi / 1000).toFixed(1) + 'k'} c="#94a3b8" />
                  <Td v={r.call.volume.toLocaleString()} c="#64748b" />
                  <td style={{ padding: '6px 8px', textAlign: 'center', fontWeight: 700, color: '#facc15', background: '#0f172a' }}>{r.strike}</td>
                  <Td v={`${r.put.iv}`} c="#f59e0b" />
                  <Td v={fmtNum(r.put.delta, 2)} c={r.put.delta < -0.5 ? '#ef4444' : '#fecaca'} />
                  <Td v={fmtNum(r.put.gamma, 4)} c="#94a3b8" />
                  <Td v={fmtNum(r.put.theta, 3)} c={r.put.theta > 0 ? '#22c55e' : '#ef4444'} />
                  <Td v={fmtNum(r.put.vega, 3)} c="#94a3b8" />
                  <Td v={fmtMoney(r.put.bid)} />
                  <Td v={fmtMoney(r.put.ask)} />
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  );
}

function Td({ v, c }: { v: string; c?: string }) {
  return <td style={{ padding: '6px 8px', textAlign: 'right', color: c ?? 'inherit', whiteSpace: 'nowrap' }}>{v}</td>;
}
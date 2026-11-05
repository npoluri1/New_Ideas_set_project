// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/markets/page.tsx
// Purpose: Global markets surface — run prebuilt/custom screeners, view quotes and a
// Level-2 depth ladder per symbol (moomoo / Kite market screens).
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useCallback, useEffect, useState } from 'react';
import {
  apiGetScreens, apiRunScreen, apiGetDepth,
  Screen, ScreenRow, Depth, fmtMoney, fmtPct, pnlColor,
} from '../../../lib/brokerApi';

export default function MarketsPage() {
  const [screens, setScreens] = useState<Screen[]>([]);
  const [rows, setRows] = useState<ScreenRow[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [depth, setDepth] = useState<Depth | null>(null);
  const [loading, setLoading] = useState(true);

  const runScreen = useCallback((id?: string) => {
    const pre = screens.find((s) => s.id === id)?.filters;
    apiRunScreen(pre ?? {})
      .then((r) => { setRows(r.rows); setLoading(false); })
      .catch(() => setLoading(false));
  }, [screens]);

  useEffect(() => {
    apiGetScreens().then(async (s) => {
      setScreens(s.screens);
      const r = await apiRunScreen({ sort: 'changePct', order: 'desc', limit: 20 });
      setRows(r.rows);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (selected) apiGetDepth(selected).then(setDepth).catch(() => setDepth(null));
  }, [selected]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div>
        <h1 style={{ fontSize: 24, margin: '0 0 6px' }}>Markets & Screener</h1>
        <p style={{ color: '#94a3b8', fontSize: 13, margin: 0 }}>Global universe, configured screens and Level-2 depth window.</p>
      </div>

      {loading ? (
        <p style={{ color: '#64748b' }}>Loading…</p>
      ) : (
        <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0,1fr) 300px', gap: 14, alignItems: 'start' }}>
          <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 16 }}>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 12 }}>
              {screens.map((s) => (
                <button key={s.id} onClick={() => runScreen(s.id)}
                  style={{ background: '#1e293b', border: '1px solid #334155', color: '#cbd5e1', borderRadius: 999, padding: '6px 12px', fontSize: 12, cursor: 'pointer' }}>
                  {s.name}
                </button>
              ))}
              <button onClick={() => runScreen()}
                style={{ background: '#1e3a5f', border: '1px solid #2563eb66', color: '#93c5fd', borderRadius: 999, padding: '6px 12px', fontSize: 12, cursor: 'pointer' }}>
                ↻ All
              </button>
            </div>
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
                <thead>
                  <tr style={{ background: '#0f172a', color: '#64748b', textAlign: 'left' }}>
                    {['Symbol', 'Last', 'Chg %', 'Sector', 'P/E', 'EPS g%', 'Div %', 'Vol', 'RSI'].map((h) => <th key={h} style={{ padding: '8px 10px', borderBottom: '1px solid #1f2937', whiteSpace: 'nowrap' }}>{h}</th>)}
                  </tr>
                </thead>
                <tbody>
                  {rows.slice(0, 25).map((r) => (
                    <tr key={r.symbol} onClick={() => setSelected(r.symbol)}
                      style={{ borderBottom: '1px solid #0f172a', cursor: 'pointer', background: selected === r.symbol ? '#1e3a5f33' : undefined }}>
                      <td style={{ padding: '6px 10px' }}>{flags[r.country] ?? ''} <b>{r.symbol}</b></td>
                      <td style={{ padding: '6px 10px' }}>{r.last.toLocaleString()}</td>
                      <td style={{ padding: '6px 10px', color: pnlColor(r.changePct), fontWeight: 600 }}>{fmtPct(r.changePct)}</td>
                      <td style={{ padding: '6px 10px', color: '#94a3b8' }}>{r.sector}</td>
                      <td style={{ padding: '6px 10px' }}>{r.pe}</td>
                      <td style={{ padding: '6px 10px' }}>{r.epsGrowth}%</td>
                      <td style={{ padding: '6px 10px' }}>{r.dividendYield}%</td>
                      <td style={{ padding: '6px 10px', color: '#94a3b8' }}>{(r.volume / 1e6).toFixed(1)}M</td>
                      <td style={{ padding: '6px 10px', color: r.rsi < 35 ? '#22c55e' : r.rsi > 70 ? '#ef4444' : '#cbd5e1' }}>{r.rsi}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 16 }}>
            <h3 style={{ margin: '0 0 10px', fontSize: 14, color: '#94a3b8' }}>Level-2 depth · {selected ?? '—'}</h3>
            {!selected ? (
              <p style={{ color: '#64748b', fontSize: 13 }}>Select a symbol to see its book.</p>
            ) : !depth ? (
              <p style={{ color: '#64748b', fontSize: 13 }}>Loading…</p>
            ) : (
              <>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, color: '#64748b', marginBottom: 6 }}>
                  <span>Bid {fmtMoney(depth.bidTotal, 0)}</span>
                  <span>Ask {fmtMoney(depth.askTotal, 0)}</span>
                </div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 2, fontSize: 12 }}>
                  {depth.levels.map((l) => (
                    <div key={l.level} style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
                      <div style={{ textAlign: 'right', color: '#22c55e', whiteSpace: 'nowrap' }}>
                        {fmtMoney(l.bid)} <span style={{ color: '#3f6212' }}>{l.bidQty.toLocaleString()}</span>
                      </div>
                      <div style={{ textAlign: 'left', color: '#ef4444', whiteSpace: 'nowrap' }}>
                        {l.askQty.toLocaleString()} <span>{fmtMoney(l.ask)}</span>
                      </div>
                    </div>
                  ))}
                </div>
                <div style={{ marginTop: 10, paddingTop: 10, borderTop: '1px solid #1f2937', fontSize: 12, color: '#94a3b8' }}>
                  Spread: <b>{fmtMoney(depth.spread, 4)}</b>
                </div>
              </>
            )}
          </section>
        </div>
      )}
    </div>
  );
}

const flags: Record<string, string> = { US: '🇺🇸', IN: '🇮🇳', SG: '🇸🇬', HK: '🇭🇰', JP: '🇯🇵', AU: '🇦🇺', GB: '🇬🇧', DE: '🇩🇪' };
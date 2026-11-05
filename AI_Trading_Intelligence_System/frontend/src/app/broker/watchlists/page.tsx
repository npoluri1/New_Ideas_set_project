// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/watchlists/page.tsx
// Purpose: Watchlists with live quote snapshots, plus create / add / remove actions —
// the moomoo / Kite watchlist home surface.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useCallback, useEffect, useState } from 'react';
import { apiGetWatchlists, apiCreateWatchlist, apiAddWatchSymbol, Watchlists, fmtPct, pnlColor } from '../../../lib/brokerApi';

export default function WatchlistsPage() {
  const [data, setData] = useState<Watchlists | null>(null);
  const [newName, setNewName] = useState('');
  const [addName, setAddName] = useState('');
  const [addSym, setAddSym] = useState('');
  const [msg, setMsg] = useState<string | null>(null);

  const load = useCallback(() => {
    apiGetWatchlists().then((r) => setData(r.watchlists)).catch(() => setData(null));
  }, []);

  useEffect(() => { load(); }, [load]);

  const create = () => {
    apiCreateWatchlist(newName.trim())
      .then(() => { setNewName(''); setMsg(null); load(); })
      .catch((e) => setMsg(e.message));
  };

  const add = () => {
    if (!addName || !addSym) return;
    apiAddWatchSymbol(addName, addSym.trim())
      .then(() => { setAddSym(''); setMsg(null); load(); })
      .catch((e) => setMsg(e.message));
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div>
        <h1 style={{ fontSize: 24, margin: '0 0 6px' }}>Watchlists</h1>
        <p style={{ color: '#94a3b8', fontSize: 13, margin: 0 }}>Track symbols across markets with live quote snapshots.</p>
      </div>

      <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
        <input placeholder="New watchlist name" value={newName} onChange={(e) => setNewName(e.target.value)}
          style={{ background: '#111827', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 8, padding: '8px 12px', fontSize: 13 }} />
        <button onClick={create} style={{ background: '#2563eb', border: 'none', color: '#fff', borderRadius: 8, padding: '8px 14px', cursor: 'pointer' }}>Create</button>
        <span style={{ marginLeft: 12, fontSize: 12, color: '#64748b' }}>Add symbol:</span>
        <select value={addName} onChange={(e) => setAddName(e.target.value)} style={{ background: '#111827', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 8, padding: '8px' }}>
          <option value="">—</option>
          {data && Object.keys(data).map((n) => <option key={n} value={n}>{n}</option>)}
        </select>
        <input placeholder="AAPL" value={addSym} onChange={(e) => setAddSym(e.target.value)}
          style={{ background: '#111827', border: '1px solid #334155', color: '#e2e8f0', borderRadius: 8, padding: '8px 12px', fontSize: 13 }} />
        <button onClick={add} style={{ background: '#1e293b', border: '1px solid #334155', color: '#cbd5e1', borderRadius: 8, padding: '8px 14px', cursor: 'pointer' }}>+</button>
      </div>
      {msg && <div style={{ fontSize: 12, color: '#ef4444' }}>{msg}</div>}

      {!data ? <p style={{ color: '#64748b' }}>Loading…</p> : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: 14 }}>
          {Object.entries(data).map(([name, wl]) => (
            <section key={name} style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 16 }}>
              <h3 style={{ margin: '0 0 10px', fontSize: 15, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                {name} <span style={{ fontSize: 11, color: '#64748b' }}>{wl.symbols.length} tickers</span>
              </h3>
              {wl.quotes.length === 0 ? (
                <p style={{ color: '#64748b', fontSize: 13 }}>Empty watchlist.</p>
              ) : (
                <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12.5 }}>
                  <thead><tr style={{ color: '#64748b', textAlign: 'left' }}>
                    {['Symbol', 'Last', 'Chg %', 'Currency'].map((h) => (<th key={h} style={{ padding: '5px 8px', borderBottom: '1px solid #1f2937' }}>{h}</th>))}
                  </tr></thead>
                  <tbody>
                    {wl.quotes.map((q) => (
                      <tr key={q.symbol} style={{ borderBottom: '1px solid #0f172a' }}>
                        <td style={{ padding: '5px 8px' }}><b>{q.symbol}</b></td>
                        <td style={{ padding: '5px 8px' }}>{q.last.toLocaleString(undefined, { maximumFractionDigits: 2 })}</td>
                        <td style={{ padding: '5px 8px', color: pnlColor(q.changePct), fontWeight: 600 }}>{fmtPct(q.changePct)}</td>
                        <td style={{ padding: '5px 8px', color: '#94a3b8' }}>{q.currency} · {q.exchange}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </section>
          ))}
        </div>
      )}
    </div>
  );
}
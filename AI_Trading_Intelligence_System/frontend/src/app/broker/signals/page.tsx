// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/signals/page.tsx
// Purpose: Live Signals — real-time BUY/SELL/HOLD suggestions fused from companies data,
// AI news sentiment, technicals, senior broker desks (personas) and the Go tick engine,
// with optional live-market context. Auto-refreshes so the board stays "live".
// Execution guide: imports/configuration load first, filter state next, then the signal
// card renderer and the page grid.
'use client';
import { useCallback, useEffect, useState } from 'react';
import {
  apiGetSignals, apiGetTickEngineStatus, TradeSignal, SignalsResponse, TickEngineStatus,
  fmtMoney, fmtPct, pnlColor,
} from '../../../lib/brokerApi';

const sideColor = (side: string) => (side === 'BUY' ? '#22c55e' : side === 'SELL' ? '#ef4444' : '#eab308');
const srcBadge = (s: string) =>
  s === 'go-tickcore' ? 'GO' : s === 'live-yahoo' ? 'LIVE' : s === 'news-ai' ? 'NEWS' :
  s === 'broker-personas' ? 'DESKS' : s === 'fundamentals' ? 'FUND' : s === 'technicals' ? 'TECH' : s.toUpperCase();

export default function SignalsPage() {
  const [data, setData] = useState<SignalsResponse | null>(null);
  const [engine, setEngine] = useState<TickEngineStatus | null>(null);
  const [filter, setFilter] = useState<'ALL' | 'BUY' | 'SELL'>('ALL');
  const [auto, setAuto] = useState(true);
  const [loading, setLoading] = useState(true);

  const load = useCallback(() => {
    apiGetSignals(18, filter === 'ALL' ? undefined : filter).then(setData).catch(() => {});
    apiGetTickEngineStatus().then(setEngine).catch(() => {});
    setLoading(false);
  }, [filter]);

  useEffect(() => { load(); }, [load]);

  // Purpose: Auto-refresh loop keeps the signal board live (10s — signals engine is ~200ms).
  useEffect(() => {
    if (!auto) return;
    const id = setInterval(load, 10000);
    return () => clearInterval(id);
  }, [auto, load]);

  const rows = (data?.signals ?? []).filter((s) => (filter === 'ALL' ? true : s.side === filter));

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
        <div>
          <h1 style={{ fontSize: 22, margin: 0 }}>Live Signals ⚡</h1>
          <p style={{ color: '#94a3b8', fontSize: 12, margin: 0 }}>
            Best BUY / SELL ideas — companies data + AI news + technicals + senior broker desks + Go tick engine.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <label style={{ fontSize: 12, color: '#94a3b8', display: 'flex', gap: 6, alignItems: 'center', cursor: 'pointer' }}>
            <input type="checkbox" checked={auto} onChange={(e) => setAuto(e.target.checked)} /> Auto 10s
          </label>
          <button onClick={load}
            style={{ background: '#1e293b', border: '1px solid #334155', color: '#cbd5e1', borderRadius: 8, padding: '8px 14px', fontSize: 12, cursor: 'pointer' }}>
            ↻ Refresh
          </button>
        </div>
      </div>

      {/* Purpose: Status ribbon — engine modes + scan stats from the last refresh. */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: 10 }}>
        <Stat label="Tick engine" value={engine?.ok ? `GO ✓ ${engine.symbols} symbols` : 'Python only'}
          color={engine?.ok ? '#22c55e' : '#eab308'} sub={engine?.ok ? `${engine.ticksPushed ?? 0} ticks pushed` : (engine?.note ?? '')} />
        <Stat label="Scanned" value={String(data?.scanned ?? '—')} color="#e2e8f0"
          sub={data ? `${data.counts.buy} buy · ${data.counts.sell} sell · ${data.counts.hold} hold` : ''} />
        <Stat label="Engine latency" value={data ? `${data.latencyMs} ms` : '—'} color="#93c5fd"
          sub={data ? data.sourcesActive.map(srcBadge).join(' · ') : ''} />
      </div>

      <div style={{ display: 'flex', gap: 8 }}>
        {(['ALL', 'BUY', 'SELL'] as const).map((f) => (
          <button key={f} onClick={() => setFilter(f)}
            style={{ background: filter === f ? '#1e3a5f' : '#1e293b', border: `1px solid ${filter === f ? '#2563eb66' : '#334155'}`, color: filter === f ? '#93c5fd' : '#cbd5e1', borderRadius: 999, padding: '6px 14px', fontSize: 12, cursor: 'pointer' }}>
            {f}
          </button>
        ))}
      </div>

      {loading ? <p style={{ color: '#64748b' }}>Scanning the board…</p> : (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(330px, 1fr))', gap: 12 }}>
          {rows.map((s) => <SignalCard key={s.symbol} s={s} />)}
          {rows.length === 0 && <p style={{ color: '#64748b' }}>No {filter} signals right now.</p>}
        </div>
      )}

      <p style={{ fontSize: 11, color: '#64748b', margin: 0 }}>{data?.disclaimer}</p>
    </div>
  );
}

// Purpose: One signal card — side badge, score, target/stop, analyst panel votes and
// the fused reasons that explain the call.
function SignalCard({ s }: { s: TradeSignal }) {
  const col = sideColor(s.side);
  return (
    <div style={{ borderRadius: 12, border: `1px solid ${col}33`, background: '#111827', padding: 16, display: 'flex', flexDirection: 'column', gap: 8 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <span style={{ fontSize: 15, fontWeight: 800 }}>{s.symbol}</span>
          <span style={{ fontSize: 11, color: '#64748b', marginLeft: 8 }}>{s.name}</span>
        </div>
        <span style={{ background: `${col}22`, color: col, border: `1px solid ${col}55`, borderRadius: 8, padding: '3px 12px', fontSize: 12, fontWeight: 800 }}>
          {s.side}
        </span>
      </div>

      <div style={{ display: 'flex', gap: 14, fontSize: 13, alignItems: 'baseline', flexWrap: 'wrap' }}>
        <span style={{ fontWeight: 700 }}>{fmtMoney(s.price)}</span>
        <span style={{ color: pnlColor(s.changePct), fontSize: 12 }}>{fmtPct(s.changePct)}</span>
        {s.target && <span style={{ color: '#94a3b8', fontSize: 11 }}>T {fmtMoney(s.target)}</span>}
        {s.stop && <span style={{ color: '#94a3b8', fontSize: 11 }}>S {fmtMoney(s.stop)}</span>}
        <span style={{ marginLeft: 'auto', color: col, fontWeight: 700, fontSize: 12 }}>score {s.score >= 0 ? '+' : ''}{s.score.toFixed(2)}</span>
      </div>

      {/* Purpose: Consensus meter — how many of the 4 senior desks agree. */}
      <div style={{ fontSize: 11, color: '#94a3b8' }}>
        {s.analystConsensus.label} · {s.analysts.map((a) => (
          <span key={a.broker} title={`${a.broker} (${a.style}): ${a.side} @ ${a.conviction}`}
            style={{ color: sideColor(a.side), marginRight: 6 }}>●</span>
        ))}
      </div>

      <div style={{ fontSize: 12, color: '#cbd5e1', lineHeight: 1.5 }}>
        {s.reasons.slice(0, 3).map((r, i) => <div key={i}>• {r}</div>)}
        {s.reasons.length === 0 && <span style={{ color: '#64748b' }}>No strong catalysts — wait.</span>}
      </div>

      <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap', marginTop: 2 }}>
        {s.sources.map((src) => (
          <span key={src} style={{ fontSize: 9.5, color: '#64748b', border: '1px solid #334155', borderRadius: 4, padding: '1px 6px' }}>
            {srcBadge(src)}
          </span>
        ))}
      </div>
    </div>
  );
}

// Purpose: Compact ribbon stat with a sub-line.
function Stat({ label, value, color, sub }: { label: string; value: string; color: string; sub?: string }) {
  return (
    <div style={{ borderRadius: 10, border: '1px solid #1f2937', background: '#111827', padding: '12px 14px' }}>
      <div style={{ fontSize: 10.5, color: '#64748b', marginBottom: 4, textTransform: 'uppercase', letterSpacing: 0.4 }}>{label}</div>
      <div style={{ fontSize: 16, fontWeight: 800, color }}>{value}</div>
      {sub && <div style={{ fontSize: 10.5, color: '#64748b', marginTop: 2 }}>{sub}</div>}
    </div>
  );
}

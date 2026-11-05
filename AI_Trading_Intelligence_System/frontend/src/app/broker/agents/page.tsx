'use client';
// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/agents/page.tsx
// Purpose: DYNAMIC LIVE AI TRADING DESK — six autonomous agents trading in real time.
// Shows per-agent P&L, open positions, reasoning logs, and the cross-desk trade tape;
// polls every 4s and also listens on /ws/agent-feed for instant fill events.
// Execution guide: API types load first, poll effect second, render third.
import { useCallback, useEffect, useRef, useState } from 'react';
import {
  AgentDeskState, apiGetAgentDesk, apiRunAgentCycle, apiToggleAgent,
  apiSetDeskRisk, apiFlattenAgent,
} from '@/lib/brokerApi';

const fmtUSD = (n: number) => `$${Number(n || 0).toLocaleString(undefined, { maximumFractionDigits: 2 })}`;

const pnlColor = (n: number) => (n > 0.005 ? '#22c55e' : n < -0.005 ? '#ef4444' : '#9ca3af');

export default function AgentDeskPage() {
  const [desk, setDesk] = useState<AgentDeskState | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [flash, setFlash] = useState<Record<string, number>>({}); // agentId -> ts of last fill
  const lastTradeTs = useRef<number>(0);

  const load = useCallback(async () => {
    try {
      const d = await apiGetAgentDesk();
      setDesk(d);
      setErr(null);
      const newest = d.tradeLog[0]?.ts || 0;
      if (newest > lastTradeTs.current) {
        lastTradeTs.current = newest;
        setFlash((f) => ({ ...f, [d.tradeLog[0].agent]: Date.now() }));
      }
    } catch (e: any) {
      setErr(String(e?.message || e));
    }
  }, []);

  useEffect(() => {
    load();
    const t = setInterval(load, 4000);
    return () => clearInterval(t);
  }, [load]);

  const act = async (key: string, fn: () => Promise<any>) => {
    setBusy(key);
    try { await fn(); await load(); } catch (e: any) { setErr(String(e?.message || e)); }
    setBusy(null);
  };

  const totals = (() => {
    if (!desk) return { pnl: 0, trades: 0, open: 0, enabled: 0 };
    let pnl = 0, trades = 0, open = 0, enabled = 0;
    for (const a of desk.agents) {
      pnl += a.totalPnl; trades += a.trades; open += a.positions.length;
      if (a.enabled) enabled += 1;
    }
    return { pnl, trades, open, enabled };
  })();

  return (
    <div style={{ padding: '20px 22px', color: '#e5e7eb' }}>
      {/* Header strip */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, alignItems: 'center', marginBottom: 14 }}>
        <h1 style={{ fontSize: 20, margin: 0 }}>🤖 AI Agent Trading Desk</h1>
        <span style={{
          fontSize: 11, fontWeight: 700, color: '#22c55e', border: '1px solid #14532d',
          background: '#052e16', borderRadius: 999, padding: '3px 10px',
          animation: 'pulse 1.6s infinite',
        }}>● LIVE · PAPER</span>
        <span style={{ fontSize: 12, color: '#9ca3af' }}>
          cycle #{desk?.cycle ?? 0} · {desk?.lastCycleMs ?? 0}ms · {totals.enabled}/6 desks active
        </span>
        <div style={{ marginLeft: 'auto', display: 'flex', gap: 8, alignItems: 'center' }}>
          <label style={{ fontSize: 12, color: '#9ca3af' }}>Risk ×</label>
          <input
            type="number" min={0.1} max={2} step={0.1} value={desk?.globalRisk ?? 1}
            onChange={(e) => act('risk', () => apiSetDeskRisk(parseFloat(e.target.value) || 1))}
            style={{ width: 64, background: '#0b1220', border: '1px solid #1f2937', borderRadius: 6, color: '#e5e7eb', padding: '4px 8px' }}
          />
          <button
            onClick={() => act('cycle', () => apiRunAgentCycle())}
            disabled={busy === 'cycle'}
            style={{ background: '#1d4ed8', border: 'none', color: 'white', borderRadius: 8, padding: '7px 14px', fontWeight: 600, cursor: 'pointer', fontSize: 12 }}
          >
            {busy === 'cycle' ? 'Running…' : '▶ Run cycle now'}
          </button>
        </div>
      </div>

      {/* KPI row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: 10, marginBottom: 16 }}>
        {[
          { label: 'Desk Total P&L', value: fmtUSD(totals.pnl), color: pnlColor(totals.pnl) },
          { label: 'Agent Trades', value: String(totals.trades) },
          { label: 'Open Positions', value: String(totals.open) },
          { label: 'Portfolio Value', value: fmtUSD(desk?.portfolioValue ?? 0) },
        ].map((k) => (
          <div key={k.label} style={{ background: '#0b1220', border: '1px solid #1f2937', borderRadius: 12, padding: '10px 14px' }}>
            <div style={{ fontSize: 11, color: '#9ca3af', textTransform: 'uppercase', letterSpacing: 0.5 }}>{k.label}</div>
            <div style={{ fontSize: 20, fontWeight: 700, color: k.color || '#e5e7eb', marginTop: 2 }}>{k.value}</div>
          </div>
        ))}
      </div>

      {err && <div style={{ color: '#ef4444', fontSize: 12, marginBottom: 10 }}>⚠ {err}</div>}

      {/* Agent cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(340px, 1fr))', gap: 12 }}>
        {(desk?.agents || []).map((a) => {
          const flashing = Date.now() - (flash[a.id] || 0) < 1500;
          return (
            <div key={a.id} style={{
              background: '#0b1220', border: `1px solid ${flashing ? a.color : '#1f2937'}`,
              borderRadius: 14, padding: 14, boxShadow: flashing ? `0 0 0 2px ${a.color}44` : 'none',
              transition: 'box-shadow .3s',
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <span style={{ fontSize: 18 }}>{a.emoji === 'rocket' ? '🚀' : a.emoji === 'target' ? '🎯' : a.emoji === 'zap' ? '⚡' : a.emoji === 'globe' ? '🌍' : a.emoji === 'shield' ? '🛡️' : a.emoji === 'news' ? '📰' : '🤖'}</span>
                <b style={{ color: a.color }}>{a.name}</b>
                <span style={{ marginLeft: 'auto', fontSize: 12, fontWeight: 700, color: pnlColor(a.totalPnl) }}>
                  {a.totalPnl >= 0 ? '+' : ''}{fmtUSD(a.totalPnl)}
                </span>
                <button
                  onClick={() => act(a.id, () => apiToggleAgent(a.id, !a.enabled))}
                  style={{
                    fontSize: 10, fontWeight: 700, borderRadius: 999, padding: '3px 10px', cursor: 'pointer',
                    border: `1px solid ${a.enabled ? '#14532d' : '#374151'}`,
                    background: a.enabled ? '#052e16' : '#111827', color: a.enabled ? '#22c55e' : '#9ca3af',
                  }}
                >
                  {a.enabled ? 'ACTIVE' : 'PAUSED'}
                </button>
              </div>
              <div style={{ fontSize: 11, color: '#9ca3af', margin: '6px 0 8px', lineHeight: 1.4 }}>{a.strategy}</div>
              <div style={{ display: 'flex', gap: 14, fontSize: 12, marginBottom: 8, color: '#9ca3af' }}>
                <span>realized <b style={{ color: pnlColor(a.realizedPnl) }}>{a.realizedPnl >= 0 ? '+' : ''}{fmtUSD(a.realizedPnl)}</b></span>
                <span>open <b style={{ color: pnlColor(a.openPnl) }}>{a.openPnl >= 0 ? '+' : ''}{fmtUSD(a.openPnl)}</b></span>
                <span>trades <b style={{ color: '#e5e7eb' }}>{a.trades}</b></span>
              </div>

              {/* Open positions */}
              {a.positions.length > 0 && (
                <div style={{ marginBottom: 8 }}>
                  {a.positions.map((p) => (
                    <div key={p.symbol + p.side} style={{ display: 'flex', gap: 8, fontSize: 12, padding: '4px 8px', background: '#111827', borderRadius: 8, marginBottom: 4 }}>
                      <b style={{ color: p.side === 'long' ? '#22c55e' : '#f87171' }}>{p.side === 'long' ? 'LONG' : 'SHORT'}</b>
                      <b>{p.symbol}</b>
                      <span style={{ color: '#9ca3af' }}>{p.qty} @ {p.avgPrice}</span>
                      <span style={{ marginLeft: 'auto', color: pnlColor(p.pnl) }}>{p.pnl >= 0 ? '+' : ''}{fmtUSD(p.pnl)}</span>
                    </div>
                  ))}
                </div>
              )}

              {/* Reasoning log */}
              <div style={{ maxHeight: 120, overflowY: 'auto', fontSize: 11, borderTop: '1px solid #1f2937', paddingTop: 6 }}>
                {a.log.length === 0 && <span style={{ color: '#6b7280' }}>no decisions yet — waiting for the next cycle…</span>}
                {a.log.slice(0, 8).map((l, i) => (
                  <div key={i} style={{ display: 'flex', gap: 6, marginBottom: 3 }}>
                    <span style={{ color: '#6b7280', flexShrink: 0 }}>{new Date(l.ts).toLocaleTimeString()}</span>
                    <span style={{ color: l.kind === 'fill' ? '#22c55e' : l.status ? '#f59e0b' : '#9ca3af' }}>
                      {l.kind === 'fill'
                        ? `${l.action === 'close' ? 'closed' : 'opened'} ${l.qty} ${l.symbol} @ ${l.price}${l.pnl != null ? ` → P&L ${l.pnl >= 0 ? '+' : ''}${fmtUSD(l.pnl)}` : ''}`
                        : `${l.action || 'decide'} ${l.symbol || ''} — ${l.reason || ''}${l.status ? ` (${l.status})` : ''}`}
                    </span>
                  </div>
                ))}
              </div>

              <div style={{ marginTop: 8, display: 'flex', gap: 8 }}>
                <button
                  onClick={() => act(a.id + '-flat', () => apiFlattenAgent(a.id))}
                  disabled={a.positions.length === 0 || busy === a.id + '-flat'}
                  style={{ fontSize: 11, background: '#7f1d1d', border: 'none', color: 'white', borderRadius: 6, padding: '5px 10px', cursor: a.positions.length ? 'pointer' : 'not-allowed' }}
                >
                  Flatten
                </button>
                <span style={{ fontSize: 10, color: '#6b7280', marginLeft: 'auto', alignSelf: 'center' }}>
                  max {a.maxPositions} pos · {Math.round(a.maxWeight * 100)}%/pos
                </span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Cross-desk trade tape */}
      <h2 style={{ fontSize: 15, margin: '18px 0 8px' }}>⌨ Live trade tape</h2>
      <div style={{ background: '#0b1220', border: '1px solid #1f2937', borderRadius: 12, padding: 10, maxHeight: 220, overflowY: 'auto' }}>
        {(desk?.tradeLog || []).length === 0 && <span style={{ color: '#6b7280', fontSize: 12 }}>no fills yet — desks are warming up…</span>}
        {(desk?.tradeLog || []).map((t, i) => (
          <div key={i} style={{ display: 'flex', gap: 10, fontSize: 12, padding: '4px 6px', borderBottom: '1px solid #111827' }}>
            <span style={{ color: '#6b7280' }}>{new Date(t.ts).toLocaleTimeString()}</span>
            <b style={{ color: t.color || '#9ca3af' }}>{t.agentName}</b>
            <b style={{ color: t.side === 'buy' ? '#22c55e' : '#ef4444' }}>{(t.side || '').toUpperCase()}</b>
            <span>{t.qty} {t.symbol} @ {t.price}</span>
            {t.pnl != null && <span style={{ color: pnlColor(t.pnl) }}>{t.pnl >= 0 ? '+' : ''}{fmtUSD(t.pnl)}</span>}
            <span style={{ color: '#6b7280', marginLeft: 'auto', maxWidth: 380, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{t.reason}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/pulse/page.tsx
// Purpose: Live MarketPulse terminal — one WebSocket, zero polling. Streams 1s
// frames of order-flow toxicity, cross-venue arbitrage, live risk breaches,
// rolling tape, and pulse alerts (the app's dynamic real-time backbone).
// Execution guide: WS lifecycle first, then derived metrics, then layout.
'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import {
  type PulseFrame,
  apiGetPulseSnapshot,
  fmtMoney,
  pnlColor,
  pulseWsUrl,
} from '@/lib/brokerApi';

interface AlertRow { ts: number; kind: string; symbol: string; level: string; detail: string }

const CARD = {
  border: '1px solid var(--border, #2a2a2a)',
  borderRadius: 10,
  background: 'var(--panel, #141414)',
};

function bandColor(band?: string): string {
  if (band === 'EXTREME') return '#ef4444';
  if (band === 'HIGH') return '#f59e0b';
  if (band === 'LOW') return '#22c55e';
  return '#38bdf8';
}

function flagStyle(kind: string): { background: string; color: string } {
  if (kind === 'wall') return { background: 'rgba(245,158,11,.15)', color: '#f59e0b' };
  if (kind === 'spoof') return { background: 'rgba(239,68,68,.15)', color: '#ef4444' };
  return { background: 'rgba(56,189,248,.15)', color: '#38bdf8' };
}

export default function PulsePage() {
  const [frame, setFrame] = useState<PulseFrame | null>(null);
  const [live, setLive] = useState(false);
  const [alerts, setAlerts] = useState<AlertRow[]>([]);
  const [seq, setSeq] = useState(0);
  const wsRef = useRef<WebSocket | null>(null);
  const mountedRef = useRef(true);

  const handleFrame = useCallback((f: PulseFrame) => {
    setFrame(f);
    setSeq(f.seq);
    if (f.alerts?.length) {
      setAlerts((prev) => [...f.alerts, ...prev].slice(0, 60));
    }
  }, []);

  const connect = useCallback(() => {
    try {
      const ws = new WebSocket(pulseWsUrl());
      wsRef.current = ws;
      ws.onopen = () => setLive(true);
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          if (msg.type === 'pulse') handleFrame(msg);
        } catch { /* ignore malformed frame */ }
      };
      ws.onclose = () => {
        setLive(false);
        if (!mountedRef.current) return;
        setTimeout(() => { if (mountedRef.current) connect(); }, 2000);
      };
      ws.onerror = () => { try { ws.close(); } catch { /* noop */ } };
    } catch {
      setLive(false);
    }
  }, [handleFrame]);

  useEffect(() => {
    mountedRef.current = true;
    connect();
    // REST fallback so the page still shows a snapshot if WS is blocked
    apiGetPulseSnapshot().then(handleFrame).catch(() => undefined);
    return () => {
      mountedRef.current = false;
      if (wsRef.current) { try { wsRef.current.close(); } catch { /* noop */ } }
    };
  }, [connect, handleFrame]);

  const toxicTh = frame?.headline.mostToxic;
  const bestArb = frame?.headline.bestArb;

  return (
    <div style={{ padding: 24, maxWidth: 1400, margin: '0 auto' }}>
      {/* Header: live status + headline metrics */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 14, flexWrap: 'wrap', marginBottom: 18 }}>
        <h1 style={{ margin: 0, fontSize: 22 }}>⚡ MarketPulse Terminal</h1>
        <span style={{
          display: 'inline-flex', alignItems: 'center', gap: 6, padding: '4px 12px', borderRadius: 999,
          background: live ? 'rgba(34,197,94,.12)' : 'rgba(239,68,68,.12)',
          color: live ? '#22c55e' : '#ef4444', fontWeight: 600, fontSize: 12,
        }}>
          <span style={{
            width: 8, height: 8, borderRadius: '50%',
            background: live ? '#22c55e' : '#ef4444',
            animation: live ? 'pulseDot 1.2s infinite' : undefined,
          }} />
          {live ? `LIVE · frame #${seq}` : 'CONNECTING…'}
        </span>
        {frame?.computeMs != null && (
          <span style={{ fontSize: 12, color: 'var(--muted, #888)' }}>frame compute {frame.computeMs} ms</span>
        )}
        {toxicTh && (
          <span style={{ fontSize: 13 }}>
            🧪 most toxic: <b style={{ color: '#f59e0b' }}>{toxicTh.symbol}</b> {Math.round(toxicTh.toxicity * 100)}%
          </span>
        )}
        {bestArb && (
          <span style={{ fontSize: 13 }}>
            ♻️ best arb: <b style={{ color: '#38bdf8' }}>{bestArb.symbol}</b> {bestArb.netBps > 0 ? '+' : ''}{bestArb.netBps} bps
            <span style={{ color: 'var(--muted, #888)' }}> ({bestArb.route})</span>
          </span>
        )}
      </div>

      {/* Order flow grid */}
      <h2 style={{ fontSize: 15, margin: '14px 0 8px' }}>🌊 Order Flow — imbalance · toxicity · book flags</h2>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(250px, 1fr))', gap: 10 }}>
        {(frame?.flows ?? []).map((f) => {
          const imbPct = Math.round(f.imbalance * 100);
          return (
            <div key={f.symbol} style={{ ...CARD, padding: 12 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                <b>{f.symbol}</b>
                <span style={{ fontVariantNumeric: 'tabular-nums' }}>{fmtMoney(f.last)}</span>
              </div>
              <div style={{ position: 'relative', height: 8, borderRadius: 4, background: '#3a1d1d', overflow: 'hidden', marginBottom: 6 }}>
                <div style={{
                  position: 'absolute', right: 0, top: 0, height: '100%',
                  width: `${Math.max(0, Math.min(100, 50 + imbPct / 2))}%`,
                  background: '#22c55e', opacity: 0.85,
                }} />
              </div>
              <div style={{ fontSize: 12, display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                <span style={{ color: imbPct >= 0 ? '#22c55e' : '#ef4444' }}>imbalance {imbPct >= 0 ? '+' : ''}{imbPct}%</span>
                <span style={{ color: f.toxicity > 0.55 ? '#f59e0b' : 'var(--muted, #888)' }}>
                  toxicity {Math.round(f.toxicity * 100)}%
                </span>
              </div>
              <div style={{ fontSize: 11, color: 'var(--muted, #888)', marginBottom: 6 }}>
                spread {f.spreadBps} bps · edge {f.edgeBps >= 0 ? '+' : ''}{f.edgeBps} bps
              </div>
              <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
                {f.flags.length === 0 ? (
                  <span style={{ fontSize: 11, color: 'var(--muted, #888)' }}>clean book</span>
                ) : (
                  f.flags.map((fl, i) => {
                    const s = flagStyle(fl.kind);
                    return (
                      <span key={i} style={{ fontSize: 10, padding: '2px 6px', borderRadius: 4, background: s.background, color: s.color }}>
                        {fl.kind}
                      </span>
                    );
                  })
                )}
              </div>
            </div>
          );
        })}
      </div>

      {/* Arbitrage table */}
      <h2 style={{ fontSize: 15, margin: '18px 0 8px' }}>♻️ Cross-Venue Arbitrage — net of fees + slippage</h2>
      <div style={{ overflowX: 'auto', border: '1px solid var(--border, #2a2a2a)', borderRadius: 10 }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
          <thead>
            <tr style={{ textAlign: 'left', color: 'var(--muted, #888)', borderBottom: '1px solid var(--border, #2a2a2a)' }}>
              <th style={{ padding: 8 }}>Symbol</th>
              <th style={{ padding: 8 }}>Route</th>
              <th style={{ padding: 8, textAlign: 'right' }}>Gross</th>
              <th style={{ padding: 8, textAlign: 'right' }}>Net</th>
              <th style={{ padding: 8, textAlign: 'right' }}>Size</th>
              <th style={{ padding: 8, textAlign: 'right' }}>Conf</th>
              <th style={{ padding: 8 }}>Status</th>
            </tr>
          </thead>
          <tbody>
            {(frame?.arbitrage ?? []).map((a) => (
              <tr key={a.symbol} style={{ borderBottom: '1px solid var(--border, #222)' }}>
                <td style={{ padding: 8 }}><b>{a.symbol}</b></td>
                <td style={{ padding: 8 }}>
                  <span style={{ color: '#22c55e' }}>{a.bestBid.venue}</span>
                  <span style={{ color: 'var(--muted, #888)' }}> → </span>
                  <span style={{ color: '#ef4444' }}>{a.bestAsk.venue}</span>
                </td>
                <td style={{ padding: 8, textAlign: 'right', fontVariantNumeric: 'tabular-nums' }}>{a.grossBps >= 0 ? '+' : ''}{a.grossBps} bps</td>
                <td style={{ padding: 8, textAlign: 'right', fontVariantNumeric: 'tabular-nums', color: pnlColor(a.netBps), fontWeight: 700 }}>
                  {a.netBps >= 0 ? '+' : ''}{a.netBps} bps
                </td>
                <td style={{ padding: 8, textAlign: 'right' }}>{a.executableSize.toLocaleString()}</td>
                <td style={{ padding: 8, textAlign: 'right' }}>{Math.round(a.confidence * 100)}%</td>
                <td style={{ padding: 8 }}>
                  {a.profitable && a.netBps > 3 ? (
                    <span style={{ color: '#22c55e', fontWeight: 600 }}>● actionable</span>
                  ) : a.profitable ? (
                    <span style={{ color: '#f59e0b' }}>● thin</span>
                  ) : (
                    <span style={{ color: 'var(--muted, #888)' }}>○ closed</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Risk + alerts row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(280px, 1fr) minmax(340px, 2fr)', gap: 12, marginTop: 18 }}>
        <div>
          <h2 style={{ fontSize: 15, margin: '0 0 8px' }}>🛡️ Live Risk</h2>
          <div style={{ ...CARD, padding: 14 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline' }}>
              <span style={{ fontSize: 26, fontWeight: 800, color: bandColor(frame?.risk.riskBand) }}>
                {frame?.risk.riskBand ?? '—'}
              </span>
              <span style={{ fontSize: 13, color: 'var(--muted, #888)' }}>score {frame?.risk.riskScore ?? '—'}</span>
            </div>
            <div style={{ fontSize: 13, marginTop: 6 }}>
              VaR95: {frame?.risk.var95 != null ? `${frame.risk.var95.toFixed(2)}%` : '—'}
            </div>
            {(frame?.risk.breaches ?? []).map((b, i) => (
              <div key={i} style={{
                marginTop: 8, fontSize: 12, padding: '6px 8px', borderRadius: 6,
                background: b.level === 'critical' ? 'rgba(239,68,68,.12)' : 'rgba(245,158,11,.12)',
                color: b.level === 'critical' ? '#ef4444' : '#f59e0b',
              }}>
                ⚠ {b.detail}
              </div>
            ))}
            {(frame?.risk.breaches?.length ?? 0) === 0 && (
              <div style={{ fontSize: 12, color: '#22c55e', marginTop: 8 }}>✓ all limits clear</div>
            )}
          </div>
        </div>
        <div>
          <h2 style={{ fontSize: 15, margin: '0 0 8px' }}>🚨 Pulse Alerts (deduped, live)</h2>
          <div style={{ ...CARD, padding: 8, maxHeight: 260, overflowY: 'auto' }}>
            {alerts.length === 0 ? (
              <div style={{ fontSize: 12, color: 'var(--muted, #888)', padding: 8 }}>no alerts yet — stream is quiet</div>
            ) : (
              alerts.map((a, i) => (
                <div key={`${a.ts}-${i}`} style={{
                  display: 'flex', gap: 8, alignItems: 'baseline', padding: '5px 6px',
                  borderBottom: '1px solid var(--border, #1e1e1e)', fontSize: 12,
                }}>
                  <span style={{ color: 'var(--muted, #888)', fontVariantNumeric: 'tabular-nums' }}>
                    {new Date(a.ts).toLocaleTimeString()}
                  </span>
                  <span style={{
                    fontWeight: 700, fontSize: 11, minWidth: 92, color:
                      a.level === 'critical' ? '#ef4444' : a.level === 'warn' ? '#f59e0b' : '#38bdf8',
                  }}>{a.kind}</span>
                  <b style={{ minWidth: 70 }}>{a.symbol}</b>
                  <span>{a.detail}</span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Tape */}
      <h2 style={{ fontSize: 15, margin: '18px 0 8px' }}>🖨️ Tape — last prints with book imbalance</h2>
      <div style={{ ...CARD, padding: 10, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        {(frame?.tape ?? []).map((t, i) => (
          <span key={i} style={{
            fontSize: 12, padding: '4px 8px', borderRadius: 6,
            background: t.imbalance >= 0 ? 'rgba(34,197,94,.1)' : 'rgba(239,68,68,.1)',
            border: `1px solid ${t.imbalance >= 0 ? 'rgba(34,197,94,.3)' : 'rgba(239,68,68,.3)'}`,
          }}>
            <b>{t.symbol}</b> {fmtMoney(t.last)}
            <span style={{ color: pnlColor(t.imbalance), marginLeft: 6 }}>
              {t.imbalance >= 0 ? '▲' : '▼'}{Math.abs(Math.round(t.imbalance * 100))}%
            </span>
          </span>
        ))}
        {(frame?.tape?.length ?? 0) === 0 && (
          <span style={{ fontSize: 12, color: 'var(--muted, #888)' }}>waiting for prints…</span>
        )}
      </div>

      <style>{`
        @keyframes pulseDot {
          0% { opacity: 1; }
          50% { opacity: 0.3; }
          100% { opacity: 1; }
        }
      `}</style>
    </div>
  );
}

'use client';
// AUTO-DOCUMENTATION: logical comments: frontend/src/components/AgentLiveFeed.tsx
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import React, { useMemo } from 'react';
import { useAgentFeed } from '../lib/useWebSocket';

export type AgentEvent = { type: string; ts?: string; [k: string]: any };

const tone = (type: string): string => {
  switch (type) {
    case 'trade_executed': return '#22c55e';
    case 'scheduled_scan': return '#60a5fa';
    case 'strategy_run':  return '#a78bfa';
    case 'rebalance_proposal': return '#f59e0b';
    case 'ping': return '#374151';
    default: return '#9ca3af';
  }
};

const fmtTime = (iso?: string): string => {
  if (!iso) return '';
  try {
    const d = new Date(iso);
    return d.toLocaleTimeString();
  } catch {
    return iso.slice(11, 19);
  }
};

const describe = (e: AgentEvent): React.ReactNode => {
  switch (e.type) {
    case 'trade_executed':
      return (
        <span>
          <b style={{ color: e.side === 'BUY' ? '#22c55e' : '#ef4444' }}>{e.side}</b>{' '}
          {e.quantity} <b>{e.symbol}</b> @ ${Number(e.price || 0).toFixed(2)}{' '}
          <span style={{ color: '#9ca3af' }}>conf {(Number(e.confidence || 0) * 100).toFixed(0)}%</span>
        </span>
      );
    case 'scheduled_scan':
      return <span><b>scan</b> {e.count} symbols · {e.interval_s}s interval</span>;
    case 'strategy_run':
      return <span><b>{e.strategy}</b> on {e.symbols?.length || 0} symbols · {e.objective?.slice(0, 60)}</span>;
    case 'rebalance_proposal':
      return <span><b>rebalance</b> {e.trade_count} trades · cash {Math.round((e.cash_pct || 0) * 100)}%</span>;
    case 'ping':
      return <span style={{ color: '#6b7280' }}>· keep-alive</span>;
    default:
      return <span style={{ color: '#9ca3af' }}>{e.type}</span>;
  }
};

export default function AgentLiveFeed({ maxEvents = 30 }: { maxEvents?: number }) {
  const { events, status } = useAgentFeed(maxEvents + 10);
  const visible = useMemo(() => events.slice(-maxEvents).reverse(), [events, maxEvents]);

  return (
    <div style={{
      background: '#111827',
      borderRadius: 12,
      border: '1px solid #1f2937',
      display: 'flex',
      flexDirection: 'column',
      height: '100%',
      overflow: 'hidden',
    }}>
      <div style={{
        padding: '10px 14px',
        borderBottom: '1px solid #1f2937',
        display: 'flex',
        alignItems: 'center',
        gap: 8,
        fontSize: '0.85rem',
      }}>
        <div style={{
          width: 8, height: 8, borderRadius: 4,
          background: status === 'open' ? '#22c55e' : status === 'connecting' ? '#f59e0b' : '#ef4444',
          flexShrink: 0,
        }} />
        <span style={{ fontWeight: 600 }}>🤖 Agent Activity Feed</span>
        <span style={{ marginLeft: 'auto', color: '#6b7280', fontSize: '0.72rem' }}>
          {status} · {events.length} events
        </span>
      </div>
      <div style={{ flex: 1, overflow: 'auto', fontSize: '0.78rem' }}>
        {visible.length === 0 ? (
          <div style={{ padding: 16, color: '#6b7280', textAlign: 'center' }}>
            Waiting for agent events… the scheduler publishes every minute by default.
          </div>
        ) : (
          visible.map((e, i) => (
            <div key={i} style={{
              display: 'flex', gap: 8, padding: '8px 14px',
              borderBottom: '1px solid #1f2937', alignItems: 'center',
            }}>
              <div style={{
                width: 4, height: 24, borderRadius: 2,
                background: tone(e.type), flexShrink: 0,
              }} />
              <span style={{ color: '#6b7280', width: 70, flexShrink: 0, fontSize: '0.72rem' }}>
                {fmtTime(e.ts)}
              </span>
              <span style={{ flex: 1 }}>{describe(e)}</span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

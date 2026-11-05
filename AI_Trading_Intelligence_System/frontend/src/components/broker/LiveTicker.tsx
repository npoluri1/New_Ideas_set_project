// AUTO-DOCUMENTATION: logical comments: frontend/src/components/broker/LiveTicker.tsx
// Purpose: moomoo-style scrolling ticker tape fed by the broker WebSocket (/ws/quotes).
// Connects once, subscribes to headline symbols, and renders live price/percent chips that
// flash green/red on every tick. Cleanly reconnects on drop and unmounts without leaks.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useEffect, useRef, useState } from 'react';

const WS_BASE = process.env.NEXT_PUBLIC_WS_BASE_URL || 'ws://localhost:8189/ws';
// Go tick engine serves its own WS at host-root /ws (next.js dev proxy doesn't cover it,
// so browsers connect to :9191 directly).
const GO_WS_URL = process.env.NEXT_PUBLIC_GO_WS_URL || 'ws://localhost:9191/ws';
const SYMBOLS = ['AAPL', 'NVDA', 'TSLA', 'MSFT', 'RELIANCE', 'TCS', 'DBS', '0700.HK', 'BTC-USD', 'XAU'];

interface TickQuote {
  last: number;
  changePct: number;
  currency?: string;
}

interface FlashState {
  dir: 'up' | 'down' | null;
  key: number;
}

export default function LiveTicker() {
  const [quotes, setQuotes] = useState<Record<string, TickQuote>>({});
  const [connected, setConnected] = useState(false);
  const [engineMode, setEngineMode] = useState<'GO' | 'PY'>('GO');
  const [flash, setFlash] = useState<Record<string, FlashState>>({});
  const wsRef = useRef<WebSocket | null>(null);
  const flashTimers = useRef<Record<string, ReturnType<typeof setTimeout>>>({});

  useEffect(() => {
    let closed = false;
    let retry: ReturnType<typeof setTimeout>;

    const connect = () => {
      if (closed) return;
      // Prefer the Go tick engine stream (1s ticks, low latency); fall back to the
      // Python broker stream when tickcore isn't running.
      const ws = new WebSocket(GO_WS_URL);
      let usingGo = true;
      wsRef.current = ws;
      setEngineMode('GO');

      ws.onopen = () => setConnected(true);
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          if (msg.type !== 'tick' || !msg.quotes) return;
          if (!usingGo) return;
          setQuotes((prev) => {
            const next: Record<string, TickQuote> = { ...prev };
            const newFlash: Record<string, FlashState> = {};
            for (const [sym, q] of Object.entries(msg.quotes as Record<string, TickQuote>)) {
              const before = prev[sym]?.last;
              if (before !== undefined && q.last !== before) {
                newFlash[sym] = { dir: q.last > before ? 'up' : 'down', key: Date.now() };
              }
              next[sym] = q;
            }
            if (Object.keys(newFlash).length) {
              setFlash((f) => ({ ...f, ...newFlash }));
              for (const sym of Object.keys(newFlash)) {
                clearTimeout(flashTimers.current[sym]);
                flashTimers.current[sym] = setTimeout(() => {
                  setFlash((f) => ({ ...f, [sym]: { dir: null, key: 0 } }));
                }, 700);
              }
            }
            return next;
          });
        } catch {
          /* ignore malformed frames */
        }
      };
      ws.onclose = () => {
        setConnected(false);
        if (usingGo) {
          // Go engine unreachable — degrade to the Python broker WS and retry it forever.
          usingGo = false;
          setEngineMode('PY');
          retry = setTimeout(() => {
            if (closed) return;
            const py = new WebSocket(`${WS_BASE}/quotes?symbols=${SYMBOLS.join(',')}`);
            wsRef.current = py;
            py.onopen = () => setConnected(true);
            py.onmessage = ws.onmessage;
            py.onclose = () => {
              setConnected(false);
              if (!closed) retry = setTimeout(connect, 3000);
            };
            py.onerror = () => py.close();
          }, 300);
          return;
        }
        if (!closed) retry = setTimeout(connect, 3000);
      };
      ws.onerror = () => ws.close();
    };

    connect();
    return () => {
      closed = true;
      clearTimeout(retry);
      Object.values(flashTimers.current).forEach(clearTimeout);
      wsRef.current?.close();
    };
  }, []);

  const chipColor = (sym: string, q: TickQuote) => {
    const f = flash[sym];
    if (f?.dir === 'up') return '#22c55e';
    if (f?.dir === 'down') return '#ef4444';
    return q.changePct >= 0 ? '#22c55e' : '#ef4444';
  };

  return (
    <div style={{
      display: 'flex', alignItems: 'center', gap: 0, borderRadius: 10,
      border: '1px solid #1f2937', background: '#0b1220', overflow: 'hidden',
    }}>
      <div style={{
        display: 'flex', alignItems: 'center', gap: 6, padding: '8px 12px', flexShrink: 0,
        background: '#111827', borderRight: '1px solid #1f2937', fontSize: 11, color: connected ? '#22c55e' : '#64748b',
      }}>
        <span style={{
          width: 7, height: 7, borderRadius: 999, display: 'inline-block',
          background: connected ? '#22c55e' : '#64748b',
          boxShadow: connected ? '0 0 6px #22c55e88' : 'none',
        }} />
        LIVE {engineMode === 'GO' ? '· GO ENGINE' : '· PY'}
      </div>
      <div style={{ display: 'flex', gap: 18, padding: '8px 14px', overflowX: 'auto', scrollbarWidth: 'none' }}>
        {SYMBOLS.map((sym) => {
          const q = quotes[sym];
          return (
            <div key={sym} style={{ display: 'flex', alignItems: 'baseline', gap: 6, whiteSpace: 'nowrap', fontSize: 12.5 }}>
              <span style={{ color: '#94a3b8', fontWeight: 600 }}>{sym}</span>
              {q ? (
                <>
                  <span style={{ color: chipColor(sym, q), fontWeight: 700, transition: 'color 0.25s' }}>
                    {q.last.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                  </span>
                  <span style={{ color: q.changePct >= 0 ? '#22c55e' : '#ef4444', fontSize: 11 }}>
                    {q.changePct >= 0 ? '+' : ''}{q.changePct.toFixed(2)}%
                  </span>
                </>
              ) : (
                <span style={{ color: '#475569' }}>…</span>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

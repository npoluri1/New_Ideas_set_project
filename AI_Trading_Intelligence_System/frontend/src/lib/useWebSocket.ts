'use client';
// AUTO-DOCUMENTATION: logical comments: frontend/src/lib/useWebSocket.ts
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import { useEffect, useRef, useState, useCallback } from 'react';

// WebSocket URL points DIRECTLY at the backend :8189 because the Next.js dev
// rewrite proxy (`/api/:path*` -> http://localhost:8189/...) does NOT proxy
// WebSocket connections natively. Production deployment behind a single domain
// will need a dedicated WS-gateway; for local dev this is the simplest path.
// Override with NEXT_PUBLIC_BACKEND_HOST / _PORT in production.
const BACKEND_WS_HOST = process.env.NEXT_PUBLIC_BACKEND_HOST || 'localhost';
const BACKEND_WS_PORT = Number(process.env.NEXT_PUBLIC_BACKEND_PORT || 8189);
const RECONNECT_BASE_MS = 1000;
const RECONNECT_MAX_MS = 30000;

export type PriceTick = {
  symbol: string;
  price?: number;
  prev_close?: number;
  change_pct?: number;
  high?: number;
  low?: number;
  volume?: number;
  source?: string;
  ts?: number | string;
  stream_ts?: string;
};

export type AgentEvent = {
  type: string;
  ts?: string;
  [key: string]: any;
};

export type ConnectionStatus = 'connecting' | 'open' | 'closed' | 'error';

function wsUrl(path: string): string {
  // Always talk to the backend directly. The `path` argument already starts
  // with "/ws/..." (e.g. "/ws/agent-feed"); we only prepend the ws(s)://host:port.
  const proto = typeof window !== 'undefined' && window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${proto}//${BACKEND_WS_HOST}:${BACKEND_WS_PORT}${path}`;
}

/**
 * Live price stream for a single symbol. Reconnects automatically with exponential backoff.
 */
export function usePriceStream(symbol: string | null): { tick: PriceTick | null; status: ConnectionStatus } {
  const [tick, setTick] = useState<PriceTick | null>(null);
  const [status, setStatus] = useState<ConnectionStatus>('closed');
  const wsRef = useRef<WebSocket | null>(null);
  const retryRef = useRef<number>(RECONNECT_BASE_MS);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const connect = useCallback(() => {
    if (!symbol) return;
    setStatus('connecting');
    try {
      const ws = new WebSocket(wsUrl(`/ws/prices/${encodeURIComponent(symbol)}`));
      wsRef.current = ws;
      ws.onopen = () => {
        setStatus('open');
        retryRef.current = RECONNECT_BASE_MS;
      };
      ws.onmessage = (e) => {
        try {
          const data = JSON.parse(e.data);
          setTick(data);
        } catch {
          // ignore non-JSON
        }
      };
      ws.onerror = () => setStatus('error');
      ws.onclose = () => {
        setStatus('closed');
        if (timerRef.current) clearTimeout(timerRef.current);
        timerRef.current = setTimeout(() => {
          retryRef.current = Math.min(retryRef.current * 2, RECONNECT_MAX_MS);
          connect();
        }, retryRef.current);
      };
    } catch (err) {
      setStatus('error');
    }
  }, [symbol]);

  useEffect(() => {
    connect();
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current);
      try { wsRef.current?.close(); } catch { /* ignore */ }
    };
  }, [connect]);

  return { tick, status };
}

/**
 * Multi-symbol watchlist stream. Pass an array of symbols.
 */
export function useWatchlistStream(symbols: string[]): { ticks: Record<string, PriceTick>; status: ConnectionStatus } {
  const [ticks, setTicks] = useState<Record<string, PriceTick>>({});
  const [status, setStatus] = useState<ConnectionStatus>('closed');
  const wsRef = useRef<WebSocket | null>(null);
  const retryRef = useRef<number>(RECONNECT_BASE_MS);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (!symbols.length) return;
    let cancelled = false;
    setStatus('connecting');

    const connect = () => {
      try {
        const ws = new WebSocket(wsUrl('/ws/prices'));
        wsRef.current = ws;
        ws.onopen = () => {
          setStatus('open');
          retryRef.current = RECONNECT_BASE_MS;
          ws.send(JSON.stringify(symbols));
        };
        ws.onmessage = (e) => {
          try {
            const data = JSON.parse(e.data);
            if (data.type === 'tick' && Array.isArray(data.data)) {
              const next: Record<string, PriceTick> = {};
              data.data.forEach((t: PriceTick) => { if (t.symbol) next[t.symbol] = t; });
              setTicks(next);
            }
          } catch { /* ignore */ }
        };
        ws.onerror = () => setStatus('error');
        ws.onclose = () => {
          setStatus('closed');
          if (cancelled) return;
          if (timerRef.current) clearTimeout(timerRef.current);
          timerRef.current = setTimeout(() => {
            retryRef.current = Math.min(retryRef.current * 2, RECONNECT_MAX_MS);
            connect();
          }, retryRef.current);
        };
      } catch {
        setStatus('error');
      }
    };
    connect();

    return () => {
      cancelled = true;
      if (timerRef.current) clearTimeout(timerRef.current);
      try { wsRef.current?.close(); } catch { /* ignore */ }
    };
  }, [symbols.join(',')]);

  return { ticks, status };
}

/**
 * Agent activity feed — receives scheduled scans, strategy runs, trade executions.
 */
export function useAgentFeed(maxHistory = 50): { events: AgentEvent[]; status: ConnectionStatus } {
  const [events, setEvents] = useState<AgentEvent[]>([]);
  const [status, setStatus] = useState<ConnectionStatus>('closed');
  const wsRef = useRef<WebSocket | null>(null);
  const retryRef = useRef<number>(RECONNECT_BASE_MS);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    let cancelled = false;
    setStatus('connecting');
    const connect = () => {
      try {
        const ws = new WebSocket(wsUrl('/ws/agent-feed'));
        wsRef.current = ws;
        ws.onopen = () => {
          setStatus('open');
          retryRef.current = RECONNECT_BASE_MS;
        };
        ws.onmessage = (e) => {
          try {
            const msg = JSON.parse(e.data);
            if (msg.type === 'history' && Array.isArray(msg.events)) {
              setEvents(msg.events.slice(-maxHistory));
            } else if (msg.type === 'ping') {
              // keep-alive
            } else {
              setEvents((prev) => {
                const next = [...prev, msg];
                return next.length > maxHistory ? next.slice(-maxHistory) : next;
              });
            }
          } catch { /* ignore */ }
        };
        ws.onerror = () => setStatus('error');
        ws.onclose = () => {
          setStatus('closed');
          if (cancelled) return;
          if (timerRef.current) clearTimeout(timerRef.current);
          timerRef.current = setTimeout(() => {
            retryRef.current = Math.min(retryRef.current * 2, RECONNECT_MAX_MS);
            connect();
          }, retryRef.current);
        };
      } catch {
        setStatus('error');
      }
    };
    connect();
    return () => {
      cancelled = true;
      if (timerRef.current) clearTimeout(timerRef.current);
      try { wsRef.current?.close(); } catch { /* ignore */ }
    };
  }, [maxHistory]);

  return { events, status };
}

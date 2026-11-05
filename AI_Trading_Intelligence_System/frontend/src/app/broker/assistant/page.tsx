// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/assistant/page.tsx
// Purpose: REAL-TIME AI chat agent — streams the assistant's reply over WebSocket
// (/ws/broker-chat) with live "thinking/tool" status, progressive text rendering and
// rich live-data cards (signals, quote, research, risk, portfolio). Falls back to the
// REST endpoint when the WS is unavailable, so the page always works.
// Execution guide: imports first, WS protocol types next, then the component with
// connect/send/stream-render logic, then the sub-renderers.
'use client';
import { useCallback, useEffect, useRef, useState } from 'react';
import { apiBrokerChat, apiBrokerChatQuickPrompts, apiGetPromptLibrary, BrokerChatMessage, PromptEntry } from '../../../lib/brokerApi';

// ── WS protocol types (mirror src/broker/ws.py ws_broker_chat) ──────────────
type Frame =
  | { type: 'status'; phase: 'thinking' | 'tool'; tool?: string }
  | { type: 'delta'; text: string }
  | { type: 'card'; card: LiveCard }
  | { type: 'done'; sessionId: string; toolUsed?: string; latencyMs: number }
  | { type: 'error'; detail: string }
  | { type: 'pong'; ts: number };

interface LiveCard {
  kind: string;
  symbol?: string;
  last?: number;
  changePct?: number;
  totalValue?: number;
  totalPnl?: number;
  signals?: { symbol: string; side: string; score: number; price: number; analysts?: string; reason?: string }[];
  counts?: { buy: number; sell: number; hold: number };
  riskScore?: number;
  riskBand?: string;
  varPct?: number;
  consensus?: { side: string; score: number; analystConsensus?: { label: string } };
  [k: string]: unknown;
}

interface ChatMsg extends BrokerChatMessage {
  streaming?: boolean;
  status?: string;
  card?: LiveCard | null;
  latencyMs?: number;
}

const sideColor = (side?: string) => (side === 'BUY' ? '#22c55e' : side === 'SELL' ? '#ef4444' : '#eab308');

export default function AssistantPage() {
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [input, setInput] = useState('');
  const [sessionId, setSessionId] = useState<string | undefined>(undefined);
  const [useLLM, setUseLLM] = useState(true);
  const [busy, setBusy] = useState(false);
  const [live, setLive] = useState(false);          // WS connected
  const [prompts, setPrompts] = useState<{ label: string; prompt: string }[]>([]);
  const [library, setLibrary] = useState<{ name: string; prompts: PromptEntry[] }[]>([]);
  const [showLibrary, setShowLibrary] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    apiBrokerChatQuickPrompts().then((r) => setPrompts(r.prompts)).catch(() => {});
    apiGetPromptLibrary().then((r) => setLibrary(r.categories)).catch(() => {});
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // Purpose: Keep one WS connection open for the session; REST fallback covers downtime.
  const ensureWs = useCallback((): Promise<WebSocket> => {
    return new Promise((resolve, reject) => {
      if (wsRef.current?.readyState === WebSocket.OPEN) return resolve(wsRef.current);
      const proto = location.protocol === 'https:' ? 'wss' : 'ws';
      // Next dev proxy doesn't forward WS, so connect to the backend origin directly.
      const wsUrl = process.env.NEXT_PUBLIC_API_BASE_URL
        ? `ws://${location.hostname}:8189/ws/broker-chat`
        : `${proto}://${location.host}/ws/broker-chat`;
      const ws = new WebSocket(wsUrl);
      const timeout = setTimeout(() => reject(new Error('ws timeout')), 4000);
      ws.onopen = () => { clearTimeout(timeout); setLive(true); resolve(ws); };
      ws.onmessage = (ev) => handleFrame(JSON.parse(ev.data));
      ws.onclose = () => setLive(false);
      ws.onerror = () => { clearTimeout(timeout); reject(new Error('ws error')); };
      wsRef.current = ws;
    });
  }, []);

  // Purpose: Frame router — mutates the in-flight assistant message as frames arrive.
  const handleFrame = (f: Frame) => {
    setMessages((prev) => {
      const next = [...prev];
      const last = next[next.length - 1];
      switch (f.type) {
        case 'status':
          if (last && last.role === 'assistant') {
            next[next.length - 1] = { ...last, status: f.phase === 'tool' ? `running ${f.tool}…` : 'thinking…' };
          }
          break;
        case 'delta':
          if (last && last.role === 'assistant') {
            next[next.length - 1] = { ...last, content: last.content + f.text, streaming: true, status: undefined };
          }
          break;
        case 'card':
          if (last && last.role === 'assistant') {
            next[next.length - 1] = { ...last, card: f.card };
          }
          break;
        case 'done':
          if (last && last.role === 'assistant') {
            next[next.length - 1] = { ...last, streaming: false, status: undefined, latencyMs: f.latencyMs };
          }
          setSessionId(f.sessionId);
          setBusy(false);
          break;
        case 'error':
          if (last && last.role === 'assistant') {
            next[next.length - 1] = { ...last, content: last.content || `Error: ${f.detail}`, streaming: false, status: undefined };
          }
          setBusy(false);
          break;
      }
      return next;
    });
  };

  const send = useCallback(async (text: string) => {
    if (!text.trim() || busy) return;
    setMessages((m) => [...m, { role: 'user', content: text }]);
    setInput('');
    setBusy(true);
    // Seed the in-flight assistant bubble the frames will mutate.
    setMessages((m) => [...m, { role: 'assistant', content: '', streaming: true, status: 'connecting…' }]);

    try {
      const ws = await ensureWs();
      ws.send(JSON.stringify({ type: 'chat', message: text, sessionId, useLLM }));
    } catch {
      // REST fallback: same pipeline, no streaming.
      setMessages((m) => {
        const next = [...m];
        next[next.length - 1] = { ...next[next.length - 1], status: 'live stream unavailable — using REST…' };
        return next;
      });
      try {
        const reply = await apiBrokerChat({ message: text, sessionId, useLLM });
        setMessages((m) => {
          const next = [...m];
          next[next.length - 1] = {
            ...next[next.length - 1], content: reply.reply, streaming: false,
            status: undefined, toolUsed: reply.toolUsed ?? undefined, latencyMs: reply.latencyMs,
          };
          return next;
        });
        setSessionId(reply.sessionId);
        setBusy(false);
      } catch (e) {
        setMessages((m) => {
          const next = [...m];
          next[next.length - 1] = { ...next[next.length - 1], content: `Error: ${e}`, streaming: false, status: undefined };
          return next;
        });
        setBusy(false);
      }
    }
  }, [busy, sessionId, useLLM, ensureWs]);

  useEffect(() => () => { wsRef.current?.close(); }, []);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: 'calc(100vh - 130px)', gap: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h1 style={{ fontSize: 22, margin: 0 }}>AI Assistant ⚡</h1>
          <p style={{ color: '#94a3b8', fontSize: 12, margin: 0 }}>
            Live agent — streams answers, runs tools and pushes live data cards.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 12, alignItems: 'center' }}>
          <span style={{ fontSize: 11, color: live ? '#22c55e' : '#64748b', display: 'flex', gap: 6, alignItems: 'center' }}>
            <span style={{
              width: 7, height: 7, borderRadius: 999, display: 'inline-block',
              background: live ? '#22c55e' : '#64748b',
              boxShadow: live ? '0 0 6px #22c55e88' : 'none',
            }} />
            {live ? 'LIVE STREAM' : 'REST MODE'}
          </span>
          <label style={{ fontSize: 12, color: '#94a3b8', display: 'flex', gap: 6, alignItems: 'center', cursor: 'pointer' }}>
            <input type="checkbox" checked={useLLM} onChange={(e) => setUseLLM(e.target.checked)} />
            Generative AI
          </label>
        </div>
      </div>

      <div style={{
        flex: 1, overflowY: 'auto', borderRadius: 12, border: '1px solid #1f2937',
        background: '#111827', padding: 14,
      }}>
        {messages.length === 0 && (
          <div style={{ color: '#64748b', textAlign: 'center', padding: '48px 12px' }}>
            <div style={{ fontSize: 34, marginBottom: 10 }}>⚡</div>
            Try: &quot;Best buys right now&quot; · &quot;Should I buy NVDA?&quot; · &quot;Show my portfolio&quot; · &quot;How risky am I?&quot;
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} style={{
            maxWidth: m.role === 'user' ? '75%' : '92%',
            marginLeft: m.role === 'user' ? 'auto' : 0,
            marginBottom: 12, padding: '10px 14px', borderRadius: 12,
            background: m.role === 'user' ? '#1e3a5f' : '#0f172a',
            border: '1px solid #1f2937', fontSize: 14, lineHeight: 1.55, whiteSpace: 'pre-wrap',
          }}>
            <div style={{ fontSize: 11, color: '#64748b', marginBottom: 4, display: 'flex', gap: 8 }}>
              <span>{m.role === 'user' ? 'You' : 'AI Agent'}</span>
              {m.streaming && <span style={{ color: '#93c5fd' }}>● {m.status ?? 'typing…'}</span>}
              {m.latencyMs && <span>{m.latencyMs}ms</span>}
            </div>
            {m.content}
            {m.streaming && <span style={{ color: '#93c5fd' }}>▌</span>}
            <LiveCardView card={m.card} />
          </div>
        ))}
        <div ref={endRef} />
      </div>

      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
        {prompts.map((p) => (
          <button key={p.label} onClick={() => send(p.prompt)}
            style={{ background: '#1e293b', border: '1px solid #334155', color: '#cbd5e1', borderRadius: 999, padding: '6px 12px', fontSize: 12, cursor: 'pointer' }}>
            {p.label}
          </button>
        ))}
        <button onClick={() => setShowLibrary((v) => !v)}
          style={{ background: showLibrary ? '#1e3a5f' : '#111827', border: '1px solid #2563eb66', color: '#93c5fd', borderRadius: 999, padding: '6px 12px', fontSize: 12, cursor: 'pointer' }}>
          📚 Prompt Library ({library.reduce((n, c) => n + c.prompts.length, 0)})
        </button>
      </div>

      {showLibrary && (
        <div style={{
          maxHeight: 260, overflowY: 'auto', borderRadius: 12, border: '1px solid #1f2937',
          background: '#0b1220', padding: 12,
        }}>
          {library.map((cat) => (
            <div key={cat.name} style={{ marginBottom: 10 }}>
              <div style={{ fontSize: 11, color: '#64748b', textTransform: 'uppercase', letterSpacing: 0.5, marginBottom: 4 }}>{cat.name}</div>
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                {cat.prompts.map((p) => (
                  <button key={p.id} title={p.template} onClick={() => send(p.template.replace(/\{[A-Z_]+\}/g, (m) => p.defaults[m.slice(1, -1)] ?? m))}
                    style={{ background: '#111827', border: '1px solid #334155', color: '#cbd5e1', borderRadius: 8, padding: '4px 10px', fontSize: 11.5, cursor: 'pointer' }}>
                    {p.icon} {p.title}
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      <form onSubmit={(e) => { e.preventDefault(); send(input); }} style={{ display: 'flex', gap: 8 }}>
        <input value={input} onChange={(e) => setInput(e.target.value)}
          placeholder="Ask anything — “best buys now”, “research TSLA”, “how risky am I?”…"
          style={{ flex: 1, background: '#0f172a', border: '1px solid #334155', borderRadius: 10, padding: '12px 14px', color: '#e2e8f0', fontSize: 14, outline: 'none' }} />
        <button type="submit" disabled={busy}
          style={{ background: busy ? '#1e293b' : '#2563eb', border: 'none', color: '#fff', borderRadius: 10, padding: '0 22px', fontSize: 14, cursor: busy ? 'default' : 'pointer' }}>
          Send
        </button>
      </form>
    </div>
  );
}

// Purpose: Render the live data card pushed alongside the reply (signals grid, quote
// chip, risk ribbon, research summary) — this is what makes the agent feel "live".
function LiveCardView({ card }: { card?: LiveCard | null }) {
  if (!card) return null;
  if (card.kind === 'signals' && card.signals) {
    return (
      <div style={{ marginTop: 8, display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6 }}>
        {card.signals.map((s) => (
          <div key={s.symbol} style={{ background: '#0b1220', border: '1px solid #1f2937', borderRadius: 8, padding: '6px 10px', fontSize: 12 }}>
            <span style={{ color: sideColor(s.side), fontWeight: 800 }}>{s.side}</span>{' '}
            <span style={{ fontWeight: 700 }}>{s.symbol}</span>{' '}
            <span style={{ color: '#94a3b8' }}>{s.price?.toFixed?.(2)}</span>{' '}
            <span style={{ color: sideColor(s.side) }}>{s.score >= 0 ? '+' : ''}{s.score?.toFixed?.(2)}</span>
          </div>
        ))}
      </div>
    );
  }
  if (card.kind === 'quote') {
    const up = (card.changePct ?? 0) >= 0;
    return (
      <div style={{ marginTop: 8, display: 'inline-flex', gap: 10, alignItems: 'baseline', background: '#0b1220', border: '1px solid #1f2937', borderRadius: 8, padding: '6px 12px' }}>
        <span style={{ fontWeight: 800 }}>{card.symbol}</span>
        <span>{card.last?.toFixed?.(2)} {String(card.currency ?? '')}</span>
        <span style={{ color: up ? '#22c55e' : '#ef4444' }}>{up ? '+' : ''}{card.changePct?.toFixed?.(2)}%</span>
      </div>
    );
  }
  if (card.kind === 'risk') {
    return (
      <div style={{ marginTop: 8, display: 'flex', gap: 12, background: '#0b1220', border: '1px solid #1f2937', borderRadius: 8, padding: '8px 12px', fontSize: 12 }}>
        <span>Risk <b style={{ color: card.riskBand === 'LOW' ? '#22c55e' : card.riskBand === 'MODERATE' ? '#eab308' : '#ef4444' }}>{card.riskScore}</b> ({card.riskBand})</span>
        <span>VaR {Number(card.varPct ?? 0).toFixed(2)}%</span>
      </div>
    );
  }
  if (card.kind === 'research' && card.consensus) {
    return (
      <div style={{ marginTop: 8, background: '#0b1220', border: '1px solid #1f2937', borderRadius: 8, padding: '8px 12px', fontSize: 12 }}>
        Desk consensus: <b style={{ color: sideColor(card.consensus.side) }}>{card.consensus.side}</b> ({card.consensus.score >= 0 ? '+' : ''}{card.consensus.score}) · {card.consensus.analystConsensus?.label}
      </div>
    );
  }
  if (card.kind === 'portfolio') {
    return (
      <div style={{ marginTop: 8, display: 'flex', gap: 12, background: '#0b1220', border: '1px solid #1f2937', borderRadius: 8, padding: '8px 12px', fontSize: 12 }}>
        <span>Value <b>${Number(card.totalValue ?? 0).toLocaleString()}</b></span>
        <span>P&L <b style={{ color: (card.totalPnl ?? 0) >= 0 ? '#22c55e' : '#ef4444' }}>${Number(card.totalPnl ?? 0).toLocaleString()}</b></span>
      </div>
    );
  }
  return null;
}

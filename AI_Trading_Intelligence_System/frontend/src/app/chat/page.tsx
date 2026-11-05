'use client';
// AUTO-DOCUMENTATION: logical comments: frontend/src/app/chat/page.tsx
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import { useState, useRef, useEffect } from 'react';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  model?: string;
  provider?: string;
  timestamp?: string;
}

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [useAgents, setUseAgents] = useState(false);
  const [useRag, setUseRag] = useState(false);
  const messagesEnd = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEnd.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const sendMessage = async () => {
    if (!input.trim() || loading) return;
    const userMsg: Message = { role: 'user', content: input };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const res = await fetch('/api/v1/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: userMsg.content,
          use_agents: useAgents,
          use_rag: useRag,
        }),
      });
      const data = await res.json();
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: data.response || data.final_result || data.answer || JSON.stringify(data),
        model: data.model,
        provider: data.provider,
        timestamp: data.timestamp,
      }]);
    } catch (e) {
      setMessages(prev => [...prev, { role: 'assistant', content: `Error: ${e}` }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: 'calc(100vh - 120px)' }}>
      <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '1rem' }}>AI Chat</h1>

      <div style={{
        display: 'flex', gap: '1rem', marginBottom: '1rem', padding: '0.75rem',
        background: 'var(--bg-card)', borderRadius: '8px', border: '1px solid var(--border)',
      }}>
        <label style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', cursor: 'pointer', fontSize: '0.85rem' }}>
          <input type="checkbox" checked={useAgents} onChange={e => setUseAgents(e.target.checked)} />
          Use Agents
        </label>
        <label style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', cursor: 'pointer', fontSize: '0.85rem' }}>
          <input type="checkbox" checked={useRag} onChange={e => setUseRag(e.target.checked)} />
          Use RAG
        </label>
      </div>

      <div style={{
        flex: 1, overflowY: 'auto', padding: '1rem', background: 'var(--bg-card)',
        borderRadius: '12px', border: '1px solid var(--border)', marginBottom: '1rem',
      }}>
        {messages.length === 0 && (
          <div style={{ textAlign: 'center', color: 'var(--text-secondary)', padding: '3rem' }}>
            Start a conversation with the AI Trading Intelligence System
          </div>
        )}
        {messages.map((msg, i) => (
          <div key={i} style={{
            padding: '0.75rem 1rem', marginBottom: '0.75rem', borderRadius: '8px',
            background: msg.role === 'user' ? 'var(--accent)' : 'var(--bg-secondary)',
            border: '1px solid var(--border)',
            marginLeft: msg.role === 'user' ? '20%' : '0',
            marginRight: msg.role === 'assistant' ? '20%' : '0',
          }}>
            <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: '0.25rem' }}>
              {msg.role === 'user' ? 'You' : `AI ${msg.model ? `(${msg.model})` : ''}`}
            </div>
            <div style={{ fontSize: '0.9rem', lineHeight: 1.6 }}>{msg.content}</div>
          </div>
        ))}
        {loading && (
          <div style={{ padding: '0.75rem', color: 'var(--text-secondary)', textAlign: 'center' }}>
            Thinking...
          </div>
        )}
        <div ref={messagesEnd} />
      </div>

      <div style={{ display: 'flex', gap: '0.5rem' }}>
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && sendMessage()}
          placeholder="Ask anything about trading, AI, or the system..."
          disabled={loading}
          style={{
            flex: 1, padding: '0.75rem 1rem', background: 'var(--bg-card)',
            border: '1px solid var(--border)', borderRadius: '8px',
            color: 'var(--text-primary)', fontSize: '0.9rem', outline: 'none',
          }}
        />
        <button
          onClick={sendMessage}
          disabled={loading || !input.trim()}
          style={{
            padding: '0.75rem 1.5rem', background: 'var(--accent)', color: 'white',
            border: 'none', borderRadius: '8px', cursor: 'pointer', fontWeight: 600,
          }}
        >
          Send
        </button>
      </div>
    </div>
  );
}

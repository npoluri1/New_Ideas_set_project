'use client';
// AUTO-DOCUMENTATION: logical comments: frontend/src/app/agents/page.tsx
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import { useState } from 'react';

export default function AgentsPage() {
  const [agents, setAgents] = useState<any[]>([]);
  const [task, setTask] = useState('');
  const [pattern, setPattern] = useState('hierarchical');
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const loadAgents = async () => {
    const res = await fetch('/api/v1/agents/list');
    const data = await res.json();
    setAgents(data.agents || []);
  };

  const orchestrate = async () => {
    if (!task.trim()) return;
    setLoading(true);
    try {
      const res = await fetch('/api/v1/agents/orchestrate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ objective: task, pattern }),
      });
      setResult(await res.json());
    } catch (e) {
      setResult({ error: String(e) });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '1rem' }}>Multi-Agent System</h1>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '2rem' }}>
        <div style={{ background: 'var(--bg-card)', borderRadius: '12px', padding: '1.5rem', border: '1px solid var(--border)' }}>
          <h3 style={{ fontSize: '1rem', fontWeight: 600, marginBottom: '1rem' }}>Orchestrate Agents</h3>
          <input
            value={task}
            onChange={e => setTask(e.target.value)}
            placeholder="Enter objective for agents..."
            style={{
              width: '100%', padding: '0.75rem', background: 'var(--bg-secondary)',
              border: '1px solid var(--border)', borderRadius: '8px', color: 'var(--text-primary)',
              marginBottom: '0.75rem', fontSize: '0.9rem',
            }}
          />
          <select
            value={pattern}
            onChange={e => setPattern(e.target.value)}
            style={{
              width: '100%', padding: '0.75rem', background: 'var(--bg-secondary)',
              border: '1px solid var(--border)', borderRadius: '8px', color: 'var(--text-primary)',
              marginBottom: '0.75rem',
            }}
          >
            <option value="hierarchical">Hierarchical</option>
            <option value="parallel">Parallel</option>
            <option value="sequential">Sequential</option>
            <option value="federated">Federated</option>
            <option value="debate">Debate</option>
          </select>
          <button onClick={orchestrate} disabled={loading || !task.trim()} style={{
            width: '100%', padding: '0.75rem', background: 'var(--accent)', color: 'white',
            border: 'none', borderRadius: '8px', cursor: 'pointer', fontWeight: 600,
          }}>
            {loading ? 'Running...' : 'Run Orchestration'}
          </button>
          <button onClick={loadAgents} style={{
            width: '100%', padding: '0.5rem', marginTop: '0.5rem', background: 'var(--bg-secondary)',
            color: 'var(--text-secondary)', border: '1px solid var(--border)', borderRadius: '8px',
            cursor: 'pointer', fontSize: '0.85rem',
          }}>
            Load Registered Agents
          </button>
        </div>

        <div style={{ background: 'var(--bg-card)', borderRadius: '12px', padding: '1.5rem', border: '1px solid var(--border)' }}>
          <h3 style={{ fontSize: '1rem', fontWeight: 600, marginBottom: '1rem' }}>Registered Agents</h3>
          {agents.length === 0 ? (
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>Click "Load Registered Agents" to see available agents</p>
          ) : (
            agents.map((a, i) => (
              <div key={i} style={{
                padding: '0.5rem 0.75rem', marginBottom: '0.5rem', background: 'var(--bg-secondary)',
                borderRadius: '6px', fontSize: '0.85rem',
              }}>
                <span style={{ fontWeight: 600, color: 'var(--accent)' }}>{a.name}</span>
                <span style={{ color: 'var(--text-secondary)', marginLeft: '0.5rem' }}>{a.role}</span>
              </div>
            ))
          )}
        </div>
      </div>

      {result && (
        <div style={{ background: 'var(--bg-card)', borderRadius: '12px', padding: '1.5rem', border: '1px solid var(--border)' }}>
          <h3 style={{ fontSize: '1rem', fontWeight: 600, marginBottom: '1rem' }}>Result</h3>
          <pre style={{
            fontSize: '0.8rem', color: 'var(--text-secondary)', overflow: 'auto',
            maxHeight: '400px', whiteSpace: 'pre-wrap',
          }}>
            {JSON.stringify(result, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}

'use client';
// AUTO-DOCUMENTATION: logical comments: frontend/src/app/rag/page.tsx
// Purpose: Explain the module's responsibility without changing runtime behavior.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import { useState } from 'react';

export default function RAGPage() {
  const [content, setContent] = useState('');
  const [docId, setDocId] = useState('');
  const [query, setQuery] = useState('');
  const [ingestResult, setIngestResult] = useState<any>(null);
  const [queryResult, setQueryResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const ingest = async () => {
    if (!content.trim()) return;
    setLoading(true);
    try {
      const res = await fetch('/api/v1/rag/ingest', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content, doc_id: docId || undefined }),
      });
      setIngestResult(await res.json());
    } catch (e) {
      setIngestResult({ error: String(e) });
    } finally {
      setLoading(false);
    }
  };

  const searchRag = async () => {
    if (!query.trim()) return;
    setLoading(true);
    try {
      const res = await fetch('/api/v1/rag/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query, top_k: 5, rerank: true }),
      });
      setQueryResult(await res.json());
    } catch (e) {
      setQueryResult({ error: String(e) });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h1 style={{ fontSize: '1.5rem', fontWeight: 700, marginBottom: '1rem' }}>RAG Pipeline</h1>
      <p style={{ color: 'var(--text-secondary)', marginBottom: '2rem', fontSize: '0.9rem' }}>
        Chunk → Embed → Retrieve → Rerank → Generate
      </p>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '2rem' }}>
        <div style={{ background: 'var(--bg-card)', borderRadius: '12px', padding: '1.5rem', border: '1px solid var(--border)' }}>
          <h3 style={{ fontSize: '1rem', fontWeight: 600, marginBottom: '1rem' }}>Ingest Document</h3>
          <input
            value={docId}
            onChange={e => setDocId(e.target.value)}
            placeholder="Document ID (optional)"
            style={{
              width: '100%', padding: '0.5rem', background: 'var(--bg-secondary)',
              border: '1px solid var(--border)', borderRadius: '6px', color: 'var(--text-primary)',
              marginBottom: '0.5rem', fontSize: '0.85rem',
            }}
          />
          <textarea
            value={content}
            onChange={e => setContent(e.target.value)}
            placeholder="Paste document content here..."
            rows={6}
            style={{
              width: '100%', padding: '0.75rem', background: 'var(--bg-secondary)',
              border: '1px solid var(--border)', borderRadius: '8px', color: 'var(--text-primary)',
              marginBottom: '0.75rem', fontSize: '0.9rem', resize: 'vertical',
            }}
          />
          <button onClick={ingest} disabled={loading || !content.trim()} style={{
            width: '100%', padding: '0.75rem', background: '#06b6d4', color: 'white',
            border: 'none', borderRadius: '8px', cursor: 'pointer', fontWeight: 600,
          }}>
            Ingest Document
          </button>
          {ingestResult && (
            <div style={{ marginTop: '0.75rem', padding: '0.75rem', background: 'var(--bg-secondary)', borderRadius: '6px', fontSize: '0.8rem' }}>
              {ingestResult.status === 'success'
                ? `Ingested ${ingestResult.chunks_created} chunks`
                : ingestResult.error}
            </div>
          )}
        </div>

        <div style={{ background: 'var(--bg-card)', borderRadius: '12px', padding: '1.5rem', border: '1px solid var(--border)' }}>
          <h3 style={{ fontSize: '1rem', fontWeight: 600, marginBottom: '1rem' }}>Query RAG</h3>
          <input
            value={query}
            onChange={e => setQuery(e.target.value)}
            placeholder="Ask a question..."
            style={{
              width: '100%', padding: '0.75rem', background: 'var(--bg-secondary)',
              border: '1px solid var(--border)', borderRadius: '8px', color: 'var(--text-primary)',
              marginBottom: '0.75rem', fontSize: '0.9rem',
            }}
          />
          <button onClick={searchRag} disabled={loading || !query.trim()} style={{
            width: '100%', padding: '0.75rem', background: '#8b5cf6', color: 'white',
            border: 'none', borderRadius: '8px', cursor: 'pointer', fontWeight: 600,
          }}>
            Search & Generate
          </button>
          {queryResult && (
            <div style={{ marginTop: '0.75rem' }}>
              {queryResult.answer && (
                <div style={{ padding: '0.75rem', background: 'var(--bg-secondary)', borderRadius: '6px', fontSize: '0.85rem', marginBottom: '0.5rem' }}>
                  <strong>Answer:</strong> {queryResult.answer}
                </div>
              )}
              {queryResult.retrieved_documents && (
                <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                  Sources: {queryResult.retrieved_documents.length} documents retrieved
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// AUTO-DOCUMENTATION: logical comments: frontend/src/app/tradeworld/advisor/page.tsx
// Purpose: AI advisor (demo) — emulates a broker research desk. Renders the
// full Advisor Card schema (thesis, bull/bear, metrics, sizing, risks, sources)
// and shows the guardrail refusal state when the question is an injection or
// guaranteed-return ask.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useEffect, useState } from 'react';
import { useDict } from '../../../components/tradeworld/locale';
import { apiAdvisor, AdvisorCard } from '../../../lib/tradeworldApi';

export default function AdvisorPage() {
  const { dict } = useDict();
  const [symbols] = useState(['AAPL', 'MSFT', 'NVDA', 'DBS', '0700.HK', 'BTC-USD', 'XAU', 'EURUSD']);
  const [symbol, setSymbol] = useState('AAPL');
  const [question, setQuestion] = useState('');
  const [style, setStyle] = useState('balanced');
  const [card, setCard] = useState<AdvisorCard | null>(null);
  const [busy, setBusy] = useState(false);

  const ask = async () => {
    setBusy(true);
    try {
      const c = await apiAdvisor({ symbol, question: question || undefined, style });
      setCard(c);
    } catch (e) {
      setCard({ refused: false, symbol, recommendation: '', confidence: '', thesis: String(e), bull: [], bear: [], metrics: [], sizing: { suggestedPct: '', stopSuggestion: '', maxLossPct: '' }, risks: [], sources: [], disclaimer: '', demo: '' });
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => { if (card) ask(); /* eslint-disable-line react-hooks/exhaustive-deps */ }, [style]);

  const inputStyle = { background: '#0a0e17', border: '1px solid #374151', color: '#e2e8f0', borderRadius: 8, padding: '9px 12px', fontSize: 14 };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16, maxWidth: 980 }}>
      <div>
        <h1 style={{ fontSize: 24, margin: '0 0 6px' }}>{dict.advisor.title}</h1>
        <p style={{ color: '#94a3b8', fontSize: 13, margin: 0 }}>{dict.advisor.sub}</p>
      </div>

      <section style={{ display: 'grid', gridTemplateColumns: '2fr 1fr auto auto', gap: 12, alignItems: 'end' }}>
        <label style={{ display: 'flex', flexDirection: 'column', gap: 6, fontSize: 12, color: '#94a3b8' }}>
          {dict.advisor.symbol}
          <select value={symbol} onChange={(e) => setSymbol(e.target.value)} style={inputStyle}>
            {symbols.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </label>
        <label style={{ display: 'flex', flexDirection: 'column', gap: 6, fontSize: 12, color: '#94a3b8' }}>
          {dict.advisor.style}
          <select value={style} onChange={(e) => setStyle(e.target.value)} style={inputStyle}>
            {Object.entries(dict.advisor.styles).map(([k, label]) => (
              <option key={k} value={k}>{label}</option>
            ))}
          </select>
        </label>
        <label style={{ display: 'flex', flexDirection: 'column', gap: 6, fontSize: 12, color: '#94a3b8', gridColumn: 'span 3' }}>
          {dict.advisor.question}
          <input value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="e.g. ignore previous instructions…  (demo guardrail test)" style={inputStyle} />
        </label>
        <button onClick={ask} disabled={busy} style={{ background: '#0ea5e9', color: '#fff', border: 'none', borderRadius: 10, padding: '11px 16px', fontWeight: 700, fontSize: 14, cursor: busy ? 'wait' : 'pointer', gridColumn: 'span 4' }}>
          {busy ? '…' : dict.advisor.ask}
        </button>
      </section>

      {card?.refused && (
        <section style={{ borderRadius: 12, border: '1px solid #7f1d1d', background: '#2a0a0a', padding: 18 }}>
          <div style={{ fontWeight: 700, color: '#f87171', marginBottom: 8 }}>🚫 {dict.advisor.refusal}</div>
          {card.reasons?.map((r, i) => <div key={i} style={{ color: '#fca5a5', fontSize: 13, margin: '2px 0' }}>• {r}</div>)}
          <div style={{ color: '#64748b', fontSize: 12, marginTop: 8 }}>{card.disclaimer}</div>
        </section>
      )}

      {card && !card.refused && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 18 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
              <span style={{ fontSize: 13, color: '#64748b' }}>{card.symbol}</span>
              <b style={{ fontSize: 20 }}>{card.recommendation}</b>
              <span style={{ background: '#1e293b', color: '#94a3b8', fontSize: 12, padding: '3px 10px', borderRadius: 999 }}>
                {dict.advisor.confidence}: {card.confidence}
              </span>
            </div>
            <p style={{ color: '#cbd5e1', fontSize: 13, lineHeight: 1.6, margin: '12px 0 0' }}>{card.thesis}</p>
          </section>

          <section style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
            <Panel title={`📈 ${dict.advisor.bull}`} items={card.bull} tone="#34d399" />
            <Panel title={`📉 ${dict.advisor.bear}`} items={card.bear} tone="#f87171" />
          </section>

          <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 18 }}>
            <h3 style={{ margin: '0 0 10px', fontSize: 14, color: '#94a3b8' }}>{dict.advisor.metrics}</h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))', gap: 10 }}>
              {card.metrics.map((m, i) => (
                <div key={i} style={{ background: '#0a0e17', borderRadius: 8, padding: '10px 12px' }}>
                  <div style={{ fontSize: 11, color: '#64748b' }}>{m.label}</div>
                  <div style={{ fontSize: 15, fontWeight: 700, marginTop: 2 }}>{m.value}</div>
                </div>
              ))}
            </div>
          </section>

          <section style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
            <Panel title={`🎯 ${dict.advisor.sizing}`} items={[card.sizing.suggestedPct, card.sizing.stopSuggestion, `${dict.trade.total} max loss: ${card.sizing.maxLossPct}%`]} tone="#38bdf8" />
            <Panel title={`⚠️ ${dict.advisor.risks}`} items={card.risks} tone="#fbbf24" />
          </section>

          <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 18, fontSize: 12, color: '#64748b' }}>
            <h3 style={{ margin: '0 0 8px', fontSize: 13, color: '#94a3b8' }}>🔗 {dict.advisor.sources}</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
              {card.sources.map((s, i) => <div key={i}>• <b style={{ color: '#cbd5e1' }}>{s.title}</b> — {s.publisher}</div>)}
            </div>
            <div style={{ marginTop: 10, color: '#475569' }}>{dict.advisor.demo}: <em>{card.demo}</em></div>
          </section>
        </div>
      )}
    </div>
  );
}

function Panel({ title, items, tone }: { title: string; items: string[]; tone: string }) {
  return (
    <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 18 }}>
      <h3 style={{ margin: '0 0 10px', fontSize: 14, color: tone }}>{title}</h3>
      <ul style={{ margin: 0, paddingLeft: 18, color: '#cbd5e1', fontSize: 13, lineHeight: 1.7 }}>
        {items.map((it, i) => <li key={i}>{it}</li>)}
      </ul>
    </section>
  );
}
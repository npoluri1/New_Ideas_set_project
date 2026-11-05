// AUTO-DOCUMENTATION: logical comments: frontend/src/app/tradeworld/learn/page.tsx
// Purpose: Learn — Trading Master Hub. Plain-English lessons, an inline glossary
// and a 3-question client-side quiz to confirm understanding.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useState } from 'react';
import { useDict } from '../../../components/tradeworld/locale';

export default function LearnPage() {
  const { dict } = useDict();
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [checked, setChecked] = useState(false);

  const q = dict.learn.q;
  const questions = [
    { question: q.q1, options: [q.a1, q.oa, dict.learn.lesson1], correct: q.a1 },
    { question: q.q2, options: [q.ob, q.oc, q.oa], correct: q.ob },
    { question: q.q3, options: [q.a3, q.oa, q.oc], correct: q.a3 },
  ];
  const score = questions.filter((_, i) => answers[i] === _.correct).length;

  const glossary = [
    ['Long', 'Buying an asset expecting its price to rise.'],
    ['Short', 'Selling an asset you expect to fall in price.'],
    ['Lot', 'The standard tradable quantity on an exchange.'],
    ['Bid/Ask', 'The best prices buyers and sellers are willing to transact at.'],
    ['Spread', 'The gap between bid and ask.'],
    ['Notional', 'Quantity × price — the monetary size of a trade.'],
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18, maxWidth: 860 }}>
      <div>
        <h1 style={{ fontSize: 24, margin: '0 0 6px' }}>{dict.learn.title}</h1>
        <p style={{ color: '#94a3b8', fontSize: 13, margin: 0 }}>{dict.learn.sub}</p>
      </div>

      <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 20 }}>
        <h2 style={{ fontSize: 16, margin: '0 0 10px', color: '#e2e8f0' }}>1. {dict.learn.lesson1} 📖</h2>
        <p style={{ color: '#cbd5e1', fontSize: 13, lineHeight: 1.7, margin: 0 }}>
          Trading is exchanging one asset for another with the expectation of profiting from price movement. When you <b>buy</b>,
          you hope the price rises; when you <b>sell</b>, you often expect it to fall. Every exchange applies rules — <b>lot sizes</b>
          standardise quantity and <b>ticks</b> set the smallest price step — so orders are uniform and liquid. Paper trading applies
          these same rules against simulated prices, with zero real money at risk.
        </p>
      </section>

      <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 20 }}>
        <h2 style={{ fontSize: 16, margin: '0 0 10px', color: '#e2e8f0' }}>2. {dict.learn.lesson2} 🧺</h2>
        <p style={{ color: '#cbd5e1', fontSize: 13, lineHeight: 1.7, margin: 0 }}>
          An ETF (exchange-traded fund) is a <b>basket of underlying securities</b> traded like a single stock. One purchase of an ETF
          gives you exposure to dozens or hundreds of companies in one go — which is why <b>diversification</b> is often cheaper and
          simpler than buying every company individually. VOO (S&P 500) and VWRA (global equities) are examples available in the paper
          trade desk.
        </p>
      </section>

      <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 20 }}>
        <h2 style={{ fontSize: 16, margin: '0 0 10px', color: '#e2e8f0' }}>📚 {dict.learn.glossary}</h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 10 }}>
          {glossary.map(([term, def]) => (
            <div key={term} style={{ background: '#0a0e17', borderRadius: 8, padding: '10px 12px' }}>
              <div style={{ fontSize: 13, fontWeight: 700, color: '#38bdf8' }}>{term}</div>
              <div style={{ fontSize: 12, color: '#94a3b8', marginTop: 2 }}>{def}</div>
            </div>
          ))}
        </div>
      </section>

      <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 20 }}>
        <h2 style={{ fontSize: 16, margin: '0 0 6px', color: '#e2e8f0' }}>🎓 {dict.learn.quiz}</h2>
        <p style={{ color: '#64748b', fontSize: 12, margin: '0 0 14px' }}>{dict.learn.quizHint}</p>
        {questions.map((it, i) => (
          <div key={i} style={{ marginBottom: 14 }}>
            <div style={{ fontSize: 13, fontWeight: 600, color: '#e2e8f0', marginBottom: 6 }}>{i + 1}. {it.question}</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
              {it.options.map((opt) => {
                const selected = answers[i] === opt;
                const reveal = checked && opt === it.correct;
                const wrong = checked && selected && opt !== it.correct;
                return (
                  <button key={opt} onClick={() => setAnswers((a) => ({ ...a, [i]: opt }))}
                    style={{
                      textAlign: 'left', fontSize: 13, borderRadius: 8, padding: '9px 12px', cursor: 'pointer',
                      background: reveal ? '#052e16' : wrong ? '#2a0a0a' : selected ? '#1e293b' : '#0a0e17',
                      border: `1px solid ${reveal ? '#166534' : wrong ? '#7f1d1d' : selected ? '#475569' : '#1f2937'}`,
                      color: reveal ? '#4ade80' : wrong ? '#f87171' : '#cbd5e1',
                    }}
                  >
                    {opt}
                  </button>
                );
              })}
            </div>
          </div>
        ))}
        {checked && (
          <div style={{ fontSize: 14, fontWeight: 700, margin: '10px 0', color: score === 3 ? '#4ade80' : '#fbbf24' }}>
            {score === 3 ? dict.learn.correct : dict.learn.wrong} ({score}/3)
          </div>
        )}
        <button onClick={() => setChecked(true)} style={{ background: '#0ea5e9', color: '#fff', border: 'none', borderRadius: 10, padding: '10px 16px', fontWeight: 700, fontSize: 13, cursor: 'pointer' }}>
          {dict.learn.quiz} ✓
        </button>
      </section>
    </div>
  );
}
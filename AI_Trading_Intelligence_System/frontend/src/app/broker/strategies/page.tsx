// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/strategies/page.tsx
// Purpose: Options strategy lab — pick a multi-leg strategy and symbol, see max profit/loss,
// breakevens, margin, legs and the expiry P&L payoff table (moomoo strategy builder style).
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useCallback, useEffect, useState } from 'react';
import {
  apiGetStrategies, apiAnalyzeStrategy, apiSuggestStrategy,
  StrategyMeta, StrategyAnalysis, fmtMoney,
} from '../../../lib/brokerApi';

export default function StrategiesPage() {
  const [catalog, setCatalog] = useState<StrategyMeta[]>([]);
  const [strategy, setStrategy] = useState('covered_call');
  const [symbol, setSymbol] = useState('AAPL');
  const [result, setResult] = useState<StrategyAnalysis | null>(null);
  const [suggestion, setSuggestion] = useState<string>('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    apiGetStrategies().then((r) => setCatalog(r.strategies)).catch(() => {});
  }, []);

  const analyze = useCallback(async () => {
    setBusy(true);
    setError('');
    try {
      const r = await apiAnalyzeStrategy({ strategy, symbol: symbol.toUpperCase() });
      setResult(r);
    } catch (e) {
      setError(String(e));
      setResult(null);
    } finally {
      setBusy(false);
    }
  }, [strategy, symbol]);

  const suggest = useCallback(async () => {
    try {
      const r = await apiSuggestStrategy(symbol.toUpperCase());
      setSuggestion(JSON.stringify(r, null, 2));
    } catch {
      setSuggestion('');
    }
  }, [symbol]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div>
        <h1 style={{ fontSize: 22, margin: 0 }}>Options Strategy Lab 🧪</h1>
        <p style={{ color: '#94a3b8', fontSize: 12, margin: 0 }}>
          Build multi-leg options strategies with full P&L profiles — simulated from the synthetic chain.
        </p>
      </div>

      <div style={{ display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
        <select value={strategy} onChange={(e) => setStrategy(e.target.value)}
          style={{ background: '#0f172a', border: '1px solid #334155', borderRadius: 8, color: '#e2e8f0', padding: '10px 12px', fontSize: 13 }}>
          {catalog.map((s) => <option key={s.id} value={s.id}>{s.name} ({s.bias} · {s.risk})</option>)}
        </select>
        <input value={symbol} onChange={(e) => setSymbol(e.target.value.toUpperCase())} placeholder="Symbol"
          style={{ width: 120, background: '#0f172a', border: '1px solid #334155', borderRadius: 8, color: '#e2e8f0', padding: '10px 12px', fontSize: 13 }} />
        <button onClick={analyze} disabled={busy}
          style={{ background: busy ? '#1e293b' : '#2563eb', border: 'none', color: '#fff', borderRadius: 8, padding: '10px 18px', fontSize: 13, cursor: busy ? 'default' : 'pointer' }}>
          {busy ? 'Analyzing…' : 'Analyze'}
        </button>
        <button onClick={suggest}
          style={{ background: '#1e293b', border: '1px solid #334155', color: '#cbd5e1', borderRadius: 8, padding: '10px 18px', fontSize: 13, cursor: 'pointer' }}>
          🤖 Suggest for {symbol || 'symbol'}
        </button>
      </div>

      {catalog.length > 0 && (
        <div style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 14 }}>
          <div style={{ fontSize: 12, color: '#64748b', marginBottom: 8 }}>
            {catalog.find((s) => s.id === strategy)?.description}
          </div>
          <div style={{ fontSize: 11, color: '#94a3b8' }}>
            Bias: {catalog.find((s) => s.id === strategy)?.bias} · Risk: {catalog.find((s) => s.id === strategy)?.risk}
          </div>
        </div>
      )}

      {error && <p style={{ color: '#ef4444', fontSize: 13 }}>{error}</p>}

      {result && (
        <>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: 10 }}>
            {[
              { label: 'Max profit', value: result.maxProfitUnlimited ? 'Unlimited' : fmtMoney(result.maxProfit ?? 0), color: '#22c55e' },
              { label: 'Max loss', value: fmtMoney(result.maxLoss), color: '#ef4444' },
              { label: 'Breakevens', value: result.breakevenPoints.map((b) => b.toFixed(2)).join(' / ') || '—', color: '#e2e8f0' },
              { label: 'Net premium', value: fmtMoney(result.netPremium), color: '#93c5fd' },
              { label: 'Margin required', value: fmtMoney(result.marginRequired), color: '#f59e0b' },
              { label: 'Risk / reward', value: result.riskRewardRatio ? `${result.riskRewardRatio}x` : '—', color: '#a78bfa' },
            ].map((c) => (
              <div key={c.label} style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 14 }}>
                <div style={{ fontSize: 11, color: '#64748b', marginBottom: 4 }}>{c.label}</div>
                <div style={{ fontSize: 17, fontWeight: 700, color: c.color }}>{c.value}</div>
              </div>
            ))}
          </div>

          <div style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 16 }}>
            <h3 style={{ margin: '0 0 10px', fontSize: 14 }}>Legs</h3>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
              <thead>
                <tr style={{ color: '#64748b', textAlign: 'left' }}>
                  {['Side', 'Option', 'Strike', 'Premium/share', 'Notional/contract'].map((h) => (
                    <th key={h} style={{ padding: '6px 10px', borderBottom: '1px solid #1f2937' }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {result.legs.map((l, i) => (
                  <tr key={i}>
                    <td style={{ padding: '6px 10px', color: l.side === 'BUY' ? '#22c55e' : l.side === 'SELL' ? '#ef4444' : '#93c5fd' }}>{l.side}</td>
                    <td style={{ padding: '6px 10px' }}>{l.option}</td>
                    <td style={{ padding: '6px 10px' }}>{l.strike}</td>
                    <td style={{ padding: '6px 10px' }}>{fmtMoney(l.premiumPerShare)}</td>
                    <td style={{ padding: '6px 10px' }}>{fmtMoney(l.premiumPerShare * 100)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 16 }}>
            <h3 style={{ margin: '0 0 10px', fontSize: 14 }}>P&L at expiry</h3>
            <div style={{ display: 'flex', alignItems: 'flex-end', gap: 2, height: 140, overflowX: 'auto' }}>
              {result.pnlAtExpiry.map((p) => (
                <div key={p.price} title={`${p.price}: ${fmtMoney(p.pnl)}`}
                  style={{ flex: 1, minWidth: 8, height: `${Math.min(100, Math.abs(p.pnl) / (result.maxLoss || 1) * 80)}%`,
                    background: p.pnl >= 0 ? '#22c55e' : '#ef4444', opacity: 0.85, borderRadius: 2 }} />
              ))}
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10, color: '#64748b', marginTop: 4 }}>
              <span>{result.pnlAtExpiry[0]?.price?.toFixed(0)}</span>
              <span>Underlying: {result.underlying} {result.currency}</span>
              <span>{result.pnlAtExpiry[result.pnlAtExpiry.length - 1]?.price?.toFixed(0)}</span>
            </div>
          </div>
        </>
      )}

      {suggestion && (
        <pre style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#0f172a', padding: 14, fontSize: 12, color: '#93c5fd', overflowX: 'auto' }}>
          {suggestion}
        </pre>
      )}
    </div>
  );
}

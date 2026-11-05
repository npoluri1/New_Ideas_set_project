// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/quant/page.tsx
// Purpose: Quant Lab — Monte Carlo portfolio risk (3 scenarios), Kelly position sizing,
// and stat-arb pairs scanner. The heavy-quant desk surface (10k-path simulation,
// drawdown distributions, margin-call probability, z-score/half-life pairs).
// Execution guide: loaders first, then the three sections.
'use client';
import { useCallback, useEffect, useState } from 'react';
import {
  apiGetMonteCarlo, apiGetKelly, apiGetPairs,
  MonteCarloResult, KellyResult, PairProfile,
} from '../../../lib/brokerApi';
import { fmtMoney, pnlColor } from '../../../lib/brokerApi';

const SC_COLOR: Record<string, string> = { calm: '#22c55e', normal: '#93c5fd', crisis: '#ef4444' };

export default function QuantLabPage() {
  const [mc, setMc] = useState<MonteCarloResult | null>(null);
  const [kelly, setKelly] = useState<KellyResult | null>(null);
  const [pairs, setPairs] = useState<PairProfile[]>([]);
  const [paths, setPaths] = useState(10000);
  const [winRate, setWinRate] = useState(0.55);
  const [running, setRunning] = useState(false);
  const [pairsMeta, setPairsMeta] = useState<{ scanned: number; tradable: number }>({ scanned: 0, tradable: 0 });

  const load = useCallback(() => {
    setRunning(true);
    Promise.all([
      apiGetMonteCarlo(paths, 10),
      apiGetKelly(winRate, 1.8, 1.0),
      apiGetPairs(10).catch(() => null),
    ])
      .then(([m, k, p]) => {
        setMc(m); setKelly(k);
        if (p) { setPairs(p.pairs); setPairsMeta({ scanned: p.scannedPairs, tradable: p.tradableCount }); }
        setRunning(false);
      })
      .catch(() => setRunning(false));
  }, [paths, winRate]);

  useEffect(() => { load(); }, []); // initial load only; user re-runs with controls

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 10 }}>
        <div>
          <h1 style={{ fontSize: 22, margin: 0 }}>Quant Lab 🧮</h1>
          <p style={{ color: '#94a3b8', fontSize: 12, margin: 0 }}>
            Monte Carlo risk (10k paths), Kelly sizing and stat-arb pairs — professional desk quant, paper only.
          </p>
        </div>
        <button onClick={load} disabled={running}
          style={{ background: running ? '#1e293b' : '#2563eb', border: 'none', color: '#fff', borderRadius: 8, padding: '10px 20px', fontSize: 13, cursor: running ? 'default' : 'pointer' }}>
          {running ? 'Simulating…' : '▶ Run All'}
        </button>
      </div>

      {/* ── Monte Carlo ─────────────────────────────────────────────────── */}
      <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 16 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12, flexWrap: 'wrap', gap: 8 }}>
          <h3 style={{ margin: 0, fontSize: 14 }}>🎲 Monte Carlo — {mc ? `${mc.paths.toLocaleString()} paths × ${mc.horizonDays}d` : '…'}</h3>
          <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
            {[2000, 10000, 25000].map((p) => (
              <button key={p} onClick={() => setPaths(p)}
                style={{ background: paths === p ? '#1e3a5f' : '#1e293b', border: '1px solid #334155', color: paths === p ? '#93c5fd' : '#cbd5e1', borderRadius: 6, padding: '4px 10px', fontSize: 11, cursor: 'pointer' }}>
                {p.toLocaleString()}
              </button>
            ))}
          </div>
        </div>
        {mc && (
          <>
            <div style={{ fontSize: 11, color: '#64748b', marginBottom: 10 }}>
              Portfolio {fmtMoney(mc.portfolio.marketValueUsd)} · {mc.portfolio.positions} positions · margin-call level {fmtMoney(mc.marginCallLevel)}
              {mc.latencyMs != null && ` · computed in ${mc.latencyMs} ms (${mc.engine === 'numpy-vectorized-covariance' ? 'full covariance' : '1-factor'})`}
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 10 }}>
              {Object.entries(mc.scenarios).map(([name, s]) => (
                <div key={name} style={{ borderRadius: 10, background: '#0f172a', border: '1px solid #1f2937', padding: 14 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
                    <span style={{ fontSize: 12, fontWeight: 700, color: SC_COLOR[name] ?? '#e2e8f0', textTransform: 'uppercase' }}>{name}</span>
                    <span style={{ fontSize: 11, color: pnlColor(s.expectedReturnPct) }}>{s.expectedReturnPct >= 0 ? '+' : ''}{s.expectedReturnPct}% E[ret]</span>
                  </div>
                  <McRow k="VaR 95%" v={`${s.var95Pct}% (${fmtMoney(s.var95)})`} />
                  <McRow k="VaR 99%" v={fmtMoney(s.var99)} />
                  <McRow k="CVaR 95%" v={`${s.cvar95 !== undefined ? fmtMoney(s.cvar95) : '—'}`} />
                  <McRow k="Max DD (median)" v={`${s.maxDrawdownMedian}%`} />
                  <McRow k="Max DD (p95)" v={`${s.maxDrawdownP95}%`} />
                  <McRow k="Margin-call prob" v={`${(s.marginCallProb * 100).toFixed(2)}%`}
                    vColor={s.marginCallProb > 0.05 ? '#ef4444' : s.marginCallProb > 0.01 ? '#eab308' : '#22c55e'} />
                  {s.portfolioVolDailyPct != null && <McRow k="Port. vol (daily)" v={`${s.portfolioVolDailyPct}%`} />}
                  {s.diversificationRatio != null && <McRow k="Diversification" v={`${s.diversificationRatio}×`} />}
                </div>
              ))}
            </div>

            {/* Purpose: Tail-risk decomposition — which names drive the portfolio's tail (leave-one-out CVaR). */}
            {mc.tailRiskContributions && mc.tailRiskContributions.length > 0 && (
              <div style={{ marginTop: 14 }}>
                <div style={{ fontSize: 12, fontWeight: 700, color: '#94a3b8', marginBottom: 6 }}>Tail-risk contributions (crisis CVaR, leave-one-out)</div>
                {mc.tailRiskContributions.slice(0, 5).map((x) => {
                  const top = mc.tailRiskContributions![0];
                  const denom = Math.abs(top.cvarContributionPct) || 1;
                  const width = Math.max(4, Math.abs(x.cvarContributionPct) / denom * 100);
                  return (
                    <div key={x.symbol} style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 4 }}>
                      <span style={{ width: 90, fontSize: 12, fontWeight: 600 }}>{x.symbol}</span>
                      <div style={{ flex: 1, height: 10, background: '#0f172a', borderRadius: 5, overflow: 'hidden' }}>
                        <div style={{ width: `${width}%`, height: '100%', background: x.cvarContributionUsd >= 0 ? '#ef4444' : '#22c55e', opacity: 0.8 }} />
                      </div>
                      <span style={{ width: 110, textAlign: 'right', fontSize: 12, color: x.cvarContributionUsd >= 0 ? '#ef4444' : '#22c55e' }}>
                        {x.cvarContributionUsd >= 0 ? '+' : ''}{fmtMoney(x.cvarContributionUsd)} ({x.cvarContributionPct}%)
                      </span>
                    </div>
                  );
                })}
                <div style={{ fontSize: 10.5, color: '#64748b', marginTop: 4 }}>
                  Red = adds tail risk · green = diversifies it away.
                </div>
              </div>
            )}
          </>
        )}
      </section>

      {/* ── Kelly ─────────────────────────────────────────────────────── */}
      <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 16 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12, flexWrap: 'wrap', gap: 8 }}>
          <h3 style={{ margin: 0, fontSize: 14 }}>📐 Kelly position sizing</h3>
          <label style={{ fontSize: 12, color: '#94a3b8', display: 'flex', gap: 8, alignItems: 'center' }}>
            Win rate {Math.round(winRate * 100)}%
            <input type="range" min="30" max="80" value={Math.round(winRate * 100)}
              onChange={(e) => setWinRate(Number(e.target.value) / 100)} />
          </label>
        </div>
        {kelly && (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(150px, 1fr))', gap: 10 }}>
            <KV k="Kelly f*" v={kelly.kellyFraction.toFixed(3)} />
            <KV k="Half-Kelly (recommended)" v={kelly.fractions.half.toFixed(3)} color="#93c5fd" />
            <KV k="Quarter-Kelly" v={kelly.fractions.quarter.toFixed(3)} />
            <KV k="Half-Kelly size" v={fmtMoney(kelly.positionSizesUsd.half)} color="#22c55e" />
            <KV k="Payoff ratio" v={kelly.payoffRatio.toFixed(2)} />
            <KV k="Verdict" v={kelly.verdict} color={kelly.kellyFraction <= 0 ? '#ef4444' : '#22c55e'} />
          </div>
        )}
      </section>

      {/* ── Pairs ─────────────────────────────────────────────────────── */}
      <section style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 16 }}>
        <h3 style={{ margin: '0 0 12px', fontSize: 14 }}>
          👯 Stat-arb pairs — {pairsMeta.tradable} tradable of {pairsMeta.scanned} scanned
        </h3>
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 12.5 }}>
            <thead>
              <tr style={{ color: '#64748b', textAlign: 'left' }}>
                {['Pair', 'Sector', 'Corr', 'β', 'z-score', 'Half-life', 'Signal', 'Quality'].map((h) => (
                  <th key={h} style={{ padding: '6px 10px', borderBottom: '1px solid #1f2937' }}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {pairs.map((p) => (
                <tr key={p.pair} style={{ borderBottom: '1px solid #1f293733' }}>
                  <td style={{ padding: '6px 10px', fontWeight: 700 }}>{p.pair}</td>
                  <td style={{ padding: '6px 10px', color: '#94a3b8' }}>{p.sector ?? '—'}</td>
                  <td style={{ padding: '6px 10px', color: p.correlation >= 0 ? '#22c55e' : '#ef4444' }}>{p.correlation.toFixed(2)}</td>
                  <td style={{ padding: '6px 10px' }}>{p.beta.toFixed(2)}</td>
                  <td style={{ padding: '6px 10px', fontWeight: 700, color: Math.abs(p.zScore) >= 2 ? '#f59e0b' : '#cbd5e1' }}>{p.zScore >= 0 ? '+' : ''}{p.zScore.toFixed(2)}</td>
                  <td style={{ padding: '6px 10px' }}>{p.halfLifeDays}d</td>
                  <td style={{ padding: '6px 10px', color: p.signal !== 'NONE' ? '#93c5fd' : '#64748b', fontWeight: 600 }}>{p.signal}</td>
                  <td style={{ padding: '6px 10px' }}>{p.quality.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p style={{ fontSize: 11, color: '#64748b', marginBottom: 0 }}>
          Spread = A − β·B z-scored over 30 sessions; half-life from AR(1). Entry |z| ≥ 2.0, exit |z| ≤ 0.5. Simulated data.
        </p>
      </section>
    </div>
  );
}

function McRow({ k, v, vColor }: { k: string; v: string; vColor?: string }) {
  return (
    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 12, padding: '3px 0' }}>
      <span style={{ color: '#64748b' }}>{k}</span>
      <span style={{ color: vColor ?? '#e2e8f0', fontWeight: 600 }}>{v}</span>
    </div>
  );
}

function KV({ k, v, color }: { k: string; v: string; color?: string }) {
  return (
    <div style={{ borderRadius: 10, background: '#0f172a', border: '1px solid #1f2937', padding: 12 }}>
      <div style={{ fontSize: 10.5, color: '#64748b', marginBottom: 4, textTransform: 'uppercase' }}>{k}</div>
      <div style={{ fontSize: 16, fontWeight: 800, color: color ?? '#e2e8f0' }}>{v}</div>
    </div>
  );
}

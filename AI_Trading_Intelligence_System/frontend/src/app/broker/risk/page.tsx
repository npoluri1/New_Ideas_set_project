// AUTO-DOCUMENTATION: logical comments: frontend/src/app/broker/risk/page.tsx
// Purpose: Risk Lab — VaR, expected shortfall, beta, stress scenarios and concentration
// (IBKR RiskLab style) with a weighted risk-score ribbon.
// Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
'use client';
import { useCallback, useEffect, useState } from 'react';
import { apiGetRiskReport, RiskReport, fmtMoney, pnlColor } from '../../../lib/brokerApi';

const bandColor = (band: string) => (band === 'LOW' ? '#22c55e' : band === 'MODERATE' ? '#eab308' : '#ef4444');

export default function RiskPage() {
  const [report, setReport] = useState<RiskReport | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(() => {
    setLoading(true);
    apiGetRiskReport().then((r) => { setReport(r); setLoading(false); }).catch(() => setLoading(false));
  }, []);

  useEffect(load, [load]);

  if (loading) return <p style={{ color: '#64748b' }}>Computing risk report…</p>;
  if (!report) return <p style={{ color: '#ef4444' }}>Risk report unavailable — is the backend running?</p>;

  const sevColor = (s: string) => (s === 'SEVERE' ? '#ef4444' : s === 'MODERATE' ? '#eab308' : '#22c55e');

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h1 style={{ fontSize: 22, margin: 0 }}>Risk Lab ⚠️</h1>
          <p style={{ color: '#94a3b8', fontSize: 12, margin: 0 }}>
            Portfolio VaR, expected shortfall, beta, stress testing and concentration — paper account.
          </p>
        </div>
        <button onClick={load}
          style={{ background: '#1e293b', border: '1px solid #334155', color: '#cbd5e1', borderRadius: 8, padding: '8px 14px', fontSize: 12, cursor: 'pointer' }}>
          ↻ Recompute
        </button>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(170px, 1fr))', gap: 10 }}>
        <div style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 14 }}>
          <div style={{ fontSize: 11, color: '#64748b', marginBottom: 4 }}>Risk score</div>
          <div style={{ fontSize: 26, fontWeight: 700, color: bandColor(report.riskBand) }}>{report.riskScore}</div>
          <div style={{ fontSize: 11, color: bandColor(report.riskBand) }}>{report.riskBand} risk</div>
        </div>
        <div style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 14 }}>
          <div style={{ fontSize: 11, color: '#64748b', marginBottom: 4 }}>
            VaR ({(report.var.confidence ?? 0.95) * 100}% · {report.var.horizonDays ?? 1}d)
          </div>
          <div style={{ fontSize: 20, fontWeight: 700, color: '#ef4444' }}>{fmtMoney(Math.abs(report.var.varAmount ?? 0))}</div>
          <div style={{ fontSize: 11, color: '#64748b' }}>{(report.var.varPct ?? 0).toFixed(2)}% of portfolio</div>
        </div>
        <div style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 14 }}>
          <div style={{ fontSize: 11, color: '#64748b', marginBottom: 4 }}>Portfolio beta</div>
          <div style={{ fontSize: 20, fontWeight: 700, color: pnlColor(report.beta?.beta ?? 0) }}>{(report.beta?.beta ?? 0).toFixed(2)}</div>
          <div style={{ fontSize: 11, color: '#64748b' }}>vs market benchmark</div>
        </div>
        <div style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 14 }}>
          <div style={{ fontSize: 11, color: '#64748b', marginBottom: 4 }}>Concentration</div>
          <div style={{ fontSize: 20, fontWeight: 700, color: bandColor(report.concentration?.classification === 'HIGH' ? 'HIGH' : report.concentration?.classification === 'LOW' ? 'LOW' : 'MODERATE') }}>
            {report.concentration?.classification ?? '—'}
          </div>
          <div style={{ fontSize: 11, color: '#64748b' }}>Herfindahl index</div>
        </div>
      </div>

      <div style={{ borderRadius: 12, border: '1px solid #1f2937', background: '#111827', padding: 16 }}>
        <h3 style={{ margin: '0 0 12px', fontSize: 14 }}>Stress scenarios</h3>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
          {(report.stress?.scenarios ?? []).map((s) => (
            <div key={s.id} style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '10px 12px', borderRadius: 8, background: '#0f172a', border: '1px solid #1f2937' }}>
              <span style={{ fontSize: 10, color: sevColor(s.severity), border: `1px solid ${sevColor(s.severity)}44`, borderRadius: 999, padding: '2px 10px', whiteSpace: 'nowrap' }}>
                {s.severity}
              </span>
              <div style={{ flex: 1 }}>
                <div style={{ fontSize: 13, fontWeight: 600 }}>{s.name}</div>
                <div style={{ fontSize: 11, color: '#64748b' }}>{s.description}</div>
                {s.hedge && <div style={{ fontSize: 11, color: '#93c5fd', marginTop: 2 }}>Hedge: {s.hedge}</div>}
              </div>
              <div style={{ fontSize: 15, fontWeight: 700, color: pnlColor(s.impactPct), whiteSpace: 'nowrap' }}>
                {s.impactPct >= 0 ? '+' : ''}{s.impactPct?.toFixed(1)}%
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

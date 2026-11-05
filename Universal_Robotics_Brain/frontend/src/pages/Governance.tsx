import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  ScatterChart, Scatter, ZAxis,
} from 'recharts';
import {
  Shield, AlertTriangle, Eye, Lock, GitBranch, Layers, Server, Activity,
  ChevronRight, CheckCircle2, XCircle, Cpu, Globe, FileCheck, Gauge,
} from 'lucide-react';
import { apiPost } from '../api/client';
import IndustryPageShell, { GovernanceScene } from '../components/IndustryPageShell';

const NEON = ['#00ff88', '#00bbff', '#ff8800', '#a855f7', '#ff3366', '#00ffff'];
const G = 'rgba(15,18,32,0.72)';
const B = 'rgba(255,136,0,0.25)';
const Glass = ({ children, accent = B, style = {} }: any) => (
  <div style={{ background: G, backdropFilter: 'blur(14px)', border: `1px solid ${accent}`, borderRadius: 14, padding: 14, ...style }}>
    {children}
  </div>
);

const TIERS = [
  { id: 'tier_1', label: 'Tier 1', sub: 'Resource-Constrained', color: '#00ff88' },
  { id: 'tier_2', label: 'Tier 2', sub: 'Growth/Scaling', color: '#00bbff' },
  { id: 'tier_3', label: 'Tier 3', sub: 'Regulated/Enterprise', color: '#a855f7' },
];

export default function Governance() {
  const [data, setData] = useState<any>(null);
  const [tier, setTier] = useState('tier_3');

  const load = async () => {
    const r = await apiPost('/api/v1/tech/governance/risk-register', { org_tier: tier, horizon_days: 30 });
    setData(r?.result ?? r);
  };
  useEffect(() => { load(); }, [tier]);
  useEffect(() => { const id = setInterval(load, 16000); return () => clearInterval(id); }, [tier]);

  const r = data || {};
  const td = r.tier_definition ?? { min_controls: 0, automation_pct: 0, budget_usd_pm: 0 };
  const risks: any[] = r.risk_register ?? [];
  const controls: any[] = r.controls ?? [];
  const obs = r.observability_plane ?? {};
  const compl: any = r.compliance ?? {};
  const deploy = r.deployment_readiness ?? {};
  const risksScatter = risks.map((r: any) => ({
    inherent: r.inherent_score,
    residual: r.residual_score_after_controls,
    controls: r.control_count,
    cat: r.category
  }));

  return (
    <IndustryPageShell
      industryId="governance"
      industryLabel="AI Governance"
      themeColor="#a855f7"
      title="URB AiGov.Runtime · Risk Register + Tier-3 Controls"
      subtitle="Runtime AI Governance framework · graduated controls per org capacity"
      Scene3D={GovernanceScene}
    >
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <Glass accent="rgba(168,85,247,0.45)" style={{ marginBottom: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <Shield size={26} color="#a855f7" />
              <div>
                <h1 style={{ margin: 0, fontSize: 20, color: '#fff' }}>URB AiGov.Runtime · Risk Register + Tier-3 Controls</h1>
                <div style={{ fontSize: 11, fontFamily: 'monospace', color: '#a855f7' }}>
                  Runtime AI Governance framework · {td.name || tier} · graduated controls per org capacity
                </div>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 6 }}>
              {TIERS.map(t => (
                <button key={t.id} onClick={() => setTier(t.id)} style={{
                  padding: '8px 14px', borderRadius: 10, cursor: 'pointer',
                  background: tier === t.id ? `${t.color}25` : '#0a0e1a',
                  color: tier === t.id ? t.color : '#888',
                  border: `1px solid ${tier === t.id ? t.color : '#222'}`, fontFamily: 'monospace'
                }}>
                  <div style={{ fontSize: 12, fontWeight: 700 }}>{t.label}</div>
                  <div style={{ fontSize: 9 }}>{t.sub}</div>
                </button>
              ))}
            </div>
          </div>
        </Glass>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: 10, marginBottom: 12 }}>
          <Glass accent="rgba(168,85,247,0.3)"><div style={{ fontSize: 10, color: '#666' }}>MIN CONTROLS</div><div style={{ fontSize: 22, color: '#a855f7', fontWeight: 700 }}>{td.min_controls}</div><div style={{ fontSize: 9, color: '#444' }}>baseline for tier</div></Glass>
          <Glass accent="rgba(0,255,136,0.3)"><div style={{ fontSize: 10, color: '#666' }}>AUTOMATION</div><div style={{ fontSize: 22, color: '#00ff88', fontWeight: 700 }}>{td.automation_pct?.toFixed(0)}%</div><div style={{ fontSize: 9, color: '#444' }}>of controls</div></Glass>
          <Glass accent="rgba(255,136,0,0.3)"><div style={{ fontSize: 10, color: '#666' }}>GUARDRAILS $/MO</div><div style={{ fontSize: 22, color: '#ff8800', fontWeight: 700 }}>${td.budget_usd_pm?.toLocaleString()}</div><div style={{ fontSize: 9, color: '#444' }}>enforcement budget</div></Glass>
          <Glass accent="rgba(0,187,255,0.3)"><div style={{ fontSize: 10, color: '#666' }}>PASSED TODAY</div><div style={{ fontSize: 22, color: '#00bbff', fontWeight: 700 }}>{(r.controls_passed_today ?? 0).toLocaleString()}</div><div style={{ fontSize: 9, color: '#444' }}>control checks</div></Glass>
          <Glass accent="rgba(255,51,102,0.3)"><div style={{ fontSize: 10, color: '#666' }}>VIOLATIONS 24H</div><div style={{ fontSize: 22, color: obs.policy_violations_24h > 5 ? '#ff3366' : '#00ff88', fontWeight: 700 }}>{obs.policy_violations_24h}</div><div style={{ fontSize: 9, color: '#444' }}>policy engine</div></Glass>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1.4fr 1fr', gap: 12, marginBottom: 12 }}>
          <Glass>
            <div style={{ fontSize: 11, color: '#ff8800', fontFamily: 'monospace', marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}>
              <AlertTriangle size={14} /> RISK REGISTER (Inherent vs Residual)
            </div>
            <div style={{ height: 240 }}>
              <ResponsiveContainer>
                <ScatterChart>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                  <XAxis type="number" dataKey="inherent" name="Inherent" stroke="#444" tick={{ fontSize: 9 }} domain={[0, 1]} />
                  <YAxis type="number" dataKey="residual" name="Residual" stroke="#444" tick={{ fontSize: 9 }} domain={[0, 1]} />
                  <ZAxis type="number" dataKey="controls" range={[40, 220]} />
                  <Tooltip contentStyle={{ background: '#0a0e1a', border: `1px solid ${B}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} cursor={{ strokeDasharray: '3 3' }} />
                  <Scatter data={risksScatter} fill="#ff3366" shape={(props: any) => {
                    const idx = (props.payloadIndex ?? 0) % NEON.length;
                    return <circle cx={props.cx} cy={props.cy} r={props.r ?? 5} fill={NEON[idx]} />;
                  }} />
                </ScatterChart>
              </ResponsiveContainer>
            </div>
            <div style={{ fontSize: 10, color: '#666', fontFamily: 'monospace' }}>Y = residual after controls → ideal trend toward 0. X = inherent (inherent risk) → larger bubble = more controls.</div>
          </Glass>

          <Glass>
            <div style={{ fontSize: 11, color: '#00bbff', fontFamily: 'monospace', marginBottom: 8 }}>CONTROL ENFORCEMENT POINTS</div>
            <div style={{ height: 200, display: 'grid', gap: 4, overflowY: 'auto' }}>
              {controls.map((c, i) => (
                <div key={c.id} style={{
                  background: 'rgba(0,0,0,0.3)', borderLeft: `4px solid ${c.automated ? '#00ff88' : '#ff8800'}`,
                  borderRadius: 6, padding: 8, fontFamily: 'monospace'
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: NEON[i % NEON.length], fontWeight: 700 }}>{c.id}</span>
                    <span style={{ fontSize: 9, color: '#888' }}>T{c.tier} · {c.exec_mode}</span>
                  </div>
                  <div style={{ fontSize: 11, color: '#fff' }}>{c.name}</div>
                  <div style={{ fontSize: 9, color: '#666' }}>@{c.enforcement_point} · {c.automated ? 'AUTOMATED' : 'human-in-loop'}</div>
                  <div style={{ fontSize: 10, color: '#00ff88' }}>passed today: {c.passed_today?.toLocaleString()}</div>
                </div>
              ))}
            </div>
          </Glass>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 12 }}>
          <Glass>
            <div style={{ fontSize: 11, color: '#a855f7', fontFamily: 'monospace', marginBottom: 6, display: 'flex', alignItems: 'center', gap: 6 }}>
              <Eye size={14} /> OBSERVABILITY · OTel SIDECAR PLANE
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 6, fontFamily: 'monospace', fontSize: 11 }}>
              <div><span style={{ color: '#666' }}>Pipelines:</span> <span style={{ color: '#00ff88' }}>{obs.otel_pipelines_active}</span></div>
              <div><span style={{ color: '#666' }}>Spans/min:</span> <span style={{ color: '#00bbff' }}>{obs.spans_per_min?.toLocaleString()}</span></div>
              <div><span style={{ color: '#666' }}>Side-car overhead:</span> <span style={{ color: obs.side_car_overhead_pct < 5 ? '#00ff88' : '#ff8800' }}>{obs.side_car_overhead_pct?.toFixed(1)}%</span></div>
              <div><span style={{ color: '#666' }}>Policy eval/sec:</span> <span style={{ color: '#a855f7' }}>{obs.policy_engine_eval_per_sec?.toLocaleString()}</span></div>
              <div><span style={{ color: '#666' }}>Trace back p95:</span> <span style={{ color: '#ff8800' }}>{obs.trace_back_p95_ms?.toFixed(1)} ms</span></div>
              <div><span style={{ color: '#666' }}>Violations 24h:</span> <span style={{ color: obs.policy_violations_24h > 0 ? '#ff3366' : '#00ff88' }}>{obs.policy_violations_24h}</span></div>
            </div>
            <div style={{ marginTop: 10, fontSize: 11, fontFamily: 'monospace', color: '#ff3366' }}>MODEL DEPLOYMENT READINESS</div>
            <div style={{ fontFamily: 'monospace', fontSize: 11, display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 4, marginTop: 4 }}>
              <div><span style={{ color: '#666' }}>Approved:</span> <span style={{ color: '#00ff88' }}>{deploy.models_approved}</span></div>
              <div><span style={{ color: '#666' }}>Eval:</span> <span style={{ color: '#ff8800' }}>{deploy.models_in_evaluation}</span></div>
              <div><span style={{ color: '#666' }}>Blocked:</span> <span style={{ color: '#ff3366' }}>{deploy.models_blocked_30d}</span></div>
            </div>
          </Glass>

          <Glass>
            <div style={{ fontSize: 11, color: '#00bbff', fontFamily: 'monospace', marginBottom: 6 }}>COMPLIANCE SCORECARD</div>
            <div style={{ display: 'grid', gap: 6 }}>
              {Object.entries(compl).map(([k, v]: any, i) => (
                <div key={k} style={{ display: 'grid', gridTemplateColumns: '120px 1fr 60px', gap: 6, padding: '4px 0', fontFamily: 'monospace', fontSize: 11 }}>
                  <span style={{ color: NEON[i % NEON.length], textTransform: 'uppercase' }}>{k.replace(/_/g, ' ')}</span>
                  <div style={{ background: '#1a1a2e', borderRadius: 3, height: 8 }}>
                    <motion.div initial={{ width: 0 }} animate={{ width: `${v}%` }} transition={{ duration: 0.8 }}
                      style={{ height: '100%', background: v > 80 ? '#00ff88' : v > 60 ? '#ff8800' : '#ff3366' }} />
                  </div>
                  <span style={{ color: '#888' }}>{v?.toFixed(1)}%</span>
                </div>
              ))}
            </div>
          </Glass>
        </div>

        <Glass>
          <div style={{ fontSize: 11, color: '#00ffff', fontFamily: 'monospace', marginBottom: 6 }}>RISK CATALOG (top items)</div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(7, 1fr)', gap: 6 }}>
            {risks.slice(0, 14).map((r: any, i: number) => (
              <div key={r.risk_id} style={{
                background: 'rgba(0,0,0,0.3)', border: `1px solid ${r.status === 'mitigated' ? '#00ff88' : r.status === 'monitored' ? '#00bbff' : r.status === 'accepted' ? '#a855f7' : '#ff3366'}40`,
                borderRadius: 8, padding: 8, fontFamily: 'monospace'
              }}>
                <div style={{ fontSize: 9, color: '#888' }}>{r.risk_id}</div>
                <div style={{ fontSize: 11, color: '#fff', fontWeight: 700 }}>{r.category.replace(/_/g, ' ')}</div>
                <div style={{ fontSize: 9, color: r.likelihood === 'high' || r.impact === 'severe' ? '#ff3366' : '#ff8800' }}>
                  L: {r.likelihood} · I: {r.impact}
                </div>
                <div style={{ fontSize: 9, color: '#666' }}>inherent {r.inherent_score?.toFixed(2)} → residual {r.residual_score_after_controls?.toFixed(2)}</div>
                <div style={{ fontSize: 9, color: '#00ff88' }}>{r.control_count} controls · owner {r.owner}</div>
              </div>
            ))}
          </div>
        </Glass>
      </motion.div>
    </IndustryPageShell>
  );
}

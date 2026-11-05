import React, { useEffect, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  AreaChart, Area, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from 'recharts';
import {
  Crown, Cpu, DollarSign, Users, Briefcase,
  Shield, Activity, BarChart3,
} from 'lucide-react';
import { apiPost } from '../api/client';
import IndustryPageShell, { CSuiteScene } from '../components/IndustryPageShell';

const NEON = ['#00ff88', '#00bbff', '#ff8800', '#a855f7'];
const G = 'rgba(15,18,32,0.72)';
const B = 'rgba(168,85,247,0.25)';
const Glass = ({ children, accent = B, style = {} }: any) => (
  <div style={{ background: G, backdropFilter: 'blur(14px)', border: `1px solid ${accent}`, borderRadius: 14, padding: 14, ...style }}>
    {children}
  </div>
);

const TABS = [
  { id: 'ceo', label: 'CEO', icon: Crown, color: '#00ff88', tag: 'Strategy · Vision · Board' },
  { id: 'cto', label: 'CTO', icon: Cpu, color: '#00bbff', tag: 'Velocity · AI Cost · Tech Radar' },
  { id: 'cfo', label: 'CFO', icon: DollarSign, color: '#ff8800', tag: 'Runway · Margin · Unit Econ' },
  { id: 'council', label: 'Council', icon: Users, color: '#a855f7', tag: 'Cross-functional decisions' },
];

export default function CSuite() {
  const [data, setData] = useState<any>(null);
  const [tab, setTab] = useState('ceo');
  const load = async () => {
    const r = await apiPost('/api/v1/tech/csuite/exec-dashboard', { company_id: 'urb-global-01', horizon_days: 90 });
    setData(r?.result ?? r);
  };
  useEffect(() => { load(); }, []);
  useEffect(() => { const id = setInterval(load, 15000); return () => clearInterval(id); }, []);

  const r = data || {};
  const ceo = r.ceo ?? {};
  const cto = r.cto ?? {};
  const cfo = r.cfo ?? {};
  const councils: any[] = r.councils ?? [];
  const shared = r.shared_dashboards ?? {};
  const alerts: any[] = r.alerts ?? [];

  return (
    <IndustryPageShell
      industryId="csuite"
      industryLabel="C-Suite Cockpit"
      themeColor="#a855f7"
      title="URB C-Suite · Strategic Cockpit"
      subtitle="CEO · CTO · CFO · Council · quarterly pulse"
      Scene3D={CSuiteScene}
    >
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <Glass accent="rgba(168,85,247,0.45)" style={{ marginBottom: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <Briefcase size={26} color="#a855f7" />
              <div>
                <h1 style={{ margin: 0, fontSize: 20, color: '#fff' }}>URB ExecSuite.Cockpit · CEO · CTO · CFO</h1>
                <div style={{ fontSize: 11, fontFamily: 'monospace', color: '#a855f7' }}>
                  {r.company_id || 'urb-global-01'} · 90-day horizon · shared OKRs · aligned AI spend
                </div>
              </div>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 6 }}>
              <Glass accent="rgba(0,255,136,0.3)" style={{ padding: 6 }}>
                <div style={{ fontSize: 9, color: '#666' }}>OKR VELOCITY</div>
                <div style={{ fontSize: 18, color: '#00ff88', fontWeight: 700 }}>{shared.strategy_okrs_velocity_pct?.toFixed(0)}%</div>
              </Glass>
              <Glass accent="rgba(0,187,255,0.3)" style={{ padding: 6 }}>
                <div style={{ fontSize: 9, color: '#666' }}>AI EFFICIENCY</div>
                <div style={{ fontSize: 18, color: '#00bbff', fontWeight: 700 }}>${shared.ai_spend_efficiency_usd_revenue_per_ai_usd?.toFixed(2)}</div>
              </Glass>
              <Glass accent="rgba(168,85,247,0.3)" style={{ padding: 6 }}>
                <div style={{ fontSize: 9, color: '#666' }}>PLATFORM REL</div>
                <div style={{ fontSize: 18, color: '#a855f7', fontWeight: 700 }}>{shared.platform_reliability_pct?.toFixed(3)}%</div>
              </Glass>
              <Glass accent="rgba(255,136,0,0.3)" style={{ padding: 6 }}>
                <div style={{ fontSize: 9, color: '#666' }}>ALERTS</div>
                <div style={{ fontSize: 18, color: '#ff8800', fontWeight: 700 }}>{alerts.length}</div>
              </Glass>
            </div>
          </div>
          <div style={{ display: 'flex', gap: 6, marginTop: 12 }}>
            {TABS.map(t => (
              <button key={t.id} onClick={() => setTab(t.id)} style={{
                flex: 1, padding: '10px 14px', borderRadius: 10, cursor: 'pointer', transition: 'all 0.2s',
                background: tab === t.id ? `${t.color}20` : '#0a0e1a',
                border: `1px solid ${tab === t.id ? t.color : '#222'}`,
                display: 'flex', alignItems: 'center', gap: 10,
              }}>
                <t.icon size={20} color={t.color} />
                <div style={{ textAlign: 'left' }}>
                  <div style={{ fontSize: 14, fontWeight: 700, color: tab === t.id ? t.color : '#888' }}>{t.label}</div>
                  <div style={{ fontSize: 9, color: '#666', fontFamily: 'monospace' }}>{t.tag}</div>
                </div>
              </button>
            ))}
          </div>
        </Glass>

        <AnimatePresence mode="wait">
          {tab === 'ceo' && (
            <motion.div key="ceo" initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 10, marginBottom: 12 }}>
                <Glass accent="#00ff8830"><div style={{ fontSize: 10, color: '#666' }}>NORTH STAR</div><div style={{ fontSize: 24, color: '#00ff88', fontWeight: 700 }}>{ceo.ceo_north_star}</div><div style={{ fontSize: 9, color: '#444' }}>composite index</div></Glass>
                <Glass accent="#00ff8830"><div style={{ fontSize: 10, color: '#666' }}>ARR</div><div style={{ fontSize: 24, color: '#00ff88', fontWeight: 700 }}>${ceo.arr_usd_m}M</div><div style={{ fontSize: 9, color: '#444' }}>T2D3 trajectory</div></Glass>
                <Glass accent="#00ff8830"><div style={{ fontSize: 10, color: '#666' }}>GROSS MARGIN</div><div style={{ fontSize: 24, color: '#00ff88', fontWeight: 700 }}>{ceo.gross_margin_pct?.toFixed(1)}%</div><div style={{ fontSize: 9, color: '#444' }}>SaaS unit-econ</div></Glass>
                <Glass accent="#00ff8830"><div style={{ fontSize: 10, color: '#666' }}>NRR</div><div style={{ fontSize: 24, color: '#00ff88', fontWeight: 700 }}>{ceo.net_revenue_retention_pct?.toFixed(0)}%</div><div style={{ fontSize: 9, color: '#444' }}>logo retention {ceo.logo_retention_pct?.toFixed(0)}%</div></Glass>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                <Glass>
                  <div style={{ fontSize: 11, color: '#00ff88', fontFamily: 'monospace', marginBottom: 8 }}>BOARD ITEMS</div>
                  {(ceo.board_items ?? []).map((b: any, i: number) => (
                    <div key={i} style={{ background: 'rgba(0,0,0,0.3)', border: '1px solid #1a1a2e', borderRadius: 8, padding: 10, marginBottom: 6 }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <span style={{ color: '#00ff88', fontWeight: 600 }}>{b.topic}</span>
                        <span style={{ fontSize: 10, color: b.status === 'approved' ? '#00ff88' : b.status === 'in_review' ? '#ff8800' : '#00bbff' }}>{b.status}</span>
                      </div>
                      <div style={{ fontSize: 10, color: '#888', marginTop: 4 }}>
                        {b.owner && `owner: ${b.owner} · `}{b.decision_packets?.join(' · ')}
                      </div>
                    </div>
                  ))}
                </Glass>
                <Glass>
                  <div style={{ fontSize: 11, color: '#00bbff', fontFamily: 'monospace', marginBottom: 8 }}>MARKET POSITION</div>
                  <div style={{ display: 'grid', gap: 6 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontFamily: 'monospace', fontSize: 11 }}>
                      <span style={{ color: '#666' }}>Win rate</span><span style={{ color: '#00bbff' }}>{ceo.win_rate_pct?.toFixed(0)}%</span>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontFamily: 'monospace', fontSize: 11 }}>
                      <span style={{ color: '#666' }}>TAM (addressable)</span><span style={{ color: '#a855f7' }}>${ceo.tam_addressable_usd_b}B</span>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontFamily: 'monospace', fontSize: 11 }}>
                      <span style={{ color: '#666' }}>Market share</span><span style={{ color: '#00ff88' }}>{ceo.market_share_pct?.toFixed(2)}%</span>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontFamily: 'monospace', fontSize: 11 }}>
                      <span style={{ color: '#666' }}>Share of voice</span><span style={{ color: '#ff8800' }}>{ceo.share_of_voice?.toFixed(0)}%</span>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontFamily: 'monospace', fontSize: 11 }}>
                      <span style={{ color: '#666' }}>Exec eNPS</span><span style={{ color: ceo.exec_team_e_nps > 0 ? '#00ff88' : '#ff3366' }}>{ceo.exec_team_e_nps}</span>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontFamily: 'monospace', fontSize: 11 }}>
                      <span style={{ color: '#666' }}>All-hands attendance</span><span style={{ color: '#00bbff' }}>{ceo.all_hands_attendance_pct?.toFixed(0)}%</span>
                    </div>
                  </div>
                </Glass>
              </div>
            </motion.div>
          )}
          {tab === 'cto' && (
            <motion.div key="cto" initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 10, marginBottom: 12 }}>
                <Glass accent="#00bbff30"><div style={{ fontSize: 10, color: '#666' }}>DEPLOY / DAY</div><div style={{ fontSize: 24, color: '#00bbff', fontWeight: 700 }}>{cto.deployment_frequency_per_day?.toFixed(1)}</div><div style={{ fontSize: 9, color: '#444' }}>DORA elite &gt; 1</div></Glass>
                <Glass accent="#00bbff30"><div style={{ fontSize: 10, color: '#666' }}>LEAD TIME</div><div style={{ fontSize: 24, color: '#00bbff', fontWeight: 700 }}>{cto.lead_time_for_change_hrs?.toFixed(1)}h</div><div style={{ fontSize: 9, color: '#444' }}>commit → prod</div></Glass>
                <Glass accent="#00bbff30"><div style={{ fontSize: 10, color: '#666' }}>MTTR</div><div style={{ fontSize: 24, color: '#00bbff', fontWeight: 700 }}>{cto.mean_time_to_restore_hrs?.toFixed(2)}h</div><div style={{ fontSize: 9, color: '#444' }}>recovery time</div></Glass>
                <Glass accent="#00bbff30"><div style={{ fontSize: 10, color: '#666' }}>CFR</div><div style={{ fontSize: 24, color: cto.change_failure_rate_pct < 10 ? '#00ff88' : '#ff8800', fontWeight: 700 }}>{cto.change_failure_rate_pct?.toFixed(1)}%</div><div style={{ fontSize: 9, color: '#444' }}>change failure rate</div></Glass>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 12 }}>
                <Glass>
                  <div style={{ fontSize: 11, color: '#00bbff', fontFamily: 'monospace', marginBottom: 8 }}>AI ECONOMICS</div>
                  <div style={{ fontFamily: 'monospace', fontSize: 11, display: 'grid', gap: 4 }}>
                    <div><span style={{ color: '#666' }}>Cost / request:</span> <span style={{ color: '#00bbff' }}>${cto.ai_cost_per_request_usd?.toFixed(4)}</span></div>
                    <div><span style={{ color: '#666' }}>AI burn / mo:</span> <span style={{ color: '#ff8800' }}>${cto.ai_burn_monthly_usd?.toLocaleString()}</span></div>
                    <div><span style={{ color: '#666' }}>Models in prod:</span> <span style={{ color: '#00ff88' }}>{cto.models_in_production}</span></div>
                    <div><span style={{ color: '#666' }}>Evals passing:</span> <span style={{ color: '#a855f7' }}>{cto.evals_passing_pct?.toFixed(0)}%</span></div>
                    <div><span style={{ color: '#666' }}>Tech debt idx:</span> <span style={{ color: cto.tech_debt_index < 0.4 ? '#00ff88' : '#ff8800' }}>{cto.tech_debt_index?.toFixed(2)}</span></div>
                    <div><span style={{ color: '#666' }}>Uptime:</span> <span style={{ color: '#00ff88' }}>{cto.platform_uptime_pct?.toFixed(4)}%</span></div>
                    <div><span style={{ color: '#666' }}>Eng headcount:</span> <span style={{ color: '#00bbff' }}>{cto.engineering_headcount}</span></div>
                    <div><span style={{ color: '#666' }}>Critical vulns:</span> <span style={{ color: cto.open_critical_vulns === 0 ? '#00ff88' : '#ff3366' }}>{cto.open_critical_vulns}</span></div>
                  </div>
                </Glass>
                <Glass>
                  <div style={{ fontSize: 11, color: '#a855f7', fontFamily: 'monospace', marginBottom: 8 }}>TECH RADAR (DORA + ThoughtWorks)</div>
                  <div style={{ display: 'grid', gap: 4 }}>
                    {(cto.tech_radar ?? []).map((t: any, i: number) => (
                      <div key={t.name} style={{
                        background: 'rgba(0,0,0,0.3)', borderLeft: `4px solid ${t.ring === 'adopt' ? '#00ff88' : t.ring === 'trial' ? '#00bbff' : t.ring === 'assess' ? '#ff8800' : '#ff3366'}`,
                        borderRadius: 6, padding: 8, fontFamily: 'monospace', fontSize: 11
                      }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                          <span style={{ color: '#fff' }}>{t.name}</span>
                          <span style={{ color: t.delta_pct > 0 ? '#00ff88' : '#ff3366' }}>{t.delta_pct > 0 ? '↑' : '↓'} {Math.abs(t.delta_pct)}%</span>
                        </div>
                        <div style={{ fontSize: 9, color: t.ring === 'adopt' ? '#00ff88' : t.ring === 'trial' ? '#00bbff' : t.ring === 'assess' ? '#ff8800' : '#ff3366' }}>
                          ring: {t.ring.toUpperCase()}
                        </div>
                      </div>
                    ))}
                  </div>
                </Glass>
              </div>
            </motion.div>
          )}
          {tab === 'cfo' && (
            <motion.div key="cfo" initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 10, marginBottom: 12 }}>
                <Glass accent="#ff880030"><div style={{ fontSize: 10, color: '#666' }}>CASH</div><div style={{ fontSize: 24, color: '#ff8800', fontWeight: 700 }}>${cfo.cash_on_hand_usd_m}M</div><div style={{ fontSize: 9, color: '#444' }}>on hand</div></Glass>
                <Glass accent="#ff880030"><div style={{ fontSize: 10, color: '#666' }}>RUNWAY</div><div style={{ fontSize: 24, color: cfo.runway_months > 18 ? '#00ff88' : cfo.runway_months > 12 ? '#ff8800' : '#ff3366', fontWeight: 700 }}>{cfo.runway_months?.toFixed(0)}mo</div><div style={{ fontSize: 9, color: '#444' }}>at current burn</div></Glass>
                <Glass accent="#ff880030"><div style={{ fontSize: 10, color: '#666' }}>BURN</div><div style={{ fontSize: 24, color: '#ff8800', fontWeight: 700 }}>${cfo.monthly_burn_usd_k}K</div><div style={{ fontSize: 9, color: '#444' }}>monthly</div></Glass>
                <Glass accent="#ff880030"><div style={{ fontSize: 10, color: '#666' }}>MAGIC #</div><div style={{ fontSize: 24, color: cfo.magic_number > 1 ? '#00ff88' : '#ff8800', fontWeight: 700 }}>{cfo.magic_number?.toFixed(2)}</div><div style={{ fontSize: 9, color: '#444' }}>Sales efficiency</div></Glass>
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                <Glass>
                  <div style={{ fontSize: 11, color: '#ff8800', fontFamily: 'monospace', marginBottom: 6 }}>EXPENSE BREAKDOWN (USD K)</div>
                  {Object.entries(cfo.expense_breakdown_usd_k ?? {}).map(([k, v]: any, i: number) => (
                    <div key={k} style={{ display: 'grid', gridTemplateColumns: '120px 1fr 60px', gap: 6, padding: '4px 0', fontFamily: 'monospace', fontSize: 11 }}>
                      <span style={{ color: NEON[i % NEON.length] }}>{k.replace(/_/g, ' ')}</span>
                      <div style={{ background: '#1a1a2e', borderRadius: 3, height: 8, overflow: 'hidden' }}>
                        <div style={{ width: `${(v / 9000) * 100}%`, height: '100%', background: NEON[i % NEON.length] }} />
                      </div>
                      <span style={{ color: '#888' }}>${v}K</span>
                    </div>
                  ))}
                </Glass>
                <Glass>
                  <div style={{ fontSize: 11, color: '#a855f7', fontFamily: 'monospace', marginBottom: 6 }}>CURRENCY MIX</div>
                  <div style={{ height: 180 }}>
                    <ResponsiveContainer>
                      <BarChart data={cfo.currency_mix ?? []} layout="vertical">
                        <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                        <XAxis type="number" stroke="#444" tick={{ fontSize: 9 }} />
                        <YAxis type="category" dataKey="ccy" stroke="#444" tick={{ fontSize: 9 }} width={70} />
                        <Tooltip contentStyle={{ background: '#0a0e1a', border: `1px solid ${B}`, borderRadius: 8 }} />
                        <Bar dataKey="share_pct" fill="#a855f7" radius={[0, 4, 4, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                  <div style={{ fontFamily: 'monospace', fontSize: 11, marginTop: 8, display: 'grid', gap: 4 }}>
                    <div><span style={{ color: '#666' }}>LTV/CAC:</span> <span style={{ color: cfo.ltv_cac_ratio > 3 ? '#00ff88' : '#ff8800' }}>{cfo.ltv_cac_ratio?.toFixed(2)}x</span></div>
                    <div><span style={{ color: '#666' }}>Payback:</span> <span style={{ color: '#00bbff' }}>{cfo.payback_months}mo</span></div>
                    <div><span style={{ color: '#666' }}>AR &gt;60d:</span> <span style={{ color: cfo.ar_aging_pct_over_60d < 10 ? '#00ff88' : '#ff8800' }}>{cfo.ar_aging_pct_over_60d?.toFixed(1)}%</span></div>
                  </div>
                </Glass>
              </div>
            </motion.div>
          )}
          {tab === 'council' && (
            <motion.div key="council" initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -20 }}>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: 10, marginBottom: 12 }}>
                {councils.map((c, i) => (
                  <Glass key={c.name} accent={`${NEON[i % NEON.length]}40`}>
                    <div style={{ fontSize: 10, color: NEON[i % NEON.length], fontFamily: 'monospace' }}>{c.name}</div>
                    <div style={{ fontSize: 22, color: '#fff', fontWeight: 700 }}>{(c.decision_score * 100)?.toFixed(0)}%</div>
                    <div style={{ fontSize: 9, color: '#666' }}>decision score · {c.voters} voters</div>
                  </Glass>
                ))}
              </div>
              <Glass>
                <div style={{ fontSize: 11, color: '#a855f7', fontFamily: 'monospace', marginBottom: 8 }}>ALERTS · LAST 24H</div>
                <div style={{ display: 'grid', gap: 6 }}>
                  {alerts.map((a, i) => (
                    <div key={i} style={{
                      background: 'rgba(0,0,0,0.3)', borderLeft: `4px solid ${a.level === 'warn' ? '#ff8800' : '#00bbff'}`,
                      borderRadius: 6, padding: 10, fontFamily: 'monospace'
                    }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                        <span style={{ color: '#a855f7', fontWeight: 700 }}>{a.role}</span>
                        <span style={{ color: a.level === 'warn' ? '#ff8800' : '#00bbff' }}>{a.level}</span>
                      </div>
                      <div style={{ fontSize: 11, color: '#ccc', marginTop: 4 }}>{a.msg}</div>
                    </div>
                  ))}
                </div>
                <div style={{ marginTop: 12, fontSize: 10, color: '#666', fontFamily: 'monospace' }}>
                  Model ensemble: {(r.model_ensemble ?? []).join(' · ')}
                </div>
              </Glass>
            </motion.div>
          )}
        </AnimatePresence>
      </motion.div>
    </IndustryPageShell>
  );
}

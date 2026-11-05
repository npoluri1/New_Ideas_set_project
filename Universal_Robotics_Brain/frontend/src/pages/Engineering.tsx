import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  RadarChart, Radar, PolarGrid, PolarAngleAxis, RadialBarChart, RadialBar,
} from 'recharts';
import {
  Building2, Wrench, Cpu, Flame, AlertTriangle, Layers, Zap, Droplets, HardHat,
  Cog, Activity, MapPin, Boxes, Factory, Compass,
} from 'lucide-react';
import { apiPost } from '../api/client';
import IndustryPageShell, { EngineeringScene } from '../components/IndustryPageShell';

const NEON = ['#00ff88', '#00bbff', '#ff8800', '#a855f7', '#ff3366', '#00ffff'];
const G = 'rgba(15,18,32,0.72)';
const B = 'rgba(0,255,136,0.25)';
const Glass = ({ children, accent = B, style = {} }: any) => (
  <div style={{ background: G, backdropFilter: 'blur(14px)', border: `1px solid ${accent}`, borderRadius: 14, padding: 14, ...style }}>
    {children}
  </div>
);

export default function Engineering() {
  const [data, setData] = useState<any>(null);
  const [stage, setStage] = useState('concept');
  const stages = ['concept', 'schematic', 'detailed', 'construction', 'handoff'];

  const load = async () => {
    const r1: any = await apiPost('/api/v1/tech/engineering/mep-cockpit', { project_id: 'urb-tower-jakarta-alpha', stage });
    const r2: any = await apiPost('/api/v1/tech/engineering/vertex-bundle', {});
    setData({ mep: r1?.result ?? r1, vertex: r2?.result ?? r2 });
  };
  useEffect(() => { load(); }, [stage]);
  useEffect(() => { const id = setInterval(load, 13000); return () => clearInterval(id); }, [stage]);

  const mep = data?.mep ?? {};
  const ver = data?.vertex ?? { vertices: [], totals: {} };
  const design: any[] = mep.design_progress ?? [];
  const clashes: any[] = mep.bim_clashes ?? [];
  const cost = mep.cost_lines_usd_m ?? {};
  const sust = mep.sustainability_metrics ?? {};
  const logi = mep.site_logistics ?? {};
  const qaqc = mep.qa_qc ?? {};
  const ai = mep.ai_assist ?? {};

  const vertexArr: any[] = ver.vertices ?? [];
  const totals = ver.totals ?? {};

  return (
    <IndustryPageShell
      industryId="engineering"
      industryLabel="Engineering Suite"
      themeColor="#00ff88"
      title="URB Engineering · MEP Cockpit + Vertex Bundle"
      subtitle="BIM clashes · design progress · sustainability · 28-industry use-case matrix"
      Scene3D={EngineeringScene}
    >
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <Glass accent="rgba(0,255,136,0.45)" style={{ marginBottom: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <Building2 size={26} color="#00ff88" />
              <div>
                <h1 style={{ margin: 0, fontSize: 20, color: '#fff' }}>URB Engineering · MEP Cockpit + Vertex Bundle</h1>
                <div style={{ fontSize: 11, fontFamily: 'monospace', color: '#00ff88' }}>
                  {mep.project_id || 'urb-tower-jakarta-alpha'} · stage {stage} · BIM clashes + budget + sustainability
                </div>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              {stages.map(s => (
                <button key={s} onClick={() => setStage(s)} style={{
                  padding: '5px 10px', fontSize: 10, fontFamily: 'monospace', borderRadius: 6, cursor: 'pointer',
                  background: stage === s ? '#00ff8820' : '#0a0e1a', color: stage === s ? '#00ff88' : '#888',
                  border: `1px solid ${stage === s ? '#00ff88' : '#222'}`
                }}>{s}</button>
              ))}
            </div>
          </div>
        </Glass>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: 10, marginBottom: 12 }}>
          <Glass accent="#00ff8830"><div style={{ fontSize: 10, color: '#666' }}>DESIGN AVG</div><div style={{ fontSize: 22, color: '#00ff88', fontWeight: 700 }}>{(design.reduce((a, d) => a + d.completion_pct, 0) / Math.max(1, design.length)).toFixed(0)}%</div><div style={{ fontSize: 9, color: '#444' }}>completion</div></Glass>
          <Glass accent="#ff336630"><div style={{ fontSize: 10, color: '#666' }}>BIM CLASHES</div><div style={{ fontSize: 22, color: '#ff3366', fontWeight: 700 }}>{clashes.length}</div><div style={{ fontSize: 9, color: '#444' }}>open issues</div></Glass>
          <Glass accent="#ff880030"><div style={{ fontSize: 10, color: '#666' }}>TOTAL COST</div><div style={{ fontSize: 22, color: '#ff8800', fontWeight: 700 }}>${(Object.values(cost).reduce((a: any, v: any) => a + v, 0)).toFixed(1)}M</div><div style={{ fontSize: 9, color: '#444' }}>sum of disciplines</div></Glass>
          <Glass accent="#a855f730"><div style={{ fontSize: 10, color: '#666' }}>LEED</div><div style={{ fontSize: 22, color: '#a855f7', fontWeight: 700 }}>{sust.leed_score}</div><div style={{ fontSize: 9, color: '#444' }}>WELL {sust.well_score}</div></Glass>
          <Glass accent="#00bbff30"><div style={{ fontSize: 10, color: '#666' }}>MANPOWER TODAY</div><div style={{ fontSize: 22, color: '#00bbff', fontWeight: 700 }}>{logi.manpower_today}</div><div style={{ fontSize: 9, color: '#444' }}>{logi.sites_active} sites active</div></Glass>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1.4fr 1fr', gap: 12, marginBottom: 12 }}>
          <Glass>
            <div style={{ fontSize: 11, color: '#00ff88', fontFamily: 'monospace', marginBottom: 8 }}>DISCIPLINE DESIGN PROGRESS</div>
            <div style={{ display: 'grid', gap: 5 }}>
              {design.map((d, i) => (
                <div key={d.discipline} style={{ background: 'rgba(0,0,0,0.3)', border: '1px solid #1a1a2e', borderRadius: 6, padding: 8, fontFamily: 'monospace', fontSize: 11 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: NEON[i % NEON.length] }}>{d.discipline}</span>
                    <span style={{ color: '#888' }}>{d.completion_pct?.toFixed(0)}% · clash {d.clash_count} · RFIs {d.open_rfis}</span>
                  </div>
                  <div style={{ background: '#1a1a2e', borderRadius: 3, height: 6, overflow: 'hidden', marginTop: 4 }}>
                    <motion.div initial={{ width: 0 }} animate={{ width: `${d.completion_pct}%` }} transition={{ duration: 0.6 }}
                      style={{ height: '100%', background: NEON[i % NEON.length] }} />
                  </div>
                  <div style={{ fontSize: 9, color: '#666', marginTop: 3 }}>{d.hours_logged}h · model {d.model_size_mb}MB</div>
                </div>
              ))}
            </div>
          </Glass>

          <Glass>
            <div style={{ fontSize: 11, color: '#ff8800', fontFamily: 'monospace', marginBottom: 6 }}>BIM CLASHES</div>
            <div style={{ maxHeight: 320, overflowY: 'auto' }}>
              {clashes.map((c, i) => (
                <div key={c.clash_id} style={{
                  background: 'rgba(0,0,0,0.3)',
                  borderLeft: `4px solid ${c.severity === 'critical' || c.severity === 'high' ? '#ff3366' : '#00bbff'}`,
                  borderRadius: 6, padding: 8, marginBottom: 4, fontFamily: 'monospace', fontSize: 10
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: '#00ff88' }}>{c.clash_id}</span>
                    <span style={{ color: c.severity === 'critical' ? '#ff3366' : '#00bbff' }}>{c.severity}</span>
                  </div>
                  <div style={{ fontSize: 10, color: '#ccc' }}>{c.discipline_a} ↔ {c.discipline_b}</div>
                  <div style={{ fontSize: 9, color: '#666' }}>due in {c.resolution_due_days}d · at ({c.location_xy[0]}, {c.location_xy[1]})</div>
                </div>
              ))}
            </div>
          </Glass>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 12 }}>
          <Glass>
            <div style={{ fontSize: 11, color: '#a855f7', fontFamily: 'monospace', marginBottom: 6 }}>COST LINES BY DISCIPLINE (USD M)</div>
            <div style={{ display: 'grid', gap: 4 }}>
              {Object.entries(cost).map(([k, v]: any, i) => (
                <div key={k} style={{ display: 'grid', gridTemplateColumns: '160px 1fr 60px', gap: 6, padding: '4px 0', fontFamily: 'monospace', fontSize: 11 }}>
                  <span style={{ color: NEON[i % NEON.length] }}>{k.replace(/_/g, ' ').replace('usd', '')}</span>
                  <div style={{ background: '#1a1a2e', borderRadius: 3, height: 8 }}>
                    <div style={{ width: `${Math.min(100, (v / 200) * 100)}%`, height: '100%', background: NEON[i % NEON.length] }} />
                  </div>
                  <span style={{ color: '#888' }}>${v}M</span>
                </div>
              ))}
            </div>
          </Glass>
          <Glass>
            <div style={{ fontSize: 11, color: '#00bbff', fontFamily: 'monospace', marginBottom: 6 }}>SUSTAINABILITY & QA/QC</div>
            <div style={{ fontFamily: 'monospace', fontSize: 11, display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 4 }}>
              <div><span style={{ color: '#666' }}>Embodied CO₂:</span> <span style={{ color: '#ff8800' }}>{sust.embodied_carbon_t_co2e?.toLocaleString()}t</span></div>
              <div><span style={{ color: '#666' }}>Op CO₂:</span> <span style={{ color: '#00ff88' }}>{sust.operational_kg_co2e_m2_yr?.toFixed(1)} kg/m²</span></div>
              <div><span style={{ color: '#666' }}>EUI:</span> <span style={{ color: '#00bbff' }}>{sust.energy_use_intensity_kwh_m2_yr?.toFixed(0)} kWh/m²</span></div>
              <div><span style={{ color: '#666' }}>WUI:</span> <span style={{ color: '#a855f7' }}>{sust.water_use_intensity_m3_m2_yr?.toFixed(2)} m³/m²</span></div>
              <div><span style={{ color: '#666' }}>Passive share:</span> <span style={{ color: '#00ff88' }}>{sust.passive_house_share_pct?.toFixed(0)}%</span></div>
              <div><span style={{ color: '#666' }}>LEED/WELL:</span> <span style={{ color: '#ff8800' }}>{sust.leed_score}/{sust.well_score}</span></div>
              <div><span style={{ color: '#666' }}>Inspections pass:</span> <span style={{ color: '#00ff88' }}>{qaqc.inspections_passed_pct?.toFixed(0)}%</span></div>
              <div><span style={{ color: '#666' }}>NCRs open:</span> <span style={{ color: qaqc.ncrs_open > 0 ? '#ff3366' : '#00ff88' }}>{qaqc.ncrs_open}</span></div>
              <div><span style={{ color: '#666' }}>First-time right:</span> <span style={{ color: '#a855f7' }}>{qaqc.first_time_right_pct?.toFixed(0)}%</span></div>
              <div><span style={{ color: '#666' }}>Wx window 72h:</span> <span style={{ color: '#00bbff' }}>{logi.weather_window_hrs_72h?.toFixed(0)}h</span></div>
            </div>
            <div style={{ marginTop: 10, fontSize: 11, color: '#00ffff', fontFamily: 'monospace' }}>AI ASSIST</div>
            <div style={{ fontFamily: 'monospace', fontSize: 10, color: '#888' }}>
              auto_drafted_rfis {ai.auto_drafted_rfis} · drawings {ai.drawing_autogen_pages}pp · clash suggestions {ai.clash_resolution_suggestions} · cost opts ${(ai.cost_optimisations_suggested_usd_k / 1000).toFixed(1)}M
            </div>
          </Glass>
        </div>

        <Glass>
          <div style={{ fontSize: 11, color: '#ff3366', fontFamily: 'monospace', marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}>
            <Boxes size={14} /> VERTEX BUNDLE · 28 INDUSTRIES (1000+ Agentic Use-Case framework)
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(7, 1fr)', gap: 6 }}>
            {vertexArr.slice(0, 28).map((v, i) => (
              <div key={v.family} style={{
                background: 'rgba(0,0,0,0.3)', border: `1px solid ${NEON[i % NEON.length]}40`,
                borderRadius: 8, padding: 8, fontFamily: 'monospace', textAlign: 'center',
                cursor: 'pointer', transition: 'transform 0.2s',
              }}>
                <div style={{ fontSize: 11, color: NEON[i % NEON.length], fontWeight: 700 }}>{v.family}</div>
                <div style={{ fontSize: 10, color: '#888' }}>{v.use_cases_count} UCs</div>
                <div style={{ fontSize: 10, color: '#00ff88' }}>{v.agents_live} agents</div>
                <div style={{ fontSize: 9, color: v.automation_pct > 60 ? '#00ff88' : '#ff8800' }}>{(v.automation_pct ?? 0).toFixed(0)}% auto</div>
                <div style={{ fontSize: 9, color: '#666' }}>${v.cost_avoided_usd_m_ytd?.toFixed(1)}M/yr</div>
              </div>
            ))}
          </div>
          <div style={{ marginTop: 10, fontSize: 11, fontFamily: 'monospace', color: '#666', display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 6 }}>
            <div><span style={{ color: '#00ff88' }}>use cases total:</span> {totals.use_cases_total?.toLocaleString()}</div>
            <div><span style={{ color: '#00bbff' }}>agents total:</span> {totals.agents_total}</div>
            <div><span style={{ color: '#ff8800' }}>tokens/mo:</span> {totals.tokens_billed_total_m}M</div>
            <div><span style={{ color: '#a855f7' }}>value YTD:</span> ${totals.value_realised_usd_b_ytd}B</div>
          </div>
        </Glass>
      </motion.div>
    </IndustryPageShell>
  );
}

import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from 'recharts';
import {
  Microscope, FlaskConical, Dna, Beaker, TestTubes, Pill, Atom, Activity, Zap,
  TrendingUp, ChevronUp, Heart, Sparkles,
} from 'lucide-react';
import { apiPost } from '../api/client';
import IndustryPageShell, { BiotechScene } from '../components/IndustryPageShell';

const NEON = ['#00ff88', '#00bbff', '#ff8800', '#a855f7', '#ff3366', '#00ffff'];
const G = 'rgba(15,18,32,0.72)';
const B = 'rgba(168,85,247,0.25)';
const Glass = ({ children, accent = B, style = {} }: any) => (
  <div style={{ background: G, backdropFilter: 'blur(14px)', border: `1px solid ${accent}`, borderRadius: 14, padding: 14, ...style }}>
    {children}
  </div>
);

export default function Biotech() {
  const [data, setData] = useState<any>(null);
  const [workflow, setWorkflow] = useState('crispr_cas9_screen');
  const wfs = ['crispr_cas9_screen', 'sequencing', 'cell_culture', 'organoid', 'fermentation', 'antibody'];

  const load = async () => {
    const r = await apiPost('/api/v1/tech/biotech/lab-automation', { lab_id: 'lab-cambridge-cellworks-7', workflow });
    setData(r?.result ?? r);
  };
  useEffect(() => { load(); }, [workflow]);
  useEffect(() => { const id = setInterval(load, 12000); return () => clearInterval(id); }, [workflow]);

  const r = data || {};
  const crispr = r.crispr_pool ?? { plates: [], guides_total: 0, hits_predicted: 0 };
  const seqs: any[] = r.sequencing ?? [];
  const culture = r.cell_culture ?? { bioreactors: [] };
  const bioreactors: any[] = culture.bioreactors ?? [];
  const abs: any[] = r.antibody_candidates ?? [];
  const kpis = r.lab_kpis ?? {};
  const autos: any[] = r.automation_pipelines ?? [];

  return (
    <IndustryPageShell
      industryId="biotech"
      industryLabel="BioTech"
      themeColor="#a855f7"
      title="URB Biotech · Discovery & Trials"
      subtitle="target screening · CRISPR · protein engineering · trials"
      Scene3D={BiotechScene}
    >
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <Glass accent="rgba(168,85,247,0.45)" style={{ marginBottom: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <Microscope size={26} color="#a855f7" />
              <div>
                <h1 style={{ margin: 0, fontSize: 20, color: '#fff' }}>URB Bio.AutoLab</h1>
                <div style={{ fontSize: 11, fontFamily: 'monospace', color: '#a855f7' }}>
                  {r.lab_id || 'lab-cambridge-cellworks-7'} · workflow {workflow.replace(/_/g, ' ')} · CRISPR + Sequencing + Cell Culture + Antibody
                </div>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              {wfs.map(w => (
                <button key={w} onClick={() => setWorkflow(w)} style={{
                  padding: '5px 10px', fontSize: 10, fontFamily: 'monospace', borderRadius: 6, cursor: 'pointer',
                  background: workflow === w ? '#a855f725' : '#0a0e1a', color: workflow === w ? '#a855f7' : '#888',
                  border: `1px solid ${workflow === w ? '#a855f7' : '#222'}`
                }}>{w.replace(/_/g, ' ')}</button>
              ))}
            </div>
          </div>
        </Glass>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: 10, marginBottom: 12 }}>
          <Glass accent="rgba(0,255,136,0.3)"><div style={{ fontSize: 10, color: '#888' }}>PLATES</div><div style={{ fontSize: 22, color: '#00ff88', fontWeight: 700 }}>{crispr.plates.length}</div><div style={{ fontSize: 9, color: '#666' }}>96-well array</div></Glass>
          <Glass accent="rgba(0,187,255,0.3)"><div style={{ fontSize: 10, color: '#888' }}>GUIDES HIT</div><div style={{ fontSize: 22, color: '#00bbff', fontWeight: 700 }}>{crispr.guides_total}</div><div style={{ fontSize: 9, color: '#666' }}>sgRNA positive</div></Glass>
          <Glass accent="rgba(255,51,102,0.3)"><div style={{ fontSize: 10, color: '#888' }}>KO PREDICT</div><div style={{ fontSize: 22, color: '#ff3366', fontWeight: 700 }}>{crispr.hits_predicted}</div><div style={{ fontSize: 9, color: '#666' }}>loss-of-function</div></Glass>
          <Glass accent="rgba(0,255,255,0.3)"><div style={{ fontSize: 10, color: '#888' }}>THROUGHPUT</div><div style={{ fontSize: 22, color: '#00ffff', fontWeight: 700 }}>{kpis.throughput_wells_per_day}</div><div style={{ fontSize: 9, color: '#666' }}>wells / day</div></Glass>
          <Glass accent="rgba(255,136,0,0.3)"><div style={{ fontSize: 10, color: '#888' }}>COST / WELL</div><div style={{ fontSize: 22, color: '#ff8800', fontWeight: 700 }}>${kpis.cost_per_well_usd?.toFixed(2)}</div><div style={{ fontSize: 9, color: '#666' }}>USD</div></Glass>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1.4fr 1fr', gap: 12, marginBottom: 12 }}>
          <Glass>
            <div style={{ fontSize: 11, color: '#00ff88', fontFamily: 'monospace', marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}>
              <Dna size={14} /> CRISPR sgRNA POOL
            </div>
            <div style={{ height: 240, display: 'grid', gridTemplateColumns: 'repeat(8, 1fr)', gap: 2 }}>
              {crispr.plates.slice(0, 96).map((p: any, i: number) => (
                <div key={p.plate_id} title={`${p.target_gene}: edit ${p.edit_efficiency_pct}%`} style={{
                  aspectRatio: '1', borderRadius: 3,
                  background: p.indel_score > 0.6 ? '#00ff88' : p.indel_score > 0.3 ? '#ff8800' : '#3a1a2e',
                  fontSize: 8, color: '#0a0e1a', fontFamily: 'monospace', display: 'flex', alignItems: 'center', justifyContent: 'center'
                }}>{p.well_id}</div>
              ))}
            </div>
            <div style={{ marginTop: 8, fontSize: 10, color: '#666', fontFamily: 'monospace' }}>
              green = high indel · orange = moderate · dark = no edit
            </div>
          </Glass>

          <Glass>
            <div style={{ fontSize: 11, color: '#ff8800', fontFamily: 'monospace', marginBottom: 6 }}>SEQUENCING RUNS</div>
            <div style={{ maxHeight: 280, overflowY: 'auto' }}>
              {seqs.map((s, i) => (
                <div key={s.run_id} style={{ background: 'rgba(0,0,0,0.3)', border: '1px solid #1a1a2e', borderRadius: 8, padding: 8, marginBottom: 6, fontFamily: 'monospace' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: NEON[i % NEON.length] }}>{s.run_id}</span>
                    <span style={{ fontSize: 9, color: '#888' }}>{s.instrument}</span>
                  </div>
                  <div style={{ fontSize: 10, color: '#ccc', display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 4, marginTop: 4 }}>
                    <div>Samples: <b>{s.sample_count}</b></div>
                    <div>Q30: <b>{s.q30_pct?.toFixed(1)}%</b></div>
                    <div>Coverage: <b>{s.coverage_x?.toFixed(0)}x</b></div>
                    <div>GC: <b>{s.gc_content_pct?.toFixed(0)}%</b></div>
                    <div>Cost: <b style={{ color: '#ff8800' }}>${s.estimated_cost_usd?.toLocaleString()}</b></div>
                    <div>Turn: <b style={{ color: '#00ff88' }}>{s.turnaround_hrs?.toFixed(1)}h</b></div>
                  </div>
                </div>
              ))}
            </div>
          </Glass>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 12 }}>
          <Glass>
            <div style={{ fontSize: 11, color: '#00bbff', fontFamily: 'monospace', marginBottom: 6, display: 'flex', alignItems: 'center', gap: 6 }}>
              <FlaskConical size={14} /> BIOREACTORS
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 6 }}>
              {bioreactors.map((b, i) => (
                <div key={b.id} style={{ background: 'rgba(0,0,0,0.3)', border: '1px solid #1a1a2e', borderRadius: 8, padding: 8, fontFamily: 'monospace' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: NEON[i % NEON.length], fontSize: 11 }}>{b.id}</span>
                    <span style={{ fontSize: 9, color: b.contamination_risk > 0.2 ? '#ff3366' : '#00ff88' }}>{b.type}</span>
                  </div>
                  <div style={{ fontSize: 10, color: '#00ff88' }}>{(b.cell_density_per_ml / 1e6).toFixed(1)}M cells/ml</div>
                  <div style={{ fontSize: 10, color: '#ccc' }}>Viab: {b.viability_pct?.toFixed(1)}%</div>
                  <div style={{ fontSize: 9, color: '#888' }}>pH {b.ph?.toFixed(2)} · {b.temperature_c?.toFixed(1)}°C · DO {b.do_pct?.toFixed(0)}%</div>
                </div>
              ))}
            </div>
          </Glass>

          <Glass>
            <div style={{ fontSize: 11, color: '#ff3366', fontFamily: 'monospace', marginBottom: 6, display: 'flex', alignItems: 'center', gap: 6 }}>
              <Pill size={14} /> ANTIBODY CANDIDATES
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 6 }}>
              {abs.map((a, i) => (
                <div key={a.candidate_id} style={{ background: 'rgba(0,0,0,0.3)', border: `1px solid ${NEON[i % NEON.length]}40`, borderRadius: 8, padding: 8, fontFamily: 'monospace' }}>
                  <div style={{ color: NEON[i % NEON.length], fontSize: 10 }}>{a.candidate_id}</div>
                  <div style={{ fontSize: 9, color: '#666' }}>{a.epitope}</div>
                  <div style={{ fontSize: 11, color: '#00ff88' }}>Kd: {a.affinity_kd_nm?.toFixed(2)} nM</div>
                  <div style={{ fontSize: 10, color: '#00bbff' }}>Develop: {(a.developability * 100)?.toFixed(0)}%</div>
                  <div style={{ fontSize: 10, color: '#ff8800' }}>Tm: {a.stability_tm_c?.toFixed(0)}°C</div>
                  <div style={{ fontSize: 9, color: '#888' }}>cost/dose ${a.manufacturing_cost_usd_per_dose?.toFixed(2)}</div>
                </div>
              ))}
            </div>
          </Glass>
        </div>

        <Glass>
          <div style={{ fontSize: 11, color: '#00ffff', fontFamily: 'monospace', marginBottom: 6, display: 'flex', alignItems: 'center', gap: 6 }}>
            <Zap size={14} /> AUTOMATION PIPELINES · LAB KPIs
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12 }}>
            {autos.map((a, i) => (
              <div key={a.name}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontFamily: 'monospace', fontSize: 11 }}>
                  <span style={{ color: NEON[i % NEON.length] }}>{a.name}</span>
                  <span style={{ color: '#888' }}>{a.status}</span>
                </div>
                <div style={{ background: '#1a1a2e', borderRadius: 4, height: 8, overflow: 'hidden', marginTop: 4 }}>
                  <motion.div animate={{ width: `${a.throughput_pct}%` }} transition={{ duration: 0.6 }} style={{ height: '100%', background: NEON[i % NEON.length] }} />
                </div>
              </div>
            ))}
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 6, marginTop: 10, fontFamily: 'monospace', fontSize: 10 }}>
            <div><span style={{ color: '#666' }}>SUCCESS RATE</span> · <span style={{ color: '#00ff88' }}>{kpis.success_rate_pct?.toFixed(1)}%</span></div>
            <div><span style={{ color: '#666' }}>LIVE PROTOCOLS</span> · <span style={{ color: '#00bbff' }}>{kpis.open_protocols_live}</span></div>
            <div><span style={{ color: '#666' }}>LCL ALERTS</span> · <span style={{ color: kpis.lcl_alerts > 0 ? '#ff3366' : '#00ff88' }}>{kpis.lcl_alerts}</span></div>
            <div><span style={{ color: '#666' }}>MODEL ENSEMBLE</span> · <span style={{ color: '#a855f7' }}>{(r.model_ensemble ?? []).join(' · ')}</span></div>
          </div>
        </Glass>
      </motion.div>
    </IndustryPageShell>
  );
}

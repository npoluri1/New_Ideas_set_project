import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  RadialBarChart, RadialBar, PieChart, Pie, Cell,
} from 'recharts';
import {
  Stethoscope, BedDouble, Users, Activity, Heart, Shield, Brain, AlertTriangle,
  Clock, Pill, ClipboardList, ChevronUp, ChevronDown,
} from 'lucide-react';
import { apiPost } from '../api/client';
import IndustryPageShell, { HospitalScene } from '../components/IndustryPageShell';

const NEON = ['#00ff88', '#00bbff', '#ff8800', '#a855f7', '#ff3366', '#00ffff'];
const G = 'rgba(15,18,32,0.72)';
const B = 'rgba(255,51,102,0.25)';
const Glass = ({ children, accent = B, style = {} }: any) => (
  <div style={{ background: G, backdropFilter: 'blur(14px)', border: `1px solid ${accent}`, borderRadius: 14, padding: 14, ...style }}>
    {children}
  </div>
);

export default function Hospital() {
  const [data, setData] = useState<any>(null);
  const [dept, setDept] = useState('ER');
  const depts = ['ER', 'ICU', 'OR', 'Oncology', 'Cardiology', 'Pediatrics', 'Maternity', 'Radiology'];

  const load = async () => {
    const r = await apiPost('/api/v1/tech/hospital/clinical-ops', { facility_id: 'hosp-mount-sinai-downtown', department: dept });
    setData(r?.result ?? r);
  };
  useEffect(() => { load(); }, [dept]);
  useEffect(() => { const id = setInterval(load, 11000); return () => clearInterval(id); }, [dept]);

  const r = data || {};
  const census = r.overall_census ?? { occupancy_pct: 0, total_beds: 0, occupied: 0 };
  const beds: any[] = r.bed_status ?? [];
  const surgeries: any[] = r.operating_rooms ?? [];
  const staff: any[] = r.staffing_now ?? [];
  const triage: any[] = r.er_triage ?? [];
  const q = r.clinical_quality ?? {};
  const ads = r.ai_decision_support ?? {};
  const sx = r.patient_experience ?? {};

  return (
    <IndustryPageShell
      industryId="hospital"
      industryLabel="Hospital Ops"
      themeColor="#ff3366"
      title="URB Hospital · Live Operations"
      subtitle="ER load · OR throughput · staffing · supply · clinical safety"
      Scene3D={HospitalScene}
    >
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <Glass accent="rgba(255,51,102,0.45)" style={{ marginBottom: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <Stethoscope size={26} color="#ff3366" />
              <div>
                <h1 style={{ margin: 0, fontSize: 20, color: '#fff' }}>URB HospitalOps.Command</h1>
                <div style={{ fontSize: 11, fontFamily: 'monospace', color: '#ff3366' }}>
                  {r.facility_id || 'hosp-mount-sinai-downtown'} · dept {dept} · clinical ops + bed mgmt + OR scheduling + decision support
                </div>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              {depts.map(d => (
                <button key={d} onClick={() => setDept(d)} style={{
                  padding: '5px 10px', fontSize: 10, fontFamily: 'monospace', borderRadius: 6, cursor: 'pointer',
                  background: dept === d ? '#ff336625' : '#0a0e1a', color: dept === d ? '#ff3366' : '#888',
                  border: `1px solid ${dept === d ? '#ff3366' : '#222'}`
                }}>{d}</button>
              ))}
            </div>
          </div>
        </Glass>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: 10, marginBottom: 12 }}>
          <Glass accent="rgba(0,255,136,0.3)">
            <div style={{ fontSize: 10, color: '#888' }}>CENSUS</div>
            <div style={{ fontSize: 24, color: '#00ff88', fontWeight: 700 }}>{census.occupied}/{census.total_beds}</div>
            <div style={{ fontSize: 9, color: '#666' }}>{census.occupancy_pct?.toFixed(1)}% occupancy</div>
          </Glass>
          <Glass accent="rgba(0,187,255,0.3)">
            <div style={{ fontSize: 10, color: '#888' }}>PENDING DC</div>
            <div style={{ fontSize: 24, color: '#00bbff', fontWeight: 700 }}>{census.pending_discharges}</div>
            <div style={{ fontSize: 9, color: '#666' }}>discharge ready</div>
          </Glass>
          <Glass accent="rgba(255,136,0,0.3)">
            <div style={{ fontSize: 10, color: '#888' }}>TRANSFERS IN</div>
            <div style={{ fontSize: 24, color: '#ff8800', fontWeight: 700 }}>{census.incoming_transfers}</div>
            <div style={{ fontSize: 9, color: '#666' }}>awaiting bed</div>
          </Glass>
          <Glass accent="rgba(168,85,247,0.3)">
            <div style={{ fontSize: 10, color: '#888' }}>O/E MORT</div>
            <div style={{ fontSize: 24, color: '#a855f7', fontWeight: 700 }}>{q.mortality_observed_vs_expected?.toFixed(2)}</div>
            <div style={{ fontSize: 9, color: '#666' }}>{q.mortality_observed_vs_expected < 1 ? 'better than expected' : 'worse than expected'}</div>
          </Glass>
          <Glass accent="rgba(255,51,102,0.3)">
            <div style={{ fontSize: 10, color: '#888' }}>SENTINEL 30D</div>
            <div style={{ fontSize: 24, color: '#ff3366', fontWeight: 700 }}>{q.sentinel_events_30d}</div>
            <div style={{ fontSize: 9, color: '#666' }}>events last 30d</div>
          </Glass>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1.5fr 1fr', gap: 12, marginBottom: 12 }}>
          <Glass>
            <div style={{ fontSize: 11, color: '#00ff88', fontFamily: 'monospace', marginBottom: 6 }}>BED STATUS BY WARD</div>
            <div style={{ height: 220 }}>
              <ResponsiveContainer>
                <BarChart data={beds}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                  <XAxis dataKey="ward" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} angle={-25} textAnchor="end" height={50} />
                  <YAxis stroke="#444" tick={{ fontSize: 9, fill: '#666' }} />
                  <Tooltip contentStyle={{ background: '#0a0e1a', border: `1px solid ${B}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} />
                  <Bar dataKey="occupied" fill="#ff3366" stackId="a" />
                  <Bar dataKey="available" fill="#00ff88" stackId="a" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Glass>

          <Glass>
            <div style={{ fontSize: 11, color: '#ff8800', fontFamily: 'monospace', marginBottom: 6 }}>ER TRIAGE ACUITY</div>
            <div style={{ display: 'grid', gap: 4 }}>
              {triage.map((t, i) => (
                <div key={t.acuity} style={{ background: 'rgba(0,0,0,0.3)', border: `1px solid ${i < 2 ? '#ff3366' : '#00ff88'}30`, borderRadius: 8, padding: 8, fontFamily: 'monospace' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: i < 2 ? '#ff3366' : '#00ff88' }}>{t.acuity}</span>
                    <span style={{ color: '#888' }}>{t.patients_waiting} waiting</span>
                  </div>
                  <div style={{ fontSize: 10, color: '#ccc' }}>Avg wait: {t.wait_time_min?.toFixed(0)} min · det-risk {t.deterioration_risk_score?.toFixed(2)}</div>
                </div>
              ))}
            </div>
          </Glass>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 12 }}>
          <Glass>
            <div style={{ fontSize: 11, color: '#a855f7', fontFamily: 'monospace', marginBottom: 6 }}>OPERATING ROOMS (live)</div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 6 }}>
              {surgeries.map((s, i) => (
                <div key={s.or_id} style={{ background: 'rgba(0,0,0,0.3)', border: '1px solid #1a1a2e', borderRadius: 8, padding: 8, fontFamily: 'monospace' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: NEON[i % NEON.length] }}>{s.or_id}</span>
                    <span style={{ fontSize: 9, color: s.status === 'in_progress' ? '#ff8800' : s.status === 'scheduled' ? '#00bbff' : '#00ff88' }}>{s.status}</span>
                  </div>
                  <div style={{ fontSize: 11, color: '#fff', fontWeight: 600 }}>{s.procedure}</div>
                  <div style={{ fontSize: 10, color: '#888' }}>{s.surgeon_lead} · {s.scheduled_min}min · risk {s.patient_risk}</div>
                  <div style={{ fontSize: 9, color: '#00ffff', marginTop: 3 }}>AI assist: {s.ai_assist}</div>
                </div>
              ))}
            </div>
          </Glass>

          <Glass>
            <div style={{ fontSize: 11, color: '#00bbff', fontFamily: 'monospace', marginBottom: 6 }}>CLINICAL STAFFING (now)</div>
            <div style={{ display: 'grid', gap: 4 }}>
              {staff.map((s, i) => (
                <div key={s.role} style={{ background: 'rgba(0,0,0,0.3)', borderRadius: 8, padding: 8, fontFamily: 'monospace' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: NEON[i % NEON.length], fontWeight: 700 }}>{s.role}</span>
                    <span style={{ color: '#888' }}>{s.on_duty}/{s.scheduled} on duty</span>
                  </div>
                  <div style={{ background: '#1a1a2e', borderRadius: 4, height: 6, overflow: 'hidden', marginTop: 4 }}>
                    <div style={{ width: `${(s.on_duty / s.scheduled) * 100}%`, height: '100%', background: NEON[i % NEON.length] }} />
                  </div>
                  <div style={{ fontSize: 10, color: '#888', marginTop: 3 }}>
                    fatigue {s.fatigued} · skill-mix {(s.skill_mix_score * 100).toFixed(0)}% · ratio {s.patient_ratio}
                  </div>
                </div>
              ))}
            </div>
          </Glass>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 12 }}>
          <Glass>
            <div style={{ fontSize: 11, color: '#00ffff', fontFamily: 'monospace', marginBottom: 6 }}>CLINICAL QUALITY</div>
            <div style={{ fontFamily: 'monospace', fontSize: 11, display: 'grid', gap: 4 }}>
              <div><span style={{ color: '#666' }}>Readmit 30d:</span> <span style={{ color: '#ff8800' }}>{q.readmission_30d_pct?.toFixed(1)}%</span></div>
              <div><span style={{ color: '#666' }}>Hand hygiene:</span> <span style={{ color: '#00ff88' }}>{q.hand_hygiene_compliance_pct?.toFixed(1)}%</span></div>
              <div><span style={{ color: '#666' }}>Med rec:</span> <span style={{ color: '#00bbff' }}>{q.med_rec_reconciliation_pct?.toFixed(1)}%</span></div>
              <div><span style={{ color: '#666' }}>Sentinels:</span> <span style={{ color: '#ff3366' }}>{q.sentinel_events_30d}</span></div>
            </div>
          </Glass>
          <Glass>
            <div style={{ fontSize: 11, color: '#ff8800', fontFamily: 'monospace', marginBottom: 6, display: 'flex', alignItems: 'center', gap: 6 }}><Brain size={14} /> AI DECISION SUPPORT</div>
            <div style={{ fontFamily: 'monospace', fontSize: 11, display: 'grid', gap: 4 }}>
              <div><span style={{ color: '#666' }}>Alerts/hr:</span> <span style={{ color: '#00ff88' }}>{ads.alerts_last_hour}</span></div>
              <div><span style={{ color: '#666' }}>TPR:</span> <span style={{ color: '#00bbff' }}>{ads.true_positive_rate?.toFixed(3)}</span></div>
              <div><span style={{ color: '#666' }}>Clinician accept:</span> <span style={{ color: '#a855f7' }}>{ads.clinician_acceptance_pct?.toFixed(1)}%</span></div>
              <div><span style={{ color: '#666' }}>Supplies OK:</span> <span style={{ color: '#00ff88' }}>✓</span></div>
            </div>
          </Glass>
          <Glass>
            <div style={{ fontSize: 11, color: '#00ff88', fontFamily: 'monospace', marginBottom: 6 }}>PATIENT EXPERIENCE</div>
            <div style={{ fontFamily: 'monospace', fontSize: 11, display: 'grid', gap: 4 }}>
              <div><span style={{ color: '#666' }}>NPS 30d:</span> <span style={{ color: sx.nps_last_30d > 50 ? '#00ff88' : '#ff8800' }}>{sx.nps_last_30d}</span></div>
              <div><span style={{ color: '#666' }}>Avg ER wait:</span> <span style={{ color: '#00bbff' }}>{sx.avg_wait_time_er_min?.toFixed(0)} min</span></div>
              <div><span style={{ color: '#666' }}>DC med rec:</span> <span style={{ color: '#a855f7' }}>{sx.discharge_med_rec_pct?.toFixed(0)}%</span></div>
              <div><span style={{ color: '#666' }}>Models:</span> <span style={{ color: '#00ffff', fontSize: 9 }}>{(r.model_ensemble ?? []).join(' · ')}</span></div>
            </div>
          </Glass>
        </div>
      </motion.div>
    </IndustryPageShell>
  );
}

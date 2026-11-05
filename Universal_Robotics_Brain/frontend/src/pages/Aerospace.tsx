import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  AreaChart, Area,
} from 'recharts';
import {
  Plane, Compass, Activity, AlertTriangle, Wind, Navigation2,
  CloudRain, Fuel, Map, Radio, Layers,
} from 'lucide-react';
import { apiPost } from '../api/client';
import IndustryPageShell, { AerospaceScene } from '../components/IndustryPageShell';

const G = 'rgba(15,18,32,0.72)';
const B = 'rgba(0,187,255,0.25)';
const Glass = ({ children, accent = B, style = {} }: any) => (
  <div style={{ background: G, backdropFilter: 'blur(14px)', border: `1px solid ${accent}`, borderRadius: 14, padding: 14, ...style }}>
    {children}
  </div>
);

export default function Aerospace() {
  const [data, setData] = useState<any>(null);
  const [phase, setPhase] = useState('cruise');
  const phases = ['taxi', 'takeoff', 'climb', 'cruise', 'descent', 'approach', 'landing'];

  const load = async () => {
    const r = await apiPost('/api/v1/tech/aerospace/flight-deck', { flight_id: 'URB-AVA-7421', phase });
    setData(r?.result ?? r);
  };
  useEffect(() => { load(); }, [phase]);
  useEffect(() => { const id = setInterval(load, 10000); return () => clearInterval(id); }, [phase]);

  const r = data || {};
  const ins = r.instruments || {};
  const engines: any[] = r.engines ?? [];
  const nav = r.navigation ?? { waypoints: [], eta_min: 0, tcas_alerts: 0, weather_radar_pct: 0, separation_nm: 5 };
  const env = r.aerodynamic_envelope || { alpha_deg: 5, cl: 0.5, cd: 0.05, lift_to_drag: 12 };
  const cabin = r.cabin_systems || {};
  const buses: any[] = r.avionics_buses ?? [];
  const alerts: any[] = r.predictive_alerts ?? [];
  const fuel = r.fuel_remaining_kg ?? 0;

  return (
    <IndustryPageShell
      industryId="aerospace"
      industryLabel="Aerospace"
      themeColor="#00bbff"
      title="URB Aerospace · Flight Deck"
      subtitle="URB-AVA-7421 · flight envelope · engines · avionics buses"
      Scene3D={AerospaceScene}
    >
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <Glass accent="rgba(0,187,255,0.45)" style={{ marginBottom: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <Plane size={26} color="#00bbff" />
              <div>
                <h1 style={{ margin: 0, fontSize: 20, color: '#fff' }}>URB Aerospace · Flight Deck</h1>
                <div style={{ fontSize: 11, fontFamily: 'monospace', color: '#00bbff' }}>{r.flight_id} · phase {phase.toUpperCase()} · airframe {r.airframe || 'URB-AVA-777X-deriv'}</div>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              {phases.map(p => (
                <button key={p} onClick={() => setPhase(p)} style={{
                  padding: '5px 10px', fontSize: 10, fontFamily: 'monospace', borderRadius: 6, cursor: 'pointer',
                  background: phase === p ? '#00bbff25' : '#0a0e1a', color: phase === p ? '#00bbff' : '#888',
                  border: `1px solid ${phase === p ? '#00bbff' : '#222'}`
                }}>{p}</button>
              ))}
            </div>
          </div>
        </Glass>

        {/* Primary Flight Display */}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 10, marginBottom: 12 }}>
          <Glass accent="rgba(0,255,136,0.35)">
            <div style={{ fontSize: 10, color: '#888', fontFamily: 'monospace' }}>AIRSPEED</div>
            <div style={{ fontSize: 36, fontWeight: 700, color: '#00ff88' }}>{ins.airspeed_kias?.toFixed(0)}<span style={{ fontSize: 12, color: '#666' }}> kts</span></div>
            <div style={{ fontSize: 10, color: '#666' }}>Mach {ins.mach?.toFixed(2)}</div>
          </Glass>
          <Glass accent="rgba(0,187,255,0.35)">
            <div style={{ fontSize: 10, color: '#888', fontFamily: 'monospace' }}>ALTITUDE</div>
            <div style={{ fontSize: 36, fontWeight: 700, color: '#00bbff' }}>{ins.altitude_ft?.toLocaleString()}<span style={{ fontSize: 12, color: '#666' }}> ft</span></div>
            <div style={{ fontSize: 10, color: '#666' }}>V/S {ins.vertical_speed_fpm} fpm</div>
          </Glass>
          <Glass accent="rgba(168,85,247,0.35)">
            <div style={{ fontSize: 10, color: '#888', fontFamily: 'monospace' }}>HEADING</div>
            <div style={{ fontSize: 36, fontWeight: 700, color: '#a855f7' }}>{ins.heading_deg?.toFixed(0)}<span style={{ fontSize: 12, color: '#666' }}>°</span></div>
            <div style={{ fontSize: 10, color: '#666' }}>pitch {ins.pitch_deg?.toFixed(1)}° · roll {ins.roll_deg?.toFixed(1)}°</div>
          </Glass>
          <Glass accent="rgba(255,136,0,0.35)">
            <div style={{ fontSize: 10, color: '#888', fontFamily: 'monospace' }}>FUEL REMAINING</div>
            <div style={{ fontSize: 36, fontWeight: 700, color: '#ff8800' }}>{(fuel / 1000).toFixed(1)}<span style={{ fontSize: 12, color: '#666' }}> t</span></div>
            <div style={{ fontSize: 10, color: '#666' }}>ETA {nav.eta_min} min</div>
          </Glass>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1.4fr 1fr', gap: 12, marginBottom: 12 }}>
          <Glass>
            <div style={{ fontSize: 11, color: '#00ff88', fontFamily: 'monospace', marginBottom: 8 }}>ENGINES</div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
              {engines.map((e, i) => (
                <div key={e.engine_id} style={{ background: 'rgba(0,0,0,0.3)', border: '1px solid #1a1a2e', borderRadius: 8, padding: 8, fontFamily: 'monospace' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                    <span style={{ color: '#00ff88', fontSize: 11 }}>{e.engine_id}</span>
                    <span style={{ fontSize: 9, color: e.vibration_g > 1.5 ? '#ff3366' : '#666' }}>vib {e.vibration_g.toFixed(2)}g</span>
                  </div>
                  <div style={{ fontSize: 10, color: '#ccc' }}>N1: <b>{e.n1_pct.toFixed(1)}%</b></div>
                  <div style={{ fontSize: 10, color: '#ccc' }}>N2: <b>{e.n2_pct.toFixed(1)}%</b></div>
                  <div style={{ fontSize: 10, color: '#ccc' }}>EGT: <b>{e.egt_c.toFixed(0)}°C</b></div>
                  <div style={{ fontSize: 10, color: '#00bbff' }}>Fuel: {e.fuel_flow_kg_hr.toFixed(0)} kg/h</div>
                  <div style={{ fontSize: 10, color: '#888' }}>Oil {e.oil_pressure_psi.toFixed(0)} psi · {e.oil_temp_c.toFixed(0)}°C</div>
                </div>
              ))}
            </div>

            <div style={{ marginTop: 12, fontSize: 11, color: '#a855f7', fontFamily: 'monospace', marginBottom: 6 }}>AERODYNAMIC ENVELOPE</div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 8 }}>
              <Glass accent="#00ff8830" style={{ padding: 8 }}>
                <div style={{ fontSize: 9, color: '#666' }}>ALPHA</div>
                <div style={{ fontSize: 18, color: '#00ff88', fontWeight: 700 }}>{env.alpha_deg?.toFixed(1)}°</div>
              </Glass>
              <Glass accent="#00bbff30" style={{ padding: 8 }}>
                <div style={{ fontSize: 9, color: '#666' }}>LIFT COEF</div>
                <div style={{ fontSize: 18, color: '#00bbff', fontWeight: 700 }}>{env.cl?.toFixed(3)}</div>
              </Glass>
              <Glass accent="#a855f730" style={{ padding: 8 }}>
                <div style={{ fontSize: 9, color: '#666' }}>DRAG COEF</div>
                <div style={{ fontSize: 18, color: '#a855f7', fontWeight: 700 }}>{env.cd?.toFixed(3)}</div>
              </Glass>
              <Glass accent="#ff880030" style={{ padding: 8 }}>
                <div style={{ fontSize: 9, color: '#666' }}>L/D</div>
                <div style={{ fontSize: 18, color: '#ff8800', fontWeight: 700 }}>{env.lift_to_drag?.toFixed(1)}</div>
              </Glass>
            </div>
          </Glass>

          <Glass>
            <div style={{ fontSize: 11, color: '#00ffff', fontFamily: 'monospace', marginBottom: 6, display: 'flex', alignItems: 'center', gap: 6 }}>
              <Map size={14} /> NAVIGATION · {nav.route}
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 6, marginBottom: 8 }}>
              <div><div style={{ fontSize: 9, color: '#666' }}>SEPARATION</div><div style={{ color: '#00ff88', fontFamily: 'monospace' }}>{nav.separation_nm?.toFixed(1)} nm</div></div>
              <div><div style={{ fontSize: 9, color: '#666' }}>TCAS</div><div style={{ color: nav.tcas_alerts > 2 ? '#ff3366' : '#00ff88', fontFamily: 'monospace' }}>{nav.tcas_alerts} alerts</div></div>
              <div><div style={{ fontSize: 9, color: '#666' }}>WX</div><div style={{ color: '#00bbff', fontFamily: 'monospace' }}>{nav.weather_radar_pct?.toFixed(0)}%</div></div>
            </div>
            <div style={{ maxHeight: 240, overflowY: 'auto' }}>
              {(nav.waypoints ?? []).map((w: any, i: number) => (
                <div key={w.id} style={{ display: 'grid', gridTemplateColumns: '60px 1fr 60px 60px', gap: 6, padding: '4px 6px', borderBottom: '1px dashed #1a1a2e', fontFamily: 'monospace', fontSize: 10 }}>
                  <span style={{ color: '#00ff88' }}>{w.id}</span>
                  <span style={{ color: '#ccc' }}>{w.name}</span>
                  <span style={{ color: '#00bbff' }}>{w.altitude_ft.toLocaleString()}ft</span>
                  <span style={{ color: '#888' }}>{w.distance_nm?.toFixed(0)}nm</span>
                </div>
              ))}
            </div>
          </Glass>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
          <Glass>
            <div style={{ fontSize: 11, color: '#ff8800', fontFamily: 'monospace', marginBottom: 6 }}>CABIN SYSTEMS</div>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 8 }}>
              <div><div style={{ fontSize: 9, color: '#666' }}>TEMP</div><div style={{ color: '#00ff88', fontFamily: 'monospace' }}>{cabin.cabin_temp_c?.toFixed(1)}°C</div></div>
              <div><div style={{ fontSize: 9, color: '#666' }}>HUMIDITY</div><div style={{ color: '#00bbff', fontFamily: 'monospace' }}>{cabin.cabin_humidity_pct?.toFixed(0)}%</div></div>
              <div><div style={{ fontSize: 9, color: '#666' }}>CABIN ALT</div><div style={{ color: '#a855f7', fontFamily: 'monospace' }}>{cabin.cabin_altitude_ft?.toLocaleString()}ft</div></div>
              <div><div style={{ fontSize: 9, color: '#666' }}>O₂</div><div style={{ color: '#00ff88', fontFamily: 'monospace' }}>{cabin.oxygen_pct?.toFixed(1)}%</div></div>
              <div><div style={{ fontSize: 9, color: '#666' }}>OAT</div><div style={{ color: '#00ffff', fontFamily: 'monospace' }}>{ins.outside_air_temp_c?.toFixed(0)}°C</div></div>
              <div><div style={{ fontSize: 9, color: '#666' }}>SAFETY</div><div style={{ color: '#ff8800', fontFamily: 'monospace' }}>{(r.safety_score * 100)?.toFixed(1)}%</div></div>
            </div>
            <div style={{ fontSize: 11, color: '#ff8800', fontFamily: 'monospace', marginTop: 10, marginBottom: 6 }}>PREDICTIVE ALERTS</div>
            {alerts.map((a, i) => (
              <div key={i} style={{ background: 'rgba(0,0,0,0.25)', borderRadius: 8, padding: 8, marginBottom: 6, fontFamily: 'monospace', fontSize: 10 }}>
                <div style={{ color: '#ff8800' }}>{a.system} · fail in {a.predicted_failure_in_flights ?? a.predicted_failure_in_hrs} {a.predicted_failure_in_flights ? 'fl' : 'hr'}</div>
                <div style={{ color: '#888' }}>{a.part} (conf {a.confidence})</div>
                <div style={{ color: '#00ff88' }}>{a.recommendation}</div>
              </div>
            ))}
          </Glass>
          <Glass>
            <div style={{ fontSize: 11, color: '#a855f7', fontFamily: 'monospace', marginBottom: 6 }}>AVIONICS BUSES</div>
            {buses.map((b, i) => (
              <div key={b.bus} style={{ display: 'grid', gridTemplateColumns: '1fr 80px 80px 90px', gap: 6, padding: '6px 0', borderBottom: '1px solid #1a1a2e', fontFamily: 'monospace', fontSize: 10 }}>
                <span style={{ color: '#00ff88' }}>{b.bus}</span>
                <span style={{ color: b.status === 'ok' ? '#00ff88' : b.status === 'degraded' ? '#ff8800' : '#ff3366' }}>{b.status}</span>
                <span style={{ color: '#00bbff' }}>{b.latency_ms}ms</span>
                <div style={{ background: '#1a1a2e', borderRadius: 4, height: 8, overflow: 'hidden', position: 'relative' }}>
                  <div style={{ width: `${Math.min(100, b.throughput_kbps / 80)}%`, height: '100%', background: '#00ff88' }} />
                </div>
              </div>
            ))}
          </Glass>
        </div>
      </motion.div>
    </IndustryPageShell>
  );
}

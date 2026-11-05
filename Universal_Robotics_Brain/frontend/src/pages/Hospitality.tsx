import React, { useEffect, useRef, useState } from 'react';
import { motion } from 'framer-motion';
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  BarChart, Bar, RadialBarChart, RadialBar, PieChart, Pie, Cell,
} from 'recharts';
import {
  Hotel, Users, Star, Coffee, BedDouble, Sparkles, BellRing, Globe2, Wallet,
  TrendingUp, ShoppingBag, Heart, MapPin, Crown, Wifi, Phone, Calendar,
  ChevronUp, ChevronDown, Activity, MessageSquare, Send, ShieldCheck, Brain,
} from 'lucide-react';
import { apiPost } from '../api/client';
import IndustryPageShell, { HospitalityScene } from '../components/IndustryPageShell';

const NEON = ['#00ff88', '#00bbff', '#ff8800', '#a855f7', '#ff3366', '#00ffff'];
const BG = 'rgba(15,18,32,0.72)';
const BORDER = 'rgba(0,255,136,0.25)';
const Glass = ({ children, accent = BORDER, style = {} }: any) => (
  <div style={{ background: BG, backdropFilter: 'blur(14px)', border: `1px solid ${accent}`, borderRadius: 14, padding: 16, ...style }}>
    {children}
  </div>
);

export default function Hospitality() {
  const [data, setData] = useState<any>(null);
  const [vertical, setVertical] = useState('hotel');
  const [tick, setTick] = useState(0);

  const load = async () => {
    const r = await apiPost('/api/v1/tech/hospitality/guest-experience', { vertical, property_id: 'prop-grandluxe-marina-01' });
    setData(r?.result ?? r);
  };
  useEffect(() => { load(); }, [vertical]);
  useEffect(() => { const id = setInterval(() => setTick(t => t + 1), 8000); return () => clearInterval(id); }, []);
  useEffect(() => { if (tick) load(); }, [tick]);

  const result = data || {};
  const occupancy = result.occupancy || { rooms_occupied: 0, rooms_total: 480, occupancy_pct: 0, adr_usd: 0, revpar_usd: 0 };
  const guests: any[] = (result.guests_in_house ?? []).slice(0, 9);
  const floors: any[] = result.floors ?? [];
  const fbos: any[] = result.fb_outlets ?? [];
  const sentiment: any[] = result.guest_sentiment_24h ?? [];
  const concierge: any[] = result.concierge_pipelines ?? [];
  const revMix = result.revenue_mix_today_usd ?? {};
  const kpis = result.kpis ?? {};

  const mixData = Object.entries(revMix).map(([k, v]: any) => ({ name: k, value: v }));

  return (
    <IndustryPageShell
      industryId="hospitality"
      industryLabel="Hospitality"
      themeColor="#00ff88"
      title="URB Hospitality.GuestSphere"
      subtitle="vert: HOTEL · concierge + revenue + sentiment"
      Scene3D={HospitalityScene}
    >
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }}>
        <Glass accent="rgba(0,255,136,0.45)" style={{ marginBottom: 14 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <Hotel size={26} color="#00ff88" />
              <div>
                <h1 style={{ margin: 0, fontSize: 22, color: '#fff', letterSpacing: 0.5 }}>URB Hospitality.GuestSphere</h1>
                <div style={{ fontSize: 11, fontFamily: 'monospace', color: '#00ff88' }}>vert: {vertical.toUpperCase()} · concierge + revenue + sentiment</div>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              {['hotel', 'resort', 'restaurant', 'cruise', 'spa', 'casino', 'tour'].map(v => (
                <button key={v} onClick={() => setVertical(v)} style={{
                  padding: '6px 12px', fontSize: 11, fontFamily: 'monospace', borderRadius: 8, cursor: 'pointer',
                  background: vertical === v ? '#00ff8820' : '#0a0e1a', color: vertical === v ? '#00ff88' : '#888',
                  border: `1px solid ${vertical === v ? '#00ff88' : '#222'}`
                }}>{v}</button>
              ))}
            </div>
          </div>
        </Glass>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: 10, marginBottom: 14 }}>
          <Glass><div style={{ fontSize: 10, color: '#888', fontFamily: 'monospace' }}>OCCUPANCY</div><div style={{ fontSize: 26, color: '#00ff88', fontWeight: 700 }}>{occupancy.occupancy_pct?.toFixed(1)}%</div><div style={{ fontSize: 10, color: '#666' }}>{occupancy.rooms_occupied}/{occupancy.rooms_total} rooms</div></Glass>
          <Glass><div style={{ fontSize: 10, color: '#888', fontFamily: 'monospace' }}>ADR</div><div style={{ fontSize: 26, color: '#00bbff', fontWeight: 700 }}>${occupancy.adr_usd?.toFixed(0)}</div><div style={{ fontSize: 10, color: '#666' }}>avg daily rate</div></Glass>
          <Glass><div style={{ fontSize: 10, color: '#888', fontFamily: 'monospace' }}>REVPAR</div><div style={{ fontSize: 26, color: '#ff8800', fontWeight: 700 }}>${occupancy.revpar_usd?.toFixed(0)}</div><div style={{ fontSize: 10, color: '#666' }}>revenue / available room</div></Glass>
          <Glass><div style={{ fontSize: 10, color: '#888', fontFamily: 'monospace' }}>REPEAT SHARE</div><div style={{ fontSize: 26, color: '#a855f7', fontWeight: 700 }}>{kpis.repeat_guest_share_pct?.toFixed(0)}%</div><div style={{ fontSize: 10, color: '#666' }}>loyalty repeat guests</div></Glass>
          <Glass><div style={{ fontSize: 10, color: '#888', fontFamily: 'monospace' }}>SATISFACTION</div><div style={{ fontSize: 26, color: '#00ffff', fontWeight: 700 }}>{(kpis.average_satisfaction * 100)?.toFixed(1)}</div><div style={{ fontSize: 10, color: '#666' }}>/ 100 composite index</div></Glass>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1.4fr 1fr', gap: 12, marginBottom: 14 }}>
          <Glass>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}>
              <div style={{ fontSize: 11, color: '#00bbff', fontFamily: 'monospace' }}>GUESTS IN-HOUSE (live)</div>
              <div style={{ fontSize: 10, color: '#888' }}>{guests.length} shown / {(result.guests_in_house ?? []).length} total</div>
            </div>
            <div style={{ display: 'grid', gap: 6, maxHeight: 320, overflowY: 'auto' }}>
              {guests.map((g, i) => (
                <div key={g.guest_id} style={{ border: `1px solid ${NEON[i % NEON.length]}30`, borderRadius: 10, padding: 10, background: 'rgba(0,0,0,0.25)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                      <Crown size={14} color={NEON[i % NEON.length]} />
                      <span style={{ fontFamily: 'monospace', fontSize: 11, color: NEON[i % NEON.length] }}>{g.segment}</span>
                      <span style={{ fontFamily: 'monospace', fontSize: 10, color: '#666' }}>· {g.name_cipher}</span>
                    </div>
                    <span style={{ fontSize: 10, fontFamily: 'monospace', color: '#888' }}>{g.concierge_agent}</span>
                  </div>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 4, fontSize: 10, fontFamily: 'monospace' }}>
                    <div><span style={{ color: '#666' }}>NIGHTS</span> <span style={{ color: '#fff' }}>{g.nights}</span></div>
                    <div><span style={{ color: '#666' }}>RATE</span> <span style={{ color: '#00ff88' }}>${g.room_rate_usd}</span></div>
                    <div><span style={{ color: '#666' }}>SPEND</span> <span style={{ color: '#00bbff' }}>${g.spend_today_usd}</span></div>
                    <div><span style={{ color: '#666' }}>NPS</span> <span style={{ color: g.nps_predicted > 50 ? '#00ff88' : g.nps_predicted > 0 ? '#ff8800' : '#ff3366' }}>{g.nps_predicted}</span></div>
                  </div>
                  <div style={{ marginTop: 5, display: 'flex', gap: 4, flexWrap: 'wrap' }}>
                    {g.preferences?.map((p: string, j: number) => (
                      <span key={j} style={{ fontSize: 9, padding: '1px 6px', background: '#0a0e1a', border: '1px solid #222', borderRadius: 4, color: '#aaa', fontFamily: 'monospace' }}>{p.replace(/_/g, ' ')}</span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </Glass>

          <Glass>
            <div style={{ fontSize: 11, color: '#ff8800', fontFamily: 'monospace', marginBottom: 8 }}>REVENUE MIX TODAY</div>
            <div style={{ height: 200 }}>
              <ResponsiveContainer>
                <PieChart>
                  <Pie data={mixData} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={45} outerRadius={80} paddingAngle={3}>
                    {mixData.map((_, i) => <Cell key={i} fill={NEON[i % NEON.length]} />)}
                  </Pie>
                  <Tooltip contentStyle={{ background: '#0a0e1a', border: `1px solid ${BORDER}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 11 }} formatter={(v: any) => `$${Number(v).toLocaleString()}`} />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 4 }}>
              {mixData.map((d, i) => (
                <div key={d.name} style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: 10, fontFamily: 'monospace' }}>
                  <div style={{ width: 8, height: 8, borderRadius: 2, background: NEON[i % NEON.length] }} />
                  <span style={{ color: '#888' }}>{d.name.replace(/_/g, ' ')}</span>
                  <span style={{ marginLeft: 'auto', color: '#fff' }}>${(d.value / 1000).toFixed(1)}k</span>
                </div>
              ))}
            </div>
          </Glass>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 14 }}>
          <Glass>
            <div style={{ fontSize: 11, color: '#a855f7', fontFamily: 'monospace', marginBottom: 8 }}>FLOOR OCCUPANCY</div>
            <div style={{ height: 200 }}>
              <ResponsiveContainer>
                <BarChart data={floors}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                  <XAxis dataKey="floor" stroke="#444" tick={{ fontSize: 9, fill: '#666' }} />
                  <YAxis stroke="#444" tick={{ fontSize: 9, fill: '#666' }} />
                  <Tooltip contentStyle={{ background: '#0a0e1a', border: `1px solid ${BORDER}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} />
                  <Bar dataKey="occupied" fill="#00ff88" stackId="a" />
                  <Bar dataKey="vacant_ready" fill="#00bbff" stackId="a" />
                  <Bar dataKey="vacant_dirty" fill="#ff3366" stackId="a" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Glass>
          <Glass>
            <div style={{ fontSize: 11, color: '#00ffff', fontFamily: 'monospace', marginBottom: 8 }}>F&B OUTLETS (live)</div>
            <div style={{ display: 'grid', gap: 6, maxHeight: 200, overflowY: 'auto' }}>
              {fbos.map((f, i) => (
                <div key={f.id} style={{ border: '1px solid #1a1a2e', borderRadius: 8, padding: 8, fontFamily: 'monospace', fontSize: 10, display: 'grid', gridTemplateColumns: '1fr auto auto' }}>
                  <div>
                    <div style={{ color: NEON[i % NEON.length], fontSize: 11, fontWeight: 700 }}>{f.name}</div>
                    <div style={{ color: '#666' }}>{f.covers_today} covers · turn {f.avg_table_turn_min}m · {f.queue_min}m queue</div>
                  </div>
                  <div style={{ textAlign: 'right', color: '#00ff88' }}>${(f.revenue_usd / 1000).toFixed(1)}k</div>
                  <div style={{ textAlign: 'right', color: f.yoy_pct > 0 ? '#00ff88' : '#ff3366' }}>{f.yoy_pct > 0 ? <ChevronUp size={12} /> : <ChevronDown size={12} />} {f.yoy_pct.toFixed(1)}%</div>
                </div>
              ))}
            </div>
          </Glass>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
          <Glass>
            <div style={{ fontSize: 11, color: '#00ff88', fontFamily: 'monospace', marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}>
              <Brain size={14} /> CONCIERGE AGENT PIPELINE
            </div>
            <div style={{ display: 'grid', gap: 6 }}>
              {concierge.map((c, i) => (
                <div key={c.id} style={{ background: 'rgba(0,0,0,0.3)', border: '1px solid #1a1a2e', borderRadius: 8, padding: 10 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                    <span style={{ fontFamily: 'monospace', color: NEON[i % NEON.length], fontSize: 11 }}>{c.id} · {c.guest}</span>
                    <span style={{ fontFamily: 'monospace', fontSize: 10, color: c.status === 'confirmed' ? '#00ff88' : c.status === 'in_progress' ? '#ff8800' : '#00bbff' }}>{c.status}</span>
                  </div>
                  <div style={{ fontSize: 11, color: '#ccc' }}>{c.request}</div>
                  <div style={{ marginTop: 6, display: 'flex', gap: 4 }}>
                    {c.agent_steps?.map((s: string, j: number) => (
                      <span key={j} style={{ fontSize: 9, padding: '2px 6px', borderRadius: 4, background: NEON[i % NEON.length] + '15', color: NEON[i % NEON.length], fontFamily: 'monospace', border: `1px solid ${NEON[i % NEON.length]}40` }}>
                        {j + 1}·{s}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </Glass>
          <Glass>
            <div style={{ fontSize: 11, color: '#ff3366', fontFamily: 'monospace', marginBottom: 8 }}>SENTIMENT CHANNELS · 24h</div>
            <div style={{ height: 200 }}>
              <ResponsiveContainer>
                <BarChart data={sentiment} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                  <XAxis type="number" stroke="#444" tick={{ fontSize: 9, fill: '#666' }} domain={[0, 1]} />
                  <YAxis type="category" dataKey="channel" stroke="#444" tick={{ fontSize: 9, fill: '#666' }} width={90} />
                  <Tooltip contentStyle={{ background: '#0a0e1a', border: `1px solid ${BORDER}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} />
                  <Bar dataKey="score" fill="#00ff88" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div style={{ fontSize: 10, fontFamily: 'monospace', color: '#666', marginTop: 6 }}>
              Channels: {sentiment.map(s => s.channel).join(' · ')}
            </div>
          </Glass>
        </div>
      </motion.div>
    </IndustryPageShell>
  );
}

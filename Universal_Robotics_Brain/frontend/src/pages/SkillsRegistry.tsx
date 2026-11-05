import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  ScatterChart, Scatter, ZAxis,
} from 'recharts';
import {
  Plug, Database, Sparkles, Wrench, Code, Globe, Search, GitBranch,
  ShieldCheck, Activity, Layers, Server, GitMerge, Bot, Zap, Cpu,
} from 'lucide-react';
import { apiPost } from '../api/client';
import IndustryPageShell, { SkillsScene } from '../components/IndustryPageShell';

const NEON = ['#00ff88', '#00bbff', '#ff8800', '#a855f7', '#ff3366', '#00ffff'];
const G = 'rgba(15,18,32,0.72)';
const B = 'rgba(0,255,136,0.25)';
const Glass = ({ children, accent = B, style = {} }: any) => (
  <div style={{ background: G, backdropFilter: 'blur(14px)', border: `1px solid ${accent}`, borderRadius: 14, padding: 14, ...style }}>
    {children}
  </div>
);

export default function SkillsRegistry() {
  const [data, setData] = useState<any>(null);
  const [agent, setAgent] = useState('claude-opus-4-8');
  const agents = ['claude-opus-4-8', 'claude-sonnet-4-6', 'claude-haiku-4-5', 'claude-mythos-preview'];

  const load = async () => {
    const r = await apiPost('/api/v1/tech/skills/registry', { use_agent: agent });
    setData(r?.result ?? r);
  };
  useEffect(() => { load(); }, [agent]);
  useEffect(() => { const id = setInterval(load, 14000); return () => clearInterval(id); }, [agent]);

  const r = data || {};
  const mcps: any[] = r.mcp_servers ?? [];
  const rags: any[] = r.rag_collections ?? [];
  const skills: any[] = r.skills ?? [];
  const stats = r.stats ?? {};
  const kpis = r.kpis ?? {};

  return (
    <IndustryPageShell
      industryId="skills_registry"
      industryLabel="Skills Registry"
      themeColor="#00ff88"
      title="URB AgentSkills.Registry"
      subtitle="MCP · RAG · Agent Skills — 3 Pillars Framework"
      Scene3D={SkillsScene}
    >
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <Glass accent="rgba(0,255,136,0.45)" style={{ marginBottom: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <Sparkles size={26} color="#00ff88" />
              <div>
                <h1 style={{ margin: 0, fontSize: 20, color: '#fff' }}>URB AgentSkills.Registry</h1>
                <div style={{ fontSize: 11, fontFamily: 'monospace', color: '#00ff88' }}>
                  MCP · RAG · Agent Skills — 3 Pillars Framework (per Andrew Joubert)
                </div>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              {agents.map(a => (
                <button key={a} onClick={() => setAgent(a)} style={{
                  padding: '5px 10px', fontSize: 10, fontFamily: 'monospace', borderRadius: 6, cursor: 'pointer',
                  background: agent === a ? '#00ff8820' : '#0a0e1a', color: agent === a ? '#00ff88' : '#888',
                  border: `1px solid ${agent === a ? '#00ff88' : '#222'}`
                }}>{a.replace('claude-', '')}</button>
              ))}
            </div>
          </div>
        </Glass>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: 10, marginBottom: 12 }}>
          <Glass accent="#00bbff30"><div style={{ fontSize: 10, color: '#666' }}>MCP TUNNELS</div><div style={{ fontSize: 22, color: '#00bbff', fontWeight: 700 }}>{mcps.reduce((a, s) => a + s.tunnels_open, 0)}</div><div style={{ fontSize: 9, color: '#444' }}>across {mcps.length} servers</div></Glass>
          <Glass accent="#a855f730"><div style={{ fontSize: 10, color: '#666' }}>RAG DOCS</div><div style={{ fontSize: 22, color: '#a855f7', fontWeight: 700 }}>{stats.rag_documents_total?.toLocaleString()}</div><div style={{ fontSize: 9, color: '#444' }}>across {rags.length} collections</div></Glass>
          <Glass accent="#00ff8830"><div style={{ fontSize: 10, color: '#666' }}>SKILLS</div><div style={{ fontSize: 22, color: '#00ff88', fontWeight: 700 }}>{stats.skills_total}</div><div style={{ fontSize: 9, color: '#444' }}>{stats.skills_active_24h} active 24h</div></Glass>
          <Glass accent="#ff880030"><div style={{ fontSize: 10, color: '#666' }}>DEPREC SOON</div><div style={{ fontSize: 22, color: '#ff8800', fontWeight: 700 }}>{stats.skills_deprecated_soon}</div><div style={{ fontSize: 9, color: '#444' }}>&lt;30 days</div></Glass>
          <Glass accent="#ff336630"><div style={{ fontSize: 10, color: '#666' }}>RAG RECALL@5</div><div style={{ fontSize: 22, color: '#ff3366', fontWeight: 700 }}>{kpis.rag_recall_at_5_avg?.toFixed(3)}</div><div style={{ fontSize: 9, color: '#444' }}>avg retrieval quality</div></Glass>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: 12, marginBottom: 12 }}>
          <Glass>
            <div style={{ fontSize: 11, color: '#00bbff', fontFamily: 'monospace', marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}>
              <Plug size={14} /> MCP SERVERS · Model Context Protocol
            </div>
            <div style={{ maxHeight: 320, overflowY: 'auto' }}>
              {mcps.map((s, i) => (
                <div key={s.server} style={{
                  background: 'rgba(0,0,0,0.3)', border: '1px solid #1a1a2e', borderRadius: 8, padding: 8, marginBottom: 6, fontFamily: 'monospace'
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: NEON[i % NEON.length] }}>{s.server}</span>
                    <span style={{ fontSize: 9, color: s.status === 'healthy' ? '#00ff88' : '#ff8800' }}>{s.status} · tunnels {s.tunnels_open}</span>
                  </div>
                  <div style={{ fontSize: 10, color: '#888' }}>{s.endpoint} · auth {s.auth_method} · {s.protocol}</div>
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 4, fontSize: 10, marginTop: 4, color: '#ccc' }}>
                    <div>tokens <b style={{ color: '#00ff88' }}>{s.tokens_consumed_24h?.toLocaleString()}</b></div>
                    <div>p50 <b style={{ color: '#00bbff' }}>{s.latency_p50_ms}ms</b></div>
                    <div>limit <b style={{ color: s.rate_limit_pct > 60 ? '#ff3366' : '#00ff88' }}>{s.rate_limit_pct?.toFixed(0)}%</b></div>
                  </div>
                  <div style={{ background: '#1a1a2e', borderRadius: 3, height: 4, marginTop: 4, overflow: 'hidden' }}>
                    <div style={{ width: `${s.rate_limit_pct}%`, height: '100%', background: s.rate_limit_pct > 60 ? '#ff3366' : '#00ff88' }} />
                  </div>
                </div>
              ))}
            </div>
          </Glass>

          <Glass>
            <div style={{ fontSize: 11, color: '#a855f7', fontFamily: 'monospace', marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}>
              <Database size={14} /> RAG COLLECTIONS · Vector DB + Reranker
            </div>
            <div style={{ height: 320, display: 'grid', gap: 4, overflowY: 'auto', fontFamily: 'monospace' }}>
              {rags.map((c, i) => (
                <div key={c.collection} style={{ background: 'rgba(0,0,0,0.3)', borderRadius: 6, padding: 8 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span style={{ color: NEON[i % NEON.length] }}>{c.collection}</span>
                    <span style={{ fontSize: 9, color: '#888' }}>{c.index_type}</span>
                  </div>
                  <div style={{ fontSize: 10, color: '#ccc' }}>docs {c.documents?.toLocaleString()} · chunks {c.chunks?.toLocaleString()} · p99 {c.p99_latency_ms}ms</div>
                  <div style={{ fontSize: 9, color: '#666' }}>embed: {c.embedding_model} · rerank: {c.reranker}</div>
                  <div style={{ background: '#1a1a2e', borderRadius: 3, height: 5, overflow: 'hidden', marginTop: 4 }}>
                    <div style={{ width: `${c.recall_at_5 * 100}%`, height: '100%', background: '#00ff88' }} />
                  </div>
                  <div style={{ fontSize: 9, color: '#00ff88', textAlign: 'right' }}>recall@5: {c.recall_at_5?.toFixed(3)}</div>
                </div>
              ))}
            </div>
          </Glass>
        </div>

        <Glass>
          <div style={{ fontSize: 11, color: '#00ff88', fontFamily: 'monospace', marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}>
            <Wrench size={14} /> AGENT SKILLS · Loads on demand, token-efficient
          </div>
          <div style={{ height: 280 }}>
            <ResponsiveContainer>
              <ScatterChart>
                <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                <XAxis type="number" dataKey="tokens_per_call" name="tokens/call" stroke="#444" tick={{ fontSize: 9 }} />
                <YAxis type="number" dataKey="success_rate_pct" name="success %" stroke="#444" tick={{ fontSize: 9 }} domain={[60, 100]} />
                <ZAxis type="number" dataKey="calls_24h" range={[20, 200]} />
                <Tooltip contentStyle={{ background: '#0a0e1a', border: `1px solid ${B}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} cursor={{ strokeDasharray: '3 3' }} />
                <Scatter data={skills} fill="#00ff88" shape={(props: any) => {
                  const idx = (props.payloadIndex ?? 0) % NEON.length;
                  return <circle cx={props.cx} cy={props.cy} r={props.r ?? 5} fill={NEON[idx]} />;
                }} />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
          <div style={{ marginTop: 8, fontSize: 10, color: '#666', fontFamily: 'monospace', display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 4 }}>
            <div>X = tokens per call</div>
            <div>Y = success rate</div>
            <div>bubble size = 24h calls</div>
            <div>color = index in catalog</div>
          </div>
        </Glass>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12, marginTop: 12 }}>
          <Glass accent="#00ff8830">
            <div style={{ fontSize: 11, color: '#00ff88', fontFamily: 'monospace', marginBottom: 6 }}>AGENTIC LOOP</div>
            <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
              {(r.agentic_loop ?? []).map((s: string, i: number) => (
                <span key={s} style={{ fontSize: 10, fontFamily: 'monospace', padding: '4px 8px', borderRadius: 4,
                  background: `${NEON[i % NEON.length]}15`, color: NEON[i % NEON.length], border: `1px solid ${NEON[i % NEON.length]}40` }}>
                  {i + 1}. {s}
                </span>
              ))}
            </div>
          </Glass>
          <Glass accent="#ff880030">
            <div style={{ fontSize: 11, color: '#ff8800', fontFamily: 'monospace', marginBottom: 6 }}>GUARDRAILS · LAYERED</div>
            <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
              {(r.guardrails_layered ?? []).map((s: string, i: number) => (
                <span key={i} style={{ fontSize: 10, fontFamily: 'monospace', padding: '4px 8px', borderRadius: 4,
                  background: '#ff880020', color: '#ff8800', border: '1px solid #ff880040' }}>
                  {s}
                </span>
              ))}
            </div>
          </Glass>
          <Glass accent="#00bbff30">
            <div style={{ fontSize: 11, color: '#00bbff', fontFamily: 'monospace', marginBottom: 6 }}>KPIs</div>
            <div style={{ fontSize: 11, fontFamily: 'monospace' }}>
              avg skill tokens/call: <b style={{ color: '#00ff88' }}>{kpis.skill_token_efficiency_avg}</b><br />
              rag recall@5 avg: <b style={{ color: '#00bbff' }}>{kpis.rag_recall_at_5_avg?.toFixed(3)}</b><br />
              mcp p50 latency avg: <b style={{ color: '#ff8800' }}>{kpis.mcp_p50_latency_avg_ms?.toFixed(1)} ms</b>
            </div>
          </Glass>
        </div>
      </motion.div>
    </IndustryPageShell>
  );
}

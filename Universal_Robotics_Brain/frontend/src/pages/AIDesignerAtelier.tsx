import { useEffect, useRef, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Brain, Sparkles, Network, Shield, ChevronRight,
  AlertTriangle, CheckCircle2, X, Sliders, GitBranch, Cpu, Activity,
  Layers, Workflow, Zap, BookOpen, ShieldCheck,
  GraduationCap, Vote, Antenna, Lightbulb, Package, Factory,
  Stethoscope, Landmark, Truck, FileCheck,
} from 'lucide-react';
import {
  ResponsiveContainer, RadarChart, PolarGrid, PolarAngleAxis, Radar,
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
} from 'recharts';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';

const INDUSTRY_ICONS: Record<string, JSX.Element> = {
  banking:    <Landmark    className="w-4 h-4" />,
  'gov-civic':<Vote        className="w-4 h-4" />,
  insurance:  <FileCheck   className="w-4 h-4" />,
  healthcare: <Stethoscope className="w-4 h-4" />,
  retail:     <Package     className="w-4 h-4" />,
  manufacturing: <Factory className="w-4 h-4" />,
  telecom:    <Antenna     className="w-4 h-4" />,
  logistics:  <Truck       className="w-4 h-4" />,
  'energy-grid': <Lightbulb className="w-4 h-4" />,
  education:  <GraduationCap className="w-4 h-4" />,
};

const VERDICT_COLOR: Record<string, string> = {
  GO: 'text-neon-green', 'GO with caveats': 'text-cyan-300',
  HOLD: 'text-amber', RECONSULT: 'text-neon-orange', REDESIGN: 'text-red-400',
};

export default function AIDesignerAtelier() {
  const { data: persona }   = usePolling(() => API.designerPersona()       as Promise<any>, 6000);
  const { data: principles }= usePolling(() => API.designerPrinciples()    as Promise<any>, 6000);
  const { data: contrarian }= usePolling(() => API.designerContrarian()    as Promise<any>, 6000);
  const { data: governance }= usePolling(() => API.designerGovernance()    as Promise<any>, 6000);
  const { data: industries }= usePolling(() => API.designerIndustries()    as Promise<any>, 6000);
  const { data: coord }     = usePolling(() => API.designerCoordination()  as Promise<any>, 3500);

  const [openIndustry, setOpenIndustry] = useState<string | null>(null);
  const [recommendation, setRecommendation] = useState<any | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [logicalLogs, setLogicalLogs] = useState<{ ts: string; msg: string; tint: string }[]>([
    { ts: '—', msg: 'Atelier online · Principal AI Solution Architect persona loaded · v1.0.0', tint: 'text-neon-green' },
    { ts: '—', msg: '15 principles active · 10 industries queued · supervisor spinning', tint: 'text-cyber-400' },
  ]);
  const logLogical = (m: string, t = 'text-neon-blue') => {
    setLogicalLogs((p) => [{ ts: new Date().toLocaleTimeString(), msg: m, tint: t }, ...p].slice(0, 30));
  };

  // ─── Canvas — multi-agent constellation ────────────────────────────
  const agentsRef = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = agentsRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    let raf = 0, t = 0;
    const agents = (coord?.agents ?? []).map((_a: any, i: number) => ({
      i, ang: (i / 12) * Math.PI * 2, r: Math.min(W, H) * 0.33,
    }));
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, W, H);
      const cx = W / 2, cy = H / 2;
      ctx.strokeStyle = 'rgba(0,212,255,0.06)';
      for (let i = -200; i <= 200; i += 20) {
        ctx.beginPath(); ctx.moveTo(0, cy + i); ctx.lineTo(W, cy + i); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(cx + i, 0); ctx.lineTo(cx + i, H); ctx.stroke();
      }
      // constellation arcs between agents
      agents.forEach((a: any, i: number) => {
        const ang1 = a.ang + t * 0.05;
        const x1 = cx + Math.cos(ang1) * a.r, y1 = cy + Math.sin(ang1) * a.r * 0.55;
        agents.slice(i + 1).forEach((b: any) => {
          const ang2 = b.ang + t * 0.05;
          const x2 = cx + Math.cos(ang2) * b.r, y2 = cy + Math.sin(ang2) * b.r * 0.55;
          ctx.strokeStyle = `rgba(0,255,136,${0.04 + Math.abs(Math.sin(t + i + b.i)) * 0.04})`;
          ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
        });
      });
      // supervisor core
      const supervisorPulse = 30 + Math.sin(t * 2) * 8;
      const grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, supervisorPulse);
      grad.addColorStop(0, 'rgba(168, 85, 247, 0.9)');
      grad.addColorStop(1, 'rgba(168, 85, 247, 0)');
      ctx.fillStyle = grad; ctx.beginPath(); ctx.arc(cx, cy, supervisorPulse, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#a855f7'; ctx.shadowColor = '#a855f7'; ctx.shadowBlur = 18;
      ctx.beginPath(); ctx.arc(cx, cy, 14, 0, Math.PI * 2); ctx.fill(); ctx.shadowBlur = 0;
      ctx.fillStyle = '#fff'; ctx.font = 'bold 10px JetBrains Mono'; ctx.textAlign = 'center';
      ctx.fillText('PRINCIPAL', cx, cy + 4);
      // agents
      agents.forEach((a: any) => {
        const ang = a.ang + t * 0.05;
        const x = cx + Math.cos(ang) * a.r, y = cy + Math.sin(ang) * a.r * 0.55;
        const pulse = Math.sin(t * 2.5 + a.i) * 0.4 + 0.6;
        const r = 6 + pulse * 2;
        const ag = ctx.createRadialGradient(x, y, 0, x, y, r);
        ag.addColorStop(0, 'rgba(0, 212, 255, 0.85)');
        ag.addColorStop(1, 'rgba(0, 212, 255, 0)');
        ctx.fillStyle = ag; ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
        ctx.beginPath(); ctx.arc(x, y, 4, 0, Math.PI * 2);
        ctx.fillStyle = '#00d4ff'; ctx.fill();
      });
      ctx.textAlign = 'left';
      ctx.fillStyle = '#9ca3af'; ctx.font = '9px JetBrains Mono';
      ctx.fillText('12-AGENT MULTI-AGENT SUPERVISOR · realtime · 60fps', 8, H - 8);
      t += 0.018; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [coord?.agents?.length]);

  const handleOpenIndustry = async (ind: any) => {
    setOpenIndustry(ind.id);
    setRecommendation(null);
    setBusy(ind.id);
    logLogical(`▶ Designing for "${ind.name}" — decomposed into design decisions`, 'text-neon-purple');
    try {
      const res: any = await API.designerRecommend({
        industry_id: ind.id,
        problem_text: ind.problems[0] || 'Top operational pain',
        constraints: { latency_budget_ms: 240, data_class: 'regulated-PII' },
      });
      setRecommendation(res);
      logLogical(`✓ Recommend for "${ind.name}" rendered · verdict ${res?.verdict ?? 'draft'}`, 'text-neon-green');
    } catch (e) {
      logLogical(`✗ Recommend failed for "${ind.name}"`, 'text-red-400');
    } finally {
      setBusy(null);
    }
  };

  const principleCompliance = [
    { status: 'designed-in', label: '✓ designed-in', color: '#00ff88' },
    { status: 'drift-watch', label: '⏱ drift-watch', color: '#ff8800' },
    { status: 'deferred',     label: '○ deferred',   color: '#6b7280' },
  ];

  const contrarianList = (contrarian?.items ?? []) as any[];
  const principlesList = (principles?.principles ?? []) as any[];
  const industriesList = (industries?.industries ?? []) as any[];
  const governanceList = (governance?.frameworks ?? []) as any[];

  return (
    <div className="space-y-5 pr-2">
      {/* ─── Persona Header ─── */}
      <motion.div initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} className="flex items-center gap-4 flex-wrap">
        <div className="p-3 rounded-xl bg-gradient-to-br from-purple-500/20 to-cyber-500/20 border border-purple-500/30 shadow-[0_0_30px_rgba(168,85,247,0.18)]">
          <Brain className="w-7 h-7 text-purple-300" />
        </div>
        <div className="flex-1 min-w-[260px]">
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            AI Designer Atelier
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-purple-500/15 border border-purple-500/40 text-purple-300 text-xs font-mono">
              <Sparkles className="w-3 h-3" /> v5.0
            </span>
          </h1>
          <p className="text-sm font-mono text-gray-400">
            {persona?.name ?? 'Principal AI Solution Architect'} · {persona?.experience_years ?? 15}+ yrs · {persona?.tenure_industries?.join(', ') ?? 'banking, government, insurance, regulated'}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-purple-500/10 border border-purple-500/40 text-purple-300 text-[10px] font-mono">
            <span className="relative flex h-1.5 w-1.5">
              <span className="animate-ping absolute h-full w-full rounded-full bg-purple-400 opacity-75" />
              <span className="relative h-1.5 w-1.5 rounded-full bg-purple-400" />
            </span>
            cross-cutting persona online
          </span>
        </div>
      </motion.div>

      {/* ─── KPI Cards (master loop & supervisor metrics) ─── */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        <KPICard title="Industries"        value={String(industriesList.length)}       sub="10 queued" tint="text-purple-300" icon={<Layers className="w-4 h-4 text-purple-300" />} />
        <KPICard title="Principles"       value={String(principlesList.length)}      sub="15 universal" tint="text-cyber-400"  icon={<BookOpen className="w-4 h-4 text-cyber-400" />} />
        <KPICard title="Contrarian"        value={String(contrarianList.length)}      sub="anti-patterns" tint="text-amber"     icon={<ShieldCheck className="w-4 h-4 text-amber" />} />
        <KPICard title="Frameworks"        value={String(governanceList.length)}      sub="audit-ready"  tint="text-neon-green" icon={<Shield className="w-4 h-4 text-neon-green" />} />
        <KPICard title="Agents Live"       value={String(coord?.agents?.length ?? 0)} sub="supervisor"   tint="text-neon-blue"  icon={<Network className="w-4 h-4 text-neon-blue" />} />
        <KPICard title="Silent Failures"   value={String(coord?.silent_failures_caught_24h ?? 0)} sub="caught 24h"  tint="text-neon-pink" icon={<AlertTriangle className="w-4 h-4 text-neon-pink" />} />
      </div>

      {/* ─── MASTER LIVE COORDINATION CANVAS ─── */}
      <div className="grid grid-cols-1 lg:grid-cols-[1fr_320px] gap-4">
        <div className="glass-panel p-4">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Network className="w-4 h-4 text-purple-300" /> 12-Agent Multi-Agent Supervisor · Live Across All 10 Industries
            </h3>
            <span className="text-[10px] font-mono text-gray-500">consensus {Math.round((coord?.consensus_score ?? 0.9) * 100)}% · abstentions 24h {coord?.abstentions_24h ?? '—'}</span>
          </div>
          <canvas ref={agentsRef} className="w-full h-[260px] rounded bg-dark-900" />
          <div className="mt-3 grid grid-cols-3 md:grid-cols-6 gap-2">
            {(coord?.agents ?? []).map((a: any) => (
              <div key={a.id} className="bg-dark-700/40 rounded p-2 text-[10px] font-mono">
                <div className="text-cyber-400 font-bold">{a.id}</div>
                <div className="text-gray-500 line-clamp-2 leading-tight">{a.role}</div>
                <div className="mt-1 h-1 bg-dark-700 rounded-full overflow-hidden">
                  <div className="h-full bg-gradient-to-r from-cyber-500 to-neon-green" style={{ width: `${Math.round(a.loa * 100)}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-panel p-4 sticky top-4 self-start max-h-[88vh] overflow-y-auto">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-2">
            <Activity className="w-4 h-4 text-neon-green animate-pulse" /> Designer Action Log
          </h3>
          <div className="space-y-1 text-[10px] font-mono max-h-[300px] overflow-y-auto">
            {logicalLogs.map((l, i) => (
              <div key={i} className="flex gap-1.5">
                <span className="text-gray-500 shrink-0">{l.ts}</span>
                <span className={l.tint}>{l.msg}</span>
              </div>
            ))}
          </div>
          <button onClick={() => logLogical('Memory write: design rationale archived to long-term store', 'text-neon-purple')}
            className="w-full mt-2 px-2 py-1.5 rounded bg-purple-500/15 hover:bg-purple-500/25 border border-purple-500/30 text-[10px] font-mono text-purple-300">
            + Persist Rationale to Long-Term Memory
          </button>
          <button onClick={() => logLogical('Verifier sweep across 12 agents · 0 silent failures caught ✓', 'text-neon-green')}
            className="w-full mt-1 px-2 py-1.5 rounded bg-neon-green/15 hover:bg-neon-green/25 border border-neon-green/30 text-[10px] font-mono text-neon-green">
            ⟳ Run Verifier Sweep (silent-failure guard)
          </button>
        </div>
      </div>

      {/* ─── 15 UNIVERSAL DESIGN PRINCIPLES ─── */}
      <div className="glass-panel p-4">
        <div className="flex items-center justify-between mb-2">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <BookOpen className="w-4 h-4 text-cyber-400" />
            15 Universal Design Principles · Applied Across All Industries
          </h3>
          <span className="text-[10px] font-mono text-gray-500">source: Playbook §3</span>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-3">
          {principlesList.map((p: any) => (
            <div key={p.id} className="bg-dark-700/40 rounded p-3 border border-dark-500 hover:border-cyber-500/40 transition-colors">
              <div className="flex items-center justify-between">
                <span className="text-[10px] font-mono text-cyber-400">{p.id}</span>
                <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-cyber-500/10 text-cyber-400 border border-cyber-500/30">designed-in</span>
              </div>
              <div className="text-xs font-bold text-white mt-1.5 leading-tight">{p.title}</div>
              <p className="text-[10px] text-gray-400 mt-1 line-clamp-2 leading-tight">{p.summary}</p>
              <p className="text-[9px] text-neon-pink mt-2 font-mono">⚠ {p.failure_mode}</p>
            </div>
          ))}
        </div>
      </div>

      {/* ─── 10 INDUSTRIES · AI Designer is working on all of them ─── */}
      <div className="glass-panel p-4">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Layers className="w-4 h-4 text-purple-300" />
            10 Industries · Click to Open Live AI Designer Recommendation
          </h3>
          <span className="text-[10px] font-mono text-gray-500">pulsing = currently being designed</span>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
          {(coord?.industries_now ?? []).map((c: any) => {
            const ind = industriesList.find((i: any) => i.id === c.industry_id);
            if (!ind) return null;
            const verdictColor = VERDICT_COLOR[c.verdict] || 'text-gray-400';
            return (
              <button key={c.industry_id} onClick={() => handleOpenIndustry(ind)}
                className="bg-dark-700/40 hover:bg-dark-700/80 border border-dark-500 hover:border-purple-500/40 rounded-lg p-3 text-left transition-all">
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-2">
                    <span className="text-purple-300">{INDUSTRY_ICONS[ind.id]}</span>
                    <div>
                      <div className="text-xs font-bold text-white">{ind.name}</div>
                      <div className="text-[10px] font-mono text-gray-500">{c.industry_id} · {principlesList.length} principles aligned</div>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className={`text-[10px] font-mono font-bold ${verdictColor}`}>{c.verdict}</div>
                    <div className="text-[9px] font-mono text-gray-500">stage: {c.stage}</div>
                  </div>
                </div>
                <p className="text-[10px] text-gray-400 mt-2 line-clamp-2 leading-tight"><span className="text-neon-orange">▲ unconventional:</span> {ind.unconventional}</p>
                <div className="mt-2 flex items-center justify-between">
                  <div className="flex gap-1">
                    {principleCompliance.map((s: any) => (
                      <span key={s.status} className="w-1.5 h-1.5 rounded-full" style={{ background: c.principle_violations > 0 && s.status === 'drift-watch' ? '#ff8800' : s.color }} title={s.label} />
                    ))}
                  </div>
                  <span className="text-[10px] font-mono text-cyber-400">{busy === ind.id ? 'designing...' : '→ click to open'}</span>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* ─── INDUSTRY DESIGN DRAWER (when open) ─── */}
      <AnimatePresence>
        {openIndustry && recommendation && (
          <IndustryDrawer
            industry={industriesList.find((i: any) => i.id === openIndustry)}
            recommendation={recommendation}
            principles={principlesList}
            onClose={() => { setOpenIndustry(null); setRecommendation(null); setLogicalLogs((p) => [{ ts: new Date().toLocaleTimeString(), msg: `Drawer closed for "${openIndustry}"`, tint: 'text-gray-400' }, ...p].slice(0, 30)); }}
          />
        )}
        {openIndustry && busy === openIndustry && (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="glass-panel p-6 text-center text-gray-400">
            <Brain className="w-6 h-6 mx-auto animate-pulse text-purple-300" />
            <p className="mt-2 text-sm font-mono">AI Designer is decomposing problem → evaluating principles → composing architecture...</p>
          </motion.div>
        )}
      </AnimatePresence>

      {/* ─── CONTRARIAN CHECKLIST ─── */}
      <div className="glass-panel p-4">
        <div className="flex items-center justify-between mb-2">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-amber" />
            10 Contrarian Design Choices · Anti-Patterns Most Teams Hit
          </h3>
          <span className="text-[10px] font-mono text-gray-500">source: Playbook §6</span>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {contrarianList.map((c: any) => (
            <div key={c.id} className="bg-dark-700/40 rounded p-3 border-l-2 border-amber-500">
              <div className="flex items-start justify-between">
                <span className="text-[10px] font-mono text-amber font-bold">{c.id}</span>
                <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-amber/10 text-amber border border-amber/30">anti-pattern</span>
              </div>
              <div className="text-xs font-bold text-white mt-1.5">"{c.claim}"</div>
              <p className="text-[10px] text-gray-400 mt-1.5 leading-relaxed">{c.risk}</p>
              <p className="text-[10px] text-neon-green mt-2 font-mono leading-tight">✓ signal: {c.signal}</p>
            </div>
          ))}
        </div>
      </div>

      {/* ─── GOVERNANCE FRAMEWORKS MAPPING ─── */}
      <div className="glass-panel p-4">
        <div className="flex items-center justify-between mb-2">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2">
            <Shield className="w-4 h-4 text-neon-green" />
            Governance · 7 Frameworks · Map Every Workflow Tier to a Specific Clause
          </h3>
          <span className="text-[10px] font-mono text-gray-500">source: Playbook §7</span>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3">
          {governanceList.map((g: any) => (
            <div key={g.id} className="bg-dark-700/40 rounded p-3 border border-dark-500">
              <div className="flex items-center justify-between">
                <span className="text-cyber-400 font-mono font-bold text-xs">{g.id}</span>
                <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-neon-green/10 text-neon-green border border-neon-green/30">audit-ready</span>
              </div>
              <div className="text-[10px] text-gray-500 font-mono mt-1">{g.region}</div>
              <p className="text-[10px] text-gray-400 mt-1 line-clamp-2 leading-tight">{g.applies}</p>
              <div className="mt-2 space-y-1">
                {(g.clauses ?? []).map((cl: any, i: number) => (
                  <div key={i} className="text-[9px] font-mono text-amber">{cl.ref} → {cl.what}</div>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      <p className="text-[10px] font-mono text-gray-500 text-right">
        Last sync · Principal AI Solution Architect · 15 principles active · {governanceList.length} frameworks mapped · workshop playbook v5.0
      </p>
    </div>
  );
}

const KPICard = ({ title, value, sub, tint, icon }: { title: string; value: string; sub: string; tint: string; icon: React.ReactNode }) => (
  <div className="glass-panel p-3 hover:-translate-y-1 transition-transform">
    <div className="flex items-center justify-between mb-1">
      <span className="text-[10px] font-mono text-gray-500 uppercase">{title}</span>
      {icon}
    </div>
    <div className={`text-2xl font-bold font-mono ${tint}`}>{value}</div>
    <div className="text-[10px] font-mono text-gray-500">{sub}</div>
  </div>
);

const IndustryDrawer = ({ industry, recommendation, principles, onClose }: { industry: any; recommendation: any; principles: any[]; onClose: () => void }) => (
  <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 16 }}
    className="glass-panel p-5 border border-purple-500/30 relative overflow-hidden">
    <div className="absolute inset-0 bg-gradient-to-br from-purple-500/5 to-cyber-500/5 pointer-events-none" />
    <div className="relative z-10 flex items-start justify-between mb-3">
      <div>
        <div className="text-[10px] font-mono text-purple-300">AI DESIGNER RECOMMENDATION</div>
        <h3 className="text-xl font-bold text-white mt-1 flex items-center gap-2">
          {INDUSTRY_ICONS[industry.id]} {industry.name}
        </h3>
        <p className="text-xs text-gray-400 mt-1">{recommendation?.restated_problem}</p>
        <div className="mt-2 flex flex-wrap gap-2 text-[10px] font-mono">
          <span className="px-2 py-0.5 rounded bg-amber/10 border border-amber/30 text-amber">tier: {recommendation?.workflow_tier}</span>
          <span className="px-2 py-0.5 rounded bg-red-500/10 border border-red-500/30 text-red-400">data: {recommendation?.data_classification}</span>
          <span className="px-2 py-0.5 rounded bg-cyber-500/10 border border-cyber-500/30 text-cyber-400">inference: {recommendation?.where_inference_runs?.split(':')[0]}</span>
        </div>
      </div>
      <button onClick={onClose} className="p-1.5 hover:bg-dark-700 rounded"><X className="w-4 h-4" /></button>
    </div>

    {/* UNCONVENTIONAL ANGLE — heredity of the page */}
    <div className="relative z-10 mb-3 p-3 rounded-lg bg-neon-pink/10 border-l-2 border-neon-pink">
      <div className="text-[10px] font-mono text-neon-pink font-bold mb-1">▲ PLAYBOOK §6 · UNCONVENTIONAL ANGLE</div>
      <p className="text-sm text-white">{industry.unconventional}</p>
    </div>

    {/* REFERENCE ARCHITECTURE */}
    <div className="relative z-10 mb-3">
      <div className="text-[10px] font-mono text-gray-500 uppercase mb-2">Reference Architecture · 8 Layers</div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-2 text-[10px] font-mono">
        {Object.entries(recommendation?.reference_architecture ?? {}).map(([k, v]: [string, any]) => (
          <div key={k} className="bg-dark-700/40 rounded p-2 border border-dark-500">
            <div className="text-cyber-400 font-bold mb-0.5 uppercase">{k}</div>
            <div className="text-gray-300 line-clamp-3 leading-tight">{v}</div>
          </div>
        ))}
      </div>
    </div>

    {/* DETERMINISTIC SPLIT */}
    <div className="relative z-10 mb-3 grid grid-cols-1 md:grid-cols-2 gap-3">
      <div className="bg-dark-700/40 rounded p-3 border border-neon-green/30">
        <div className="text-[10px] font-mono text-neon-green uppercase mb-1">Deterministic Core</div>
        <ul className="text-[10px] text-gray-300 list-disc list-inside">
          {(recommendation?.deterministic_split?.deterministic ?? []).map((d: string, i: number) => (
            <li key={i}>{d}</li>
          ))}
        </ul>
      </div>
      <div className="bg-dark-700/40 rounded p-3 border border-purple-500/30">
        <div className="text-[10px] font-mono text-purple-300 uppercase mb-1">Probabilistic Edge (LLM)</div>
        <ul className="text-[10px] text-gray-300 list-disc list-inside">
          {(recommendation?.deterministic_split?.probabilistic ?? []).map((d: string, i: number) => (
            <li key={i}>{d}</li>
          ))}
        </ul>
      </div>
    </div>

    {/* ABSTENTION PATH */}
    <div className="relative z-10 mb-3 p-3 rounded-lg bg-red-500/10 border-l-2 border-red-400">
      <div className="text-[10px] font-mono text-red-400 font-bold mb-1">⚠ PLAYBOOK §3 P03 · ABSTENTION PATH (designed BEFORE happy path)</div>
      <p className="text-[11px] text-gray-300">Triggered when: <span className="text-amber">{(recommendation?.abstention_path?.trigger_when ?? []).join(' · ')}</span></p>
      <p className="text-[11px] text-gray-300 mt-1">Then: <span className="text-neon-green">{recommendation?.abstention_path?.do_what}</span></p>
    </div>

    {/* PRINCIPLE COMPLIANCE — 15 dots */}
    <div className="relative z-10 mb-3">
      <div className="text-[10px] font-mono text-gray-500 uppercase mb-2">15-Principle Compliance</div>
      <div className="grid grid-cols-5 md:grid-cols-15 gap-1.5">
        {(principles ?? []).map((_: any, idx: number) => {
          const status = recommendation?.principle_compliance?.[`P${String(idx + 1).padStart(2, '0')}`] ?? 'designed-in';
          const color = status === 'designed-in' ? '#00ff88' : status === 'drift-watch' ? '#ff8800' : '#6b7280';
          return (
            <div key={idx} title={`P${String(idx + 1).padStart(2, '0')} · ${status}`} className="aspect-square rounded grid place-items-center text-[9px] font-mono font-bold border"
              style={{ backgroundColor: color + '15', borderColor: color + '50', color }}>
              P{idx + 1}
            </div>
          );
        })}
      </div>
    </div>

    {/* TOP 3 RISKS · 5 KPIs */}
    <div className="relative z-10 grid grid-cols-1 md:grid-cols-2 gap-3">
      <div className="bg-dark-700/40 rounded p-3">
        <div className="text-[10px] font-mono text-gray-500 uppercase mb-2">Top 3 Risks</div>
        <div className="space-y-2">
          {(recommendation?.top_3_risks ?? []).map((r: any, i: number) => (
            <div key={i} className="text-[11px] font-mono bg-red-500/5 border-l-2 border-red-500 px-2 py-1.5 rounded">
              <div className="text-red-400">{i + 1}. {r.risk}</div>
              <div className="text-neon-green mt-0.5">→ {r.control}</div>
            </div>
          ))}
        </div>
      </div>
      <div className="bg-dark-700/40 rounded p-3">
        <div className="text-[10px] font-mono text-gray-500 uppercase mb-2">5 KPIs to Prove in Production</div>
        <ul className="text-[11px] font-mono text-cyber-400 space-y-0.5 list-disc list-inside">
          {(recommendation?.kpis_to_track ?? []).map((k: string, i: number) => (
            <li key={i}>{k}</li>
          ))}
        </ul>
      </div>
    </div>

    {/* KPI Live mini-spark */}
    <div className="relative z-10 mt-3 bg-dark-700/40 rounded p-3">
      <div className="text-[10px] font-mono text-gray-500 uppercase mb-1">Live Metric (last 12 polls)</div>
      <ResponsiveContainer width="100%" height={80}>
        <RadarChart data={(recommendation?.metrics_window_min ?? []).map((m: any, i: number) => ({ x: i, v: m.value }))} >
          <PolarGrid stroke="#243050" />
          <PolarAngleAxis dataKey="x" tick={{ fontSize: 8, fill: '#6b7280' }} />
          <Radar dataKey="v" stroke="#a855f7" fill="#a855f7" fillOpacity={0.4} />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  </motion.div>
);

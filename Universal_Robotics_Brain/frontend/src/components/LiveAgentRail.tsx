import { useEffect, useRef, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Activity, Bot, ChevronRight, ChevronLeft, Sparkles, Pause, Play, Send,
  Layers, Cpu, BellRing, Brain, Workflow, CheckCircle2, Eye, Zap,
} from 'lucide-react';
import { usePolling } from '../hooks/usePolling';
import { API } from '../api/client';

// ─── Deterministic rotating agents ────────────────────────────────────────
const ROLES = [
  { key: 'planner',      name: 'Planner',     icon: Brain,     color: 'text-cyber-400',     glow: 'shadow-[0_0_8px_#00d4ff]' },
  { key: 'executorch',exec: 'Executor',   icon: Zap,        color: 'text-neon-yellow',   glow: 'shadow-[0_0_8px_#fbbf24]' },
  { key: 'critic',       name: 'Critic',      icon: Eye,       color: 'text-neon-pink',     glow: 'shadow-[0_0_8px_#ff006e]' },
  { key: 'coordinator',  name: 'Coordinator', icon: Workflow,  color: 'text-neon-purple',   glow: 'shadow-[0_0_8px_#a855f7]' },
  { key: 'sensor',       name: 'Sensor',      icon: Cpu,       color: 'text-neon-blue',     glow: 'shadow-[0_0_8px_#00d4ff]' },
  { key: 'judge',        name: 'LLM Judge',   icon: CheckCircle2, color: 'text-neon-green', glow: 'shadow-[0_0_8px_#00ff88]' },
] as const;

type Status = 'idle' | 'working' | 'done';

interface AgentDescriptor {
  id: string; role: keyof typeof ROLES; status: Status;
  task: string; eta_s: number; industry: string; progress: number;
}

function seedAgents(): AgentDescriptor[] {
  const inds = ['oilgas','robotics','swarm','digital-twin','quantum','banking','cms','transport','cybersec','climate'];
  const tasks = [
    'Predict kick 25min ahead',
    'Tune colony mesh weights',
    'QC bond integrity log',
    'Counterfactual on PR-EQ-09',
    'Audit Galileo fault tree',
    'Render quantum circuit QAOA',
    'Simulate KYC-AML alert',
    'Score carbon intensive batch',
    'Compute offer-route ETA',
    'Crawl CVE feed',
  ];
  return ROLES.map((r, i) => ({
    id: `agent-${r.key}`,
    role: r.key as any,
    status: i < 4 ? 'working' : i === 4 ? 'idle' : 'done',
    task: tasks[i % tasks.length],
    eta_s: 60 + i * 35,
    industry: inds[i % inds.length],
    progress: (i * 13) % 100,
  }));
}

// ─── Cross-domain activity (Donut) ────────────────────────────────────────
const DOMAINS = [
  { name: 'Robotics',   v: 28, color: '#00d4ff' },
  { name: 'Swarm',      v: 22, color: '#00ff88' },
  { name: 'AI Models',  v: 18, color: '#a855f7' },
  { name: 'Twin',       v: 14, color: '#ff006e' },
  { name: 'Quantum',    v: 8,  color: '#fbbf24' },
  { name: 'Memory',     v: 10, color: '#34d399' },
];

// ─── Designer queue ──────────────────────────────────────────────────────
type ProposalStatus = 'draft' | 'review' | 'approved' | 'shipped';
interface Proposal { id: string; title: string; prompt_tokens: number; status: ProposalStatus; team: string; }
function seedProposals(): Proposal[] {
  const titles = [
    'Multi-agent → Robotics swarm rebalancer',
    'Agentic Designer v2 — proposal pipeline',
    'Quantum + Twin fusion: 7-axis pose estimator',
    'RAG → Knowledge Graph auto-linker',
    'Climate Carbon → Insurance pricing model',
  ];
  return titles.map((t, i) => ({
    id: `prop-${i+1}`,
    title: t,
    prompt_tokens: 1200 + i * 340,
    status: (['draft','review','review','approved','shipped'][i]) as ProposalStatus,
    team: ['Plat','ML','Ops','Sec','Risk'][i % 5],
  }));
}

export default function LiveAgentRail() {
  const [open, setOpen] = useState(true);
  const [paused, setPaused] = useState(false);
  const [agents, setAgents] = useState<AgentDescriptor[]>(seedAgents);
  const [proposals, setProposals] = useState<Proposal[]>(seedProposals);
  const [ticker, setTicker] = useState<string[]>([
    '[09:14] Planner spawned for /oilgas',
    '[09:14] Critic validated DR-001',
    '[09:15] Counterfactual PR-EQ-09 → approved',
    '[09:15] Quantum QAOA run 24/1024 shots complete',
    '[09:16] Memory recall @ 78% confidence',
  ]);
  const [pnl, setPnl] = useState({ live: 47, drafts: 8, shipped: 142, tokPerSec: 45 });

  // ─── Polls ────────────────────────────────────────────────────────────
  const { data: health } = usePolling(() => API.health() as Promise<any>, 9000);
  const { data: status } = usePolling(() => API.status() as Promise<any>, 7500);
  const { data: oilgasStats } = usePolling(() => API.oilgasProblemsStats() as Promise<any>, 12000);

  // ─── Deterministic per-tick animation: progress walks up + status chain ─
  useEffect(() => {
    if (paused) return;
    const id = setInterval(() => {
      setAgents((prev) => prev.map((a) => {
        if (a.status === 'done') return a;
        const step = 7 + Math.floor(Math.random() * 9);
        const nextProgress = Math.min(100, a.progress + step);
        let newStatus: Status = a.status;
        if (nextProgress >= 100) newStatus = 'done';
        else if (a.status === 'idle' && Math.random() > 0.5) newStatus = 'working';
        return { ...a, progress: nextProgress, status: newStatus, eta_s: Math.max(8, a.eta_s - 2) };
      }));
      setPnl((p) => ({ ...p, tokPerSec: 35 + Math.floor(Math.random() * 28) }));
      // Append a ticker line every ~3 ticks
      if (Math.random() > 0.55) {
        const industries = ['oilgas', 'robotics', 'swarm', 'clima', 'ops'];
        const verbs = ['spawned', 'validated', 'rerouted', 'QC-passed', 'counterfactual'];
        const ids = ['DR-004', 'W-003', 'PR-09', 'CV-12', 'SC-7'];
        const t = new Date().toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
        const ind = industries[Math.floor(Math.random() * industries.length)];
        const verb = verbs[Math.floor(Math.random() * verbs.length)];
        const id = ids[Math.floor(Math.random() * ids.length)];
        setTicker((prev) => [`[${t}] ${ind} → ${id} ${verb}`, ...prev].slice(0, 18));
      }
    }, 1400);
    return () => clearInterval(id);
  }, [paused]);

  const workingCount = agents.filter((a) => a.status === 'working').length;
  const total = workingCount + Math.max(2, health?.result?.requests_served ? Math.min(7, Math.floor(health.result.requests_served / 2000)) : 3);

  // ─── Donut math ─────────────────────────────────────────────────────
  const C = 70, R = 52, TWO_PI = 2 * Math.PI, CX = 80, CY = 80;
  let accumulated = -Math.PI / 2;
  const arcs = DOMAINS.map((d) => {
    const frac = d.v / 102;
    const start = accumulated;
    accumulated += frac * TWO_PI;
    const end = accumulated;
    return { ...d, start, end };
  });

  return (
    <>
      {/* Toggle lever */}
      <button onClick={() => setOpen((o) => !o)}
        className={`fixed top-1/2 -translate-y-1/2 z-40 ${open ? 'right-[280px]' : 'right-0'} transition-all duration-300 bg-cyber-500/20 hover:bg-cyber-500/40 border-y border-l border-cyber-500/40 rounded-l-lg px-1.5 py-3 text-cyber-400 backdrop-blur-md`}
        title={open ? 'Hide Agent Rail' : 'Show Agent Rail'}>
        {open ? <ChevronRight className="w-3 h-3" /> : <ChevronLeft className="w-3 h-3" />}
      </button>

      <AnimatePresence>
        {open && (
          <motion.aside
            initial={{ x: 320, opacity: 0 }}
            animate={{ x: 0, opacity: 1 }}
            exit={{ x: 320, opacity: 0 }}
            transition={{ type: 'spring', damping: 22, stiffness: 180 }}
            className="fixed top-0 right-0 h-screen w-[280px] z-30 bg-dark-800/95 border-l border-cyber-500/30 overflow-y-auto backdrop-blur-md shadow-[-8px_0_30px_rgba(0,212,255,0.15)]"
          >
            <div className="p-3 space-y-3">
              {/* ─── Header ─── */}
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <div className="relative">
                    <Bot className="w-5 h-5 text-cyber-400" />
                    <span className="absolute -top-1 -right-1 w-2 h-2 rounded-full bg-neon-green animate-pulse" />
                  </div>
                  <h3 className="text-sm font-bold text-white font-mono">Live Agent Rail</h3>
                </div>
                <button onClick={() => setPaused((p) => !p)}
                  title={paused ? 'Resume live feed' : 'Pause live feed'}
                  className="p-1 hover:bg-dark-700 rounded text-gray-400 hover:text-white">
                  {paused ? <Play className="w-3.5 h-3.5 text-neon-green" /> : <Pause className="w-3.5 h-3.5 text-neon-pink" />}
                </button>
              </div>
              <div className="flex items-center gap-2 text-[10px] font-mono">
                <span className="px-2 py-0.5 rounded-full bg-neon-green/15 text-neon-green border border-neon-green/30 animate-pulse">
                  ● {workingCount} working
                </span>
                <span className="px-2 py-0.5 rounded-full bg-cyber-500/15 text-cyber-400 border border-cyber-500/30">
                  {total} active
                </span>
                <span className="ml-auto text-gray-500">{pnl.tokPerSec} tok/s</span>
              </div>

              {/* ─── Pane 1: Agent Swarm ─── */}
              <div className="glass-panel p-2.5 space-y-1.5">
                <h4 className="text-[11px] font-mono uppercase tracking-wider text-gray-400 flex items-center gap-1.5">
                  <Brain className="w-3 h-3 text-cyber-400" /> Agent Swarm
                </h4>
                {agents.map((a, i) => {
                  const r = ROLES[i];
                  const Icon = r.icon;
                  return (
                    <motion.div key={a.id} layout
                      className={`p-2 rounded-md border ${a.status === 'done' ? 'border-neon-green/20 bg-neon-green/5' : a.status === 'working' ? 'border-cyber-500/30 bg-dark-700/50' : 'border-dark-500/40 bg-dark-700/20'}`}>
                      <div className="flex items-center gap-1.5">
                        <Icon className={`w-3 h-3 ${r.color} ${a.status === 'working' ? r.glow + ' animate-pulse' : ''}`} />
                        <span className="text-[11px] font-mono text-white">{r.name}</span>
                        <span className={`ml-auto text-[9px] font-mono ${a.status === 'done' ? 'text-neon-green' : a.status === 'working' ? 'text-cyan-300' : 'text-gray-500'}`}>
                          {a.status === 'done' ? '✓ done' : `${a.eta_s}s`}
                        </span>
                      </div>
                      <p className="text-[10px] text-gray-400 mt-0.5 truncate">{a.task}</p>
                      <div className="mt-1 h-0.5 bg-dark-600 rounded-full overflow-hidden">
                        <motion.div className="h-full bg-cyber-400"
                          animate={{ width: `${a.progress}%` }}
                          transition={{ duration: 0.8 }} />
                      </div>
                      <span className="text-[9px] font-mono text-gray-500">@ {a.industry}</span>
                    </motion.div>
                  );
                })}
              </div>

              {/* ─── Pane 2: AI Designer Stream (Proposals) ─── */}
              <div className="glass-panel p-2.5 space-y-1.5">
                <h4 className="text-[11px] font-mono uppercase tracking-wider text-gray-400 flex items-center gap-1.5">
                  <Sparkles className="w-3 h-3 text-neon-pink" /> AI Designer Proposals
                </h4>
                {proposals.map((p, idx) => (
                  <div key={p.id} className="p-2 rounded-md border border-dark-500/40 bg-dark-700/30 hover:border-cyber-500/30 cursor-pointer transition-colors">
                    <div className="flex items-center gap-1.5">
                      <span className={`w-1.5 h-1.5 rounded-full ${
                        p.status === 'shipped' ? 'bg-neon-green' :
                        p.status === 'approved' ? 'bg-cyber-400' :
                        p.status === 'review' ? 'bg-amber' : 'bg-gray-500'
                      } ${p.status === 'review' ? 'animate-pulse' : ''}`} />
                      <span className="text-[10px] font-mono text-white truncate flex-1">{p.title}</span>
                      <span className="text-[9px] font-mono text-gray-500">{p.team}</span>
                    </div>
                    <div className="flex items-center justify-between text-[9px] font-mono mt-1">
                      <span className="text-gray-500">{p.prompt_tokens} tok</span>
                      <span className={
                        p.status === 'shipped' ? 'text-neon-green' :
                        p.status === 'approved' ? 'text-cyber-400' :
                        p.status === 'review' ? 'text-amber' : 'text-gray-500'
                      }>{p.status.toUpperCase()}</span>
                    </div>
                    {idx === 1 && (
                      <div className="mt-1 flex gap-1">
                        <button className="px-2 py-0.5 rounded text-[9px] font-mono bg-neon-green/15 text-neon-green border border-neon-green/30 hover:bg-neon-green/30">approve</button>
                        <button className="px-2 py-0.5 rounded text-[9px] font-mono bg-dark-700 text-gray-400 border border-dark-500/50 hover:text-white">iterate</button>
                        <button className="px-2 py-0.5 rounded text-[9px] font-mono bg-neon-pink/15 text-neon-pink border border-neon-pink/30 hover:bg-neon-pink/30">reject</button>
                      </div>
                    )}
                  </div>
                ))}
              </div>

              {/* ─── Pane 3: Cross-Domain Donut ─── */}
              <div className="glass-panel p-2.5">
                <h4 className="text-[11px] font-mono uppercase tracking-wider text-gray-400 flex items-center gap-1.5 mb-1">
                  <Layers className="w-3 h-3 text-neon-purple" /> Cross-Domain Activity
                </h4>
                <div className="flex items-center gap-2">
                  <svg width="120" height="120" viewBox="0 0 160 160" className="shrink-0">
                    <circle cx={CX} cy={CY} r={R} stroke="#1c2640" strokeWidth={C/4} fill="none" />
                    {arcs.map((a, i) => (
                      <path key={i} d={describeArc(CX, CY, R, a.start + Math.PI/2, a.end + Math.PI/2)}
                        stroke={a.color} strokeWidth={C/4} fill="none" strokeLinecap="butt" />
                    ))}
                    <text x={CX} y={CY - 4} textAnchor="middle" className="fill-white font-mono" fontSize={22} fontWeight="bold">
                      {total}<tspan fontSize={10} dy={-2}>⋅</tspan>
                    </text>
                    <text x={CX} y={CY + 14} textAnchor="middle" className="fill-gray-500 font-mono" fontSize={9}>
                      ACTIVE
                    </text>
                  </svg>
                  <div className="flex-1 space-y-0.5">
                    {DOMAINS.map((d) => (
                      <div key={d.name} className="flex items-center gap-1.5 text-[10px] font-mono">
                        <div className="w-1.5 h-1.5 rounded-full" style={{ background: d.color }} />
                        <span className="text-gray-400 flex-1 truncate">{d.name}</span>
                        <span className="text-white">{d.v}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {/* ─── Pane 4: Quick Actions ─── */}
              <div className="glass-panel p-2.5 space-y-1.5">
                <h4 className="text-[11px] font-mono uppercase tracking-wider text-gray-400 flex items-center gap-1.5">
                  <BellRing className="w-3 h-3 text-neon-orange animate-pulse" /> Quick Actions
                </h4>
                <div className="grid grid-cols-2 gap-1">
                  <button onClick={() => setTicker((p) => [`[${new Date().toLocaleTimeString('en-US',{hour:'2-digit',minute:'2-digit'})}] ▶ spawn-Agent invoked`, ...p].slice(0,18))}
                    className="px-2 py-1.5 rounded-md bg-cyber-500/10 border border-cyber-500/30 hover:bg-cyber-500/25 text-[10px] font-mono text-cyber-400 flex items-center gap-1">
                    <Bot className="w-3 h-3" /> spawn
                  </button>
                  <button className="px-2 py-1.5 rounded-md bg-neon-purple/10 border border-neon-purple/30 hover:bg-neon-purple/25 text-[10px] font-mono text-neon-purple flex items-center gap-1">
                    <Workflow className="w-3 h-3" /> swarm
                  </button>
                  <button onClick={() => setAgents((p) => p.map((a) => ({ ...a, progress: 0, status: 'idle' })))}
                    className="px-2 py-1.5 rounded-md bg-neon-pink/10 border border-neon-pink/30 hover:bg-neon-pink/25 text-[10px] font-mono text-neon-pink flex items-center gap-1">
                    <Pause className="w-3 h-3" /> pause
                  </button>
                  <button className="px-2 py-1.5 rounded-md bg-neon-green/10 border border-neon-green/30 hover:bg-neon-green/25 text-[10px] font-mono text-neon-green flex items-center gap-1">
                    <Send className="w-3 h-3" /> export
                  </button>
                </div>
                <button
                  onClick={() => setTicker((p) => [`[${new Date().toLocaleTimeString('en-US',{hour:'2-digit',minute:'2-digit'})}] ▶ spawned fresh swarm on ${['oilgas','robotics','swarm','cms'][Math.floor(Math.random()*4)]}`, ...p].slice(0,18))}
                  className="w-full mt-1 px-3 py-2 rounded-md bg-gradient-to-r from-cyber-500/20 to-neon-purple/20 border border-cyber-500/30 hover:from-cyber-500/30 hover:to-neon-purple/30 text-[11px] font-mono text-white flex items-center justify-center gap-2">
                  <Sparkles className="w-3 h-3 text-neon-pink" /> Launch Multi-Agent Designer
                </button>
              </div>

              {/* ─── Pane 5: Event Ticker ─── */}
              <div className="glass-panel p-2.5">
                <h4 className="text-[11px] font-mono uppercase tracking-wider text-gray-400 flex items-center gap-1.5 mb-1">
                  <Activity className="w-3 h-3 text-neon-orange animate-pulse" /> Event Stream
                </h4>
                <div className="h-40 overflow-y-auto text-[10px] font-mono space-y-0.5 pr-1">
                  <AnimatePresence initial={false}>
                    {ticker.map((line, i) => (
                      <motion.div key={line + i} initial={{ opacity: 0, x: -6 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0 }}
                        className={i === 0 ? 'text-neon-green' : i < 3 ? 'text-cyber-400' : 'text-gray-500'}>
                        {line}
                      </motion.div>
                    ))}
                  </AnimatePresence>
                </div>
              </div>

              <div className="text-center text-[9px] font-mono text-gray-600 pt-1">
                uptime · {status?.data?.uptime ?? '0h 0m'} · realtime
              </div>
            </div>
          </motion.aside>
        )}
      </AnimatePresence>
    </>
  );
}

// Donut arc helper
function describeArc(cx: number, cy: number, r: number, startAngle: number, endAngle: number) {
  const x1 = cx + r * Math.sin(startAngle);
  const y1 = cy - r * Math.cos(startAngle);
  const x2 = cx + r * Math.sin(endAngle);
  const y2 = cy - r * Math.cos(endAngle);
  const largeArc = endAngle - startAngle > Math.PI ? 1 : 0;
  return `M ${x1} ${y1} A ${r} ${r} 0 ${largeArc} 1 ${x2} ${y2}`;
}

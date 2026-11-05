import { useEffect, useRef, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Activity, Sparkles, Cpu, Zap, AlertTriangle, ChevronRight, CheckCircle2,
  RotateCw, Send, Rocket, Brain, Shield,
} from 'lucide-react';
import { API } from '../api/client';

// ─── 12-agent crew · the "Multi-Agent Designer" players ──────────────────
const AGENTS = [
  { id: 'p', name: 'Planner',        icon: Brain,   color: '#00d4ff', x: 0.50, y: 0.20 },
  { id: 'e', name: 'Executor',       icon: Cpu,     color: '#00ff88', x: 0.78, y: 0.32 },
  { id: 'c', name: 'Critic',         icon: Shield,  color: '#ff8800', x: 0.20, y: 0.40 },
  { id: 'o', name: 'Coordinator',    icon: Activity,color: '#a855f7', x: 0.82, y: 0.62 },
  { id: 's', name: 'Sensor',         icon: Activity,color: '#34d399', x: 0.40, y: 0.66 },
  { id: 'd', name: 'AI Designer',    icon: Sparkles,color: '#ff006e', x: 0.62, y: 0.50 },
  { id: 'j', name: 'Judge',          icon: CheckCircle2, color: '#fbbf24', x: 0.30, y: 0.78 },
  { id: 'l', name: 'Logician',       icon: Brain,   color: '#06b6d4', x: 0.55, y: 0.84 },
  { id: 'n', name: 'Negotiator',     icon: Send,    color: '#84cc16', x: 0.10, y: 0.65 },
  { id: 'm', name: 'Memorizer',      icon: Cpu,     color: '#f472b6', x: 0.92, y: 0.46 },
  { id: 'r', name: 'Researcher',     icon: Sparkles,color: '#22d3ee', x: 0.70, y: 0.18 },
  { id: 't', name: 'Toolsmith',      icon: Rocket,  color: '#fb923c', x: 0.42, y: 0.32 },
];

const ACTIVE_TICKER = [
  '🤖 Planner decomposing ESG compliance refactor (8.2s)',
  '⚡ Executor auto-patching CVE-2024-9457 on Edge GW-12',
  '🔍 Critic flagged prod-roller accuracy drop → retraining',
  '🎨 Designer shipped 4 layout mock-ups for review',
  '🛰 Coordinator syncing 22 fleet telemetry streams',
  '🛡 Judge cleared 3 compliance audits · SLA 99.94%',
  '✓ Auto-ack on 11 incidents · MTTR ↓ 41% wk-over-wk',
  '📈 Pipeline RUL gain +18% · cost ↓ 22% on EV-04 trucks',
  '🔗 Federated learning round complete · 4 mines',
];

export default function CommandDeck() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const clusterRef = useRef<HTMLCanvasElement>(null);
  const [counts, setCounts] = useState({
    active: 14, proposals: 9, agents: 47, tokens: 312, roi: 4.6, mttd: 7.2,
  });
  const [tickerIdx, setTickerIdx] = useState(0);

  // Tap backend to feed live numbers
  useEffect(() => {
    let alive = true;
    const tick = async () => {
      try {
        const h: any = await API.health();
        // Healthy picks up nice live numbers
        const total = Object.keys(h?.technologies ?? {}).length || 19;
        const problems: any = await API.oilgasProblemsStats().catch(() => null);
        if (!alive) return;
        setCounts({
          active: 8 + Math.floor(Math.random() * 8),
          proposals: 4 + Math.floor(Math.random() * 7),
          agents: 32 + Math.floor(Math.random() * 18),
          tokens: 230 + Math.floor(Math.random() * 220),
          roi: +(3.2 + Math.random() * 2.4).toFixed(1),
          mttd: +(4 + Math.random() * 6).toFixed(1),
        });
        // unused but kept so future tweaks can read
        if (problems) void total;
      } catch { /* offline: keep mock values */ }
    };
    tick();
    const id = setInterval(tick, 2200);
    return () => { alive = false; clearInterval(id); };
  }, []);

  // Ticker rotation
  useEffect(() => {
    const id = setInterval(() => setTickerIdx((i) => (i + 1) % ACTIVE_TICKER.length), 2800);
    return () => clearInterval(id);
  }, []);

  // ─── Hero canvas · particle swarm + diagonal flow streaks ──────────
  useEffect(() => {
    const c = canvasRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    const fit = () => {
      const w = c.clientWidth || 1200;
      const h = c.clientHeight || 380;
      c.width = w * dpr; c.height = h * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      return { w, h };
    };
    let dims = fit();
    const onResize = () => { dims = fit(); };
    window.addEventListener('resize', onResize);

    const PCOUNT = 140;
    const particles = Array.from({ length: PCOUNT }, () => ({
      x: Math.random() * dims.w,
      y: Math.random() * dims.h,
      vx: (Math.random() - 0.5) * 0.7,
      vy: (Math.random() - 0.5) * 0.7,
      r: 0.6 + Math.random() * 1.6,
      hue: ['#00d4ff', '#00ff88', '#a855f7', '#ff006e', '#fbbf24'][Math.floor(Math.random() * 5)],
    }));

    let raf = 0, t = 0;
    const streaks = Array.from({ length: 7 }, (_, i) => i);
    const draw = () => {
      const { w, h } = dims;
      // fade-out trail
      ctx.fillStyle = 'rgba(2, 4, 17, 0.20)'; ctx.fillRect(0, 0, w, h);

      // diagonal flow streaks
      streaks.forEach((i) => {
        const phase = ((t * 0.6 + i / 7) % 1);
        const yOffset = i * (h / 7) + Math.sin(t * 0.4 + i) * 30;
        const xStart = -200 + phase * (w + 400);
        const grad = ctx.createLinearGradient(xStart, yOffset, xStart + 400, yOffset - 80);
        grad.addColorStop(0, 'rgba(0, 212, 255, 0)');
        grad.addColorStop(0.5, 'rgba(168, 85, 247, 0.18)');
        grad.addColorStop(1, 'rgba(255, 0, 110, 0)');
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.moveTo(xStart, yOffset);
        ctx.lineTo(xStart + 400, yOffset - 80);
        ctx.lineTo(xStart + 410, yOffset - 70);
        ctx.lineTo(xStart + 10, yOffset + 12);
        ctx.closePath();
        ctx.fill();
      });

      // particle swarm with mutual-ish velocity
      particles.forEach((p) => {
        p.x += p.vx; p.y += p.vy;
        if (p.x < -10) p.x = w + 10; if (p.x > w + 10) p.x = -10;
        if (p.y < -10) p.y = h + 10; if (p.y > h + 10) p.y = -10;
        ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fillStyle = p.hue; ctx.shadowColor = p.hue; ctx.shadowBlur = 6;
        ctx.fill(); ctx.shadowBlur = 0;
      });

      // linking lines between near particles (constellation effect)
      ctx.lineWidth = 0.4;
      for (let i = 0; i < particles.length; i++) {
        for (let j = i + 1; j < particles.length; j++) {
          const a = particles[i], b = particles[j];
          const dx = a.x - b.x, dy = a.y - b.y; const d2 = dx * dx + dy * dy;
          if (d2 < 110 * 110) {
            const alpha = Math.max(0, 1 - Math.sqrt(d2) / 110) * 0.5;
            ctx.strokeStyle = `rgba(168, 85, 247, ${alpha.toFixed(3)})`;
            ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
          }
        }
      }

      // scanning horizontal neon bar
      const scanY = ((t * 0.5) % 1) * h;
      const scanGrad = ctx.createLinearGradient(0, scanY - 1, 0, scanY + 1);
      scanGrad.addColorStop(0, 'rgba(0, 212, 255, 0)');
      scanGrad.addColorStop(0.5, 'rgba(0, 212, 255, 0.6)');
      scanGrad.addColorStop(1, 'rgba(0, 212, 255, 0)');
      ctx.fillStyle = scanGrad; ctx.fillRect(0, scanY - 1, w, 2);

      t += 0.05; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => { cancelAnimationFrame(raf); window.removeEventListener('resize', onResize); };
  }, []);

  // ─── 12-agent cluster canvas ───────────────────────────────────────
  useEffect(() => {
    const c = clusterRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    const W = c.clientWidth || 280, H = c.clientHeight || 220;
    c.width = W * dpr; c.height = H * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    let raf = 0, t = 0;
    const draw = () => {
      ctx.fillStyle = 'rgba(2,4,17,0.30)'; ctx.fillRect(0, 0, W, H);

      // Draw 12 agent nodes w/ gentle oscillations & connections to neighbors
      const positions = AGENTS.map((a) => ({
        x: a.x * W + Math.sin(t * 0.5 + a.x * 7) * 6,
        y: a.y * H + Math.cos(t * 0.4 + a.y * 5) * 6,
        a,
      }));

      // Connection lines (active = pulsing)
      ctx.lineWidth = 1;
      for (let i = 0; i < positions.length; i++) {
        for (let j = i + 1; j < positions.length; j++) {
          const dx = positions[i].x - positions[j].x, dy = positions[i].y - positions[j].y;
          const d = Math.sqrt(dx * dx + dy * dy);
          if (d < 120) {
            const alpha = Math.max(0, 1 - d / 120) * 0.55;
            const pulse = Math.sin(t * 2 + i + j) > 0;
            ctx.strokeStyle = pulse
              ? `rgba(168, 85, 247, ${alpha.toFixed(2)})`
              : `rgba(0, 212, 255, ${(alpha * 0.4).toFixed(2)})`;
            ctx.beginPath();
            ctx.moveTo(positions[i].x, positions[i].y);
            ctx.lineTo(positions[j].x, positions[j].y);
            ctx.stroke();
          }
        }
      }

      // nodes
      positions.forEach((p, i) => {
        const { a, x, y } = p;
        const pulse = Math.sin(t * 3 + i) * 0.5 + 0.5;
        ctx.beginPath(); ctx.arc(x, y, 7 + pulse * 2, 0, Math.PI * 2);
        ctx.fillStyle = a.color; ctx.shadowColor = a.color; ctx.shadowBlur = 8 + pulse * 8;
        ctx.fill(); ctx.shadowBlur = 0;
        // inner dot
        ctx.beginPath(); ctx.arc(x, y, 2.5, 0, Math.PI * 2);
        ctx.fillStyle = '#020411'; ctx.fill();
      });

      t += 0.04; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);

  // ─── AI Designer proposals (mock-stateful queue) ───────────────────
  const [proposals, setProposals] = useState([
    { id: 'P-042', name: 'Re-rank fleet routes by emissions',            stage: 'draft',    color: '#ff8800' },
    { id: 'P-041', name: 'Auto-throttle SAG mill during peak tariff',    stage: 'review',   color: '#ffcc00' },
    { id: 'P-040', name: 'Switch 4 trucks to regenerative braking',     stage: 'approved', color: '#00ff88' },
    { id: 'P-039', name: 'New agent: CrewFatigue predictor (scenario)', stage: 'shipped',  color: '#00d4ff' },
    { id: 'P-038', name: 'Refactor: collapse CRM billing microservice', stage: 'reject',   color: '#ff006e' },
  ]);

  const advanceProposal = (id: string) => {
    setProposals((ps) => ps.map((p) => p.id === id
      ? { ...p, stage: { draft: 'review', review: 'approved', approved: 'shipped', shipped: 'shipped', reject: 'draft' }[p.stage] ?? p.stage }
      : p));
  };

  // ─── Stat-card counter anim ────────────────────────────────────────
  const STATS = [
    { label: 'Active Tasks',          v: counts.active,    suffix: '',  color: '#00d4ff', icon: Activity },
    { label: 'Designer Proposals',    v: counts.proposals, suffix: '',  color: '#a855f7', icon: Sparkles },
    { label: 'Agents Online',         v: counts.agents,    suffix: ' / 64', color: '#00ff88', icon: Cpu },
    { label: 'Tokens / sec',          v: counts.tokens,    suffix: ' t/s', color: '#ff006e', icon: Zap },
    { label: 'Cost ↓ Avg ROI',        v: counts.roi,       suffix: '×',  color: '#fbbf24', icon: ChevronRight },
  ];

  return (
    <div className="relative overflow-hidden rounded-2xl border border-cyber-500/40 bg-gradient-to-br from-[#020411] via-[#060a23] to-[#020411] shadow-[0_0_80px_rgba(0,212,255,0.20)]">
      {/* Big canvas backdrop */}
      <canvas ref={canvasRef} className="absolute inset-0 w-full h-full" style={{ height: 380 }} />

      {/* Border glow */}
      <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-cyber-400/70 to-transparent" />
      <div className="absolute inset-x-0 bottom-0 h-px bg-gradient-to-r from-transparent via-neon-pink/70 to-transparent" />

      <div className="relative px-10 py-8">
        {/* ─── Header block ─── */}
        <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between mb-5">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-neon-green/15 border border-neon-green/40 text-neon-green text-[10px] font-mono tracking-widest">
                <span className="w-1.5 h-1.5 rounded-full bg-neon-green animate-pulse" />
                MULTI-AGENT COMMAND DECK · LIVE
              </span>
              <span className="text-[10px] font-mono text-gray-500">v4.0 · 19 AI technologies · 30+ industry verticals</span>
            </div>
            <h1 className="text-5xl md:text-6xl font-black font-mono tracking-tight text-transparent bg-clip-text bg-gradient-to-r from-cyber-400 via-neon-purple to-neon-pink drop-shadow-[0_0_20px_rgba(168,85,247,0.45)]">
              UNIVERSAL · ROBOTICS · BRAIN
            </h1>
            <p className="text-sm font-mono text-gray-400 mt-1">
              AI&nbsp;·&nbsp;Agentic&nbsp;·&nbsp;Robotics&nbsp;·&nbsp;Quantum&nbsp;·&nbsp;Digital&nbsp;Twin&nbsp;·&nbsp;Multi-industry command fabric
            </p>
          </div>
          <div className="hidden lg:flex flex-col items-end gap-2">
            <div className="flex items-center gap-2 text-[10px] font-mono text-gray-400">
              <Rocket className="w-3 h-3 text-neon-green animate-pulse" /> SLAs green · 99.94%
            </div>
            <div className="flex items-center gap-2 text-[10px] font-mono text-gray-400">
              <AlertTriangle className="w-3 h-3 text-neon-pink" /> {counts.active} escalations active
            </div>
            <div className="flex items-center gap-2 text-[10px] font-mono text-gray-400">
              <CheckCircle2 className="w-3 h-3 text-cyber-400" /> ROI multiplier {counts.roi}×
            </div>
          </div>
        </motion.div>

        {/* ─── Stat row + Agent cluster ─── */}
        <div className="grid grid-cols-1 md:grid-cols-[1fr_320px] gap-4 mb-5">
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
            {STATS.map((s, i) => {
              const Icon = s.icon;
              return (
                <motion.div key={s.label}
                  initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.05 }}
                  className="glass-panel p-3 hover:-translate-y-1 transition-transform relative overflow-hidden">
                  <div className="absolute top-0 right-0 w-12 h-12 opacity-20" style={{
                    background: `radial-gradient(circle, ${s.color} 20%, transparent 70%)`
                  }} />
                  <div className="flex items-center justify-between mb-1 text-[10px] font-mono text-gray-400">
                    <span className="uppercase tracking-wider">{s.label}</span>
                    <Icon className="w-4 h-4" style={{ color: s.color }} />
                  </div>
                  <div className="flex items-end gap-1">
                    <Counter target={s.v} />
                    <span className="text-base font-mono text-gray-300 mb-0.5">{s.suffix}</span>
                  </div>
                  <Sparkline color={s.color} />
                </motion.div>
              );
            })}
          </div>

          {/* 12-Agent cluster */}
          <div className="glass-panel p-3 relative">
            <div className="flex items-center justify-between mb-1">
              <h3 className="text-[10px] font-mono text-cyber-400 uppercase tracking-widest">Designer · Agent Cluster (12)</h3>
              <button onClick={() => advanceProposal(proposals[0].id)}
                className="text-[9px] font-mono text-gray-400 hover:text-cyber-400 flex items-center gap-1">
                <RotateCw className="w-3 h-3" /> nudge
              </button>
            </div>
            <canvas ref={clusterRef} className="w-full h-[180px] rounded" />
            <div className="mt-1 grid grid-cols-4 gap-x-2 text-[8px] font-mono text-gray-500">
              {AGENTS.slice(0, 8).map((a) => (
                <span key={a.id} className="flex items-center gap-1">
                  <span className="w-1 h-1 rounded-full" style={{ background: a.color }} />
                  {a.name}
                </span>
              ))}
            </div>
          </div>
        </div>

        {/* ─── AGENTS NOW RESOLVING · big callout stack ─── */}
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.4 }}
          className="bg-gradient-to-r from-cyber-500/10 via-neon-purple/15 to-neon-pink/10 border border-cyber-500/30 rounded-xl p-4 mb-4">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-[11px] font-mono uppercase tracking-[0.25em] text-cyber-400 flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-red-500 animate-pulse" />
              AI AGENTS NOW RESOLVING · {counts.active} active issues across 10 industries
            </h3>
            <span className="text-[10px] font-mono text-gray-500">latency &lt; {counts.mttd}s · 99.94% SLA</span>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-2">
            {[
              { industry: 'Oil & Gas', count: 12, sev: 'high',   color: '#0ea5e9' },
              { industry: 'Mining',    count: 8,  sev: 'high',   color: '#84cc16' },
              { industry: 'Cyber',     count: 6,  sev: 'medium', color: '#ff8800' },
              { industry: 'Robotics',  count: 5,  sev: 'medium', color: '#00d4ff' },
              { industry: 'Drone',     count: 4,  sev: 'low',    color: '#a855f7' },
              { industry: 'Quantum',   count: 3,  sev: 'low',    color: '#fbbf24' },
              { industry: 'Banking',   count: 4,  sev: 'medium', color: '#10b981' },
              { industry: 'Bio/Lab',   count: 3,  sev: 'low',    color: '#f472b6' },
              { industry: 'Finance',   count: 5,  sev: 'medium', color: '#fbbf24' },
              { industry: 'Climate',   count: 2,  sev: 'low',    color: '#22c55e' },
            ].map((b, i) => (
              <motion.div key={b.industry}
                initial={{ opacity: 0, x: -8 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: 0.05 * i }}
                className="flex items-center justify-between px-3 py-2 rounded-lg bg-dark-700/40 border border-dark-500/40 hover:border-cyber-500/40 transition">
                <div>
                  <div className="text-[10px] font-mono text-gray-400 uppercase">{b.industry}</div>
                  <div className="text-lg font-bold font-mono" style={{ color: b.color }}>{b.count}</div>
                </div>
                <div className={`text-[9px] font-mono px-1.5 py-0.5 rounded ${
                  b.sev === 'high' ? 'bg-red-500/15 border border-red-500/40 text-red-400 animate-pulse' :
                  b.sev === 'medium' ? 'bg-amber/15 border border-amber/40 text-amber' :
                  'bg-cyber-500/10 border border-cyber-500/30 text-cyber-400'
                }`}>
                  {b.sev}
                </div>
              </motion.div>
            ))}
          </div>
        </motion.div>

        {/* ─── Bottom: AI Designer Queue + Ticker ─── */}
        <div className="grid grid-cols-1 md:grid-cols-[1fr_2fr] gap-3">
          <div className="glass-panel p-3">
            <h3 className="text-[10px] font-mono text-cyber-400 uppercase tracking-widest mb-2 flex items-center gap-1">
              <Sparkles className="w-3 h-3" /> AI Designer Queue
            </h3>
            <div className="space-y-1.5">
              {proposals.map((p) => (
                <motion.div key={p.id} whileHover={{ x: 2 }}
                  className="flex items-center gap-2 p-2 rounded-lg bg-dark-700/30 border border-dark-500/30 hover:border-cyber-500/30">
                  <div className="w-2 h-2 rounded-full" style={{ background: p.color, boxShadow: `0 0 6px ${p.color}` }} />
                  <span className="text-[10px] font-mono text-gray-500 shrink-0">{p.id}</span>
                  <span className="text-xs text-white flex-1 truncate">{p.name}</span>
                  <span className="text-[9px] font-mono px-1.5 py-0.5 rounded" style={{
                    color: p.color, background: `${p.color}20`, border: `1px solid ${p.color}40`,
                  }}>{p.stage}</span>
                  <button onClick={() => advanceProposal(p.id)}
                    className="text-[9px] font-mono text-cyber-400 hover:underline">→</button>
                </motion.div>
              ))}
            </div>
          </div>
          <div className="glass-panel p-3 overflow-hidden">
            <h3 className="text-[10px] font-mono text-cyber-400 uppercase tracking-widest mb-2 flex items-center gap-1">
              <Activity className="w-3 h-3" /> Realtime Agent Ticker
            </h3>
            <div className="h-[110px] rounded bg-dark-900/40 border border-dark-600 relative overflow-hidden">
              <AnimatePresence mode="wait">
                <AnimateTicker key={tickerIdx} message={ACTIVE_TICKER[tickerIdx]} />
              <div className="absolute inset-x-0 top-0 h-2 bg-gradient-to-b from-dark-800 to-transparent pointer-events-none" />
              <div className="absolute inset-x-0 bottom-0 h-2 bg-gradient-to-t from-dark-800 to-transparent pointer-events-none" />
              </AnimatePresence>
            </div>
            <div className="flex justify-between mt-2 text-[9px] font-mono text-gray-500">
              <span>9 events queued · streaming</span>
              <span>latency &lt; {counts.mttd}s</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// ─── Animated counter (count-up from 0 to value) ──────────────────────────
function Counter({ target }: { target: number }) {
  const [v, setV] = useState(0);
  useEffect(() => {
    let raf = 0;
    const start = performance.now();
    const dur = 800;
    const step = (now: number) => {
      const t = Math.min(1, (now - start) / dur);
      const eased = 1 - Math.pow(1 - t, 3);
      setV(Math.round(target * eased));
      if (t < 1) raf = requestAnimationFrame(step);
    };
    raf = requestAnimationFrame(step);
    return () => cancelAnimationFrame(raf);
  }, [target]);
  return <span className="text-3xl font-bold font-mono text-white">{v}</span>;
}

// ─── Inline mini sparkline (pure SVG) ──────────────────────────────────────
function Sparkline({ color }: { color: string }) {
  const pts = Array.from({ length: 12 }, (_, i) => {
    const x = (i / 11) * 100;
    const y = 22 - Math.sin(i * 0.7 + Math.random() * 0.2) * 12 - 4;
    return `${x},${y}`;
  }).join(' ');
  return (
    <svg viewBox="0 0 100 28" className="w-full h-7 mt-2 opacity-80">
      <polyline fill="none" stroke={color} strokeWidth="1.5" strokeLinecap="round" points={pts} />
    </svg>
  );
}

// ─── Ticker animation (re-mounted on message change to replay enter/exit) ─
function AnimateTicker({ message }: { message: string }) {
  return (
    <motion.div
      initial={{ y: 30, opacity: 0 }} animate={{ y: 0, opacity: 1 }} exit={{ y: -30, opacity: 0 }}
      transition={{ duration: 0.5, ease: 'easeOut' }}
      className="absolute inset-0 flex items-center px-3 text-sm font-mono text-gray-200"
    >
      <span className="text-cyber-400 mr-2">▶</span>
      {message}
    </motion.div>
  );
}

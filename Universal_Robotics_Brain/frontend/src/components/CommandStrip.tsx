import { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { Activity, Bot, Brain, Cpu, Zap, Workflow, LayoutTemplate, Shield } from 'lucide-react';

interface CommandStripProps {
  activeCount: number;
  proposalsInReview: number;
  agentsOnline: number;
  tokPerSec: number;
}

const SWARM = [
  { name: 'Planner',    icon: Brain,    color: '#00d4ff' },
  { name: 'Executor',   icon: Zap,      color: '#fbbf24' },
  { name: 'Critic',     icon: Shield,   color: '#ff006e' },
  { name: 'Coordinator',icon: Workflow, color: '#a855f7' },
  { name: 'Sensor',     icon: Cpu,      color: '#34d399' },
  { name: 'Designer',   icon: LayoutTemplate, color: '#00ff88' },
  { name: 'Judge',      icon: Shield,   color: '#60a5fa' },
  { name: 'Critic-2',   icon: Bot,      color: '#f472b6' },
];

export default function CommandStrip({ activeCount, proposalsInReview, agentsOnline, tokPerSec }: CommandStripProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  // ─── Animated waveform across the full width ──────────────────────────
  useEffect(() => {
    const c = canvasRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    const cssW = c.clientWidth || 1200, cssH = c.clientHeight || 64;
    c.width = cssW * dpr; c.height = cssH * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    let raf = 0, t = 0;
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, cssW, cssH);
      // baseline grid
      ctx.strokeStyle = 'rgba(0, 212, 255, 0.06)';
      for (let y = 0; y < cssH; y += 16) {
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(cssW, y); ctx.stroke();
      }
      // composite waveform: 3 stacked sine layers
      const layers = [
        { amp: 0.32, color: 'rgba(0, 212, 255, 0.45)', speed: 0.65 },
        { amp: 0.22, color: 'rgba(168, 85, 247, 0.50)', speed: 0.95 },
        { amp: 0.28, color: 'rgba(255, 0, 110, 0.50)', speed: 1.25 },
      ];
      layers.forEach((L) => {
        ctx.beginPath();
        ctx.strokeStyle = L.color;
        ctx.lineWidth = 1.4;
        for (let x = 0; x <= cssW; x += 2) {
          const y = cssH / 2 + Math.sin((x / 30) + t * L.speed) * cssH * L.amp
                       + Math.sin((x / 11) + t * L.speed * 0.7) * cssH * L.amp * 0.4;
          if (x === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.stroke();
      });
      // vertical scan line scrolling across
      const scanX = (t * 80) % cssW;
      const grd = ctx.createLinearGradient(scanX - 60, 0, scanX + 60, 0);
      grd.addColorStop(0, 'rgba(0, 255, 136, 0)');
      grd.addColorStop(0.5, 'rgba(0, 255, 136, 0.4)');
      grd.addColorStop(1, 'rgba(0, 255, 136, 0)');
      ctx.fillStyle = grd;
      ctx.fillRect(scanX - 60, 0, 120, cssH);
      t += 0.04; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);

  return (
    <motion.div initial={{ opacity: 0, y: -8 }} animate={{ opacity: 1, y: 0 }}
      className="glass-panel overflow-hidden border-y border-cyber-500/40 shadow-[0_0_24px_rgba(0,212,255,0.18)]">
      <div className="flex">
        {/* Left: live waveform */}
        <div className="relative flex-1 min-w-0">
          <canvas ref={canvasRef} className="w-full h-[72px]" />
          <div className="absolute inset-0 flex items-center px-3">
            <div className="flex items-center gap-2 mr-3">
              <div className="relative">
                <Activity className="w-5 h-5 text-cyber-400" />
                <span className="absolute -top-1 -right-1 w-2 h-2 rounded-full bg-neon-green animate-pulse" />
              </div>
              <div>
                <div className="text-[11px] font-bold text-white font-mono uppercase tracking-wider">Real-Time AI · Multi-Agent Command Strip</div>
                <div className="text-[9px] font-mono text-gray-500">live waveform · 8-agent swarm · event ticker feeds via /orchestrator</div>
              </div>
            </div>
            <div className="flex items-center gap-1.5 ml-auto">
              {SWARM.map((s, i) => {
                const Icon = s.icon;
                return (
                  <motion.div key={s.name}
                    animate={{ y: [0, -2, 0], opacity: [0.65, 1, 0.65] }}
                    transition={{ duration: 1.6, delay: i * 0.12, repeat: Infinity }}
                    className="flex items-center gap-1 px-2 py-1 rounded-full glass-panel border"
                    style={{ borderColor: s.color + '55' }}>
                    <Icon className="w-3 h-3" style={{ color: s.color }} />
                    <span className="text-[10px] font-mono text-white hidden xl:inline">{s.name}</span>
                    <span className="w-1 h-1 rounded-full animate-pulse" style={{ background: s.color }} />
                  </motion.div>
                );
              })}
            </div>
          </div>
        </div>
      </div>
      {/* Bottom KPI row */}
      <div className="grid grid-cols-2 md:grid-cols-4 divide-x divide-cyber-900/50 border-t border-cyber-500/20 bg-dark-900/40">
        <KpiCell label="ACTIVE TASKS"   value={`${activeCount}`}          color="text-cyber-400"    glow />
        <KpiCell label="PROPOSALS"      value={`${proposalsInReview}`}    color="text-neon-pink"   glow />
        <KpiCell label="AGENTS ONLINE"  value={`${agentsOnline}`}         color="text-neon-green"  glow />
        <KpiCell label="TOKENS / SEC"   value={`${tokPerSec}`}            color="text-neon-purple" glow />
      </div>
    </motion.div>
  );
}

function KpiCell({ label, value, color, glow }: { label: string; value: string; color: string; glow?: boolean }) {
  return (
    <div className="px-4 py-2 text-center relative">
      <div className={`text-xl font-bold font-mono ${color} ${glow ? 'animate-pulse' : ''}`}>{value}</div>
      <div className="text-[9px] font-mono text-gray-500 uppercase tracking-widest">{label}</div>
    </div>
  );
}

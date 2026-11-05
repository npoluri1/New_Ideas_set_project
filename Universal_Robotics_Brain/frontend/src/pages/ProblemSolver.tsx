import { useEffect, useRef, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Activity, AlertTriangle, CheckCircle2, Search, ChevronRight, X,
  Sliders, GitBranch, Brain, Zap, Eye, RefreshCw, Sparkles, Network,
  Cpu, Compass, Layers, Gauge, BellRing, Hammer, Wrench, Shield,
} from 'lucide-react';
import {
  ResponsiveContainer, RadarChart, PolarGrid, PolarAngleAxis, Radar,
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, RadialBarChart, RadialBar,
  PolarRadiusAxis,
} from 'recharts';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';
import StatusBadge from '../components/StatusBadge';

// ─── Categorical icon/colour helpers ───────────────────────────────────────
const CAT_META: Record<string, { icon: JSX.Element; color: string }> = {
  ALL:  { icon: <Activity className="w-4 h-4" />, color: 'text-cyber-400' },
  DR:   { icon: <Hammer className="w-4 h-4" />,    color: 'text-neon-yellow' },
  PR:   { icon: <Gauge className="w-4 h-4" />,     color: 'text-neon-green' },
  WI:   { icon: <Shield className="w-4 h-4" />,    color: 'text-neon-orange' },
  HS:   { icon: <AlertTriangle className="w-4 h-4" />, color: 'text-neon-pink' },
  EQ:   { icon: <Wrench className="w-4 h-4" />,    color: 'text-neon-blue' },
  RM:   { icon: <Layers className="w-4 h-4" />,    color: 'text-neon-purple' },
  PL:   { icon: <Network className="w-4 h-4" />,    color: 'text-neon-green' },
  RF:   { icon: <Sparkles className="w-4 h-4" />,   color: 'text-neon-pink' },
  OF:   { icon: <Compass className="w-4 h-4" />,    color: 'text-neon-blue' },
  DT:   { icon: <Cpu className="w-4 h-4" />,       color: 'text-neon-purple' },
};
const STATUS_COLOR: Record<string, string> = {
  escalated:     '#ff006e',
  open:          '#ff4d6d',
  investigating: '#ffcc00',
  monitoring:    '#00d4ff',
  resolved:      '#00ff88',
};
const STATUS_TINT: Record<string, string> = {
  escalated: 'text-red-400',
  open: 'text-neon-pink',
  investigating: 'text-amber',
  monitoring: 'text-neon-blue',
  resolved: 'text-neon-green',
};

export default function ProblemSolver() {
  // ─── State ────────────────────────────────────────────────────────────
  const [activeCat, setActiveCat] = useState('ALL');
  const [activeStatus, setActiveStatus] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [selected, setSelected] = useState<any | null>(null);
  const [sliders, setSliders] = useState({ fix_velocity: 0.5, cost_tolerance: 0.5, operational_impact: 0.5 });
  const [simResult, setSimResult] = useState<any | null>(null);
  const [actionQueue, setActionQueue] = useState<{ ts: string; msg: string; tint: string }[]>([
    { ts: '—', msg: 'URB ProblemSolver.AI online · 150+ Oil & Gas problems armed', tint: 'text-neon-green' },
  ]);

  // ─── Polling 2.5s for stats, 4.5s for problem list ────────────────────
  const { data: stats } = usePolling(() => API.oilgasProblemsStats() as Promise<any>, 2200);
  const { data: list, lastUpdate } = usePolling(
    () => API.oilgasProblemsList({ category: activeCat === 'ALL' ? undefined : activeCat, status: activeStatus ?? undefined, page: 1, limit: 60 }) as Promise<any>,
    4500,
  );

  const problems: any[] = list?.result?.problems ?? [];
  const filtered = problems.filter((p) => {
    if (search && !`${p.id} ${p.name} ${p.location}`.toLowerCase().includes(search.toLowerCase())) return false;
    return true;
  });

  const logAction = (msg: string, tint = 'text-neon-blue') => {
    setActionQueue((prev) => [{ ts: new Date().toLocaleTimeString(), msg, tint }, ...prev].slice(0, 30));
  };

  // ─── 4 canvas refs ───────────────────────────────────────────────────
  const heatmap2DRef       = useRef<HTMLCanvasElement>(null);
  const twinFaults3DRef    = useRef<HTMLCanvasElement>(null);
  const causalGraphRef     = useRef<HTMLCanvasElement>(null);
  const neuralNetRef       = useRef<HTMLCanvasElement>(null);

  // ─── EFFECT: Status heatmap (2D grid 15x10) ──────────────────────────
  useEffect(() => {
    const c = heatmap2DRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    const cssW = c.clientWidth || 580, cssH = c.clientHeight || 220;
    c.width = cssW * dpr; c.height = cssH * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    let raf = 0, t = 0;
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, cssW, cssH);
      const cols = 15, rows = 10;
      const cw = (cssW - 24) / cols, ch = (cssH - 24) / rows;
      for (let r = 0; r < rows; r++) {
        for (let c1 = 0; c1 < cols; c1++) {
          const idx = r * cols + c1;
          const p = problems[idx];
          let sev = 0;
          let pulsing = false;
          if (p) {
            sev = p.severity;
            pulsing = p.status === 'escalated' || (p.status === 'open' && sev > 0.85);
          } else {
            sev = 0.06 + (idx % 9) * 0.018;
          }
          const x = 12 + c1 * cw, y = 12 + r * ch;
          const status = p?.status || 'monitoring';
          const baseColor = STATUS_COLOR[status] || '#ff8800';
          const glow = pulsing ? 6 + Math.sin(t * 5 + idx) * 3 : 0;
          ctx.fillStyle = baseColor;
          ctx.globalAlpha = 0.25 + sev * 0.65;
          ctx.fillRect(x + 1, y + 1, cw - 2, ch - 2);
          ctx.globalAlpha = 1;
          if (glow > 0) {
            ctx.shadowColor = baseColor; ctx.shadowBlur = glow;
            ctx.shadowBlur = 0;
          }
        }
      }
      // Column labels
      ctx.fillStyle = '#6b7280'; ctx.font = '9px JetBrains Mono';
      ctx.fillText('15 categories × 10 problems = 150 issues', 14, cssH - 4);
      t += 0.05; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [problems]);

  // ─── EFFECT: Twin Faults 3D (wireframe rig with problem locations) ──
  useEffect(() => {
    const c = twinFaults3DRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    const cssW = c.clientWidth || 320, cssH = c.clientHeight || 200;
    c.width = cssW * dpr; c.height = cssH * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    let raf = 0, t = 0;
    const project = (x: number, y: number, z: number, ang: number) => {
      const cx = Math.cos(ang), sn = Math.sin(ang);
      const X = x * cx - z * sn;
      const Z = x * sn + z * cx;
      return { sx: cssW / 2 + X - Z * 0.4, sy: cssH * 0.7 + y * 0.7 - Z * 0.4 };
    };
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, cssW, cssH);
      const ang = (t * 0.15) % (Math.PI * 2);
      // sea level grid
      ctx.strokeStyle = 'rgba(0, 212, 255, 0.12)';
      for (let i = -6; i <= 6; i++) {
        const a = project(-120, 0, i * 30, ang);
        const b = project(120, 0, i * 30, ang);
        ctx.beginPath(); ctx.moveTo(a.sx, a.sy); ctx.lineTo(b.sx, b.sy); ctx.stroke();
        const c2 = project(i * 30, 0, -120, ang);
        const d = project(i * 30, 0, 120, ang);
        ctx.beginPath(); ctx.moveTo(c2.sx, c2.sy); ctx.lineTo(d.sx, d.sy); ctx.stroke();
      }
      // rig wireframe
      const drawBox = (sx: number, ex: number, h: number, color: string) => {
        const corners = [
          [sx, 0, sx], [ex, 0, sx], [ex, 0, ex], [sx, 0, ex],
          [sx, h, sx], [ex, h, sx], [ex, h, ex], [sx, h, ex],
        ];
        const edges = [[0,1],[1,2],[2,3],[3,0],[4,5],[5,6],[6,7],[7,4],[0,4],[1,5],[2,6],[3,7]];
        edges.forEach(([a, b]) => {
          const A = project(...corners[a] as [number, number, number], ang);
          const B = project(...corners[b] as [number, number, number], ang);
          ctx.strokeStyle = color; ctx.lineWidth = 1;
          ctx.beginPath(); ctx.moveTo(A.sx, A.sy); ctx.lineTo(B.sx, B.sy); ctx.stroke();
        });
      };
      drawBox(-80, 80, 30, 'rgba(0,212,255,0.6)');    // platform hull
      drawBox(-15, 15, 130, 'rgba(255,136,0,0.7)');   // derrick
      drawBox(-50, -30, 65, 'rgba(168,85,247,0.6)');  // flare stack
      drawBox(40, 70, 18, 'rgba(0,255,136,0.6)');     // process area

      // Overlay problem pulses
      const locations = [
        { x: 0, y: 6, z: -12, color: '#ff006e' },     // drill string
        { x: -20, y: -22, z: 22, color: '#ffcc00' },  // top drive
        { x: 50, y: 4, z: 6, color: '#00d4ff' },      // separator
        { x: -55, y: 32, z: -55, color: '#a855f7' },  // flare
      ];
      locations.forEach((l, i) => {
        const p = project(l.x, l.y, l.z, ang);
        const phase = (t * 3 + i * 0.7) % (Math.PI * 2);
        const r = 8 + Math.sin(phase) * 4;
        ctx.beginPath(); ctx.arc(p.sx, p.sy, r, 0, Math.PI * 2);
        ctx.fillStyle = l.color; ctx.globalAlpha = 0.4 + Math.sin(phase) * 0.3;
        ctx.fill(); ctx.globalAlpha = 1;
        ctx.strokeStyle = l.color; ctx.lineWidth = 1.5; ctx.stroke();
      });

      ctx.fillStyle = '#6b7280'; ctx.font = '9px JetBrains Mono';
      ctx.fillText('TWIN FAULTS ▸ realtime defect overlay', 8, cssH - 6);
      t += 0.04; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);

  // ─── EFFECT: Causal Graph Canvas (force-directed style) ──────────────
  useEffect(() => {
    if (!selected) return;
    const c = causalGraphRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    const cssW = c.clientWidth || 320, cssH = c.clientHeight || 200;
    c.width = cssW * dpr; c.height = cssH * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    // Build nodes dynamical per selected problem
    const seed = selected.id ?? 'X';
    const rand = (s: string) => {
      let h = 0;
      for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0;
      return (h % 1000) / 1000;
    };
    const nodes: { x: number; y: number; r: number; label: string; color: string; cause: boolean }[] = [
      { x: cssW / 2, y: cssH / 2, r: 22, label: selected.id, color: STATUS_COLOR[selected.status] || '#ff006e', cause: false },
    ];
    for (let i = 0; i < 3; i++) {
      nodes.push({
        x: cssW * 0.25 + rand(seed + 'c' + i) * cssW * 0.5,
        y: cssH * 0.20 + rand(seed + 'cy' + i) * cssH * 0.6,
        r: 10,
        label: ['Sensor drift', 'Cal. aging', 'Operator'][i],
        color: '#00d4ff',
        cause: true,
      });
    }
    for (let i = 0; i < 3; i++) {
      nodes.push({
        x: cssW * 0.6 + rand(seed + 'e' + i) * cssW * 0.35,
        y: cssH * 0.2 + rand(seed + 'ey' + i) * cssH * 0.7,
        r: 11,
        label: ['Prod loss', 'Cost ↑', 'Safety risk'][i],
        color: '#ff006e',
        cause: false,
      });
    }

    let raf = 0, t = 0;
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, cssW, cssH);
      // animate positions
      nodes.forEach((n, i) => {
        n.x += Math.sin(t * 0.6 + i) * 0.4;
        n.y += Math.cos(t * 0.5 + i * 1.3) * 0.4;
      });
      // edges cause → problem → effect
      for (let i = 1; i <= 3; i++) ctx.beginPath(), 0;
      const drawEdge = (a: typeof nodes[0], b: typeof nodes[0]) => {
        const grad = ctx.createLinearGradient(a.x, a.y, b.x, b.y);
        grad.addColorStop(0, a.color); grad.addColorStop(1, b.color);
        ctx.strokeStyle = grad; ctx.lineWidth = 1.6;
        ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
      };
      for (let i = 1; i <= 3; i++) drawEdge(nodes[i], nodes[0]);
      for (let i = 4; i <= 6; i++) drawEdge(nodes[0], nodes[i]);

      // nodes
      nodes.forEach((n) => {
        ctx.beginPath(); ctx.arc(n.x, n.y, n.r, 0, Math.PI * 2);
        ctx.fillStyle = n.color; ctx.shadowColor = n.color; ctx.shadowBlur = 12;
        ctx.fill(); ctx.shadowBlur = 0;
        ctx.fillStyle = '#fff'; ctx.font = '9px JetBrains Mono'; ctx.textAlign = 'center';
        ctx.fillText(n.label, n.x, n.y + n.r + 12);
        ctx.textAlign = 'left';
      });

      ctx.fillStyle = '#6b7280'; ctx.font = '9px JetBrains Mono';
      ctx.fillText('CAUSAL · upstream ▸ problem ▸ downstream', 8, cssH - 6);
      t += 0.04; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [selected]);

  // ─── EFFECT: Neural Net Canvas (LSTM kick detector visualization) ────
  useEffect(() => {
    const c = neuralNetRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    const cssW = c.clientWidth || 320, cssH = c.clientHeight || 200;
    c.width = cssW * dpr; c.height = cssH * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    let raf = 0, t = 0;
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, cssW, cssH);
      const layers = [4, 6, 5, 3];
      const layerGap = cssW / (layers.length + 1);
      const positions: { x: number; y: number }[][] = layers.map((n, li) => {
        const x = layerGap * (li + 1);
        const space = (cssH - 40) / (n + 1);
        return Array.from({ length: n }, (_, ni) => ({ x, y: space * (ni + 1) + 20 }));
      });
      // connections
      ctx.strokeStyle = 'rgba(168, 85, 247, 0.18)';
      for (let li = 0; li < layers.length - 1; li++) {
        const a = positions[li], b = positions[li + 1];
        for (let i = 0; i < a.length; i++) {
          for (let j = 0; j < b.length; j++) {
            const w = 0.5 + 0.5 * Math.sin(t * 2 + i + j + li);
            const alpha = 0.15 + 0.45 * w;
            ctx.strokeStyle = `rgba(168, 85, 247, ${alpha.toFixed(2)})`;
            ctx.lineWidth = 0.5 + w;
            ctx.beginPath(); ctx.moveTo(a[i].x, a[i].y); ctx.lineTo(b[j].x, b[j].y); ctx.stroke();
          }
        }
      }
      // nodes
      const pulses: { x: number; y: number; color: string; t: number }[] = [];
      positions.forEach((layer, li) => {
        layer.forEach((p, ni) => {
          const isOutput = li === layers.length - 1;
          const isInput = li === 0;
          const color = isOutput ? '#ff006e' : isInput ? '#00d4ff' : '#a855f7';
          const r = isInput ? 8 : li === layers.length - 1 ? 9 : 6;
          ctx.beginPath(); ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
          ctx.fillStyle = color; ctx.shadowColor = color; ctx.shadowBlur = 10;
          ctx.fill(); ctx.shadowBlur = 0;
          // Emit pulse waves
          if (Math.random() > 0.985) pulses.push({ x: p.x, y: p.y, color, t: 0 });
        });
      });
      // pulses
      for (let i = pulses.length - 1; i >= 0; i--) {
        const p = pulses[i];
        p.t += 0.05;
        const radius = 10 + p.t * 60;
        const alpha = Math.max(0, 1 - p.t);
        if (alpha === 0) { pulses.splice(i, 1); continue; }
        ctx.beginPath(); ctx.arc(p.x, p.y, radius, 0, Math.PI * 2);
        ctx.strokeStyle = p.color; ctx.globalAlpha = alpha; ctx.lineWidth = 1; ctx.stroke(); ctx.globalAlpha = 1;
      }
      // labels
      ctx.fillStyle = '#6b7280'; ctx.font = '9px JetBrains Mono';
      const labels = ['INPUT', 'LSTM-1', 'LSTM-2', 'KICK?'];
      positions.forEach((layer, li) => ctx.fillText(labels[li] ?? '', layer[0].x - 22, 14));
      ctx.fillText('LSTM kick-detection model · 18 neurons', 8, cssH - 6);
      t += 0.06; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);

  // ─── Simulation API call when sliders move ───────────────────────────
  useEffect(() => {
    if (!selected) { setSimResult(null); return; }
    let cancelled = false;
    const timer = setTimeout(async () => {
      try {
        const res: any = await API.oilgasProblemsSimulate({
          problem_id: selected.id,
          fix_velocity: sliders.fix_velocity,
          cost_tolerance: sliders.cost_tolerance,
          operational_impact: sliders.operational_impact,
        });
        if (!cancelled) setSimResult(res?.result || null);
      } catch (e) { if (!cancelled) setSimResult(null); }
    }, 220);
    return () => { cancelled = true; clearTimeout(timer); };
  }, [selected?.id, sliders.fix_velocity, sliders.cost_tolerance, sliders.operational_impact]);

  const handleAction = async (action: 'investigate' | 'resolve' | 'escalate') => {
    if (!selected) return;
    try {
      await API.oilgasProblemsAction({ problem_id: selected.id, action, notes: 'From dashboard' });
      logAction(`${action.toUpperCase()} → ${selected.id} acknowledged (${selected.name})`, STATUS_TINT[selected.status] || 'text-neon-blue');
    } catch (e) {
      logAction(`Action ${action} on ${selected.id} failed`, 'text-red-400');
    }
  };

  // ─── Radar data from simResult.predicted ─────────────────────────────
  const radarData = simResult?.predicted
    ? [
        { axis: 'RUL Δ', value: simResult.predicted.rul_gain_pct },
        { axis: 'Cost Δ', value: Math.max(0, 100 - simResult.predicted.cost_usd / 1000) },
        { axis: 'Risk ↓', value: simResult.predicted.risk_drop_pct },
        { axis: 'Recovery', value: Math.min(100, (simResult.predicted.production_recovery_bopd / 4500) * 100) },
        { axis: 'Success', value: simResult.predicted.success_probability * 100 },
        { axis: 'Downtime', value: Math.max(0, 100 - simResult.predicted.downtime_hr * 5) },
      ]
    : [];

  // ══════════════════════════════════════════════════════════════════════
  return (
    <div className="space-y-4 pr-2">
      {/* ─── HEADER ─── */}
      <motion.div initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-3">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-cyber-500/10 rounded-lg border border-cyber-500/30">
            <Brain className="w-6 h-6 text-cyber-400" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">AI Problem Solver · Issue Diagnostician</h1>
            <p className="text-xs font-mono text-gray-500">Oil & Gas · 150+ problems · 10 categories · counterfactual AI</p>
          </div>
        </div>
        <div className="flex gap-2">
          <StatusBadge status={(stats?.result?.status_counts?.escalated ?? 0) > 0 ? 'warning' : 'active'} />
          <span className="text-[10px] font-mono text-gray-500 px-2 py-1 rounded border border-dark-500">
            sync {lastUpdate ? lastUpdate.toLocaleTimeString() : '—'}
          </span>
        </div>
      </motion.div>

      {/* ─── STAT CARDS ROW ─── */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        {[
          { label: 'Total',     v: stats?.result?.total_problems ?? 0, color: 'text-white',       icon: <Layers className="w-4 h-4 text-cyber-400" /> },
          { label: 'Escalated', v: stats?.result?.status_counts?.escalated ?? 0, color: 'text-red-400',   icon: <AlertTriangle className="w-4 h-4 text-red-400" /> },
          { label: 'Open',      v: stats?.result?.status_counts?.open ?? 0,      color: 'text-neon-pink',  icon: <AlertTriangle className="w-4 h-4 text-neon-pink" /> },
          { label: 'Investigating', v: stats?.result?.status_counts?.investigating ?? 0, color: 'text-amber', icon: <Eye className="w-4 h-4 text-amber" /> },
          { label: 'Monitoring', v: stats?.result?.status_counts?.monitoring ?? 0, color: 'text-neon-blue',  icon: <Activity className="w-4 h-4 text-neon-blue" /> },
          { label: 'Resolved', v: stats?.result?.status_counts?.resolved ?? 0,  color: 'text-neon-green', icon: <CheckCircle2 className="w-4 h-4 text-neon-green" /> },
        ].map((s) => (
          <div key={s.label} className="glass-panel p-3 hover:-translate-y-1 transition-transform">
            <div className="flex items-center justify-between mb-1">
              <span className="text-[10px] font-mono text-gray-500 uppercase">{s.label}</span>
              {s.icon}
            </div>
            <div className={`text-2xl font-bold font-mono ${s.color}`}>{s.v}</div>
          </div>
        ))}
      </div>

      {/* ─── TOP PANEL · 3D Twin + Heatmap + Neural Net + Action Queue ─── */}
      <div className="grid grid-cols-1 lg:grid-cols-[1fr_1fr_1fr_1fr] gap-4">
        {/* 3D Twin Faults */}
        <div className="glass-panel p-3">
          <h3 className="text-xs font-semibold text-white flex items-center gap-2 mb-2">
            <Zap className="w-3 h-3 text-neon-orange" /> 3D Twin Faults
          </h3>
          <canvas ref={twinFaults3DRef} className="w-full h-[180px] rounded bg-dark-900" />
        </div>
        {/* 2D Heatmap */}
        <div className="glass-panel p-3">
          <h3 className="text-xs font-semibold text-white flex items-center gap-2 mb-2">
            <Activity className="w-3 h-3 text-neon-purple" /> Status Heatmap (15×10)
          </h3>
          <canvas ref={heatmap2DRef} className="w-full h-[180px] rounded bg-dark-900" />
        </div>
        {/* LSTM Neural Net */}
        <div className="glass-panel p-3">
          <h3 className="text-xs font-semibold text-white flex items-center gap-2 mb-2">
            <Cpu className="w-3 h-3 text-neon-purple" /> LSTM Kick-Detector
          </h3>
          <canvas ref={neuralNetRef} className="w-full h-[180px] rounded bg-dark-900" />
        </div>
        {/* Action Queue */}
        <div className="glass-panel p-3 max-h-[260px] overflow-y-auto">
          <h3 className="text-xs font-semibold text-white flex items-center gap-2 mb-2">
            <BellRing className="w-3 h-3 text-neon-green animate-pulse" /> Action Queue
          </h3>
          <div className="space-y-1 text-[10px] font-mono">
            {actionQueue.map((e, i) => (
              <div key={i} className="flex gap-1.5">
                <span className="text-gray-500 shrink-0">{e.ts}</span>
                <span className={e.tint}>{e.msg}</span>
              </div>
            ))}
          </div>
          <button onClick={() => logAction('Manual acknowledgement: walked issues 1–15', 'text-neon-purple')} className="w-full mt-2 px-2 py-1.5 rounded-lg bg-cyber-500/15 hover:bg-cyber-500/25 border border-cyber-500/30 text-[10px] font-mono text-cyber-400">
            + Bulk Acknowledge (top 15)
          </button>
        </div>
      </div>

      {/* ─── TABS ─── */}
      <div className="glass-panel p-2 flex gap-1 flex-wrap items-center">
        {Object.entries(CAT_META).map(([k, m]) => (
          <button key={k}
            onClick={() => { setActiveCat(k); logAction(`Switched category → ${k}`, 'text-cyber-400'); }}
            className={`flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-medium transition-all ${
              activeCat === k ? `bg-dark-700 ${m.color} shadow-glow-sm` : 'text-gray-500 hover:text-white hover:bg-dark-700/50'
            }`}>
            {m.icon}{k === 'ALL' ? 'All Categories' : k}
          </button>
        ))}
      </div>

      {/* ─── FILTER BAR ─── */}
      <div className="glass-panel p-3 flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2 flex-1 min-w-[180px]">
          <Search className="w-4 h-4 text-gray-500" />
          <input value={search} onChange={(e) => setSearch(e.target.value)}
            placeholder="Search problem ID, location, action…"
            className="flex-1 bg-dark-700 border border-dark-500 rounded px-3 py-1.5 text-sm text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none" />
        </div>
        <div className="flex gap-1">
          {[
            { key: null, label: 'All' },
            { key: 'escalated', label: '🔴 Escalated' },
            { key: 'open', label: '🟠 Open' },
            { key: 'investigating', label: '🟡 Investigating' },
            { key: 'monitoring', label: '🔵 Monitoring' },
            { key: 'resolved', label: '🟢 Resolved' },
          ].map((s) => (
            <button key={s.label} onClick={() => setActiveStatus(s.key)}
              className={`px-2 py-1 rounded text-[10px] font-mono ${activeStatus === s.key ? 'bg-cyber-500/20 text-cyber-400 ring-1 ring-cyber-500/40' : 'bg-dark-700/40 text-gray-400 hover:bg-dark-700'}`}>
              {s.label}
            </button>
          ))}
        </div>
        <div className="text-[10px] font-mono text-gray-500">{filtered.length} of {problems.length} · avg sev {stats?.result?.avg_severity?.toFixed?.(2) ?? '—'} · avg AI conf {stats?.result?.avg_ai_confidence?.toFixed?.(2) ?? '—'}</div>
      </div>

      {/* ─── PROBLEM GRID + DETAIL DRAWER ─── */}
      <div className={`grid gap-4 ${selected ? 'grid-cols-1 lg:grid-cols-[1fr_440px]' : 'grid-cols-1'}`}>
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
          {filtered.map((p) => (
            <ProblemCard key={p.id} p={p}
              onSelect={() => { setSelected(p); setSliders({ fix_velocity: p.fix_velocity, cost_tolerance: p.cost_tolerance, operational_impact: p.operational_impact }); logAction(`Opened diagnosis of ${p.id}`, STATUS_TINT[p.status]); }} />
          ))}
          {filtered.length === 0 && (
            <div className="col-span-full glass-panel p-10 text-center text-gray-500">
              No problems match current filter.
            </div>
          )}
        </div>

        <AnimatePresence>
          {selected && (
            <motion.div initial={{ x: 40, opacity: 0 }} animate={{ x: 0, opacity: 1 }} exit={{ x: 40, opacity: 0 }}
              className="glass-panel p-4 sticky top-4 self-start max-h-[88vh] overflow-y-auto space-y-3">
              <div className="flex items-start justify-between mb-2">
                <div>
                  <div className="text-[10px] font-mono text-gray-500">{selected.category_name} · {selected.id}</div>
                  <h3 className="text-base font-bold text-white mt-1">{selected.name}</h3>
                  <div className="text-[10px] font-mono text-gray-400">{selected.location}</div>
                </div>
                <button onClick={() => setSelected(null)} className="p-1 hover:bg-dark-700 rounded"><X className="w-4 h-4" /></button>
              </div>

              <div className="grid grid-cols-3 gap-2">
                <Stat label="Severity" value={(selected.severity * 100).toFixed(0) + '%'} color={STATUS_COLOR[selected.status]} />
                <Stat label="AI Confidence" value={(selected.ai_confidence * 100).toFixed(0) + '%'} color="#00d4ff" />
                <Stat label="$ at Stake" value={'$' + (selected.estimated_usd_at_stake / 1000).toFixed(0) + 'k'} color="#ffcc00" />
              </div>

              {/* Causal Graph Canvas */}
              <div className="bg-dark-900 rounded border border-dark-600">
                <div className="px-2 pt-2 text-[10px] font-mono text-gray-500 uppercase flex items-center gap-1">
                  <GitBranch className="w-3 h-3" /> Causal Network
                </div>
                <canvas ref={causalGraphRef} className="w-full h-[180px]" />
              </div>

              {/* Counterfactual sliders */}
              <div className="bg-dark-900 rounded border border-dark-600 p-3">
                <div className="text-[10px] font-mono text-gray-500 uppercase flex items-center gap-1 mb-2">
                  <Sliders className="w-3 h-3" /> Counterfactual Simulation
                </div>
                {[
                  { k: 'fix_velocity',      label: 'Fix Velocity',      min: 0, max: 1, suffix: '' },
                  { k: 'cost_tolerance',    label: 'Cost Tolerance',    min: 0, max: 1, suffix: '' },
                  { k: 'operational_impact',label: 'Op Impact',         min: 0, max: 1, suffix: '' },
                ].map((s: any) => (
                  <div key={s.k} className="mb-2">
                    <div className="flex justify-between text-[10px] font-mono">
                      <span className="text-gray-500">{s.label}</span>
                      <span className="text-white">{(Number(sliders[s.k as keyof typeof sliders]) * 100).toFixed(0)}%</span>
                    </div>
                    <input type="range" min={s.min} max={s.max} step={0.05}
                      value={sliders[s.k as keyof typeof sliders]}
                      onChange={(e) => setSliders({ ...sliders, [s.k]: Number(e.target.value) })}
                      className="w-full accent-cyan-500" />
                  </div>
                ))}
              </div>

              {/* Predicted outputs */}
              {simResult?.predicted && (
                <div className="grid grid-cols-3 gap-2 text-[11px] font-mono">
                  <Stat label="RUL Gain"  value={simResult.predicted.rul_gain_pct + '%'} color="#00ff88" />
                  <Stat label="Cost"     value={'$' + (simResult.predicted.cost_usd/1000).toFixed(1) + 'k'} color="#ffcc00" />
                  <Stat label="Downtime" value={simResult.predicted.downtime_hr + ' hr'} color="#ff8800" />
                  <Stat label="Risk ↓"   value={simResult.predicted.risk_drop_pct + '%'} color="#00d4ff" />
                  <Stat label="Recover"  value={simResult.predicted.production_recovery_bopd + ' bopd'} color="#00ff88" />
                  <Stat label="Success"  value={(simResult.predicted.success_probability*100).toFixed(0) + '%'} color="#a855f7" />
                </div>
              )}

              {/* Recommended action */}
              <div className="bg-dark-700/40 rounded p-3 text-[11px] font-mono text-white">
                <div className="text-[10px] text-gray-500 mb-1">RECOMMENDED ACTION</div>
                {selected.recommended_action}
              </div>

              {/* Scenarios */}
              {simResult?.scenarios && (
                <div>
                  <div className="text-[10px] font-mono text-gray-500 uppercase mb-1">Pre-computed Scenarios</div>
                  <div className="space-y-1">
                    {simResult.scenarios.map((sc: any, i: number) => (
                      <div key={i} className="flex items-center gap-2 p-1.5 rounded bg-dark-700/40 text-[10px] font-mono">
                        <span className="flex-1 text-white">{sc.name}</span>
                        <span className="text-gray-500">v {Math.round(sc.v*100)}% · c {Math.round(sc.c*100)}% · o {Math.round(sc.o*100)}%</span>
                        <span className={`font-bold ${sc.score > 0.8 ? 'text-neon-green' : sc.score > 0.6 ? 'text-cyber-400' : 'text-amber'}`}>{sc.score.toFixed(2)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Action buttons */}
              <div className="grid grid-cols-3 gap-2">
                <button onClick={() => handleAction('investigate')}
                  className="px-3 py-2 rounded bg-amber/15 hover:bg-amber/25 border border-amber/30 text-amber text-xs font-mono">🔍 Investigate</button>
                <button onClick={() => handleAction('resolve')}
                  className="px-3 py-2 rounded bg-neon-green/15 hover:bg-neon-green/25 border border-neon-green/30 text-neon-green text-xs font-mono">✓ Resolve</button>
                <button onClick={() => handleAction('escalate')}
                  className="px-3 py-2 rounded bg-red-500/15 hover:bg-red-500/25 border border-red-500/30 text-red-400 text-xs font-mono">⚠ Escalate</button>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}

// ─── Sub-components ───────────────────────────────────────────────────────
const Stat = ({ label, value, color }: { label: string; value: string; color: string }) => (
  <div className="bg-dark-700/40 rounded p-2 text-center">
    <div className="text-[10px] font-mono text-gray-500 uppercase">{label}</div>
    <div className="text-sm font-bold font-mono" style={{ color }}>{value}</div>
  </div>
);

const ProblemCard = ({ p, onSelect }: { p: any; onSelect: () => void }) => {
  const sevPct = Math.round(p.severity * 100);
  const sevArcColor = STATUS_COLOR[p.status] || '#ff8800';
  return (
    <motion.div whileHover={{ y: -2 }} onClick={onSelect}
      className="glass-panel p-4 cursor-pointer hover:border-cyber-500/40 transition-colors relative overflow-hidden">
      <div className="flex items-start justify-between mb-2">
        <div>
          <div className="text-[10px] font-mono text-gray-500">{p.id} · {p.category_name}</div>
          <h4 className="text-sm font-semibold text-white mt-1 leading-tight">{p.name}</h4>
        </div>
        <div className="relative w-10 h-10 flex items-center justify-center">
          <svg viewBox="0 0 36 36" className="w-10 h-10 -rotate-90 absolute inset-0">
            <circle cx="18" cy="18" r="15" fill="none" stroke="#1a2440" strokeWidth="3" />
            <circle cx="18" cy="18" r="15" fill="none" stroke={sevArcColor} strokeWidth="3"
              strokeDasharray={`${(p.severity * 94).toFixed(1)} 94`} strokeLinecap="round" />
          </svg>
          <span className="text-[10px] font-mono font-bold" style={{ color: sevArcColor }}>{sevPct}</span>
        </div>
      </div>
      <p className="text-[10px] font-mono text-gray-400 mb-2 line-clamp-2">{p.location}</p>
      <p className="text-[10px] font-mono text-white/80 mb-3 line-clamp-2">{p.recommended_action}</p>
      <div className="flex items-center justify-between">
        <StatusBadge status={p.status === 'open' ? 'warning' : p.status === 'resolved' ? 'active' : p.status === 'escalated' ? 'error' : 'idle'} size="sm" />
        <span className="text-[10px] font-mono text-gray-500">AI conf {(p.ai_confidence * 100).toFixed(0)}%</span>
      </div>
      <div className={`absolute inset-x-0 bottom-0 h-1 ${p.status === 'escalated' ? 'bg-red-400 animate-pulse' : 'opacity-30'}`}
        style={{ background: p.status === 'escalated' ? undefined : sevArcColor }} />
    </motion.div>
  );
};

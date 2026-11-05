import { useEffect, useRef, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Activity, AlertTriangle, CheckCircle2, Search, X,
  Sliders, GitBranch, Brain, Zap, Eye, Sparkles, Network,
  Cpu, Compass, Layers, Gauge, BellRing, Hammer, Wrench, Shield,
  Mountain, Truck, Pickaxe, Drill, Wind,
} from 'lucide-react';
import {
  ResponsiveContainer, RadarChart, PolarGrid, PolarAngleAxis, Radar,
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
} from 'recharts';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';
import StatusBadge from '../components/StatusBadge';

// ─── Mining & Metals · 10-category meta ────────────────────────────────────
const CAT_META: Record<string, { icon: JSX.Element; color: string; fullName: string }> = {
  ALL:   { icon: <Activity className="w-4 h-4" />,           color: 'text-cyber-400',  fullName: 'All Categories' },
  EXT:   { icon: <Mountain className="w-4 h-4" />,           color: 'text-neon-yellow',fullName: 'Extraction' },
  DRL:   { icon: <Drill className="w-4 h-4" />,              color: 'text-neon-green', fullName: 'Drilling & Blasting' },
  VEN:   { icon: <Wind className="w-4 h-4" />,               color: 'text-neon-orange',fullName: 'Ventilation' },
  HAU:   { icon: <Truck className="w-4 h-4" />,              color: 'text-neon-blue',  fullName: 'Haulage & Fleet' },
  MNT:   { icon: <Wrench className="w-4 h-4" />,             color: 'text-neon-purple',fullName: 'Maintenance' },
  PRC:   { icon: <Pickaxe className="w-4 h-4" />,            color: 'text-neon-pink',  fullName: 'Processing Plant' },
  GEO:   { icon: <Layers className="w-4 h-4" />,             color: 'text-cyber-400',  fullName: 'Geotechnical' },
  ESG:   { icon: <Shield className="w-4 h-4" />,             color: 'text-neon-green', fullName: 'ESG & Compliance' },
  EQP:   { icon: <Cpu className="w-4 h-4" />,                color: 'text-neon-orange',fullName: 'Equipment Health' },
  TAI:   { icon: <Sparkles className="w-4 h-4" />,           color: 'text-neon-purple',fullName: 'Tailings' },
};
const STATUS_COLOR: Record<string, string> = {
  escalated:     '#ff006e', open:       '#ff4d6d',
  investigating: '#ffcc00', monitoring: '#00d4ff',
  resolved:      '#00ff88',
};
const STATUS_TINT: Record<string, string> = {
  escalated: 'text-red-400', open: 'text-neon-pink',
  investigating: 'text-amber', monitoring: 'text-neon-blue',
  resolved: 'text-neon-green',
};

export default function MiningProblemSolver() {
  const [activeCat, setActiveCat] = useState<string>('ALL');
  const [activeStatus, setActiveStatus] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [selected, setSelected] = useState<any | null>(null);
  const [sliders, setSliders] = useState({ fix_velocity: 0.55, cost_tolerance: 0.5, operational_impact: 0.55 });
  const [simResult, setSimResult] = useState<any | null>(null);
  const [actionQueue, setActionQueue] = useState<{ ts: string; msg: string; tint: string }[]>([
    { ts: '—', msg: 'URB MiningSolver.AI online · 50+ Mining problems armed', tint: 'text-neon-green' },
    { ts: '—', msg: 'Connected to fleet sensors · trucks + shovels + conveyors', tint: 'text-cyber-400' },
  ]);

  const { data: stats } = usePolling(() => API.miningProblemsStats() as Promise<any>, 2200);
  const { data: list, lastUpdate } = usePolling(
    () => API.miningProblemsList({ category: activeCat === 'ALL' ? undefined : activeCat, status: activeStatus ?? undefined, page: 1, limit: 60 }) as Promise<any>,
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

  // ─── Canvas refs ───────────────────────────────────────────────────
  const pit3DRef            = useRef<HTMLCanvasElement>(null);
  const fleetMapRef         = useRef<HTMLCanvasElement>(null);
  const gradeDistributionRef= useRef<HTMLCanvasElement>(null);
  const processingFlowRef   = useRef<HTMLCanvasElement>(null);

  // ─── 3D Pit (Mine topography with problem hotspots) ────────────────
  useEffect(() => {
    const c = pit3DRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    const cssW = c.clientWidth || 320, cssH = c.clientHeight || 180;
    c.width = cssW * dpr; c.height = cssH * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    let raf = 0, t = 0;
    const project = (x: number, y: number, z: number, ang: number) => {
      const cx = Math.cos(ang), sn = Math.sin(ang);
      const X = x * cx - z * sn; const Z = x * sn + z * cx;
      return { sx: cssW / 2 + X * 0.6 - Z * 0.35, sy: cssH * 0.65 + y * 0.4 - Z * 0.25 };
    };
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, cssW, cssH);
      const ang = (t * 0.12) % (Math.PI * 2);
      // Pit terraces (descending step boxes)
      const terraces = [
        { y: 80, w: 200, d: 200, color: 'rgba(132,204,22,0.6)' },  // top soil
        { y: 60, w: 160, d: 160, color: 'rgba(217,119,6,0.6)' },
        { y: 35, w: 120, d: 120, color: 'rgba(180,83,9,0.45)' },
        { y: 10, w: 75,  d: 75,  color: 'rgba(120,53,15,0.55)' },
        { y: -20,w: 35,  d: 35,  color: 'rgba(66,32,6,0.75)' },
      ];
      terraces.forEach((ter, i) => {
        const cx = 0, cz = 0;
        const corners = [
          [cx - ter.w / 2, ter.y, cz - ter.d / 2],
          [cx + ter.w / 2, ter.y, cz - ter.d / 2],
          [cx + ter.w / 2, ter.y, cz + ter.d / 2],
          [cx - ter.w / 2, ter.y, cz + ter.d / 2],
        ];
        // Top face
        ctx.beginPath();
        corners.forEach((c2, j) => {
          const P = project(...(c2 as [number, number, number]), ang);
          if (j === 0) ctx.moveTo(P.sx, P.sy); else ctx.lineTo(P.sx, P.sy);
        });
        ctx.closePath(); ctx.fillStyle = ter.color; ctx.fill();
        ctx.strokeStyle = 'rgba(255,255,255,0.10)'; ctx.lineWidth = 1; ctx.stroke();
      });

      // Haul trucks
      const trucks = [
        { x: -55, y: 75, z: -25, color: '#fbbf24' },
        { x: 35,  y: 50, z: 40,  color: '#22d3ee' },
        { x: 25,  y: 25, z: -50, color: '#84cc16' },
        { x: -10, y: 5,  z: 12,  color: '#f97316' },
      ];
      trucks.forEach((tr, i) => {
        const p = project(tr.x, tr.y, tr.z, ang);
        const r = 6 + Math.sin(t * 3 + i) * 1.5;
        ctx.beginPath(); ctx.arc(p.sx, p.sy, r, 0, Math.PI * 2);
        ctx.fillStyle = tr.color; ctx.shadowColor = tr.color; ctx.shadowBlur = 8;
        ctx.fill(); ctx.shadowBlur = 0;
      });

      ctx.fillStyle = '#9ca3af'; ctx.font = '9px JetBrains Mono';
      ctx.fillText('OPEN-PIT 3D ▸ 5 terraces · 4 haul trucks · realtime', 8, cssH - 6);
      t += 0.04; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);

  // ─── Fleet Map (grid of equipment with status heatmap) ─────────────
  useEffect(() => {
    const c = fleetMapRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    const cssW = c.clientWidth || 320, cssH = c.clientHeight || 180;
    c.width = cssW * dpr; c.height = cssH * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    let raf = 0, t = 0;
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, cssW, cssH);
      const cols = 12, rows = 8;
      const cw = (cssW - 24) / cols, ch = (cssH - 24) / rows;
      for (let r = 0; r < rows; r++) for (let col = 0; col < cols; col++) {
        const idx = r * cols + col;
        const eq = problems[idx];
        const sev = eq?.severity ?? 0.04 + (idx % 7) * 0.014;
        const status = eq?.status ?? 'monitoring';
        const c2 = STATUS_COLOR[status] || '#ff8800';
        const pulsing = status === 'escalated' || (status === 'open' && sev > 0.85);
        const glow = pulsing ? 6 + Math.sin(t * 4 + idx) * 3 : 0;
        ctx.fillStyle = c2; ctx.globalAlpha = 0.20 + sev * 0.65; ctx.shadowBlur = glow;
        ctx.fillRect(12 + col * cw + 1, 12 + r * ch + 1, cw - 2, ch - 2);
        ctx.shadowBlur = 0; ctx.globalAlpha = 1;
      }
      ctx.fillStyle = '#9ca3af'; ctx.font = '9px JetBrains Mono';
      ctx.fillText('FLEET GRID · 96 truck positions · live status', 8, cssH - 6);
      t += 0.05; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [problems]);

  // ─── Ore Grade Distribution (animated histogram bars) ─────────────
  useEffect(() => {
    const c = gradeDistributionRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    const cssW = c.clientWidth || 320, cssH = c.clientHeight || 180;
    c.width = cssW * dpr; c.height = cssH * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    let raf = 0, t = 0;
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, cssW, cssH);
      const bins = 24;
      const bw = cssW / bins;
      const heights = Array.from({ length: bins }, (_, i) => {
        const peak = Math.exp(-Math.pow((i - 12) / 6, 2));
        const noise = 0.15 * Math.sin(t * 1.7 + i * 0.45);
        return Math.min(1, peak + noise) * cssH * 0.65;
      });
      ctx.font = '9px JetBrains Mono';
      heights.forEach((h, i) => {
        const x = i * bw + 2;
        const grad = ctx.createLinearGradient(0, cssH - 8 - h, 0, cssH - 8);
        if (h > cssH * 0.4) { grad.addColorStop(0, '#fbbf24'); grad.addColorStop(1, '#f59e0b'); }
        else if (h > cssH * 0.2) { grad.addColorStop(0, '#84cc16'); grad.addColorStop(1, '#65a30d'); }
        else                       { grad.addColorStop(0, '#a8a29e'); grad.addColorStop(1, '#57534e'); }
        ctx.fillStyle = grad;
        ctx.fillRect(x, cssH - 8 - h, bw - 4, h);
      });
      // ore cutoff line
      ctx.strokeStyle = '#ff006e'; ctx.lineWidth = 1.5; ctx.setLineDash([4, 3]);
      const cutoffY = cssH - 8 - cssH * 0.25;
      ctx.beginPath(); ctx.moveTo(0, cutoffY); ctx.lineTo(cssW, cutoffY); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = '#ff006e'; ctx.font = '9px JetBrains Mono';
      ctx.fillText('CUTOFF GRADE 0.42%', cssW - 120, cutoffY - 4);

      ctx.fillStyle = '#9ca3af';
      ctx.fillText('ORE GRADE · 24 bins · cutoff overlay', 8, 14);
      t += 0.02; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);

  // ─── Processing Flow (crusher → SAG → flotation → stockpile) ──────
  useEffect(() => {
    const c = processingFlowRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    const cssW = c.clientWidth || 320, cssH = c.clientHeight || 180;
    c.width = cssW * dpr; c.height = cssH * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    let raf = 0, t = 0;
    const stages = [
      { x: 60,  label: 'Crush',     color: '#fbbf24' },
      { x: 130, label: 'SAG Mill',  color: '#84cc16' },
      { x: 200, label: 'Flotation', color: '#22d3ee' },
      { x: 270, label: 'Stockpile', color: '#a855f7' },
    ];
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, cssW, cssH);
      ctx.font = '9px JetBrains Mono';
      // Conveyor pipes between stages (animated particle flow)
      stages.slice(0, -1).forEach((s, i) => {
        const nxt = stages[i + 1];
        ctx.beginPath();
        ctx.moveTo(s.x, cssH * 0.5); ctx.lineTo(nxt.x, cssH * 0.5);
        ctx.strokeStyle = 'rgba(34, 211, 238, 0.25)'; ctx.lineWidth = 4; ctx.stroke();
        // particles flowing
        for (let p = 0; p < 4; p++) {
          const phase = (t * 0.6 + p / 4 + i * 0.2) % 1;
          const x = s.x + (nxt.x - s.x) * phase;
          ctx.beginPath(); ctx.arc(x, cssH * 0.5, 2.5, 0, Math.PI * 2);
          ctx.fillStyle = '#22d3ee'; ctx.shadowColor = '#22d3ee'; ctx.shadowBlur = 4; ctx.fill(); ctx.shadowBlur = 0;
        }
      });
      // Stage nodes
      stages.forEach((s) => {
        const phase = Math.sin(t * 1.5 + s.x);
        ctx.beginPath(); ctx.arc(s.x, cssH * 0.5, 14, 0, Math.PI * 2);
        ctx.fillStyle = s.color; ctx.shadowColor = s.color; ctx.shadowBlur = 10 + phase * 4; ctx.fill(); ctx.shadowBlur = 0;
        ctx.fillStyle = '#020411'; ctx.font = 'bold 9px JetBrains Mono'; ctx.textAlign = 'center';
        ctx.fillText(s.label.substring(0, 3).toUpperCase(), s.x, cssH * 0.5 + 3);
        ctx.textAlign = 'left';
        ctx.fillStyle = '#9ca3af'; ctx.font = '8px JetBrains Mono';
        ctx.fillText(s.label, s.x - 18, cssH * 0.5 + 28);
      });
      ctx.fillStyle = '#9ca3af'; ctx.font = '9px JetBrains Mono';
      ctx.fillText('PROCESSING FLOW · 4 stages · live particles', 8, 14);
      t += 0.03; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);

  // ─── Counterfactual simulation fetch ───────────────────────────────
  useEffect(() => {
    if (!selected) { setSimResult(null); return; }
    let cancelled = false;
    const timer = setTimeout(async () => {
      try {
        const res: any = await API.miningProblemsSimulate({
          problem_id: selected.id,
          fix_velocity: sliders.fix_velocity,
          cost_tolerance: sliders.cost_tolerance,
          operational_impact: sliders.operational_impact,
        });
        if (!cancelled) setSimResult(res?.result || null);
      } catch { if (!cancelled) setSimResult(null); }
    }, 220);
    return () => { cancelled = true; clearTimeout(timer); };
  }, [selected?.id, sliders.fix_velocity, sliders.cost_tolerance, sliders.operational_impact]);

  const handleAction = async (action: 'investigate' | 'resolve' | 'escalate') => {
    if (!selected) return;
    try {
      await API.miningProblemsAction({ problem_id: selected.id, action, notes: 'From mining dashboard' });
      logAction(`${action.toUpperCase()} → ${selected.id} acknowledged (${selected.name})`, STATUS_TINT[selected.status] || 'text-neon-blue');
    } catch {
      logAction(`Action ${action} on ${selected.id} failed`, 'text-red-400');
    }
  };

  const statusBuckets = ['escalated', 'open', 'investigating', 'monitoring', 'resolved'];
  const statusBarData = statusBuckets.map((s) => ({
    name: s.charAt(0).toUpperCase() + s.slice(1),
    count: stats?.result?.status_counts?.[s] ?? 0,
    fill: STATUS_COLOR[s],
  }));

  return (
    <div className="space-y-4 pr-2">
      {/* ─── HEADER ─── */}
      <motion.div initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-3">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-orange/10 rounded-lg border border-neon-orange/30">
            <Mountain className="w-6 h-6 text-neon-orange" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Mining Problem Solver · Mine Foreman AI</h1>
            <p className="text-xs font-mono text-gray-500">Mining & Metals · 50+ problems · 10 categories · counterfactual AI</p>
          </div>
        </div>
        <div className="flex gap-2 items-center">
          <StatusBadge status={(stats?.result?.status_counts?.escalated ?? 0) > 0 ? 'warning' : 'active'} />
          <span className="text-[10px] font-mono text-gray-500 px-2 py-1 rounded border border-dark-500">
            sync {lastUpdate ? lastUpdate.toLocaleTimeString() : '—'}
          </span>
          <span className="inline-flex items-center gap-1 px-2 py-1 rounded-full bg-cyber-500/10 border border-cyber-500/40 text-cyber-400 text-[10px] font-mono">
            <span className="w-1.5 h-1.5 rounded-full bg-cyber-400 animate-pulse" />
            EDGE LIVE
          </span>
        </div>
      </motion.div>

      {/* ─── STAT CARDS ─── */}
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

      {/* ─── TOP CANVAS ROW · 3D Pit / Fleet / Grade / Process Flow ─── */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        <div className="glass-panel p-3">
          <h3 className="text-xs font-semibold text-white flex items-center gap-2 mb-2">
            <Zap className="w-3 h-3 text-neon-orange" /> 3D Open-Pit
          </h3>
          <canvas ref={pit3DRef} className="w-full h-[180px] rounded bg-dark-900" />
        </div>
        <div className="glass-panel p-3">
          <h3 className="text-xs font-semibold text-white flex items-center gap-2 mb-2">
            <Activity className="w-3 h-3 text-neon-blue" /> Fleet Heat (12×8)
          </h3>
          <canvas ref={fleetMapRef} className="w-full h-[180px] rounded bg-dark-900" />
        </div>
        <div className="glass-panel p-3">
          <h3 className="text-xs font-semibold text-white flex items-center gap-2 mb-2">
            <Layers className="w-3 h-3 text-neon-yellow" /> Ore Grade Histogram
          </h3>
          <canvas ref={gradeDistributionRef} className="w-full h-[180px] rounded bg-dark-900" />
        </div>
        <div className="glass-panel p-3 max-h-[260px] overflow-y-auto">
          <h3 className="text-xs font-semibold text-white flex items-center gap-2 mb-2">
            <BellRing className="w-3 h-3 text-neon-green animate-pulse" /> Foreman Action Queue
          </h3>
          <div className="space-y-1 text-[10px] font-mono">
            {actionQueue.map((e, i) => (
              <div key={i} className="flex gap-1.5">
                <span className="text-gray-500 shrink-0">{e.ts}</span>
                <span className={e.tint}>{e.msg}</span>
              </div>
            ))}
          </div>
          <button
            onClick={() => logAction('Bulk-acknowledged 8 haul-truck alerts · EV-04 returned to ops', 'text-neon-purple')}
            className="w-full mt-2 px-2 py-1.5 rounded-lg bg-cyber-500/15 hover:bg-cyber-500/25 border border-cyber-500/30 text-[10px] font-mono text-cyber-400"
          >
            + Bulk Acknowledge (top 8)
          </button>
        </div>
      </div>

      {/* ─── Status bar chart ─── */}
      <div className="glass-panel p-4">
        <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2">
          <Gauge className="w-4 h-4 text-cyber-400" /> Mining Status Distribution
        </h3>
        <ResponsiveContainer width="100%" height={120}>
          <BarChart data={statusBarData}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
            <XAxis dataKey="name" tick={{ fontSize: 10, fill: '#9ca3af' }} />
            <YAxis tick={{ fontSize: 10, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 12 }} />
            <Bar dataKey="count" radius={[4, 4, 0, 0]}>
              {statusBarData.map((b, i) => <Bar key={i} dataKey="count" fill={b.fill} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* ─── TABS ─── */}
      <div className="glass-panel p-2 flex gap-1 flex-wrap items-center">
        {Object.entries(CAT_META).map(([k, m]) => (
          <button key={k}
            onClick={() => { setActiveCat(k); logAction(`Switched category → ${m.fullName}`, 'text-cyber-400'); }}
            className={`flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-medium transition-all ${
              activeCat === k ? `bg-dark-700 ${m.color} shadow-glow-sm` : 'text-gray-500 hover:text-white hover:bg-dark-700/50'
            }`}>
            {m.icon}{k === 'ALL' ? 'All' : k}
          </button>
        ))}
      </div>

      {/* ─── FILTER ─── */}
      <div className="glass-panel p-3 flex flex-wrap items-center gap-3">
        <div className="flex items-center gap-2 flex-1 min-w-[180px]">
          <Search className="w-4 h-4 text-gray-500" />
          <input value={search} onChange={(e) => setSearch(e.target.value)}
            placeholder="Search problem ID, location, action…"
            className="flex-1 bg-dark-700 border border-dark-500 rounded px-3 py-1.5 text-sm text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none" />
        </div>
        <div className="flex gap-1 flex-wrap">
          {[
            { key: null, label: 'All' },
            { key: 'escalated', label: '🔴 Escalated' },
            { key: 'open', label: '🟠 Open' },
            { key: 'investigating', label: '🟡 Investigating' },
            { key: 'monitoring', label: '🔵 Monitoring' },
            { key: 'resolved', label: '🟢 Resolved' },
          ].map((s) => (
            <button key={s.label} onClick={() => setActiveStatus(s.key)}
              className={`px-2 py-1 rounded text-[10px] font-mono ${
                activeStatus === s.key ? 'bg-cyber-500/20 text-cyber-400 ring-1 ring-cyber-500/40' : 'bg-dark-700/40 text-gray-400 hover:bg-dark-700'
              }`}>
              {s.label}
            </button>
          ))}
        </div>
        <div className="text-[10px] font-mono text-gray-500">
          {filtered.length} of {problems.length} · avg sev {stats?.result?.avg_severity?.toFixed?.(2) ?? '—'} · avg AI conf {stats?.result?.avg_ai_confidence?.toFixed?.(2) ?? '—'}
        </div>
      </div>

      {/* ─── Problem Grid + Drawer ─── */}
      <div className={`grid gap-4 ${selected ? 'grid-cols-1 lg:grid-cols-[1fr_440px]' : 'grid-cols-1'}`}>
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
          {filtered.map((p) => (
            <ProblemCard key={p.id} p={p} onSelect={() => {
              setSelected(p);
              setSliders({ fix_velocity: p.fix_velocity, cost_tolerance: p.cost_tolerance, operational_impact: p.operational_impact });
              logAction(`Opened diagnosis of ${p.id}`, STATUS_TINT[p.status]);
            }} />
          ))}
          {filtered.length === 0 && (
            <div className="col-span-full glass-panel p-10 text-center text-gray-500">No problems match current filter.</div>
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
                <Stat label="AI Conf" value={(selected.ai_confidence * 100).toFixed(0) + '%'} color="#00d4ff" />
                <Stat label="$ at Stake" value={'$' + (selected.estimated_usd_at_stake / 1000).toFixed(0) + 'k'} color="#ffcc00" />
              </div>

              {/* Processing flow preview */}
              <div className="bg-dark-900 rounded border border-dark-600 overflow-hidden">
                <div className="px-2 pt-2 text-[10px] font-mono text-gray-500 uppercase flex items-center gap-1">
                  <Network className="w-3 h-3" /> Plant Flow (this batch)
                </div>
                <canvas ref={processingFlowRef} className="w-full h-[140px]" />
              </div>

              <div className="bg-dark-900 rounded border border-dark-600 p-3">
                <div className="text-[10px] font-mono text-gray-500 uppercase flex items-center gap-1 mb-2">
                  <Sliders className="w-3 h-3" /> Counterfactual Simulation
                </div>
                {[
                  { k: 'fix_velocity', label: 'Fix Velocity' },
                  { k: 'cost_tolerance', label: 'Cost Tolerance' },
                  { k: 'operational_impact', label: 'Op Impact' },
                ].map((s) => (
                  <div key={s.k} className="mb-2">
                    <div className="flex justify-between text-[10px] font-mono">
                      <span className="text-gray-500">{s.label}</span>
                      <span className="text-white">{(Number((sliders as any)[s.k]) * 100).toFixed(0)}%</span>
                    </div>
                    <input type="range" min={0} max={1} step={0.05}
                      value={(sliders as any)[s.k]}
                      onChange={(e) => setSliders({ ...sliders, [s.k]: Number(e.target.value) })}
                      className="w-full accent-cyan-500" />
                  </div>
                ))}
              </div>

              {simResult?.predicted && (
                <div className="grid grid-cols-3 gap-2 text-[11px] font-mono">
                  <Stat label="Prod Gain"  value={simResult.predicted.rul_gain_pct + '%'} color="#00ff88" />
                  <Stat label="Cost"       value={'$' + (simResult.predicted.cost_usd/1000).toFixed(1) + 'k'} color="#ffcc00" />
                  <Stat label="Downtime"   value={simResult.predicted.downtime_hr + ' hr'} color="#ff8800" />
                  <Stat label="Risk ↓"     value={simResult.predicted.risk_drop_pct + '%'} color="#00d4ff" />
                  <Stat label="Recovery"   value={(simResult.predicted.production_recovery_bopd ?? 0).toLocaleString() + ' t'} color="#00ff88" />
                  <Stat label="Success"    value={(simResult.predicted.success_probability * 100).toFixed(0) + '%'} color="#a855f7" />
                </div>
              )}

              <div className="bg-dark-700/40 rounded p-3 text-[11px] font-mono text-white">
                <div className="text-[10px] text-gray-500 mb-1">RECOMMENDED ACTION</div>
                {selected.recommended_action}
              </div>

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

import { useEffect, useRef, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Droplets, Gauge, AlertTriangle, Activity, Wind, Zap, TrendingUp, Hammer,
  Boxes, Shield, Flame, Wrench, Cog, Cpu, Truck, Heart, Eye, Map, Mountain,
  Compass, Radio, Database, ChevronRight, X, Check, RotateCcw, Power,
  Layers, Box, ChevronDown, Layers2, ChevronUp, BellRing, Bell, Search,
} from 'lucide-react';
import {
  ResponsiveContainer, LineChart, Line, BarChart, Bar, AreaChart, Area,
  XAxis, YAxis, CartesianGrid, Tooltip, RadialBarChart, RadialBar,
  PolarAngleAxis, PolarRadiusAxis, PieChart, Pie, Cell, Legend, ScatterChart, Scatter,
  ComposedChart, ReferenceLine, RadarChart, Radar, PolarGrid,
} from 'recharts';
import { API } from '../api/client';
import { usePolling } from '../hooks/usePolling';
import StatusBadge from '../components/StatusBadge';

// ─── DIVISION TAB DEFINITIONS ───────────────────────────────────────────────
const DIVISIONS = [
  { id: 'surface',  label: 'Surface',          icon: <Droplets className="w-4 h-4" />, color: 'text-neon-orange' },
  { id: 'downhole', label: 'Subsurface',       icon: <Mountain className="w-4 h-4" />, color: 'text-neon-blue'   },
  { id: 'drilling', label: 'Drilling Dynamics', icon: <Hammer className="w-4 h-4" />,  color: 'text-neon-purple' },
  { id: 'hse',      label: 'HSE & Safety',      icon: <Shield className="w-4 h-4" />,  color: 'text-red-400'     },
  { id: 'process',  label: 'Process',          icon: <Cog className="w-4 h-4" />,      color: 'text-neon-green'  },
  { id: 'prod',     label: 'Production',       icon: <Flame className="w-4 h-4" />,    color: 'text-neon-pink'   },
  { id: 'logistics',label: 'Logistics & Crew', icon: <Truck className="w-4 h-4" />,    color: 'text-cyber-400'   },
  { id: 'ai',       label: 'AI Control',       icon: <Cpu className="w-4 h-4" />,      color: 'text-neon-purple' },
];

// ─── COLOR HELPERS ──────────────────────────────────────────────────────────
const cyan  = '#00d4ff'; const green = '#00ff88'; const purple = '#a855f7';
const pink  = '#ff006e'; const orange = '#ff8800'; const amber = '#ffcc00';
const DANGER_THRESH = 0.85; const WARN_THRESH = 0.6;

// ─────────────────────────────────────────────────────────────────────────────
export default function OilGasRig() {
  const { data, lastUpdate } = usePolling(() => API.oilgasRig({ rig_id: 'rig-ns-7', op: 'drilling' }) as Promise<any>, 2200);
  const r = data?.result || {};
  const sfc = r.surface || {}; const sub = r.subsurface || {}; const dyn = r.drilling || {};
  const hse = r.hse || {}; const prc = r.process || {}; const prd = r.production || {};
  const log = r.logistics || {}; const ai = r.ai_control || {};

  const [activeTab, setActiveTab] = useState('surface');
  const [actionDrawerOpen, setActionDrawerOpen] = useState(true);
  const [actionLogs, setActionLogs] = useState<{ ts: string; msg: string; tint: string }[]>([
    { ts: new Date().toLocaleTimeString(), msg: 'URB RigOps.AI online · 8 divisions armed', tint: 'text-neon-green' },
    { ts: new Date().toLocaleTimeString(), msg: 'Backend poll 2.2s · live streaming ▸ oilgas/rig-command', tint: 'text-cyber-400' },
  ]);
  const [sandbox, setSandbox] = useState({ wob: 12, rpm: 140, flow: 540, wt: 12.2 });
  const [cameraAngles, setCameraAngles] = useState({ surface: 0, downhole: 0, separator: 0 });
  const [toast, setToast] = useState<{ msg: string; tint: string } | null>(null);

  const logAction = (msg: string, tint = 'text-neon-blue') => {
    const entry = { ts: new Date().toLocaleTimeString(), msg, tint };
    setActionLogs((prev) => [entry, ...prev].slice(0, 30));
    setToast(entry);
    setTimeout(() => setToast(null), 2700);
  };

  // ─── 6 INTERACTIVE CANVASES ──────────────────────────────────────────────
  const rigRef = useRef<HTMLCanvasElement>(null);             // existing
  const surfaceCutawayRef = useRef<HTMLCanvasElement>(null);  // NEW: 3D platform cutaway
  const downholeRef       = useRef<HTMLCanvasElement>(null);  // NEW: wellbore cylindrical
  const separatorRef      = useRef<HTMLCanvasElement>(null);  // NEW: process internal
  const h2sDispRef        = useRef<HTMLCanvasElement>(null);  // NEW: gas dispersion
  const traj3dRef         = useRef<HTMLCanvasElement>(null);  // NEW: directional path
  const crownRef          = useRef<HTMLCanvasElement>(null);  // NEW: crown block + hook

  // ─── EFFECT 1: existing 3D drilling platform ────────────────────────────
  useEffect(() => {
    const c = rigRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    let t = 0; let raf = 0;
    const draw = () => {
      const grad = ctx.createLinearGradient(0, 0, 0, H);
      grad.addColorStop(0, '#0a3d8f'); grad.addColorStop(1, '#0a0e1a');
      ctx.fillStyle = grad; ctx.fillRect(0, 0, W, H);
      const seaY = H * 0.55;
      ctx.strokeStyle = 'rgba(0,212,255,0.4)';
      for (let i = 0; i < 4; i++) {
        ctx.beginPath();
        for (let x = 0; x < W; x += 4) {
          const y = seaY + Math.sin(x * 0.02 + t + i * 0.4) * (3 + i);
          if (x === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.stroke();
      }
      ctx.fillStyle = 'rgba(60,60,80,0.6)';
      ctx.beginPath();
      ctx.moveTo(W * 0.2, seaY); ctx.lineTo(W * 0.8, seaY); ctx.lineTo(W * 0.75, seaY + 20); ctx.lineTo(W * 0.25, seaY + 20);
      ctx.closePath(); ctx.fill();
      ctx.strokeStyle = cyan; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.fillStyle = '#0f54e1';
      const tx = W * 0.5, ty = seaY - 130;
      ctx.beginPath();
      ctx.moveTo(tx - 30, ty); ctx.lineTo(tx + 30, ty); ctx.lineTo(tx + 24, ty + 130); ctx.lineTo(tx - 24, ty + 130);
      ctx.closePath(); ctx.fill();
      ctx.strokeStyle = '#298bff'; ctx.lineWidth = 0.8;
      for (let i = 0; i < 10; i++) {
        const yy = ty + i * 13;
        ctx.beginPath(); ctx.moveTo(tx - 28 + i * 0.4, yy); ctx.lineTo(tx + 28 - i * 0.4, yy); ctx.stroke();
      }
      const dottedDist = (t * 8) % 24;
      for (let y = ty + 130; y < H; y += 6) {
        const phase = ((y - dottedDist) / 24) % 1;
        if (phase < 0.4) { ctx.fillStyle = 'rgba(255,200,100,0.5)'; ctx.fillRect(tx - 1.5, y, 3, 6); }
      }
      const bitGlow = ctx.createRadialGradient(tx, H - 4, 0, tx, H - 4, 30);
      bitGlow.addColorStop(0, 'rgba(255,136,0,0.7)'); bitGlow.addColorStop(1, 'transparent');
      ctx.fillStyle = bitGlow; ctx.fillRect(tx - 30, H - 34, 60, 60);
      for (let i = 0; i < 8; i++) {
        const px = tx + Math.sin(t + i) * 20;
        const py = H - 10 - i * 15 + Math.sin(t * 2 + i) * 10;
        if (py > seaY + 20) continue;
        ctx.strokeStyle = `rgba(0,255,136,${0.4 - i * 0.05})`;
        ctx.lineWidth = 1; ctx.beginPath(); ctx.arc(px, py, 4 + i, 0, Math.PI * 2); ctx.stroke();
      }
      ctx.fillStyle = '#cc8800'; ctx.fillRect(W * 0.05, seaY + 4, 30, 12);
      const gx = W * 0.85, gy = seaY + 8;
      for (let i = 0; i < 5; i++) {
        ctx.fillStyle = `rgba(180,180,180,${0.3 - i * 0.05})`;
        const r = 4 + i * 2;
        ctx.beginPath(); ctx.arc(gx + Math.sin(t + i) * 3, gy - i * 6, r, 0, Math.PI * 2); ctx.fill();
      }
      t += 0.08; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);

  // ─── EFFECT 2: 3D Platform Cutaway (rotate with slider) ────────────────
  useEffect(() => {
    const c = surfaceCutawayRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    let raf = 0;
    const draw = () => {
      ctx.fillStyle = '#0a0e1a'; ctx.fillRect(0, 0, W, H);
      const iso = (x: number, y: number, z: number) => {
        const ang = (cameraAngles.surface * Math.PI) / 180;
        const cx = Math.cos(ang), sn = Math.sin(ang);
        const X = x * cx - z * sn;
        const Z = x * sn + z * cx;
        const sx = W / 2 + X - Z * 0.5;
        const sy = H / 2 + y - Z * 0.5;
        return [sx, sy];
      };
      // sea
      ctx.strokeStyle = 'rgba(0,212,255,0.3)';
      for (let i = -180; i <= 180; i += 20) {
        const [x1, y1] = iso(-180, 50, i);
        const [x2, y2] = iso(180, 50, i);
        ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
      }
      // platform hull
      ctx.fillStyle = '#243050'; ctx.strokeStyle = cyan; ctx.lineWidth = 2;
      ctx.beginPath();
      for (let i = -1; i <= 1; i += 0.05) {
        const [x, y] = iso(i * 90, 60, 60);
        if (i === -1) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      for (let i = 1; i >= -1; i -= 0.05) {
        const [x, y] = iso(i * 90, 10, 60); ctx.lineTo(x, y);
      }
      for (let i = -1; i <= 1; i += 0.05) {
        const [x, y] = iso(i * 90, 10, -60); ctx.lineTo(x, y);
      }
      ctx.closePath(); ctx.fill(); ctx.stroke();
      // derrick
      const drawBox = (size: number, h: number, color: string) => {
        const corners = [[-size, 0, -size], [size, 0, -size], [size, 0, size], [-size, 0, size]];
        for (const c1 of corners) {
          const [x1, y1] = iso(c1[0], h, c1[2]);
          const [x2, y2] = iso(c1[0], -60, c1[2]);
          ctx.strokeStyle = color; ctx.lineWidth = 1.5;
          ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
        }
        ctx.fillStyle = color;
        ctx.beginPath();
        for (const c1 of corners) {
          const [x, y] = iso(c1[0], h, c1[2]);
          if (c1 === corners[0]) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.closePath(); ctx.globalAlpha = 0.3; ctx.fill(); ctx.globalAlpha = 1;
      };
      drawBox(35, 200, orange); drawBox(20, 240, cyan);
      // flare stack
      drawBox(7, 80, pink);
      const flareTop = iso(0, 80, 0);
      ctx.beginPath(); ctx.arc(flareTop[0], flareTop[1] - 20, 8, 0, Math.PI * 2);
      ctx.fillStyle = orange; ctx.shadowColor = orange; ctx.shadowBlur = 18; ctx.fill(); ctx.shadowBlur = 0;
      raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [cameraAngles.surface]);

  // ─── EFFECT 3: Downhole Wellbore Cylindrical Cutaway ──────────────────
  useEffect(() => {
    const c = downholeRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    let raf = 0, t = 0;
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, W, H);
      const cx = W / 2, cy = H * 0.1;
      const depthPx = 14;
      const layersBelow: { depth: number; color: string; name: string }[] = [
        { depth: 0, color: '#7a4a2e', name: 'Top Soil' },
        { depth: 2, color: '#5a2f17', name: 'Sand' },
        { depth: 4, color: '#404040', name: 'Shale' },
        { depth: 6, color: '#3f5f8f', name: 'Reservoir' },
        { depth: 9, color: '#2f4f3f', name: 'Cap Rock' },
        { depth: 12, color: '#1a1a2a', name: 'Basement' },
      ];
      layersBelow.forEach((l, i) => {
        const next = layersBelow[i + 1]?.depth ?? depthPx;
        const grad = ctx.createLinearGradient(0, cy + l.depth * 18, 0, cy + next.depth * 18);
        grad.addColorStop(0, l.color); grad.addColorStop(1, layersBelow[i + 1]?.color || l.color);
        ctx.fillStyle = grad;
        ctx.fillRect(0, cy + l.depth * 18, W, (next - l.depth) * 18);
        ctx.fillStyle = '#0a0e1a';
        ctx.font = '9px JetBrains Mono';
        ctx.fillText(l.name, 12, cy + l.depth * 18 + 12);
      });
      // casing strings (concentric ellipses)
      const casingR = [78, 70, 60, 48];
      const casingColors = [cyan, orange, pink, '#ffcc00'];
      casingR.forEach((r, i) => {
        ctx.beginPath();
        for (let y = cy; y < cy + depthPx * 18 - 30; y += 2) {
          const wobble = Math.sin(y * 0.06 + t * 0.4 + i) * 1.5;
          ctx.moveTo(cx - r + wobble, y);
          ctx.lineTo(cx + r + wobble, y);
        }
        ctx.strokeStyle = casingColors[i]; ctx.lineWidth = 2 + i * 0.4; ctx.stroke();
        ctx.beginPath(); ctx.ellipse(cx, cy + 30, r, 6, 0, 0, Math.PI * 2);
        ctx.stroke();
        ctx.fillStyle = casingColors[i]; ctx.globalAlpha = 0.6; ctx.fill(); ctx.globalAlpha = 1;
      });
      // perforations on reservoir layer
      const perfY = cy + 6 * 18;
      for (let yy = perfY; yy < perfY + 50; yy += 8) {
        ctx.fillStyle = green; ctx.shadowColor = green; ctx.shadowBlur = 6;
        ctx.fillRect(cx - 78, yy, 6, 1.2); ctx.fillRect(cx + 72, yy, 6, 1.2);
        ctx.fillRect(cx - 70, yy + 4, 6, 1.2); ctx.fillRect(cx + 64, yy + 4, 6, 1.2);
        ctx.shadowBlur = 0;
      }
      // tool/drill pipe (bottom)
      const drillY = cy + 10 * 18 + Math.sin(t * 0.5) * 8;
      ctx.fillStyle = amber; ctx.shadowColor = amber; ctx.shadowBlur = 12;
      ctx.fillRect(cx - 14, drillY, 28, 38);
      ctx.fillStyle = '#222';
      for (let i = 0; i < 4; i++) ctx.fillRect(cx - 14, drillY + 6 + i * 8, 28, 1);
      ctx.shadowBlur = 0;
      t += 0.06; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);

  // ─── EFFECT 4: 3D Separator cutaway ──────────────────────────────────
  useEffect(() => {
    const c = separatorRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    let raf = 0, t = 0;
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, W, H);
      const cx = W / 2, cy = H * 0.3;
      // separator body
      ctx.strokeStyle = cyan; ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(cx - 90, cy); ctx.lineTo(cx + 90, cy);
      ctx.lineTo(cx + 90, cy + H * 0.6);
      ctx.lineTo(cx - 90, cy + H * 0.6);
      ctx.closePath(); ctx.stroke();
      // phases
      const waterLev = (prc.separator?.water_inch ?? 50) / 100;
      const oilLev   = (prc.separator?.oil_inch ?? 80) / 100;
      ctx.fillStyle = 'rgba(0, 100, 200, 0.4)';
      ctx.fillRect(cx - 88, cy + H * 0.6 - 6, 176, 6);
      ctx.fillStyle = 'rgba(120, 80, 20, 0.5)';
      ctx.fillRect(cx - 88, cy + (1 - oilLev) * H * 0.6, 176, (oilLev - waterLev) * H * 0.6);
      ctx.fillStyle = 'rgba(180, 200, 220, 0.25)';
      ctx.fillRect(cx - 88, cy, 176, (1 - oilLev) * H * 0.6);
      // fluid interface lines
      ctx.strokeStyle = amber; ctx.setLineDash([4, 3]);
      ctx.beginPath(); ctx.moveTo(cx - 88, cy + (1 - waterLev) * H * 0.6);
      ctx.lineTo(cx + 88, cy + (1 - waterLev) * H * 0.6); ctx.stroke();
      ctx.strokeStyle = orange;
      ctx.beginPath(); ctx.moveTo(cx - 88, cy + (1 - oilLev) * H * 0.6);
      ctx.lineTo(cx + 88, cy + (1 - oilLev) * H * 0.6); ctx.stroke();
      ctx.setLineDash([]);
      // gas bubbles (animated)
      ctx.fillStyle = 'rgba(200,220,240,0.4)';
      for (let i = 0; i < 8; i++) {
        const x = cx + (i - 4) * 16;
        const y = cy + (1 - oilLev) * H * 0.6 - Math.abs((t * 60 + i * 22) % 80);
        if (y > cy) ctx.beginPath(); ctx.arc(x, y, 3, 0, Math.PI * 2); ctx.fill();
      }
      // labels
      ctx.fillStyle = amber; ctx.font = 'bold 9px JetBrains Mono';
      ctx.fillText(`WATER ${prc.separator?.water_inch ?? 0}"`, cx - 50, cy + H * 0.6 + 14);
      ctx.fillText(`OIL ${prc.separator?.oil_inch ?? 0}"`, cx - 46, cy + (1 - waterLev) * H * 0.6 - 4);
      ctx.fillText(`GAS ${prc.separator?.gas_inch ?? 0}"`, cx - 46, cy + 12);
      t += 0.04; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [prc.separator?.water_inch, prc.separator?.oil_inch, prc.separator?.gas_inch]);

  // ─── EFFECT 5: H2S dispersion heat map ─────────────────────────────────
  useEffect(() => {
    const c = h2sDispRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    const grid = hse.h2s_dispersion_grid || [];
    let raf = 0, t = 0;
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, W, H);
      // topo grid
      const cols = grid[0]?.length || 20, rows = grid.length || 10;
      const cellW = W / cols, cellH = H / rows;
      for (let r = 0; r < rows; r++) {
        for (let c1 = 0; c1 < cols; c1++) {
          const v = (grid[r]?.[c1] ?? 0) / 10;
          const hue = 60 - v * 60;
          ctx.fillStyle = `hsla(${hue}, 90%, ${20 + v * 40}%, ${0.4 + v * 0.5})`;
          ctx.fillRect(c1 * cellW, r * cellH, cellW - 1, cellH - 1);
        }
      }
      // animated emission source
      const srcX = W * 0.4 + Math.sin(t * 0.6) * 30;
      const srcY = H * 0.5 + Math.cos(t * 0.6) * 30;
      ctx.beginPath(); ctx.arc(srcX, srcY, 12, 0, Math.PI * 2);
      ctx.fillStyle = '#fff'; ctx.shadowColor = pink; ctx.shadowBlur = 30; ctx.fill(); ctx.shadowBlur = 0;
      // wind direction arrow
      ctx.strokeStyle = cyan; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.moveTo(W * 0.85, H * 0.85); ctx.lineTo(W * 0.95, H * 0.65); ctx.stroke();
      ctx.fillStyle = cyan; ctx.beginPath();
      ctx.moveTo(W * 0.95, H * 0.65); ctx.lineTo(W * 0.92, H * 0.7); ctx.lineTo(W * 0.94, H * 0.7);
      ctx.closePath(); ctx.fill();
      ctx.fillStyle = cyan; ctx.font = '8px JetBrains Mono';
      ctx.fillText('WIND', W * 0.83, H * 0.84);
      t += 0.05; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [hse.h2s_dispersion_grid]);

  // ─── EFFECT 6: Directional Trajectory 3D ──────────────────────────────
  useEffect(() => {
    const c = traj3dRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    const traj = dyn.trajectory || [];
    let raf = 0, t = 0;
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, W, H);
      // grid floor
      ctx.strokeStyle = 'rgba(0,212,255,0.12)';
      for (let x = 0; x < W; x += 30) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
      for (let y = 0; y < H; y += 30) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
      // trajectory polyline (depth vs inclination, rotated for 3D feel)
      if (traj.length > 1) {
        const maxInc = Math.max(90, ...traj.map((p: any) => p.inc_deg || 0));
        for (let i = 0; i < traj.length - 1; i++) {
          const p1 = traj[i], p2 = traj[i + 1];
          const ang = (t * 0.3) % (Math.PI * 2);
          const cx = W / 2, cy = H * 0.7;
          const r1 = (p1.md_m / 7000) * (W * 0.45);
          const r2 = (p2.md_m / 7000) * (W * 0.45);
          const x1 = cx + Math.cos(ang) * r1;
          const y1 = cy - (p1.inc_deg / maxInc) * (H * 0.6) + Math.sin(ang) * r1 * 0.3;
          const x2 = cx + Math.cos(ang) * r2;
          const y2 = cy - (p2.inc_deg / maxInc) * (H * 0.6) + Math.sin(ang) * r2 * 0.3;
          ctx.strokeStyle = `hsl(${180 + i * 30}, 100%, 60%)`; ctx.lineWidth = 2.5;
          ctx.shadowColor = ctx.strokeStyle; ctx.shadowBlur = 8;
          ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); ctx.shadowBlur = 0;
          ctx.fillStyle = ctx.strokeStyle; ctx.beginPath(); ctx.arc(x2, y2, 4, 0, Math.PI * 2); ctx.fill();
        }
      }
      t += 0.04; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [dyn.trajectory]);

  // ─── EFFECT 7: Crown block live load ──────────────────────────────────
  useEffect(() => {
    const c = crownRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = c.offsetHeight;
    let raf = 0, t = 0;
    const targetLoad = sfc.crown_load_klb || 240;
    const targetSpeed = sfc.line_speed_fpm || 180;
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, W, H);
      const cx = W / 2;
      // crown block (top pulley)
      ctx.fillStyle = '#1a1a2a'; ctx.fillRect(cx - 50, 18, 100, 30);
      ctx.fillStyle = orange; ctx.beginPath(); ctx.arc(cx - 28, 33, 14, 0, Math.PI * 2);
      ctx.arc(cx + 28, 33, 14, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#222'; ctx.beginPath(); ctx.arc(cx - 28, 33, 7, 0, Math.PI * 2);
      ctx.arc(cx + 28, 33, 7, 0, Math.PI * 2); ctx.fill();
      // traveling block (animated vertical)
      const blockY = 60 + Math.sin(t * (targetSpeed / 100)) * (H * 0.35);
      ctx.fillStyle = green; ctx.shadowColor = green; ctx.shadowBlur = 16;
      ctx.fillRect(cx - 22, blockY, 44, 18);
      ctx.strokeStyle = '#fff'; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.arc(cx - 12, blockY + 9, 4, 0, Math.PI * 2); ctx.stroke();
      ctx.beginPath(); ctx.arc(cx + 12, blockY + 9, 4, 0, Math.PI * 2); ctx.stroke();
      ctx.shadowBlur = 0;
      // cable
      ctx.strokeStyle = amber; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(cx - 28, 47); ctx.lineTo(cx - 12, blockY); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(cx + 28, 47); ctx.lineTo(cx + 12, blockY); ctx.stroke();
      // load gauge bar
      const loadPct = Math.min(100, (targetLoad / 350) * 100);
      ctx.fillStyle = '#1a1a2a'; ctx.fillRect(20, H - 36, W - 40, 16);
      ctx.fillStyle = `rgb(${loadPct > 85 ? 255 : loadPct > 65 ? 255 : 0}, ${loadPct > 85 ? 0 : 200}, 0)`;
      ctx.fillRect(20, H - 36, (W - 40) * (loadPct / 100), 16);
      ctx.fillStyle = '#fff'; ctx.font = 'bold 10px JetBrains Mono';
      ctx.fillText(`HOOKLOAD ${targetLoad}klb  •  ${loadPct.toFixed(0)}%`, 28, H - 24);
      t += 0.06; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [sfc.crown_load_klb, sfc.line_speed_fpm]);

  // ════════════════════════════════════════════════════════════════════════
  // RENDER
  // ════════════════════════════════════════════════════════════════════════
  return (
    <div className="space-y-5 pr-2">
      {/* HEADER */}
      <motion.div initial={{ opacity: 0, y: -6 }} animate={{ opacity: 1, y: 0 }} className="flex items-center justify-between flex-wrap gap-3">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-neon-orange/10 rounded-lg border border-neon-orange/30">
            <Droplets className="w-6 h-6 text-neon-orange" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-white">Oil &amp; Gas · Rig Command 3D</h1>
            <p className="text-xs font-mono text-gray-500">{r.rig_id ?? '—'} · op={r.operation ?? '—'} · {((r.production_bopd_today || 0) / 1000).toFixed(1)}kbopd produced today</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <StatusBadge status={(r.hazards || []).some((h: any) => (h.level_ppm ?? 0) > 8 || (h.level_pct_lel ?? 0) > 18) ? 'warning' : 'active'} />
          <span className="text-[10px] font-mono text-gray-500 px-2 py-1 rounded border border-dark-500">OPA {r.opa_score}/100</span>
          <button onClick={() => setActionDrawerOpen((o) => !o)} className="px-2 py-1 rounded border border-cyber-500/40 bg-cyber-500/10 text-[10px] font-mono text-cyber-400 hover:bg-cyber-500/20">
            {actionDrawerOpen ? 'Hide' : 'Show'} Action Log
          </button>
        </div>
      </motion.div>

      {/* 6 KPI METRIC CARDS */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        <MetricCard title="Production" value={`${((r.production_bopd_today || 0) / 1000).toFixed(1)}k bopd`} subtitle="barrels/day" icon={<Droplets className="w-5 h-5 text-neon-green" />} />
        <MetricCard title="Uptime"     value={`${r.uptime_pct ?? 0}%`}                subtitle="operations"   icon={<Activity className="w-5 h-5 text-cyber-400" />} />
        <MetricCard title="BOP"        value={`${r.bop_pressure_psi ?? 0} psi`}       subtitle="blowout prev." icon={<Shield className="w-5 h-5 text-neon-orange" />} />
        <MetricCard title="Hookload"   value={`${r.drawwork?.hookload_klb ?? 0}klb`} subtitle={`${r.drawwork?.rpm ?? 0} RPM`} icon={<Hammer className="w-5 h-5 text-neon-blue" />} />
        <MetricCard title="Mud Flow"   value={`${r.mud_system?.flow_gpm ?? 0} gpm`}  subtitle={`pH ${r.mud_system?.ph ?? '—'}`} icon={<Wind className="w-5 h-5 text-neon-purple" />} />
        <MetricCard title="CO₂/boe"    value={`${r.carbon_intensity_kg_co2_boe ?? 0}kg`} subtitle="intensity" icon={<Zap className="w-5 h-5 text-neon-pink" />} />
      </div>

      {/* DIVISION TABS */}
      <div className="glass-panel p-2 flex gap-1 flex-wrap">
        {DIVISIONS.map((d) => (
          <button key={d.id} onClick={() => { setActiveTab(d.id); logAction(`Switched to ${d.label} division`, 'text-cyber-400'); }}
            className={`flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-medium transition-all ${activeTab === d.id ? `bg-dark-700 ${d.color} shadow-glow-sm` : 'text-gray-500 hover:text-white hover:bg-dark-700/50'}`}>
            {d.icon}{d.label}
          </button>
        ))}
      </div>

      {/* MAIN GRID + ACTION DRAWER */}
      <div className={`grid gap-4 ${actionDrawerOpen ? 'grid-cols-1 lg:grid-cols-[1fr_320px]' : 'grid-cols-1'}`}>
        <div className="space-y-4">
          {activeTab === 'surface' && renderSurface(r, sfc, rigRef, surfaceCutawayRef, crownRef, logAction, cameraAngles, setCameraAngles)}
          {activeTab === 'downhole' && renderSubsurface(r, sub, downholeRef, logAction)}
          {activeTab === 'drilling' && renderDrilling(r, dyn, traj3dRef, logAction)}
          {activeTab === 'hse' && renderHSE(r, hse, h2sDispRef, logAction)}
          {activeTab === 'process' && renderProcess(r, prc, separatorRef, logAction)}
          {activeTab === 'prod' && renderProduction(r, prd, logAction)}
          {activeTab === 'logistics' && renderLogistics(r, log, logAction)}
          {activeTab === 'ai' && renderAI(r, ai, sandbox, setSandbox, logAction)}
        </div>

        {actionDrawerOpen && (
          <div className="glass-panel p-4 sticky top-4 self-start max-h-[88vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                <BellRing className="w-4 h-4 text-neon-green animate-pulse" /> Live Action Log
              </h3>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-neon-green/15 text-neon-green">LIVE</span>
            </div>
            <div className="space-y-1 text-[10px] font-mono">
              {actionLogs.map((e, i) => (
                <div key={i} className="flex gap-2">
                  <span className="text-gray-500 shrink-0">{e.ts}</span>
                  <span className={e.tint}>{e.msg}</span>
                </div>
              ))}
            </div>
            <button onClick={() => logAction('Manual log: routine walkdown complete on level-2 deck', 'text-neon-purple')} className="w-full mt-3 px-3 py-2 rounded-lg bg-cyber-500/15 hover:bg-cyber-500/25 border border-cyber-500/30 text-[11px] font-mono text-cyber-400">
              + Log Walkdown
            </button>
            <button onClick={() => logAction('EMERGENCY STOP TEST — all interlocks green', 'text-neon-green')} className="w-full mt-2 px-3 py-2 rounded-lg bg-neon-green/15 hover:bg-neon-green/25 border border-neon-green/30 text-[11px] font-mono text-neon-green">
              ⚡ ESD Test
            </button>
            <button onClick={() => logAction('Crew muster commenced — 58/62 checked in', 'text-neon-orange')} className="w-full mt-2 px-3 py-2 rounded-lg bg-neon-orange/15 hover:bg-neon-orange/25 border border-neon-orange/30 text-[11px] font-mono text-neon-orange">
              🔔 Muster Drill
            </button>
          </div>
        )}
      </div>

      {/* TOAST */}
      <AnimatePresence>
        {toast && (
          <motion.div initial={{ opacity: 0, y: 30 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 30 }}
            className="fixed bottom-7 right-7 z-50 px-4 py-3 glass-panel border border-cyber-500/40 bg-cyber-500/15 rounded-lg shadow-glow max-w-sm">
            <div className="text-[10px] font-mono text-gray-400">{toast.ts}</div>
            <div className={`text-sm font-mono ${toast.tint}`}>✓ {toast.msg}</div>
          </motion.div>
        )}
      </AnimatePresence>

      <p className="text-[10px] font-mono text-gray-500 text-right">
        Last sync: {lastUpdate.toLocaleTimeString()} · URB RigOps.AI · CO₂ intensity {r.carbon_intensity_kg_co2_boe}kg CO₂/boe · uptime {r.uptime_pct}%
      </p>
    </div>
  );
}

// ─── SECTION HELPERS ────────────────────────────────────────────────────────
const MetricCard = ({ title, value, subtitle, icon }: { title: string; value: string; subtitle: string; icon: React.ReactNode }) => (
  <div className="glass-panel p-3.5 hover:-translate-y-1 transition-transform">
    <div className="flex items-center justify-between mb-1">
      <span className="text-[10px] font-mono text-gray-500 uppercase tracking-wider">{title}</span>
      {icon}
    </div>
    <div className="text-xl font-bold text-white font-mono">{value}</div>
    <div className="text-[10px] font-mono text-gray-500">{subtitle}</div>
  </div>
);

const FeatureTile = ({ title, children, action }: { title: string; children: React.ReactNode; action?: { label: string; onClick: () => void } }) => (
  <div className="glass-panel p-4 hover:-translate-y-1 transition-transform group">
    <h4 className="text-xs font-semibold text-white mb-2 flex items-center gap-2">
      <span className="w-1 h-3 rounded-sm bg-neon-blue group-hover:bg-neon-green transition-colors" />
      {title}
    </h4>
    <div className="space-y-2">{children}</div>
    {action && (
      <button onClick={action.onClick} className="mt-2 w-full text-[10px] font-mono px-2 py-1.5 rounded bg-cyber-500/15 hover:bg-cyber-500/30 border border-cyber-500/30 text-cyber-400">
        {action.label}
      </button>
    )}
  </div>
);

// ════════════════════════════════════════════════════════════════════════════
// DIVISION 1 · SURFACE (12 features)
// ════════════════════════════════════════════════════════════════════════════
function renderSurface(r: any, sfc: any, rigRef: any, surfaceCutawayRef: any, crownRef: any,
                       logAction: (m: string, t?: string) => void,
                       cameraAngles: any, setCameraAngles: any) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      {/* F1 3D Platform Cutaway + F2 existing 3D Drill + F3 Cutaway rotation slider */}
      <FeatureTile title="3D Platform Cutaway · Live">
        <canvas ref={surfaceCutawayRef} className="w-full h-[160px] rounded bg-dark-900" />
        <div>
          <input type="range" min={0} max={360} value={cameraAngles.surface}
            onChange={(e) => setCameraAngles((p: any) => ({ ...p, surface: Number(e.target.value) }))}
            className="w-full accent-cyan-500" />
          <p className="text-[10px] font-mono text-gray-500 mt-1">camera orbit {cameraAngles.surface}° · derrick / hull / flare visible</p>
        </div>
      </FeatureTile>

      <FeatureTile title="Drilling Platform · Live 3D Rig" >
        <canvas ref={rigRef} className="w-full h-[160px] rounded bg-dark-900" />
        <p className="text-[10px] font-mono text-gray-500">derrick string drill bit helideck generator w/ smoke</p>
      </FeatureTile>

      {/* F4 Crown Block live load */}
      <FeatureTile title="Crown Block · Live Hook Load"
        action={{ label: 'Slack-off Test +', onClick: () => logAction('Initiated slack-off test on crown block', 'text-neon-blue') }}>
        <canvas ref={crownRef} className="w-full h-[160px] rounded bg-dark-900" />
      </FeatureTile>

      {/* F5 Top Drive RPM/Torque */}
      <FeatureTile title="Top Drive · RPM / Torque">
        <div className="flex justify-around">
          <DualGauge value={sfc.top_drive_rpm || 140} max={220} label="RPM" color={cyan} suffix="rpm" />
          <DualGauge value={sfc.top_drive_torque_kftlb || 22} max={40} label="T" color={purple} suffix="klb·ft" />
        </div>
      </FeatureTile>

      {/* F6 Drawworks Brake Heatmap */}
      <FeatureTile title="Drawworks Brake · Thermal Grid">
        <div className="grid grid-cols-4 gap-1">
          {(sfc.brake_temp_matrix || []).slice(0, 8).map((t: number, i: number) => (
            <div key={i} className="aspect-square rounded text-[9px] font-mono flex items-end justify-center p-1"
              style={{ background: `rgb(${140 + (t - 80) * 1.5}, ${120 - (t - 80) * 0.8}, 40)`, color: t > 250 ? '#fff' : '#cdd0d8' }}>
              {t.toFixed(0)}°
            </div>
          ))}
        </div>
      </FeatureTile>

      {/* F7 Mud Pit Levels */}
      <FeatureTile title="Mud Pit Levels · Active / Reserve / Trip / Slug">
        <div className="grid grid-cols-2 gap-2">
          {Object.entries(sfc.pit_levels || {}).map(([k, v]) => (
            <div key={k} className="bg-dark-700/40 rounded p-2">
              <div className="text-[10px] font-mono text-gray-500 uppercase">{k}</div>
              <PitBar pct={Number(v)} color={Number(v) > 80 ? orange : Number(v) > 50 ? cyan : pink} />
              <div className="text-[10px] font-mono text-white">{Number(v).toFixed(0)}%</div>
            </div>
          ))}
        </div>
      </FeatureTile>

      {/* F8 Mud Mixer Vortex */}
      <FeatureTile title="Mud Mixer · Vortex RPM"
        action={{ label: 'Adjust Agitation', onClick: () => logAction('Mud mixer agitation adjusted to 110 RPM', 'text-neon-orange') }}>
        <MudMixerCanvas />
      </FeatureTile>

      {/* F9 Shaker Status */}
      <FeatureTile title="Shale Shakers · 4-Unit Status">
        <div className="space-y-1.5">
          {(sfc.shaker_vib || []).map((v: number, i: number) => (
            <div key={i} className="flex items-center gap-2">
              <span className="text-[10px] font-mono text-gray-500 w-16">SHK-{i + 1}</span>
              <div className="flex-1 h-4 bg-dark-700/40 rounded overflow-hidden relative">
                <div className="absolute inset-y-0 left-0 bg-gradient-to-r from-cyber-500 to-neon-green rounded"
                  style={{ width: `${Math.min(100, (v / 9) * 100)}%` }} />
                <div className="absolute inset-0 flex items-center text-[9px] font-mono px-2 text-white">
                  vib {v.toFixed(1)} mm/s
                </div>
              </div>
            </div>
          ))}
        </div>
      </FeatureTile>

      {/* F10 Generator Power */}
      <FeatureTile title="Generators · Live Load %"
        action={{ label: 'Dispatch Tech', onClick: () => logAction('Maintenance requested: GEN-2 load >90%', 'text-amber') }}>
        <ResponsiveContainer width="100%" height={120}>
          <BarChart data={sfc.gen_loads || []} layout="vertical">
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 9, fill: '#6b7280' }} />
            <YAxis dataKey="id" type="category" tick={{ fontSize: 9, fill: '#9ca3af' }} width={50} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Bar dataKey="load_pct" fill={orange} radius={[0, 3, 3, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </FeatureTile>

      {/* F11 Helideck Wind/Temp */}
      <FeatureTile title="Helideck · Wind / Temp"
        action={{
          label: sfc.weather?.helideck_clear ? 'Approve Landing' : 'Land Cleared',
          onClick: () => logAction('Helideck clearance updated', sfc.weather?.helideck_clear ? 'text-neon-green' : 'text-neon-orange'),
        }}>
        <div className="grid grid-cols-3 gap-2 text-center">
          <div>
            <div className="text-xl font-bold text-white font-mono">{sfc.weather?.wind_kt ?? 0}</div>
            <div className="text-[9px] font-mono text-gray-500">kt</div>
          </div>
          <div>
            <div className="text-xl font-bold text-cyan-400 font-mono">{sfc.weather?.temp_f ?? 0}°</div>
            <div className="text-[9px] font-mono text-gray-500">F</div>
          </div>
          <div>
            <div className={`text-xs font-bold font-mono ${sfc.weather?.helideck_clear ? 'text-neon-green' : 'text-red-400'}`}>
              {sfc.weather?.helideck_clear ? 'CLEAR' : 'NO GO'}
            </div>
            <div className="text-[9px] font-mono text-gray-500">status</div>
          </div>
        </div>
      </FeatureTile>

      {/* F12 Flare Tip Temp/Noise */}
      <FeatureTile title="Flare Tip · Temp / Noise">
        <FlareCanvas />
        <div className="flex justify-between text-[10px] font-mono">
          <span className="text-neon-orange">{sfc.flare?.temp_f ?? 0}°F</span>
          <span className="text-neon-pink">{sfc.flare?.noise_db ?? 0} dB</span>
        </div>
      </FeatureTile>

      {/* F13 Boiler Steam Pressure */}
      <FeatureTile title="Boiler Steam Pressure">
        <div className="flex justify-around">
          {(sfc.boiler_psi || []).map((p: number, i: number) => (
            <DualGauge key={i} value={p} max={300} label={`BLR-${i + 1}`} color={(p > 250) ? orange : cyan} suffix="psi" />
          ))}
        </div>
      </FeatureTile>

      {/* F14 Crane Load Moment */}
      <FeatureTile title="Crane · Load Moment %"
        action={{ label: 'Crane Permit', onClick: () => logAction('Crane lift permit requested', 'text-neon-purple') }}>
        <div className="space-y-2">
          <div className="text-3xl font-bold text-white font-mono text-right">{sfc.crane_moment_pct ?? 0}<span className="text-base text-gray-500">%</span></div>
          <div className="h-3 bg-dark-700/40 rounded-full overflow-hidden">
            <div className="h-full rounded-full transition-all"
              style={{ width: `${sfc.crane_moment_pct ?? 0}%`, background: (sfc.crane_moment_pct ?? 0) > 85 ? pink : (sfc.crane_moment_pct ?? 0) > 65 ? orange : cyan }} />
          </div>
          <p className="text-[10px] font-mono text-gray-500">limit at 100% capacity · SWL advisory at 85%</p>
        </div>
      </FeatureTile>
    </div>
  );
}

const PitBar = ({ pct, color }: { pct: number; color: string }) => (
  <div className="h-1.5 bg-dark-700/40 rounded-full overflow-hidden my-1">
    <div className="h-full rounded-full transition-all" style={{ width: `${Math.min(100, pct)}%`, background: color }} />
  </div>
);

const DualGauge = ({ value, max, label, color, suffix }: { value: number; max: number; label: string; color: string; suffix: string }) => {
  const pct = Math.min(100, (value / max) * 100);
  return (
    <div className="text-center">
      <svg viewBox="0 0 100 100" className="w-16 h-16 mx-auto">
        <circle cx="50" cy="50" r="40" fill="none" stroke="#1c2640" strokeWidth="6" />
        <circle cx="50" cy="50" r="40" fill="none" stroke={color} strokeWidth="6" strokeLinecap="round"
          strokeDasharray={`${(pct / 100) * 251.2} 251.2`} transform="rotate(-90 50 50)" />
        <text x="50" y="56" textAnchor="middle" className="text-lg font-bold fill-white font-mono" style={{ fontSize: 14 }}>{value.toFixed(0)}</text>
      </svg>
      <div className="text-[9px] font-mono text-gray-500 mt-1">{label}</div>
      <div className="text-[9px] font-mono" style={{ color }}>{suffix}</div>
    </div>
  );
};

// Small inline canvases attached to surface division
function MudMixerCanvas() {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = 80;
    let t = 0, raf = 0;
    const draw = () => {
      ctx.fillStyle = '#0a0e1a'; ctx.fillRect(0, 0, W, H);
      const cx = W / 2, cy = H / 2;
      ctx.strokeStyle = 'rgba(0,212,255,0.5)'; ctx.beginPath(); ctx.arc(cx, cy, 32, 0, Math.PI * 2); ctx.stroke();
      for (let i = 0; i < 12; i++) {
        const ang = (i / 12) * Math.PI * 2 + t * 0.8;
        ctx.strokeStyle = `rgba(168, 85, 247, ${0.5 - i * 0.03})`;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(cx + Math.cos(ang) * 8, cy + Math.sin(ang) * 8);
        ctx.lineTo(cx + Math.cos(ang) * 28, cy + Math.sin(ang) * 28);
        ctx.stroke();
      }
      // vortex
      ctx.strokeStyle = '#00d4ff'; ctx.lineWidth = 1.5; ctx.beginPath();
      for (let r = 4; r < 28; r += 4) {
        ctx.moveTo(cx + Math.cos(t * 2) * r, cy + Math.sin(t * 2) * r);
        ctx.arc(cx, cy, r, t * 2, t * 2 + Math.PI);
      }
      ctx.stroke();
      t += 0.04; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);
  return <canvas ref={ref} className="w-full h-[80px] rounded bg-dark-900" />;
}

function FlareCanvas() {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = 50;
    let t = 0, raf = 0;
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, W, H);
      // stack
      ctx.fillStyle = '#222';
      ctx.fillRect(W / 2 - 4, 0, 8, 30);
      // plume
      ctx.strokeStyle = `rgba(255, ${140 + Math.sin(t * 4) * 60}, 0, 0.85)`; ctx.lineWidth = 2;
      for (let i = 0; i < 10; i++) {
        const sx = W / 2 + Math.sin(t * 3 + i) * 4;
        const sy = 30 - i * 3 + Math.sin(t * 5 + i) * 2;
        const r = 3 + i * 0.6;
        ctx.beginPath(); ctx.arc(sx, sy, r, 0, Math.PI * 2); ctx.fill();
      }
      t += 0.06; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);
  return <canvas ref={ref} className="w-full h-[50px] rounded bg-dark-900" />;
}

// ════════════════════════════════════════════════════════════════════════════
// DIVISION 2 · SUBSURFACE (12 features)
// ════════════════════════════════════════════════════════════════════════════
function renderSubsurface(_r: any, sub: any, downholeRef: any, logAction: (m: string, t?: string) => void) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <FeatureTile title="3D Wellbore Volumetric · Animated Cutaway">
        <canvas ref={downholeRef} className="w-full h-[260px] rounded bg-dark-900" />
      </FeatureTile>

      <FeatureTile title="Cement Bond Log · Bond Quality by Depth"
        action={{ label: 'Run Bond Pass', onClick: () => logAction('Cement bond log re-pass initiated', 'text-neon-blue') }}>
        <ResponsiveContainer width="100%" height={130}>
          <AreaChart data={(sub.cement_bond_log || []).map((v: number, i: number) => ({ depth: i * 350, value: v }))}>
            <defs>
              <linearGradient id="bondGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#00ff88" stopOpacity={0.7} />
                <stop offset="100%" stopColor="#00ff88" stopOpacity={0.05} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="depth" tick={{ fontSize: 9, fill: '#6b7280' }} />
            <YAxis domain={[0, 1]} tick={{ fontSize: 9, fill: '#6b7280' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Area type="monotone" dataKey="value" stroke="#00ff88" strokeWidth={1.5} fill="url(#bondGrad)" />
          </AreaChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Casing String · Tension by Segment"
        action={{ label: 'Pull Test', onClick: () => logAction('Casing pull-test logged', 'text-neon-orange') }}>
        <ResponsiveContainer width="100%" height={130}>
          <BarChart data={(sub.casing_tension || []).map((v: number, i: number) => ({ seg: `S${i + 1}`, tension: v }))}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="seg" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Bar dataKey="tension" fill="#a855f7" radius={[3, 3, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Perforation Density · Heat Strip">
        <PerforationStrip densities={sub.perf_density || []} />
      </FeatureTile>

      <FeatureTile title="Reservoir Pore Pressure vs Depth">
        <ResponsiveContainer width="100%" height={170}>
          <ComposedChart data={sub.pore_pressure || []}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="depth_m" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <ReferenceLine y={2680} stroke="#ff006e" strokeDasharray="4 4" label={{ value: 'Fracture', fill: '#ff006e', fontSize: 9 }} />
            <Scatter dataKey="pp_psi" fill="#00d4ff" />
          </ComposedChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Mud Weight Window · Operating Range"
        action={{ label: 'Adjust Mud Wt', onClick: () => logAction('Mud weight adjusted', 'text-amber') }}>
        <div className="space-y-2">
          <div className="text-[10px] font-mono text-gray-500">MIN {sub.mud_window?.min_ppg ?? 0} ppg · CURRENT <span className="text-white font-bold">{sub.mud_window?.current_ppg ?? 0}</span> ppg · MAX {sub.mud_window?.max_ppg ?? 0} ppg</div>
          <div className="relative h-2 bg-dark-700/40 rounded-full overflow-hidden">
            <div className="absolute inset-y-0 left-0 right-0 bg-gradient-to-r from-neon-blue via-neon-green to-neon-pink opacity-50" />
            <div className="absolute -top-1 w-1 h-4 bg-yellow-300 rounded shadow-[0_0_8px_#fde047]" style={{ left: `${((sub.mud_window?.current_ppg ?? 10) - 9) * 33}%` }} />
          </div>
        </div>
      </FeatureTile>

      <FeatureTile title="Kick Detection Strip · Flow-In Δ"
        action={{ label: 'Acknowledge', onClick: () => logAction('Kick alert acknowledged', 'text-red-400') }}>
        <div className="flex items-center gap-3">
          <span className={`text-2xl font-mono font-bold ${(sub.kick_delta_gpm ?? 0) > 5 ? 'text-red-400' : 'text-neon-green'}`}>
            {sub.kick_delta_gpm > 0 ? '+' : ''}{sub.kick_delta_gpm ?? 0}
          </span>
          <span className="text-[10px] font-mono text-gray-500">gpm Δ vs baseline · {(sub.kick_delta_gpm ?? 0) > 5 ? '⚠ ELEVATED' : 'STABLE'}</span>
        </div>
      </FeatureTile>

      <FeatureTile title="Lost Circulation Zones"
        action={{ label: 'Schedule LCM Pill', onClick: () => logAction('LCM pill 50bbl planned', 'text-purple') }}>
        <div className="space-y-1">
          {(sub.lost_circ_depths || []).map((d: number) => (
            <div key={d} className="flex justify-between p-2 rounded bg-dark-700/40 text-[11px] font-mono">
              <span className="text-neon-orange">{d} m</span>
              <StatusBadge status="warning" size="sm" />
            </div>
          ))}
        </div>
      </FeatureTile>

      <FeatureTile title="BOP Function Tests · Timeline"
        action={{ label: 'Run Diagnostics', onClick: () => logAction('BOP diagnostics queued', 'text-neon-orange') }}>
        <div className="space-y-1.5">
          {(sub.bop_tests || []).map((t: any, i: number) => (
            <div key={i} className="p-2 rounded bg-dark-700/40 flex justify-between items-center">
              <span className="text-[11px] font-mono text-white">{t.name}</span>
              <div className="flex items-center gap-2">
                <span className="text-[10px] font-mono text-gray-500">{t.last_pass}</span>
                <StatusBadge status={t.status === 'PASS' ? 'active' : 'warning'} size="sm" />
              </div>
            </div>
          ))}
        </div>
      </FeatureTile>

      <FeatureTile title="Formation Stratigraphy">
        <div className="space-y-0.5">
          {(sub.stratigraphy || []).map((s: any, i: number) => (
            <div key={i} className="flex items-center gap-2 text-[10px] font-mono p-1.5 rounded"
              style={{ background: `hsla(${i * 50}, 40%, 35%, 0.4)` }}>
              <span className="text-white font-bold w-24 truncate">{s.name}</span>
              <span className="text-gray-400">{s.depth_top_m}m</span>
              <span className="text-gray-500">→ +{s.thickness_m}m</span>
            </div>
          ))}
        </div>
      </FeatureTile>

      <FeatureTile title="PVT Phase Diagram · Current P/T"
        action={{ label: 'Sample Fluid', onClick: () => logAction('PVT fluid sample collected', 'text-neon-green') }}>
        <div className="text-[10px] font-mono text-gray-500 space-y-1">
          <div>Critical: <span className="text-neon-purple">{(sub.pvt?.critical_p_psi ?? 0)} psi · {(sub.pvt?.critical_t_f ?? 0)}°F</span></div>
          <div>Bubble: <span className="text-neon-orange">{(sub.pvt?.bubble_point_psi ?? 0)} psi</span></div>
          <div>Flowing P/T: <span className="text-white font-bold">{(sub.pvt?.flowing_p_psi ?? 0)} psi · {(sub.pvt?.flowing_t_f ?? 0)}°F</span></div>
        </div>
      </FeatureTile>

      <FeatureTile title="Sand Production Trend">
        <ResponsiveContainer width="100%" height={120}>
          <BarChart data={(sub.sand_count_ppb || []).slice(-20).map((v: number, i: number) => ({ x: i, sand: v }))}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="x" tick={{ fontSize: 9, fill: '#6b7280' }} />
            <YAxis tick={{ fontSize: 9, fill: '#6b7280' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Bar dataKey="sand" fill="#ffcc00" radius={[3, 3, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </FeatureTile>
    </div>
  );
}

function PerforationStrip({ densities }: { densities: number[] }) {
  return (
    <div className="flex h-12 gap-0.5 rounded overflow-hidden">
      {densities.map((d: number, i: number) => (
        <div key={i} className="flex-1" style={{ background: `rgb(${255 - d * 170}, ${d * 170}, ${30})` }} title={`depth ${i * 350}m — ${d.toFixed(2)} shots/ft`} />
      ))}
    </div>
  );
}

// ════════════════════════════════════════════════════════════════════════════
// DIVISION 3 · DRILLING DYNAMICS (12 features)
// ════════════════════════════════════════════════════════════════════════════
function renderDrilling(_r: any, dyn: any, traj3dRef: any, logAction: (m: string, t?: string) => void) {
  const mseInRange = dyn.mse_psi >= (dyn.mse_ideal_low || 0) && dyn.mse_psi <= (dyn.mse_ideal_high || 1e9);
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <FeatureTile title="Drill String · Torque vs Drag">
        <ResponsiveContainer width="100%" height={170}>
          <ComposedChart data={dyn.torque_drag_curve || []}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="depth_m" tick={{ fontSize: 9, fill: '#6b7280' }} />
            <YAxis tick={{ fontSize: 9, fill: '#6b7280' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Line type="monotone" dataKey="torque_kftlb" stroke="#00d4ff" strokeWidth={2} dot={{ r: 3 }} name="Torque" />
            <Line type="monotone" dataKey="drag_klb" stroke="#ff006e" strokeWidth={2} dot={{ r: 3 }} name="Drag" />
            <Legend wrapperStyle={{ fontSize: 9 }} />
          </ComposedChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Mechanical Specific Energy · Live"
        action={{ label: mseInRange ? 'Efficiency OK' : 'Tune WOB/RPM', onClick: () => logAction(mseInRange ? 'MSE within optimal band' : 'Adjusted WOB/RPM for MSE efficiency', 'text-neon-green') }}>
        <div className="text-center">
          <div className="text-4xl font-bold text-white font-mono">{dyn.mse_psi.toLocaleString()}</div>
          <div className="text-[10px] font-mono text-gray-500">psi · optimal {dyn.mse_ideal_low}-{dyn.mse_ideal_high}</div>
          <div className="mt-2 h-3 bg-dark-700/40 rounded-full overflow-hidden">
            <div className="h-full rounded-full transition-all" style={{
              width: `${Math.min(100, (dyn.mse_psi / 50000) * 100)}%`,
              background: mseInRange ? '#00ff88' : '#ff8800'
            }} />
          </div>
        </div>
      </FeatureTile>

      <FeatureTile title="Vibration Severity · Axial / Lateral / Torsional">
        <ResponsiveContainer width="100%" height={180}>
          <RadarChart data={[
            { axis: 'Axial', value: dyn.stick_slip?.axial_g ?? 0, fullMark: 4 },
            { axis: 'Lateral', value: dyn.stick_slip?.lateral_g ?? 0, fullMark: 4 },
            { axis: 'Torsional', value: (dyn.stick_slip?.torsional_pct ?? 0) / 7, fullMark: 4 },
          ]}>
            <PolarGrid stroke="#243050" />
            <PolarAngleAxis dataKey="axis" tick={{ fontSize: 10, fill: '#9ca3af' }} />
            <Radar dataKey="value" stroke="#ff006e" fill="#ff006e" fillOpacity={0.3} strokeWidth={2} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
          </RadarChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Directional Trajectory · 3D Path">
        <canvas ref={traj3dRef} className="w-full h-[180px] rounded bg-dark-900" />
        <p className="text-[10px] font-mono text-gray-500">{(dyn.trajectory || []).length} survey stations · color = depth</p>
      </FeatureTile>

      <FeatureTile title="Bit Hours vs ROP · Scatter">
        <ResponsiveContainer width="100%" height={130}>
          <ScatterChart>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="hrs" name="hrs" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis dataKey="rop" name="rop" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip cursor={{ strokeDasharray: '3 3' }} contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Scatter name="Bit vs ROP" data={[{ hrs: dyn.bit_hrs ?? 0, rop: dyn.bit_rop ?? 0 }]} fill="#00ff88" />
          </ScatterChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Differential Pressure · Stick Reading">
        <div className="text-center">
          <div className="text-3xl font-bold text-white font-mono">{dyn.diff_pressure_psi}<span className="text-base text-gray-500"> psi</span></div>
          <div className="mt-3 h-2 bg-gradient-to-r from-neon-green via-amber to-neon-pink rounded-full relative">
            <div className="absolute -top-1 w-1 h-4 bg-white rounded shadow-[0_0_6px_#fff]"
              style={{ left: `${((dyn.diff_pressure_psi ?? 0) / 600) * 100}%` }} />
          </div>
          <div className="flex justify-between text-[9px] font-mono text-gray-500 mt-1"><span>0</span><span>300</span><span>600 psi</span></div>
        </div>
      </FeatureTile>

      <FeatureTile title="Hydraulics · ECD vs Depth">
        <ResponsiveContainer width="100%" height={130}>
          <AreaChart data={dyn.ecd_curve || []}>
            <defs>
              <linearGradient id="ecdGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#a855f7" stopOpacity={0.6} />
                <stop offset="100%" stopColor="#a855f7" stopOpacity={0.05} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="depth_m" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis domain={[8, 14]} tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Area type="monotone" dataKey="ecd_ppg" stroke="#a855f7" strokeWidth={2} fill="url(#ecdGrad)" />
          </AreaChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Annular Pressure Loss · By Section">
        <ResponsiveContainer width="100%" height={130}>
          <BarChart data={(dyn.annular_loss_psi || []).map((v: number, i: number) => ({ sec: `Sec ${i + 1}`, loss: v }))}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="sec" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Bar dataKey="loss" fill="#00d4ff" radius={[3, 3, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Bit Wear · Estimated Life Remaining"
        action={{ label: 'Trip Out Bit', onClick: () => logAction('Bit trip-out initiated', 'text-red-400') }}>
        <div className="space-y-2">
          <div className="flex justify-between text-[10px] font-mono">
            <span className="text-gray-500">Bit hrs</span><span className="text-white">{dyn.bit_hrs}h</span>
          </div>
          <div className="flex justify-between text-[10px] font-mono">
            <span className="text-gray-500">Wear index</span>
            <span className={`font-bold ${(dyn.bit_wear_idx_pct ?? 0) > 80 ? 'text-red-400' : 'text-neon-green'}`}>{dyn.bit_wear_idx_pct}% remaining</span>
          </div>
          <div className="h-3 bg-dark-700/40 rounded-full overflow-hidden">
            <div className="h-full rounded-full transition-all" style={{
              width: `${dyn.bit_wear_idx_pct}%`,
              background: (dyn.bit_wear_idx_pct ?? 0) > 80 ? '#00ff88' : (dyn.bit_wear_idx_pct ?? 0) > 50 ? '#ffcc00' : '#ff006e',
            }} />
          </div>
        </div>
      </FeatureTile>

      <FeatureTile title="Driller's 7-Function Panel">
        <div className="grid grid-cols-4 gap-1.5">
          {['Heave', 'Trip', 'Slack', 'Pick-up', 'Pump', 'Rotary', 'Circulate'].map((fn, i) => (
            <button key={fn} onClick={() => logAction(`Driller function: ${fn}`, 'text-cyber-400')}
              className="px-2 py-2 bg-dark-700/40 hover:bg-cyber-500/30 border border-dark-500 hover:border-cyber-500/40 rounded text-[10px] font-mono text-gray-300">
              {fn}
            </button>
          ))}
          <button onClick={() => logAction('🚨 DRILLER EMERGENCY STOP', 'text-red-400')}
            className="px-2 py-2 bg-red-500/15 border border-red-500/40 rounded text-[10px] font-mono text-red-400 font-bold">
            ESD
          </button>
        </div>
      </FeatureTile>

      <FeatureTile title="Drill Mode · Slide vs Rotate"
        action={{ label: `Toggle ${dyn.drill_mode === 'ROT' ? 'Slide' : 'Rotate'}`, onClick: () => logAction(`Switched to ${dyn.drill_mode === 'ROT' ? 'SLIDE' : 'ROT'} mode`, 'text-amber') }}>
        <div className="flex justify-center gap-2">
          <div className={`px-4 py-2 rounded font-mono text-xs ${dyn.drill_mode === 'ROT' ? 'bg-neon-green/20 text-neon-green ring-2 ring-neon-green' : 'bg-dark-700/40 text-gray-500'}`}>ROTATE</div>
          <div className={`px-4 py-2 rounded font-mono text-xs ${dyn.drill_mode === 'SLIDE' ? 'bg-amber-500/20 text-amber ring-2 ring-amber-500' : 'bg-dark-700/40 text-gray-500'}`}>SLIDE</div>
        </div>
      </FeatureTile>

      <FeatureTile title="ROP Walk · Moving Block (Last 60s)">
        <ROPWalk />
      </FeatureTile>
    </div>
  );
}

function ROPWalk() {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = 120;
    let t = 0, raf = 0, last = 0;
    const vals = Array.from({ length: 60 }, () => 8 + Math.random() * 14);
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, W, H);
      const blockX = ((t * 8) % W);
      ctx.fillStyle = '#00ff88';
      ctx.fillRect(0, H - 4, W, 4);
      const slope = vals[Math.floor((t * 0.5) % vals.length)] || 12;
      // wire
      ctx.strokeStyle = '#888'; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(blockX, 0); ctx.lineTo(blockX + slope * 1.5, H - 4); ctx.stroke();
      ctx.fillStyle = '#00ff88'; ctx.shadowColor = '#00ff88'; ctx.shadowBlur = 12;
      ctx.fillRect(blockX - 8, H / 2 - 12, 16, 24);
      ctx.fillStyle = '#fff'; ctx.font = '10px JetBrains Mono';
      ctx.fillText(`${slope.toFixed(1)} m/h`, blockX + 14, H / 2);
      ctx.shadowBlur = 0;
      t += 0.04; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);
  return <canvas ref={ref} className="w-full h-[120px] rounded bg-dark-900" />;
}

// ════════════════════════════════════════════════════════════════════════════
// DIVISION 4 · HSE & SAFETY (12 features)
// ════════════════════════════════════════════════════════════════════════════
function renderHSE(_r: any, hse: any, h2sDispRef: any, logAction: (m: string, t?: string) => void) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <FeatureTile title="Permit-to-Work · Open Queue"
        action={{ label: 'Approve First', onClick: () => logAction('PTW approved by ops supervisor', 'text-neon-green') }}>
        <div className="space-y-1.5">
          {(hse.work_permits || []).map((p: any) => (
            <div key={p.id} className="p-2 rounded bg-dark-700/40 flex justify-between items-center text-[11px] font-mono">
              <div>
                <div className="text-white">{p.type}</div>
                <div className="text-gray-500">{p.id} · {p.requested_by}</div>
              </div>
              <StatusBadge status={p.status === 'APPROVED' ? 'active' : p.status === 'PENDING' ? 'warning' : 'idle'} size="sm" />
            </div>
          ))}
        </div>
      </FeatureTile>

      <FeatureTile title="JSA Workflow · 4-Step"
        action={{ label: 'Sign-off Step 3', onClick: () => logAction('JSA control-verify signed-off', 'text-neon-blue') }}>
        <div className="space-y-1">
          {(hse.jsa_workflow || []).map((s: string, i: number) => (
            <div key={i} className="flex items-center gap-2 p-1.5 rounded bg-dark-700/40">
              <div className={`w-5 h-5 rounded-full grid place-items-center text-[10px] font-mono ${i < 2 ? 'bg-neon-green/30 text-neon-green' : 'bg-dark-700 text-gray-500'}`}>{i + 1}</div>
              <span className="text-[11px] font-mono text-white">{s}</span>
              {i === 2 && <StatusBadge status="warning" size="sm" />}
            </div>
          ))}
        </div>
      </FeatureTile>

      <FeatureTile title="H2S Cloud Dispersion · 2D Map">
        <canvas ref={h2sDispRef} className="w-full h-[200px] rounded bg-dark-900" />
        <p className="text-[10px] font-mono text-gray-500">live contour · wind vector rendered</p>
      </FeatureTile>

      <FeatureTile title="LEL · Methane Cloud %"
        action={{ label: 'Trigger Vent', onClick: () => logAction('Vent fan override activated', 'text-amber') }}>
        <div className="space-y-1">
          <div className="text-3xl font-bold text-white font-mono text-right">{hse.lel_plume_intensity?.toFixed(1) ?? 0}% <span className="text-base text-gray-500">LEL</span></div>
          <div className="h-4 bg-dark-700/40 rounded-full overflow-hidden">
            <div className="h-full rounded-full" style={{
              width: `${Math.min(100, ((hse.lel_plume_intensity ?? 0) / 5) * 100)}%`,
              background: `rgb(${(hse.lel_plume_intensity ?? 0) * 50}, ${200 - (hse.lel_plume_intensity ?? 0) * 30}, 50)`,
            }} />
          </div>
          <p className="text-[10px] font-mono text-gray-500">sensor: zone-3 · safe limit 10%</p>
        </div>
      </FeatureTile>

      <FeatureTile title="Confined Space · O₂ / CO / LEL">
        <div className="grid grid-cols-3 gap-2">
          <ConfBar label="O₂" value={hse.confined_space?.o2_pct ?? 20.9} max={25} min={18} unit="%" fmt={(v) => v.toFixed(1)} good={(v) => v >= 19 && v <= 23} />
          <ConfBar label="CO" value={hse.confined_space?.co_ppm ?? 5} max={50} min={0} unit="ppm" fmt={(v) => v.toFixed(0)} good={(v) => v <= 25} />
          <ConfBar label="LEL" value={hse.confined_space?.lel_pct ?? 1} max={10} min={0} unit="%" fmt={(v) => v.toFixed(1)} good={(v) => v < 5} />
        </div>
      </FeatureTile>

      <FeatureTile title="PPE Compliance · Crew %"
        action={{ label: 'Audit Crew', onClick: () => logAction('PPE audit scheduled', 'text-neon-purple') }}>
        <ResponsiveContainer width="100%" height={140}>
          <RadialBarChart innerRadius="60%" outerRadius="100%" data={[{ name: 'PPE', value: hse.ppe_compliance_pct ?? 85, fill: '#00d4ff' }]} startAngle={210} endAngle={-30}>
            <PolarAngleAxis type="number" domain={[0, 100]} tick={false} />
            <RadialBar background dataKey="value" cornerRadius={6} />
          </RadialBarChart>
        </ResponsiveContainer>
        <div className="text-center -mt-20 text-2xl font-bold text-white font-mono">{hse.ppe_compliance_pct ?? 0}%</div>
      </FeatureTile>

      <FeatureTile title="Near-Miss Ticker · Live">
        <div className="space-y-1">
          {(hse.near_misses || []).map((nm: any, i: number) => (
            <div key={i} className="p-1.5 rounded bg-dark-700/40">
              <div className="text-[9px] font-mono text-gray-500">{nm.time}</div>
              <div className="text-[11px] font-mono text-neon-orange">⚠ {nm.msg}</div>
            </div>
          ))}
        </div>
      </FeatureTile>

      <FeatureTile title="Stop Work Authority · 5 Cards">
        <div className="grid grid-cols-5 gap-1">
          {(hse.stop_work_authority || []).map((action: string) => (
            <button key={action} onClick={() => logAction(`🚨 SWA logged: ${action}`, 'text-red-400')}
              className="px-1 py-3 bg-red-500/10 hover:bg-red-500/25 border border-red-500/30 rounded text-[9px] font-mono text-red-400">
              {action}
            </button>
          ))}
        </div>
        <p className="text-[10px] font-mono text-gray-500 mt-2">"If in doubt, stop work."</p>
      </FeatureTile>

      <FeatureTile title="Muster Roll · Check-in">
        <div className="text-center">
          <div className="text-4xl font-bold text-white font-mono">
            {hse.muster_roll?.checked_in ?? 0}<span className="text-2xl text-gray-500">/{hse.muster_roll?.total ?? 0}</span>
          </div>
          <p className="text-[10px] font-mono text-gray-500">crew checked-in · {Math.round(((hse.muster_roll?.checked_in ?? 0) / (hse.muster_roll?.total ?? 1)) * 100)}% attendance</p>
        </div>
      </FeatureTile>

      <FeatureTile title="Emergency Drill Schedule">
        <div className="space-y-1.5">
          {(hse.drills || []).map((d: any) => (
            <div key={d.name} className="p-2 rounded bg-dark-700/40 flex justify-between items-center text-[11px] font-mono">
              <span className="text-white">{d.name}</span>
              <span className="text-neon-orange">{new Date(d.next_iso).toLocaleString()}</span>
            </div>
          ))}
        </div>
      </FeatureTile>

      <FeatureTile title="Well Control Status · SIL Rating">
        <div className="grid grid-cols-2 gap-3 items-center">
          <div className="text-5xl font-bold text-white font-mono text-center">{hse.sil_level}</div>
          <div className="text-[10px] font-mono text-gray-500 space-y-1">
            <div>· SIS integrity</div>
            <div>· Logs archived</div>
            <div>· Auto-isolation armed</div>
          </div>
        </div>
      </FeatureTile>

      <FeatureTile title="Bowtie Risk · Threats & Barriers">
        <BowtieGraph threats={hse.bowtie_threats || []} />
      </FeatureTile>
    </div>
  );
}

function ConfBar({ label, value, max, min, unit, fmt, good }: any) {
  const pct = Math.min(100, Math.max(0, ((value - min) / (max - min)) * 100));
  const isGood = good(value);
  return (
    <div className="bg-dark-700/40 rounded p-2 text-center">
      <div className={`text-lg font-bold font-mono ${isGood ? 'text-neon-green' : 'text-red-400'}`}>{fmt(value)}</div>
      <div className="text-[10px] font-mono text-gray-500">{label} ({unit})</div>
      <div className="h-1 bg-dark-700/40 rounded-full mt-1 overflow-hidden">
        <div className="h-full rounded-full" style={{ width: `${pct}%`, background: isGood ? '#00ff88' : '#ff006e' }} />
      </div>
    </div>
  );
}

function BowtieGraph({ threats }: { threats: string[] }) {
  return (
    <div className="text-[10px] font-mono">
      <div className="grid grid-cols-3 gap-2 items-center">
        <div className="space-y-1">
          {threats.slice(0, 3).map((t, i) => (
            <div key={i} className="p-2 rounded bg-red-500/10 border border-red-500/40 text-red-400">{t}</div>
          ))}
        </div>
        <div className="text-center">
          <div className="w-12 h-12 mx-auto rounded-full bg-amber-500/20 border-2 border-amber-500 grid place-items-center text-amber">
            <Shield className="w-6 h-6" />
          </div>
          <div className="mt-1 text-gray-500">TOP EVENT</div>
        </div>
        <div className="space-y-1">
          {threats.slice(0, 3).map((t, i) => (
            <div key={i} className="p-2 rounded bg-neon-green/10 border border-neon-green/40 text-neon-green">Recovery {i + 1}</div>
          ))}
        </div>
      </div>
    </div>
  );
}

// ════════════════════════════════════════════════════════════════════════════
// DIVISION 5 · PROCESS & SEPARATION (12 features)
// ════════════════════════════════════════════════════════════════════════════
function renderProcess(_r: any, prc: any, separatorRef: any, logAction: (m: string, t?: string) => void) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <FeatureTile title="3D Separator · Internal Cutaway"
        action={{ label: 'Adjust Dump', onClick: () => logAction('Dump valve opened 4s', 'text-neon-blue') }}>
        <canvas ref={separatorRef} className="w-full h-[180px] rounded bg-dark-900" />
        <p className="text-[10px] font-mono text-gray-500">water/oil/gas interface · animated bubbles</p>
      </FeatureTile>

      <FeatureTile title="Oil Treater · Thermocline & Emulsion Band">
        <div className="space-y-2">
          <div className="flex justify-between text-[11px] font-mono">
            <span className="text-gray-500">Thermocline</span>
            <span className="text-neon-orange">{prc.treater?.thermocline_f ?? 0}°F</span>
          </div>
          <div className="h-3 bg-gradient-to-r from-neon-green via-amber to-neon-pink rounded-full relative overflow-hidden">
            <div className="absolute -top-1 w-1 h-5 bg-white rounded shadow-[0_0_6px_#fff]"
              style={{ left: `${((prc.treater?.thermocline_f ?? 200) - 150) / 100 * 100}%` }} />
          </div>
          <div className="flex justify-between text-[11px] font-mono">
            <span className="text-gray-500">Emulsion Band</span>
            <span className="text-white">{prc.treater?.emulsion_band_pct ?? 0}%</span>
          </div>
          <div className="h-2 bg-dark-700/40 rounded-full overflow-hidden">
            <div className="h-full bg-purple rounded-full" style={{ width: `${prc.treater?.emulsion_band_pct ?? 0}%` }} />
          </div>
        </div>
      </FeatureTile>

      <FeatureTile title="Gas Compressor · Surge Margin">
        <CompressorCanvas />
        <div className="grid grid-cols-3 text-center mt-2">
          <div>
            <div className="text-lg font-bold text-white font-mono">{prc.compressor?.flow_mmscfd ?? 0}</div>
            <div className="text-[9px] font-mono text-gray-500">MMSCFD</div>
          </div>
          <div>
            <div className="text-lg font-bold text-white font-mono">{prc.compressor?.head_psi ?? 0}</div>
            <div className="text-[9px] font-mono text-gray-500">PSI</div>
          </div>
          <div>
            <div className={`text-lg font-bold font-mono ${(prc.compressor?.surge_margin_pct ?? 0) > 20 ? 'text-neon-green' : 'text-red-400'}`}>
              {prc.compressor?.surge_margin_pct ?? 0}%
            </div>
            <div className="text-[9px] font-mono text-gray-500">surge</div>
          </div>
        </div>
      </FeatureTile>

      <FeatureTile title="Heat Exchanger Network · 3 HX">
        <ResponsiveContainer width="100%" height={120}>
          <BarChart data={prc.hx_network || []}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="id" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Bar dataKey="t_in" fill="#ff006e" name="T_in" />
            <Bar dataKey="t_out" fill="#00d4ff" name="T_out" />
            <Legend wrapperStyle={{ fontSize: 9 }} />
          </BarChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Water Injection Pump · P/Q"
        action={{ label: 'Adjust Stroke', onClick: () => logAction('WIP stroke adjusted', 'text-cyber-400') }}>
        <ResponsiveContainer width="100%" height={130}>
          <ScatterChart>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="flow" name="flow" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis dataKey="discharge" name="psi" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip cursor={{ strokeDasharray: '3 3' }} contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Scatter data={[{ flow: prc.wip?.flow_gpm ?? 400, discharge: prc.wip?.discharge_psi ?? 2200 }]} fill="#00ff88" />
          </ScatterChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Salt Water Disposal Log">
        <ResponsiveContainer width="100%" height={120}>
          <LineChart data={prc.swd_logs || []}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="step" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Line type="stepAfter" dataKey="pressure_psi" stroke="#00d4ff" strokeWidth={2} />
          </LineChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Produced Water · 4-Stage Treatment">
        <div className="space-y-1.5">
          {(prc.water_treat_stages || []).map((s: any) => (
            <div key={s.stage} className="space-y-0.5">
              <div className="flex justify-between text-[11px] font-mono">
                <span className="text-white">{s.stage}</span>
                <span className="text-gray-400">{s.complete_pct}%</span>
              </div>
              <div className="h-1.5 bg-dark-700/40 rounded-full overflow-hidden">
                <div className="h-full rounded-full" style={{ width: `${s.complete_pct}%`, background: s.complete_pct > 80 ? '#00ff88' : s.complete_pct > 50 ? '#ffcc00' : '#ff006e' }} />
              </div>
            </div>
          ))}
        </div>
      </FeatureTile>

      <FeatureTile title="Gas Chromatograph · C1–C4+">
        <ResponsiveContainer width="100%" height={130}>
          <BarChart data={[
            { name: 'C1', v: prc.gc_fractions?.c1_pct ?? 0 },
            { name: 'C2', v: prc.gc_fractions?.c2_pct ?? 0 },
            { name: 'C3', v: prc.gc_fractions?.c3_pct ?? 0 },
            { name: 'C4+', v: prc.gc_fractions?.c4_plus_pct ?? 0 },
          ]}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="name" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Bar dataKey="v" fill={purple} radius={[3, 3, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="H2S Scavenger Pump · Stroke %"
        action={{ label: 'Increase Rate', onClick: () => logAction('H2S scavenger injection +5%', 'text-amber') }}>
        <div className="space-y-1">
          <div className="text-3xl font-bold text-white font-mono text-right">{prc.scavenger_stroke_pct ?? 0}<span className="text-base text-gray-500">%</span></div>
          <SyringeIcon pct={prc.scavenger_stroke_pct ?? 0} />
        </div>
      </FeatureTile>

      <FeatureTile title="LACT Custody Meter · Flow Today">
        <div className="bg-dark-700/40 rounded p-3 text-center">
          <div className="text-[10px] font-mono text-gray-500">CUSTODY TRANSFER</div>
          <div className="text-3xl font-bold text-neon-green font-mono">{(prc.lact_flow_bbl_today ?? 0).toLocaleString()}</div>
          <div className="text-[10px] font-mono text-gray-500">bbl · today</div>
        </div>
      </FeatureTile>

      <FeatureTile title="BSW Trend · 24h">
        <ResponsiveContainer width="100%" height={120}>
          <AreaChart data={(prc.bsw_pct_trend || []).map((v: number, i: number) => ({ h: i, bsw: v }))}>
            <defs>
              <linearGradient id="bswG" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#ff006e" stopOpacity={0.55} />
                <stop offset="100%" stopColor="#ff006e" stopOpacity={0.05} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="h" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Area type="monotone" dataKey="bsw" stroke="#ff006e" strokeWidth={2} fill="url(#bswG)" />
          </AreaChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Oil API Gravity · Live"
        action={{ label: 'Calibrate Probe', onClick: () => logAction('API gravity probe recalibrated', 'text-amber') }}>
        <div className="text-center">
          <div className="text-017xl text-4xl font-bold text-white font-mono">{prc.api_gravity ?? 38}<span className="text-base text-gray-500">°API</span></div>
          <p className="text-[10px] font-mono text-gray-500 mt-1">light crude · borderline medium</p>
        </div>
      </FeatureTile>
    </div>
  );
}

function CompressorCanvas() {
  const ref = useRef<HTMLCanvasElement>(null);
  useEffect(() => {
    const c = ref.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const W = c.width = c.offsetWidth; const H = c.height = 80;
    let t = 0, raf = 0;
    const draw = () => {
      ctx.fillStyle = '#020411'; ctx.fillRect(0, 0, W, H);
      const cx = W / 2, cy = H / 2;
      ctx.strokeStyle = '#00d4ff'; ctx.lineWidth = 2;
      ctx.beginPath(); ctx.arc(cx, cy, 24, 0, Math.PI * 2); ctx.stroke();
      for (let i = 0; i < 6; i++) {
        const ang = (i / 6) * Math.PI * 2 + t * 1.5;
        ctx.fillStyle = '#a855f7';
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.lineTo(cx + Math.cos(ang) * 20, cy + Math.sin(ang) * 20);
        ctx.lineTo(cx + Math.cos(ang + 0.5) * 18, cy + Math.sin(ang + 0.5) * 18);
        ctx.closePath(); ctx.fill();
      }
      ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(cx, cy, 5, 0, Math.PI * 2); ctx.fill();
      t += 0.04; raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, []);
  return <canvas ref={ref} className="w-full h-[80px] rounded bg-dark-900" />;
}

function SyringeIcon({ pct }: { pct: number }) {
  return (
    <div className="relative h-3 bg-dark-700/40 rounded-full overflow-hidden">
      <div className="h-full rounded-full transition-all" style={{ width: `${pct}%`, background: 'linear-gradient(90deg, #00d4ff, #a855f7)' }} />
      <div className="absolute right-0 top-0 bottom-0 w-2 bg-cyan-300/70" />
    </div>
  );
}

// ════════════════════════════════════════════════════════════════════════════
// DIVISION 6 · PRODUCTION & FLOWLINES (12 features)
// ════════════════════════════════════════════════════════════════════════════
function renderProduction(_r: any, prd: any, logAction: (m: string, t?: string) => void) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <FeatureTile title="Well Pad Layout · 9-Node Raster"
        action={{ label: 'Open Well', onClick: () => logAction('Op selected well pad: W-003', 'text-neon-blue') }}>
        <div className="grid grid-cols-3 gap-2">
          {(prd.well_pad || []).map((w: any) => (
            <button key={w.id} onClick={() => logAction(`Selected ${w.id} · ${w.icon}`, 'text-cyber-400')}
              className="p-2 bg-dark-700/40 hover:bg-cyber-500/30 border border-dark-500 hover:border-cyber-500/40 rounded text-[10px] font-mono">
              <div className="text-white">{w.id}</div>
              <div className={w.icon === 'drilling' ? 'text-neon-orange' : w.icon === 'inj' ? 'text-amber' : 'text-neon-green'}>{w.icon}</div>
            </button>
          ))}
        </div>
      </FeatureTile>

      <FeatureTile title="Flowline Pressure Network">
        <div className="space-y-1.5">
          {(prd.flowline_network || []).map((f: any, i: number) => (
            <div key={i} className="flex items-center gap-2 p-1.5 rounded bg-dark-700/40 text-[11px] font-mono">
              <span className="text-cyber-400 font-bold">{f.from}</span>
              <span className="text-gray-500">→⇒→</span>
              <span className="text-neon-orange font-bold">{f.to}</span>
              <span className="ml-auto text-white">{f.psi} psi</span>
            </div>
          ))}
        </div>
      </FeatureTile>

      <FeatureTile title="Smart Production Allocation"
        action={{ label: 'Reallocate', onClick: () => logAction('Production reallocation queued', 'text-neon-purple') }}>
        <ResponsiveContainer width="100%" height={120}>
          <BarChart data={Object.entries(prd.allocation || {}).map(([id, rate]) => ({ id, rate }))} layout="vertical">
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis type="number" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis dataKey="id" type="category" tick={{ fontSize: 9, fill: '#9ca3af' }} width={60} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Bar dataKey="rate" fill={green} radius={[0, 3, 3, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Artificial Lift · Per-Well">
        <div className="grid grid-cols-3 gap-2">
          {(prd.lift_status || []).map((l: any) => (
            <div key={l.id} className="p-2 rounded bg-dark-700/40 text-center text-[10px] font-mono">
              <div className="text-white">{l.id}</div>
              <div className="text-neon-purple">{l.type}</div>
            </div>
          ))}
        </div>
      </FeatureTile>

      <FeatureTile title="Group Production · Actual vs Target">
        <ResponsiveContainer width="100%" height={130}>
          <ComposedChart data={(prd.group_rate?.history || []).map((v: number, i: number) => ({ t: i, v }))}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="t" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <ReferenceLine y={prd.group_rate?.target_bopd ?? 5000} stroke="#ff006e" strokeDasharray="3 3" label={{ value: 'Target', fill: '#ff006e', fontSize: 9, position: 'right' }} />
            <Area type="monotone" dataKey="v" stroke="#00ff88" fill="#00ff8833" strokeWidth={2} />
          </ComposedChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Group Water Cut %">
        <ResponsiveContainer width="100%" height={120}>
          <PieChart>
            <Pie data={[{ name: 'Water', value: prd.water_cut_pct ?? 22 }, { name: 'Oil', value: 100 - (prd.water_cut_pct ?? 22) }]}
              dataKey="value" innerRadius={36} outerRadius={56} startAngle={90} endAngle={-270}>
              <Cell fill="#00d4ff" /><Cell fill="#00ff88" />
            </Pie>
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
          </PieChart>
        </ResponsiveContainer>
        <div className="text-center -mt-16 text-2xl font-bold text-white font-mono">{prd.water_cut_pct ?? 0}%</div>
      </FeatureTile>

      <FeatureTile title="Sand Management · Per Well">
        <ResponsiveContainer width="100%" height={120}>
          <BarChart data={(prd.sand_per_well_ppb || []).map((v: number, i: number) => ({ w: `W-00${i + 1}`, v }))}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="w" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Bar dataKey="v" fill={amber} radius={[3, 3, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Scale Buildup Risk · Trend">
        <ResponsiveContainer width="100%" height={120}>
          <LineChart data={(prd.scale_risk_trend || []).map((v: number, i: number) => ({ t: i, v }))}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="t" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis domain={[0, 0.5]} tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <ReferenceLine y={0.4} stroke="#ff006e" strokeDasharray="3 3" />
            <Line type="monotone" dataKey="v" stroke="#ffcc00" strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Paraffin Deposition Risk">
        <ResponsiveContainer width="100%" height={120}>
          <LineChart data={(prd.paraffin_risk_trend || []).map((v: number, i: number) => ({ t: i, v }))}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="t" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis domain={[0, 0.5]} tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <ReferenceLine y={0.35} stroke="#ff006e" strokeDasharray="3 3" />
            <Line type="monotone" dataKey="v" stroke="#a855f7" strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Nodal Analysis · IPR/OPR Curves">
        {(() => {
          const nodal = prd.nodal_analysis || { inflow_curve: [], outflow_curve: [], operating_point_bopd: 0 };
          const merged = (nodal.inflow_curve || []).map((d: any, i: number) => ({
            rate_bopd: d.rate_bopd, pwf_psi: d.pwf_psi,
            op_pwf: (nodal.outflow_curve || [])[i]?.pwf_psi ?? null,
          }));
          return (
            <ResponsiveContainer width="100%" height={130}>
              <LineChart data={merged}>
                <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
                <XAxis dataKey="rate_bopd" tick={{ fontSize: 9, fill: '#9ca3af' }} />
                <YAxis dataKey="pwf_psi" tick={{ fontSize: 9, fill: '#9ca3af' }} />
                <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
                <Line type="monotone" dataKey="pwf_psi" stroke="#00d4ff" strokeWidth={2} name="IPR" dot={false} />
                <Line type="monotone" dataKey="op_pwf" stroke="#ff006e" strokeWidth={2} name="OPR" dot={false} />
                <ReferenceLine x={nodal.operating_point_bopd ?? 0} stroke="#00ff88" strokeDasharray="3 3" label={{ value: `OP ${nodal.operating_point_bopd ?? 0} bopd`, fill: '#00ff88', fontSize: 9 }} />
              </LineChart>
            </ResponsiveContainer>
          );
        })()}
      </FeatureTile>

      <FeatureTile title="Decline Curve · 12-Month Forecast">
        <ResponsiveContainer width="100%" height={120}>
          <AreaChart data={(prd.forecast_12m || []).map((v: number, i: number) => ({ m: i, v }))}>
            <defs>
              <linearGradient id="fcstG" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#ff006e" stopOpacity={0.5} />
                <stop offset="100%" stopColor="#ff006e" stopOpacity={0.05} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="m" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Area type="monotone" dataKey="v" stroke="#ff006e" fill="url(#fcstG)" strokeDasharray="4 2" strokeWidth={2} />
          </AreaChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="CCTV Grid · Camera Status"
        action={{ label: 'Ping All', onClick: () => logAction('CCTV ping-all broadcast', 'text-cyber-400') }}>
        <div className="grid grid-cols-4 gap-1.5">
          {(prd.cctv_status || []).map((cam: any) => (
            <div key={cam.id} title={cam.id} className={`aspect-square rounded grid place-items-center text-[9px] font-mono ${cam.online ? 'bg-neon-green/20 border border-neon-green/40 text-neon-green' : 'bg-red-500/20 border border-red-500/40 text-red-400'}`}>
              {cam.online ? <Eye className="w-3 h-3" /> : <X className="w-3 h-3" />}
            </div>
          ))}
        </div>
      </FeatureTile>
    </div>
  );
}

// ════════════════════════════════════════════════════════════════════════════
// DIVISION 7 · LOGISTICS & CREW (12 features)
// ════════════════════════════════════════════════════════════════════════════
function renderLogistics(_r: any, log: any, logAction: (m: string, t?: string) => void) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <FeatureTile title="Vessels ETA · Live Countdown"
        action={{ label: 'Confirm Berth', onClick: () => logAction('Vessel berth confirmed', 'text-neon-green') }}>
        <div className="space-y-1.5">
          {(log.vessels || []).map((v: any) => (
            <div key={v.name} className="p-2 rounded bg-dark-700/40 flex justify-between items-center text-[11px] font-mono">
              <div>
                <div className="text-white">{v.name}</div>
                <div className="text-gray-500 text-[10px]">{v.vessel_type} · {v.cargo}</div>
              </div>
              <div className="text-right">
                <div className="text-neon-blue">{v.eta_min}m</div>
                <div className="text-[9px] text-gray-500">ETA</div>
              </div>
            </div>
          ))}
        </div>
      </FeatureTile>

      <FeatureTile title="Helicopter Board"
        action={{ label: 'Confirm Flight', onClick: () => logAction('Helicopter flight confirmed', 'text-cyber-400') }}>
        <div className="space-y-1.5">
          {(log.helicopters || []).map((h: any) => (
            <div key={h.flight} className="p-2 rounded bg-dark-700/40 text-[11px] font-mono">
              <div className="flex justify-between text-white"><span>{h.flight}</span><span className="text-neon-blue">{h.departs}</span></div>
              <div className="flex justify-between text-gray-500 text-[10px]"><span>From: {h.from}</span><span>{h.pax} pax</span></div>
            </div>
          ))}
        </div>
      </FeatureTile>

      <FeatureTile title="Crew on Rig · Live Count">
        <div className="text-center">
          <div className="text-5xl font-bold text-white font-mono">{log.crew_count ?? 0}</div>
          <div className="text-[10px] font-mono text-gray-500 mt-1">personnel currently on platform</div>
        </div>
      </FeatureTile>

      <FeatureTile title="Materials Inventory %">
        <div className="space-y-2">
          {Object.entries(log.inventory || {}).map(([k, v]) => (
            <div key={k} className="space-y-1">
              <div className="flex justify-between text-[11px] font-mono">
                <span className="text-gray-500 capitalize">{k.replace('_', ' ')}</span>
                <span className={`font-bold ${Number(v) > 50 ? 'text-neon-green' : 'text-amber'}`}>{Number(v)}%</span>
              </div>
              <div className="h-2 bg-dark-700/40 rounded-full overflow-hidden">
                <div className="h-full rounded-full" style={{ width: `${Number(v)}%`, background: Number(v) > 50 ? '#00ff88' : '#ffcc00' }} />
              </div>
            </div>
          ))}
        </div>
      </FeatureTile>

      <FeatureTile title="Hot Shot Routes">
        <div className="space-y-1.5">
          {(log.hot_shots || []).map((h: any) => (
            <div key={h.id} className="p-2 rounded bg-dark-700/40 flex justify-between text-[11px] font-mono">
              <span className="text-white">{h.id}</span>
              <span className="text-amber">→ {h.destination} · {h.etd_min}m</span>
            </div>
          ))}
          <p className="text-[10px] font-mono text-gray-500">live dispatch · 14 trucks in fleet</p>
        </div>
      </FeatureTile>

      <FeatureTile title="Weather 12-Hour Forecast">
        <ResponsiveContainer width="100%" height={130}>
          <ComposedChart data={log.weather_forecast || []}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="hour" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis yAxisId="left" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Bar yAxisId="left" dataKey="wind_kt" fill="#00d4ff" name="kt" />
            <Line yAxisId="right" type="monotone" dataKey="temp_f" stroke="#ff006e" name="°F" strokeWidth={2} />
            <Legend wrapperStyle={{ fontSize: 9 }} />
          </ComposedChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Catering · Expected vs Prepared">
        <div className="text-center">
          <div className="text-3xl font-bold text-white font-mono">{log.catering_meals?.prepared ?? 0}<span className="text-2xl text-gray-500">/{log.catering_meals?.expected ?? 0}</span></div>
          <div className="text-[10px] font-mono text-gray-500 mt-1">meals prepared today · expected crew</div>
        </div>
      </FeatureTile>

      <FeatureTile title="Waste Management %">
        <div className="grid grid-cols-3 gap-2">
          {Object.entries(log.waste_pct || {}).map(([k, v]) => (
            <div key={k} className="text-center bg-dark-700/40 rounded p-2">
              <div className={`text-lg font-bold font-mono ${Number(v) > 70 ? 'text-red-400' : 'text-neon-green'}`}>{Number(v)}%</div>
              <div className="text-[10px] font-mono text-gray-500">{k.replace('_', '-').toUpperCase()}</div>
              <div className="h-1 mt-1 bg-dark-700/40 rounded-full overflow-hidden">
                <div className="h-full rounded-full" style={{ width: `${Number(v)}%`, background: Number(v) > 70 ? '#ff006e' : '#00ff88' }} />
              </div>
            </div>
          ))}
        </div>
      </FeatureTile>

      <FeatureTile title="VSAT Latency (ms) · Live">
        <div className="text-center">
          <div className="text-4xl font-bold text-white font-mono">{log.latency_ms_vsat ?? 540}<span className="text-base text-gray-500">ms</span></div>
          <p className="text-[10px] font-mono text-gray-500">sat link · cell backup armed</p>
        </div>
      </FeatureTile>

      <FeatureTile title="Internet Bandwidth · Sparkline">
        <ResponsiveContainer width="100%" height={120}>
          <LineChart data={(log.bandwidth_mbps_spark || []).map((v: number, i: number) => ({ t: i, v }))}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="t" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis domain={[0, 50]} tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Line type="monotone" dataKey="v" stroke="#00d4ff" strokeWidth={1.5} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Mailroom Activity">
        <div className="text-center">
          <div className="text-4xl font-bold text-white font-mono">{log.mail_deliveries_today ?? 0}</div>
          <div className="text-[10px] font-mono text-gray-500">deliveries today</div>
        </div>
      </FeatureTile>

      <FeatureTile title="Operation Recordings"
        action={{ label: 'Record Flag', onClick: () => logAction('Operation recording flagged', 'text-red-400') }}>
        <div className="space-y-1">
          {(log.recordings || []).map((rec: any) => (
            <div key={rec.id} className="flex justify-between p-2 rounded bg-dark-700/40 text-[11px] font-mono">
              <span className="text-white">{rec.id}</span>
              <span className="text-gray-500">{rec.duration_min}m</span>
              <StatusBadge status={rec.active ? 'active' : 'idle'} size="sm" />
            </div>
          ))}
        </div>
      </FeatureTile>
    </div>
  );
}

// ════════════════════════════════════════════════════════════════════════════
// DIVISION 8 · AI CONTROL — Future Forward (16 features incl. 50-Year Vision)
// ════════════════════════════════════════════════════════════════════════════
function renderAI(_r: any, ai: any, sandbox: any, setSandbox: any, logAction: (m: string, t?: string) => void) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
      <FeatureTile title="Bit Failure Predict · ML Hours Remaining"
        action={{ label: 'Replace Now', onClick: () => logAction('Bit replacement queued', 'text-amber') }}>
        <div className="text-center">
          <div className="text-4xl font-bold text-white font-mono">{ai.bit_rem_hrs_predicted ?? 0}<span className="text-base text-gray-500">h</span></div>
          <p className="text-[10px] font-mono text-gray-500">ML model v3.4 · RUL prediction</p>
        </div>
      </FeatureTile>

      <FeatureTile title="Auto-Driller Suggestion"
        action={{ label: 'Apply Recommendation', onClick: () => logAction('Auto-driller rec applied · WOB & RPM updated', 'text-neon-blue') }}>
        <div className="space-y-2">
          <div className="flex justify-between text-[12px] font-mono">
            <span className="text-gray-500">ΔWOB</span>
            <span className={ai.auto_driller?.dWOB_klb >= 0 ? 'text-neon-green' : 'text-red-400'}>
              {ai.auto_driller?.dWOB_klb >= 0 ? '+' : ''}{ai.auto_driller?.dWOB_klb?.toFixed(1)} klb
            </span>
          </div>
          <div className="flex justify-between text-[12px] font-mono">
            <span className="text-gray-500">ΔRPM</span>
            <span className={ai.auto_driller?.dRPM >= 0 ? 'text-neon-green' : 'text-red-400'}>
              {ai.auto_driller?.dRPM >= 0 ? '+' : ''}{ai.auto_driller?.dRPM?.toFixed(0)}
            </span>
          </div>
          <div className="flex justify-between text-[12px] font-mono">
            <span className="text-gray-500">Confidence</span>
            <span className="text-white">{(ai.auto_driller?.confidence * 100 ?? 0).toFixed(1)}%</span>
          </div>
        </div>
      </FeatureTile>

      <FeatureTile title="Efficiency · You vs Offset Wells">
        <div className="space-y-1.5">
          <div className="flex items-center gap-2">
            <span className="text-[11px] font-mono text-white w-24">You</span>
            <div className="flex-1 h-3 bg-dark-700/40 rounded-full overflow-hidden">
              <div className="h-full bg-gradient-to-r from-neon-blue to-neon-green rounded-full" style={{ width: `${ai.efficiency_vs_offset?.you ?? 0}%` }} />
            </div>
            <span className="text-[11px] font-mono text-white w-12">{ai.efficiency_vs_offset?.you ?? 0}%</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-[11px] font-mono text-gray-500 w-24">Offset</span>
            <div className="flex-1 h-3 bg-dark-700/40 rounded-full overflow-hidden">
              <div className="h-full bg-purple/60 rounded-full" style={{ width: `${ai.efficiency_vs_offset?.offset_avg ?? 0}%` }} />
            </div>
            <span className="text-[11px] font-mono text-gray-500 w-12">{ai.efficiency_vs_offset?.offset_avg ?? 0}%</span>
          </div>
        </div>
      </FeatureTile>

      <FeatureTile title="Anomaly Score · 60-Sensor Heat Strip">
        <div className="flex h-8 gap-0.5 rounded">
          {(ai.anomaly_scores || []).map((s: number, i: number) => (
            <div key={i} className="flex-1" style={{ background: `rgb(${s * 255}, ${(1 - s) * 200}, 80)`, opacity: 0.4 + s * 0.6 }} title={`Sensor ${i + 1}: ${s.toFixed(2)}`} />
          ))}
        </div>
        <p className="text-[10px] font-mono text-gray-500 mt-1">60 monitored streams · live</p>
      </FeatureTile>

      <FeatureTile title="Digital Twin Drift · Δ Real vs Sim">
        <ResponsiveContainer width="100%" height={120}>
          <LineChart data={ai.digital_twin_drift || []}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="t" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <ReferenceLine y={2} stroke="#ff006e" strokeDasharray="3 3" label={{ value: 'Recalib', fill: '#ff006e', fontSize: 9 }} />
            <Line type="monotone" dataKey="delta_mm" stroke="#00ff88" strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Closed-Loop Auto Choke · Position %"
        action={{ label: 'Manual Override', onClick: () => logAction('Auto-choke manual override engaged', 'text-amber') }}>
        <div className="text-center">
          <div className="relative w-24 h-12 mx-auto overflow-hidden">
            <div className="absolute inset-x-0 bottom-0 top-1/2 border-t border-dark-500 bg-dark-700/40 rounded-b-full" />
            <div className="absolute left-1/2 bottom-0 w-1 h-12 bg-amber -translate-x-1/2 origin-bottom" style={{ transform: `translateX(-50%) rotate(${(ai.auto_choke_pos_pct ?? 0) * 1.8 - 90}deg)` }} />
            <div className="absolute left-1/2 bottom-0 w-3 h-3 bg-amber rounded-full -translate-x-1/2 translate-y-1/2 shadow-[0_0_8px_#ff8800]" />
          </div>
          <div className="text-3xl font-bold text-white font-mono mt-2">{ai.auto_choke_pos_pct ?? 0}<span className="text-base text-gray-500">%</span></div>
        </div>
      </FeatureTile>

      <FeatureTile title="RL Training · Reward Curve">
        <ResponsiveContainer width="100" height={120}>
          <LineChart data={(ai.rl_rewards || []).map((v: number, i: number) => ({ t: i, v }))}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="t" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis domain={[0, 1]} tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Line type="monotone" dataKey="v" stroke="#a855f7" strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Forecast · 7-Day Fan">
        <ResponsiveContainer width="100%" height={130}>
          <AreaChart data={ai.forecast_7d_fan || []}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="day" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Area type="monotone" dataKey="high" stroke="#00d4ff" fill="transparent" strokeWidth={1} strokeDasharray="3 2" />
            <Area type="monotone" dataKey="low" stroke="#00d4ff" fill="transparent" strokeWidth={1} strokeDasharray="3 2" />
            <Line type="monotone" dataKey="mean" stroke="#00ff88" strokeWidth={2.5} dot={{ r: 3 }} />
          </AreaChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="Failure Mode Library">
        <div className="space-y-1 text-[11px] font-mono">
          {(ai.failures || []).map((f: string, i: number) => (
            <div key={i} className="px-2 py-1 rounded bg-dark-700/40 text-neon-orange">⚠ {f}</div>
          ))}
        </div>
      </FeatureTile>

      <FeatureTile title="What-If Sandbox · Sliders">
        <div className="space-y-2">
          {([
            { k: 'wob', label: 'WOB', min: 4, max: 30, unit: 'klb' },
            { k: 'rpm', label: 'RPM', min: 60, max: 220, unit: '' },
            { k: 'flow', label: 'Flow', min: 200, max: 900, unit: 'gpm' },
            { k: 'wt', label: 'Mud Wt', min: 9.0, max: 14.0, unit: 'ppg' },
          ] as const).map((s: any) => (
            <div key={s.k}>
              <div className="flex justify-between text-[10px] font-mono">
                <span className="text-gray-500">{s.label}</span>
                <span className="text-white">{Number(sandbox[s.k]).toFixed(s.k === 'wt' ? 1 : 0)} {s.unit}</span>
              </div>
              <input type="range" min={s.min} max={s.max} step={s.k === 'wt' ? 0.1 : 1} value={sandbox[s.k]}
                onChange={(e) => setSandbox({ ...sandbox, [s.k]: Number(e.target.value) })}
                className="w-full accent-cyan-500" />
            </div>
          ))}
          <div className="border-t border-dark-500 pt-2 mt-2 text-center">
            <div className="text-[10px] font-mono text-gray-500">SIMULATED ROP</div>
            <div className="text-3xl font-bold text-neon-green font-mono">
              {(sandbox.wob * sandbox.flow * 0.04 + sandbox.rpm * 0.05 + (14 - sandbox.wt) * 0.5).toFixed(1)}<span className="text-base text-gray-500"> m/h</span>
            </div>
          </div>
        </div>
      </FeatureTile>

      <FeatureTile title="Recommendation Inbox"
        action={{ label: 'Accept All', onClick: () => logAction('Accepted all pending AI recommendations', 'text-neon-green') }}>
        <div className="space-y-1.5">
          {(ai.inbox || []).map((rec: any) => (
            <div key={rec.id} className="p-2 rounded bg-dark-700/40 text-[10px] font-mono">
              <div className="flex justify-between mb-1">
                <span className="text-amber">{rec.id}</span>
                <span className="text-neon-green">{(rec.confidence * 100).toFixed(0)}%</span>
              </div>
              <div className="text-white">{rec.title}</div>
              <div className="flex gap-1 mt-1">
                <button onClick={() => logAction(`Accept ${rec.id}`, 'text-neon-green')} className="flex-1 px-1 py-0.5 bg-neon-green/15 text-neon-green rounded text-[9px]">✓ Accept</button>
                <button onClick={() => logAction(`Dismiss ${rec.id}`, 'text-red-400')} className="flex-1 px-1 py-0.5 bg-red-500/15 text-red-400 rounded text-[9px]">✗ Dismiss</button>
              </div>
            </div>
          ))}
        </div>
      </FeatureTile>

      <FeatureTile title="Operator Trust Score · Human × AI">
        <div className="space-y-2">
          <div className="text-3xl font-bold text-white font-mono text-center">{ai.operator_trust_pct ?? 0}<span className="text-base text-gray-500">%</span></div>
          <div className="h-3 bg-dark-700/40 rounded-full overflow-hidden">
            <div className="h-full rounded-full" style={{ width: `${ai.operator_trust_pct ?? 0}%`, background: 'linear-gradient(90deg, #ff006e, #00d4ff)' }} />
          </div>
          <p className="text-[10px] font-mono text-gray-500">based on accept-rate × overridden recs</p>
        </div>
      </FeatureTile>

      <FeatureTile title="Explainability · SHAP Feature Impact"
        action={{ label: 'Refresh SHAP', onClick: () => logAction('SHAP explainability recomputed', 'text-amber') }}>
        <ResponsiveContainer width="100%" height={130}>
          <BarChart data={ai.shap_values || []} layout="vertical">
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis type="number" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis dataKey="feature" type="category" tick={{ fontSize: 9, fill: '#9ca3af' }} width={70} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <Bar dataKey="impact">
              {(ai.shap_values || []).map((s: any, i: number) => (
                <Cell key={i} fill={s.impact > 0 ? '#00ff88' : '#ff006e'} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="RL Feedback Counter · Accept/Reject">
        <div className="grid grid-cols-2 gap-2">
          {(Object.entries(ai.rl_feedback || {}) as [string, number][]).map(([k, v]) => (
            <button key={k} onClick={() => logAction(`Recorded ${k}`, k === 'accepts' ? 'text-neon-green' : 'text-red-400')}
              className={`p-3 rounded text-center ${k === 'accepts' ? 'bg-neon-green/15 hover:bg-neon-green/25' : 'bg-red-500/15 hover:bg-red-500/25'} border border-dark-500`}>
              <div className={`text-2xl font-bold font-mono ${k === 'accepts' ? 'text-neon-green' : 'text-red-400'}`}>{v}</div>
              <div className="text-[10px] font-mono text-gray-500 uppercase">{k}</div>
            </button>
          ))}
        </div>
      </FeatureTile>

      <FeatureTile title="Carbon Intensity Forecast · 20-Year Net-Zero">
        <ResponsiveContainer width="100%" height={130}>
          <LineChart data={ai.carbon_forecast_glidepath || []}>
            <CartesianGrid strokeDasharray="2 2" stroke="#1c2640" />
            <XAxis dataKey="year" tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <YAxis tick={{ fontSize: 9, fill: '#9ca3af' }} />
            <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
            <ReferenceLine y={2} stroke="#00ff88" strokeDasharray="3 3" label={{ value: 'Net Zero', fill: '#00ff88', fontSize: 9 }} />
            <Line type="monotone" dataKey="kg_co2_boe" stroke="#00ff88" strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </FeatureTile>

      <FeatureTile title="🛰️ 50-Year Vision · Long-Horizon Milestones"
        action={{ label: 'Scroll Timeline', onClick: () => logAction('Long-horizon vision timeline opened', 'text-purple') }}>
        <div className="relative pl-4 space-y-2 border-l-2 border-purple/40">
          {(ai.vision_50y || []).map((v: any) => (
            <div key={v.year} className="relative">
              <div className="absolute -left-[19px] top-1 w-3 h-3 bg-purple rounded-full border-2 border-dark-900" />
              <div className="text-[11px] font-mono text-purple font-bold">{v.year}</div>
              <div className="text-[10px] font-mono text-gray-300">{v.milestone}</div>
            </div>
          ))}
        </div>
      </FeatureTile>
    </div>
  );
}

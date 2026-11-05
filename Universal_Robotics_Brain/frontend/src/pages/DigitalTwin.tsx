import { useState, useRef, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Box, RefreshCw, Play, Pause, RotateCcw, AlertTriangle, CheckCircle,
  XCircle, TrendingDown, TrendingUp, Clock, Zap, Eye, Maximize2,
  ChevronDown, ArrowRight, Activity,  Thermometer, BatteryCharging, Beaker, Gauge
} from 'lucide-react';
import {
  LineChart, Line, AreaChart, Area, BarChart, Bar,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer
} from 'recharts';
import { API } from '../api/client';
import StatusBadge from '../components/StatusBadge';

interface DriftData {
  timestamp: number;
  positionDrift: number;
  orientationDrift: number;
  totalDrift: number;
}

interface JointState {
  name: string;
  simulated: number;
  real: number;
  drift: number;
}

export default function DigitalTwin() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const simCanvasRef = useRef<HTMLCanvasElement>(null);
  const [domain, setDomain] = useState('robotics');
  const [entityId, setEntityId] = useState('robot-001');
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [isPlaying, setIsPlaying] = useState(true);
  const [showSideBySide, setShowSideBySide] = useState(false);
  const [driftHistory, setDriftHistory] = useState<DriftData[]>([]);
  const [driftThreshold, setDriftThreshold] = useState(5);
  const [jointStates, setJointStates] = useState<JointState[]>([
    { name: 'Joint 1', simulated: 0, real: 0, drift: 0 },
    { name: 'Joint 2', simulated: 0, real: 0, drift: 0 },
    { name: 'Joint 3', simulated: 0, real: 0, drift: 0 },
    { name: 'Joint 4', simulated: 0, real: 0, drift: 0 },
    { name: 'Joint 5', simulated: 0, real: 0, drift: 0 },
    { name: 'Joint 6', simulated: 0, real: 0, drift: 0 },
  ]);
  const [driftAlert, setDriftAlert] = useState(false);
  const [timeScrubber, setTimeScrubber] = useState(100);
  const [isScrubbing, setIsScrubbing] = useState(false);
  const historyRef = useRef<{ joints: JointState[]; timestamp: number }[]>([]);
  const animRef = useRef<number>(0);
  const timeRef = useRef(0);

  // ── Physics Simulation State ─────────────────────────────────────────
  const physicsCanvasRef = useRef<HTMLCanvasElement>(null);
  const physicsAnimRef = useRef<number>(0);
  const physicsBodiesRef = useRef<Array<{ id: number; x: number; y: number; vx: number; vy: number; mass: number; radius: number; lastHit: string; color: string }>>([
    { id: 0, x: 60,  y: 50,  vx: 1.4, vy: 0.6, mass: 1.2, radius: 8,  lastHit: 'wall',  color: '#00d4ff' },
    { id: 1, x: 150, y: 30,  vx: -1.0, vy: 1.1, mass: 2.5, radius: 12, lastHit: '',     color: '#00ff88' },
    { id: 2, x: 240, y: 70,  vx: 0.8, vy: -0.5, mass: 3.1, radius: 14, lastHit: '',     color: '#a855f7' },
    { id: 3, x: 90,  y: 90,  vx: -0.7, vy: -0.8, mass: 1.7, radius: 10, lastHit: 'wall', color: '#ff8800' },
    { id: 4, x: 200, y: 60,  vx: 1.2, vy: 0.4, mass: 4.4, radius: 16, lastHit: '',     color: '#ff006e' },
  ]);
  const [physicsMetrics, setPhysicsMetrics] = useState({ ke: 0, pe: 0, momentum: 0, bodiesActive: 5 });

  // ── Energy Modeling State ────────────────────────────────────────────
  const seedSoc = Array.from({ length: 40 }, (_, i) => ({ tick: i, soc: +(Math.max(20, 100 - i * 1.5 + Math.random() * 4)).toFixed(1) }));
  const initialSoc = seedSoc[seedSoc.length - 1]?.soc ?? 47;
  const [socHistory, setSocHistory] = useState<{ tick: number; soc: number }[]>(seedSoc);
  const [batteryStats, setBatteryStats] = useState({ health: 96, cycles: 412, soc: initialSoc, drawTotal: initialSoc });
  const [powerSubsystems, setPowerSubsystems] = useState({ motors: 34, sensors: 6, compute: 14, comm: 3 });

  // ── Thermal State ────────────────────────────────────────────────────
  const thermalCanvasRef = useRef<HTMLCanvasElement>(null);
  const [jointTemps, setJointTemps] = useState<number[]>(Array(6).fill(0).map(() => 30 + Math.random() * 25));
  const [thermalHistory, setThermalHistory] = useState<{ tick: number; [k: string]: number }[]>([]);
  const [cooling, setCooling] = useState({ fanRpm: 2400, coolantLpm: 1.2 });
  const [thermalAlert, setThermalAlert] = useState(false);

  useEffect(() => {
    const interval = setInterval(() => {
      const newJoints = jointStates.map(j => {
        const simulated = Math.sin(timeRef.current * 0.5) * 180 + (Math.random() - 0.5) * 10;
        const real = simulated + (Math.random() - 0.5) * 3;
        const drift = Math.abs(simulated - real);
        return { ...j, simulated, real, drift };
      });
      setJointStates(newJoints);

      const totalDrift = newJoints.reduce((sum, j) => sum + j.drift, 0) / newJoints.length;
      const newDriftData: DriftData = {
        timestamp: Date.now(),
        positionDrift: totalDrift * 0.8,
        orientationDrift: totalDrift * 0.6,
        totalDrift,
      };
      setDriftHistory(prev => [...prev.slice(-100), newDriftData]);

      if (totalDrift > driftThreshold) {
        setDriftAlert(true);
      } else {
        setDriftAlert(false);
      }

      if (!isScrubbing) {
        historyRef.current.push({ joints: newJoints, timestamp: Date.now() });
        if (historyRef.current.length > 200) historyRef.current.shift();
      }
    }, 1000);
    return () => clearInterval(interval);
  }, [driftThreshold, isScrubbing, jointStates]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    canvas.width = canvas.offsetWidth * 2;
    canvas.height = canvas.offsetHeight * 2;
    ctx.scale(2, 2);
    const w = canvas.offsetWidth;
    const h = canvas.offsetHeight;

    const cx = w / 2;
    const cy = h / 2;

    const animate = () => {
      timeRef.current += 0.03;
      ctx.clearRect(0, 0, w, h);

      // Grid
      ctx.strokeStyle = 'rgba(41, 139, 255, 0.06)';
      ctx.lineWidth = 0.5;
      for (let x = 0; x < w; x += 25) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke(); }
      for (let y = 0; y < h; y += 25) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke(); }

      // 3D Robot arm visualization
      const segments = [
        { len: 60, angle: Math.sin(timeRef.current * 0.5) * 0.3 },
        { len: 50, angle: Math.sin(timeRef.current * 0.7 + 1) * 0.5 },
        { len: 40, angle: Math.sin(timeRef.current * 0.9 + 2) * 0.4 },
        { len: 30, angle: Math.sin(timeRef.current * 1.1 + 3) * 0.6 },
      ];

      let px = cx;
      let py = cy + 80;
      let totalAngle = -Math.PI / 2;

      // Base
      ctx.beginPath();
      ctx.ellipse(px, py + 10, 30, 8, 0, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(0, 212, 255, 0.2)';
      ctx.fill();
      ctx.strokeStyle = '#00d4ff';
      ctx.lineWidth = 2;
      ctx.stroke();

      // Ghost trail (last 5 positions)
      if (driftHistory.length > 5) {
        ctx.strokeStyle = 'rgba(0, 212, 255, 0.1)';
        ctx.lineWidth = 1;
        ctx.setLineDash([5, 5]);
        for (let i = Math.max(0, driftHistory.length - 5); i < driftHistory.length; i++) {
          const ghostOffset = (driftHistory.length - i) * 2;
          ctx.beginPath();
          ctx.moveTo(cx - ghostOffset, cy + 80);
          ctx.lineTo(cx + ghostOffset, cy - 40);
          ctx.stroke();
        }
        ctx.setLineDash([]);
      }

      segments.forEach((seg, i) => {
        totalAngle += seg.angle;
        const nx = px + Math.cos(totalAngle) * seg.len;
        const ny = py + Math.sin(totalAngle) * seg.len;

        // Drift visualization - show simulated vs real
        const driftColor = jointStates[i]?.drift > driftThreshold ? '#ff0000' : '#00ff88';

        ctx.beginPath();
        ctx.moveTo(px, py);
        ctx.lineTo(nx, ny);
        ctx.strokeStyle = i % 2 === 0 ? '#00d4ff' : '#00ff88';
        ctx.lineWidth = 4 - i * 0.5;
        ctx.stroke();

        // Drift indicator
        if (jointStates[i]) {
          ctx.beginPath();
          ctx.arc(px, py, 4, 0, Math.PI * 2);
          ctx.fillStyle = driftColor;
          ctx.fill();
        }

        px = nx;
        py = ny;
      });

      // End effector
      ctx.beginPath();
      ctx.arc(px, py, 6, 0, Math.PI * 2);
      ctx.fillStyle = driftAlert ? '#ff0000' : '#ff006e';
      ctx.fill();
      ctx.beginPath();
      ctx.arc(px, py, 12, 0, Math.PI * 2);
      ctx.strokeStyle = driftAlert ? 'rgba(255, 0, 0, 0.5)' : 'rgba(255, 0, 110, 0.3)';
      ctx.lineWidth = 1;
      ctx.stroke();

      // Data flow particles
      for (let i = 0; i < 5; i++) {
        const angle = timeRef.current * 2 + i * Math.PI * 2 / 5;
        const r = 120 + Math.sin(timeRef.current + i) * 20;
        const px2 = cx + Math.cos(angle) * r;
        const py2 = cy + Math.sin(angle) * r;
        ctx.beginPath();
        ctx.arc(px2, py2, 2, 0, Math.PI * 2);
        ctx.fillStyle = `hsl(${180 + i * 30}, 100%, 60%)`;
        ctx.fill();
      }

      // Labels
      ctx.fillStyle = '#6b7280';
      ctx.font = '10px JetBrains Mono';
      ctx.fillText(`Digital Twin: ${entityId}`, 10, 20);
      ctx.fillText(`Domain: ${domain}`, 10, 35);
      ctx.fillText(`Sync: Real-time`, 10, 50);
      ctx.fillText(`Drift: ${(jointStates.reduce((sum, j) => sum + j.drift, 0) / jointStates.length).toFixed(2)}mm`, 10, 65);
      ctx.fillText(`FPS: 60`, w - 60, 20);

      if (driftAlert) {
        ctx.fillStyle = '#ff0000';
        ctx.font = 'bold 12px JetBrains Mono';
        ctx.fillText('⚠ DRIFT ALERT', w - 100, 40);
      }

      animRef.current = requestAnimationFrame(animate);
    };

    animate();
    return () => cancelAnimationFrame(animRef.current);
  }, [domain, entityId, driftThreshold, driftAlert, jointStates, driftHistory]);

  useEffect(() => {
    if (showSideBySide && simCanvasRef.current) {
      const canvas = simCanvasRef.current;
      const ctx = canvas.getContext('2d');
      if (!ctx) return;
      canvas.width = canvas.offsetWidth * 2;
      canvas.height = canvas.offsetHeight * 2;
      ctx.scale(2, 2);
      const w = canvas.offsetWidth;
      const h = canvas.offsetHeight;

      const cx = w / 2;
      const cy = h / 2;
      let time = 0;

      const animateSim = () => {
        time += 0.03;
        ctx.clearRect(0, 0, w, h);

        ctx.strokeStyle = 'rgba(168, 85, 247, 0.06)';
        ctx.lineWidth = 0.5;
        for (let x = 0; x < w; x += 25) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke(); }
        for (let y = 0; y < h; y += 25) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke(); }

        const segments = [
          { len: 60, angle: Math.sin(time * 0.5) * 0.3 },
          { len: 50, angle: Math.sin(time * 0.7 + 1) * 0.5 },
          { len: 40, angle: Math.sin(time * 0.9 + 2) * 0.4 },
          { len: 30, angle: Math.sin(time * 1.1 + 3) * 0.6 },
        ];

        let px = cx;
        let py = cy + 80;
        let totalAngle = -Math.PI / 2;

        ctx.beginPath();
        ctx.ellipse(px, py + 10, 30, 8, 0, 0, Math.PI * 2);
        ctx.fillStyle = 'rgba(168, 85, 247, 0.2)';
        ctx.fill();
        ctx.strokeStyle = '#a855f7';
        ctx.lineWidth = 2;
        ctx.stroke();

        segments.forEach((seg, i) => {
          totalAngle += seg.angle;
          const nx = px + Math.cos(totalAngle) * seg.len;
          const ny = py + Math.sin(totalAngle) * seg.len;

          ctx.beginPath();
          ctx.moveTo(px, py);
          ctx.lineTo(nx, ny);
          ctx.strokeStyle = i % 2 === 0 ? '#a855f7' : '#f472b6';
          ctx.lineWidth = 4 - i * 0.5;
          ctx.stroke();

          ctx.beginPath();
          ctx.arc(px, py, 4, 0, Math.PI * 2);
          ctx.fillStyle = '#f472b6';
          ctx.fill();

          px = nx;
          py = ny;
        });

        ctx.beginPath();
        ctx.arc(px, py, 6, 0, Math.PI * 2);
        ctx.fillStyle = '#f472b6';
        ctx.fill();

        ctx.fillStyle = '#6b7280';
        ctx.font = '10px JetBrains Mono';
        ctx.fillText('Simulated Twin', 10, 20);
        ctx.fillText(`Latency: ${Math.floor(5 + Math.random() * 20)}ms`, 10, 35);

        requestAnimationFrame(animateSim);
      };
      const id = requestAnimationFrame(animateSim);
      return () => cancelAnimationFrame(id);
    }
  }, [showSideBySide]);

  // ─── Physics Simulation Effect (60fps rigid bodies) ─────────────────
  useEffect(() => {
    const c = physicsCanvasRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    const cssW = c.clientWidth || 300, cssH = c.clientHeight || 180;
    c.width = cssW * dpr; c.height = cssH * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const G = 0.18;          // gravity px/f²
    const RESTITUTION = 0.72;
    const FRICTION = 0.985;
    const BOX_W = cssW, BOX_H = cssH;

    const tickNow = () => {
      ctx.clearRect(0, 0, BOX_W, BOX_H);
      // Floor + side walls
      ctx.strokeStyle = 'rgba(0, 212, 255, 0.4)'; ctx.lineWidth = 1;
      ctx.strokeRect(1, 1, BOX_W - 2, BOX_H - 2);

      const bodies = physicsBodiesRef.current;
      // apply gravity + integrate
      for (const b of bodies) {
        b.vy += G;
        b.vx *= FRICTION; b.vy *= FRICTION;
        b.x += b.vx; b.y += b.vy;
        // floor
        if (b.y + b.radius > BOX_H - 4) {
          b.y = BOX_H - 4 - b.radius;
          b.vy = -b.vy * RESTITUTION;
          b.vx *= 0.96;
          b.lastHit = 'floor';
        }
        if (b.x + b.radius > BOX_W - 4) { b.x = BOX_W - 4 - b.radius; b.vx = -b.vx * RESTITUTION; b.lastHit = 'wall'; }
        if (b.x - b.radius < 4)          { b.x = 4 + b.radius;          b.vx = -b.vx * RESTITUTION; b.lastHit = 'wall'; }
        if (b.y - b.radius < 4)          { b.y = 4 + b.radius;          b.vy = -b.vy * RESTITUTION; }
      }
      // pairwise collisions (elastic)
      for (let i = 0; i < bodies.length; i++) {
        for (let j = i + 1; j < bodies.length; j++) {
          const a = bodies[i], b = bodies[j];
          const dx = b.x - a.x, dy = b.y - a.y;
          const dist = Math.sqrt(dx*dx + dy*dy);
          const minDist = a.radius + b.radius;
          if (dist < minDist && dist > 0) {
            const nx = dx / dist, ny = dy / dist;
            const overlap = (minDist - dist) / 2;
            a.x -= nx * overlap; a.y -= ny * overlap;
            b.x += nx * overlap; b.y += ny * overlap;
            const rvx = b.vx - a.vx, rvy = b.vy - a.vy;
            const vAlong = rvx * nx + rvy * ny;
            if (vAlong < 0) {
              const j2 = -(1 + RESTITUTION) * vAlong / (1 / a.mass + 1 / b.mass);
              const ix = j2 * nx, iy = j2 * ny;
              a.vx -= ix / a.mass; a.vy -= iy / a.mass;
              b.vx += ix / b.mass; b.vy += iy / b.mass;
              a.lastHit = `body-${b.id}`; b.lastHit = `body-${a.id}`;
            }
          }
        }
      }
      // Draw bodies + velocity arrows
      let ke = 0, pe = 0, momentum = 0;
      for (const b of bodies) {
        ctx.beginPath(); ctx.arc(b.x, b.y, b.radius, 0, Math.PI * 2);
        ctx.fillStyle = b.color; ctx.fill();
        ctx.strokeStyle = 'rgba(0,0,0,0.6)'; ctx.lineWidth = 1; ctx.stroke();
        // Velocity arrow
        if (Math.abs(b.vx) + Math.abs(b.vy) > 0.3) {
          ctx.beginPath(); ctx.moveTo(b.x, b.y);
          ctx.lineTo(b.x + b.vx * 8, b.y + b.vy * 8);
          ctx.strokeStyle = 'rgba(255,255,255,0.5)'; ctx.lineWidth = 1; ctx.stroke();
        }
        ke   += 0.5 * b.mass * (b.vx * b.vx + b.vy * b.vy);
        pe   += b.mass * G * (BOX_H - b.y);
        momentum += b.mass * b.vx;
      }
      setPhysicsMetrics({ ke: +ke.toFixed(2), pe: +pe.toFixed(2), momentum: +momentum.toFixed(2), bodiesActive: bodies.length });

      ctx.fillStyle = '#6b7280'; ctx.font = '9px JetBrains Mono';
      ctx.fillText('g=9.81 e=0.72 μ=0.02', 6, BOX_H - 6);

      physicsAnimRef.current = requestAnimationFrame(tickNow);
    };
    physicsAnimRef.current = requestAnimationFrame(tickNow);
    return () => cancelAnimationFrame(physicsAnimRef.current);
  }, []);

  // ─── Energy & Thermal Pollers (1 Hz) ────────────────────────────────
  useEffect(() => {
    const id = setInterval(() => {
      // Energy: SOC drains ~+0.3 per tick, occasionally spike (charge event)
      setSocHistory(prev => {
        const next = [...prev];
        const last = next[next.length - 1]?.soc ?? 80;
        let socDelta = -(0.4 + Math.random() * 1.2);
        if (Math.random() < 0.04) socDelta = +8 + Math.random() * 4;  // charger event
        const soc = Math.max(8, Math.min(100, last + socDelta));
        next.push({ tick: (next[next.length - 1]?.tick ?? 0) + 1, soc: +soc.toFixed(1) });
        if (next.length > 50) next.shift();
        return next;
      });
      setBatteryStats(prev => {
        const cycles = prev.cycles + (Math.random() < 0.05 ? 1 : 0);
        const health = Math.max(70, 100 * (1 - Math.pow(cycles, 2) / 4_000_000));
        return { cycles, health: +health.toFixed(2), soc: 0, drawTotal: +(Math.random() * 80 + 30).toFixed(1) };
      });
      setPowerSubsystems({
        motors:  +(Math.random() * 45 + 25).toFixed(1),
        sensors: +(Math.random() * 8  + 4).toFixed(1),
        compute: +(Math.random() * 22 + 8).toFixed(1),
        comm:    +(Math.random() * 6  + 1).toFixed(1),
      });
      // Thermal: each joint's temperature evolves toward a moving setpoint
      setJointTemps(prev => prev.map((_, i) => {
        const target = 35 + Math.sin(Date.now() / 4000 + i) * 25 + (i === 2 || i === 4 ? 18 : 0);
        const delta = (target - prev[i]) * 0.08;
        return Math.max(20, +(prev[i] + delta + (Math.random() - 0.5) * 1.6).toFixed(2));
      }));
      setThermalHistory(prev => {
        const ts = (prev[prev.length - 1]?.tick ?? 0) + 1;
        const row: any = { tick: ts };
        const cur = [0,0,0,0,0,0];
        // Sync: use latest temps we already wrote by reading state lazily via temp set in same tick
        // We use the latest temporary snapshot via small trick - read curTemps ref
        // To avoid ref churn we approximate from prev
        for (let i = 0; i < 6; i++) row[`j${i+1}`] = +(prev[prev.length - 1]?.[`j${i+1}`] ?? 30 + Math.random() * 20).toFixed(1);
        const next = [...prev, row];
        if (next.length > 40) next.shift();
        return next;
      });
      setCooling({ fanRpm: Math.floor(2200 + Math.random() * 800), coolantLpm: +(1.0 + Math.random() * 0.6).toFixed(2) });
    }, 1000);
    return () => clearInterval(id);
  }, []);

  // Sync latest joint temps into thermalHistory rows (separate effect to avoid stale-closure issue)
  useEffect(() => {
    setThermalHistory(prev => {
      if (prev.length === 0) return prev;
      const last = { ...prev[prev.length - 1] };
      jointTemps.forEach((t, i) => { last[`j${i+1}`] = +t.toFixed(1); });
      return [...prev.slice(0, -1), last];
    });
    setThermalAlert(jointTemps.some(t => t > 85));
  }, [jointTemps]);

  // ─── Render thermal heatmap canvas ───────────────────────────────────
  useEffect(() => {
    const c = thermalCanvasRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    const cssW = c.clientWidth || 160, cssH = c.clientHeight || 200;
    c.width = cssW * dpr; c.height = cssH * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, cssW, cssH);

    // 2 rows × 3 cols layout for 6 joints
    const cols = 3, rows = 2;
    const pw = (cssW - 16) / cols;
    const ph = (cssH - 16) / rows;
    const tempColor = (t: number) => {
      // 22°C blue → 60°C yellow → 90°C red
      const x = Math.max(0, Math.min(1, (t - 25) / 65));
      const r = Math.round(40 + 215 * x);
      const g = Math.round(180 * (1 - x) + 60 * x);
      const b = Math.round(220 * (1 - x));
      return `rgb(${r},${g},${b})`;
    };
    jointTemps.forEach((t, i) => {
      const col = i % cols, row = Math.floor(i / cols);
      const x = 8 + col * pw + pw / 2;
      const y = 8 + row * ph + ph / 2;
      // Joint blob
      const grad = ctx.createRadialGradient(x, y, 4, x, y, 22);
      grad.addColorStop(0, tempColor(t));
      grad.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = grad;
      ctx.beginPath(); ctx.arc(x, y, 22, 0, Math.PI * 2); ctx.fill();
      ctx.beginPath(); ctx.arc(x, y, 8, 0, Math.PI * 2);
      ctx.fillStyle = tempColor(t); ctx.fill();
      ctx.strokeStyle = '#0f1524'; ctx.lineWidth = 1.5; ctx.stroke();
      // Temp label
      ctx.fillStyle = '#fff'; ctx.font = 'bold 10px JetBrains Mono';
      ctx.textAlign = 'center';
      ctx.fillText(`${t.toFixed(0)}°`, x, y + 30);
      ctx.font = '8px JetBrains Mono';
      ctx.fillStyle = '#6b7280';
      ctx.fillText(`J${i+1}`, x, y - 12);
      ctx.textAlign = 'left';
    });
  }, [jointTemps]);

  const simulate = async () => {
    setLoading(true);
    try {
      const res = await API.digitalTwin({ domain, entity_id: entityId, sync_mode: 'realtime' });
      setResult(res);
    } catch (e: any) { setResult({ error: e.message }); }
    setLoading(false);
  };

  const replayIncident = () => {
    if (historyRef.current.length > 0) {
      setIsScrubbing(true);
      setTimeScrubber(historyRef.current.length - 1);
    }
  };

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white">Digital Twin Viewer</h1>
        <p className="text-sm text-gray-500 mt-1">Real-time simulation, drift detection, and what-if analysis</p>
      </motion.div>

      {/* Drift Alert */}
      <AnimatePresence>
        {driftAlert && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="bg-red-500/20 border border-red-500/50 rounded-lg p-3 flex items-center gap-3"
          >
            <AlertTriangle className="w-5 h-5 text-red-400" />
            <div className="flex-1">
              <p className="text-sm font-semibold text-red-400">Drift Alert</p>
              <p className="text-xs text-gray-400">
                Real vs Simulated divergence exceeds {driftThreshold}mm threshold. Recommend recalibration.
              </p>
            </div>
            <button onClick={replayIncident} className="px-3 py-1 bg-red-500/20 rounded text-xs text-red-400 hover:bg-red-500/30">
              Replay Incident
            </button>
          </motion.div>
        )}
      </AnimatePresence>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Main Visualization */}
        <div className="lg:col-span-2 space-y-4">
          <div className="glass-panel p-5">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                <Box className="w-4 h-4 text-neon-blue" /> 3D Twin Visualization
              </h3>
              <div className="flex gap-2 items-center">
                <select value={domain} onChange={(e) => setDomain(e.target.value)} className="bg-dark-700 border border-dark-500 rounded-lg px-2 py-1 text-xs text-white">
                  {['robotics', 'manufacturing', 'logistics', 'agriculture'].map(d => <option key={d} value={d}>{d}</option>)}
                </select>
                <input value={entityId} onChange={(e) => setEntityId(e.target.value)} className="bg-dark-700 border border-dark-500 rounded-lg px-2 py-1 text-xs text-white w-28" />
                <button onClick={() => setIsPlaying(!isPlaying)} className={`p-1.5 rounded ${isPlaying ? 'bg-neon-green/20 text-neon-green' : 'bg-red-500/20 text-red-400'}`}>
                  {isPlaying ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
                </button>
                <button onClick={() => setShowSideBySide(!showSideBySide)} className={`p-1.5 rounded ${showSideBySide ? 'bg-neon-purple/20 text-neon-purple' : 'bg-dark-700 text-gray-400'}`}>
                  <Maximize2 className="w-3.5 h-3.5" />
                </button>
                <button onClick={simulate} disabled={loading} className="p-1.5 bg-cyber-600 rounded-lg text-white disabled:opacity-50">
                  <Play className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            {showSideBySide ? (
              <div className="grid grid-cols-2 gap-2">
                <div className="relative">
                  <canvas ref={canvasRef} className="w-full h-[300px] bg-dark-900 rounded-lg" />
                  <div className="absolute top-2 left-2 text-[10px] font-mono text-neon-blue bg-dark-900/80 px-2 py-1 rounded">
                    Real Robot
                  </div>
                </div>
                <div className="relative">
                  <canvas ref={simCanvasRef} className="w-full h-[300px] bg-dark-900 rounded-lg" />
                  <div className="absolute top-2 left-2 text-[10px] font-mono text-neon-purple bg-dark-900/80 px-2 py-1 rounded">
                    Simulated Twin
                  </div>
                </div>
              </div>
            ) : (
              <canvas ref={canvasRef} className="w-full h-[400px] bg-dark-900 rounded-lg" />
            )}

            {/* 4D Timeline Scrubber */}
            <div className="mt-3 flex items-center gap-3">
              <span className="text-[10px] font-mono text-gray-500">4D Timeline</span>
              <input
                type="range"
                min={0}
                max={Math.max(0, historyRef.current.length - 1)}
                value={timeScrubber}
                onChange={(e) => {
                  setTimeScrubber(Number(e.target.value));
                  setIsScrubbing(true);
                }}
                onMouseUp={() => setIsScrubbing(false)}
                className="flex-1 h-1 bg-dark-600 rounded-full appearance-none cursor-pointer"
              />
              <span className="text-[10px] font-mono text-gray-500">
                {isScrubbing ? `T-${historyRef.current.length - timeScrubber}` : 'Live'}
              </span>
            </div>
          </div>

          {/* Drift Trend Graph */}
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <TrendingDown className="w-4 h-4 text-neon-orange" /> Drift Trend (Last N Minutes)
            </h3>
            <div className="h-24 flex items-end gap-0.5">
              {driftHistory.slice(-60).map((d, i) => (
                <div
                  key={i}
                  className="flex-1 rounded-t"
                  style={{
                    height: `${Math.min(100, (d.totalDrift / driftThreshold) * 100)}%`,
                    backgroundColor: d.totalDrift > driftThreshold ? '#ff0000' : '#00ff88',
                    opacity: 0.6 + (i / 60) * 0.4,
                  }}
                />
              ))}
            </div>
            <div className="flex justify-between mt-2 text-[10px] text-gray-500">
              <span>-60s</span>
              <span>Now</span>
            </div>
          </div>
        </div>

        {/* Right Column */}
        <div className="space-y-4">
          {/* Twin State */}
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-3">Twin State</h3>
            <div className="space-y-2">
              {[
                { label: 'Entity', value: entityId },
                { label: 'Domain', value: domain },
                { label: 'Sync Mode', value: 'Real-time' },
                { label: 'Latency', value: `${Math.floor(5 + Math.random() * 20)}ms` },
                { label: 'State', value: driftAlert ? 'Drift Detected' : 'Running', color: driftAlert ? 'text-red-400' : 'text-neon-green' },
                { label: 'Avg Drift', value: `${(jointStates.reduce((sum, j) => sum + j.drift, 0) / jointStates.length).toFixed(2)}mm`, color: driftAlert ? 'text-red-400' : 'text-neon-green' },
              ].map((s) => (
                <div key={s.label} className="flex justify-between text-xs">
                  <span className="text-gray-500">{s.label}</span>
                  <span className={`font-mono ${s.color || 'text-white'}`}>{s.value}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Drift Threshold */}
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-neon-orange" /> Drift Threshold
            </h3>
            <div className="space-y-3">
              <div className="flex justify-between items-center">
                <span className="text-xs text-gray-500">Threshold</span>
                <span className="text-xs font-mono text-white">{driftThreshold}mm</span>
              </div>
              <input
                type="range"
                min={1}
                max={20}
                value={driftThreshold}
                onChange={(e) => setDriftThreshold(Number(e.target.value))}
                className="w-full h-1 bg-dark-600 rounded-full appearance-none cursor-pointer"
              />
              <div className="flex justify-between text-[10px] text-gray-600">
                <span>Strict (1mm)</span>
                <span>Relaxed (20mm)</span>
              </div>
            </div>
          </div>

          {/* Joint States */}
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Activity className="w-4 h-4 text-neon-blue" /> Joint Drift Monitor
            </h3>
            <div className="space-y-3">
              {jointStates.map((joint, i) => (
                <div key={i} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="text-gray-500">{joint.name}</span>
                    <span className={`font-mono ${joint.drift > driftThreshold ? 'text-red-400' : 'text-neon-green'}`}>
                      {joint.drift.toFixed(2)}mm
                    </span>
                  </div>
                  <div className="h-1 bg-dark-600 rounded-full overflow-hidden">
                    <div
                      className="h-full rounded-full transition-all"
                      style={{
                        width: `${Math.min(100, (joint.drift / driftThreshold) * 100)}%`,
                        backgroundColor: joint.drift > driftThreshold ? '#ff0000' : '#00ff88',
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* What-if Analysis */}
          {result && (
            <div className="glass-panel p-5">
              <h3 className="text-sm font-semibold text-white mb-3">Predictions</h3>
              <div className="space-y-3">
                {result.predictions?.map((p: any, i: number) => (
                  <div key={i} className="p-2 bg-dark-700 rounded border border-dark-500">
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-gray-400">{p.metric}</span>
                    </div>
                    <div className="flex justify-between text-xs">
                      <span className="text-cyber-400 font-mono">Current: {p.current}</span>
                      <span className="text-neon-green font-mono">Predicted: {p.predicted}</span>
                    </div>
                  </div>
                ))}
                {result.what_if?.map((w: any, i: number) => (
                  <div key={i} className="p-2 bg-neon-purple/5 border border-neon-purple/20 rounded">
                    <p className="text-xs text-neon-purple">{w.name}</p>
                    <p className="text-xs font-mono text-white">Impact: {w.impact > 0 ? '+' : ''}{w.impact}%</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* ═══ PHYSICS · ENERGY · THERMAL ═══ */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 mt-4">
        {/* Physics Panel */}
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-3">
            <Beaker className="w-4 h-4 text-neon-blue" /> Rigid-Body Physics
          </h3>
          <div className="bg-dark-900 rounded-lg overflow-hidden border border-dark-600">
            <canvas ref={physicsCanvasRef} className="w-full h-[180px]" />
          </div>
          <div className="grid grid-cols-2 gap-2 mt-3 text-[11px] font-mono">
            <div className="bg-dark-700 rounded p-2">
              <p className="text-gray-500">KE</p>
              <p className="text-neon-green font-bold">{physicsMetrics.ke} J</p>
            </div>
            <div className="bg-dark-700 rounded p-2">
              <p className="text-gray-500">PE</p>
              <p className="text-neon-orange font-bold">{physicsMetrics.pe} J</p>
            </div>
            <div className="bg-dark-700 rounded p-2">
              <p className="text-gray-500">Momentum</p>
              <p className="text-neon-purple font-bold">{physicsMetrics.momentum.toFixed(1)} kg·m/s</p>
            </div>
            <div className="bg-dark-700 rounded p-2">
              <p className="text-gray-500">Bodies</p>
              <p className="text-cyber-400 font-bold">{physicsMetrics.bodiesActive} active</p>
            </div>
          </div>
          <div className="text-[10px] text-gray-500 font-mono mt-2">g=9.81 · restitution=0.72 · friction=0.02 · 5 elastic bodies</div>
        </div>

        {/* Energy Panel */}
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-3">
            <BatteryCharging className="w-4 h-4 text-neon-green" />  & Power
          </h3>
          <div className="h-[120px] -mx-2">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={socHistory.slice(-30)}>
                <defs>
                  <linearGradient id="socGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#00ff88" stopOpacity={0.6} />
                    <stop offset="100%" stopColor="#00ff88" stopOpacity={0.0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
                <XAxis dataKey="tick" tick={{ fontSize: 9, fill: '#6b7280' }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 9, fill: '#6b7280' }} unit="%" />
                <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
                <Area type="monotone" dataKey="soc" stroke="#00ff88" strokeWidth={2} fill="url(#socGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
          <div className="grid grid-cols-3 gap-2 mt-2 text-[11px] font-mono">
            <div className="bg-dark-700 rounded p-2">
              <p className="text-gray-500">Health</p>
              <p className={`font-bold ${batteryStats.health > 90 ? 'text-neon-green' : batteryStats.health > 80 ? 'text-neon-orange' : 'text-red-400'}`}>{batteryStats.health}%</p>
            </div>
            <div className="bg-dark-700 rounded p-2">
              <p className="text-gray-500">Cycles</p>
              <p className="text-cyber-400 font-bold">{batteryStats.cycles}/2000</p>
            </div>
            <div className="bg-dark-700 rounded p-2">
              <p className="text-gray-500">Draw</p>
              <p className="text-neon-blue font-bold">{batteryStats.drawTotal}W</p>
            </div>
          </div>
          <div className="mt-3 space-y-1.5">
            {(['motors', 'sensors', 'compute', 'comm'] as const).map(sys => {
              const v = powerSubsystems[sys];
              const max = sys === 'motors' ? 80 : sys === 'compute' ? 35 : sys === 'sensors' ? 14 : 8;
              return (
                <div key={sys} className="flex items-center gap-2 text-[10px]">
                  <span className="text-gray-400 font-mono w-16 capitalize">{sys}</span>
                  <div className="flex-1 h-1.5 bg-dark-600 rounded-full overflow-hidden">
                    <div className="h-full bg-gradient-to-r from-cyber-400 to-neon-green rounded-full" style={{ width: `${Math.min(100, (v / max) * 100)}%` }} />
                  </div>
                  <span className="text-white font-mono w-10 text-right">{v}W</span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Thermal Panel */}
        <div className="glass-panel p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Thermometer className="w-4 h-4 text-neon-orange" /> Heat Dissipation
            </h3>
            {thermalAlert && (
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-red-500/15 text-red-400 animate-pulse">⚠ CRITICAL</span>
            )}
          </div>
          <div className="grid grid-cols-2 gap-2">
            <canvas ref={thermalCanvasRef} className="w-full h-[200px] bg-dark-900 rounded-lg border border-dark-600" />
            <div className="space-y-1.5">
              {jointTemps.map((t, i) => (
                <div key={i} className="bg-dark-700 rounded p-1.5 text-[10px] font-mono">
                  <div className="flex justify-between">
                    <span className="text-gray-500">J{i+1}</span>
                    <span className={`font-bold ${t > 85 ? 'text-red-400' : t > 70 ? 'text-neon-orange' : 'text-neon-green'}`}>{t.toFixed(1)}°C</span>
                  </div>
                  <div className="h-1 mt-1 bg-dark-600 rounded-full overflow-hidden">
                    <div className="h-full rounded-full transition-all"
                      style={{
                        width: `${Math.min(100, ((t - 20) / 70) * 100)}%`,
                        background: t > 85 ? '#ff0040' : t > 70 ? '#ff8800' : t > 50 ? '#ffcc00' : '#00d4ff',
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2 mt-2 text-[11px] font-mono">
            <div className="bg-dark-700 rounded p-2">
              <p className="text-gray-500">Fan RPM</p>
              <p className="text-neon-blue font-bold flex items-center gap-1"><Gauge className="w-3 h-3" />{cooling.fanRpm}</p>
            </div>
            <div className="bg-dark-700 rounded p-2">
              <p className="text-gray-500">Coolant</p>
              <p className="text-neon-purple font-bold">{cooling.coolantLpm} L/m</p>
            </div>
          </div>

          <div className="h-[80px] mt-2 -mx-2">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={thermalHistory.slice(-20)}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
                <XAxis dataKey="tick" tick={{ fontSize: 9, fill: '#6b7280' }} />
                <YAxis domain={[20, 90]} tick={{ fontSize: 9, fill: '#6b7280' }} />
                <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
                <Line type="monotone" dataKey="j1" stroke="#ff0040" strokeWidth={1.2} dot={false} />
                <Line type="monotone" dataKey="j2" stroke="#ff8800" strokeWidth={1.2} dot={false} />
                <Line type="monotone" dataKey="j3" stroke="#ffcc00" strokeWidth={1.2} dot={false} />
                <Line type="monotone" dataKey="j4" stroke="#00d4ff" strokeWidth={1.2} dot={false} />
                <Line type="monotone" dataKey="j5" stroke="#a855f7" strokeWidth={1.2} dot={false} />
                <Line type="monotone" dataKey="j6" stroke="#00ff88" strokeWidth={1.2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}

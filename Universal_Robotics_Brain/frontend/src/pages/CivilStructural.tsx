import { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import {
  Building2, Play, Pause, Activity, Layers, AlertTriangle, Eye,
  Target, Ruler, Wind, Droplets, Shield, TrendingUp, Settings
} from 'lucide-react';

interface StructuralElement {
  id: string;
  type: 'beam' | 'column' | 'slab' | 'foundation' | 'brace';
  x1: number; y1: number; x2: number; y2: number;
  stress: number; maxStress: number;
  material: string;
}

interface LoadCase {
  name: string;
  deadLoad: number;
  liveLoad: number;
  windLoad: number;
  seismicLoad: number;
}

const FLOOR_HEIGHTS = [0, 80, 160, 240, 320, 400];
const COL_SPACING = 100;

export default function CivilStructural() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const bridgeCanvasRef = useRef<HTMLCanvasElement>(null);
  const [viewMode, setViewMode] = useState<'building' | 'bridge' | 'loads'>('building');
  const [isRunning, setIsRunning] = useState(true);
  const [floors, setFloors] = useState(5);
  const [windSpeed, setWindSpeed] = useState(40);
  const [seismicZone, setSeismicZone] = useState(3);
  const [loadData, setLoadData] = useState<{ t: number; dead: number; live: number; wind: number; seismic: number }[]>([]);
  const [selectedElement, setSelectedElement] = useState<StructuralElement | null>(null);
  const animRef = useRef<number>(0);
  const timeRef = useRef(0);

  // Load data
  useEffect(() => {
    const interval = setInterval(() => {
      const t = Date.now() / 1000;
      setLoadData(prev => [...prev, {
        t: Math.floor(t),
        dead: 50 + Math.sin(t * 0.1) * 2,
        live: 30 + Math.sin(t * 0.5) * 15,
        wind: windSpeed * 0.3 + Math.sin(t * 0.8) * 10,
        seismic: seismicZone * 5 + Math.sin(t * 0.3) * 8,
      }].slice(-80));
    }, 500);
    return () => clearInterval(interval);
  }, [windSpeed, seismicZone]);

  // Building canvas
  useEffect(() => {
    if (viewMode !== 'building') return;
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    canvas.width = canvas.offsetWidth * 2;
    canvas.height = canvas.offsetHeight * 2;
    ctx.scale(2, 2);
    const w = canvas.offsetWidth;
    const h = canvas.offsetHeight;
    let t = 0;

    const animate = () => {
      t += 0.01;
      timeRef.current = t;
      ctx.clearRect(0, 0, w, h);

      // Ground
      ctx.fillStyle = '#333';
      ctx.fillRect(0, h - 30, w, 30);
      ctx.strokeStyle = '#555';
      ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(0, h - 30); ctx.lineTo(w, h - 30); ctx.stroke();

      const baseY = h - 30;
      const baseX = (w - COL_SPACING * 6) / 2;
      const floorH = 80;
      const windDeform = windSpeed * 0.05 * Math.sin(t * 2);
      const seismicDeform = seismicZone * 0.5 * Math.sin(t * 8) * (isRunning ? 1 : 0);

      // Draw structure
      for (let floor = 0; floor < floors; floor++) {
        const y = baseY - floor * floorH;
        const deform = (windDeform + seismicDeform) * (floor / floors);

        // Slab
        ctx.fillStyle = `rgba(100, 150, 200, ${0.15 + floor * 0.02})`;
        ctx.fillRect(baseX - 10 + deform * 0.3, y - 5, COL_SPACING * 6 + 20, 5);
        ctx.strokeStyle = '#6090c0';
        ctx.lineWidth = 1;
        ctx.strokeRect(baseX - 10 + deform * 0.3, y - 5, COL_SPACING * 6 + 20, 5);

        // Columns
        for (let col = 0; col <= 6; col++) {
          const cx = baseX + col * COL_SPACING + deform * (floor / floors);
          const stress = (Math.abs(deform) * 2 + floor * 0.1) / 5;
          const color = stress > 0.8 ? '#ff006e' : stress > 0.5 ? '#ff8800' : stress > 0.3 ? '#fbbf24' : '#00ff88';

          ctx.strokeStyle = color;
          ctx.lineWidth = 3;
          ctx.beginPath();
          ctx.moveTo(baseX + col * COL_SPACING, y);
          ctx.lineTo(cx, y - floorH);
          ctx.stroke();
        }

        // Bracing
        if (floor < 2) {
          ctx.strokeStyle = '#ffffff11';
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(baseX + deform * (floor / floors), y);
          ctx.lineTo(baseX + COL_SPACING * 3 + deform * ((floor + 1) / floors), y - floorH);
          ctx.stroke();
        }
      }

      // Wind arrows
      if (windSpeed > 0) {
        ctx.strokeStyle = '#60a5fa44';
        ctx.lineWidth = 1;
        for (let i = 0; i < 5; i++) {
          const ay = 50 + i * 60;
          const ax = 20 + Math.sin(t + i) * 10;
          ctx.beginPath();
          ctx.moveTo(ax, ay);
          ctx.lineTo(ax + windSpeed * 0.5, ay);
          ctx.lineTo(ax + windSpeed * 0.5 - 5, ay - 3);
          ctx.moveTo(ax + windSpeed * 0.5, ay);
          ctx.lineTo(ax + windSpeed * 0.5 - 5, ay + 3);
          ctx.stroke();
        }
      }

      // Info
      ctx.fillStyle = '#00d4ff';
      ctx.font = '10px JetBrains Mono';
      ctx.fillText(`${floors}-Story Building | Wind: ${windSpeed}km/h | Seismic Zone ${seismicZone} | Deform: ${(windDeform + seismicDeform).toFixed(2)}mm`, 10, 20);

      animRef.current = requestAnimationFrame(animate);
    };

    animate();
    return () => cancelAnimationFrame(animRef.current);
  }, [viewMode, floors, windSpeed, seismicZone, isRunning]);

  // Bridge canvas
  useEffect(() => {
    if (viewMode !== 'bridge') return;
    const canvas = bridgeCanvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    canvas.width = canvas.offsetWidth * 2;
    canvas.height = canvas.offsetHeight * 2;
    ctx.scale(2, 2);
    const w = canvas.offsetWidth;
    const h = canvas.offsetHeight;
    let t = 0;

    const animate = () => {
      t += 0.01;
      ctx.clearRect(0, 0, w, h);

      const bridgeY = h * 0.5;
      const span = w * 0.8;
      const startX = w * 0.1;

      // Water
      ctx.fillStyle = '#0a2a4a';
      ctx.fillRect(0, bridgeY + 60, w, h - bridgeY - 60);
      for (let x = 0; x < w; x += 2) {
        ctx.fillStyle = `rgba(0, 100, 200, ${0.3 + Math.sin(x / 30 + t * 2) * 0.1})`;
        ctx.fillRect(x, bridgeY + 60 + Math.sin(x / 20 + t * 3) * 3, 2, 4);
      }

      // Bridge deck
      ctx.fillStyle = '#444';
      ctx.fillRect(startX, bridgeY - 5, span, 10);
      ctx.strokeStyle = '#666';
      ctx.strokeRect(startX, bridgeY - 5, span, 10);

      // Cable stays (cable-stayed bridge)
      const towerH = 120;
      const towerX1 = startX + span * 0.3;
      const towerX2 = startX + span * 0.7;

      [towerX1, towerX2].forEach(tx => {
        // Tower
        ctx.strokeStyle = '#888';
        ctx.lineWidth = 4;
        ctx.beginPath();
        ctx.moveTo(tx - 5, bridgeY + 50); ctx.lineTo(tx - 5, bridgeY - towerH);
        ctx.lineTo(tx + 5, bridgeY - towerH); ctx.lineTo(tx + 5, bridgeY + 50);
        ctx.stroke();

        // Cables
        ctx.strokeStyle = '#aaa';
        ctx.lineWidth = 1;
        for (let i = -6; i <= 6; i++) {
          if (i === 0) continue;
          const deckX = tx + i * (span / 15);
          if (deckX < startX || deckX > startX + span) continue;
          ctx.beginPath();
          ctx.moveTo(tx, bridgeY - towerH + 5);
          ctx.lineTo(deckX, bridgeY - 3);
          ctx.stroke();
        }
      });

      // Supports
      [[startX, bridgeY + 50], [startX + span, bridgeY + 50]].forEach(([x, y]) => {
        ctx.fillStyle = '#555';
        ctx.beginPath();
        ctx.moveTo(x - 15, y); ctx.lineTo(x + 15, y); ctx.lineTo(x + 5, y + 30); ctx.lineTo(x - 5, y + 30);
        ctx.closePath();
        ctx.fill();
      });

      // Vehicle
      const vehicleX = startX + ((t * 30) % span);
      ctx.fillStyle = '#ff8800';
      ctx.fillRect(vehicleX - 10, bridgeY - 15, 20, 8);
      ctx.fillStyle = '#ff880088';
      ctx.fillRect(vehicleX - 8, bridgeY - 18, 16, 3);

      // Deflection curve
      ctx.beginPath();
      ctx.strokeStyle = '#00ff8844';
      ctx.lineWidth = 1;
      for (let x = 0; x < span; x += 2) {
        const ratio = x / span;
        const deflect = Math.sin(ratio * Math.PI) * (10 + windSpeed * 0.1);
        const py = bridgeY + 5 + deflect;
        if (x === 0) ctx.moveTo(startX + x, py); else ctx.lineTo(startX + x, py);
      }
      ctx.stroke();

      ctx.fillStyle = '#00d4ff';
      ctx.font = '10px JetBrains Mono';
      ctx.fillText(`Cable-Stayed Bridge | Span: 240m | Load: ${(50 + Math.sin(t) * 10).toFixed(0)}% capacity | Deflection: ${(3 + Math.sin(t * 0.5)).toFixed(1)}mm`, 10, 20);

      animRef.current = requestAnimationFrame(animate);
    };

    animate();
    return () => cancelAnimationFrame(animRef.current);
  }, [viewMode, windSpeed]);

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Building2 className="w-6 h-6 text-neon-blue" /> Civil & Structural Engineering
        </h1>
        <p className="text-sm text-gray-500 mt-1">Building analysis, bridge design, structural loads & seismic</p>
      </motion.div>

      <div className="flex gap-2">
        {([['building', '🏢 Building'], ['bridge', '🌉 Bridge'], ['loads', '📊 Load Analysis']]).map(([k, l]) => (
          <button key={k} onClick={() => setViewMode(k as any)}
            className={`px-4 py-2 rounded-lg text-xs font-mono ${viewMode === k ? 'bg-cyber-600 text-white' : 'bg-dark-700 text-gray-400 hover:text-white'}`}>
            {l}
          </button>
        ))}
        <div className="ml-auto">
          <button onClick={() => setIsRunning(!isRunning)}
            className={`p-2 rounded ${isRunning ? 'bg-neon-green/20 text-neon-green' : 'bg-red-500/20 text-red-400'}`}>
            {isRunning ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        <div className="lg:col-span-3 glass-panel p-4">
          {viewMode === 'building' && <canvas ref={canvasRef} className="w-full h-[500px] bg-dark-900 rounded-lg" />}
          {viewMode === 'bridge' && <canvas ref={bridgeCanvasRef} className="w-full h-[500px] bg-dark-900 rounded-lg" />}
          {viewMode === 'loads' && (
            <div className="h-[500px]">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={loadData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                  <XAxis dataKey="t" tick={{ fontSize: 8, fill: '#6b7280' }} />
                  <YAxis tick={{ fontSize: 8, fill: '#6b7280' }} />
                  <Tooltip contentStyle={{ background: '#0d1117', border: '1px solid #1a1a2e', borderRadius: 8, fontSize: 10 }} />
                  <Area type="monotone" dataKey="dead" stackId="1" stroke="#6b7280" fill="#6b728040" dot={false} />
                  <Area type="monotone" dataKey="live" stackId="1" stroke="#00d4ff" fill="#00d4ff40" dot={false} />
                  <Area type="monotone" dataKey="wind" stackId="1" stroke="#60a5fa" fill="#60a5fa40" dot={false} />
                  <Area type="monotone" dataKey="seismic" stackId="1" stroke="#ff006e" fill="#ff006e40" dot={false} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="space-y-4">
          <div className="glass-panel p-4 rounded-lg">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Settings className="w-4 h-4 text-neon-blue" /> Parameters
            </h3>
            <div className="space-y-3">
              <div>
                <div className="flex justify-between text-xs"><span className="text-gray-500">Floors</span><span className="text-white font-mono">{floors}</span></div>
                <input type="range" min={1} max={20} value={floors} onChange={e => setFloors(+e.target.value)} className="w-full h-1 bg-dark-600 rounded-full" />
              </div>
              <div>
                <div className="flex justify-between text-xs"><span className="text-gray-500">Wind Speed (km/h)</span><span className="text-white font-mono">{windSpeed}</span></div>
                <input type="range" min={0} max={200} value={windSpeed} onChange={e => setWindSpeed(+e.target.value)} className="w-full h-1 bg-dark-600 rounded-full" />
              </div>
              <div>
                <div className="flex justify-between text-xs"><span className="text-gray-500">Seismic Zone</span><span className="text-white font-mono">{seismicZone}</span></div>
                <input type="range" min={0} max={5} value={seismicZone} onChange={e => setSeismicZone(+e.target.value)} className="w-full h-1 bg-dark-600 rounded-full" />
              </div>
            </div>
          </div>

          <div className="glass-panel p-4 rounded-lg">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Activity className="w-4 h-4 text-neon-green" /> Structural Status
            </h3>
            <div className="space-y-2 text-xs">
              {[{ l: 'Total Height', v: `${floors * 3.5}m`, c: 'text-neon-blue' },
                { l: 'Wind Load', v: `${(windSpeed * 0.8).toFixed(0)} kPa`, c: 'text-neon-orange' },
                { l: 'Seismic Force', v: `${(seismicZone * 150).toFixed(0)} kN`, c: seismicZone > 3 ? 'text-red-400' : 'text-neon-green' },
                { l: 'Safety Factor', v: `${(2.5 - seismicZone * 0.2 - windSpeed * 0.003).toFixed(2)}`, c: 'text-neon-green' },
                { l: 'Deflection', v: `${(windSpeed * 0.05 + seismicZone * 0.1).toFixed(2)}mm`, c: 'text-neon-purple' },
                { l: 'Max Stress', v: `${(45 + windSpeed * 0.2).toFixed(0)} MPa`, c: 'text-neon-blue' },
              ].map(s => (
                <div key={s.l} className="flex justify-between"><span className="text-gray-500">{s.l}</span><span className={`font-mono ${s.c}`}>{s.v}</span></div>
              ))}
            </div>
          </div>

          <div className="glass-panel p-4 rounded-lg">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Shield className="w-4 h-4 text-neon-purple" /> Code Compliance
            </h3>
            <div className="space-y-1.5 text-xs">
              {[{ code: 'IBC 2024', status: true }, { code: 'ASCE 7-22', status: true }, { code: 'ACI 318', status: windSpeed < 150 },
                { code: 'AISC 360', status: true }, { code: 'NEHRP', status: seismicZone < 4 }].map(c => (
                <div key={c.code} className="flex items-center gap-2">
                  <span className={c.status ? 'text-neon-green' : 'text-red-400'}>{c.status ? '✓' : '✗'}</span>
                  <span className="text-gray-400">{c.code}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

import { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import {
  Target, Pickaxe, Rocket, Battery, Wifi, AlertTriangle, Play, Pause,
  RotateCcw, Navigation, Shield, Eye, TrendingUp, Layers, Box, Zap, Wind
} from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar } from 'recharts';

interface Asteroid {
  id: string;
  name: string;
  type: 'C-type' | 'S-type' | 'M-type' | 'V-type' | 'D-type';
  position: { x: number; y: number };
  velocity: { x: number; y: number };
  radius: number;
  mass: number;
  composition: { iron: number; nickel: number; platinum: number; water: number; cobalt: number };
  distance: number; // AU from reference
  dangerLevel: number;
  mined: number;
  color: string;
}

interface MiningDrone {
  id: string;
  name: string;
  position: { x: number; y: number };
  targetId: string | null;
  fuel: number;
  cargo: number;
  maxCargo: number;
  drillPower: number;
  status: 'mining' | 'transit' | 'returning' | 'idle' | 'deploying';
  efficiency: number;
}

const ASTEROID_BELT: Asteroid[] = [
  { id: 'AST-001', name: 'Psyche 16', type: 'M-type', position: { x: 150, y: 120 }, velocity: { x: 0.3, y: 0.1 }, radius: 25, mass: 2.4e19, composition: { iron: 85, nickel: 10, platinum: 2, water: 0, cobalt: 3 }, distance: 3.1, dangerLevel: 2, mined: 0, color: '#94a3b8' },
  { id: 'AST-002', name: 'Ceres', type: 'C-type', position: { x: 400, y: 300 }, radius: 35, mass: 9.4e20, velocity: { x: 0.2, y: 0.15 }, composition: { iron: 15, nickel: 5, platinum: 0.5, water: 60, cobalt: 1 }, distance: 2.8, dangerLevel: 1, mined: 12, color: '#6b7280' },
  { id: 'AST-003', name: 'Vesta', type: 'V-type', position: { x: 550, y: 180 }, radius: 30, mass: 2.6e20, velocity: { x: 0.15, y: 0.25 }, composition: { iron: 30, nickel: 8, platinum: 0.8, water: 5, cobalt: 2 }, distance: 2.4, dangerLevel: 3, mined: 0, color: '#a3a3a3' },
  { id: 'AST-004', name: 'Eros', type: 'S-type', position: { x: 280, y: 380 }, radius: 15, mass: 6.7e15, velocity: { x: 0.5, y: 0.1 }, composition: { iron: 25, nickel: 6, platinum: 1.5, water: 10, cobalt: 1.5 }, distance: 1.5, dangerLevel: 5, mined: 0, color: '#fbbf24' },
  { id: 'AST-005', name: 'Bennu', type: 'C-type', position: { x: 600, y: 400 }, radius: 12, mass: 7.3e10, velocity: { x: 0.4, y: 0.3 }, composition: { iron: 10, nickel: 3, platinum: 0.3, water: 70, cobalt: 0.5 }, distance: 1.2, dangerLevel: 8, mined: 0, color: '#4b5563' },
  { id: 'AST-006', name: 'Ryugu', type: 'C-type', position: { x: 100, y: 300 }, radius: 18, mass: 4.5e11, velocity: { x: 0.25, y: 0.2 }, composition: { iron: 12, nickel: 4, platinum: 0.4, water: 65, cobalt: 0.8 }, distance: 1.8, dangerLevel: 4, mined: 8, color: '#57534e' },
  { id: 'AST-007', name: 'Itokawa', type: 'S-type', position: { x: 350, y: 150 }, radius: 10, mass: 3.5e10, velocity: { x: 0.35, y: 0.15 }, composition: { iron: 35, nickel: 7, platinum: 2.2, water: 8, cobalt: 2 }, distance: 1.0, dangerLevel: 6, mined: 0, color: '#d6d3d1' },
  { id: 'AST-008', name: 'Apophis', type: 'S-type', position: { x: 500, y: 250 }, radius: 20, mass: 6.1e10, velocity: { x: 0.6, y: 0.05 }, composition: { iron: 40, nickel: 12, platinum: 3, water: 2, cobalt: 4 }, distance: 0.9, dangerLevel: 9, mined: 0, color: '#f59e0b' },
];

const MINING_DRONES: MiningDrone[] = [
  { id: 'MD-001', name: 'Excavator Prime', position: { x: 200, y: 200 }, targetId: 'AST-001', fuel: 82, cargo: 45, maxCargo: 100, drillPower: 90, status: 'mining', efficiency: 78 },
  { id: 'MD-002', name: 'Drill Master', position: { x: 400, y: 300 }, targetId: 'AST-002', fuel: 65, cargo: 80, maxCargo: 100, drillPower: 75, status: 'mining', efficiency: 85 },
  { id: 'MD-003', name: 'Prospector-3', position: { x: 500, y: 150 }, targetId: null, fuel: 45, cargo: 20, maxCargo: 80, drillPower: 60, status: 'transit', efficiency: 70 },
  { id: 'MD-004', name: 'Harvest Bot', position: { x: 300, y: 350 }, targetId: 'AST-006', fuel: 90, cargo: 60, maxCargo: 120, drillPower: 85, status: 'mining', efficiency: 82 },
  { id: 'MD-005', name: 'Scout Alpha', position: { x: 150, y: 250 }, targetId: null, fuel: 30, cargo: 0, maxCargo: 60, drillPower: 40, status: 'returning', efficiency: 65 },
];

const MINERALS = [
  { name: 'Iron', total: 0, value: 100, icon: '⛏️' },
  { name: 'Nickel', total: 0, value: 150, icon: '🔩' },
  { name: 'Platinum', total: 0, value: 2800, icon: '💎' },
  { name: 'Water', total: 0, value: 50, icon: '💧' },
  { name: 'Cobalt', total: 0, value: 350, icon: '⚙️' },
];

export default function AsteroidMining() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [asteroids, setAsteroids] = useState<Asteroid[]>(ASTEROID_BELT);
  const [drones, setDrones] = useState<MiningDrone[]>(MINING_DRONES);
  const [selectedAsteroid, setSelectedAsteroid] = useState<Asteroid | null>(null);
  const [isRunning, setIsRunning] = useState(true);
  const [showOrbits, setShowOrbits] = useState(true);
  const [showScan, setShowScan] = useState(true);
  const [showComposition, setShowComposition] = useState(true);
  const [minerals, setMinerals] = useState(MINERALS);
  const [totalRevenue, setTotalRevenue] = useState(0);
  const animRef = useRef<number>(0);

  // Canvas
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
    let time = 0;

    const animate = () => {
      if (!isRunning) { animRef.current = requestAnimationFrame(animate); return; }
      time += 0.02;
      ctx.clearRect(0, 0, w, h);

      // Starfield
      for (let i = 0; i < 200; i++) {
        const sx = (Math.sin(i * 127.1) * 0.5 + 0.5) * w;
        const sy = (Math.cos(i * 311.7) * 0.5 + 0.5) * h;
        ctx.beginPath();
        ctx.arc(sx, sy, 0.3, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(255,255,255,${0.2 + Math.sin(time * 0.3 + i) * 0.1})`;
        ctx.fill();
      }

      // Sun glow
      const sunGrad = ctx.createRadialGradient(30, 30, 0, 30, 30, 80);
      sunGrad.addColorStop(0, '#fbbf2466');
      sunGrad.addColorStop(0.5, '#fbbf2422');
      sunGrad.addColorStop(1, '#fbbf2400');
      ctx.fillStyle = sunGrad;
      ctx.beginPath();
      ctx.arc(30, 30, 80, 0, Math.PI * 2);
      ctx.fill();

      // Asteroid orbits
      if (showOrbits) {
        const orbitRadii = [80, 130, 180, 230, 280];
        orbitRadii.forEach(r => {
          ctx.beginPath();
          ctx.ellipse(w / 2, h / 2, r, r * 0.7, 0, 0, Math.PI * 2);
          ctx.strokeStyle = 'rgba(100, 100, 100, 0.15)';
          ctx.lineWidth = 1;
          ctx.setLineDash([3, 6]);
          ctx.stroke();
          ctx.setLineDash([]);
        });
      }

      // Asteroids
      asteroids.forEach(ast => {
        // Move
        ast.position.x += ast.velocity.x * 0.3;
        ast.position.y += ast.velocity.y * 0.3;

        // Composition glow
        if (showComposition && ast.composition.platinum > 1) {
          ctx.beginPath();
          ctx.arc(ast.position.x, ast.position.y, ast.radius + 10, 0, Math.PI * 2);
          ctx.fillStyle = `rgba(168, 85, 247, ${0.1 + Math.sin(time * 2) * 0.05})`;
          ctx.fill();
        }

        // Asteroid body
        const gradient = ctx.createRadialGradient(ast.position.x - 3, ast.position.y - 3, 0, ast.position.x, ast.position.y, ast.radius);
        gradient.addColorStop(0, ast.color);
        gradient.addColorStop(1, ast.color + '66');
        ctx.beginPath();
        ctx.arc(ast.position.x, ast.position.y, ast.radius, 0, Math.PI * 2);
        ctx.fillStyle = gradient;
        ctx.fill();

        // Danger indicator
        if (ast.dangerLevel > 6) {
          ctx.beginPath();
          ctx.arc(ast.position.x, ast.position.y, ast.radius + 3, 0, Math.PI * 2);
          ctx.strokeStyle = '#ff000066';
          ctx.lineWidth = 2;
          ctx.stroke();
        }

        // Selection
        if (selectedAsteroid?.id === ast.id) {
          ctx.beginPath();
          ctx.arc(ast.position.x, ast.position.y, ast.radius + 6, 0, Math.PI * 2);
          ctx.strokeStyle = '#00d4ff';
          ctx.lineWidth = 2;
          ctx.setLineDash([3, 3]);
          ctx.stroke();
          ctx.setLineDash([]);
        }

        // Mined indicator
        if (ast.mined > 0) {
          ctx.fillStyle = '#00ff88';
          ctx.font = '7px JetBrains Mono';
          ctx.textAlign = 'center';
          ctx.fillText(`${ast.mined}%`, ast.position.x, ast.position.y + ast.radius + 10);
        }

        // Label
        ctx.fillStyle = '#ffffff';
        ctx.font = '8px JetBrains Mono';
        ctx.textAlign = 'center';
        ctx.fillText(ast.id, ast.position.x, ast.position.y - ast.radius - 5);
      });

      // Mining drones
      drones.forEach(drone => {
        if (drone.targetId && drone.status === 'mining') {
          const target = asteroids.find(a => a.id === drone.targetId);
          if (target) {
            // Move toward target
            const dx = target.position.x - drone.position.x;
            const dy = target.position.y - drone.position.y;
            const dist = Math.sqrt(dx * dx + dy * dy);
            if (dist > target.radius + 5) {
              drone.position.x += (dx / dist) * 1.5;
              drone.position.y += (dy / dist) * 1.5;
            } else {
              // Mining beam
              ctx.beginPath();
              ctx.moveTo(drone.position.x, drone.position.y);
              ctx.lineTo(target.position.x, target.position.y);
              ctx.strokeStyle = '#fbbf2466';
              ctx.lineWidth = 2;
              ctx.stroke();

              // Particles
              for (let p = 0; p < 3; p++) {
                const px = target.position.x + (Math.random() - 0.5) * target.radius;
                const py = target.position.y + (Math.random() - 0.5) * target.radius;
                ctx.beginPath();
                ctx.arc(px, py, 1, 0, Math.PI * 2);
                ctx.fillStyle = '#fbbf24';
                ctx.fill();
              }
            }
          }
        } else if (drone.status === 'returning') {
          // Return to base
          const dx = 50 - drone.position.x;
          const dy = 50 - drone.position.y;
          const dist = Math.sqrt(dx * dx + dy * dy);
          if (dist > 5) {
            drone.position.x += (dx / dist) * 2;
            drone.position.y += (dy / dist) * 2;
          }
        }

        // Drone body
        ctx.beginPath();
        ctx.arc(drone.position.x, drone.position.y, 4, 0, Math.PI * 2);
        ctx.fillStyle = drone.status === 'mining' ? '#fbbf24' : drone.status === 'returning' ? '#00ff88' : '#00d4ff';
        ctx.fill();

        // Scan radius
        if (showScan) {
          ctx.beginPath();
          ctx.arc(drone.position.x, drone.position.y, 25, 0, Math.PI * 2);
          ctx.strokeStyle = 'rgba(0, 212, 255, 0.15)';
          ctx.lineWidth = 1;
          ctx.setLineDash([2, 2]);
          ctx.stroke();
          ctx.setLineDash([]);
        }

        ctx.fillStyle = '#ffffff';
        ctx.font = '7px JetBrains Mono';
        ctx.textAlign = 'center';
        ctx.fillText(drone.id, drone.position.x, drone.position.y - 7);
      });

      // Base station
      ctx.beginPath();
      ctx.arc(50, 50, 15, 0, Math.PI * 2);
      ctx.fillStyle = '#3b82f6';
      ctx.fill();
      ctx.beginPath();
      ctx.arc(50, 50, 20, 0, Math.PI * 2);
      ctx.strokeStyle = '#3b82f644';
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.fillStyle = '#ffffff';
      ctx.font = '8px JetBrains Mono';
      ctx.textAlign = 'center';
      ctx.fillText('BASE', 50, 53);

      animRef.current = requestAnimationFrame(animate);
    };

    animate();
    return () => cancelAnimationFrame(animRef.current);
  }, [asteroids, drones, isRunning, showOrbits, showScan, showComposition, selectedAsteroid]);

  // Telemetry
  useEffect(() => {
    if (!isRunning) return;
    const interval = setInterval(() => {
      setDrones(prev => prev.map(d => ({
        ...d,
        fuel: Math.max(0, d.fuel - (d.status === 'mining' ? 0.1 : 0.05)),
        drillPower: Math.max(0, Math.min(100, d.drillPower + (Math.random() - 0.5) * 2)),
        efficiency: Math.max(0, Math.min(100, d.efficiency + (Math.random() - 0.5) * 3)),
      })));
    }, 2000);
    return () => clearInterval(interval);
  }, [isRunning]);

  const mineralData = [
    { name: 'Iron', value: asteroids.reduce((s, a) => s + a.composition.iron, 0) },
    { name: 'Nickel', value: asteroids.reduce((s, a) => s + a.composition.nickel, 0) },
    { name: 'Platinum', value: asteroids.reduce((s, a) => s + a.composition.platinum, 0) },
    { name: 'Water', value: asteroids.reduce((s, a) => s + a.composition.water, 0) },
    { name: 'Cobalt', value: asteroids.reduce((s, a) => s + a.composition.cobalt, 0) },
  ];

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Pickaxe className="w-6 h-6 text-neon-orange" /> Asteroid Mining Operations
        </h1>
        <p className="text-sm text-gray-500 mt-1">Deep space resource extraction & mineral processing</p>
      </motion.div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 glass-panel p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Target className="w-4 h-4 text-neon-orange" /> Asteroid Belt
            </h3>
            <div className="flex items-center gap-2">
              <button onClick={() => setShowOrbits(!showOrbits)} className={`p-1.5 rounded ${showOrbits ? 'bg-neon-blue/20 text-neon-blue' : 'bg-dark-700 text-gray-400'}`}><Navigation className="w-3 h-3" /></button>
              <button onClick={() => setShowScan(!showScan)} className={`p-1.5 rounded ${showScan ? 'bg-neon-green/20 text-neon-green' : 'bg-dark-700 text-gray-400'}`}><Eye className="w-3 h-3" /></button>
              <button onClick={() => setShowComposition(!showComposition)} className={`p-1.5 rounded ${showComposition ? 'bg-neon-purple/20 text-neon-purple' : 'bg-dark-700 text-gray-400'}`}><Layers className="w-3 h-3" /></button>
              <button onClick={() => setIsRunning(!isRunning)} className={`p-1.5 rounded ${isRunning ? 'bg-neon-green/20 text-neon-green' : 'bg-red-500/20 text-red-400'}`}>
                {isRunning ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
              </button>
            </div>
          </div>
          <canvas ref={canvasRef} className="w-full h-[420px] bg-black rounded-lg" />
        </div>

        <div className="space-y-4">
          {/* Asteroids */}
          <div className="glass-panel p-4">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Target className="w-4 h-4 text-neon-orange" /> Asteroid Targets
            </h3>
            <div className="space-y-2 max-h-48 overflow-y-auto">
              {asteroids.map(ast => (
                <button key={ast.id} onClick={() => setSelectedAsteroid(ast)}
                  className={`w-full text-left p-2 rounded-lg text-xs transition-all ${selectedAsteroid?.id === ast.id ? 'bg-cyber-900/40 border border-cyber-500' : 'bg-dark-700 hover:bg-dark-600 border border-transparent'}`}>
                  <div className="flex justify-between items-center">
                    <span className="text-white font-mono">{ast.id}</span>
                    <span className={`text-[10px] px-1.5 py-0.5 rounded ${ast.type === 'M-type' ? 'bg-neon-purple/20 text-neon-purple' : ast.type === 'C-type' ? 'bg-neon-blue/20 text-neon-blue' : 'bg-neon-orange/20 text-neon-orange'}`}>
                      {ast.type}
                    </span>
                  </div>
                  <div className="text-gray-500 mt-1">{ast.name} | {ast.distance} AU</div>
                </button>
              ))}
            </div>
          </div>

          {/* Selected Asteroid */}
          {selectedAsteroid && (
            <div className="glass-panel p-4">
              <h3 className="text-sm font-semibold text-white mb-3">{selectedAsteroid.name}</h3>
              <div className="space-y-2 text-xs">
                {[
                  { label: 'Mass', value: `${(selectedAsteroid.mass / 1e15).toFixed(2)} × 10¹⁵ kg` },
                  { label: 'Distance', value: `${selectedAsteroid.distance} AU` },
                  { label: 'Danger', value: `${selectedAsteroid.dangerLevel}/10`, color: selectedAsteroid.dangerLevel > 6 ? 'text-red-400' : 'text-neon-green' },
                  { label: 'Iron', value: `${selectedAsteroid.composition.iron}%`, color: 'text-gray-400' },
                  { label: 'Platinum', value: `${selectedAsteroid.composition.platinum}%`, color: 'text-neon-purple' },
                  { label: 'Water', value: `${selectedAsteroid.composition.water}%`, color: 'text-neon-blue' },
                  { label: 'Mined', value: `${selectedAsteroid.mined}%`, color: 'text-neon-green' },
                ].map(item => (
                  <div key={item.label} className="flex justify-between">
                    <span className="text-gray-500">{item.label}</span>
                    <span className={`font-mono ${item.color || 'text-white'}`}>{item.value}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Mining Fleet */}
          <div className="glass-panel p-4">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Rocket className="w-4 h-4 text-neon-green" /> Mining Fleet
            </h3>
            <div className="space-y-2">
              {drones.map(drone => (
                <div key={drone.id} className="p-2 bg-dark-700 rounded-lg text-xs">
                  <div className="flex justify-between items-center">
                    <span className="text-white font-mono">{drone.id}</span>
                    <span className={`text-[10px] px-1.5 py-0.5 rounded ${drone.status === 'mining' ? 'bg-neon-orange/20 text-neon-orange' : drone.status === 'returning' ? 'bg-neon-green/20 text-neon-green' : 'bg-neon-blue/20 text-neon-blue'}`}>
                      {drone.status}
                    </span>
                  </div>
                  <div className="flex gap-4 mt-1">
                    <span className="text-gray-500">⛽ {drone.fuel.toFixed(0)}%</span>
                    <span className="text-gray-500">📦 {drone.cargo}/{drone.maxCargo}</span>
                    <span className="text-gray-500">⚡ {drone.efficiency.toFixed(0)}%</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Composition Chart */}
          <div className="glass-panel p-4">
            <h3 className="text-sm font-semibold text-white mb-3">Belt Composition</h3>
            <div className="h-24">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={mineralData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                  <XAxis dataKey="name" tick={{ fontSize: 8, fill: '#6b7280' }} />
                  <YAxis tick={{ fontSize: 8, fill: '#6b7280' }} />
                  <Tooltip contentStyle={{ background: '#0d1117', border: '1px solid #1a1a2e', borderRadius: 8, fontSize: 10 }} />
                  <Bar dataKey="value" fill="#fbbf24" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

import { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import {
  Sparkles, Star, Orbit, Navigation, Zap, Battery, Wifi, Globe,
  AlertTriangle, Play, Pause, RotateCcw, Radio, Shield, Eye, EyeOff,
  ArrowUpRight, TrendingUp, Layers, Target, Rocket
} from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

interface CosmicDrone {
  id: string;
  name: string;
  type: 'explorer' | 'harvester' | 'scanner' | 'builder' | 'guardian';
  galaxy: string;
  sector: string;
  position: { x: number; y: number; z: number };
  velocity: { x: number; y: number; z: number };
  fuel: number;
  shield: number;
  warpDrive: number;
  status: 'active' | 'warping' | 'mining' | 'combat' | 'idle';
  mission: string;
  threatLevel: number;
  scanRadius: number;
  cargoCapacity: number;
  cargo: number;
}

interface StarSystem {
  id: string;
  name: string;
  type: 'mainSequence' | 'redGiant' | 'whiteDwarf' | 'neutronStar' | 'blackHole' | 'pulsar';
  position: { x: number; y: number };
  radius: number;
  color: string;
  luminosity: number;
  planets: number;
  habitable: boolean;
}

interface Nebula {
  id: string;
  name: string;
  position: { x: number; y: number };
  radius: number;
  color: string;
  density: number;
  dangerLevel: number;
}

const STAR_SYSTEMS: StarSystem[] = [
  { id: 'sol', name: 'Sol', type: 'mainSequence', position: { x: 400, y: 300 }, radius: 20, color: '#fbbf24', luminosity: 3.828e26, planets: 8, habitable: true },
  { id: 'alpha-centauri', name: 'Alpha Centauri', type: 'mainSequence', position: { x: 250, y: 150 }, radius: 18, color: '#fbbf24', luminosity: 5.4e26, planets: 3, habitable: true },
  { id: 'sirius', name: 'Sirius', type: 'mainSequence', position: { x: 600, y: 200 }, radius: 15, color: '#93c5fd', luminosity: 9.4e27, planets: 2, habitable: false },
  { id: 'betelgeuse', name: 'Betelgeuse', type: 'redGiant', position: { x: 150, y: 400 }, radius: 35, color: '#ef4444', luminosity: 1.26e31, planets: 0, habitable: false },
  { id: 'sagittarius-a', name: 'Sgr A*', type: 'blackHole', position: { x: 700, y: 450 }, radius: 25, color: '#000000', luminosity: 0, planets: 0, habitable: false },
  { id: 'crab-pulsar', name: 'Crab Pulsar', type: 'pulsar', position: { x: 550, y: 400 }, radius: 12, color: '#a855f7', luminosity: 7.5e31, planets: 1, habitable: false },
  { id: 'vega', name: 'Vega', type: 'mainSequence', position: { x: 350, y: 100 }, radius: 16, color: '#93c5fd', luminosity: 4.1e26, planets: 4, habitable: true },
  { id: 'proxima', name: 'Proxima b', type: 'mainSequence', position: { x: 180, y: 250 }, radius: 10, color: '#ef4444', luminosity: 1.7e24, planets: 2, habitable: true },
];

const NEBULAE: Nebula[] = [
  { id: 'orion', name: 'Orion Nebula', position: { x: 300, y: 250 }, radius: 80, color: '#a855f7', density: 0.7, dangerLevel: 2 },
  { id: 'eagle', name: 'Eagle Nebula', position: { x: 550, y: 300 }, radius: 60, color: '#f472b6', density: 0.5, dangerLevel: 1 },
  { id: 'crab', name: 'Crab Nebula', position: { x: 500, y: 450 }, radius: 50, color: '#ef4444', density: 0.9, dangerLevel: 5 },
  { id: 'ring', name: 'Ring Nebula', position: { x: 200, y: 350 }, radius: 40, color: '#06b6d4', density: 0.3, dangerLevel: 3 },
];

const COSMIC_DRONES: CosmicDrone[] = [
  { id: 'CD-001', name: 'Andromeda Scout', type: 'explorer', galaxy: 'Milky Way', sector: 'Alpha', position: { x: 400, y: 300, z: 0 }, velocity: { x: 2, y: 1, z: 0 }, fuel: 92, shield: 85, warpDrive: 78, status: 'active', mission: 'Deep Space Survey', threatLevel: 0, scanRadius: 50, cargoCapacity: 100, cargo: 15 },
  { id: 'CD-002', name: 'Nebula Harvester', type: 'harvester', galaxy: 'Milky Way', sector: 'Beta', position: { x: 300, y: 250, z: 0 }, velocity: { x: 0.5, y: 0.5, z: 0 }, fuel: 65, shield: 90, warpDrive: 45, status: 'mining', mission: 'Nebula Gas Collection', threatLevel: 2, scanRadius: 30, cargoCapacity: 200, cargo: 145 },
  { id: 'CD-003', name: 'Wormhole Mapper', type: 'scanner', galaxy: 'Milky Way', sector: 'Gamma', position: { x: 700, y: 450, z: 0 }, velocity: { x: 3, y: 0, z: 0 }, fuel: 40, shield: 60, warpDrive: 95, status: 'warping', mission: 'Gravitational Anomaly Detection', threatLevel: 8, scanRadius: 80, cargoCapacity: 50, cargo: 20 },
  { id: 'CD-004', name: 'Dyson Builder', type: 'builder', galaxy: 'Milky Way', sector: 'Delta', position: { x: 150, y: 400, z: 0 }, velocity: { x: 0, y: 0, z: 0 }, fuel: 78, shield: 95, warpDrive: 0, status: 'active', mission: 'Dyson Sphere Construction', threatLevel: 0, scanRadius: 100, cargoCapacity: 500, cargo: 380 },
  { id: 'CD-005', name: 'Void Guardian', type: 'guardian', galaxy: 'Milky Way', sector: 'Epsilon', position: { x: 550, y: 100, z: 0 }, velocity: { x: 1, y: -1, z: 0 }, fuel: 55, shield: 100, warpDrive: 30, status: 'combat', mission: 'Hostile Entity Neutralization', threatLevel: 10, scanRadius: 40, cargoCapacity: 80, cargo: 60 },
  { id: 'CD-006', name: 'Quantum Surveyor', type: 'scanner', galaxy: 'Milky Way', sector: 'Zeta', position: { x: 250, y: 150, z: 0 }, velocity: { x: 0.8, y: 0.6, z: 0 }, fuel: 88, shield: 70, warpDrive: 60, status: 'active', mission: 'Quantum Entanglement Mapping', threatLevel: 1, scanRadius: 60, cargoCapacity: 75, cargo: 10 },
];

const DRONE_COLORS: Record<string, string> = { explorer: '#00d4ff', harvester: '#00ff88', scanner: '#a855f7', builder: '#fbbf24', guardian: '#ef4444' };

export default function GalaxyExploration() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [drones, setDrones] = useState<CosmicDrone[]>(COSMIC_DRONES);
  const [selectedDrone, setSelectedDrone] = useState<CosmicDrone | null>(null);
  const [isRunning, setIsRunning] = useState(true);
  const [showNebulae, setShowNebulae] = useState(true);
  const [showScanRadius, setShowScanRadius] = useState(true);
  const [showWarpLines, setShowWarpLines] = useState(true);
  const [galaxyZoom, setGalaxyZoom] = useState(1);
  const [threatMap, setThreatMap] = useState(false);
  const animRef = useRef<number>(0);

  // Galaxy canvas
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

      // Cosmic background with nebulae glow
      NEBULAE.forEach(neb => {
        const gradient = ctx.createRadialGradient(neb.position.x, neb.position.y, 0, neb.position.x, neb.position.y, neb.radius);
        gradient.addColorStop(0, neb.color + '30');
        gradient.addColorStop(0.5, neb.color + '15');
        gradient.addColorStop(1, neb.color + '00');
        ctx.fillStyle = gradient;
        ctx.beginPath();
        ctx.arc(neb.position.x, neb.position.y, neb.radius, 0, Math.PI * 2);
        ctx.fill();

        if (showNebulae) {
          ctx.fillStyle = neb.color + '66';
          ctx.font = '8px JetBrains Mono';
          ctx.textAlign = 'center';
          ctx.fillText(neb.name, neb.position.x, neb.position.y + neb.radius + 10);
        }
      });

      // Starfield (dense)
      for (let i = 0; i < 300; i++) {
        const sx = (Math.sin(i * 127.1) * 0.5 + 0.5) * w;
        const sy = (Math.cos(i * 311.7) * 0.5 + 0.5) * h;
        const brightness = 0.2 + Math.sin(time * 0.5 + i) * 0.15;
        ctx.beginPath();
        ctx.arc(sx, sy, Math.random() * 0.4 + 0.2, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(255,255,255,${brightness})`;
        ctx.fill();
      }

      // Star systems
      STAR_SYSTEMS.forEach(sys => {
        // Glow
        const glowGrad = ctx.createRadialGradient(sys.position.x, sys.position.y, 0, sys.position.x, sys.position.y, sys.radius * 2);
        glowGrad.addColorStop(0, sys.color + '88');
        glowGrad.addColorStop(0.5, sys.color + '22');
        glowGrad.addColorStop(1, sys.color + '00');
        ctx.fillStyle = glowGrad;
        ctx.beginPath();
        ctx.arc(sys.position.x, sys.position.y, sys.radius * 2, 0, Math.PI * 2);
        ctx.fill();

        // Star body
        ctx.beginPath();
        ctx.arc(sys.position.x, sys.position.y, sys.radius, 0, Math.PI * 2);
        ctx.fillStyle = sys.color;
        ctx.fill();

        // Special effects for black holes
        if (sys.type === 'blackHole') {
          for (let r = 0; r < 3; r++) {
            ctx.beginPath();
            ctx.arc(sys.position.x, sys.position.y, sys.radius + 10 + r * 8, time + r, time + r + Math.PI * 1.5);
            ctx.strokeStyle = '#a855f744';
            ctx.lineWidth = 2;
            ctx.stroke();
          }
        }

        // Pulsar beams
        if (sys.type === 'pulsar') {
          ctx.save();
          ctx.translate(sys.position.x, sys.position.y);
          ctx.rotate(time * 3);
          ctx.beginPath();
          ctx.moveTo(0, -sys.radius - 30);
          ctx.lineTo(0, sys.radius + 30);
          ctx.strokeStyle = '#a855f766';
          ctx.lineWidth = 2;
          ctx.stroke();
          ctx.restore();
        }

        ctx.fillStyle = '#ffffff';
        ctx.font = '9px JetBrains Mono';
        ctx.textAlign = 'center';
        ctx.fillText(sys.name, sys.position.x, sys.position.y + sys.radius + 12);
      });

      // Drones
      drones.forEach(drone => {
        // Update position
        drone.position.x += drone.velocity.x * 0.5;
        drone.position.y += drone.velocity.y * 0.5;

        // Bounce
        if (drone.position.x < 50 || drone.position.x > w - 50) drone.velocity.x *= -1;
        if (drone.position.y < 50 || drone.position.y > h - 50) drone.velocity.y *= -1;

        const color = DRONE_COLORS[drone.type];

        // Scan radius
        if (showScanRadius && drone.scanRadius > 0) {
          ctx.beginPath();
          ctx.arc(drone.position.x, drone.position.y, drone.scanRadius / 2, 0, Math.PI * 2);
          ctx.strokeStyle = color + '33';
          ctx.lineWidth = 1;
          ctx.setLineDash([3, 3]);
          ctx.stroke();
          ctx.setLineDash([]);

          // Scanning pulse
          const pulseRadius = (time * 30 + drone.scanRadius) % drone.scanRadius;
          ctx.beginPath();
          ctx.arc(drone.position.x, drone.position.y, pulseRadius / 2, 0, Math.PI * 2);
          ctx.strokeStyle = color + '22';
          ctx.lineWidth = 1;
          ctx.stroke();
        }

        // Threat map
        if (threatMap && drone.threatLevel > 5) {
          ctx.beginPath();
          ctx.arc(drone.position.x, drone.position.y, 30, 0, Math.PI * 2);
          ctx.fillStyle = `rgba(255, 0, 0, ${drone.threatLevel / 20})`;
          ctx.fill();
        }

        // Drone body
        ctx.beginPath();
        ctx.arc(drone.position.x, drone.position.y, 5, 0, Math.PI * 2);
        ctx.fillStyle = drone.status === 'combat' ? '#ff0000' : color;
        ctx.fill();

        // Glow
        ctx.beginPath();
        ctx.arc(drone.position.x, drone.position.y, 8, 0, Math.PI * 2);
        ctx.strokeStyle = color + '88';
        ctx.lineWidth = 1;
        ctx.stroke();

        // Warp trail
        if (drone.status === 'warping' && showWarpLines) {
          for (let t = 1; t < 8; t++) {
            ctx.beginPath();
            ctx.arc(drone.position.x - drone.velocity.x * t * 3, drone.position.y - drone.velocity.y * t * 3, 2, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(168, 85, 247, ${0.5 - t * 0.06})`;
            ctx.fill();
          }
        }

        // Selection indicator
        if (selectedDrone?.id === drone.id) {
          ctx.beginPath();
          ctx.arc(drone.position.x, drone.position.y, 12, 0, Math.PI * 2);
          ctx.strokeStyle = '#00d4ff';
          ctx.lineWidth = 2;
          ctx.setLineDash([3, 3]);
          ctx.stroke();
          ctx.setLineDash([]);
        }

        ctx.fillStyle = '#ffffff';
        ctx.font = '7px JetBrains Mono';
        ctx.textAlign = 'center';
        ctx.fillText(drone.id, drone.position.x, drone.position.y - 10);
      });

      animRef.current = requestAnimationFrame(animate);
    };

    animate();
    return () => cancelAnimationFrame(animRef.current);
  }, [drones, isRunning, showNebulae, showScanRadius, showWarpLines, threatMap, selectedDrone]);

  // Telemetry
  useEffect(() => {
    if (!isRunning) return;
    const interval = setInterval(() => {
      setDrones(prev => prev.map(d => ({
        ...d,
        fuel: Math.max(0, d.fuel - (d.status === 'active' ? 0.08 : 0.03)),
        shield: Math.max(0, Math.min(100, d.shield + (Math.random() - 0.5) * 2)),
        warpDrive: Math.max(0, Math.min(100, d.warpDrive + (Math.random() - 0.5) * 3)),
        cargo: Math.min(d.cargoCapacity, d.cargo + (d.status === 'mining' ? 0.5 : 0)),
      })));
    }, 2000);
    return () => clearInterval(interval);
  }, [isRunning]);

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Sparkles className="w-6 h-6 text-neon-purple" /> Galaxy Exploration
        </h1>
        <p className="text-sm text-gray-500 mt-1">Interstellar drone fleet management & cosmic navigation</p>
      </motion.div>

      <div className="flex flex-wrap gap-2">
        {[
          { label: 'Explore All', icon: Eye, action: () => {} },
          { label: 'Warp Fleet', icon: Rocket, action: () => setDrones(prev => prev.map(d => ({ ...d, status: 'warping' as const }))) },
          { label: 'Defense Mode', icon: Shield, action: () => setDrones(prev => prev.map(d => ({ ...d, status: 'combat' as const }))) },
          { label: 'Mine Nebulae', icon: Target, action: () => {} },
        ].map(btn => (
          <button key={btn.label} onClick={btn.action} className="flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-mono bg-dark-700 hover:bg-dark-600 text-gray-300 hover:text-white border border-dark-500 transition-all">
            <btn.icon className="w-3 h-3 text-neon-purple" />
            {btn.label}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 glass-panel p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Globe className="w-4 h-4 text-neon-purple" /> Galactic View
            </h3>
            <div className="flex items-center gap-2">
              <button onClick={() => setShowNebulae(!showNebulae)} className={`p-1.5 rounded ${showNebulae ? 'bg-neon-purple/20 text-neon-purple' : 'bg-dark-700 text-gray-400'}`}><Layers className="w-3 h-3" /></button>
              <button onClick={() => setShowScanRadius(!showScanRadius)} className={`p-1.5 rounded ${showScanRadius ? 'bg-neon-blue/20 text-neon-blue' : 'bg-dark-700 text-gray-400'}`}><Navigation className="w-3 h-3" /></button>
              <button onClick={() => setShowWarpLines(!showWarpLines)} className={`p-1.5 rounded ${showWarpLines ? 'bg-neon-green/20 text-neon-green' : 'bg-dark-700 text-gray-400'}`}><ArrowUpRight className="w-3 h-3" /></button>
              <button onClick={() => setThreatMap(!threatMap)} className={`p-1.5 rounded ${threatMap ? 'bg-red-500/20 text-red-400' : 'bg-dark-700 text-gray-400'}`}><AlertTriangle className="w-3 h-3" /></button>
              <button onClick={() => setIsRunning(!isRunning)} className={`p-1.5 rounded ${isRunning ? 'bg-neon-green/20 text-neon-green' : 'bg-red-500/20 text-red-400'}`}>
                {isRunning ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
              </button>
            </div>
          </div>
          <canvas ref={canvasRef} className="w-full h-[420px] bg-black rounded-lg" />
        </div>

        <div className="space-y-4">
          <div className="glass-panel p-4">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Rocket className="w-4 h-4 text-neon-purple" /> Drone Fleet
            </h3>
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {drones.map(drone => (
                <button key={drone.id} onClick={() => setSelectedDrone(drone)}
                  className={`w-full text-left p-2 rounded-lg text-xs transition-all ${selectedDrone?.id === drone.id ? 'bg-cyber-900/40 border border-cyber-500' : 'bg-dark-700 hover:bg-dark-600 border border-transparent'}`}>
                  <div className="flex justify-between items-center">
                    <span className="text-white font-mono">{drone.id}</span>
                    <span className={`text-[10px] px-1.5 py-0.5 rounded ${drone.status === 'active' ? 'bg-neon-green/20 text-neon-green' : drone.status === 'combat' ? 'bg-red-500/20 text-red-400' : 'bg-neon-purple/20 text-neon-purple'}`}>
                      {drone.status}
                    </span>
                  </div>
                  <div className="text-gray-500 mt-1">{drone.name}</div>
                </button>
              ))}
            </div>
          </div>

          {selectedDrone && (
            <div className="glass-panel p-4">
              <h3 className="text-sm font-semibold text-white mb-3">{selectedDrone.name}</h3>
              <div className="space-y-2 text-xs">
                {[
                  { label: 'Type', value: selectedDrone.type, color: 'text-neon-purple' },
                  { label: 'Sector', value: selectedDrone.sector, color: 'text-neon-blue' },
                  { label: 'Fuel', value: `${selectedDrone.fuel.toFixed(1)}%`, color: selectedDrone.fuel < 30 ? 'text-red-400' : 'text-neon-green' },
                  { label: 'Shield', value: `${selectedDrone.shield.toFixed(1)}%`, color: 'text-neon-blue' },
                  { label: 'Warp Drive', value: `${selectedDrone.warpDrive.toFixed(1)}%`, color: 'text-neon-purple' },
                  { label: 'Threat', value: `${selectedDrone.threatLevel}/10`, color: selectedDrone.threatLevel > 5 ? 'text-red-400' : 'text-neon-green' },
                  { label: 'Cargo', value: `${selectedDrone.cargo}/${selectedDrone.cargoCapacity}`, color: 'text-neon-orange' },
                  { label: 'Scan', value: `${selectedDrone.scanRadius} AU`, color: 'text-neon-blue' },
                ].map(item => (
                  <div key={item.label} className="flex justify-between">
                    <span className="text-gray-500">{item.label}</span>
                    <span className={`font-mono ${item.color}`}>{item.value}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="glass-panel p-4">
            <h3 className="text-sm font-semibold text-white mb-3">Fuel Distribution</h3>
            <div className="h-20">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={drones.map(d => ({ name: d.id.split('-')[1], fuel: d.fuel }))}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                  <XAxis dataKey="name" tick={{ fontSize: 8, fill: '#6b7280' }} />
                  <YAxis tick={{ fontSize: 8, fill: '#6b7280' }} />
                  <Tooltip contentStyle={{ background: '#0d1117', border: '1px solid #1a1a2e', borderRadius: 8, fontSize: 10 }} />
                  <Area type="monotone" dataKey="fuel" stroke="#a855f7" fill="#a855f722" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

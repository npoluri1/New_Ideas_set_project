import { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import {
  Rocket, Satellite, Globe, Navigation, Zap, Battery, Wifi,
  AlertTriangle, Play, Pause, RotateCcw, ChevronDown, Activity,
  Target, Radio, Shield, ArrowUpRight, TrendingUp, Eye
} from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, LineChart, Line } from 'recharts';

interface Spacecraft {
  id: string;
  name: string;
  type: 'satellite' | 'rover' | 'probe' | 'station' | 'shuttle';
  orbit: { altitude: number; inclination: number; period: number; eccentricity: number };
  position: { x: number; y: number; z: number };
  velocity: { x: number; y: number; z: number };
  fuel: number;
  power: number;
  status: 'operational' | 'standby' | 'emergency' | 'maintenance';
  mission: string;
  dataRate: number;
  temperature: number;
  signalStrength: number;
}

interface OrbitalBody {
  id: string;
  name: string;
  type: 'planet' | 'moon' | 'asteroid' | 'star';
  position: { x: number; y: number };
  radius: number;
  color: string;
  mass: number;
}

const SPACECRAFT_DATA: Spacecraft[] = [
  { id: 'SAT-001', name: 'Hubble II', type: 'satellite', orbit: { altitude: 547, inclination: 28.5, period: 95.4, eccentricity: 0.0002 }, position: { x: 300, y: 200, z: 50 }, velocity: { x: 7.66, y: 0, z: 0 }, fuel: 87, power: 94, status: 'operational', mission: 'Deep Space Observation', dataRate: 2.4, temperature: -157, signalStrength: 98 },
  { id: 'SAT-002', name: 'Mars Pathfinder', type: 'probe', orbit: { altitude: 0, inclination: 0, period: 0, eccentricity: 0 }, position: { x: 500, y: 300, z: 0 }, velocity: { x: 11.1, y: 0, z: 0 }, fuel: 45, power: 78, status: 'operational', mission: 'Mars Surface Exploration', dataRate: 0.5, temperature: -63, signalStrength: 72 },
  { id: 'SAT-003', name: 'ISS-Zeta', type: 'station', orbit: { altitude: 408, inclination: 51.6, period: 92.7, eccentricity: 0.0007 }, position: { x: 250, y: 150, z: 30 }, velocity: { x: 7.66, y: 0, z: 0 }, fuel: 92, power: 99, status: 'operational', mission: 'Continuous Habitation', dataRate: 300, temperature: 22, signalStrength: 99 },
  { id: 'SAT-004', name: 'Juno-7', type: 'probe', orbit: { altitude: 4800, inclination: 3.0, period: 4320, eccentricity: 0.45 }, position: { x: 600, y: 100, z: 0 }, velocity: { x: 14.3, y: 0, z: 0 }, fuel: 23, power: 65, status: 'standby', mission: 'Jupiter Orbital Insertion', dataRate: 0.1, temperature: -145, signalStrength: 45 },
  { id: 'SAT-005', name: 'Ceres Miner', type: 'rover', orbit: { altitude: 0, inclination: 0, period: 0, eccentricity: 0 }, position: { x: 150, y: 350, z: 0 }, velocity: { x: 0, y: 0, z: 0 }, fuel: 34, power: 52, status: 'emergency', mission: 'Asteroid Belt Mining', dataRate: 0.8, temperature: -180, signalStrength: 30 },
  { id: 'SAT-006', name: 'Voyager III', type: 'shuttle', orbit: { altitude: 0, inclination: 0, period: 0, eccentricity: 0 }, position: { x: 400, y: 400, z: 100 }, velocity: { x: 5.2, y: 0, z: 0 }, fuel: 67, power: 88, status: 'operational', mission: 'Interstellar Relay', dataRate: 1.2, temperature: -200, signalStrength: 15 },
];

const ORBITAL_BODIES: OrbitalBody[] = [
  { id: 'earth', name: 'Earth', type: 'planet', position: { x: 200, y: 200 }, radius: 60, color: '#3b82f6', mass: 5.97e24 },
  { id: 'moon', name: 'Moon', type: 'moon', position: { x: 320, y: 180 }, radius: 15, color: '#94a3b8', mass: 7.34e22 },
  { id: 'mars', name: 'Mars', type: 'planet', position: { x: 500, y: 300 }, radius: 35, color: '#ef4444', mass: 6.42e23 },
  { id: 'asteroid1', name: 'Vesta', type: 'asteroid', position: { x: 380, y: 120 }, radius: 8, color: '#a3a3a3', mass: 2.59e20 },
  { id: 'sun', name: 'Sol', type: 'star', position: { x: 50, y: 50 }, radius: 40, color: '#fbbf24', mass: 1.989e30 },
];

const PHYSICS_FORMULAS = [
  { name: 'Orbital Velocity', formula: 'v = √(GM/r)', value: (G: number, M: number, r: number) => Math.sqrt(G * M / r), unit: 'km/s' },
  { name: 'Escape Velocity', formula: 'v_e = √(2GM/r)', value: (G: number, M: number, r: number) => Math.sqrt(2 * G * M / r), unit: 'km/s' },
  { name: 'Orbital Period', formula: 'T = 2π√(r³/GM)', value: (G: number, M: number, r: number) => 2 * Math.PI * Math.sqrt(Math.pow(r, 3) / (G * M)), unit: 's' },
  { name: 'Gravitational Force', formula: 'F = GMm/r²', value: (G: number, M: number, r: number) => G * M / (r * r), unit: 'N' },
  { name: 'Kinetic Energy', formula: 'KE = ½mv²', value: (G: number, M: number, r: number) => 0.5 * M * Math.pow(Math.sqrt(G * M / r), 2), unit: 'J' },
  { name: 'Angular Momentum', formula: 'L = mvr', value: (G: number, M: number, r: number) => M * Math.sqrt(G * M / r) * r, unit: 'kg·m²/s' },
];

export default function SpaceRobotics() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [spacecraft, setSpacecraft] = useState<Spacecraft[]>(SPACECRAFT_DATA);
  const [selectedCraft, setSelectedCraft] = useState<Spacecraft | null>(null);
  const [isRunning, setIsRunning] = useState(true);
  const [timeScale, setTimeScale] = useState(1);
  const [showOrbits, setShowOrbits] = useState(true);
  const [showVectors, setShowVectors] = useState(true);
  const [showZones, setShowZones] = useState(false);
  const [activeFormula, setActiveFormula] = useState(0);
  const animRef = useRef<number>(0);

  // Orbital mechanics canvas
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
      time += 0.01 * timeScale;
      ctx.clearRect(0, 0, w, h);

      // Starfield
      for (let i = 0; i < 100; i++) {
        const sx = (Math.sin(i * 127.1 + time * 0.01) * 0.5 + 0.5) * w;
        const sy = (Math.cos(i * 311.7 + time * 0.01) * 0.5 + 0.5) * h;
        ctx.beginPath();
        ctx.arc(sx, sy, Math.random() * 0.5 + 0.3, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(255,255,255,${0.3 + Math.sin(time + i) * 0.2})`;
        ctx.fill();
      }

      // Draw orbital bodies
      ORBITAL_BODIES.forEach(body => {
        const gradient = ctx.createRadialGradient(body.position.x, body.position.y, 0, body.position.x, body.position.y, body.radius);
        gradient.addColorStop(0, body.color);
        gradient.addColorStop(1, body.color + '44');
        ctx.beginPath();
        ctx.arc(body.position.x, body.position.y, body.radius, 0, Math.PI * 2);
        ctx.fillStyle = gradient;
        ctx.fill();

        // Glow
        ctx.beginPath();
        ctx.arc(body.position.x, body.position.y, body.radius + 5, 0, Math.PI * 2);
        ctx.strokeStyle = body.color + '33';
        ctx.lineWidth = 2;
        ctx.stroke();

        // Name
        ctx.fillStyle = '#ffffff';
        ctx.font = '9px JetBrains Mono';
        ctx.textAlign = 'center';
        ctx.fillText(body.name, body.position.x, body.position.y + body.radius + 12);
      });

      // Draw orbit paths and spacecraft
      spacecraft.forEach((craft, i) => {
        if (craft.orbit.altitude > 0 && showOrbits) {
          const earth = ORBITAL_BODIES[0];
          const orbitRadius = craft.orbit.altitude / 10;
          ctx.beginPath();
          ctx.ellipse(earth.position.x, earth.position.y, orbitRadius, orbitRadius * (1 - craft.orbit.eccentricity), craft.orbit.inclination * Math.PI / 180, 0, Math.PI * 2);
          ctx.strokeStyle = craft.status === 'operational' ? '#00d4ff33' : '#ff006633';
          ctx.lineWidth = 1;
          ctx.setLineDash([4, 4]);
          ctx.stroke();
          ctx.setLineDash([]);

          // Update spacecraft position on orbit
          const angle = time * (craft.orbit.period > 0 ? 1 / craft.orbit.period : 0.5) + i * 0.7;
          craft.position.x = earth.position.x + Math.cos(angle * 10) * orbitRadius;
          craft.position.y = earth.position.y + Math.sin(angle * 10) * orbitRadius * (1 - craft.orbit.eccentricity);
        } else if (craft.type === 'rover') {
          // Rover on Mars surface
          craft.position.x = ORBITAL_BODIES[2].position.x + Math.sin(time * 0.1 + i) * 30;
          craft.position.y = ORBITAL_BODIES[2].position.y + Math.cos(time * 0.1 + i) * 15;
        }

        // Draw spacecraft
        const craftColors: Record<string, string> = { satellite: '#00d4ff', rover: '#ef4444', probe: '#a855f7', station: '#00ff88', shuttle: '#fbbf24' };
        const color = craftColors[craft.type];

        ctx.beginPath();
        ctx.arc(craft.position.x, craft.position.y, 6, 0, Math.PI * 2);
        ctx.fillStyle = craft.status === 'emergency' ? '#ff0000' : color;
        ctx.fill();

        // Glow ring
        ctx.beginPath();
        ctx.arc(craft.position.x, craft.position.y, 10, 0, Math.PI * 2);
        ctx.strokeStyle = color + '66';
        ctx.lineWidth = 1;
        ctx.stroke();

        // Velocity vectors
        if (showVectors) {
          const vx = craft.velocity.x * 5;
          const vy = craft.velocity.y * 5;
          ctx.beginPath();
          ctx.moveTo(craft.position.x, craft.position.y);
          ctx.lineTo(craft.position.x + vx, craft.position.y + vy);
          ctx.strokeStyle = '#00ff88';
          ctx.lineWidth = 1.5;
          ctx.stroke();

          // Arrow head
          const angle = Math.atan2(vy, vx);
          ctx.beginPath();
          ctx.moveTo(craft.position.x + vx, craft.position.y + vy);
          ctx.lineTo(craft.position.x + vx - 5 * Math.cos(angle - 0.4), craft.position.y + vy - 5 * Math.sin(angle - 0.4));
          ctx.lineTo(craft.position.x + vx - 5 * Math.cos(angle + 0.4), craft.position.y + vy - 5 * Math.sin(angle + 0.4));
          ctx.fillStyle = '#00ff88';
          ctx.fill();
        }

        // Label
        ctx.fillStyle = '#ffffff';
        ctx.font = '7px JetBrains Mono';
        ctx.textAlign = 'center';
        ctx.fillText(craft.id, craft.position.x, craft.position.y - 10);
      });

      // Danger zones
      if (showZones) {
        ctx.beginPath();
        ctx.arc(ORBITAL_BODIES[3].position.x, ORBITAL_BODIES[3].position.y, 40, 0, Math.PI * 2);
        ctx.fillStyle = 'rgba(255, 0, 0, 0.1)';
        ctx.fill();
        ctx.strokeStyle = 'rgba(255, 0, 0, 0.3)';
        ctx.lineWidth = 1;
        ctx.stroke();
        ctx.fillStyle = '#ff6666';
        ctx.font = '8px JetBrains Mono';
        ctx.fillText('HAZARD ZONE', ORBITAL_BODIES[3].position.x, ORBITAL_BODIES[3].position.y + 50);
      }

      animRef.current = requestAnimationFrame(animate);
    };

    animate();
    return () => cancelAnimationFrame(animRef.current);
  }, [spacecraft, isRunning, timeScale, showOrbits, showVectors, showZones]);

  // Telemetry updates
  useEffect(() => {
    if (!isRunning) return;
    const interval = setInterval(() => {
      setSpacecraft(prev => prev.map(c => ({
        ...c,
        fuel: Math.max(0, c.fuel - (c.status === 'operational' ? 0.05 : 0.01)),
        power: Math.max(0, Math.min(100, c.power + (Math.random() - 0.5) * 2)),
        temperature: c.temperature + (Math.random() - 0.5) * 5,
        signalStrength: Math.max(0, Math.min(100, c.signalStrength + (Math.random() - 0.5) * 3)),
        dataRate: Math.max(0.01, c.dataRate + (Math.random() - 0.5) * 0.1),
      })));
    }, 2000);
    return () => clearInterval(interval);
  }, [isRunning]);

  const G = 6.674e-11;
  const M_earth = 5.97e24;
  const R_earth = 6.371e6;

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Rocket className="w-6 h-6 text-neon-blue" /> Space Robotics Control
        </h1>
        <p className="text-sm text-gray-500 mt-1">Orbital mechanics, spacecraft telemetry & deep space operations</p>
      </motion.div>

      {/* Quick Actions */}
      <div className="flex flex-wrap gap-2">
        {[
          { label: 'Track All', icon: Target, action: () => setSelectedCraft(null) },
          { label: 'Emergency', icon: AlertTriangle, action: () => setSpacecraft(prev => prev.map(c => c.fuel < 30 ? { ...c, status: 'emergency' as const } : c)) },
          { label: 'Sync Orbits', icon: Navigation, action: () => {} },
          { label: 'Deploy Sat', icon: Satellite, action: () => {} },
        ].map(btn => (
          <button key={btn.label} onClick={btn.action} className="flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-mono bg-dark-700 hover:bg-dark-600 text-gray-300 hover:text-white border border-dark-500 transition-all">
            <btn.icon className="w-3 h-3 text-neon-blue" />
            {btn.label}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Orbital View */}
        <div className="lg:col-span-2 glass-panel p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Globe className="w-4 h-4 text-neon-blue" /> Orbital Visualization
            </h3>
            <div className="flex items-center gap-2">
              <button onClick={() => setShowOrbits(!showOrbits)} className={`p-1.5 rounded ${showOrbits ? 'bg-neon-blue/20 text-neon-blue' : 'bg-dark-700 text-gray-400'}`}><Navigation className="w-3 h-3" /></button>
              <button onClick={() => setShowVectors(!showVectors)} className={`p-1.5 rounded ${showVectors ? 'bg-neon-green/20 text-neon-green' : 'bg-dark-700 text-gray-400'}`}><ArrowUpRight className="w-3 h-3" /></button>
              <button onClick={() => setShowZones(!showZones)} className={`p-1.5 rounded ${showZones ? 'bg-red-500/20 text-red-400' : 'bg-dark-700 text-gray-400'}`}><Shield className="w-3 h-3" /></button>
              <button onClick={() => setIsRunning(!isRunning)} className={`p-1.5 rounded ${isRunning ? 'bg-neon-green/20 text-neon-green' : 'bg-red-500/20 text-red-400'}`}>
                {isRunning ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
              </button>
            </div>
          </div>
          <canvas ref={canvasRef} className="w-full h-[420px] bg-dark-900 rounded-lg" />

          <div className="mt-3 flex items-center gap-3">
            <span className="text-[10px] font-mono text-gray-500">Time Scale</span>
            <input type="range" min={0.1} max={10} step={0.1} value={timeScale}
              onChange={(e) => setTimeScale(parseFloat(e.target.value))}
              className="flex-1 h-1 bg-dark-600 rounded-full appearance-none cursor-pointer" />
            <span className="text-[10px] font-mono text-neon-blue">{timeScale.toFixed(1)}x</span>
          </div>
        </div>

        {/* Right Panel */}
        <div className="space-y-4">
          {/* Spacecraft List */}
          <div className="glass-panel p-4">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Satellite className="w-4 h-4 text-neon-purple" /> Fleet Status
            </h3>
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {spacecraft.map(craft => (
                <button key={craft.id} onClick={() => setSelectedCraft(craft)}
                  className={`w-full text-left p-2 rounded-lg text-xs transition-all ${selectedCraft?.id === craft.id ? 'bg-cyber-900/40 border border-cyber-500' : 'bg-dark-700 hover:bg-dark-600 border border-transparent'}`}>
                  <div className="flex justify-between items-center">
                    <span className="text-white font-mono">{craft.id}</span>
                    <span className={`text-[10px] px-1.5 py-0.5 rounded ${craft.status === 'operational' ? 'bg-neon-green/20 text-neon-green' : craft.status === 'emergency' ? 'bg-red-500/20 text-red-400' : 'bg-yellow-500/20 text-yellow-400'}`}>
                      {craft.status}
                    </span>
                  </div>
                  <div className="flex justify-between mt-1">
                    <span className="text-gray-500">{craft.name}</span>
                    <span className="text-gray-400">{craft.type}</span>
                  </div>
                </button>
              ))}
            </div>
          </div>

          {/* Selected Craft Details */}
          {selectedCraft && (
            <div className="glass-panel p-4">
              <h3 className="text-sm font-semibold text-white mb-3">{selectedCraft.name}</h3>
              <div className="space-y-2 text-xs">
                {[
                  { label: 'Altitude', value: `${selectedCraft.orbit.altitude} km`, color: 'text-neon-blue' },
                  { label: 'Inclination', value: `${selectedCraft.orbit.inclination}°`, color: 'text-neon-purple' },
                  { label: 'Period', value: `${selectedCraft.orbit.period} min`, color: 'text-neon-green' },
                  { label: 'Fuel', value: `${selectedCraft.fuel.toFixed(1)}%`, color: selectedCraft.fuel < 30 ? 'text-red-400' : 'text-neon-green' },
                  { label: 'Power', value: `${selectedCraft.power.toFixed(1)}%`, color: 'text-neon-orange' },
                  { label: 'Temp', value: `${selectedCraft.temperature.toFixed(0)}°C`, color: 'text-neon-blue' },
                  { label: 'Signal', value: `${selectedCraft.signalStrength.toFixed(1)}%`, color: 'text-neon-green' },
                  { label: 'Data Rate', value: `${selectedCraft.dataRate.toFixed(2)} Mbps`, color: 'text-neon-purple' },
                ].map(item => (
                  <div key={item.label} className="flex justify-between">
                    <span className="text-gray-500">{item.label}</span>
                    <span className={`font-mono ${item.color}`}>{item.value}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Physics Formulas */}
          <div className="glass-panel p-4">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Zap className="w-4 h-4 text-neon-orange" /> Orbital Physics
            </h3>
            <div className="space-y-2">
              {PHYSICS_FORMULAS.map((f, i) => (
                <button key={i} onClick={() => setActiveFormula(i)}
                  className={`w-full text-left p-2 rounded-lg text-xs transition-all ${activeFormula === i ? 'bg-cyber-900/40 border border-cyber-500' : 'bg-dark-700 hover:bg-dark-600 border border-transparent'}`}>
                  <div className="text-white font-medium">{f.name}</div>
                  <div className="text-neon-blue font-mono text-[10px] mt-0.5">{f.formula}</div>
                </button>
              ))}
            </div>
            <div className="mt-3 p-2 bg-dark-900 rounded-lg">
              <div className="text-[10px] text-gray-500">Live Calculation</div>
              <div className="text-neon-green font-mono text-sm">
                {PHYSICS_FORMULAS[activeFormula].name}: {PHYSICS_FORMULAS[activeFormula].value(G, M_earth, R_earth + (selectedCraft?.orbit.altitude || 408) * 1000).toExponential(3)} {PHYSICS_FORMULAS[activeFormula].unit}
              </div>
            </div>
          </div>

          {/* Fuel Telemetry */}
          <div className="glass-panel p-4">
            <h3 className="text-sm font-semibold text-white mb-3">Fuel Levels</h3>
            <div className="h-20">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={spacecraft.map(c => ({ name: c.id, fuel: c.fuel }))}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                  <XAxis dataKey="name" tick={{ fontSize: 8, fill: '#6b7280' }} />
                  <YAxis tick={{ fontSize: 8, fill: '#6b7280' }} />
                  <Tooltip contentStyle={{ background: '#0d1117', border: '1px solid #1a1a2e', borderRadius: 8, fontSize: 10 }} />
                  <Area type="monotone" dataKey="fuel" stroke="#00ff88" fill="#00ff8822" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

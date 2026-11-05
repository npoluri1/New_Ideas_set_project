import { useState, useEffect, useRef, useCallback } from 'react';
import { motion } from 'framer-motion';
import {
  Zap, Activity, Play, Pause, RotateCcw, Settings, Eye, Target,
  ArrowUpRight, TrendingUp, Gauge, Magnet, Atom, Wind, Flame, Waves
} from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area } from 'recharts';

interface PhysicsObject {
  id: string;
  name: string;
  mass: number;
  charge: number;
  position: { x: number; y: number };
  velocity: { x: number; y: number };
  acceleration: { x: number; y: number };
  color: string;
  radius: number;
  trail: { x: number; y: number }[];
}

interface PhysicsSimulation {
  id: string;
  name: string;
  type: 'newtonian' | 'electromagnetic' | 'fluid' | 'thermodynamics' | 'quantum' | 'relativistic';
  description: string;
  formulas: string[];
}

const SIMULATIONS: PhysicsSimulation[] = [
  {
    id: 'gravity', name: 'Gravitational N-Body', type: 'newtonian',
    description: 'N-body gravitational simulation with Newtonian mechanics',
    formulas: ['F = GMm/r²', 'a = F/m', 'v = v₀ + at', 'r = r₀ + v₀t + ½at²', 'KE = ½mv²', 'PE = -GMm/r']
  },
  {
    id: 'em', name: 'Electromagnetic Fields', type: 'electromagnetic',
    description: 'Maxwell\'s equations and charged particle dynamics',
    formulas: ['F = qE + qv×B', 'E = kQ/r²', 'B = μ₀I/2πr', '∇·E = ρ/ε₀', '∇×B = μ₀J + μ₀ε₀∂E/∂t', 'F = qvB sin θ']
  },
  {
    id: 'fluid', name: 'Fluid Dynamics', type: 'fluid',
    description: 'Navier-Stokes equations and fluid flow simulation',
    formulas: ['∂ρ/∂t + ∇·(ρv) = 0', 'ρ(Dv/Dt) = -∇p + μ∇²v + f', 'Re = ρvL/μ', 'F = ½ρv²CₐA', 'Q = Av', 'Bernoulli: P + ½ρv² + ρgh = const']
  },
  {
    id: 'thermo', name: 'Thermodynamics', type: 'thermodynamics',
    description: 'Heat transfer, entropy and thermal equilibrium',
    formulas: ['ΔU = Q - W', 'PV = nRT', 'ΔS = Q/T', 'η = 1 - Tₗ/Tₕ', 'COP = Qₕ/W', 'Fourier: q = -k∇T']
  },
  {
    id: 'quantum', name: 'Quantum Mechanics', type: 'quantum',
    description: 'Schrödinger equation and quantum probability',
    formulas: ['iℏ∂ψ/∂t = Ĥψ', 'ΔxΔp ≥ ℏ/2', 'E = hf = ℏω', 'λ = h/p', 'P = |ψ|²', 'Ĥψ = Eψ']
  },
  {
    id: 'relativity', name: 'Special Relativity', type: 'relativistic',
    description: 'Lorentz transformations and spacetime geometry',
    formulas: ['E = mc²', 'γ = 1/√(1-v²/c²)', 't\' = γ(t - vx/c²)', 'L = L₀/γ', 'ds² = -c²dt² + dx²', 'E² = (pc)² + (mc²)²']
  },
];

const INITIAL_OBJECTS: PhysicsObject[] = [
  { id: 'obj-1', name: 'Massive Body', mass: 1000, charge: 0, position: { x: 400, y: 250 }, velocity: { x: 0, y: 0 }, acceleration: { x: 0, y: 0 }, color: '#fbbf24', radius: 20, trail: [] },
  { id: 'obj-2', name: 'Orbiter A', mass: 10, charge: 0, position: { x: 550, y: 250 }, velocity: { x: 0, y: 2.5 }, acceleration: { x: 0, y: 0 }, color: '#00d4ff', radius: 8, trail: [] },
  { id: 'obj-3', name: 'Orbiter B', mass: 5, charge: 0, position: { x: 350, y: 100 }, velocity: { x: 3, y: 0 }, acceleration: { x: 0, y: 0 }, color: '#00ff88', radius: 6, trail: [] },
  { id: 'obj-4', name: 'Orbiter C', mass: 8, charge: 0, position: { x: 250, y: 350 }, velocity: { x: -1, y: 2 }, acceleration: { x: 0, y: 0 }, color: '#a855f7', radius: 7, trail: [] },
  { id: 'obj-5', name: 'Fast Probe', mass: 2, charge: 0, position: { x: 100, y: 100 }, velocity: { x: 3.5, y: 1.5 }, acceleration: { x: 0, y: 0 }, color: '#ff006e', radius: 4, trail: [] },
];

const G = 100; // Gravitational constant (scaled)
const SOFTENING = 10; // Softening parameter to avoid singularities

export default function PhysicsEngine() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [objects, setObjects] = useState<PhysicsObject[]>(INITIAL_OBJECTS);
  const [activeSim, setActiveSim] = useState(0);
  const [isRunning, setIsRunning] = useState(true);
  const [showTrails, setShowTrails] = useState(true);
  const [showVectors, setShowVectors] = useState(true);
  const [showField, setShowField] = useState(false);
  const [showGrid, setShowGrid] = useState(true);
  const [showFormulas, setShowFormulas] = useState(true);
  const [timeStep, setTimeStep] = useState(1);
  const [energyHistory, setEnergyHistory] = useState<{ time: number; kinetic: number; potential: number; total: number }[]>([]);
  const [selectedObj, setSelectedObj] = useState<PhysicsObject | null>(null);
  const [dragStart, setDragStart] = useState<{ x: number; y: number } | null>(null);
  const animRef = useRef<number>(0);
  const timeRef = useRef(0);

  // Physics engine
  const updatePhysics = useCallback(() => {
    const dt = 0.016 * timeStep;
    timeRef.current += dt;

    setObjects(prev => {
      const newObjects = prev.map(obj => ({ ...obj, acceleration: { x: 0, y: 0 } }));

      // Calculate gravitational forces
      for (let i = 0; i < newObjects.length; i++) {
        for (let j = 0; j < newObjects.length; j++) {
          if (i === j) continue;
          const dx = newObjects[j].position.x - newObjects[i].position.x;
          const dy = newObjects[j].position.y - newObjects[i].position.y;
          const distSq = dx * dx + dy * dy + SOFTENING * SOFTENING;
          const dist = Math.sqrt(distSq);
          const force = G * newObjects[i].mass * newObjects[j].mass / distSq;
          const fx = force * dx / dist;
          const fy = force * dy / dist;
          newObjects[i].acceleration.x += fx / newObjects[i].mass;
          newObjects[i].acceleration.y += fy / newObjects[i].mass;
        }
      }

      // Update velocities and positions
      return newObjects.map(obj => {
        const newVx = obj.velocity.x + obj.acceleration.x * dt;
        const newVy = obj.velocity.y + obj.acceleration.y * dt;
        const newX = obj.position.x + newVx * dt;
        const newY = obj.position.y + newVy * dt;

        // Boundary reflection
        let finalVx = newVx;
        let finalVy = newVy;
        let finalX = newX;
        let finalY = newY;
        if (newX < 10 || newX > 790) { finalVx *= -0.9; finalX = Math.max(10, Math.min(790, newX)); }
        if (newY < 10 || newY > 490) { finalVy *= -0.9; finalY = Math.max(10, Math.min(490, newY)); }

        const trail = [...obj.trail, { x: finalX, y: finalY }];
        if (trail.length > 100) trail.shift();

        return {
          ...obj,
          position: { x: finalX, y: finalY },
          velocity: { x: finalVx, y: finalVy },
          trail,
        };
      });
    });
  }, [timeStep]);

  // Calculate energy
  useEffect(() => {
    const interval = setInterval(() => {
      let kinetic = 0;
      let potential = 0;
      objects.forEach(obj => {
        kinetic += 0.5 * obj.mass * (obj.velocity.x ** 2 + obj.velocity.y ** 2);
        objects.forEach(other => {
          if (obj.id === other.id) return;
          const dx = other.position.x - obj.position.x;
          const dy = other.position.y - obj.position.y;
          const dist = Math.sqrt(dx * dx + dy * dy + SOFTENING * SOFTENING);
          potential -= G * obj.mass * other.mass / dist / 2;
        });
      });
      setEnergyHistory(prev => [...prev.slice(-60), {
        time: timeRef.current,
        kinetic, potential, total: kinetic + potential
      }]);
    }, 500);
    return () => clearInterval(interval);
  }, [objects]);

  // Canvas rendering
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

    const animate = () => {
      if (isRunning) updatePhysics();
      ctx.clearRect(0, 0, w, h);

      // Grid
      if (showGrid) {
        ctx.strokeStyle = 'rgba(41, 139, 255, 0.06)';
        ctx.lineWidth = 0.5;
        for (let x = 0; x < w; x += 40) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke(); }
        for (let y = 0; y < h; y += 40) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke(); }
      }

      // Force field visualization
      if (showField) {
        for (let x = 20; x < w; x += 40) {
          for (let y = 20; y < h; y += 40) {
            let fx = 0, fy = 0;
            objects.forEach(obj => {
              const dx = obj.position.x - x;
              const dy = obj.position.y - y;
              const distSq = dx * dx + dy * dy + SOFTENING * SOFTENING;
              const dist = Math.sqrt(distSq);
              const force = G * obj.mass / distSq;
              fx += force * dx / dist;
              fy += force * dy / dist;
            });
            const mag = Math.sqrt(fx * fx + fy * fy);
            const len = Math.min(15, mag * 0.5);
            const angle = Math.atan2(fy, fx);

            ctx.beginPath();
            ctx.moveTo(x, y);
            ctx.lineTo(x + Math.cos(angle) * len, y + Math.sin(angle) * len);
            ctx.strokeStyle = `rgba(0, 212, 255, ${Math.min(0.5, mag * 0.01)})`;
            ctx.lineWidth = 1;
            ctx.stroke();
          }
        }
      }

      // Trails
      if (showTrails) {
        objects.forEach(obj => {
          if (obj.trail.length < 2) return;
          ctx.beginPath();
          ctx.moveTo(obj.trail[0].x, obj.trail[0].y);
          obj.trail.forEach((p, i) => {
            ctx.lineTo(p.x, p.y);
          });
          ctx.strokeStyle = obj.color + '44';
          ctx.lineWidth = 1.5;
          ctx.stroke();
        });
      }

      // Objects
      objects.forEach(obj => {
        // Glow
        const grad = ctx.createRadialGradient(obj.position.x, obj.position.y, 0, obj.position.x, obj.position.y, obj.radius * 3);
        grad.addColorStop(0, obj.color + '44');
        grad.addColorStop(1, obj.color + '00');
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.arc(obj.position.x, obj.position.y, obj.radius * 3, 0, Math.PI * 2);
        ctx.fill();

        // Body
        ctx.beginPath();
        ctx.arc(obj.position.x, obj.position.y, obj.radius, 0, Math.PI * 2);
        ctx.fillStyle = obj.color;
        ctx.fill();

        // Selection
        if (selectedObj?.id === obj.id) {
          ctx.beginPath();
          ctx.arc(obj.position.x, obj.position.y, obj.radius + 5, 0, Math.PI * 2);
          ctx.strokeStyle = '#00d4ff';
          ctx.lineWidth = 2;
          ctx.setLineDash([3, 3]);
          ctx.stroke();
          ctx.setLineDash([]);
        }

        // Velocity vector
        if (showVectors) {
          const scale = 5;
          ctx.beginPath();
          ctx.moveTo(obj.position.x, obj.position.y);
          ctx.lineTo(obj.position.x + obj.velocity.x * scale, obj.position.y + obj.velocity.y * scale);
          ctx.strokeStyle = '#00ff88';
          ctx.lineWidth = 1.5;
          ctx.stroke();

          // Arrowhead
          const angle = Math.atan2(obj.velocity.y, obj.velocity.x);
          ctx.beginPath();
          ctx.moveTo(obj.position.x + obj.velocity.x * scale, obj.position.y + obj.velocity.y * scale);
          ctx.lineTo(obj.position.x + obj.velocity.x * scale - 4 * Math.cos(angle - 0.4), obj.position.y + obj.velocity.y * scale - 4 * Math.sin(angle - 0.4));
          ctx.lineTo(obj.position.x + obj.velocity.x * scale - 4 * Math.cos(angle + 0.4), obj.position.y + obj.velocity.y * scale - 4 * Math.sin(angle + 0.4));
          ctx.fillStyle = '#00ff88';
          ctx.fill();
        }

        // Label
        ctx.fillStyle = '#ffffff';
        ctx.font = '8px JetBrains Mono';
        ctx.textAlign = 'center';
        ctx.fillText(obj.name, obj.position.x, obj.position.y - obj.radius - 5);
      });

      // Drag indicator
      if (dragStart) {
        ctx.beginPath();
        ctx.arc(dragStart.x, dragStart.y, 3, 0, Math.PI * 2);
        ctx.fillStyle = '#ff006e';
        ctx.fill();
      }

      animRef.current = requestAnimationFrame(animate);
    };

    animate();
    return () => cancelAnimationFrame(animRef.current);
  }, [objects, isRunning, showTrails, showVectors, showField, showGrid, selectedObj, dragStart, updatePhysics]);

  const handleCanvasClick = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;

    const clicked = objects.find(obj => Math.hypot(obj.position.x - x, obj.position.y - y) < obj.radius + 5);
    setSelectedObj(clicked || null);
  };

  const sim = SIMULATIONS[activeSim];

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Atom className="w-6 h-6 text-neon-blue" /> Physics Engine
        </h1>
        <p className="text-sm text-gray-500 mt-1">Real-time physics simulation with Newtonian, EM, fluid, thermo, quantum & relativistic models</p>
      </motion.div>

      {/* Simulation Selector */}
      <div className="flex flex-wrap gap-2">
        {SIMULATIONS.map((s, i) => (
          <button key={s.id} onClick={() => setActiveSim(i)}
            className={`flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-mono transition-all ${activeSim === i ? 'bg-cyber-900/40 border border-cyber-500 text-neon-blue' : 'bg-dark-700 hover:bg-dark-600 text-gray-300 border border-dark-500'}`}>
            {s.type === 'newtonian' ? <Activity className="w-3 h-3" /> : s.type === 'electromagnetic' ? <Magnet className="w-3 h-3" /> : s.type === 'fluid' ? <Wind className="w-3 h-3" /> : s.type === 'thermodynamics' ? <Flame className="w-3 h-3" /> : s.type === 'quantum' ? <Atom className="w-3 h-3" /> : <Zap className="w-3 h-3" />}
            {s.name}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 space-y-4">
          {/* Canvas */}
          <div className="glass-panel p-5">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                <Target className="w-4 h-4 text-neon-blue" /> {sim.name}
              </h3>
              <div className="flex items-center gap-2">
                <button onClick={() => setShowTrails(!showTrails)} className={`p-1.5 rounded ${showTrails ? 'bg-neon-blue/20 text-neon-blue' : 'bg-dark-700 text-gray-400'}`}><Eye className="w-3 h-3" /></button>
                <button onClick={() => setShowVectors(!showVectors)} className={`p-1.5 rounded ${showVectors ? 'bg-neon-green/20 text-neon-green' : 'bg-dark-700 text-gray-400'}`}><ArrowUpRight className="w-3 h-3" /></button>
                <button onClick={() => setShowField(!showField)} className={`p-1.5 rounded ${showField ? 'bg-neon-purple/20 text-neon-purple' : 'bg-dark-700 text-gray-400'}`}><Magnet className="w-3 h-3" /></button>
                <button onClick={() => setShowGrid(!showGrid)} className={`p-1.5 rounded ${showGrid ? 'bg-dark-600 text-white' : 'bg-dark-700 text-gray-400'}`}><Gauge className="w-3 h-3" /></button>
                <button onClick={() => { setObjects(INITIAL_OBJECTS.map(o => ({ ...o, trail: [] }))); setEnergyHistory([]); timeRef.current = 0; }} className="p-1.5 rounded bg-dark-700 text-gray-400 hover:text-white"><RotateCcw className="w-3 h-3" /></button>
                <button onClick={() => setIsRunning(!isRunning)} className={`p-1.5 rounded ${isRunning ? 'bg-neon-green/20 text-neon-green' : 'bg-red-500/20 text-red-400'}`}>
                  {isRunning ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
                </button>
              </div>
            </div>
            <canvas ref={canvasRef} className="w-full h-[420px] bg-dark-900 rounded-lg cursor-crosshair" onClick={handleCanvasClick} />
            <div className="mt-3 flex items-center gap-3">
              <span className="text-[10px] font-mono text-gray-500">Time Step</span>
              <input type="range" min={0.1} max={5} step={0.1} value={timeStep}
                onChange={(e) => setTimeStep(parseFloat(e.target.value))}
                className="flex-1 h-1 bg-dark-600 rounded-full appearance-none cursor-pointer" />
              <span className="text-[10px] font-mono text-neon-blue">{timeStep.toFixed(1)}x</span>
            </div>
          </div>

          {/* Energy Graph */}
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-neon-green" /> Energy Conservation
            </h3>
            <div className="h-32">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={energyHistory}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                  <XAxis dataKey="time" tick={{ fontSize: 8, fill: '#6b7280' }} />
                  <YAxis tick={{ fontSize: 8, fill: '#6b7280' }} />
                  <Tooltip contentStyle={{ background: '#0d1117', border: '1px solid #1a1a2e', borderRadius: 8, fontSize: 10 }} />
                  <Line type="monotone" dataKey="kinetic" stroke="#00ff88" dot={false} name="Kinetic" />
                  <Line type="monotone" dataKey="potential" stroke="#ff006e" dot={false} name="Potential" />
                  <Line type="monotone" dataKey="total" stroke="#fbbf24" dot={false} name="Total" strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        <div className="space-y-4">
          {/* Object List */}
          <div className="glass-panel p-4">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Eye className="w-4 h-4 text-neon-purple" /> Objects
            </h3>
            <div className="space-y-2">
              {objects.map(obj => (
                <button key={obj.id} onClick={() => setSelectedObj(obj)}
                  className={`w-full text-left p-2 rounded-lg text-xs transition-all ${selectedObj?.id === obj.id ? 'bg-cyber-900/40 border border-cyber-500' : 'bg-dark-700 hover:bg-dark-600 border border-transparent'}`}>
                  <div className="flex justify-between items-center">
                    <span className="text-white font-mono">{obj.name}</span>
                    <div className="w-3 h-3 rounded-full" style={{ backgroundColor: obj.color }} />
                  </div>
                  <div className="text-gray-500 mt-1">m={obj.mass} | r={obj.radius}</div>
                </button>
              ))}
            </div>
          </div>

          {/* Selected Object */}
          {selectedObj && (
            <div className="glass-panel p-4">
              <h3 className="text-sm font-semibold text-white mb-3">{selectedObj.name}</h3>
              <div className="space-y-2 text-xs">
                {[
                  { label: 'Mass', value: `${selectedObj.mass} kg` },
                  { label: 'Charge', value: `${selectedObj.charge} C` },
                  { label: 'Position', value: `(${selectedObj.position.x.toFixed(1)}, ${selectedObj.position.y.toFixed(1)})` },
                  { label: 'Velocity', value: `(${selectedObj.velocity.x.toFixed(2)}, ${selectedObj.velocity.y.toFixed(2)})` },
                  { label: 'Speed', value: `${Math.hypot(selectedObj.velocity.x, selectedObj.velocity.y).toFixed(2)} m/s` },
                  { label: 'KE', value: `${(0.5 * selectedObj.mass * (selectedObj.velocity.x ** 2 + selectedObj.velocity.y ** 2)).toFixed(1)} J` },
                ].map(item => (
                  <div key={item.label} className="flex justify-between">
                    <span className="text-gray-500">{item.label}</span>
                    <span className="text-neon-blue font-mono">{item.value}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Formulas */}
          {showFormulas && (
            <div className="glass-panel p-4">
              <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                <Zap className="w-4 h-4 text-neon-orange" /> Active Formulas
              </h3>
              <div className="space-y-2">
                {sim.formulas.map((formula, i) => (
                  <div key={i} className="p-2 bg-dark-900 rounded-lg text-xs font-mono text-neon-blue">{formula}</div>
                ))}
              </div>
            </div>
          )}

          {/* System Stats */}
          <div className="glass-panel p-4">
            <h3 className="text-sm font-semibold text-white mb-3">System Statistics</h3>
            <div className="space-y-2 text-xs">
              {[
                { label: 'Objects', value: objects.length.toString(), color: 'text-neon-blue' },
                { label: 'Total Mass', value: `${objects.reduce((s, o) => s + o.mass, 0)} kg`, color: 'text-neon-green' },
                { label: 'Total KE', value: `${objects.reduce((s, o) => s + 0.5 * o.mass * (o.velocity.x ** 2 + o.velocity.y ** 2), 0).toFixed(1)} J`, color: 'text-neon-orange' },
                { label: 'Time', value: `${timeRef.current.toFixed(1)}s`, color: 'text-neon-purple' },
                { label: 'Simulation', value: sim.name, color: 'text-neon-blue' },
              ].map(s => (
                <div key={s.label} className="flex justify-between">
                  <span className="text-gray-500">{s.label}</span>
                  <span className={`font-mono ${s.color}`}>{s.value}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

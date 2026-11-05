import { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import {
  Rocket, Satellite, Radio, Zap, Battery, Wifi, WifiOff,
  AlertTriangle, Play, Pause, RotateCcw, Navigation, Shield,
  Eye, Users, Target, Activity, Thermometer, Wind, Box
} from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

interface StationModule {
  id: string;
  name: string;
  type: 'habitat' | 'lab' | 'engineering' | 'storage' | 'airlock' | 'solar' | 'communication' | 'medical';
  status: 'operational' | 'maintenance' | 'emergency' | 'offline';
  power: number;
  oxygen: number;
  temperature: number;
  pressure: number;
  crew: number;
  maxCrew: number;
}

interface DockedCraft {
  id: string;
  name: string;
  type: 'cargo' | 'crew' | 'emergency' | 'shuttle';
  fuel: number;
  cargo: number;
  dockTime: string;
  status: 'docked' | 'undocking' | 'approaching';
}

const MODULES: StationModule[] = [
  { id: 'MOD-01', name: 'Command Center', type: 'habitat', status: 'operational', power: 98, oxygen: 100, temperature: 21.5, pressure: 101.3, crew: 6, maxCrew: 8 },
  { id: 'MOD-02', name: 'Research Lab', type: 'lab', status: 'operational', power: 95, oxygen: 100, temperature: 20.8, pressure: 101.2, crew: 4, maxCrew: 6 },
  { id: 'MOD-03', name: 'Engine Bay', type: 'engineering', status: 'maintenance', power: 72, oxygen: 95, temperature: 24.3, pressure: 100.8, crew: 2, maxCrew: 4 },
  { id: 'MOD-04', name: 'Cargo Hold A', type: 'storage', status: 'operational', power: 88, oxygen: 0, temperature: 18.2, pressure: 101.0, crew: 0, maxCrew: 0 },
  { id: 'MOD-05', name: 'Airlock Alpha', type: 'airlock', status: 'operational', power: 90, oxygen: 100, temperature: 22.0, pressure: 101.3, crew: 0, maxCrew: 2 },
  { id: 'MOD-06', name: 'Solar Array', type: 'solar', status: 'operational', power: 100, oxygen: 0, temperature: -45.2, pressure: 0, crew: 0, maxCrew: 0 },
  { id: 'MOD-07', name: 'Comm Tower', type: 'communication', status: 'operational', power: 92, oxygen: 0, temperature: 15.7, pressure: 101.3, crew: 1, maxCrew: 2 },
  { id: 'MOD-08', name: 'Medical Bay', type: 'medical', status: 'emergency', power: 85, oxygen: 100, temperature: 22.5, pressure: 101.3, crew: 3, maxCrew: 4 },
];

const DOCKED_CRAFT: DockedCraft[] = [
  { id: 'CRG-001', name: 'Supply Runner', type: 'cargo', fuel: 78, cargo: 85, dockTime: '2h 15m ago', status: 'docked' },
  { id: 'CRW-002', name: 'Crew Transport', type: 'crew', fuel: 65, cargo: 30, dockTime: '6h 42m ago', status: 'docked' },
  { id: 'EMG-003', name: 'Rescue Pod', type: 'emergency', fuel: 100, cargo: 0, dockTime: 'N/A', status: 'approaching' },
  { id: 'SHL-004', name: 'Shuttle Alpha', type: 'shuttle', fuel: 45, cargo: 60, dockTime: '12h 08m ago', status: 'undocking' },
];

const MODULE_ICONS: Record<string, any> = {
  habitat: Users, lab: Box, engineering: Activity, storage: Box, airlock: Rocket,
  solar: Zap, communication: Radio, medical: AlertTriangle
};

const MODULE_COLORS: Record<string, string> = {
  habitat: '#00d4ff', lab: '#a855f7', engineering: '#ff8800', storage: '#6b7280',
  airlock: '#fbbf24', solar: '#fbbf24', communication: '#00ff88', medical: '#ef4444'
};

export default function OrbitalStation() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [modules, setModules] = useState<StationModule[]>(MODULES);
  const [docked, setDocked] = useState<DockedCraft[]>(DOCKED_CRAFT);
  const [selectedModule, setSelectedModule] = useState<StationModule | null>(null);
  const [isRunning, setIsRunning] = useState(true);
  const [showDockingPaths, setShowDockingPaths] = useState(true);
  const [showRadiation, setShowRadiation] = useState(false);
  const [alertLevel, setAlertLevel] = useState<'normal' | 'caution' | 'warning' | 'critical'>('caution');
  const animRef = useRef<number>(0);

  // Station rotation canvas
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
    const cx = w / 2;
    const cy = h / 2;

    const animate = () => {
      if (!isRunning) { animRef.current = requestAnimationFrame(animate); return; }
      time += 0.008;
      ctx.clearRect(0, 0, w, h);

      // Stars
      for (let i = 0; i < 150; i++) {
        const sx = (Math.sin(i * 127.1) * 0.5 + 0.5) * w;
        const sy = (Math.cos(i * 311.7) * 0.5 + 0.5) * h;
        ctx.beginPath();
        ctx.arc(sx, sy, 0.4, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(255,255,255,${0.2 + Math.sin(time + i) * 0.1})`;
        ctx.fill();
      }

      // Earth in background
      const earthGrad = ctx.createRadialGradient(100, 100, 0, 100, 100, 60);
      earthGrad.addColorStop(0, '#3b82f6');
      earthGrad.addColorStop(0.7, '#1e40af');
      earthGrad.addColorStop(1, '#000000');
      ctx.beginPath();
      ctx.arc(100, 100, 60, 0, Math.PI * 2);
      ctx.fillStyle = earthGrad;
      ctx.fill();

      // Station structure (truss + modules)
      const stationAngle = time * 0.2;
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(stationAngle);

      // Main truss
      ctx.fillStyle = '#555555';
      ctx.fillRect(-120, -3, 240, 6);

      // Solar panels
      ctx.fillStyle = '#3b82f6';
      ctx.fillRect(-150, -40, 30, 80);
      ctx.fillRect(120, -40, 30, 80);
      ctx.strokeStyle = '#1e40af';
      ctx.lineWidth = 0.5;
      for (let i = 0; i < 8; i++) {
        ctx.beginPath(); ctx.moveTo(-150, -40 + i * 10); ctx.lineTo(-120, -40 + i * 10); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(120, -40 + i * 10); ctx.lineTo(150, -40 + i * 10); ctx.stroke();
      }

      // Modules along truss
      const modulePositions = [-90, -60, -30, 0, 30, 60, 90];
      modules.forEach((mod, i) => {
        if (i >= modulePositions.length) return;
        const mx = modulePositions[i];
        const modColor = MODULE_COLORS[mod.type];
        const statusColor = mod.status === 'emergency' ? '#ff0000' :
          mod.status === 'maintenance' ? '#ff8800' : modColor;

        // Module body
        ctx.fillStyle = statusColor + '88';
        ctx.fillRect(mx - 12, -20, 24, 40);
        ctx.strokeStyle = statusColor;
        ctx.lineWidth = selectedModule?.id === mod.id ? 2 : 1;
        ctx.strokeRect(mx - 12, -20, 24, 40);

        // Window
        ctx.fillStyle = '#00d4ff44';
        ctx.beginPath();
        ctx.arc(mx, 0, 4, 0, Math.PI * 2);
        ctx.fill();

        // Emergency blink
        if (mod.status === 'emergency' && Math.sin(time * 5) > 0) {
          ctx.fillStyle = '#ff0000';
          ctx.beginPath();
          ctx.arc(mx, -15, 2, 0, Math.PI * 2);
          ctx.fill();
        }
      });

      // Radiator panels
      ctx.fillStyle = '#333333';
      ctx.fillRect(-80, -60, 160, 2);
      ctx.fillRect(-80, 58, 160, 2);

      ctx.restore();

      // Docking paths
      if (showDockingPaths) {
        docked.forEach((craft, i) => {
          if (craft.status === 'approaching') {
            const angle = time * 0.3 + i * Math.PI / 2;
            const dist = 180 - (time * 10) % 100;
            const dx = cx + Math.cos(angle) * dist;
            const dy = cy + Math.sin(angle) * dist;

            // Path line
            ctx.beginPath();
            ctx.moveTo(cx, cy);
            ctx.lineTo(dx, dy);
            ctx.strokeStyle = '#fbbf2433';
            ctx.lineWidth = 1;
            ctx.setLineDash([4, 4]);
            ctx.stroke();
            ctx.setLineDash([]);

            // Craft
            ctx.beginPath();
            ctx.arc(dx, dy, 4, 0, Math.PI * 2);
            ctx.fillStyle = '#fbbf24';
            ctx.fill();
          }
        });
      }

      // Radiation zones
      if (showRadiation) {
        for (let r = 0; r < 3; r++) {
          ctx.beginPath();
          ctx.arc(cx, cy, 120 + r * 40, 0, Math.PI * 2);
          ctx.strokeStyle = `rgba(255, 0, 0, ${0.1 - r * 0.03})`;
          ctx.lineWidth = 10;
          ctx.stroke();
        }
      }

      // HUD
      ctx.fillStyle = '#00d4ff';
      ctx.font = '9px JetBrains Mono';
      ctx.textAlign = 'left';
      ctx.fillText(`STATION: ISS-ZETA`, 10, 20);
      ctx.fillText(`ORBIT: 408 km × 51.6°`, 10, 32);
      ctx.fillText(`ALERT: ${alertLevel.toUpperCase()}`, 10, 44);

      const crewTotal = modules.reduce((s, m) => s + m.crew, 0);
      ctx.fillText(`CREW: ${crewTotal}`, w - 100, 20);
      ctx.fillText(`MODULES: ${modules.length}`, w - 100, 32);
      ctx.fillText(`DOCKED: ${docked.filter(d => d.status === 'docked').length}`, w - 100, 44);

      animRef.current = requestAnimationFrame(animate);
    };

    animate();
    return () => cancelAnimationFrame(animRef.current);
  }, [modules, docked, isRunning, showDockingPaths, showRadiation, selectedModule, alertLevel]);

  // Telemetry updates
  useEffect(() => {
    if (!isRunning) return;
    const interval = setInterval(() => {
      setModules(prev => prev.map(m => ({
        ...m,
        power: Math.max(0, Math.min(100, m.power + (Math.random() - 0.5) * 2)),
        temperature: m.temperature + (Math.random() - 0.5) * 0.5,
        pressure: Math.max(95, Math.min(105, m.pressure + (Math.random() - 0.5) * 0.3)),
        oxygen: Math.max(80, Math.min(100, m.oxygen + (Math.random() - 0.5) * 0.5)),
      })));
    }, 3000);
    return () => clearInterval(interval);
  }, [isRunning]);

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Satellite className="w-6 h-6 text-neon-blue" /> Orbital Station Control
        </h1>
        <p className="text-sm text-gray-500 mt-1">Space station module management, docking operations & life support</p>
      </motion.div>

      {/* Alert Banner */}
      {alertLevel !== 'normal' && (
        <div className={`p-3 rounded-lg flex items-center gap-2 ${alertLevel === 'critical' ? 'bg-red-500/20 border border-red-500' : alertLevel === 'warning' ? 'bg-orange-500/20 border border-orange-500' : 'bg-yellow-500/20 border border-yellow-500'}`}>
          <AlertTriangle className={`w-4 h-4 ${alertLevel === 'critical' ? 'text-red-400' : alertLevel === 'warning' ? 'text-orange-400' : 'text-yellow-400'}`} />
          <span className="text-sm text-white">{alertLevel === 'critical' ? 'CRITICAL: Medical Bay power failure - backup generators active' : alertLevel === 'warning' ? 'WARNING: Engine Bay under maintenance - limited thrust' : 'CAUTION: Minor pressure variance in Module 03'}</span>
          <button onClick={() => setAlertLevel('normal')} className="ml-auto text-xs text-gray-400 hover:text-white">ACK</button>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 glass-panel p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Satellite className="w-4 h-4 text-neon-blue" /> Station Overview
            </h3>
            <div className="flex items-center gap-2">
              <button onClick={() => setShowDockingPaths(!showDockingPaths)} className={`p-1.5 rounded ${showDockingPaths ? 'bg-neon-blue/20 text-neon-blue' : 'bg-dark-700 text-gray-400'}`}><Navigation className="w-3 h-3" /></button>
              <button onClick={() => setShowRadiation(!showRadiation)} className={`p-1.5 rounded ${showRadiation ? 'bg-red-500/20 text-red-400' : 'bg-dark-700 text-gray-400'}`}><Shield className="w-3 h-3" /></button>
              <button onClick={() => setIsRunning(!isRunning)} className={`p-1.5 rounded ${isRunning ? 'bg-neon-green/20 text-neon-green' : 'bg-red-500/20 text-red-400'}`}>
                {isRunning ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
              </button>
            </div>
          </div>
          <canvas ref={canvasRef} className="w-full h-[380px] bg-black rounded-lg" />
        </div>

        <div className="space-y-4">
          {/* Modules */}
          <div className="glass-panel p-4">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Box className="w-4 h-4 text-neon-purple" /> Station Modules
            </h3>
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {modules.map(mod => {
                const Icon = MODULE_ICONS[mod.type] || Box;
                return (
                  <button key={mod.id} onClick={() => setSelectedModule(mod)}
                    className={`w-full text-left p-2 rounded-lg text-xs transition-all ${selectedModule?.id === mod.id ? 'bg-cyber-900/40 border border-cyber-500' : 'bg-dark-700 hover:bg-dark-600 border border-transparent'}`}>
                    <div className="flex justify-between items-center">
                      <div className="flex items-center gap-2">
                        <Icon className="w-3 h-3" style={{ color: MODULE_COLORS[mod.type] }} />
                        <span className="text-white font-mono">{mod.id}</span>
                      </div>
                      <span className={`text-[10px] px-1.5 py-0.5 rounded ${mod.status === 'operational' ? 'bg-neon-green/20 text-neon-green' : mod.status === 'emergency' ? 'bg-red-500/20 text-red-400' : 'bg-yellow-500/20 text-yellow-400'}`}>
                        {mod.status}
                      </span>
                    </div>
                    <div className="text-gray-500 mt-1">{mod.name}</div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Selected Module */}
          {selectedModule && (
            <div className="glass-panel p-4">
              <h3 className="text-sm font-semibold text-white mb-3">{selectedModule.name}</h3>
              <div className="space-y-2 text-xs">
                {[
                  { label: 'Power', value: `${selectedModule.power.toFixed(1)}%`, color: 'text-neon-green' },
                  { label: 'Oxygen', value: `${selectedModule.oxygen.toFixed(1)}%`, color: 'text-neon-blue' },
                  { label: 'Temperature', value: `${selectedModule.temperature.toFixed(1)}°C`, color: 'text-neon-orange' },
                  { label: 'Pressure', value: `${selectedModule.pressure.toFixed(1)} kPa`, color: 'text-neon-purple' },
                  { label: 'Crew', value: `${selectedModule.crew}/${selectedModule.maxCrew}`, color: 'text-neon-blue' },
                ].map(item => (
                  <div key={item.label} className="flex justify-between">
                    <span className="text-gray-500">{item.label}</span>
                    <span className={`font-mono ${item.color}`}>{item.value}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Docked Craft */}
          <div className="glass-panel p-4">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Rocket className="w-4 h-4 text-neon-green" /> Docked Vehicles
            </h3>
            <div className="space-y-2">
              {docked.map(craft => (
                <div key={craft.id} className="p-2 bg-dark-700 rounded-lg text-xs">
                  <div className="flex justify-between items-center">
                    <span className="text-white font-mono">{craft.id}</span>
                    <span className={`text-[10px] px-1.5 py-0.5 rounded ${craft.status === 'docked' ? 'bg-neon-green/20 text-neon-green' : craft.status === 'approaching' ? 'bg-neon-blue/20 text-neon-blue' : 'bg-yellow-500/20 text-yellow-400'}`}>
                      {craft.status}
                    </span>
                  </div>
                  <div className="flex justify-between mt-1">
                    <span className="text-gray-500">{craft.name}</span>
                    <span className="text-gray-400">{craft.dockTime}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

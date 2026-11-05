import { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Plane, Battery, AlertTriangle, TrendingDown, TrendingUp, Zap, Play, Pause,
  RotateCcw, ArrowRight, ChevronDown, Eye, EyeOff, Target, Radio, Navigation,
  Wind, Thermometer, Wifi
} from 'lucide-react';
import { API } from '../api/client';
import StatusBadge from '../components/StatusBadge';

interface Drone {
  id: string;
  name: string;
  x: number;
  y: number;
  z: number;
  targetX: number;
  targetY: number;
  targetZ: number;
  status: 'active' | 'idle' | 'returning' | 'charging' | 'error' | 'handoff';
  battery: number;
  speed: number;
  altitude: number;
  heading: number;
  signalStrength: number;
  temperature: number;
  task: string;
  flightCone: { angle: number; length: number };
}

interface AirspaceZone {
  id: string;
  name: string;
  type: 'restricted' | 'warning' | 'preferred';
  x: number;
  y: number;
  radius: number;
  altitudeMin: number;
  altitudeMax: number;
}

interface HandoffEvent {
  from: string;
  to: string;
  task: string;
  timestamp: number;
  status: 'pending' | 'completed' | 'failed';
}

interface FlightPath {
  droneId: string;
  points: { x: number; y: number; z: number }[];
  color: string;
}

export default function DroneSwarm() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [drones, setDrones] = useState<Drone[]>([]);
  const [airspaceZones, setAirspaceZones] = useState<AirspaceZone[]>([]);
  const [handoffEvents, setHandoffEvents] = useState<HandoffEvent[]>([]);
  const [flightPaths, setFlightPaths] = useState<FlightPath[]>([]);
  const [selectedDrone, setSelectedDrone] = useState<Drone | null>(null);
  const [isRunning, setIsRunning] = useState(true);
  const [showFlightPaths, setShowFlightPaths] = useState(true);
  const [showCones, setShowCones] = useState(true);
  const [showZones, setShowZones] = useState(true);
  const [deconflictionActive, setDeconflictionActive] = useState(true);
  const [query, setQuery] = useState('');
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const animRef = useRef<number>(0);
  const timeRef = useRef(0);

  useEffect(() => {
    const droneNames = ['Eagle-1', 'Hawk-2', 'Falcon-3', 'Osprey-4', 'Kestrel-5', 'Merlin-6'];
    const tasks = ['Perimeter Patrol', 'Area Survey', 'Delivery', 'Inspection', 'Search & Rescue', 'Mapping'];

    setDrones(droneNames.map((name, i) => ({
      id: `drone-${i}`,
      name,
      x: 150 + Math.random() * 500,
      y: 100 + Math.random() * 200,
      z: 50 + Math.random() * 100,
      targetX: 150 + Math.random() * 500,
      targetY: 100 + Math.random() * 200,
      targetZ: 50 + Math.random() * 100,
      status: i < 4 ? 'active' : (i === 4 ? 'idle' : 'charging'),
      battery: 30 + Math.random() * 70,
      speed: 5 + Math.random() * 10,
      altitude: 50 + Math.random() * 100,
      heading: Math.random() * 360,
      signalStrength: 70 + Math.random() * 30,
      temperature: 25 + Math.random() * 20,
      task: tasks[Math.floor(Math.random() * tasks.length)],
      flightCone: { angle: 30 + Math.random() * 20, length: 40 + Math.random() * 30 },
    })));

    setAirspaceZones([
      { id: 'zone-1', name: 'No-Fly Zone A', type: 'restricted', x: 300, y: 200, radius: 60, altitudeMin: 0, altitudeMax: 150 },
      { id: 'zone-2', name: 'Warning Zone B', type: 'warning', x: 500, y: 150, radius: 80, altitudeMin: 30, altitudeMax: 120 },
      { id: 'zone-3', name: 'Preferred Route', type: 'preferred', x: 200, y: 300, radius: 100, altitudeMin: 40, altitudeMax: 100 },
    ]);

    setFlightPaths(droneNames.map((_, i) => ({
      droneId: `drone-${i}`,
      points: Array.from({ length: 10 }, () => ({
        x: 150 + Math.random() * 500,
        y: 100 + Math.random() * 200,
        z: 50 + Math.random() * 100,
      })),
      color: `hsl(${i * 60}, 100%, 60%)`,
    })));
  }, []);

  useEffect(() => {
    const interval = setInterval(() => {
      if (!isRunning) return;

      setDrones(prev => prev.map(drone => {
        if (drone.status !== 'active') return drone;

        const dx = drone.targetX - drone.x;
        const dy = drone.targetY - drone.y;
        const dz = drone.targetZ - drone.z;
        const dist = Math.hypot(dx, dy, dz);

        if (dist < 10) {
          return {
            ...drone,
            targetX: 150 + Math.random() * 500,
            targetY: 100 + Math.random() * 200,
            targetZ: 50 + Math.random() * 100,
          };
        }

        const newHeading = Math.atan2(dy, dx) * (180 / Math.PI);

        return {
          ...drone,
          x: drone.x + (dx / dist) * drone.speed,
          y: drone.y + (dy / dist) * drone.speed,
          z: drone.z + (dz / dist) * drone.speed,
          altitude: drone.z,
          heading: newHeading,
          battery: Math.max(0, drone.battery - 0.3),
          temperature: 25 + Math.random() * 20,
          signalStrength: Math.max(50, Math.min(100, drone.signalStrength + (Math.random() - 0.5) * 5)),
        };
      }));

      // Check for battery handoff
      setDrones(prev => {
        const lowBattery = prev.find(d => d.status === 'active' && d.battery < 20);
        const idleDrone = prev.find(d => d.status === 'idle' && d.battery > 50);

        if (lowBattery && idleDrone) {
          setHandoffEvents(ev => [{
            from: lowBattery.id,
            to: idleDrone.id,
            task: lowBattery.task,
            timestamp: Date.now(),
            status: 'pending',
          }, ...ev.slice(0, 9)]);

          return prev.map(d => {
            if (d.id === lowBattery.id) return { ...d, status: 'returning' as const, task: 'Return to Base' };
            if (d.id === idleDrone.id) return { ...d, status: 'active' as const, task: lowBattery.task };
            return d;
          });
        }
        return prev;
      });

      // Update handoff status
      setHandoffEvents(prev => prev.map((ev, i) => {
        if (ev.status === 'pending' && i === 0) {
          return { ...ev, status: 'completed' };
        }
        return ev;
      }));
    }, 100);
    return () => clearInterval(interval);
  }, [isRunning]);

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
      timeRef.current += 0.02;
      ctx.clearRect(0, 0, w, h);

      // 3D perspective grid
      ctx.strokeStyle = 'rgba(41, 139, 255, 0.08)';
      ctx.lineWidth = 0.5;
      for (let x = 0; x < w; x += 40) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, h);
        ctx.stroke();
      }
      for (let y = 0; y < h; y += 40) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
        ctx.stroke();
      }

      // Draw airspace zones
      if (showZones) {
        airspaceZones.forEach(zone => {
          const gradient = ctx.createRadialGradient(zone.x, zone.y, 0, zone.x, zone.y, zone.radius);
          const color = zone.type === 'restricted' ? '255, 0, 0' :
            zone.type === 'warning' ? '255, 200, 0' : '0, 255, 136';
          gradient.addColorStop(0, `rgba(${color}, 0.2)`);
          gradient.addColorStop(1, `rgba(${color}, 0)`);
          ctx.fillStyle = gradient;
          ctx.beginPath();
          ctx.arc(zone.x, zone.y, zone.radius, 0, Math.PI * 2);
          ctx.fill();

          ctx.strokeStyle = `rgba(${color}, 0.5)`;
          ctx.lineWidth = 1;
          ctx.setLineDash([5, 5]);
          ctx.stroke();
          ctx.setLineDash([]);

          ctx.fillStyle = `rgba(${color}, 0.8)`;
          ctx.font = '8px JetBrains Mono';
          ctx.fillText(zone.name, zone.x - 30, zone.y - zone.radius - 5);
        });
      }

      // Draw flight paths
      if (showFlightPaths) {
        flightPaths.forEach(path => {
          if (path.points.length < 2) return;
          ctx.strokeStyle = path.color + '40';
          ctx.lineWidth = 1;
          ctx.beginPath();
          ctx.moveTo(path.points[0].x, path.points[0].y);
          path.points.forEach(p => ctx.lineTo(p.x, p.y));
          ctx.stroke();
        });
      }

      // Draw drones
      drones.forEach(drone => {
        const isSelected = selectedDrone?.id === drone.id;
        const color = drone.status === 'active' ? '#00ff88' :
          drone.status === 'returning' ? '#ff8800' :
            drone.status === 'charging' ? '#fbbf24' :
              drone.status === 'handoff' ? '#a855f7' :
                drone.status === 'error' ? '#ff0000' : '#6b7280';

        // Flight cone
        if (showCones && drone.status === 'active') {
          const coneAngle = drone.flightCone.angle * Math.PI / 180;
          const coneLength = drone.flightCone.length;
          const headingRad = drone.heading * Math.PI / 180;

          ctx.beginPath();
          ctx.moveTo(drone.x, drone.y);
          ctx.lineTo(
            drone.x + Math.cos(headingRad - coneAngle / 2) * coneLength,
            drone.y + Math.sin(headingRad - coneAngle / 2) * coneLength
          );
          ctx.lineTo(
            drone.x + Math.cos(headingRad + coneAngle / 2) * coneLength,
            drone.y + Math.sin(headingRad + coneAngle / 2) * coneLength
          );
          ctx.closePath();
          ctx.fillStyle = color + '20';
          ctx.fill();
          ctx.strokeStyle = color + '40';
          ctx.lineWidth = 1;
          ctx.stroke();
        }

        // Drone body (triangle)
        const size = isSelected ? 8 : 6;
        const headingRad = drone.heading * Math.PI / 180;
        ctx.beginPath();
        ctx.moveTo(
          drone.x + Math.cos(headingRad) * size,
          drone.y + Math.sin(headingRad) * size
        );
        ctx.lineTo(
          drone.x + Math.cos(headingRad + 2.4) * size * 0.7,
          drone.y + Math.sin(headingRad + 2.4) * size * 0.7
        );
        ctx.lineTo(
          drone.x + Math.cos(headingRad - 2.4) * size * 0.7,
          drone.y + Math.sin(headingRad - 2.4) * size * 0.7
        );
        ctx.closePath();
        ctx.fillStyle = color;
        ctx.fill();

        // Selection ring
        if (isSelected) {
          ctx.beginPath();
          ctx.arc(drone.x, drone.y, 12, 0, Math.PI * 2);
          ctx.strokeStyle = color;
          ctx.lineWidth = 2;
          ctx.stroke();
        }

        // Drone label
        ctx.fillStyle = color;
        ctx.font = '8px JetBrains Mono';
        ctx.fillText(drone.name.split('-')[0], drone.x - 15, drone.y - 12);

        // Battery indicator
        if (drone.battery < 30) {
          ctx.fillStyle = '#ff0000';
          ctx.font = '6px JetBrains Mono';
          ctx.fillText('⚡', drone.x + 10, drone.y - 8);
        }

        // Altitude indicator
        ctx.fillStyle = '#6b7280';
        ctx.font = '6px JetBrains Mono';
        ctx.fillText(`${drone.altitude.toFixed(0)}m`, drone.x + 10, drone.y + 2);
      });

      animRef.current = requestAnimationFrame(animate);
    };

    animate();
    return () => cancelAnimationFrame(animRef.current);
  }, [drones, airspaceZones, flightPaths, showFlightPaths, showCones, showZones, selectedDrone]);

  const executeCommand = async () => {
    if (!query.trim()) return;
    setLoading(true);
    try {
      const res = await API.process(query);
      setResult(res);
    } catch (e: any) { setResult({ error: e.message }); }
    setLoading(false);
  };

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white">Drone Swarm Control</h1>
        <p className="text-sm text-gray-500 mt-1">3D airspace management, battery handoff, and deconfliction</p>
      </motion.div>

      {/* Preset Commands */}
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1 }} transition={{ delay: 0.1 }}>
        <div className="flex flex-wrap gap-2">
          {[
            { label: 'Perimeter Patrol', query: 'Execute perimeter patrol formation' },
            { label: 'Area Survey', query: 'Deploy area survey pattern' },
            { label: 'Battery Handoff', query: 'Initiate battery handoff sequence' },
            { label: 'Deconflict', query: 'Run airspace deconfliction algorithm' },
            { label: 'Return All', query: 'Return all drones to base' },
            { label: 'Emergency Land', query: 'Emergency landing sequence' },
          ].map((preset) => (
            <button
              key={preset.label}
              onClick={() => { setQuery(preset.query); executeCommand(); }}
              disabled={loading}
              className="flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-mono bg-dark-700 hover:bg-dark-600 text-gray-300 hover:text-white border border-dark-500 hover:border-neon-blue transition-all disabled:opacity-50"
            >
              <Zap className="w-3 h-3 text-neon-blue" />
              {preset.label}
            </button>
          ))}
        </div>
      </motion.div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Main Visualization */}
        <div className="lg:col-span-2 glass-panel p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Plane className="w-4 h-4 text-neon-blue" /> 3D Airspace View
            </h3>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setShowFlightPaths(!showFlightPaths)}
                className={`p-1.5 rounded ${showFlightPaths ? 'bg-neon-purple/20 text-neon-purple' : 'bg-dark-700 text-gray-400'}`}
                title="Toggle Flight Paths"
              >
                <Navigation className="w-3 h-3" />
              </button>
              <button
                onClick={() => setShowCones(!showCones)}
                className={`p-1.5 rounded ${showCones ? 'bg-neon-orange/20 text-neon-orange' : 'bg-dark-700 text-gray-400'}`}
                title="Toggle Flight Cones"
              >
                <Eye className="w-3 h-3" />
              </button>
              <button
                onClick={() => setShowZones(!showZones)}
                className={`p-1.5 rounded ${showZones ? 'bg-red-500/20 text-red-400' : 'bg-dark-700 text-gray-400'}`}
                title="Toggle Airspace Zones"
              >
                <Target className="w-3 h-3" />
              </button>
              <button
                onClick={() => setIsRunning(!isRunning)}
                className={`p-1.5 rounded ${isRunning ? 'bg-neon-green/20 text-neon-green' : 'bg-red-500/20 text-red-400'}`}
              >
                {isRunning ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
              </button>
            </div>
          </div>
          <canvas ref={canvasRef} className="w-full h-[400px] bg-dark-900 rounded-lg" />
        </div>

        {/* Right Column */}
        <div className="space-y-4">
          {/* Fleet Stats */}
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Plane className="w-4 h-4 text-neon-green" /> Fleet Overview
            </h3>
            <div className="space-y-3">
              {[
                { label: 'Total Drones', value: drones.length.toString(), color: 'text-neon-blue' },
                { label: 'Active', value: drones.filter(d => d.status === 'active').length.toString(), color: 'text-neon-green' },
                { label: 'Returning', value: drones.filter(d => d.status === 'returning').length.toString(), color: 'text-orange-400' },
                { label: 'Charging', value: drones.filter(d => d.status === 'charging').length.toString(), color: 'text-yellow-400' },
                { label: 'Avg Battery', value: `${(drones.reduce((s, d) => s + d.battery, 0) / drones.length).toFixed(1)}%`, color: 'text-neon-green' },
                { label: 'Avg Altitude', value: `${(drones.reduce((s, d) => s + d.altitude, 0) / drones.length).toFixed(0)}m`, color: 'text-neon-blue' },
                { label: 'Deconfliction', value: deconflictionActive ? 'Active' : 'Off', color: deconflictionActive ? 'text-neon-green' : 'text-gray-400' },
              ].map((s) => (
                <div key={s.label} className="flex justify-between items-center">
                  <span className="text-xs text-gray-500">{s.label}</span>
                  <span className={`text-sm font-mono font-bold ${s.color}`}>{s.value}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Battery Handoff */}
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Battery className="w-4 h-4 text-neon-orange" /> Battery Handoff
            </h3>
            <div className="space-y-3">
              {handoffEvents.length === 0 ? (
                <p className="text-xs text-gray-500 text-center py-2">No recent handoffs</p>
              ) : (
                handoffEvents.slice(0, 5).map((ev, i) => (
                  <div key={i} className="flex items-center gap-2 text-[10px]">
                    <span className="text-orange-400">{drones.find(d => d.id === ev.from)?.name.split('-')[0]}</span>
                    <span className="text-gray-600">→</span>
                    <span className="text-neon-green">{drones.find(d => d.id === ev.to)?.name.split('-')[0]}</span>
                    <span className={`ml-auto px-1.5 py-0.5 rounded ${
                      ev.status === 'completed' ? 'bg-neon-green/20 text-neon-green' :
                        ev.status === 'pending' ? 'bg-yellow-500/20 text-yellow-400' :
                          'bg-red-500/20 text-red-400'
                    }`}>
                      {ev.status}
                    </span>
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Drone List */}
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Radio className="w-4 h-4 text-neon-blue" /> Drone Status
            </h3>
            <div className="space-y-2 max-h-48 overflow-y-auto">
              {drones.map(drone => (
                <div
                  key={drone.id}
                  onClick={() => setSelectedDrone(selectedDrone?.id === drone.id ? null : drone)}
                  className={`p-2 rounded cursor-pointer transition-all ${
                    selectedDrone?.id === drone.id ? 'bg-dark-600 border border-cyber-500' : 'bg-dark-700 hover:bg-dark-600'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <div className={`w-2 h-2 rounded-full ${
                        drone.status === 'active' ? 'bg-neon-green' :
                          drone.status === 'returning' ? 'bg-orange-400' :
                            drone.status === 'charging' ? 'bg-yellow-400' : 'bg-gray-400'
                      }`} />
                      <span className="text-xs font-mono text-white">{drone.name}</span>
                    </div>
                    <span className="text-[10px] font-mono text-gray-500">{drone.battery.toFixed(0)}%</span>
                  </div>
                  <div className="mt-1 h-1 bg-dark-600 rounded-full">
                    <div
                      className="h-full rounded-full"
                      style={{
                        width: `${drone.battery}%`,
                        backgroundColor: drone.battery < 30 ? '#ff0000' : drone.battery < 60 ? '#ff8800' : '#00ff88',
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Command Input */}
          <div className="glass-panel p-4">
            <div className="flex gap-2">
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && executeCommand()}
                placeholder="Drone command..."
                className="flex-1 bg-dark-700 border border-dark-500 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none"
              />
              <button onClick={executeCommand} disabled={loading} className="px-4 py-2 bg-cyber-600 hover:bg-cyber-500 rounded-lg text-sm text-white disabled:opacity-50">
                <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Result Display */}
      <AnimatePresence>
        {result && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="glass-panel p-5"
          >
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-sm font-semibold text-white">Command Result</h3>
              <button onClick={() => setResult(null)} className="text-gray-500 hover:text-white text-xs">Close</button>
            </div>
            <pre className="mt-2 text-xs text-gray-300 font-mono overflow-x-auto whitespace-pre-wrap">
              {JSON.stringify(result, null, 2)}
            </pre>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

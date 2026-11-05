import { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Warehouse, AlertTriangle, Battery, Thermometer, Activity, TrendingDown,
  TrendingUp, Clock, Zap, Eye, MapPin, ArrowRight, RefreshCw, Play, Pause
} from 'lucide-react';
import { API } from '../api/client';
import StatusBadge from '../components/StatusBadge';

interface AMR {
  id: string;
  name: string;
  x: number;
  y: number;
  targetX: number;
  targetY: number;
  status: 'active' | 'idle' | 'maintenance' | 'charging' | 'error';
  battery: number;
  temperature: number;
  vibration: number;
  speed: number;
  task: string;
  lastMaintenance: string;
  nextMaintenance: string;
  failureProbability: number;
}

interface CongestionZone {
  x: number;
  y: number;
  radius: number;
  intensity: number;
  trend: 'increasing' | 'decreasing' | 'stable';
}

interface MaintenanceAlert {
  robotId: string;
  type: 'vibration' | 'temperature' | 'battery' | 'motor';
  severity: 'low' | 'medium' | 'high' | 'critical';
  prediction: string;
  confidence: number;
  timeToFailure: string;
}

export default function WarehouseFleet() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [amrs, setAmrs] = useState<AMR[]>([]);
  const [congestionZones, setCongestionZones] = useState<CongestionZone[]>([]);
  const [maintenanceAlerts, setMaintenanceAlerts] = useState<MaintenanceAlert[]>([]);
  const [selectedAMR, setSelectedAMR] = useState<AMR | null>(null);
  const [isRunning, setIsRunning] = useState(true);
  const [showHeatmap, setShowHeatmap] = useState(true);
  const [showPaths, setShowPaths] = useState(true);
  const [query, setQuery] = useState('');
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const animRef = useRef<number>(0);
  const timeRef = useRef(0);

  useEffect(() => {
    const amrNames = ['AMR-Alpha', 'AMR-Bravo', 'AMR-Charlie', 'AMR-Delta', 'AMR-Echo', 'AMR-Foxtrot', 'AMR-Golf', 'AMR-Hotel'];
    const tasks = ['Pick & Pack', 'Inventory Scan', 'Restocking', 'Quality Check', 'Transport', 'Sorting'];
    const statuses: AMR['status'][] = ['active', 'idle', 'charging', 'maintenance'];

    setAmrs(amrNames.map((name, i) => ({
      id: `amr-${i}`,
      name,
      x: 100 + Math.random() * 600,
      y: 100 + Math.random() * 300,
      targetX: 100 + Math.random() * 600,
      targetY: 100 + Math.random() * 300,
      status: statuses[Math.floor(Math.random() * statuses.length)],
      battery: 30 + Math.random() * 70,
      temperature: 25 + Math.random() * 35,
      vibration: Math.random() * 10,
      speed: 0.5 + Math.random() * 2,
      task: tasks[Math.floor(Math.random() * tasks.length)],
      lastMaintenance: new Date(Date.now() - Math.random() * 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
      nextMaintenance: new Date(Date.now() + Math.random() * 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0],
      failureProbability: Math.random() * 0.3,
    })));

    setCongestionZones([
      { x: 400, y: 200, radius: 80, intensity: 0.7, trend: 'increasing' },
      { x: 200, y: 350, radius: 60, intensity: 0.4, trend: 'stable' },
      { x: 600, y: 150, radius: 50, intensity: 0.5, trend: 'decreasing' },
    ]);

    setMaintenanceAlerts([
      { robotId: 'amr-0', type: 'vibration', severity: 'high', prediction: 'Motor bearing wear detected', confidence: 0.87, timeToFailure: '48h' },
      { robotId: 'amr-3', type: 'temperature', severity: 'medium', prediction: 'Cooling system efficiency dropping', confidence: 0.72, timeToFailure: '72h' },
      { robotId: 'amr-5', type: 'battery', severity: 'low', prediction: 'Battery capacity degradation', confidence: 0.65, timeToFailure: '14d' },
    ]);
  }, []);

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

      // Warehouse grid
      ctx.strokeStyle = 'rgba(41, 139, 255, 0.08)';
      ctx.lineWidth = 0.5;
      for (let x = 0; x < w; x += 40) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke(); }
      for (let y = 0; y < h; y += 40) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke(); }

      // Warehouse structures
      ctx.fillStyle = 'rgba(100, 100, 120, 0.3)';
      ctx.fillRect(50, 50, 100, 200);
      ctx.fillRect(200, 50, 100, 200);
      ctx.fillRect(350, 50, 100, 200);
      ctx.fillRect(500, 50, 100, 200);
      ctx.fillRect(650, 50, 100, 200);

      // Draw congestion heatmap
      if (showHeatmap) {
        congestionZones.forEach(zone => {
          const gradient = ctx.createRadialGradient(zone.x, zone.y, 0, zone.x, zone.y, zone.radius);
          const intensity = zone.intensity * (0.8 + Math.sin(timeRef.current) * 0.2);
          gradient.addColorStop(0, `rgba(255, ${Math.floor(100 - intensity * 100)}, 0, ${intensity * 0.4})`);
          gradient.addColorStop(0.5, `rgba(255, ${Math.floor(150 - intensity * 100)}, 0, ${intensity * 0.2})`);
          gradient.addColorStop(1, 'rgba(255, 200, 0, 0)');
          ctx.fillStyle = gradient;
          ctx.beginPath();
          ctx.arc(zone.x, zone.y, zone.radius, 0, Math.PI * 2);
          ctx.fill();
        });
      }

      // Draw AMR paths
      if (showPaths) {
        amrs.forEach(amr => {
          if (amr.status === 'active') {
            ctx.strokeStyle = 'rgba(0, 212, 255, 0.3)';
            ctx.lineWidth = 1;
            ctx.setLineDash([5, 5]);
            ctx.beginPath();
            ctx.moveTo(amr.x, amr.y);
            ctx.lineTo(amr.targetX, amr.targetY);
            ctx.stroke();
            ctx.setLineDash([]);
          }
        });
      }

      // Draw AMRs
      amrs.forEach(amr => {
        const isSelected = selectedAMR?.id === amr.id;
        const isMoving = amr.status === 'active';

        // AMR body
        ctx.beginPath();
        ctx.arc(amr.x, amr.y, isSelected ? 10 : 7, 0, Math.PI * 2);
        const color = amr.status === 'active' ? '#00ff88' :
          amr.status === 'maintenance' ? '#ff8800' :
            amr.status === 'charging' ? '#fbbf24' :
              amr.status === 'error' ? '#ff0000' : '#6b7280';
        ctx.fillStyle = color;
        ctx.fill();

        // AMR glow
        ctx.beginPath();
        ctx.arc(amr.x, amr.y, isSelected ? 15 : 12, 0, Math.PI * 2);
        ctx.strokeStyle = color;
        ctx.lineWidth = isSelected ? 2 : 1;
        ctx.globalAlpha = 0.3;
        ctx.stroke();
        ctx.globalAlpha = 1;

        // AMR label
        ctx.fillStyle = color;
        ctx.font = '8px JetBrains Mono';
        ctx.fillText(amr.name.split('-')[1], amr.x - 6, amr.y - 14);

        // Battery indicator
        if (amr.battery < 30) {
          ctx.fillStyle = '#ff0000';
          ctx.font = '6px JetBrains Mono';
          ctx.fillText('⚡', amr.x + 10, amr.y - 10);
        }

        // Temperature indicator
        if (amr.temperature > 50) {
          ctx.fillStyle = '#ff0000';
          ctx.font = '6px JetBrains Mono';
          ctx.fillText('🌡', amr.x + 10, amr.y);
        }
      });

      // Update AMR positions
      if (isRunning) {
        setAmrs(prev => prev.map(amr => {
          if (amr.status !== 'active') return amr;

          const dx = amr.targetX - amr.x;
          const dy = amr.targetY - amr.y;
          const dist = Math.hypot(dx, dy);

          if (dist < 10) {
            return {
              ...amr,
              targetX: 100 + Math.random() * 600,
              targetY: 100 + Math.random() * 300,
            };
          }

          return {
            ...amr,
            x: amr.x + (dx / dist) * amr.speed,
            y: amr.y + (dy / dist) * amr.speed,
          };
        }));
      }

      animRef.current = requestAnimationFrame(animate);
    };

    animate();
    return () => cancelAnimationFrame(animRef.current);
  }, [amrs, congestionZones, showHeatmap, showPaths, isRunning, selectedAMR]);

  useEffect(() => {
    const interval = setInterval(() => {
      setAmrs(prev => prev.map(amr => ({
        ...amr,
        battery: Math.max(0, amr.battery - (amr.status === 'active' ? 0.5 : 0.1)),
        temperature: 25 + Math.random() * 35,
        vibration: Math.max(0, amr.vibration + (Math.random() - 0.5) * 0.5),
        failureProbability: Math.min(1, Math.max(0, amr.failureProbability + (Math.random() - 0.5) * 0.05)),
      })));

      setCongestionZones(prev => prev.map(zone => ({
        ...zone,
        intensity: Math.min(1, Math.max(0, zone.intensity + (Math.random() - 0.5) * 0.1)),
      })));
    }, 2000);
    return () => clearInterval(interval);
  }, []);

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
        <h1 className="text-2xl font-bold text-white">Warehouse Fleet Management</h1>
        <p className="text-sm text-gray-500 mt-1">AMR fleet monitoring, congestion heatmaps, and predictive maintenance</p>
      </motion.div>

      {/* Preset Commands */}
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1 }} transition={{ delay: 0.1 }}>
        <div className="flex flex-wrap gap-2">
          {[
            { label: 'Fleet Status', query: 'Get overall fleet status and performance metrics' },
            { label: 'Congestion Analysis', query: 'Analyze current congestion zones and suggest rerouting' },
            { label: 'Maintenance Schedule', query: 'Generate maintenance schedule based on sensor data' },
            { label: 'Battery Optimization', query: 'Optimize charging schedule for all AMRs' },
            { label: 'Path Planning', query: 'Calculate optimal paths avoiding congestion zones' },
            { label: 'Predict Failures', query: 'Predict potential failures in the next 24 hours' },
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
              <Warehouse className="w-4 h-4 text-neon-blue" /> Warehouse Floor View
            </h3>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setShowHeatmap(!showHeatmap)}
                className={`p-1.5 rounded ${showHeatmap ? 'bg-neon-orange/20 text-neon-orange' : 'bg-dark-700 text-gray-400'}`}
                title="Toggle Heatmap"
              >
                <Activity className="w-3 h-3" />
              </button>
              <button
                onClick={() => setShowPaths(!showPaths)}
                className={`p-1.5 rounded ${showPaths ? 'bg-neon-blue/20 text-neon-blue' : 'bg-dark-700 text-gray-400'}`}
                title="Toggle Paths"
              >
                <MapPin className="w-3 h-3" />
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
              <Activity className="w-4 h-4 text-neon-green" /> Fleet Overview
            </h3>
            <div className="space-y-3">
              {[
                { label: 'Total AMRs', value: amrs.length.toString(), color: 'text-neon-blue' },
                { label: 'Active', value: amrs.filter(a => a.status === 'active').length.toString(), color: 'text-neon-green' },
                { label: 'Idle', value: amrs.filter(a => a.status === 'idle').length.toString(), color: 'text-gray-400' },
                { label: 'Charging', value: amrs.filter(a => a.status === 'charging').length.toString(), color: 'text-yellow-400' },
                { label: 'Maintenance', value: amrs.filter(a => a.status === 'maintenance').length.toString(), color: 'text-orange-400' },
                { label: 'Avg Battery', value: `${(amrs.reduce((s, a) => s + a.battery, 0) / amrs.length).toFixed(1)}%`, color: 'text-neon-green' },
                { label: 'Avg Temp', value: `${(amrs.reduce((s, a) => s + a.temperature, 0) / amrs.length).toFixed(1)}°C`, color: 'text-neon-orange' },
              ].map((s) => (
                <div key={s.label} className="flex justify-between items-center">
                  <span className="text-xs text-gray-500">{s.label}</span>
                  <span className={`text-sm font-mono font-bold ${s.color}`}>{s.value}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Maintenance Alerts */}
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-neon-orange" /> Predictive Maintenance
            </h3>
            <div className="space-y-3">
              {maintenanceAlerts.map((alert, i) => (
                <div key={i} className={`p-2 rounded border ${
                  alert.severity === 'critical' ? 'bg-red-500/10 border-red-500/30' :
                    alert.severity === 'high' ? 'bg-orange-500/10 border-orange-500/30' :
                      alert.severity === 'medium' ? 'bg-yellow-500/10 border-yellow-500/30' :
                        'bg-blue-500/10 border-blue-500/30'
                }`}>
                  <div className="flex justify-between items-start">
                    <div>
                      <p className="text-xs font-semibold text-white">{amrs.find(a => a.id === alert.robotId)?.name}</p>
                      <p className="text-[10px] text-gray-400">{alert.prediction}</p>
                    </div>
                    <span className={`text-[10px] font-mono px-1.5 py-0.5 rounded ${
                      alert.severity === 'critical' ? 'bg-red-500/20 text-red-400' :
                        alert.severity === 'high' ? 'bg-orange-500/20 text-orange-400' :
                          alert.severity === 'medium' ? 'bg-yellow-500/20 text-yellow-400' :
                            'bg-blue-500/20 text-blue-400'
                    }`}>
                      {alert.severity}
                    </span>
                  </div>
                  <div className="mt-1 flex justify-between text-[10px]">
                    <span className="text-gray-500">Confidence: {(alert.confidence * 100).toFixed(0)}%</span>
                    <span className="text-gray-500">TTF: {alert.timeToFailure}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Congestion Zones */}
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <MapPin className="w-4 h-4 text-neon-orange" /> Congestion Zones
            </h3>
            <div className="space-y-3">
              {congestionZones.map((zone, i) => (
                <div key={i} className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded bg-neon-orange/20 flex items-center justify-center">
                    <span className="text-xs font-mono text-neon-orange">{i + 1}</span>
                  </div>
                  <div className="flex-1">
                    <div className="flex justify-between text-xs">
                      <span className="text-gray-400">Zone {i + 1}</span>
                      <span className="text-white">{(zone.intensity * 100).toFixed(0)}%</span>
                    </div>
                    <div className="h-1 bg-dark-600 rounded-full mt-1">
                      <div
                        className="h-full rounded-full"
                        style={{
                          width: `${zone.intensity * 100}%`,
                          backgroundColor: zone.intensity > 0.7 ? '#ff0000' : zone.intensity > 0.4 ? '#ff8800' : '#00ff88',
                        }}
                      />
                    </div>
                  </div>
                  <span className={`text-[10px] ${
                    zone.trend === 'increasing' ? 'text-red-400' :
                      zone.trend === 'decreasing' ? 'text-green-400' : 'text-gray-400'
                  }`}>
                    {zone.trend === 'increasing' ? '↑' : zone.trend === 'decreasing' ? '↓' : '→'}
                  </span>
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
                placeholder="Fleet command..."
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
              <h3 className="text-sm font-semibold text-white">Fleet Command Result</h3>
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

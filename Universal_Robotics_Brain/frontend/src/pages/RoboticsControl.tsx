import { useState, useRef, useEffect } from 'react';
import { motion } from 'framer-motion';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar } from 'recharts';
import { Bot, Play, RotateCcw, Eye, Target, Cpu, Zap, Home, Shield, Wrench, MapPin, Hand, GripHorizontal, Activity, Move } from 'lucide-react';
import { API } from '../api/client';
import StatusBadge from '../components/StatusBadge';

const joints = ['Base', 'Shoulder', 'Elbow', 'Wrist 1', 'Wrist 2', 'Gripper'];

const graspObjects = [
  { id: 'cyl-01', name: 'Steel Cylinder', mass: 450, type: 'power',     width: 45, confidence: 98, color: '#00d4ff', shape: 'cylinder'  },
  { id: 'cub-02', name: 'Aluminum Cube',  mass: 220, type: 'pinch',     width: 28, confidence: 96, color: '#00ff88', shape: 'cube'      },
  { id: 'sph-03', name: 'Rubber Sphere',  mass: 180, type: 'precision', width: 60, confidence: 92, color: '#a855f7', shape: 'sphere'    },
  { id: 'misc-04', name: 'Cable Bundle',  mass: 90,  type: 'precision', width: 35, confidence: 87, color: '#ff8800', shape: 'irregular' },
  { id: 'met-05', name: 'M6 Nut',         mass: 12,  type: 'pinch',     width: 10, confidence: 99, color: '#ff006e', shape: 'cylinder'  },
];

const robots = [
  { id: 'UR-001', name: 'Scout Alpha', status: 'active', battery: 87, task: 'Navigation', type: 'Mobile' },
  { id: 'UR-002', name: 'Builder Beta', status: 'active', battery: 62, task: 'Assembly', type: 'Manipulator' },
  { id: 'UR-003', name: 'Observer Gamma', status: 'idle', battery: 95, task: 'Surveillance', type: 'Drone' },
  { id: 'UR-004', name: 'Carrier Delta', status: 'charging', battery: 34, task: 'Transport', type: 'AGV' },
];

const presets: Record<string, { label: string; query: string; icon: React.ReactNode; color: string }[]> = {
  motion: [
    { label: 'Pick & Place', query: 'pick and place object from conveyor to box', icon: <Target className="w-4 h-4" />, color: 'text-neon-green' },
    { label: 'Move Home', query: 'move robot to home position', icon: <Home className="w-4 h-4" />, color: 'text-neon-blue' },
    { label: 'Avoid Obstacle', query: 'avoid obstacle detected in path', icon: <Shield className="w-4 h-4" />, color: 'text-neon-orange' },
    { label: 'Rotate Joint', query: 'rotate joint 3 by 90 degrees', icon: <RotateCcw className="w-4 h-4" />, color: 'text-neon-purple' },
    { label: 'Fast Transit', query: 'move quickly to waypoint B', icon: <Zap className="w-4 h-4" />, color: 'text-neon-pink' },
    { label: 'Place Precise', query: 'place object precisely on target', icon: <MapPin className="w-4 h-4" />, color: 'text-cyber-400' },
  ],
  perceive: [
    { label: 'Scan Room', query: 'scan room for all objects and obstacles', icon: <Eye className="w-4 h-4" />, color: 'text-neon-blue' },
    { label: 'Detect People', query: 'detect all people in environment', icon: <Target className="w-4 h-4" />, color: 'text-neon-green' },
    { label: 'Map Terrain', query: 'map terrain and identify surfaces', icon: <MapPin className="w-4 h-4" />, color: 'text-neon-orange' },
    { label: 'Find Defects', query: 'identify defects on assembly surface', icon: <Wrench className="w-4 h-4" />, color: 'text-neon-pink' },
    { label: 'Depth Map', query: 'generate depth map of scene', icon: <Eye className="w-4 h-4" />, color: 'text-neon-purple' },
    { label: 'Classify Objects', query: 'detect and classify objects in view', icon: <Target className="w-4 h-4" />, color: 'text-cyber-400' },
  ],
  plan: [
    { label: 'Pick Task', query: 'pick object from shelf A and deliver to station B', icon: <Target className="w-4 h-4" />, color: 'text-neon-green' },
    { label: 'Assembly', query: 'assemble component parts into final product', icon: <Wrench className="w-4 h-4" />, color: 'text-neon-blue' },
    { label: 'Navigate', query: 'navigate from start to goal avoiding obstacles', icon: <MapPin className="w-4 h-4" />, color: 'text-neon-orange' },
    { label: 'Inspect', query: 'inspect product for quality defects', icon: <Eye className="w-4 h-4" />, color: 'text-neon-purple' },
    { label: 'Clean Area', query: 'clean designated area systematically', icon: <Shield className="w-4 h-4" />, color: 'text-neon-pink' },
    { label: 'Multi-Step', query: 'execute complex multi-step manufacturing task', icon: <Cpu className="w-4 h-4" />, color: 'text-cyber-400' },
  ],
};

export default function RoboticsControl() {
  const [activeTab, setActiveTab] = useState<'motion' | 'perceive' | 'plan'>('motion');
  const [query, setQuery] = useState('');
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  // ── Inverse Kinematics ───────────────────────────────────────────────
  const ikCanvasRef = useRef<HTMLCanvasElement>(null);
  const ikAnimRef = useRef<number>(0);
  const ikStartTimeRef = useRef(Date.now());
  const [targetPos, setTargetPos] = useState({ x: 150, y: -150 });
  const [showWorkspace, setShowWorkspace] = useState(true);
  const [ikStats, setIkStats] = useState({ iterations: 0, residual: 0, status: 'Converged' });
  const [ikJointAngles, setIkJointAngles] = useState<number[]>([0, 0, 0]);
  const [ikDragging, setIkDragging] = useState(false);

  // ── Grasp Planning ───────────────────────────────────────────────────
  const graspCanvasRef = useRef<HTMLCanvasElement>(null);
  const graspAnimRef = useRef<number>(0);

  const trajectoryData = Array.from({ length: 30 }, (_, i) => ({
    t: i,
    x: Math.sin(i * 0.2) * 5 + Math.random() * 0.5,
    y: Math.cos(i * 0.15) * 3 + Math.random() * 0.3,
    z: Math.sin(i * 0.1) * 2 + i * 0.1 + Math.random() * 0.2,
  }));

  const sensorData = Array.from({ length: 20 }, (_, i) => ({
    t: i, lidar: 2 + Math.sin(i * 0.3) * 1.5, imu: Math.sin(i * 0.5) * 3, battery: 87 - i * 0.3,
  }));

  const execute = async (presetQuery?: string) => {
    const q = presetQuery || query;
    if (!q.trim()) return;
    setLoading(true);
    setQuery(q);
    try {
      let res;
      if (activeTab === 'motion') res = await API.motionControl({ query: q });
      else if (activeTab === 'perceive') res = await API.perceiveEnvironment({ query: q });
      else res = await API.planTask({ query: q });
      setResult(res);
    } catch (e: any) { setResult({ error: e.message }); }
    setLoading(false);
  };

  const tabs = [
    { key: 'motion' as const, label: 'Motion Control', icon: <Target className="w-4 h-4" /> },
    { key: 'perceive' as const, label: 'Perception', icon: <Eye className="w-4 h-4" /> },
    { key: 'plan' as const, label: 'Task Planning', icon: <Cpu className="w-4 h-4" /> },
  ];

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white">Robotics Control Center</h1>
        <p className="text-sm text-gray-500 mt-1">Motion planning, perception, and task decomposition</p>
      </motion.div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {robots.map((r) => (
          <motion.div key={r.id} initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} className="glass-panel p-4">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <Bot className="w-5 h-5 text-cyber-400" />
                <span className="text-sm font-semibold text-white">{r.name}</span>
              </div>
              <StatusBadge status={r.status} size="sm" />
            </div>
            <div className="space-y-2">
              <div className="flex justify-between text-xs"><span className="text-gray-500">Battery</span><span className="text-white font-mono">{r.battery}%</span></div>
              <div className="h-1.5 bg-dark-600 rounded-full overflow-hidden">
                <div className={`h-full rounded-full ${r.battery > 60 ? 'bg-neon-green' : r.battery > 30 ? 'bg-yellow-400' : 'bg-neon-pink'}`} style={{ width: `${r.battery}%` }} />
              </div>
              <div className="flex justify-between text-xs"><span className="text-gray-500">Task</span><span className="text-cyber-400 font-mono">{r.task}</span></div>
              <div className="flex justify-between text-xs"><span className="text-gray-500">Type</span><span className="text-gray-400 font-mono">{r.type}</span></div>
            </div>
          </motion.div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Trajectory Planning</h3>
          <ResponsiveContainer width="100%" height={250}>
            <LineChart data={trajectoryData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="t" tick={{ fontSize: 10, fill: '#6b7280' }} />
              <YAxis tick={{ fontSize: 10, fill: '#6b7280' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 12 }} />
              <Line type="monotone" dataKey="x" stroke="#00d4ff" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="y" stroke="#00ff88" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="z" stroke="#a855f7" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
          <div className="flex gap-4 mt-2 justify-center">
            <span className="flex items-center gap-1 text-xs text-gray-400"><span className="w-3 h-0.5 bg-[#00d4ff] inline-block" />X-axis</span>
            <span className="flex items-center gap-1 text-xs text-gray-400"><span className="w-3 h-0.5 bg-[#00ff88] inline-block" />Y-axis</span>
            <span className="flex items-center gap-1 text-xs text-gray-400"><span className="w-3 h-0.5 bg-[#a855f7] inline-block" />Z-axis</span>
          </div>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white mb-4">Sensor Fusion</h3>
          <ResponsiveContainer width="100%" height={250}>
            <LineChart data={sensorData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="t" tick={{ fontSize: 10, fill: '#6b7280' }} />
              <YAxis tick={{ fontSize: 10, fill: '#6b7280' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 12 }} />
              <Line type="monotone" dataKey="lidar" stroke="#ff8800" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="imu" stroke="#ff006e" strokeWidth={2} dot={false} />
              <Line type="monotone" dataKey="battery" stroke="#00ff88" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
          <div className="flex gap-4 mt-2 justify-center">
            <span className="flex items-center gap-1 text-xs text-gray-400"><span className="w-3 h-0.5 bg-[#ff8800] inline-block" />LiDAR</span>
            <span className="flex items-center gap-1 text-xs text-gray-400"><span className="w-3 h-0.5 bg-[#ff006e] inline-block" />IMU</span>
            <span className="flex items-center gap-1 text-xs text-gray-400"><span className="w-3 h-0.5 bg-[#00ff88] inline-block" />Battery</span>
          </div>
        </div>
      </div>

      <div className="glass-panel p-5">
        <div className="flex gap-2 mb-4">
          {tabs.map((t) => (
            <button key={t.key} onClick={() => { setActiveTab(t.key); setResult(null); }} className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${activeTab === t.key ? 'bg-cyber-600 text-white' : 'bg-dark-700 text-gray-400 hover:text-white'}`}>
              {t.icon}{t.label}
            </button>
          ))}
        </div>

        <div className="mb-4">
          <p className="text-xs text-gray-500 font-mono mb-2">QUICK ACTIONS - Click to Execute</p>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-2">
            {presets[activeTab].map((p) => (
              <button key={p.label} onClick={() => execute(p.query)} disabled={loading} className="flex items-center gap-2 px-3 py-2.5 bg-dark-700 hover:bg-dark-600 border border-dark-500 hover:border-cyber-500/30 rounded-lg text-xs font-medium text-gray-300 hover:text-white transition-all disabled:opacity-50 text-left">
                <span className={p.color}>{p.icon}</span><span>{p.label}</span>
              </button>
            ))}
          </div>
        </div>

        <div className="flex gap-3">
          <input value={query} onChange={(e) => setQuery(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && execute()} placeholder={`Enter custom ${activeTab} command...`} className="flex-1 bg-dark-700 border border-dark-500 rounded-lg px-4 py-2.5 text-sm text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none" />
          <button onClick={() => execute()} disabled={loading || !query.trim()} className="flex items-center gap-2 px-5 py-2.5 bg-cyber-600 hover:bg-cyber-500 rounded-lg text-sm font-medium text-white transition-colors disabled:opacity-50">
            <Play className="w-4 h-4" />{loading ? 'Processing...' : 'Execute'}
          </button>
          <button onClick={() => { setResult(null); setQuery(''); }} className="p-2.5 bg-dark-700 hover:bg-dark-600 rounded-lg text-gray-400 transition-colors">
            <RotateCcw className="w-4 h-4" />
          </button>
        </div>

        {result && (
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="mt-4 p-4 bg-dark-700 rounded-lg border border-dark-500">
            <div className="flex items-center gap-2 mb-3">
              <StatusBadge status={result.status === 'success' ? 'success' : 'error'} size="sm" />
              <span className="text-xs text-gray-500 font-mono">{result.request_id}</span>
              {result.metrics && <span className="text-xs text-gray-500 font-mono ml-auto">{result.metrics.processing_time_ms}ms</span>}
            </div>
            {result.error && <p className="text-sm text-neon-pink">{result.error}</p>}
            {result.result && (
              <pre className="text-xs text-gray-300 font-mono overflow-x-auto whitespace-pre-wrap bg-dark-600 p-3 rounded">{JSON.stringify(result.result, null, 2)}</pre>
            )}
          </motion.div>
        )}
      </div>

      <div className="glass-panel p-5">
        <h3 className="text-sm font-semibold text-white mb-4">Joint Angles (Current State)</h3>
        <div className="grid grid-cols-6 gap-3">
          {joints.map((j, i) => {
            const angle = Math.sin(Date.now() / 1000 + i) * 90;
            return (
              <div key={j} className="text-center p-3 bg-dark-700 rounded-lg">
                <p className="text-[10px] text-gray-500 font-mono mb-1">{j}</p>
                <p className="text-lg font-bold text-cyber-400 font-mono">{angle.toFixed(1)}</p>
                <div className="mt-2 h-16 bg-dark-600 rounded-lg relative overflow-hidden">
                  <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-cyber-500 to-cyber-400 rounded-lg" style={{ height: `${Math.abs(angle / 180) * 100}%`, opacity: 0.6 }} />
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* ═══ INVERSE KINEMATICS CANVAS + GRASP PLANNING ═══ */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Inverse Kinematics Canvas */}
        <div className="lg:col-span-2 glass-panel p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Move className="w-4 h-4 text-neon-purple" /> Inverse Kinematics (CCD Solver)
              <span className="text-[10px] text-gray-500 font-mono ml-1">— drag target to solve</span>
            </h3>
            <div className="flex gap-2 items-center">
              <button onClick={() => setShowWorkspace(!showWorkspace)} className={`px-2 py-1 rounded text-[11px] flex items-center gap-1 ${showWorkspace ? 'bg-neon-green/20 text-neon-green' : 'bg-dark-700 text-gray-400'}`}>
                <Eye className="w-3 h-3" /> Workspace
              </button>
              <button
                onClick={() => setTargetPos({ x: Math.floor(Math.random() * 280) - 140, y: -Math.floor(80 + Math.random() * 140) })}
                className="px-2 py-1 bg-cyber-600 hover:bg-cyber-500 rounded text-[11px] text-white flex items-center gap-1"
              >
                <Target className="w-3 h-3" /> Random Target
              </button>
            </div>
          </div>

          <div className="flex gap-2 mb-2 text-[11px] font-mono">
            <span className="px-2 py-0.5 rounded bg-dark-700 text-gray-400">Target: ({targetPos.x.toFixed(0)}, {targetPos.y.toFixed(0)})</span>
            <span className={`px-2 py-0.5 rounded ${ikStats.status === 'Converged' ? 'bg-neon-green/15 text-neon-green' : 'bg-red-500/15 text-red-400'}`}>
              {ikStats.status}
            </span>
            <span className="px-2 py-0.5 rounded bg-dark-700 text-gray-400">Iter: {ikStats.iterations}</span>
            <span className={`px-2 py-0.5 rounded ${ikStats.residual < 1 ? 'bg-neon-green/15 text-neon-green' : 'bg-neon-orange/15 text-neon-orange'}`}>
              Residual: {ikStats.residual.toFixed(2)}
            </span>
          </div>

          <canvas
            ref={ikCanvasRef}
            className="w-full h-[340px] bg-dark-900 rounded-lg cursor-crosshair"
            onMouseDown={(e) => {
              const c = ikCanvasRef.current; if (!c) return;
              const rect = c.getBoundingClientRect();
              const cx = rect.width / 2, cy = rect.height * 0.78;
              setTargetPos({ x: e.clientX - rect.left - cx, y: e.clientY - rect.top - cy });
              setIkDragging(true);
            }}
            onMouseMove={(e) => {
              if (!ikDragging) return;
              const c = ikCanvasRef.current; if (!c) return;
              const rect = c.getBoundingClientRect();
              const cx = rect.width / 2, cy = rect.height * 0.78;
              setTargetPos({ x: e.clientX - rect.left - cx, y: e.clientY - rect.top - cy });
            }}
            onMouseUp={() => setIkDragging(false)}
            onMouseLeave={() => setIkDragging(false)}
          />

          {/* IK Joint Angles readout */}
          <div className="grid grid-cols-3 gap-2 mt-3">
            {['Shoulder (θ₀)', 'Elbow (θ₁)', 'Wrist (θ₂)'].map((label, i) => (
              <div key={label} className="bg-dark-700 rounded-lg p-2 text-center">
                <p className="text-[10px] text-gray-500 font-mono">{label}</p>
                <p className="text-sm font-bold text-neon-blue font-mono">{(ikJointAngles[i] * 180 / Math.PI).toFixed(1)}°</p>
              </div>
            ))}
          </div>
        </div>

        {/* Grasp Planning Panel */}
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-3">
            <Hand className="w-4 h-4 text-neon-pink" /> Grasp Planning
          </h3>

          <canvas ref={graspCanvasRef} className="w-full h-[150px] bg-dark-900 rounded-lg mb-3" />

          <p className="text-[10px] text-gray-500 font-mono mb-2">DETECTED OBJECTS</p>
          <div className="space-y-2 max-h-[200px] overflow-y-auto">
            {graspObjects.map((obj) => {
              const mu = 0.7;                  // friction coefficient
              const gravity = 9.81;
              const normalForce = (obj.mass * gravity / 1000) / mu;  // N (mass in grams → kg)
              const gripForce = (mu * normalForce).toFixed(2);
              const badgeColor = obj.type === 'power' ? 'bg-neon-orange/15 text-neon-orange' :
                                 obj.type === 'pinch' ? 'bg-neon-blue/15 text-neon-blue' :
                                                        'bg-neon-pink/15 text-neon-pink';
              return (
                <motion.div key={obj.id} whileHover={{ scale: 1.02 }}
                  className="bg-dark-700 border border-dark-500 hover:border-cyber-500/40 rounded-lg p-2.5 transition-colors">
                  <div className="flex items-center justify-between mb-1">
                    <span className="flex items-center gap-2 text-xs font-semibold text-white">
                      <span className="w-2 h-2 rounded-full" style={{ background: obj.color }} />
                      {obj.name}
                    </span>
                    <span className={`text-[10px] px-1.5 py-0.5 rounded font-mono uppercase ${badgeColor}`}>{obj.type}</span>
                  </div>
                  <div className="grid grid-cols-4 gap-1 text-[10px] mt-1">
                    <div><span className="text-gray-500">Mass</span><div className="text-white font-mono">{obj.mass}g</div></div>
                    <div><span className="text-gray-500">Force</span><div className="text-neon-green font-mono">{gripForce}N</div></div>
                    <div><span className="text-gray-500">Width</span><div className="text-white font-mono">{obj.width}mm</div></div>
                    <div><span className="text-gray-500">Conf</span><div className="text-cyber-400 font-mono">{obj.confidence}%</div></div>
                  </div>
                  {/* Mini grip-strength bar */}
                  <div className="h-1 bg-dark-600 rounded-full mt-1.5 overflow-hidden">
                    <div className="h-full bg-gradient-to-r from-neon-green via-neon-orange to-neon-pink rounded-full"
                         style={{ width: `${Math.min(100, (obj.mass / 500) * 100)}%`, opacity: 0.7 }} />
                  </div>
                </motion.div>
              );
            })}
          </div>
        </div>
      </div>

      {/* IK Joint Torque / Reachability bars (small 2-col strip) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-3">
            <Activity className="w-4 h-4 text-neon-blue" /> IK Solver Performance (Last 25 solves)
          </h3>
          <ResponsiveContainer width="100%" height={140}>
            <BarChart data={Array.from({ length: 25 }, (_, i) => ({
              run: i + 1,
              iterations: 3 + Math.floor(Math.random() * 22),
              residual: +(Math.random() * 0.8).toFixed(2),
            }))}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="run" tick={{ fontSize: 9, fill: '#6b7280' }} />
              <YAxis tick={{ fontSize: 9, fill: '#6b7280' }} />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Bar dataKey="iterations" fill="#00d4ff" radius={[3, 3, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <div className="glass-panel p-5">
          <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-3">
            <GripHorizontal className="w-4 h-4 text-neon-orange" /> Gripper Calibration Curve
          </h3>
          <ResponsiveContainer width="100%" height={140}>
            <LineChart data={Array.from({ length: 20 }, (_, i) => ({
              x: i,
              openForce: 18 + Math.sin(i * 0.4) * 4 + Math.random() * 1.2,
              closeForce: 32 + Math.cos(i * 0.3) * 6 + Math.random() * 1.6,
            }))}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1c2640" />
              <XAxis dataKey="x" tick={{ fontSize: 9, fill: '#6b7280' }} />
              <YAxis tick={{ fontSize: 9, fill: '#6b7280' }} unit="N" />
              <Tooltip contentStyle={{ background: '#0f1524', border: '1px solid #243050', borderRadius: 8, fontSize: 11 }} />
              <Line type="monotone" dataKey="openForce"  stroke="#00ff88" strokeWidth={2} dot={false} name="Open"  />
              <Line type="monotone" dataKey="closeForce" stroke="#ff8800" strokeWidth={2} dot={false} name="Close" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );

  // ─── IK + Grasp effects
  useEffect(() => {
    const ikLimbLens = [120, 100, 80];
    let angles = [0, 0, 0];                  // mutable working set

    const fk = (a: number[]) => {
      let px = 0, py = 0, theta = 0;
      const points = [{ x: px, y: py }];
      for (let i = 0; i < a.length; i++) {
        theta += a[i];
        px += Math.cos(theta) * ikLimbLens[i];
        py += Math.sin(theta) * ikLimbLens[i];
        points.push({ x: px, y: py });
      }
      return { points, ee: points[points.length - 1] };
    };

    // CCD IK
    let iter = 0; let residual = 1000; let status = 'solving';
    const target = { x: targetPos.x, y: targetPos.y };
    for (iter = 0; iter < 50; iter++) {
      const { points, ee } = fk(angles);
      const dx = target.x - ee.x, dy = target.y - ee.y;
      residual = Math.sqrt(dx * dx + dy * dy);
      if (residual < 1) { status = 'Converged'; break; }
      for (let j = angles.length - 1; j >= 0; j--) {
        const pJx = points[j].x, pJy = points[j].y;
        const toEex = ee.x - pJx,  toEey = ee.y - pJy;
        const toTarx = target.x - pJx, toTary = target.y - pJy;
        const a1 = Math.atan2(toEey, toEex);
        const a2 = Math.atan2(toTary, toTarx);
        angles[j] += (a2 - a1);
      }
    }
    if (status === 'solving') {
      // Test if reachable: max reach = sum of limb lengths
      const reach = ikLimbLens.reduce((s, l) => s + l, 0);
      const dist = Math.sqrt(target.x * target.x + target.y * target.y);
      status = dist > reach ? 'Unreachable' : (residual < 5 ? 'Converged' : 'Stalled');
    }
    setIkStats({ iterations: iter, residual, status });
    setIkJointAngles([...angles]);

    const c = ikCanvasRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    const cssW = c.clientWidth || 600, cssH = c.clientHeight || 340;
    c.width = cssW * dpr; c.height = cssH * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, cssW, cssH);

    const cx = cssW / 2, cyBase = cssH * 0.78;

    // Workspace boundary
    if (showWorkspace) {
      const reach = ikLimbLens.reduce((s, l) => s + l, 0);
      for (let r = 30; r <= reach; r += 30) {
        const grad = ctx.createRadialGradient(cx, cyBase, r - 30, cx, cyBase, r);
        grad.addColorStop(0, 'rgba(0, 255, 136, 0.0)');
        grad.addColorStop(1, 'rgba(0, 255, 136, 0.06)');
        ctx.fillStyle = grad;
        ctx.beginPath(); ctx.arc(cx, cyBase, r, 0, Math.PI * 2); ctx.fill();
      }
      ctx.strokeStyle = 'rgba(0, 255, 136, 0.35)';
      ctx.setLineDash([4, 4]); ctx.lineWidth = 1;
      ctx.beginPath(); ctx.arc(cx, cyBase, reach, 0, Math.PI * 2); ctx.stroke();
      ctx.setLineDash([]);
    }

    // Solve FK on solved angles for drawing
    const { points, ee } = fk(angles);

    // Arm segments
    for (let i = 0; i < points.length - 1; i++) {
      const p1x = cx + points[i].x, p1y = cyBase + points[i].y;
      const p2x = cx + points[i + 1].x, p2y = cyBase + points[i + 1].y;
      ctx.beginPath(); ctx.moveTo(p1x, p1y); ctx.lineTo(p2x, p2y);
      const grad = ctx.createLinearGradient(p1x, p1y, p2x, p2y);
      grad.addColorStop(0, i % 2 === 0 ? '#00d4ff' : '#00ff88');
      grad.addColorStop(1, i % 2 === 0 ? '#a855f7' : '#00d4ff');
      ctx.strokeStyle = grad; ctx.lineWidth = 8 - i * 1.2; ctx.stroke();
    }
    // Joints
    points.forEach((p, i) => {
      const x = cx + p.x, y = cyBase + p.y;
      ctx.beginPath(); ctx.arc(x, y, i === 0 ? 8 : 5, 0, Math.PI * 2);
      ctx.fillStyle = i === 0 ? '#a855f7' : '#00d4ff'; ctx.fill();
      ctx.strokeStyle = '#0f1524'; ctx.lineWidth = 2; ctx.stroke();
    });
    // End effector
    const eex = cx + ee.x, eey = cyBase + ee.y;
    ctx.beginPath(); ctx.arc(eex, eey, 9, 0, Math.PI * 2);
    ctx.fillStyle = '#ff006e'; ctx.fill();
    ctx.beginPath(); ctx.arc(eex, eey, 16, 0, Math.PI * 2);
    ctx.strokeStyle = 'rgba(255, 0, 110, 0.4)'; ctx.lineWidth = 1; ctx.stroke();
    // Gripper fingers
    ctx.strokeStyle = '#ff006e'; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(eex - 4, eey + 14); ctx.lineTo(eex - 8, eey + 24); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(eex + 4, eey + 14); ctx.lineTo(eex + 8, eey + 24); ctx.stroke();

    // Target
    const tx = cx + target.x, ty = cyBase + target.y;
    const pulse = 12 + Math.sin((Date.now() - ikStartTimeRef.current) / 250) * 4;
    ctx.beginPath(); ctx.arc(tx, ty, pulse, 0, Math.PI * 2);
    ctx.strokeStyle = status === 'Converged' ? 'rgba(0, 255, 136, 0.5)' : 'rgba(255, 136, 0, 0.5)';
    ctx.lineWidth = 1; ctx.stroke();
    ctx.beginPath(); ctx.moveTo(tx - 10, ty); ctx.lineTo(tx + 10, ty);
    ctx.moveTo(tx, ty - 10); ctx.lineTo(tx, ty + 10);
    ctx.strokeStyle = status === 'Converged' ? '#00ff88' : '#ff8800';
    ctx.lineWidth = 2; ctx.stroke();
    ctx.beginPath(); ctx.arc(tx, ty, 4, 0, Math.PI * 2);
    ctx.fillStyle = status === 'Converged' ? '#00ff88' : '#ff8800'; ctx.fill();

    // Labels
    ctx.fillStyle = '#6b7280'; ctx.font = '10px JetBrains Mono';
    ctx.fillText('Base (0,0)', cx - 28, cyBase + 18);
    ctx.fillText(`EE: (${ee.x.toFixed(0)}, ${ee.y.toFixed(0)})`, eex + 14, eey);
    ctx.fillText(`θ₀=${(angles[0] * 180 / Math.PI).toFixed(0)}°  θ₁=${(angles[1] * 180 / Math.PI).toFixed(0)}°  θ₂=${(angles[2] * 180 / Math.PI).toFixed(0)}°`, 10, cssH - 8);

    return () => cancelAnimationFrame(ikAnimRef.current);
  }, [targetPos, showWorkspace]);

  useEffect(() => {
    return () => cancelAnimationFrame(ikAnimRef.current);
  }, []);


  useEffect(() => {
    const c = graspCanvasRef.current; if (!c) return;
    const ctx = c.getContext('2d'); if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    const cssW = c.clientWidth || 280, cssH = c.clientHeight || 150;
    c.width = cssW * dpr; c.height = cssH * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const draw = () => {
      ctx.clearRect(0, 0, cssW, cssH);
      // Grid
      ctx.strokeStyle = 'rgba(0, 212, 255, 0.06)'; ctx.lineWidth = 0.5;
      for (let x = 0; x < cssW; x += 20) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, cssH); ctx.stroke(); }
      for (let y = 0; y < cssH; y += 20) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(cssW, y); ctx.stroke(); }

      const positions = [
        { x: cssW * 0.22, y: cssH * 0.55, w: 30 },
        { x: cssW * 0.50, y: cssH * 0.65, w: 24 },
        { x: cssW * 0.78, y: cssH * 0.50, w: 36 },
      ];

      // Bounding boxes
      positions.forEach((p, i) => {
        ctx.strokeStyle = graspObjects[i].color; ctx.lineWidth = 1.5;
        ctx.setLineDash([3, 2]);
        ctx.strokeRect(p.x - p.w / 2, p.y - p.w / 2, p.w, p.w);
        ctx.setLineDash([]);
      });

      // Animated gripper fingers on primary object
      const t = Date.now() / 250;
      const target = positions[0];
      const closeAmt = 14 + Math.sin(t) * 8;
      ctx.strokeStyle = '#ff006e'; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(target.x - closeAmt, target.y - 24); ctx.lineTo(target.x - closeAmt, target.y + 24); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(target.x + closeAmt, target.y - 24); ctx.lineTo(target.x + closeAmt, target.y + 24); ctx.stroke();
      ctx.strokeStyle = 'rgba(255, 0, 110, 0.4)'; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.arc(target.x, target.y, 28, 0, Math.PI * 2); ctx.stroke();

      ctx.fillStyle = '#6b7280'; ctx.font = '9px JetBrains Mono';
      ctx.fillText('Live grasp preview', 6, cssH - 6);

      graspAnimRef.current = requestAnimationFrame(draw);
    };
    draw();
    return () => cancelAnimationFrame(graspAnimRef.current);
  }, []);
}

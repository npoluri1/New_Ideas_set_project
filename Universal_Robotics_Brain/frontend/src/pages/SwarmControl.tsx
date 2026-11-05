import { useState, useEffect, useRef, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Network, Zap, Users, GitBranch, Play, Pause, RotateCcw, Settings,
  Activity, Radio, Shield, Target, ArrowUpRight, ChevronDown, AlertTriangle,
  Battery, Wifi, WifiOff, Eye, EyeOff, Sliders, TrendingDown, TrendingUp,
  RotateCw, Maximize2, Minimize2, Volume2, VolumeX, X
} from 'lucide-react';
import { API } from '../api/client';
import StatusBadge from '../components/StatusBadge';

interface SwarmRobot {
  id: string;
  x: number;
  y: number;
  vx: number;
  vy: number;
  color: string;
  status: 'active' | 'idle' | 'error' | 'charging' | 'failed';
  battery: number;
  speed: number;
  task: 'exploring' | 'exploiting' | 'charging' | 'idle' | 'returning';
  latency: number;
  messagesSent: number;
  messagesReceived: number;
}

interface SwarmStats {
  activeRobots: number;
  totalRobots: number;
  formation: string;
  avgSpeed: number;
  consensus: number;
  messagesPerSec: number;
  coverageArea: number;
  uptime: number;
  tasksCompleted: number;
  errorRate: number;
  avgBattery: number;
  networkHealth: number;
}

interface CommunicationLink {
  from: string;
  to: string;
  latency: number;
  bandwidth: number;
  status: 'optimal' | 'good' | 'degraded' | 'critical';
  messagesForwarded: number;
}

interface FormationTransition {
  from: string;
  to: string;
  progress: number;
  duration: number;
}

const FORMATIONS = [
  { id: 'circle', label: 'Circle', icon: '⭕', desc: 'Circular patrol pattern', color: '#00d4ff' },
  { id: 'line', label: 'Line', icon: '➡️', desc: 'Linear formation', color: '#00ff88' },
  { id: 'v', label: 'V-Shape', icon: '🔺', desc: 'V-formation for efficiency', color: '#a855f7' },
  { id: 'grid', label: 'Grid', icon: '⊞', desc: 'Grid coverage pattern', color: '#ff006e' },
  { id: 'spiral', label: 'Spiral', icon: '🌀', desc: 'Spiral search pattern', color: '#ff8800' },
  { id: 'diamond', label: 'Diamond', icon: '🔷', desc: 'Diamond formation', color: '#fbbf24' },
  { id: 'hexagon', label: 'Hexagon', icon: '⬡', desc: 'Hexagonal coverage', color: '#34d399' },
  { id: 'wave', label: 'Wave', icon: '🌊', desc: 'Wave propagation', color: '#60a5fa' },
];

const SWARM_PRESETS = [
  { label: 'Formation Patrol', query: 'Execute circular patrol formation with 10 robots', icon: Target, color: 'neon-blue' },
  { label: 'Grid Search', query: 'Deploy grid search pattern for area coverage', icon: Shield, color: 'neon-green' },
  { label: 'V-Attack', query: 'Execute V-formation attack strategy', icon: ArrowUpRight, color: 'neon-red' },
  { label: 'Spiral Scan', query: 'Initiate spiral scan pattern from center', icon: Activity, color: 'neon-purple' },
  { label: 'Diamond Defense', query: 'Form diamond defensive formation', icon: Shield, color: 'neon-orange' },
  { label: 'Wave Propagation', query: 'Execute wave propagation pattern', icon: Radio, color: 'neon-pink' },
  { label: 'Split & Search', query: 'Split into sub-swarms for parallel search', icon: GitBranch, color: 'neon-blue' },
  { label: 'Merge & Converge', query: 'Merge all robots to convergence point', icon: Target, color: 'neon-green' },
];

const TASK_COLORS: Record<string, string> = {
  exploring: '#00d4ff',
  exploiting: '#00ff88',
  charging: '#fbbf24',
  idle: '#6b7280',
  returning: '#a855f7',
};

export default function SwarmControl() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const heatmapCanvasRef = useRef<HTMLCanvasElement>(null);
  const robotsRef = useRef<SwarmRobot[]>([]);
  const historyRef = useRef<{ robots: SwarmRobot[]; timestamp: number }[]>([]);
  const [robots, setRobots] = useState<SwarmRobot[]>([]);
  const [query, setQuery] = useState('');
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [formation, setFormation] = useState<string>('circle');
  const [prevFormation, setPrevFormation] = useState<string>('circle');
  const [isRunning, setIsRunning] = useState(true);
  const [showFormationMenu, setShowFormationMenu] = useState(false);
  const [showHeatmap, setShowHeatmap] = useState(false);
  const [showTaskOverlay, setShowTaskOverlay] = useState(true);
  const [showCommLinks, setShowCommLinks] = useState(true);
  const [failureInjection, setFailureInjection] = useState<string | null>(null);
  const [bandwidthDegradation, setBandwidthDegradation] = useState(0);
  const [timeScrubber, setTimeScrubber] = useState(100);
  const [isScrubbing, setIsScrubbing] = useState(false);
  const [transitionProgress, setTransitionProgress] = useState(1);
  const [consensusHistory, setConsensusHistory] = useState<number[]>([]);
  const [selectedRobot, setSelectedRobot] = useState<SwarmRobot | null>(null);
  const [stats, setStats] = useState<SwarmStats>({
    activeRobots: 8,
    totalRobots: 10,
    formation: 'circle',
    avgSpeed: 1.2,
    consensus: 94.2,
    messagesPerSec: 127,
    coverageArea: 2400,
    uptime: 99.8,
    tasksCompleted: 156,
    errorRate: 0.3,
    avgBattery: 87.5,
    networkHealth: 96.3,
  });
  const [commLinks, setCommLinks] = useState<CommunicationLink[]>([]);
  const animRef = useRef<number>(0);

  const initRobots = useCallback(() => {
    const colors = ['#00d4ff', '#00ff88', '#a855f7', '#ff006e', '#ff8800', '#fbbf24', '#34d399', '#60a5fa', '#f472b6', '#c084fc'];
    const tasks: SwarmRobot['task'][] = ['exploring', 'exploiting', 'charging', 'idle', 'returning'];
    robotsRef.current = Array.from({ length: 10 }, (_, i) => ({
      id: `swarm-${i}`,
      x: 300 + Math.cos(i * Math.PI * 2 / 10) * 100,
      y: 200 + Math.sin(i * Math.PI * 2 / 10) * 100,
      vx: (Math.random() - 0.5) * 2,
      vy: (Math.random() - 0.5) * 2,
      color: colors[i % colors.length],
      status: i < 8 ? 'active' : (i === 8 ? 'idle' : 'charging'),
      battery: 70 + Math.random() * 30,
      speed: 0.8 + Math.random() * 0.8,
      task: tasks[Math.floor(Math.random() * tasks.length)],
      latency: 1 + Math.random() * 4,
      messagesSent: Math.floor(Math.random() * 100),
      messagesReceived: Math.floor(Math.random() * 100),
    }));

    const links: CommunicationLink[] = Array.from({ length: 9 }, (_, i) => ({
      from: `swarm-${i}`,
      to: `swarm-${(i + 1) % 10}`,
      latency: 1 + Math.random() * 4,
      bandwidth: 80 + Math.random() * 20,
      status: 'optimal',
      messagesForwarded: Math.floor(Math.random() * 50),
    }));
    setCommLinks(links);
  }, []);

  useEffect(() => {
    initRobots();
    return () => {
      cancelAnimationFrame(animRef.current);
    };
  }, [initRobots]);

  useEffect(() => {
    if (failureInjection) {
      const robot = robotsRef.current.find(r => r.id === failureInjection);
      if (robot) {
        robot.status = 'failed';
        robot.task = 'idle';
        robot.speed = 0;
      }
    }
  }, [failureInjection]);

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

    const center = { x: w / 2, y: h / 2 };
    let time = 0;

    const animate = () => {
      if (!isRunning && !isScrubbing) {
        animRef.current = requestAnimationFrame(animate);
        return;
      }

      time += 0.02;
      ctx.clearRect(0, 0, w, h);

      // Grid background
      ctx.strokeStyle = 'rgba(41, 139, 255, 0.08)';
      ctx.lineWidth = 0.5;
      for (let x = 0; x < w; x += 30) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke(); }
      for (let y = 0; y < h; y += 30) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke(); }

      const boids = robotsRef.current;
      const effectiveBoids = isScrubbing && historyRef.current[timeScrubber]
        ? historyRef.current[timeScrubber].robots
        : boids;

      // Formation transition interpolation
      const getTargetPosition = (b: SwarmRobot, i: number, total: number): { x: number; y: number } => {
        const radius = 100;
        const t = transitionProgress;

        const getPosition = (form: string, robot: SwarmRobot, idx: number): { x: number; y: number } => {
          switch (form) {
            case 'circle':
              return {
                x: center.x + Math.cos(time * 0.3 + idx * Math.PI * 2 / total) * radius,
                y: center.y + Math.sin(time * 0.3 + idx * Math.PI * 2 / total) * radius,
              };
            case 'line':
              return {
                x: 60 + idx * 45,
                y: center.y + Math.sin(time + idx * 0.5) * 20,
              };
            case 'v': {
              const side = idx % 2 === 0 ? 1 : -1;
              const row = Math.floor(idx / 2);
              return {
                x: center.x + side * (row * 30 + 20),
                y: center.y - 80 + row * 35,
              };
            }
            case 'grid':
              return {
                x: 80 + (idx % 4) * 80,
                y: 60 + Math.floor(idx / 4) * 60,
              };
            case 'spiral': {
              const spiralAngle = time * 0.5 + idx * 0.6;
              const spiralR = 20 + idx * 12;
              return {
                x: center.x + Math.cos(spiralAngle) * spiralR,
                y: center.y + Math.sin(spiralAngle) * spiralR,
              };
            }
            case 'diamond': {
              const dSide = idx % 2 === 0 ? 1 : -1;
              const dRow = Math.floor(idx / 2);
              return {
                x: center.x + dSide * (dRow * 25),
                y: center.y - 60 + dRow * 30,
              };
            }
            case 'hexagon': {
              const hexAngle = (idx / total) * Math.PI * 2;
              const hexR = 90;
              return {
                x: center.x + Math.cos(hexAngle + time * 0.2) * hexR,
                y: center.y + Math.sin(hexAngle + time * 0.2) * hexR,
              };
            }
            case 'wave':
              return {
                x: 60 + idx * 40,
                y: center.y + Math.sin(time * 2 + idx * 0.8) * 50,
              };
            default:
              return { x: center.x, y: center.y };
          }
        };

        const fromPos = getPosition(prevFormation, b, i);
        const toPos = getPosition(formation, b, i);
        return {
          x: fromPos.x + (toPos.x - fromPos.x) * t,
          y: fromPos.y + (toPos.y - fromPos.y) * t,
        };
      };

      effectiveBoids.forEach((b, i) => {
        if (b.status === 'failed') return;

        const target = getTargetPosition(b, i, effectiveBoids.length);
        b.vx += (target.x - b.x) * 0.02 + (Math.random() - 0.5) * 0.3;
        b.vy += (target.y - b.y) * 0.02 + (Math.random() - 0.5) * 0.3;
        b.vx *= 0.95;
        b.vy *= 0.95;
        b.x += b.vx;
        b.y += b.vy;
        b.speed = Math.hypot(b.vx, b.vy);
      });

      // Update transition progress
      if (transitionProgress < 1) {
        setTransitionProgress(prev => Math.min(1, prev + 0.02));
      }

      // Draw communication links
      if (showCommLinks) {
        effectiveBoids.forEach((b, i) => {
          effectiveBoids.forEach((b2, j) => {
            if (j <= i) return;
            const dist = Math.hypot(b.x - b2.x, b.y - b2.y);
            if (dist < 120) {
              const alpha = (1 - dist / 120) * (1 - bandwidthDegradation / 100);
              ctx.strokeStyle = b.status === 'failed' || b2.status === 'failed'
                ? `rgba(255, 0, 0, ${alpha})`
                : `rgba(0, 212, 255, ${alpha})`;
              ctx.lineWidth = 0.8;
              ctx.beginPath();
              ctx.moveTo(b.x, b.y);
              ctx.lineTo(b2.x, b2.y);
              ctx.stroke();
            }
          });
        });
      }

      // Draw task heat overlay
      if (showTaskOverlay) {
        effectiveBoids.forEach((b) => {
          const gradient = ctx.createRadialGradient(b.x, b.y, 0, b.x, b.y, 30);
          const taskColor = TASK_COLORS[b.task] || '#6b7280';
          gradient.addColorStop(0, taskColor + '40');
          gradient.addColorStop(1, taskColor + '00');
          ctx.fillStyle = gradient;
          ctx.beginPath();
          ctx.arc(b.x, b.y, 30, 0, Math.PI * 2);
          ctx.fill();
        });
      }

      // Draw robots
      effectiveBoids.forEach((b) => {
        const isSelected = selectedRobot?.id === b.id;
        const isFailed = b.status === 'failed';

        // Robot body
        ctx.beginPath();
        ctx.arc(b.x, b.y, isSelected ? 8 : 6, 0, Math.PI * 2);
        ctx.fillStyle = isFailed ? '#ff0000' : b.color;
        ctx.fill();

        // Robot glow
        ctx.beginPath();
        ctx.arc(b.x, b.y, isSelected ? 14 : 10, 0, Math.PI * 2);
        ctx.strokeStyle = isFailed ? '#ff0000' : b.color;
        ctx.lineWidth = isSelected ? 2 : 1;
        ctx.globalAlpha = isFailed ? 0.8 : 0.4;
        ctx.stroke();
        ctx.globalAlpha = 1;

        // Robot ID
        ctx.fillStyle = isFailed ? '#ff0000' : b.color;
        ctx.font = '8px JetBrains Mono';
        ctx.fillText(b.id.split('-')[1], b.x - 3, b.y - 12);

        // Battery indicator
        if (b.battery < 30) {
          ctx.fillStyle = '#ff0000';
          ctx.font = '6px JetBrains Mono';
          ctx.fillText('⚡', b.x + 8, b.y - 8);
        }

        // Task indicator
        if (showTaskOverlay) {
          ctx.fillStyle = TASK_COLORS[b.task];
          ctx.font = '6px JetBrains Mono';
          const taskSymbol = b.task === 'exploring' ? '🔍' : b.task === 'exploiting' ? '⛏️' : b.task === 'charging' ? '🔋' : '💤';
          ctx.fillText(taskSymbol, b.x - 3, b.y + 16);
        }
      });

      // Store history for scrubbing
      if (!isScrubbing && time % 0.5 < 0.02) {
        historyRef.current.push({
          robots: effectiveBoids.map(r => ({ ...r })),
          timestamp: Date.now(),
        });
        if (historyRef.current.length > 200) historyRef.current.shift();
      }

      animRef.current = requestAnimationFrame(animate);
    };

    animate();
    return () => cancelAnimationFrame(animRef.current);
  }, [formation, prevFormation, transitionProgress, isRunning, isScrubbing, showHeatmap, showTaskOverlay, showCommLinks, bandwidthDegradation, failureInjection, selectedRobot, timeScrubber]);

  useEffect(() => { setRobots([...robotsRef.current]); }, [formation, isRunning]);

  // Dynamic stats update
  useEffect(() => {
    const interval = setInterval(() => {
      const activeRobots = robotsRef.current.filter(r => r.status !== 'failed').length;
      const avgBattery = robotsRef.current.reduce((sum, r) => sum + r.battery, 0) / robotsRef.current.length;
      const avgLatency = commLinks.reduce((sum, l) => sum + l.latency, 0) / commLinks.length;

      setStats(prev => ({
        ...prev,
        activeRobots,
        avgSpeed: 0.8 + Math.random() * 0.8,
        consensus: Math.max(60, 94 - (10 - activeRobots) * 3 - bandwidthDegradation * 0.3 + (Math.random() - 0.5) * 4),
        messagesPerSec: Math.max(20, 127 - bandwidthDegradation * 0.8 + (Math.random() - 0.5) * 20),
        coverageArea: Math.max(500, 2400 - (10 - activeRobots) * 200),
        avgBattery,
        networkHealth: Math.max(50, 96.3 - bandwidthDegradation * 0.5 - (10 - activeRobots) * 2),
      }));

      setConsensusHistory(prev => {
        const newHistory = [...prev, stats.consensus];
        return newHistory.slice(-50);
      });

      setCommLinks(prev => prev.map(link => ({
        ...link,
        latency: (1 + Math.random() * 4) * (1 + bandwidthDegradation / 100),
        bandwidth: Math.max(10, (80 + Math.random() * 20) * (1 - bandwidthDegradation / 100)),
        status: bandwidthDegradation > 70 ? 'critical' :
          bandwidthDegradation > 40 ? 'degraded' :
            link.latency > 4 ? 'good' : 'optimal',
      })));
    }, 2000);
    return () => clearInterval(interval);
  }, [bandwidthDegradation, commLinks.length, stats.consensus]);

  const handleFormationChange = (newFormation: string) => {
    if (newFormation === formation) return;
    setPrevFormation(formation);
    setFormation(newFormation);
    setTransitionProgress(0);
    setShowFormationMenu(false);
  };

  const executeSwarm = async (command?: string) => {
    const cmd = command || query;
    if (!cmd.trim()) return;
    setLoading(true);
    try {
      const res = await API.coordinateSwarm({ query: cmd, parameters: { formation, robot_count: 10 } });
      setResult(res);
    } catch (e: any) { setResult({ error: e.message }); }
    setLoading(false);
  };

  const injectFailure = (robotId: string | null) => {
    if (robotId) {
      const robot = robotsRef.current.find(r => r.id === robotId);
      if (robot) {
        robot.status = 'failed';
        robot.task = 'idle';
        robot.speed = 0;
        robot.vx = 0;
        robot.vy = 0;
      }
    } else {
      robotsRef.current.forEach(r => {
        if (r.status === 'failed') {
          r.status = 'active';
          r.task = 'exploring';
          r.speed = 0.8 + Math.random() * 0.8;
        }
      });
    }
    setFailureInjection(robotId);
  };

  return (
    <div className="space-y-6">
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <h1 className="text-2xl font-bold text-white">Swarm Coordination</h1>
        <p className="text-sm text-gray-500 mt-1">Multi-robot formation control and task allocation</p>
      </motion.div>

      {/* Preset Quick-Action Buttons */}
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1 }} transition={{ delay: 0.1 }}>
        <div className="flex flex-wrap gap-2">
          {SWARM_PRESETS.map((preset) => (
            <button
              key={preset.label}
              onClick={() => executeSwarm(preset.query)}
              disabled={loading}
              className={`flex items-center gap-2 px-3 py-2 rounded-lg text-xs font-mono bg-dark-700 hover:bg-dark-600 text-gray-300 hover:text-white border border-dark-500 hover:border-${preset.color} transition-all disabled:opacity-50`}
            >
              <preset.icon className={`w-3 h-3 text-${preset.color}`} />
              {preset.label}
            </button>
          ))}
        </div>
      </motion.div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Live Swarm View */}
        <div className="lg:col-span-2 glass-panel p-5">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Network className="w-4 h-4 text-neon-blue" /> Live Swarm View
            </h3>
            <div className="flex items-center gap-2">
              {/* View Controls */}
              <button
                onClick={() => setShowHeatmap(!showHeatmap)}
                className={`p-1.5 rounded ${showHeatmap ? 'bg-neon-orange/20 text-neon-orange' : 'bg-dark-700 text-gray-400'}`}
                title="Toggle Heatmap"
              >
                <Activity className="w-3 h-3" />
              </button>
              <button
                onClick={() => setShowTaskOverlay(!showTaskOverlay)}
                className={`p-1.5 rounded ${showTaskOverlay ? 'bg-neon-green/20 text-neon-green' : 'bg-dark-700 text-gray-400'}`}
                title="Toggle Task Overlay"
              >
                <Eye className="w-3 h-3" />
              </button>
              <button
                onClick={() => setShowCommLinks(!showCommLinks)}
                className={`p-1.5 rounded ${showCommLinks ? 'bg-neon-blue/20 text-neon-blue' : 'bg-dark-700 text-gray-400'}`}
                title="Toggle Communication Links"
              >
                <Radio className="w-3 h-3" />
              </button>

              {/* Play/Pause */}
              <button
                onClick={() => setIsRunning(!isRunning)}
                className={`p-1.5 rounded ${isRunning ? 'bg-neon-green/20 text-neon-green' : 'bg-red-500/20 text-red-400'}`}
              >
                {isRunning ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
              </button>
              <button onClick={() => { initRobots(); }} className="p-1.5 rounded bg-dark-700 text-gray-400 hover:text-white">
                <RotateCcw className="w-3 h-3" />
              </button>

              {/* Formation Selector */}
              <div className="relative">
                <button
                  onClick={() => setShowFormationMenu(!showFormationMenu)}
                  className="flex items-center gap-1 px-3 py-1 rounded text-xs font-mono bg-cyber-600 text-white"
                >
                  {FORMATIONS.find(f => f.id === formation)?.icon} {formation}
                  <ChevronDown className="w-3 h-3" />
                </button>
                {showFormationMenu && (
                  <div className="absolute right-0 top-full mt-1 bg-dark-800 border border-dark-500 rounded-lg shadow-xl z-50 w-56 max-h-80 overflow-y-auto">
                    {FORMATIONS.map((f) => (
                      <button
                        key={f.id}
                        onClick={() => handleFormationChange(f.id)}
                        className={`w-full flex items-center gap-2 px-3 py-2 text-xs text-left hover:bg-dark-700 ${formation === f.id ? 'text-neon-blue' : 'text-gray-300'}`}
                      >
                        <span className="text-base">{f.icon}</span>
                        <div className="flex-1">
                          <div className="font-medium">{f.label}</div>
                          <div className="text-[10px] text-gray-500">{f.desc}</div>
                        </div>
                        {formation === f.id && <span className="text-neon-blue">●</span>}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Canvas */}
          <div className="relative">
            <canvas ref={canvasRef} className="w-full h-[400px] bg-dark-900 rounded-lg" />

            {/* Heatmap Overlay */}
            {showHeatmap && (
              <canvas
                ref={heatmapCanvasRef}
                className="absolute inset-0 w-full h-full pointer-events-none"
                style={{ mixBlendMode: 'screen' }}
              />
            )}

            {/* Formation Transition Indicator */}
            {transitionProgress < 1 && (
              <div className="absolute top-2 left-2 bg-dark-800/80 px-2 py-1 rounded text-[10px] font-mono text-neon-blue">
                Transitioning: {Math.round(transitionProgress * 100)}%
              </div>
            )}
          </div>

          {/* Time Scrubber */}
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

        {/* Right Column */}
        <div className="space-y-4">
          {/* Swarm Stats */}
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Users className="w-4 h-4 text-neon-green" /> Swarm Stats
            </h3>
            <div className="space-y-3">
              {[
                { label: 'Active Robots', value: `${stats.activeRobots}/${stats.totalRobots}`, color: 'text-neon-green', icon: '●' },
                { label: 'Formation', value: formation, color: 'text-neon-blue', icon: '◆' },
                { label: 'Avg Speed', value: `${stats.avgSpeed.toFixed(1)} m/s`, color: 'text-neon-purple', icon: '⚡' },
                { label: 'Consensus', value: `${stats.consensus.toFixed(1)}%`, color: 'text-neon-orange', icon: '◎' },
                { label: 'Messages/sec', value: stats.messagesPerSec.toString(), color: 'text-cyber-400', icon: '📡' },
                { label: 'Coverage Area', value: `${stats.coverageArea.toLocaleString()} m²`, color: 'text-neon-pink', icon: '🗺️' },
                { label: 'Avg Battery', value: `${stats.avgBattery.toFixed(1)}%`, color: stats.avgBattery < 30 ? 'text-red-400' : 'text-neon-green', icon: '🔋' },
                { label: 'Network Health', value: `${stats.networkHealth.toFixed(1)}%`, color: stats.networkHealth < 70 ? 'text-red-400' : 'text-neon-blue', icon: '📶' },
                { label: 'Uptime', value: `${stats.uptime}%`, color: 'text-neon-green', icon: '⏱️' },
                { label: 'Tasks Done', value: stats.tasksCompleted.toString(), color: 'text-neon-blue', icon: '✅' },
                { label: 'Error Rate', value: `${stats.errorRate}%`, color: 'text-red-400', icon: '⚠️' },
              ].map((s) => (
                <div key={s.label} className="flex justify-between items-center">
                  <span className="text-xs text-gray-500 flex items-center gap-1">
                    <span className="text-[10px]">{s.icon}</span> {s.label}
                  </span>
                  <span className={`text-sm font-mono font-bold ${s.color}`}>{s.value}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Bandwidth Degradation Slider */}
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Wifi className="w-4 h-4 text-neon-orange" /> Network Simulation
            </h3>
            <div className="space-y-3">
              <div className="flex justify-between items-center">
                <span className="text-xs text-gray-500">Bandwidth Degradation</span>
                <span className={`text-xs font-mono ${bandwidthDegradation > 50 ? 'text-red-400' : 'text-neon-green'}`}>
                  {bandwidthDegradation}%
                </span>
              </div>
              <input
                type="range"
                min={0}
                max={100}
                value={bandwidthDegradation}
                onChange={(e) => setBandwidthDegradation(Number(e.target.value))}
                className="w-full h-1 bg-dark-600 rounded-full appearance-none cursor-pointer"
              />
              <div className="flex justify-between text-[10px] text-gray-600">
                <span>Optimal</span>
                <span>Degraded</span>
                <span>Critical</span>
              </div>
            </div>
          </div>

          {/* Failure Injection */}
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-red-400" /> Failure Injection
            </h3>
            <div className="grid grid-cols-5 gap-1">
              {robotsRef.current.map((r) => (
                <button
                  key={r.id}
                  onClick={() => injectFailure(r.status === 'failed' ? null : r.id)}
                  className={`p-1.5 rounded text-[10px] font-mono transition-all ${
                    r.status === 'failed'
                      ? 'bg-red-500/20 text-red-400 border border-red-500'
                      : 'bg-dark-700 text-gray-400 hover:bg-dark-600'
                  }`}
                >
                  {r.id.split('-')[1]}
                </button>
              ))}
            </div>
            <button
              onClick={() => injectFailure(null)}
              className="w-full mt-2 py-1.5 rounded text-xs font-mono bg-dark-700 text-gray-400 hover:bg-dark-600 hover:text-white"
            >
              Reset All
            </button>
          </div>

          {/* Communication */}
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Zap className="w-4 h-4 text-neon-orange" /> Communication
            </h3>
            <div className="space-y-2 max-h-48 overflow-y-auto">
              {commLinks.map((link, i) => (
                <div key={i} className="flex items-center gap-2 text-[10px] font-mono">
                  <span className="text-cyber-400">{link.from}</span>
                  <span className="text-gray-600">→</span>
                  <span className="text-neon-green">{link.to}</span>
                  <span className={`ml-auto ${
                    link.status === 'optimal' ? 'text-neon-green' :
                      link.status === 'good' ? 'text-yellow-400' :
                        link.status === 'degraded' ? 'text-orange-400' : 'text-red-400'
                  }`}>
                    {link.latency.toFixed(1)}ms
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Consensus History */}
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-neon-blue" /> Consensus Trend
            </h3>
            <div className="h-16 flex items-end gap-0.5">
              {consensusHistory.slice(-50).map((v, i) => (
                <div
                  key={i}
                  className="flex-1 bg-neon-blue/30 rounded-t"
                  style={{ height: `${(v / 100) * 100}%` }}
                />
              ))}
            </div>
          </div>

          {/* Command Input */}
          <div className="glass-panel p-4">
            <div className="flex gap-2">
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && executeSwarm()}
                placeholder="Swarm command..."
                className="flex-1 bg-dark-700 border border-dark-500 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:border-cyber-500 focus:outline-none"
              />
              <button
                onClick={() => executeSwarm()}
                disabled={loading}
                className="px-4 py-2 bg-cyber-600 hover:bg-cyber-500 rounded-lg text-sm text-white disabled:opacity-50"
              >
                <GitBranch className="w-4 h-4" />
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
              <h3 className="text-sm font-semibold text-white">Swarm Result</h3>
              <div className="flex items-center gap-2">
                <StatusBadge status={result.status} size="sm" />
                <button onClick={() => setResult(null)} className="text-gray-500 hover:text-white">
                  <X className="w-4 h-4" />
                </button>
              </div>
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

import { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Activity, AlertTriangle, TrendingDown, TrendingUp, Zap, Play, Pause,
  RotateCcw, ArrowRight, ChevronDown, Eye, EyeOff, Target, Radio
} from 'lucide-react';
import { API } from '../api/client';
import StatusBadge from '../components/StatusBadge';

interface JointTorque {
  joint: string;
  current: number;
  max: number;
  temperature: number;
}

interface FootContact {
  leg: string;
  phase: 'stance' | 'swing' | 'flight';
  force: number;
  x: number;
  y: number;
}

interface GaitData {
  type: 'walk' | 'trot' | 'run' | 'gallop';
  frequency: number;
  stability: number;
  asymmetry: number;
  powerConsumption: number;
}

interface TailState {
  angle: number;
  angularVelocity: number;
  balanceCorrection: number;
}

const GAIT_COLORS: Record<string, string> = {
  walk: '#00ff88',
  trot: '#00d4ff',
  run: '#ff8800',
  gallop: '#ff006e',
};

const LEG_NAMES = ['Front-Left', 'Front-Right', 'Back-Left', 'Back-Right'];

export default function QuadrupedLocomotion() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const torqueCanvasRef = useRef<HTMLCanvasElement>(null);
  const [gait, setGait] = useState<GaitData>({
    type: 'walk',
    frequency: 1.2,
    stability: 94.5,
    asymmetry: 2.3,
    powerConsumption: 45.2,
  });
  const [jointTorques, setJointTorques] = useState<JointTorque[]>([
    { joint: 'Shoulder-L', current: 25, max: 50, temperature: 32 },
    { joint: 'Shoulder-R', current: 23, max: 50, temperature: 31 },
    { joint: 'Elbow-L', current: 18, max: 40, temperature: 28 },
    { joint: 'Elbow-R', current: 19, max: 40, temperature: 29 },
    { joint: 'Hip-L', current: 30, max: 60, temperature: 35 },
    { joint: 'Hip-R', current: 28, max: 60, temperature: 34 },
    { joint: 'Knee-L', current: 22, max: 45, temperature: 30 },
    { joint: 'Knee-R', current: 24, max: 45, temperature: 31 },
  ]);
  const [footContacts, setFootContacts] = useState<FootContact[]>([
    { leg: 'FL', phase: 'stance', force: 45, x: 150, y: 250 },
    { leg: 'FR', phase: 'swing', force: 0, x: 250, y: 250 },
    { leg: 'BL', phase: 'swing', force: 0, x: 150, y: 350 },
    { leg: 'BR', phase: 'stance', force: 42, x: 250, y: 350 },
  ]);
  const [tailState, setTailState] = useState<TailState>({
    angle: 0,
    angularVelocity: 0,
    balanceCorrection: 0,
  });
  const [centerOfMass, setCenterOfMass] = useState({ x: 200, y: 300, velocityX: 0, velocityY: 0 });
  const [isRunning, setIsRunning] = useState(true);
  const [showTorqueChart, setShowTorqueChart] = useState(true);
  const [showGaitCycle, setShowGaitCycle] = useState(true);
  const [stumbleDetected, setStumbleDetected] = useState(false);
  const [query, setQuery] = useState('');
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const animRef = useRef<number>(0);
  const torqueAnimRef = useRef<number>(0);
  const timeRef = useRef(0);
  const gaitPhaseRef = useRef(0);

  useEffect(() => {
    return () => {
      cancelAnimationFrame(animRef.current);
      cancelAnimationFrame(torqueAnimRef.current);
    };
  }, []);

  useEffect(() => {
    const interval = setInterval(() => {
      if (!isRunning) return;

      timeRef.current += 0.05;
      gaitPhaseRef.current += gait.type === 'walk' ? 0.05 : gait.type === 'trot' ? 0.1 : gait.type === 'run' ? 0.15 : 0.2;

      // Update foot contacts based on gait
      const phase = gaitPhaseRef.current;
      const newFootContacts = footContacts.map((foot, i) => {
        const offset = i * Math.PI / 2;
        const stancePhase = (phase + offset) % (Math.PI * 2);
        const isStance = stancePhase < Math.PI;

        return {
          ...foot,
          phase: isStance ? 'stance' : 'swing',
          force: isStance ? 40 + Math.sin(stancePhase) * 10 : 0,
          x: foot.x + (isStance ? 0 : Math.sin(phase + i) * 2),
          y: foot.y + (isStance ? 0 : Math.cos(phase + i) * 2),
        };
      });
      setFootContacts(newFootContacts);

      // Update joint torques with some noise
      setJointTorques(prev => prev.map(joint => ({
        ...joint,
        current: Math.max(5, Math.min(joint.max, joint.current + (Math.random() - 0.5) * 5)),
        temperature: joint.temperature + (Math.random() - 0.5) * 0.5,
      })));

      // Update center of mass (wobble)
      setCenterOfMass(prev => ({
        x: 200 + Math.sin(timeRef.current * gait.frequency) * 5 * (1 - gait.stability / 100),
        y: 300 + Math.cos(timeRef.current * gait.frequency * 0.7) * 3 * (1 - gait.stability / 100),
        velocityX: Math.cos(timeRef.current * gait.frequency) * gait.frequency * 5,
        velocityY: -Math.sin(timeRef.current * gait.frequency * 0.7) * gait.frequency * 3,
      }));

      // Update tail state
      setTailState({
        angle: Math.sin(timeRef.current * 2) * 15 * (1 - gait.stability / 100),
        angularVelocity: Math.cos(timeRef.current * 2) * 30,
        balanceCorrection: Math.sin(timeRef.current * 2) * 10,
      });

      // Detect stumble
      const maxTorque = Math.max(...jointTorques.map(j => j.current / j.max));
      if (maxTorque > 0.9 || gait.asymmetry > 10) {
        setStumbleDetected(true);
        setTimeout(() => setStumbleDetected(false), 2000);
      }

      // Update gait metrics
      setGait(prev => ({
        ...prev,
        stability: Math.max(60, Math.min(100, prev.stability + (Math.random() - 0.5) * 2)),
        asymmetry: Math.max(0, Math.min(20, prev.asymmetry + (Math.random() - 0.5) * 1)),
        powerConsumption: 30 + Math.random() * 40,
      }));
    }, 50);
    return () => clearInterval(interval);
  }, [gait, footContacts, jointTorques, isRunning]);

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
      ctx.clearRect(0, 0, w, h);

      // Grid
      ctx.strokeStyle = 'rgba(41, 139, 255, 0.08)';
      ctx.lineWidth = 0.5;
      for (let x = 0; x < w; x += 30) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke(); }
      for (let y = 0; y < h; y += 30) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke(); }

      const cx = w / 2;
      const cy = h / 2;

      // Draw body
      ctx.beginPath();
      ctx.ellipse(cx, cy, 60, 25, 0, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(0, 212, 255, 0.2)';
      ctx.fill();
      ctx.strokeStyle = '#00d4ff';
      ctx.lineWidth = 2;
      ctx.stroke();

      // Draw legs with foot contacts
      footContacts.forEach((foot, i) => {
        const shoulderX = cx + (i % 2 === 0 ? -40 : 40);
        const shoulderY = cy + (i < 2 ? -15 : 15);
        const kneeX = (shoulderX + foot.x) / 2 + Math.sin(timeRef.current + i) * 10;
        const kneeY = (shoulderY + foot.y) / 2;
        const color = foot.phase === 'stance' ? '#00ff88' : '#ff8800';

        // Upper leg
        ctx.beginPath();
        ctx.moveTo(shoulderX, shoulderY);
        ctx.quadraticCurveTo(kneeX, kneeY, foot.x, foot.y);
        ctx.strokeStyle = color;
        ctx.lineWidth = 3;
        ctx.stroke();

        // Foot
        ctx.beginPath();
        ctx.arc(foot.x, foot.y, 4, 0, Math.PI * 2);
        ctx.fillStyle = color;
        ctx.fill();

        // Force indicator
        if (foot.phase === 'stance') {
          ctx.beginPath();
          ctx.moveTo(foot.x, foot.y);
          ctx.lineTo(foot.x, foot.y + foot.force * 0.5);
          ctx.strokeStyle = 'rgba(0, 255, 136, 0.3)';
          ctx.lineWidth = 2;
          ctx.stroke();
        }
      });

      // Draw tail
      const tailBaseX = cx + 60;
      const tailBaseY = cy;
      const tailTipX = tailBaseX + 30;
      const tailTipY = tailBaseY + tailState.angle;
      ctx.beginPath();
      ctx.moveTo(tailBaseX, tailBaseY);
      ctx.quadraticCurveTo(tailBaseX + 15, tailBaseY + tailState.angle / 2, tailTipX, tailTipY);
      ctx.strokeStyle = '#a855f7';
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.beginPath();
      ctx.arc(tailTipX, tailTipY, 3, 0, Math.PI * 2);
      ctx.fillStyle = '#a855f7';
      ctx.fill();

      // Draw center of mass
      ctx.beginPath();
      ctx.arc(centerOfMass.x, centerOfMass.y, 5, 0, Math.PI * 2);
      ctx.fillStyle = '#ff006e';
      ctx.fill();
      ctx.beginPath();
      ctx.arc(centerOfMass.x, centerOfMass.y, 10, 0, Math.PI * 2);
      ctx.strokeStyle = 'rgba(255, 0, 110, 0.5)';
      ctx.lineWidth = 1;
      ctx.stroke();

      // Draw head
      ctx.beginPath();
      ctx.ellipse(cx, cy - 35, 15, 10, 0, 0, Math.PI * 2);
      ctx.fillStyle = 'rgba(0, 212, 255, 0.3)';
      ctx.fill();
      ctx.strokeStyle = '#00d4ff';
      ctx.lineWidth = 1;
      ctx.stroke();

      // Labels
      ctx.fillStyle = '#6b7280';
      ctx.font = '10px JetBrains Mono';
      ctx.fillText(`Gait: ${gait.type.toUpperCase()}`, 10, 20);
      ctx.fillText(`Stability: ${gait.stability.toFixed(1)}%`, 10, 35);
      ctx.fillText(`Asymmetry: ${gait.asymmetry.toFixed(1)}%`, 10, 50);
      ctx.fillText(`Tail Angle: ${tailState.angle.toFixed(1)}°`, 10, 65);

      if (stumbleDetected) {
        ctx.fillStyle = '#ff0000';
        ctx.font = 'bold 14px JetBrains Mono';
        ctx.fillText('⚠ STUMBLE DETECTED', w / 2 - 80, 30);
      }

      animRef.current = requestAnimationFrame(animate);
    };

    animate();
    return () => cancelAnimationFrame(animRef.current);
  }, [footContacts, centerOfMass, tailState, gait, stumbleDetected]);

  useEffect(() => {
    if (!showTorqueChart || !torqueCanvasRef.current) return;

    const canvas = torqueCanvasRef.current;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    canvas.width = canvas.offsetWidth * 2;
    canvas.height = canvas.offsetHeight * 2;
    ctx.scale(2, 2);
    const w = canvas.offsetWidth;
    const h = canvas.offsetHeight;

    const animateTorque = () => {
      ctx.clearRect(0, 0, w, h);

      // Draw torque bars
      const barWidth = w / jointTorques.length - 8;
      jointTorques.forEach((joint, i) => {
        const x = i * (barWidth + 8) + 4;
        const ratio = joint.current / joint.max;
        const barHeight = ratio * (h - 40);

        // Background
        ctx.fillStyle = 'rgba(41, 139, 255, 0.1)';
        ctx.fillRect(x, 20, barWidth, h - 40);

        // Torque bar
        const gradient = ctx.createLinearGradient(0, h - 20, 0, h - 20 - barHeight);
        gradient.addColorStop(0, ratio > 0.8 ? '#ff0000' : ratio > 0.6 ? '#ff8800' : '#00ff88');
        gradient.addColorStop(1, ratio > 0.8 ? '#ff4444' : ratio > 0.6 ? '#ffaa44' : '#44ffaa');
        ctx.fillStyle = gradient;
        ctx.fillRect(x, h - 20 - barHeight, barWidth, barHeight);

        // Label
        ctx.fillStyle = '#6b7280';
        ctx.font = '7px JetBrains Mono';
        ctx.save();
        ctx.translate(x + barWidth / 2, h - 5);
        ctx.rotate(-Math.PI / 4);
        ctx.fillText(joint.joint.split('-')[0], -10, 0);
        ctx.restore();
      });

      torqueAnimRef.current = requestAnimationFrame(animateTorque);
    };

    torqueAnimRef.current = requestAnimationFrame(animateTorque);
    return () => cancelAnimationFrame(torqueAnimRef.current);
  }, [showTorqueChart, jointTorques]);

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
        <h1 className="text-2xl font-bold text-white">Quadruped Locomotion</h1>
        <p className="text-sm text-gray-500 mt-1">Gait analysis, torque visualization, and balance control</p>
      </motion.div>

      {/* Stumble Alert */}
      <AnimatePresence>
        {stumbleDetected && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="bg-red-500/20 border border-red-500/50 rounded-lg p-3 flex items-center gap-3"
          >
            <AlertTriangle className="w-5 h-5 text-red-400" />
            <div className="flex-1">
              <p className="text-sm font-semibold text-red-400">Stumble Detected</p>
              <p className="text-xs text-gray-400">
                High joint torque asymmetry detected. Initiating recovery step.
              </p>
            </div>
            <StatusBadge status="error" size="sm" />
          </motion.div>
        )}
      </AnimatePresence>

      {/* Gait Presets */}
      <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1 }} transition={{ delay: 0.1 }}>
        <div className="flex flex-wrap gap-2">
          {(['walk', 'trot', 'run', 'gallop'] as const).map((g) => (
            <button
              key={g}
              onClick={() => setGait(prev => ({ ...prev, type: g }))}
              className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-mono transition-all ${
                gait.type === g
                  ? 'bg-cyber-600 text-white border border-cyber-500'
                  : 'bg-dark-700 text-gray-400 hover:text-white border border-dark-500 hover:border-dark-400'
              }`}
            >
              <span style={{ color: GAIT_COLORS[g] }}>●</span>
              {g.charAt(0).toUpperCase() + g.slice(1)}
            </button>
          ))}
        </div>
      </motion.div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Main Visualization */}
        <div className="lg:col-span-2 space-y-4">
          <div className="glass-panel p-5">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                <Activity className="w-4 h-4 text-neon-blue" /> Quadruped Simulation
              </h3>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setIsRunning(!isRunning)}
                  className={`p-1.5 rounded ${isRunning ? 'bg-neon-green/20 text-neon-green' : 'bg-red-500/20 text-red-400'}`}
                >
                  {isRunning ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
                </button>
                <button
                  onClick={() => setShowGaitCycle(!showGaitCycle)}
                  className={`p-1.5 rounded ${showGaitCycle ? 'bg-neon-purple/20 text-neon-purple' : 'bg-dark-700 text-gray-400'}`}
                  title="Toggle Gait Cycle"
                >
                  <Radio className="w-3 h-3" />
                </button>
              </div>
            </div>
            <canvas ref={canvasRef} className="w-full h-[400px] bg-dark-900 rounded-lg" />
          </div>

          {/* Gait Cycle Visualization */}
          {showGaitCycle && (
            <div className="glass-panel p-5">
              <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
                <Target className="w-4 h-4 text-neon-purple" /> Gait Cycle
              </h3>
              <div className="grid grid-cols-4 gap-2">
                {footContacts.map((foot, i) => (
                  <div key={i} className="text-center">
                    <div className={`w-12 h-12 mx-auto rounded-lg flex items-center justify-center text-xs font-mono ${
                      foot.phase === 'stance' ? 'bg-neon-green/20 text-neon-green' :
                        foot.phase === 'swing' ? 'bg-neon-orange/20 text-neon-orange' :
                          'bg-gray-500/20 text-gray-400'
                    }`}>
                      {foot.force.toFixed(0)}N
                    </div>
                    <p className="text-[10px] text-gray-500 mt-1">{foot.leg}</p>
                    <p className="text-[10px] text-gray-600">{foot.phase}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right Column */}
        <div className="space-y-4">
          {/* Gait Stats */}
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Activity className="w-4 h-4 text-neon-green" /> Gait Analysis
            </h3>
            <div className="space-y-3">
              {[
                { label: 'Current Gait', value: gait.type.toUpperCase(), color: GAIT_COLORS[gait.type] },
                { label: 'Frequency', value: `${gait.frequency.toFixed(1)} Hz`, color: 'text-neon-blue' },
                { label: 'Stability', value: `${gait.stability.toFixed(1)}%`, color: gait.stability < 80 ? 'text-red-400' : 'text-neon-green' },
                { label: 'Asymmetry', value: `${gait.asymmetry.toFixed(1)}%`, color: gait.asymmetry > 10 ? 'text-red-400' : 'text-neon-green' },
                { label: 'Power', value: `${gait.powerConsumption.toFixed(1)}W`, color: 'text-neon-orange' },
              ].map((s) => (
                <div key={s.label} className="flex justify-between items-center">
                  <span className="text-xs text-gray-500">{s.label}</span>
                  <span className="text-sm font-mono font-bold" style={{ color: s.color }}>{s.value}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Tail Balance */}
          <div className="glass-panel p-5">
            <h3 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
              <Target className="w-4 h-4 text-neon-purple" /> Tail Balance Control
            </h3>
            <div className="space-y-3">
              {[
                { label: 'Tail Angle', value: `${tailState.angle.toFixed(1)}°`, color: 'text-neon-purple' },
                { label: 'Angular Velocity', value: `${tailState.angularVelocity.toFixed(1)}°/s`, color: 'text-neon-blue' },
                { label: 'Balance Correction', value: `${tailState.balanceCorrection.toFixed(1)}°`, color: 'text-neon-green' },
              ].map((s) => (
                <div key={s.label} className="flex justify-between items-center">
                  <span className="text-xs text-gray-500">{s.label}</span>
                  <span className={`text-sm font-mono font-bold ${s.color}`}>{s.value}</span>
                </div>
              ))}
            </div>
            <div className="mt-3 h-16 relative">
              <div className="absolute inset-0 flex items-center">
                <div className="w-full h-px bg-dark-600" />
              </div>
              <div
                className="absolute w-3 h-3 rounded-full bg-neon-purple"
                style={{
                  left: `calc(50% + ${tailState.angle}% - 6px)`,
                  top: '50%',
                  transform: 'translateY(-50%)',
                }}
              />
            </div>
          </div>

          {/* Joint Torques */}
          <div className="glass-panel p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                <Zap className="w-4 h-4 text-neon-orange" /> Joint Torques
              </h3>
              <button
                onClick={() => setShowTorqueChart(!showTorqueChart)}
                className="text-gray-400 hover:text-white"
              >
                {showTorqueChart ? <EyeOff className="w-3 h-3" /> : <Eye className="w-3 h-3" />}
              </button>
            </div>
            {showTorqueChart && (
              <canvas ref={torqueCanvasRef} className="w-full h-24 bg-dark-900 rounded" />
            )}
            <div className="mt-3 space-y-2 max-h-32 overflow-y-auto">
              {jointTorques.map((joint, i) => (
                <div key={i} className="flex items-center gap-2 text-[10px]">
                  <span className="text-gray-500 w-16">{joint.joint}</span>
                  <div className="flex-1 h-1 bg-dark-600 rounded-full">
                    <div
                      className="h-full rounded-full"
                      style={{
                        width: `${(joint.current / joint.max) * 100}%`,
                        backgroundColor: joint.current / joint.max > 0.8 ? '#ff0000' :
                          joint.current / joint.max > 0.6 ? '#ff8800' : '#00ff88',
                      }}
                    />
                  </div>
                  <span className="text-white w-8 text-right">{joint.current.toFixed(0)}</span>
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
                placeholder="Locomotion command..."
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

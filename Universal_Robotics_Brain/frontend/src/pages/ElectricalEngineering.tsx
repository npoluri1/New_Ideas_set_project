import React, { useState, useEffect, useRef, useCallback, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip as ReTip,
  ResponsiveContainer, BarChart, Bar, LineChart, Line, PieChart, Pie, Cell,
  RadarChart, Radar, PolarGrid, PolarAngleAxis,
} from 'recharts';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Box, Sphere, Cylinder, Torus, Text as DreiText, Environment } from '@react-three/drei';
import {
  Zap, Play, Pause, Activity, Battery, Thermometer, Radio, Cable,
  Gauge, AlertTriangle, Settings, TrendingUp, Power, Cpu, Shield,
  Sun, Wind, Factory, Droplets, Flame, Eye, MessageSquare, Calculator,
  Layers, Target, ChevronRight, Minus, Plus, RefreshCw, Download,
  Check, X, Info, BarChart3, Wifi, Server, Database, Monitor,
  Lightbulb, Wrench, FileText, Search, Terminal, Code, Hash,
  CircleDot, ArrowUp, ArrowDown, RotateCw, ZapOff, Maximize,
  Home, Bell, Filter, ToggleLeft, ToggleRight, Grid as GridIcon,
  List, Compass, Crosshair, MapPin, Users, Lock, Moon, DollarSign,
  Percent, Upload, Navigation, Move, CornerDownLeft, Volume2,
  SortAsc, ToggleRight as ToggleOn, Lightbulb as Bulb,
} from 'lucide-react';

// ─── Types ──────────────────────────────────────────────────
interface PhaseData { t: number; vA: number; vB: number; vC: number; iA: number; iB: number; iC: number }
interface WaveformData { t: number; v1: number; v2: number; v3: number; i1: number; i2: number; i3: number }
interface HarmonicData { h: number; mag: number; limit: number; phase: number }
interface TimeSeriesPoint { time: string; value: number }
interface AlarmEntry { id: number; time: string; msg: string; sev: 'critical' | 'warning' | 'info'; ack: boolean }
interface ChatMsg { role: 'user' | 'agent'; text: string; time: string }
interface RelayCurve { name: string; color: string; data: { t: number; i: number }[] }
interface SLDComponent { id: string; type: string; x: number; y: number; label: string; status: string; power?: number }

type TabId = 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13;

const TAB_NAMES = [
  '3D Power Grid', 'Single-Line Diagram', '3-Phase Motor', 'Power Waveforms',
  'Transformer Analysis', 'Protection Systems', 'Motor Drives', 'Power Quality',
  'Renewable Energy', 'PLC Programming', 'SCADA Dashboard', 'AI Agent',
  'Cable Sizing', 'Substation Design',
];

const TAB_ICONS = [
  Zap, Activity, RotateCw, Radio, Thermometer, Shield, Gauge, BarChart3,
  Sun, Code, Monitor, MessageSquare, Cable, Layers,
];

// ─── Constants & Mock Data ──────────────────────────────────
const COLORS = { neon: '#00ff88', blue: '#00bbff', orange: '#ff8800', purple: '#a855f7', red: '#ff006e', cyan: '#00d4ff' };

const genHarmonicData = (): HarmonicData[] => Array.from({ length: 25 }, (_, i) => ({
  h: i + 1, mag: i === 0 ? 100 : Math.max(0, 30 - i * 2.5 + Math.random() * 5),
  limit: i < 5 ? 8 : i < 11 ? 5 : 3, phase: Math.random() * 360,
}));

const genRelayCurves = (): RelayCurve[] => [
  { name: 'Overcurrent (50/51)', color: '#ff8800', data: Array.from({ length: 40 }, (_, i) => ({ t: 0.1 + i * 0.25, i: 2 + 18 / Math.pow(0.1 + i * 0.25, 0.02) })) },
  { name: 'Differential (87)', color: '#00ff88', data: Array.from({ length: 40 }, (_, i) => ({ t: 0.1 + i * 0.25, i: 5 + 15 / Math.pow(0.1 + i * 0.25, 0.05) })) },
  { name: 'Distance (21)', color: '#00bbff', data: Array.from({ length: 40 }, (_, i) => ({ t: 0.1 + i * 0.25, i: 3 + 12 / Math.pow(0.1 + i * 0.25, 0.03) })) },
  { name: 'Earth Fault (50N)', color: '#a855f7', data: Array.from({ length: 40 }, (_, i) => ({ t: 0.1 + i * 0.25, i: 1.5 + 10 / Math.pow(0.1 + i * 0.25, 0.04) })) },
];

const genSLDComponents = (): SLDComponent[] => [
  { id: 'GEN-01', type: 'generator', x: 60, y: 200, label: 'G1', status: 'online', power: 25 },
  { id: 'XF-01', type: 'transformer', x: 170, y: 200, label: 'T1', status: 'online', power: 24 },
  { id: 'BUS-HV', type: 'bus', x: 310, y: 200, label: 'HV BUS', status: 'online' },
  { id: 'BRK-1', type: 'breaker', x: 310, y: 120, label: 'CB1', status: 'closed' },
  { id: 'BRK-2', type: 'breaker', x: 310, y: 280, label: 'CB2', status: 'closed' },
  { id: 'XF-02', type: 'transformer', x: 420, y: 120, label: 'T2', status: 'online' },
  { id: 'XF-03', type: 'transformer', x: 420, y: 280, label: 'T3', status: 'warning' },
  { id: 'MTR-01', type: 'motor', x: 540, y: 120, label: 'M1', status: 'online', power: 8 },
  { id: 'MTR-02', type: 'motor', x: 540, y: 280, label: 'M2', status: 'online', power: 6 },
  { id: 'CAP-01', type: 'capacitor', x: 310, y: 360, label: 'CBnk', status: 'online' },
  { id: 'BUS-LV', type: 'bus', x: 480, y: 200, label: 'LV BUS', status: 'online' },
  { id: 'REL-01', type: 'relay', x: 365, y: 120, label: 'R1', status: 'armed' },
  { id: 'REL-02', type: 'relay', x: 365, y: 280, label: 'R2', status: 'armed' },
];

const initialAlarms: AlarmEntry[] = [
  { id: 1, time: '14:32:01', msg: 'Transformer T3 oil temperature high (78°C)', sev: 'warning', ack: false },
  { id: 2, time: '14:28:45', msg: 'Bus HV voltage dip detected -4.2%', sev: 'info', ack: true },
  { id: 3, time: '14:15:22', msg: 'Motor M2 bearing vibration above threshold', sev: 'warning', ack: false },
  { id: 4, time: '13:58:10', msg: 'Protection relay R1 self-test passed', sev: 'info', ack: true },
  { id: 5, time: '13:42:00', msg: 'Harmonic distortion THD exceeded IEEE 519 limit', sev: 'critical', ack: false },
  { id: 6, time: '13:30:15', msg: 'Capacitor bank CBnk switching event logged', sev: 'info', ack: true },
  { id: 7, time: '12:55:00', msg: 'Solar inverter grid frequency deviation', sev: 'warning', ack: false },
  { id: 8, time: '12:20:33', msg: 'Battery SOC below 20% threshold', sev: 'critical', ack: false },
];

const aiResponses = [
  'Predicting bearing failure on Motor M2 within 72 hours based on vibration trend analysis. Recommend scheduled maintenance window.',
  'Optimal power factor correction: engaging 3 additional capacitor steps could reduce reactive power by 2.1 MVAr, saving $1,200/month.',
  'Harmonic resonance detected between transformer T3 and capacitor bank. Recommend detuning reactor installation at 7th harmonic.',
  'Energy optimization: shifting 4MW load to off-peak hours (2200-0600) could reduce demand charges by 18%.',
  'Equipment health scores: GEN-01: 94%, XF-01: 91%, XF-02: 88%, XF-03: 72% (attention), MTR-01: 96%, MTR-02: 81%.',
  'Grid stability analysis: system can sustain loss of largest unit (GEN-01) with current spinning reserve margin of 12.5%.',
  'Insulation resistance trending on T3 shows declining pattern (-8% over 6 months). Schedule hipot testing.',
  'VFD on M1 showing increased DC bus ripple. Capacitor aging detected - replace within 3 months.',
];

// ─── 3D Sub-Components (Three.js) ─────────────────────────
function Tower3D({ position }: { position: [number, number, number] }) {
  return (
    <group position={position}>
      <Box args={[0.08, 3, 0.08]} position={[0, 1.5, 0]}>
        <meshStandardMaterial color="#555" metalness={0.8} roughness={0.3} />
      </Box>
      <Box args={[0.06, 2.2, 0.06]} position={[-0.4, 1.8, 0]} rotation={[0, 0, 0.15]}>
        <meshStandardMaterial color="#555" metalness={0.8} roughness={0.3} />
      </Box>
      <Box args={[0.06, 2.2, 0.06]} position={[0.4, 1.8, 0]} rotation={[0, 0, -0.15]}>
        <meshStandardMaterial color="#555" metalness={0.8} roughness={0.3} />
      </Box>
      <Box args={[2.4, 0.06, 0.06]} position={[0, 2.8, 0]}>
        <meshStandardMaterial color="#777" metalness={0.6} roughness={0.4} />
      </Box>
      <Box args={[1.6, 0.06, 0.06]} position={[0, 2.3, 0]}>
        <meshStandardMaterial color="#777" metalness={0.6} roughness={0.4} />
      </Box>
      {[-1, 1].map(s => (
        <Cylinder key={s} args={[0.03, 0.03, 0.4]} position={[s * 1, 2.6, 0]}>
          <meshStandardMaterial color="#00ff88" emissive="#00ff88" emissiveIntensity={0.6} />
        </Cylinder>
      ))}
    </group>
  );
}

function Transformer3D({ position }: { position: [number, number, number] }) {
  const ref = useRef<any>(null);
  useFrame(({ clock }) => {
    if (ref.current) ref.current.rotation.y = clock.getElapsedTime() * 0.3;
  });
  return (
    <group position={position} ref={ref}>
      <Box args={[0.8, 1, 0.8]}>
        <meshStandardMaterial color="#2a3a5c" metalness={0.5} roughness={0.6} />
      </Box>
      <Cylinder args={[0.15, 0.15, 0.4]} position={[0, 0.7, 0]}>
        <meshStandardMaterial color="#444" metalness={0.7} />
      </Cylinder>
      <Torus args={[0.3, 0.02, 8, 16]} position={[0, 0.4, 0.41]} rotation={[Math.PI / 2, 0, 0]}>
        <meshStandardMaterial color="#00bbff" emissive="#00bbff" emissiveIntensity={0.4} />
      </Torus>
      <Torus args={[0.3, 0.02, 8, 16]} position={[0, 0.4, -0.41]} rotation={[Math.PI / 2, 0, 0]}>
        <meshStandardMaterial color="#ff8800" emissive="#ff8800" emissiveIntensity={0.4} />
      </Torus>
    </group>
  );
}

function TurbineGenerator({ position, speed }: { position: [number, number, number]; speed: number }) {
  const ref = useRef<any>(null);
  useFrame(({ clock }) => {
    if (ref.current) ref.current.rotation.z = clock.getElapsedTime() * speed;
  });
  return (
    <group position={position}>
      <Cylinder args={[0.6, 0.6, 1.2, 16]} rotation={[0, 0, Math.PI / 2]}>
        <meshStandardMaterial color="#1a3a5c" metalness={0.7} roughness={0.3} />
      </Cylinder>
      <group ref={ref}>
        {[0, 1, 2, 3, 4, 5].map(i => (
          <Box key={i} args={[0.05, 0.5, 0.15]} position={[0, Math.cos(i * Math.PI / 3) * 0.35, Math.sin(i * Math.PI / 3) * 0.35]}
            rotation={[0, 0, i * Math.PI / 3]}>
            <meshStandardMaterial color="#00ff88" emissive="#00ff88" emissiveIntensity={0.3} />
          </Box>
        ))}
      </group>
      <Sphere args={[0.12, 12, 12]} position={[0.7, 0, 0]}>
        <meshStandardMaterial color="#ff8800" emissive="#ff8800" emissiveIntensity={1} />
      </Sphere>
    </group>
  );
}

function CurrentParticles({ count, startX, endX, y, z }: { count: number; startX: number; endX: number; y: number; z: number }) {
  const refs = useRef<any[]>([]);
  const speeds = useRef(Array.from({ length: count }, () => 0.02 + Math.random() * 0.04));
  const offsets = useRef(Array.from({ length: count }, (_, i) => i * ((endX - startX) / count)));

  useFrame(() => {
    refs.current.forEach((mesh, i) => {
      if (!mesh) return;
      mesh.position.x += speeds.current[i];
      mesh.material.emissiveIntensity = 1 + Math.sin(Date.now() * 0.01 + i) * 0.5;
      if (mesh.position.x > endX) mesh.position.x = startX;
    });
  });

  return (
    <group>
      {Array.from({ length: count }, (_, i) => (
        <mesh key={i} ref={(el) => { refs.current[i] = el; }}
          position={[startX + offsets.current[i], y, z]}>
          <sphereGeometry args={[0.04, 6, 6]} />
          <meshStandardMaterial color="#00ff88" emissive="#00ff88" emissiveIntensity={2} transparent opacity={0.9} />
        </mesh>
      ))}
    </group>
  );
}

function PowerGridScene({ isRunning, gridVoltage }: { isRunning: boolean; gridVoltage: number }) {
  const speed = isRunning ? gridVoltage / 200 : 0;
  return (
    <>
      <ambientLight intensity={0.25} />
      <pointLight position={[10, 10, 5]} intensity={0.8} color="#ffffff" />
      <pointLight position={[-5, 5, -5]} intensity={0.4} color="#00bbff" />
      <spotLight position={[0, 8, 0]} intensity={0.5} color="#ff8800" angle={0.6} />

      <group position={[-4, 0, 0]}>
        <Tower3D position={[0, 0, 0]} />
        <Tower3D position={[3, 0, 0]} />
        <Tower3D position={[6, 0, 0]} />
      </group>

      <group position={[6, 0, 2]}>
        <Tower3D position={[0, 0, 0]} />
        <Tower3D position={[3, 0, 0]} />
      </group>

      <Transformer3D position={[-1, 0.5, -2]} />
      <Transformer3D position={[5, 0.5, -2]} />

      <TurbineGenerator position={[0, 1, -3]} speed={speed} />

      {isRunning && (
        <>
          <CurrentParticles count={15} startX={-4} endX={5} y={2.8} z={0} />
          <CurrentParticles count={10} startX={2} endX={9} y={2.8} z={2} />
          <CurrentParticles count={8} startX={-4} endX={5} y={2.3} z={0} />
        </>
      )}

      <group position={[8, 0, -1]}>
        <Box args={[1.5, 1.2, 1]}>
          <meshStandardMaterial color="#1a2a3c" metalness={0.4} roughness={0.7} />
        </Box>
        <Box args={[0.4, 0.5, 0.4]} position={[0.3, 0.85, 0]}>
          <meshStandardMaterial color="#333" metalness={0.6} />
        </Box>
      </group>

      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[2, -0.01, 0]}>
        <planeGeometry args={[20, 20]} />
        <meshStandardMaterial color="#0a0f1a" />
      </mesh>

      <OrbitControls enableDamping dampingFactor={0.1} minDistance={3} maxDistance={25}
        autoRotate={false} enablePan maxPolarAngle={Math.PI / 2.1} />
      <fog attach="fog" args={['#0a0f1a', 15, 30]} />
    </>
  );
}

// ─── MAIN COMPONENT ─────────────────────────────────────────
export default function ElectricalEngineering() {
  const [activeTab, setActiveTab] = useState<TabId>(0);
  const [isRunning, setIsRunning] = useState(true);
  const [sidebarOpen, setSidebarOpen] = useState(true);

  // Grid parameters
  const [gridVoltage, setGridVoltage] = useState(415);
  const [loadMW, setLoadMW] = useState(12.5);
  const [powerFactor, setPowerFactor] = useState(0.92);
  const [frequency, setFrequency] = useState(50);

  // Motor parameters
  const [motorRPM, setMotorRPM] = useState(1440);
  const [motorLoadPct, setMotorLoadPct] = useState(75);
  const [vfdFreq, setVfdFreq] = useState(50);

  // Transformer
  const [xfmrTemp, setXfmrTemp] = useState(65);
  const [xfmrLoadPct, setXfmrLoadPct] = useState(80);

  // Protection
  const [relayPickup, setRelayPickup] = useState(1.2);
  const [faultCurrent, setFaultCurrent] = useState(8500);

  // Drive
  const [driveSpeed, setDriveSpeed] = useState(1200);
  const [brakeMode, setBrakeMode] = useState<string>('regenerative');

  // Renewable
  const [solarIrr, setSolarIrr] = useState(850);
  const [windSpeed, setWindSpeed] = useState(12);
  const [batterySOC, setBatterySOC] = useState(75);

  // Cable
  const [cableLen, setCableLen] = useState(100);
  const [cableCurrent, setCableCurrent] = useState(150);
  const [cableSize, setCableSize] = useState('185');

  // SCADA
  const [tankLevel, setTankLevel] = useState(65);
  const [pumpSpeed, setPumpSpeed] = useState(1450);
  const [setpointPressure, setSetpointPressure] = useState(4.5);

  // AI Agent
  const [chatHistory, setChatHistory] = useState<ChatMsg[]>([
    { role: 'agent', text: 'Electrical AI Agent initialized. Monitoring all systems. What would you like to analyze?', time: '14:00:00' },
  ]);
  const [chatInput, setChatInput] = useState('');
  const [agentIdx, setAgentIdx] = useState(0);

  // Alarms
  const [alarms, setAlarms] = useState<AlarmEntry[]>(initialAlarms);

  // Data arrays
  const [phaseData, setPhaseData] = useState<PhaseData[]>([]);
  const [waveformData, setWaveformData] = useState<WaveformData[]>([]);
  const [harmonicData, setHarmonicData] = useState<HarmonicData[]>(genHarmonicData());
  const [thdTrend, setThdTrend] = useState<TimeSeriesPoint[]>([]);
  const [solarData, setSolarData] = useState<any[]>([]);
  const [energyForecast, setEnergyForecast] = useState<any[]>([]);

  // Canvas refs
  const sldCanvasRef = useRef<HTMLCanvasElement>(null);
  const plcCanvasRef = useRef<HTMLCanvasElement>(null);
  const scadaCanvasRef = useRef<HTMLCanvasElement>(null);
  const substationCanvasRef = useRef<HTMLCanvasElement>(null);
  const animFrameRef = useRef<number>(0);
  const timeRef = useRef(0);

  const relayCurves = useMemo(() => genRelayCurves(), []);
  const sldComponents = useMemo(() => genSLDComponents(), []);

  // ── Animated Data Effects ──────────────────────────────
  useEffect(() => {
    if (!isRunning) return;
    const iv = setInterval(() => {
      const t = Date.now() / 1000;
      const ph: PhaseData = {
        t: Math.floor(t),
        vA: gridVoltage * Math.sqrt(2) * Math.sin(2 * Math.PI * frequency * t),
        vB: gridVoltage * Math.sqrt(2) * Math.sin(2 * Math.PI * frequency * t + 2 * Math.PI / 3),
        vC: gridVoltage * Math.sqrt(2) * Math.sin(2 * Math.PI * frequency * t + 4 * Math.PI / 3),
        iA: loadMW * 1000 / (gridVoltage * Math.sqrt(3) * powerFactor) * Math.sqrt(2) * Math.sin(2 * Math.PI * frequency * t - Math.acos(powerFactor)),
        iB: loadMW * 1000 / (gridVoltage * Math.sqrt(3) * powerFactor) * Math.sqrt(2) * Math.sin(2 * Math.PI * frequency * t + 2 * Math.PI / 3 - Math.acos(powerFactor)),
        iC: loadMW * 1000 / (gridVoltage * Math.sqrt(3) * powerFactor) * Math.sqrt(2) * Math.sin(2 * Math.PI * frequency * t + 4 * Math.PI / 3 - Math.acos(powerFactor)),
      };
      setPhaseData(prev => [...prev.slice(-200), ph]);
      setWaveformData(prev => [...prev.slice(-200), {
        t: Math.floor(t),
        v1: ph.vA, v2: ph.vB, v3: ph.vC,
        i1: ph.iA, i2: ph.iB, i3: ph.iC,
      }]);
    }, 25);
    return () => clearInterval(iv);
  }, [isRunning, gridVoltage, frequency, loadMW, powerFactor]);

  useEffect(() => {
    if (!isRunning) return;
    const iv = setInterval(() => {
      setThdTrend(prev => {
        const now = new Date();
        const ts = `${now.getHours()}:${String(now.getMinutes()).padStart(2, '0')}`;
        return [...prev.slice(-59), { time: ts, value: 2.5 + Math.sin(Date.now() / 5000) * 1.2 + Math.random() * 0.3 }];
      });
      setXfmrTemp(prev => Math.min(95, Math.max(40, prev + (Math.random() - 0.48) * 1.5)));
      setHarmonicData(genHarmonicData());
    }, 1000);
    return () => clearInterval(iv);
  }, [isRunning]);

  useEffect(() => {
    const data = Array.from({ length: 50 }, (_, i) => ({
      hour: `${i}h`,
      solar: Math.max(0, 45 * Math.sin((i - 6) * Math.PI / 12) + Math.random() * 5),
      wind: Math.max(0, 20 + Math.sin(i * 0.5) * 10 + Math.random() * 3),
      total: 0,
    }));
    data.forEach(d => { d.total = d.solar + d.wind; });
    setEnergyForecast(data);
    setSolarData(Array.from({ length: 30 }, (_, i) => {
      const v = 0.5 + i * 0.15;
      return { voltage: v, current: Math.max(0, 8.5 - 0.02 * Math.pow(v - 12, 2)), power: 0 };
    }).map(d => ({ ...d, power: d.voltage * d.current })));
  }, []);

  // ── Chat handler ───────────────────────────────────────
  const sendChat = useCallback(() => {
    if (!chatInput.trim()) return;
    const now = new Date();
    const ts = `${now.getHours()}:${String(now.getMinutes()).padStart(2, '0')}:${String(now.getSeconds()).padStart(2, '0')}`;
    setChatHistory(prev => [...prev, { role: 'user', text: chatInput, time: ts }]);
    setChatInput('');
    setTimeout(() => {
      setChatHistory(prev => [...prev, {
        role: 'agent',
        text: aiResponses[agentIdx % aiResponses.length],
        time: ts,
      }]);
      setAgentIdx(i => i + 1);
    }, 800 + Math.random() * 600);
  }, [chatInput, agentIdx]);

  // ── Tab Label Helpers ──────────────────────────────────
  const tabKey = (i: number) => i as TabId;
  const phaseChartData = useMemo(() => phaseData.slice(-100), [phaseData]);
  const waveformDataCut = useMemo(() => waveformData.slice(-100), [waveformData]);

  // ── Canvas Drawing Effects ────────────────────────────
  useEffect(() => {
    if (activeTab !== 1) return;
    const c = sldCanvasRef.current;
    if (!c) return;
    const ctx = c.getContext('2d');
    if (!ctx) return;
    const draw = () => {
      timeRef.current += 0.015;
      const t = timeRef.current;
      c.width = c.offsetWidth * 2; c.height = c.offsetHeight * 2;
      ctx.scale(2, 2);
      const w = c.offsetWidth, h = c.offsetHeight;
      ctx.clearRect(0, 0, w, h);
      ctx.strokeStyle = '#1a1a2e44'; ctx.lineWidth = 0.5;
      for (let x = 0; x < w; x += 30) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke(); }
      for (let y = 0; y < h; y += 30) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke(); }
      const sc = Math.min(w / 620, h / 420);
      ctx.save(); ctx.translate((w - 620 * sc) / 2, (h - 420 * sc) / 2); ctx.scale(sc, sc);
      ctx.strokeStyle = '#00ff8844'; ctx.lineWidth = 2;
      const dl = (x1:number,y1:number,x2:number,y2:number) => { ctx.beginPath(); ctx.moveTo(x1,y1); ctx.lineTo(x2,y2); ctx.stroke(); };
      dl(85,200,150,200); dl(190,200,230,200); dl(390,200,540,200);
      dl(310,170,310,120); dl(310,230,310,280); dl(345,120,400,120);
      dl(345,280,400,280); dl(450,120,520,120); dl(450,280,520,280);
      dl(310,310,310,355); dl(280,365,340,365); dl(450,160,450,200); dl(450,240,450,200);
      if (isRunning) {
        ctx.fillStyle = '#00ff88';
        for (let i = 0; i < 8; i++) { const p = ((t*2+i*0.5)%4)/4; ctx.beginPath(); ctx.arc(85+p*105,200,2.5,0,Math.PI*2); ctx.fill(); }
        for (let i = 0; i < 6; i++) { const p = ((t*1.5+i*0.6)%3)/3; ctx.beginPath(); ctx.arc(390+p*130,200,2,0,Math.PI*2); ctx.fill(); }
      }
      sldComponents.forEach(comp => {
        const {x,y,type,label,status,id} = comp;
        const col = (status==='online'||status==='closed'||status==='armed') ? COLORS.neon : status==='warning' ? COLORS.orange : COLORS.red;
        if (type==='generator') { ctx.beginPath(); ctx.arc(x,y,28,0,Math.PI*2); ctx.fillStyle=col+'15'; ctx.fill(); ctx.strokeStyle=col; ctx.lineWidth=2; ctx.stroke(); ctx.fillStyle=col; ctx.font='bold 14px monospace'; ctx.textAlign='center'; ctx.fillText('~',x,y-4); ctx.fillText('G',x,y+14); }
        else if (type==='transformer') { ctx.strokeStyle=col; ctx.lineWidth=2; ctx.beginPath(); ctx.arc(x-8,y,15,0,Math.PI*2); ctx.stroke(); ctx.beginPath(); ctx.arc(x+8,y,15,0,Math.PI*2); ctx.stroke(); }
        else if (type==='bus') { ctx.fillStyle=col+'30'; ctx.fillRect(x-80,y-4,160,8); ctx.strokeStyle=col; ctx.lineWidth=2; ctx.strokeRect(x-80,y-4,160,8); ctx.fillStyle=col; ctx.font='9px monospace'; ctx.textAlign='center'; ctx.fillText(label,x,y+20); ctx.fillText(gridVoltage+'V',x,y-10); }
        else if (type==='breaker') { ctx.strokeStyle=col; ctx.lineWidth=2; ctx.strokeRect(x-14,y-10,28,20); ctx.beginPath(); ctx.moveTo(x-10,y); ctx.lineTo(x+10,status==='closed'?y:y-12); ctx.stroke(); ctx.fillStyle=col; ctx.font='8px monospace'; ctx.textAlign='center'; ctx.fillText(label,x,y+22); }
        else if (type==='motor') { ctx.beginPath(); ctx.arc(x,y,22,0,Math.PI*2); ctx.fillStyle=col+'15'; ctx.fill(); ctx.strokeStyle=col; ctx.lineWidth=2; ctx.stroke(); ctx.fillStyle=col; ctx.font='bold 14px monospace'; ctx.textAlign='center'; ctx.fillText('M',x,y+5); ctx.font='8px monospace'; ctx.fillText((comp.power||0)+'MW',x,y+35); }
        else if (type==='capacitor') { ctx.strokeStyle=col; ctx.lineWidth=2; ctx.beginPath(); ctx.moveTo(x-12,y-18); ctx.lineTo(x-12,y+18); ctx.stroke(); ctx.beginPath(); ctx.moveTo(x+12,y-18); ctx.lineTo(x+12,y+18); ctx.stroke(); ctx.fillStyle=col; ctx.font='8px monospace'; ctx.textAlign='center'; ctx.fillText(label,x,y+30); }
        else if (type==='relay') { ctx.fillStyle=col+'25'; ctx.beginPath(); ctx.arc(x,y,10,0,Math.PI*2); ctx.fill(); ctx.strokeStyle=col; ctx.lineWidth=1.5; ctx.stroke(); ctx.fillStyle=col; ctx.font='7px monospace'; ctx.textAlign='center'; ctx.fillText(label,x,y+3); }
        ctx.fillStyle='#ffffff66'; ctx.font='7px monospace'; ctx.textAlign='center'; ctx.fillText(id,x,y+45);
      });
      ctx.fillStyle=COLORS.blue; ctx.font='10px monospace'; ctx.textAlign='left';
      ctx.fillText('Bus Voltage: '+gridVoltage+'V | Freq: '+frequency+'Hz | '+(isRunning?'LIVE':'STOPPED'),10,20);
      ctx.restore();
      animFrameRef.current = requestAnimationFrame(draw);
    };
    draw();
    return () => cancelAnimationFrame(animFrameRef.current);
  }, [activeTab, isRunning, gridVoltage, frequency, sldComponents]);

  useEffect(() => {
    if (activeTab !== 9) return;
    const c = plcCanvasRef.current;
    if (!c) return;
    const ctx = c.getContext('2d');
    if (!ctx) return;
    const draw = () => {
      timeRef.current += 0.02; const t = timeRef.current;
      c.width = c.offsetWidth * 2; c.height = c.offsetHeight * 2; ctx.scale(2, 2);
      const w = c.offsetWidth, h = c.offsetHeight;
      ctx.fillStyle = '#0d1117'; ctx.fillRect(0, 0, w, h);
      ctx.strokeStyle = '#333'; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(40,20); ctx.lineTo(40,h-20); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(w-40,20); ctx.lineTo(w-40,h-20); ctx.stroke();
      const rungs = [
        {label:'Start PB',tag:'I:0/0',out:'O:0/0',nc:false},{label:'Stop PB',tag:'I:0/1',out:'O:0/0',nc:true},
        {label:'OL Relay',tag:'I:0/2',out:'O:0/0',nc:true},{label:'Timer DN',tag:'T4:0/DN',out:'O:0/1',nc:false},
        {label:'Counter Done',tag:'C5:0/DN',out:'O:0/2',nc:false},{label:'Pressure Hi',tag:'I:0/3',out:'O:0/3',nc:false},
        {label:'Level Lo',tag:'I:0/4',out:'O:0/4',nc:false},{label:'Temp Sensor',tag:'AI:0',out:'O:0/5',nc:false},
      ];
      rungs.forEach((rung,idx) => {
        const y = 40+idx*(h-80)/rungs.length;
        const active = Math.sin(t*2+idx)>0;
        ctx.strokeStyle=active?COLORS.neon+'88':'#333'; ctx.lineWidth=1.5;
        ctx.beginPath(); ctx.moveTo(40,y); ctx.lineTo(w-40,y); ctx.stroke();
        ctx.strokeStyle=active?COLORS.neon:'#555'; ctx.lineWidth=2;
        const cx1=100; ctx.strokeRect(cx1,y-10,30,20);
        if(rung.nc){ctx.beginPath();ctx.moveTo(cx1+30,y-12);ctx.lineTo(cx1+30,y+12);ctx.stroke();}
        ctx.fillStyle=active?COLORS.neon:'#666'; ctx.font='8px monospace'; ctx.textAlign='center';
        ctx.fillText(rung.label,cx1+15,y-15); ctx.fillStyle='#888'; ctx.font='7px monospace';
        ctx.fillText(rung.tag,cx1+15,y+22);
        const cx2=w-140; ctx.beginPath(); ctx.arc(cx2,y,10,0,Math.PI*2);
        ctx.strokeStyle=active?COLORS.orange:'#555'; ctx.lineWidth=2; ctx.stroke();
        ctx.fillStyle=active?COLORS.orange:'#666'; ctx.font='8px monospace'; ctx.fillText(rung.out,cx2,y+22);
        ctx.beginPath(); ctx.arc(cx2+25,y,4,0,Math.PI*2); ctx.fillStyle=active?'#00ff88':'#333'; ctx.fill();
        ctx.fillStyle='#555'; ctx.font='8px monospace'; ctx.textAlign='left'; ctx.fillText((idx+1)+'',10,y+4);
      });
      ctx.fillStyle=COLORS.blue; ctx.font='10px monospace'; ctx.textAlign='left';
      ctx.fillText('PLC Ladder Logic | Scan: '+(2+Math.sin(t)*0.3).toFixed(1)+'ms | Mode: '+(isRunning?'RUN':'STOP'),10,15);
      animFrameRef.current = requestAnimationFrame(draw);
    };
    draw();
    return () => cancelAnimationFrame(animFrameRef.current);
  }, [activeTab, isRunning]);

  useEffect(() => {
    if (activeTab !== 10) return;
    const c = scadaCanvasRef.current;
    if (!c) return;
    const ctx = c.getContext('2d');
    if (!ctx) return;
    const draw = () => {
      timeRef.current += 0.015; const t = timeRef.current;
      c.width = c.offsetWidth * 2; c.height = c.offsetHeight * 2; ctx.scale(2, 2);
      const w = c.offsetWidth, h = c.offsetHeight;
      ctx.fillStyle = '#0d1117'; ctx.fillRect(0, 0, w, h);
      ctx.strokeStyle = '#1a1a2e22'; ctx.lineWidth = 0.5;
      for (let x = 0; x < w; x += 20) { ctx.beginPath(); ctx.moveTo(x,0); ctx.lineTo(x,h); ctx.stroke(); }
      for (let y = 0; y < h; y += 20) { ctx.beginPath(); ctx.moveTo(0,y); ctx.lineTo(w,y); ctx.stroke(); }
      const mx=w/2, my=h/2;
      // Tank 1
      const tx1=mx-200, ty1=my-40;
      ctx.strokeStyle='#00bbff'; ctx.lineWidth=2; ctx.strokeRect(tx1,ty1,80,120);
      const fill1=tankLevel/100;
      ctx.fillStyle='#00bbff22'; ctx.fillRect(tx1+2,ty1+120*(1-fill1),76,120*fill1);
      ctx.fillStyle=COLORS.blue; ctx.font='10px monospace'; ctx.textAlign='center';
      ctx.fillText('TANK-01',tx1+40,ty1-8); ctx.fillText(tankLevel.toFixed(1)+'%',tx1+40,ty1+65);
      // Pump
      const px1=mx-60, py1=my;
      ctx.beginPath(); ctx.arc(px1,py1,25,0,Math.PI*2);
      ctx.strokeStyle=isRunning?COLORS.neon:'#555'; ctx.lineWidth=2; ctx.stroke();
      if(isRunning){ctx.save();ctx.translate(px1,py1);ctx.rotate(t*5);for(let i=0;i<4;i++){ctx.fillStyle=COLORS.neon+'66';ctx.fillRect(-2,-20,4,18);ctx.rotate(Math.PI/2);}ctx.restore();}
      ctx.fillStyle=isRunning?COLORS.neon:'#555'; ctx.font='10px monospace'; ctx.textAlign='center';
      ctx.fillText('PUMP-01',px1,py1+40); ctx.fillText(pumpSpeed+' RPM',px1,py1+52);
      // Pipes
      ctx.strokeStyle='#00bbff44'; ctx.lineWidth=6;
      ctx.beginPath(); ctx.moveTo(tx1+80,ty1+80); ctx.lineTo(px1-25,py1); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(px1+25,py1); ctx.lineTo(mx+80,my-40); ctx.stroke();
      // Valve
      const vx=mx+10, vy=my-60;
      ctx.strokeStyle=COLORS.orange; ctx.lineWidth=2;
      ctx.beginPath(); ctx.moveTo(vx-12,vy-8); ctx.lineTo(vx,vy+8); ctx.lineTo(vx+12,vy-8); ctx.closePath(); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(vx-12,vy+8); ctx.lineTo(vx,vy-8); ctx.lineTo(vx+12,vy+8); ctx.closePath(); ctx.stroke();
      ctx.fillStyle=COLORS.orange; ctx.font='8px monospace'; ctx.textAlign='center'; ctx.fillText('VLV-01',vx,vy-15);
      // Tank 2
      const tx2=mx+120, ty2=my-40;
      ctx.strokeStyle=COLORS.purple; ctx.lineWidth=2; ctx.strokeRect(tx2,ty2,80,120);
      const fill2=Math.max(0,Math.min(1,(100-tankLevel+Math.sin(t)*5)/100));
      ctx.fillStyle=COLORS.purple+'22'; ctx.fillRect(tx2+2,ty2+120*(1-fill2),76,120*fill2);
      ctx.fillStyle=COLORS.purple; ctx.font='10px monospace'; ctx.textAlign='center';
      ctx.fillText('TANK-02',tx2+40,ty2-8); ctx.fillText((fill2*100).toFixed(1)+'%',tx2+40,ty2+65);
      // Flow dots
      if(isRunning){ctx.fillStyle=COLORS.neon;for(let i=0;i<5;i++){const p=((t*1.5+i*0.3)%2)/2;ctx.beginPath();ctx.arc(tx1+80+p*(px1-25-tx1-80),ty1+80+p*(py1-ty1-80),2,0,Math.PI*2);ctx.fill();}}
      ctx.fillStyle=COLORS.orange; ctx.font='12px monospace'; ctx.textAlign='left';
      ctx.fillText('Pressure: '+setpointPressure.toFixed(2)+' bar',20,h-40);
      ctx.fillText('Flow: '+(pumpSpeed*0.15).toFixed(1)+' L/min',20,h-25);
      ctx.fillText('Temp: '+(35+Math.sin(t*0.5)*3).toFixed(1)+'C',200,h-40);
      ctx.fillText('SCADA | '+(isRunning?'ONLINE':'OFFLINE'),20,20);
      animFrameRef.current = requestAnimationFrame(draw);
    };
    draw();
    return () => cancelAnimationFrame(animFrameRef.current);
  }, [activeTab, isRunning, tankLevel, pumpSpeed, setpointPressure]);

  useEffect(() => {
    if (activeTab !== 13) return;
    const c = substationCanvasRef.current;
    if (!c) return;
    const ctx = c.getContext('2d');
    if (!ctx) return;
    const draw = () => {
      timeRef.current += 0.01; const t = timeRef.current;
      c.width = c.offsetWidth * 2; c.height = c.offsetHeight * 2; ctx.scale(2, 2);
      const w = c.offsetWidth, h = c.offsetHeight;
      ctx.fillStyle = '#0d1117'; ctx.fillRect(0, 0, w, h);
      ctx.strokeStyle='#1a1a2e22';ctx.lineWidth=0.5;
      for(let x=0;x<w;x+=25){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,h);ctx.stroke();}
      for(let y=0;y<h;y+=25){ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(w,y);ctx.stroke();}
      const sc=Math.min(w/500,h/400);
      ctx.save();ctx.translate((w-500*sc)/2,(h-400*sc)/2);ctx.scale(sc,sc);
      // Grounding grid
      ctx.strokeStyle='#00ff8822';ctx.lineWidth=1;
      for(let x=20;x<480;x+=40){ctx.beginPath();ctx.moveTo(x,300);ctx.lineTo(x,380);ctx.stroke();}
      for(let y=300;y<380;y+=20){ctx.beginPath();ctx.moveTo(20,y);ctx.lineTo(480,y);ctx.stroke();}
      ctx.fillStyle=COLORS.neon+'44';ctx.font='8px monospace';ctx.textAlign='center';ctx.fillText('Grounding Grid',250,395);
      // Main transformer
      ctx.strokeStyle=COLORS.blue;ctx.lineWidth=2;ctx.strokeRect(40,60,100,80);
      ctx.beginPath();ctx.arc(70,100,20,0,Math.PI*2);ctx.stroke();
      ctx.beginPath();ctx.arc(110,100,20,0,Math.PI*2);ctx.stroke();
      ctx.fillStyle=COLORS.blue;ctx.font='10px monospace';ctx.textAlign='center';
      ctx.fillText('Main Xfmr',90,55);ctx.fillText('132kV/11kV',90,155);
      // HV switchgear
      ctx.strokeStyle=COLORS.orange;ctx.lineWidth=2;ctx.strokeRect(180,40,120,50);
      ctx.fillStyle=COLORS.orange;ctx.font='9px monospace';ctx.textAlign='center';
      ctx.fillText('132kV Switchgear',240,35);ctx.fillText('2 Bays',240,70);
      // Bus bar
      ctx.strokeStyle=COLORS.neon;ctx.lineWidth=4;ctx.beginPath();ctx.moveTo(180,110);ctx.lineTo(400,110);ctx.stroke();
      ctx.fillStyle=COLORS.neon;ctx.font='9px monospace';ctx.textAlign='center';ctx.fillText('11kV Main Bus',290,105);
      // Feeders
      ['Feeder 1','Feeder 2','Feeder 3','Feeder 4'].forEach((f,i)=>{
        const fx=200+i*70;
        ctx.strokeStyle='#ffffff33';ctx.lineWidth=1.5;ctx.beginPath();ctx.moveTo(fx,110);ctx.lineTo(fx,180);ctx.stroke();
        ctx.strokeRect(fx-10,180,20,30);ctx.fillStyle=isRunning?COLORS.neon:'#555';ctx.font='7px monospace';ctx.textAlign='center';ctx.fillText(f,fx,225);
        if(isRunning){ctx.fillStyle=COLORS.neon;const py=110+((t*40+i*15)%70);ctx.beginPath();ctx.arc(fx,py,2,0,Math.PI*2);ctx.fill();}
      });
      // Lightning masts
      [60,250,440].forEach(x=>{ctx.strokeStyle='#ff880066';ctx.lineWidth=1.5;ctx.beginPath();ctx.moveTo(x,20);ctx.lineTo(x,0);ctx.stroke();ctx.beginPath();ctx.moveTo(x-4,5);ctx.lineTo(x,0);ctx.lineTo(x+4,5);ctx.stroke();});
      ctx.fillStyle=COLORS.orange+'88';ctx.font='7px monospace';ctx.textAlign='center';ctx.fillText('Lightning Masts',250,12);
      // Clearance zone
      ctx.strokeStyle='#ff006e44';ctx.lineWidth=1;ctx.setLineDash([4,4]);ctx.strokeRect(30,50,440,240);ctx.setLineDash([]);
      ctx.fillStyle=COLORS.red+'66';ctx.font='7px monospace';ctx.textAlign='right';ctx.fillText('Safety Clearance Zone',475,295);
      ctx.restore();
      ctx.fillStyle=COLORS.blue;ctx.font='10px monospace';ctx.textAlign='left';
      ctx.fillText('Substation Layout | Clearance: 3.05m min | Grid: '+(150+Math.sin(t*0.3)*2).toFixed(1)+'ohm',10,h-10);
      animFrameRef.current = requestAnimationFrame(draw);
    };
    draw();
    return () => cancelAnimationFrame(animFrameRef.current);
  }, [activeTab, isRunning]);

  // ─── RENDER ──────────────────────────────────────────────
  return (
    <div className="min-h-screen bg-[#0a0f1a] text-white font-mono">
      <div className="border-b border-[#1a1a2e] bg-[#0d1117]/80 backdrop-blur-xl sticky top-0 z-50 px-4 py-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-[#00ff88] to-[#00bbff] flex items-center justify-center">
              <Zap className="w-5 h-5 text-[#0a0f1a]" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-white tracking-wide">Electrical Engineering Hub</h1>
              <p className="text-[10px] text-gray-500">Power Systems / Motor Control / Protection / SCADA / AI Analytics</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <div className={`flex items-center gap-1.5 px-3 py-1 rounded-full text-[10px] ${isRunning ? 'bg-[#00ff88]/10 text-[#00ff88]' : 'bg-red-500/10 text-red-400'}`}>
              <div className={`w-1.5 h-1.5 rounded-full ${isRunning ? 'bg-[#00ff88] animate-pulse' : 'bg-red-400'}`} />
              {isRunning ? 'LIVE' : 'STOPPED'}
            </div>
            <button onClick={() => setIsRunning(!isRunning)} className={`p-2 rounded-lg transition-all ${isRunning ? 'bg-[#00ff88]/10 text-[#00ff88] hover:bg-[#00ff88]/20' : 'bg-red-500/10 text-red-400 hover:bg-red-500/20'}`}>
              {isRunning ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
            </button>
            <button onClick={() => setSidebarOpen(!sidebarOpen)} className="p-2 rounded-lg bg-[#1a1a2e] text-gray-400 hover:text-white">
              <Eye className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
      <div className="border-b border-[#1a1a2e] bg-[#0d1117]/50 backdrop-blur-sm overflow-x-auto">
        <div className="flex px-2 py-1 min-w-max">
          {TAB_NAMES.map((name, i) => {
            const Icon = TAB_ICONS[i];
            return (
              <button key={i} onClick={() => setActiveTab(tabKey(i))} className={`flex items-center gap-1.5 px-3 py-2 rounded-lg text-[11px] transition-all whitespace-nowrap ${activeTab === i ? 'bg-[#00ff88]/10 text-[#00ff88] border border-[#00ff88]/30' : 'text-gray-500 hover:text-gray-300 hover:bg-[#1a1a2e]/50'}`}>
                <Icon className="w-3.5 h-3.5" />{name}
              </button>
            );
          })}
        </div>
      </div>

      <div className="flex">
        <div className="flex-1 p-4">
          <AnimatePresence mode="wait">
            <motion.div key={activeTab} initial={{opacity:0,y:10}} animate={{opacity:1,y:0}} exit={{opacity:0,y:-10}} transition={{duration:0.2}}>

              {/* ═══ TAB 0: 3D Power Grid ═══ */}
              {activeTab === 0 && (
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
                  <div className="lg:col-span-3 glass-panel rounded-xl overflow-hidden" style={{height:'520px'}}>
                    <Canvas camera={{position:[8,5,10],fov:50}}>
                      <PowerGridScene isRunning={isRunning} gridVoltage={gridVoltage} />
                    </Canvas>
                  </div>
                  <div className="space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Settings className="w-3.5 h-3.5 text-[#ff8800]" /> Grid Parameters</h3>
                      <div className="space-y-3">
                        {[{label:'Voltage (V)',value:gridVoltage,set:setGridVoltage,min:220,max:690,step:5},{label:'Load (MW)',value:loadMW,set:setLoadMW,min:0,max:50,step:0.5},{label:'Power Factor',value:powerFactor,set:setPowerFactor,min:0.5,max:1,step:0.01},{label:'Frequency (Hz)',value:frequency,set:setFrequency,min:45,max:65,step:0.1}].map(s=>(
                          <div key={s.label}><div className="flex justify-between text-[10px] mb-1"><span className="text-gray-500">{s.label}</span><span className="text-white font-mono">{typeof s.value==='number'&&s.value%1!==0?s.value.toFixed(2):s.value}</span></div>
                          <input type="range" min={s.min} max={s.max} step={s.step} value={s.value} onChange={e=>s.set(+e.target.value)} className="w-full h-1 bg-[#1a1a2e] rounded-full appearance-none cursor-pointer accent-[#00ff88]" /></div>
                        ))}
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Activity className="w-3.5 h-3.5 text-[#00ff88]" /> Live Telemetry</h3>
                      <div className="space-y-1.5 text-[10px]">
                        {[{l:'Total Generation',v:'25.0 MW',c:'text-[#00ff88]'},{l:'Total Load',v:loadMW.toFixed(1)+' MW',c:'text-[#00bbff]'},{l:'Reserve Margin',v:((25-loadMW)/25*100).toFixed(1)+'%',c:(25-loadMW)<5?'text-red-400':'text-[#00ff88]'},{l:'Reactive Power',v:(loadMW*Math.tan(Math.acos(powerFactor))).toFixed(1)+' MVAr',c:'text-[#a855f7]'},{l:'Apparent Power',v:(loadMW/powerFactor).toFixed(1)+' MVA',c:'text-[#00bbff]'},{l:'Frequency',v:frequency.toFixed(1)+' Hz',c:Math.abs(frequency-50)>2?'text-red-400':'text-[#00ff88]'},{l:'THD',v:(2.5+Math.sin(Date.now()/3000)*0.8).toFixed(1)+'%',c:'text-[#ff8800]'},{l:'System Inertia',v:(4.2+Math.random()*0.3).toFixed(2)+' s',c:'text-[#00bbff]'}].map(s=>(
                          <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+s.c}>{s.v}</span></div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* ═══ TAB 1: Single-Line Diagram ═══ */}
              {activeTab === 1 && (
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
                  <div className="lg:col-span-3 glass-panel rounded-xl p-2">
                    <canvas ref={sldCanvasRef} className="w-full rounded-lg" style={{height:'500px',background:'#0a0f1a'}} />
                  </div>
                  <div className="space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Shield className="w-3.5 h-3.5 text-[#00bbff]" /> Protection Status</h3>
                      <div className="space-y-2">
                        {sldComponents.filter(c=>c.type==='relay').map(r=>(
                          <div key={r.id} className="flex items-center justify-between p-2 rounded bg-[#1a1a2e]/50"><div className="flex items-center gap-2"><div className={'w-2 h-2 rounded-full '+(r.status==='armed'?'bg-[#00ff88]':'bg-red-400')} /><span className="text-[10px] text-white">{r.id}</span></div><span className="text-[10px] text-[#00bbff]">Armed</span></div>
                        ))}
                        {sldComponents.filter(c=>c.type==='breaker').map(b=>(
                          <div key={b.id} className="flex items-center justify-between p-2 rounded bg-[#1a1a2e]/50"><div className="flex items-center gap-2"><div className={'w-2 h-2 rounded-full '+(b.status==='closed'?'bg-[#00ff88]':'bg-red-400')} /><span className="text-[10px] text-white">{b.id}</span></div><span className={'text-[10px] '+(b.status==='closed'?'text-[#00ff88]':'text-red-400')}>{b.status==='closed'?'CLOSED':'OPEN'}</span></div>
                        ))}
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Zap className="w-3.5 h-3.5 text-[#ff8800]" /> Fault Analysis</h3>
                      <div className="space-y-1.5 text-[10px]">
                        {[{l:'3-Phase Fault',v:faultCurrent+' A',c:'text-red-400'},{l:'L-G Fault',v:(faultCurrent*0.8).toFixed(0)+' A',c:'text-[#ff8800]'},{l:'L-L Fault',v:(faultCurrent*0.866).toFixed(0)+' A',c:'text-[#ff8800]'},{l:'Breaking Capacity',v:'25 kA',c:'text-[#00ff88]'},{l:'Fault MVA',v:(faultCurrent*gridVoltage*1.732/1e6).toFixed(1)+' MVA',c:'text-[#00bbff]'}].map(s=>(
                          <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+s.c}>{s.v}</span></div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* ═══ TAB 2: 3-Phase Motor Control ═══ */}
              {activeTab === 2 && (
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
                  <div className="lg:col-span-3 space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2"><RotateCw className="w-3.5 h-3.5 text-[#00ff88]" /> Motor Cross-Section</h3>
                        <div className="relative bg-[#0a0f1a] rounded-lg overflow-hidden" style={{height:'280px'}}>
                          <svg viewBox="0 0 300 280" className="w-full h-full">
                            <circle cx="150" cy="140" r="120" fill="none" stroke="#333" strokeWidth="16" />
                            {Array.from({length:12},(_,i)=>{const angle=(i/12)*Math.PI*2;const phase=Math.sin(Date.now()/200+i*Math.PI/6);return(
                              <g key={i}><circle cx={150+Math.cos(angle)*105} cy={140+Math.sin(angle)*105} r="7" fill={phase>0?'#ff006e44':'#00bbff44'} stroke={phase>0?'#ff006e':'#00bbff'} strokeWidth="1" />
                              {isRunning&&<circle cx={150+Math.cos(angle)*105} cy={140+Math.sin(angle)*105} r="3" fill={phase>0?'#ff006e':'#00bbff'} opacity={Math.abs(phase)}><animate attributeName="r" values="2;5;2" dur="0.5s" repeatCount="indefinite" /></circle>}</g>);})}
                            <g transform={'rotate('+(isRunning?(Date.now()/10)%360:0)+',150,140)'}>
                              <circle cx="150" cy="140" r="55" fill="#1a1a2e" stroke="#444" strokeWidth="2" />
                              {Array.from({length:8},(_,i)=>{const a=(i/8)*Math.PI*2;return <rect key={i} x={150+Math.cos(a)*20-5} y={140+Math.sin(a)*20-3} width="10" height="6" fill={i%2===0?'#ff006e':'#00bbff'} rx="1" />;})}
                            </g>
                            <circle cx="150" cy="140" r="10" fill="#666" stroke="#888" strokeWidth="1" />
                            <text x="150" y="265" textAnchor="middle" fill="#666" fontSize="9" fontFamily="monospace">Stator | Rotor | Shaft</text>
                          </svg>
                        </div>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2"><Gauge className="w-3.5 h-3.5 text-[#ff8800]" /> Speed-Torque Curve</h3>
                        <ResponsiveContainer width="100%" height={280}>
                          <LineChart data={Array.from({length:50},(_,i)=>{const s=i*30;const sync=1500;const slip=(sync-s)/sync;const torque=3*slip*sync/(slip*slip*sync*sync+100)*500;return{speed:s,torque:Math.max(0,torque),operating:Math.abs(s-motorRPM)<30};})}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                            <XAxis dataKey="speed" tick={{fontSize:8,fill:'#6b7280'}} label={{value:'Speed (RPM)',position:'bottom',fill:'#6b7280',fontSize:9}} />
                            <YAxis tick={{fontSize:8,fill:'#6b7280'}} label={{value:'Torque (Nm)',angle:-90,position:'left',fill:'#6b7280',fontSize:9}} />
                            <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                            <Line type="monotone" dataKey="torque" stroke="#ff8800" dot={false} strokeWidth={2} />
                          </LineChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2"><Cpu className="w-3.5 h-3.5 text-[#a855f7]" /> VFD Control Panel</h3>
                      <div className="grid grid-cols-6 gap-3">
                        {[{l:'Output Freq',v:vfdFreq.toFixed(1)+' Hz',c:'text-[#00ff88]'},{l:'Output Voltage',v:(vfdFreq*8.3).toFixed(0)+' V',c:'text-[#00bbff]'},{l:'Motor Speed',v:motorRPM+' RPM',c:'text-[#ff8800]'},{l:'Slip',v:((1500-motorRPM)/1500*100).toFixed(2)+'%',c:'text-[#a855f7]'},{l:'DC Bus',v:(540+Math.sin(Date.now()/1000)*5).toFixed(1)+' V',c:'text-[#00bbff]'},{l:'Heatsink',v:(42+Math.sin(Date.now()/2000)*3).toFixed(1)+'C',c:'text-[#ff8800]'}].map(s=>(
                          <div key={s.l} className="bg-[#0a0f1a] rounded-lg p-3 text-center"><div className={'text-sm font-bold font-mono '+s.c}>{s.v}</div><div className="text-[9px] text-gray-500 mt-1">{s.l}</div></div>
                        ))}
                      </div>
                    </div>
                  </div>
                  <div className="space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Settings className="w-3.5 h-3.5 text-[#ff8800]" /> Motor Controls</h3>
                      <div className="space-y-3">
                        {[{label:'VFD Frequency',value:vfdFreq,set:setVfdFreq,min:0,max:60,step:0.5},{label:'Motor Load %',value:motorLoadPct,set:setMotorLoadPct,min:0,max:120,step:1}].map(s=>(
                          <div key={s.label}><div className="flex justify-between text-[10px] mb-1"><span className="text-gray-500">{s.label}</span><span className="text-white font-mono">{s.value}</span></div>
                          <input type="range" min={s.min} max={s.max} step={s.step} value={s.value} onChange={e=>s.set(+e.target.value)} className="w-full h-1 bg-[#1a1a2e] rounded-full appearance-none cursor-pointer accent-[#00ff88]" /></div>
                        ))}
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Activity className="w-3.5 h-3.5 text-[#00ff88]" /> Motor Telemetry</h3>
                      <div className="space-y-1.5 text-[10px]">
                        {[{l:'Stator Current',v:(loadMW*1000/(gridVoltage*1.732*powerFactor)).toFixed(1)+' A',c:'text-[#00ff88]'},{l:'Power Input',v:(loadMW*1000*Math.sqrt(3)*0.001).toFixed(1)+' kW',c:'text-[#00bbff]'},{l:'Efficiency',v:(94.5+Math.sin(Date.now()/4000)*1.5).toFixed(1)+'%',c:'text-[#00ff88]'},{l:'Power Factor',v:powerFactor.toFixed(3),c:'text-[#ff8800]'},{l:'Stator Temp',v:(72+motorLoadPct*0.15+Math.random()*2).toFixed(1)+'C',c:'text-[#ff8800]'},{l:'Bearing Temp',v:(55+motorLoadPct*0.08+Math.random()).toFixed(1)+'C',c:'text-[#00bbff]'},{l:'Vibration',v:(0.8+Math.random()*0.4).toFixed(2)+' mm/s',c:'text-[#a855f7]'},{l:'Insulation',v:'>500 MOhm',c:'text-[#00ff88]'}].map(s=>(
                          <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+s.c}>{s.v}</span></div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* ═══ TAB 2b: Motor Protection & Diagnostics ═══ */}
              {activeTab === 2 && (
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-4 mt-4">
                  <div className="lg:col-span-3 space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2"><Shield className="w-3.5 h-3.5 text-[#00bbff]" /> Motor Protection Settings</h3>
                      <div className="grid grid-cols-4 gap-4">
                        {[
                          {label:'Overload (49)',value:((loadMW*1000/(gridVoltage*1.732*powerFactor))*1.25).toFixed(0)+' A',desc:'Thermal model',color:COLORS.orange},
                          {label:'Overcurrent (50)',value:((loadMW*1000/(gridVoltage*1.732*powerFactor))*6).toFixed(0)+' A',desc:'Instantaneous',color:COLORS.red},
                          {label:'Ground Fault (50N)',value:((loadMW*1000/(gridVoltage*1.732*powerFactor))*0.2).toFixed(0)+' A',desc:'Sensitive earth',color:COLORS.purple},
                          {label:'Locked Rotor (48)',value:((loadMW*1000/(gridVoltage*1.732*powerFactor))*3).toFixed(0)+' A',desc:'6s time delay',color:COLORS.blue},
                        ].map(p=>(
                          <div key={p.label} className="bg-[#0a0f1a] rounded-lg p-3">
                            <div className="text-[10px] text-gray-400 mb-1">{p.label}</div>
                            <div className="text-sm font-bold font-mono" style={{color:p.color}}>{p.value}</div>
                            <div className="text-[9px] text-gray-500 mt-1">{p.desc}</div>
                          </div>
                        ))}
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Motor Equivalent Circuit</h3>
                        <div className="bg-[#0a0f1a] rounded-lg p-3" style={{height:200}}>
                          <svg viewBox="0 0 400 180" className="w-full h-full">
                            <text x="10" y="15" fill="#666" fontSize="8" fontFamily="monospace">Stator</text>
                            <text x="250" y="15" fill="#666" fontSize="8" fontFamily="monospace">Rotor (referred)</text>
                            <line x1="20" y1="50" x2="60" y2="50" stroke="#00bbff" strokeWidth="1.5" />
                            <text x="25" y="43" fill="#00bbff" fontSize="6" fontFamily="monospace">R1=0.45ohm</text>
                            <path d="M60,50 Q75,35 90,50 Q105,65 120,50" stroke="#00ff88" strokeWidth="1.5" fill="none" />
                            <text x="75" y="75" fill="#00ff88" fontSize="6" fontFamily="monospace">X1=1.2ohm</text>
                            <line x1="120" y1="50" x2="160" y2="50" stroke="#00bbff" strokeWidth="1.5" />
                            <line x1="160" y1="50" x2="160" y2="120" stroke="#ff8800" strokeWidth="1" />
                            <text x="140" y="110" fill="#ff8800" fontSize="6" fontFamily="monospace">Rc=800ohm</text>
                            <line x1="160" y1="90" x2="160" y2="140" stroke="#ff006e" strokeWidth="1" />
                            <text x="140" y="145" fill="#ff006e" fontSize="6" fontFamily="monospace">Xm=45ohm</text>
                            <line x1="160" y1="140" x2="160" y2="170" stroke="#333" strokeWidth="1" />
                            <line x1="160" y1="50" x2="210" y2="50" stroke="#00bbff" strokeWidth="1.5" />
                            <text x="185" y="43" fill="#666" fontSize="6" fontFamily="monospace">Air Gap</text>
                            <line x1="210" y1="50" x2="260" y2="50" stroke="#00bbff" strokeWidth="1.5" />
                            <text x="215" y="43" fill="#00bbff" fontSize="6" fontFamily="monospace">R2/s=0.52ohm</text>
                            <path d="M260,50 Q275,35 290,50 Q305,65 320,50" stroke="#00ff88" strokeWidth="1.5" fill="none" />
                            <text x="275" y="75" fill="#00ff88" fontSize="6" fontFamily="monospace">X2=1.0ohm</text>
                            <line x1="320" y1="50" x2="360" y2="50" stroke="#00bbff" strokeWidth="1.5" />
                            <text x="340" y="43" fill="#666" fontSize="6" fontFamily="monospace">Load</text>
                          </svg>
                        </div>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Vibration Analysis</h3>
                        <ResponsiveContainer width="100%" height={200}>
                          <BarChart data={Array.from({length:20},(_,i)=>({freq:(i+1)*50,amp:Math.max(0.1,3-Math.abs(i-3)*0.5+Math.random()*0.3+(i===2?1.5:0))}))}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                            <XAxis dataKey="freq" tick={{fontSize:7,fill:'#6b7280'}} label={{value:'Hz',position:'bottom',fill:'#6b7280',fontSize:9}} />
                            <YAxis tick={{fontSize:8,fill:'#6b7280'}} label={{value:'mm/s',angle:-90,position:'left',fill:'#6b7280',fontSize:9}} />
                            <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                            <Bar dataKey="amp" name="Amplitude">{Array.from({length:20},(_,i)=>(<Cell key={i} fill={i===2?'#ff006e':i<5?'#ff8800':'#00ff88'} />))}</Bar>
                          </BarChart>
                        </ResponsiveContainer>
                        <div className="flex gap-3 mt-2 justify-center text-[9px]">
                          <div className="flex items-center gap-1"><div className="w-2 h-2 rounded bg-[#ff006e]" /><span className="text-gray-400">1x (imbalance)</span></div>
                          <div className="flex items-center gap-1"><div className="w-2 h-2 rounded bg-[#ff8800]" /><span className="text-gray-400">Low freq</span></div>
                          <div className="flex items-center gap-1"><div className="w-2 h-2 rounded bg-[#00ff88]" /><span className="text-gray-400">Normal</span></div>
                        </div>
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-2">Motor Thermal Model</h3>
                      <div className="grid grid-cols-4 gap-4">
                        {[
                          {zone:'Stator Winding',temp:72+motorLoadPct*0.15+Math.random()*2,max:155,color:COLORS.orange},
                          {zone:'Rotor Bar',temp:85+motorLoadPct*0.2+Math.random()*3,max:200,color:COLORS.red},
                          {zone:'Bearing DE',temp:55+motorLoadPct*0.08+Math.random(),max:85,color:COLORS.blue},
                          {zone:'Bearing NDE',temp:52+motorLoadPct*0.07+Math.random(),max:85,color:COLORS.purple},
                        ].map(z=>(
                          <div key={z.zone} className="bg-[#0a0f1a] rounded-lg p-3">
                            <div className="text-[10px] text-gray-400 mb-2">{z.zone}</div>
                            <div className="text-lg font-bold font-mono" style={{color:z.temp>z.max*0.8?'#ff006e':z.temp>z.max*0.6?'#ff8800':'#00ff88'}}>{z.temp.toFixed(1)}C</div>
                            <div className="w-full h-1.5 bg-[#1a1a2e] rounded-full mt-2 overflow-hidden">
                              <div className="h-full rounded-full transition-all" style={{width:(z.temp/z.max*100)+'%',backgroundColor:z.temp>z.max*0.8?'#ff006e':z.temp>z.max*0.6?'#ff8800':'#00ff88'}} />
                            </div>
                            <div className="text-[8px] text-gray-600 mt-1">Max: {z.max}C (Class {z.zone.includes('Bearing')?'F':'H'})</div>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                  <div className="space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Wrench className="w-3.5 h-3.5 text-[#a855f7]" /> Maintenance Schedule</h3>
                      <div className="space-y-2">
                        {[
                          {task:'Bearing Lubrication',due:'15 days',status:'upcoming',icon:Wrench},
                          {task:'Insulation Test',due:'90 days',status:'scheduled',icon:Zap},
                          {task:'Winding Clean',due:'30 days',status:'upcoming',icon:RefreshCw},
                          {task:'Alignment Check',due:'Done',status:'completed',icon:Check},
                          {task:'Megger Test',due:'7 days',status:'overdue',icon:AlertTriangle},
                        ].map(task=>(
                          <div key={task.task} className={'p-2 rounded text-[10px] flex items-center justify-between '+(task.status==='overdue'?'bg-red-500/10 border border-red-500/20':task.status==='completed'?'bg-[#00ff88]/10 border border-[#00ff88]/20':'bg-[#1a1a2e]/50')}>
                            <div className="flex items-center gap-2">
                              <task.icon className={'w-3 h-3 '+(task.status==='overdue'?'text-red-400':task.status==='completed'?'text-[#00ff88]':'text-[#00bbff]')} />
                              <span className="text-gray-300">{task.task}</span>
                            </div>
                            <span className={task.status==='overdue'?'text-red-400':task.status==='completed'?'text-[#00ff88]':'text-[#00bbff]'}>{task.due}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Info className="w-3.5 h-3.5 text-[#00bbff]" /> Motor Specifications</h3>
                      <div className="space-y-1.5 text-[10px]">
                        {[
                          {l:'Type',v:'3-Phase Induction',c:'text-[#00bbff]'},
                          {l:'Rating',v:'15 kW',c:'text-white'},
                          {l:'Voltage',v:gridVoltage+' V',c:'text-white'},
                          {l:'Poles',v:'4',c:'text-white'},
                          {l:'Synchronous',v:'1500 RPM',c:'text-[#00ff88]'},
                          {l:'Frame',v:'IEC 160M',c:'text-gray-400'},
                          {l:'Protection',v:'IP55',c:'text-gray-400'},
                          {l:'Insulation',v:'Class F',c:'text-[#ff8800]'},
                          {l:'Duty',v:'S1 (Continuous)',c:'text-white'},
                          {l:'Standards',v:'IEC 60034',c:'text-[#00bbff]'},
                          {l:'Efficiency',v:'IE3 (Premium)',c:'text-[#00ff88]'},
                          {l:'Weight',v:'128 kg',c:'text-gray-400'},
                        ].map(s=>(
                          <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+s.c}>{s.v}</span></div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* ═══ TAB 3: Power Waveforms ═══ */}
              {activeTab === 3 && (
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
                  <div className="lg:col-span-3 space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2"><Radio className="w-3.5 h-3.5 text-[#00bbff]" /> 3-Phase Voltage Waveforms</h3>
                      <ResponsiveContainer width="100%" height={200}>
                        <AreaChart data={phaseChartData}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                          <XAxis dataKey="t" tick={{fontSize:8,fill:'#6b7280'}} />
                          <YAxis tick={{fontSize:8,fill:'#6b7280'}} domain={[-700,700]} />
                          <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                          <Area type="monotone" dataKey="vA" stroke="#ff006e" fill="#ff006e10" dot={false} name="Phase A" />
                          <Area type="monotone" dataKey="vB" stroke="#00ff88" fill="#00ff8810" dot={false} name="Phase B" />
                          <Area type="monotone" dataKey="vC" stroke="#00bbff" fill="#00bbff10" dot={false} name="Phase C" />
                        </AreaChart>
                      </ResponsiveContainer>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2"><Activity className="w-3.5 h-3.5 text-[#00ff88]" /> 3-Phase Current Waveforms</h3>
                      <ResponsiveContainer width="100%" height={200}>
                        <AreaChart data={phaseChartData}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                          <XAxis dataKey="t" tick={{fontSize:8,fill:'#6b7280'}} />
                          <YAxis tick={{fontSize:8,fill:'#6b7280'}} />
                          <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                          <Area type="monotone" dataKey="iA" stroke="#ff8800" fill="#ff880010" dot={false} name="IA" />
                          <Area type="monotone" dataKey="iB" stroke="#a855f7" fill="#a855f710" dot={false} name="IB" />
                          <Area type="monotone" dataKey="iC" stroke="#00d4ff" fill="#00d4ff10" dot={false} name="IC" />
                        </AreaChart>
                      </ResponsiveContainer>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Power Triangle</h3>
                        <div className="bg-[#0a0f1a] rounded-lg p-4" style={{height:200}}>
                          <svg viewBox="0 0 200 160" className="w-full h-full">
                            <defs><marker id="ah" markerWidth="8" markerHeight="6" refX="8" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#00bbff" /></marker></defs>
                            <line x1="20" y1="130" x2="180" y2="130" stroke="#00ff88" strokeWidth="2" markerEnd="url(#ah)" />
                            <line x1="180" y1="130" x2="180" y2="30" stroke="#ff006e" strokeWidth="2" markerEnd="url(#ah)" />
                            <line x1="20" y1="130" x2="180" y2="30" stroke="#00bbff" strokeWidth="2" markerEnd="url(#ah)" />
                            <text x="100" y="148" textAnchor="middle" fill="#00ff88" fontSize="9" fontFamily="monospace">P = {loadMW.toFixed(1)} MW</text>
                            <text x="195" y="80" textAnchor="start" fill="#ff006e" fontSize="9" fontFamily="monospace">Q = {(loadMW*Math.tan(Math.acos(powerFactor))).toFixed(1)} MVAr</text>
                            <text x="80" y="70" textAnchor="middle" fill="#00bbff" fontSize="9" fontFamily="monospace">S = {(loadMW/powerFactor).toFixed(1)} MVA</text>
                          </svg>
                        </div>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Sequence Components</h3>
                        <div className="space-y-3">
                          {[{label:'Positive Sequence',value:100,color:COLORS.neon,icon:'+'},{label:'Negative Sequence',value:2.5+Math.random(),color:COLORS.orange,icon:'-'},{label:'Zero Sequence',value:0.8+Math.random()*0.5,color:COLORS.red,icon:'0'}].map(seq=>(
                            <div key={seq.label}><div className="flex justify-between text-[10px] mb-1"><span className="text-gray-500">{seq.icon} {seq.label}</span><span className="font-mono" style={{color:seq.color}}>{seq.value.toFixed(1)}%</span></div>
                            <div className="w-full h-1.5 bg-[#1a1a2e] rounded-full overflow-hidden"><div className="h-full rounded-full transition-all duration-500" style={{width:Math.min(100,seq.value)+'%',backgroundColor:seq.color}} /></div></div>
                          ))}
                        </div>
                      </div>
                    </div>
                  </div>
                  <div className="space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Settings className="w-3.5 h-3.5 text-[#ff8800]" /> Controls</h3>
                      <div className="space-y-3">
                        {[{label:'Voltage (V)',value:gridVoltage,set:setGridVoltage,min:100,max:690,step:5},{label:'Frequency (Hz)',value:frequency,set:setFrequency,min:45,max:65,step:0.1},{label:'Load (MW)',value:loadMW,set:setLoadMW,min:0,max:50,step:0.5},{label:'Power Factor',value:powerFactor,set:setPowerFactor,min:0.5,max:1,step:0.01}].map(s=>(
                          <div key={s.label}><div className="flex justify-between text-[10px] mb-1"><span className="text-gray-500">{s.label}</span><span className="text-white font-mono">{typeof s.value==='number'&&s.value%1!==0?s.value.toFixed(2):s.value}</span></div>
                          <input type="range" min={s.min} max={s.max} step={s.step} value={s.value} onChange={e=>s.set(+e.target.value)} className="w-full h-1 bg-[#1a1a2e] rounded-full appearance-none cursor-pointer accent-[#00ff88]" /></div>
                        ))}
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><BarChart3 className="w-3.5 h-3.5 text-[#a855f7]" /> Power Analysis</h3>
                      <div className="space-y-1.5 text-[10px]">
                        {[{l:'Active Power (P)',v:loadMW.toFixed(2)+' MW',c:'text-[#00ff88]'},{l:'Reactive Power (Q)',v:(loadMW*Math.tan(Math.acos(powerFactor))).toFixed(2)+' MVAr',c:'text-[#ff006e]'},{l:'Apparent Power (S)',v:(loadMW/powerFactor).toFixed(2)+' MVA',c:'text-[#00bbff]'},{l:'Power Factor',v:powerFactor.toFixed(3),c:'text-[#ff8800]'},{l:'Phase Angle',v:(Math.acos(powerFactor)*180/Math.PI).toFixed(1)+' deg',c:'text-[#a855f7]'},{l:'THD-V',v:(2.5+Math.sin(Date.now()/3000)*0.8).toFixed(1)+'%',c:'text-[#ff8800]'},{l:'THD-I',v:(4.2+Math.sin(Date.now()/4000)*1.1).toFixed(1)+'%',c:'text-[#ff8800]'}].map(s=>(
                          <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+s.c}>{s.v}</span></div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* ═══ TAB 3b: Additional Waveform Analysis ═══ */}
              {activeTab === 3 && (
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-4 mt-4">
                  <div className="lg:col-span-3 space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2"><BarChart3 className="w-3.5 h-3.5 text-[#00bbff]" /> Phasor Diagram</h3>
                      <div className="bg-[#0a0f1a] rounded-lg p-4" style={{height:220}}>
                        <svg viewBox="0 0 300 200" className="w-full h-full">
                          <circle cx="150" cy="100" r="80" fill="none" stroke="#1a1a2e" strokeWidth="1" />
                          <circle cx="150" cy="100" r="60" fill="none" stroke="#1a1a2e" strokeWidth="0.5" />
                          <circle cx="150" cy="100" r="40" fill="none" stroke="#1a1a2e" strokeWidth="0.5" />
                          {/* Phase A voltage */}
                          <line x1="150" y1="100" x2={150+75*Math.cos(-Math.acos(powerFactor))} y2={100-75*Math.sin(-Math.acos(powerFactor))} stroke="#ff006e" strokeWidth="2" />
                          <text x={150+80*Math.cos(-Math.acos(powerFactor))} y={100-80*Math.sin(-Math.acos(powerFactor))} fill="#ff006e" fontSize="9" fontFamily="monospace">Va</text>
                          {/* Phase B voltage */}
                          <line x1="150" y1="100" x2={150+75*Math.cos(-Math.acos(powerFactor)+2*Math.PI/3)} y2={100-75*Math.sin(-Math.acos(powerFactor)+2*Math.PI/3)} stroke="#00ff88" strokeWidth="2" />
                          <text x={150+80*Math.cos(-Math.acos(powerFactor)+2*Math.PI/3)} y={100-80*Math.sin(-Math.acos(powerFactor)+2*Math.PI/3)} fill="#00ff88" fontSize="9" fontFamily="monospace">Vb</text>
                          {/* Phase C voltage */}
                          <line x1="150" y1="100" x2={150+75*Math.cos(-Math.acos(powerFactor)+4*Math.PI/3)} y2={100-75*Math.sin(-Math.acos(powerFactor)+4*Math.PI/3)} stroke="#00bbff" strokeWidth="2" />
                          <text x={150+80*Math.cos(-Math.acos(powerFactor)+4*Math.PI/3)} y={100-80*Math.sin(-Math.acos(powerFactor)+4*Math.PI/3)} fill="#00bbff" fontSize="9" fontFamily="monospace">Vc</text>
                          {/* Phase A current */}
                          <line x1="150" y1="100" x2={150+45*Math.cos(-Math.acos(powerFactor)+0)} y2={100-45*Math.sin(-Math.acos(powerFactor)+0)} stroke="#ff8800" strokeWidth="1.5" strokeDasharray="4 2" />
                          <text x={150+50*Math.cos(-Math.acos(powerFactor)+0)} y={100-50*Math.sin(-Math.acos(powerFactor)+0)} fill="#ff8800" fontSize="8" fontFamily="monospace">Ia</text>
                          {/* Angle arc */}
                          <path d={`M180,100 A30,30 0 0,1 ${150+30*Math.cos(-Math.acos(powerFactor))},${100-30*Math.sin(-Math.acos(powerFactor))}`} fill="none" stroke="#a855f7" strokeWidth="1" />
                          <text x="175" y="85" fill="#a855f7" fontSize="7" fontFamily="monospace">phi={(Math.acos(powerFactor)*180/Math.PI).toFixed(0)}</text>
                          <text x="150" y="195" textAnchor="middle" fill="#666" fontSize="8" fontFamily="monospace">Phasor Diagram | {gridVoltage}V | {frequency}Hz</text>
                        </svg>
                      </div>
                    </div>
                    <div className="grid grid-cols-3 gap-4">
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Power Quality Metrics</h3>
                        <div className="space-y-2">
                          {[{l:'Power Factor',v:powerFactor.toFixed(4),c:powerFactor>0.95?'#00ff88':powerFactor>0.85?'#ff8800':'#ff006e',pct:powerFactor*100},{l:'Displacement PF',v:Math.cos(Math.acos(powerFactor)).toFixed(4),c:'#00bbff',pct:Math.cos(Math.acos(powerFactor))*100},{l:'Distortion PF',v:(1-Math.random()*0.02).toFixed(4),c:'#a855f7',pct:98},{l:'True PF',v:(powerFactor*0.98).toFixed(4),c:'#ff8800',pct:powerFactor*98}].map(m=>(
                            <div key={m.l}><div className="flex justify-between text-[10px] mb-1"><span className="text-gray-500">{m.l}</span><span className="font-mono" style={{color:m.c}}>{m.v}</span></div>
                            <div className="w-full h-1 bg-[#1a1a2e] rounded-full overflow-hidden"><div className="h-full rounded-full" style={{width:m.pct+'%',backgroundColor:m.c}} /></div></div>
                          ))}
                        </div>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Energy Measurements</h3>
                        <div className="space-y-1.5 text-[10px]">
                          {[{l:'Active Energy',v:(loadMW*24).toFixed(1)+' MWh/day',c:'text-[#00ff88]'},{l:'Reactive Energy',v:(loadMW*Math.tan(Math.acos(powerFactor))*24).toFixed(1)+' MVAh/day',c:'text-[#ff006e]'},{l:'Demand (15min)',v:(loadMW*1.1).toFixed(2)+' MW',c:'text-[#00bbff]'},{l:'Max Demand',v:(loadMW*1.35).toFixed(2)+' MW',c:'text-[#ff8800]'},{l:'Load Factor',v:(loadMW/(loadMW*1.35)*100).toFixed(1)+'%',c:'text-[#a855f7]'},{l:'kWh/kVARh Ratio',v:(1/powerFactor).toFixed(3),c:'text-[#00bbff]'},{l:'Peak Hours',v:'14:00-18:00',c:'text-[#ff006e]'},{l:'Off-Peak Hours',v:'22:00-06:00',c:'text-[#00ff88]'}].map(s=>(
                            <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+s.c}>{s.v}</span></div>
                          ))}
                        </div>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Symmetrical Components</h3>
                        <div className="bg-[#0a0f1a] rounded-lg p-3" style={{height:160}}>
                          <svg viewBox="0 0 200 150" className="w-full h-full">
                            {/* Positive sequence */}
                            <line x1="40" y1="130" x2="40" y2="30" stroke="#00ff88" strokeWidth="2" />
                            <line x1="40" y1="130" x2={40+25*Math.cos(2*Math.PI/3)} y2={130-25*Math.sin(2*Math.PI/3)} stroke="#00ff88" strokeWidth="1.5" />
                            <line x1="40" y1="130" x2={40+25*Math.cos(4*Math.PI/3)} y2={130-25*Math.sin(4*Math.PI/3)} stroke="#00ff88" strokeWidth="1.5" />
                            <text x="40" y="145" textAnchor="middle" fill="#00ff88" fontSize="7" fontFamily="monospace">Positive</text>
                            {/* Negative sequence */}
                            <line x1="100" y1="130" x2="100" y2="120" stroke="#ff8800" strokeWidth="2" />
                            <line x1="100" y1="130" x2={100+8*Math.cos(-2*Math.PI/3)} y2={130-8*Math.sin(-2*Math.PI/3)} stroke="#ff8800" strokeWidth="1.5" />
                            <line x1="100" y1="130" x2={100+8*Math.cos(-4*Math.PI/3)} y2={130-8*Math.sin(-4*Math.PI/3)} stroke="#ff8800" strokeWidth="1.5" />
                            <text x="100" y="145" textAnchor="middle" fill="#ff8800" fontSize="7" fontFamily="monospace">Negative</text>
                            {/* Zero sequence */}
                            <line x1="160" y1="130" x2="160" y2="118" stroke="#ff006e" strokeWidth="2" />
                            <line x1="160" y1="130" x2="160" y2="118" stroke="#ff006e" strokeWidth="2" />
                            <line x1="160" y1="130" x2="160" y2="118" stroke="#ff006e" strokeWidth="2" />
                            <text x="160" y="145" textAnchor="middle" fill="#ff006e" fontSize="7" fontFamily="monospace">Zero</text>
                          </svg>
                        </div>
                        <div className="space-y-1 mt-2 text-[9px]">
                          {[{l:'V1',v:'100%',c:'text-[#00ff88]'},{l:'V2',v:(2.5+Math.random()).toFixed(1)+'%',c:'text-[#ff8800]'},{l:'V0',v:(0.8+Math.random()*0.5).toFixed(1)+'%',c:'text-[#ff006e]'},{l:'VUF',v:(3+Math.random()).toFixed(1)+'%',c:'text-[#ff8800]'}].map(s=>(
                            <div key={s.l} className="flex justify-between"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+s.c}>{s.v}</span></div>
                          ))}
                        </div>
                      </div>
                    </div>
                  </div>
                  <div className="space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3">Transient Detection</h3>
                      <div className="space-y-2">
                        {[
                          {type:'Voltage Sag',desc:'Phase A: -8.5% for 120ms',time:'14:32:01',sev:'warning'},
                          {type:'Notch',desc:'Commutation notch detected',time:'14:28:45',sev:'info'},
                          {type:'Spike',desc:'Impulsive transient 2.1pu',time:'14:15:22',sev:'critical'},
                          {type:'Flicker',desc:'Pst=0.85, Plt=0.72',time:'13:58:10',sev:'warning'},
                          {type:'Sag Recovery',desc:'Voltage restored in 180ms',time:'13:42:00',sev:'info'},
                        ].map((t,i)=>(
                          <div key={i} className={'p-2 rounded text-[10px] '+(t.sev==='critical'?'bg-red-500/10 border border-red-500/20':t.sev==='warning'?'bg-[#ff8800]/10 border border-[#ff8800]/20':'bg-[#1a1a2e]/50')}>
                            <div className="flex justify-between"><span className="text-white font-semibold">{t.type}</span><span className="text-gray-500 text-[9px]">{t.time}</span></div>
                            <p className="text-gray-400 mt-0.5">{t.desc}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3">Waveform Quality</h3>
                      <div className="space-y-1.5 text-[10px]">
                        {[{l:'Crest Factor',v:'1.414',c:'text-[#00ff88]'},{l:'Form Factor',v:'1.111',c:'text-[#00ff88]'},{l:'K-Factor',v:'4.2',c:'text-[#ff8800]'},{l:'Telephone IF',v:'0.8%',c:'text-[#00bbff]'},{l:'DC Offset',v:'0.2%',c:'text-[#00ff88]'},{l:'Interharmonics',v:'0.5%',c:'text-[#00ff88]'},{l:'Subharmonics',v:'0.1%',c:'text-[#00ff88]'},{l:'Notch Depth',v:'3.2%',c:'text-[#ff8800]'},{l:'Notch Area',v:'12000 usV',c:'text-[#ff8800]'}].map(s=>(
                          <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+s.c}>{s.v}</span></div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* ═══ TAB 4: Transformer Analysis ═══ */}
              {activeTab === 4 && (
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
                  <div className="lg:col-span-3 space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Equivalent Circuit</h3>
                        <div className="bg-[#0a0f1a] rounded-lg p-2" style={{height:220}}>
                          <svg viewBox="0 0 400 200" className="w-full h-full">
                            <text x="30" y="20" fill="#666" fontSize="8" fontFamily="monospace">Primary</text>
                            <line x1="30" y1="50" x2="80" y2="50" stroke="#00bbff" strokeWidth="2" />
                            <text x="45" y="45" fill="#00bbff" fontSize="7" fontFamily="monospace">R1=0.5ohm</text>
                            <path d="M80,50 Q95,30 110,50 Q125,70 140,50" stroke="#00ff88" strokeWidth="2" fill="none" />
                            <text x="95" y="80" fill="#00ff88" fontSize="7" fontFamily="monospace">X1=2.1ohm</text>
                            <line x1="140" y1="50" x2="180" y2="50" stroke="#00bbff" strokeWidth="2" />
                            <line x1="180" y1="50" x2="180" y2="100" stroke="#ff8800" strokeWidth="1.5" />
                            <text x="155" y="130" fill="#ff8800" fontSize="7" fontFamily="monospace">Rc=5kohm</text>
                            <line x1="180" y1="100" x2="180" y2="150" stroke="#ff006e" strokeWidth="1.5" />
                            <text x="155" y="175" fill="#ff006e" fontSize="7" fontFamily="monospace">Xm=3kohm</text>
                            <line x1="180" y1="150" x2="180" y2="190" stroke="#333" strokeWidth="1.5" />
                            <circle cx="210" cy="50" r="18" fill="none" stroke="#00bbff" strokeWidth="1.5" />
                            <circle cx="240" cy="50" r="18" fill="none" stroke="#ff8800" strokeWidth="1.5" />
                            <text x="225" y="30" textAnchor="middle" fill="#666" fontSize="7" fontFamily="monospace">132kV/11kV</text>
                            <line x1="180" y1="50" x2="192" y2="50" stroke="#00bbff" strokeWidth="2" />
                            <line x1="258" y1="50" x2="300" y2="50" stroke="#ff8800" strokeWidth="2" />
                            <text x="300" y="20" fill="#666" fontSize="8" fontFamily="monospace">Secondary</text>
                            <path d="M300,50 Q315,30 330,50 Q345,70 360,50" stroke="#00ff88" strokeWidth="2" fill="none" />
                            <text x="315" y="80" fill="#00ff88" fontSize="7" fontFamily="monospace">X2=0.8ohm</text>
                            <line x1="360" y1="50" x2="390" y2="50" stroke="#ff8800" strokeWidth="2" />
                            <text x="365" y="45" fill="#ff8800" fontSize="7" fontFamily="monospace">R2=0.2ohm</text>
                          </svg>
                        </div>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Efficiency vs Load</h3>
                        <ResponsiveContainer width="100%" height={220}>
                          <AreaChart data={Array.from({length:20},(_,i)=>{const load=(i+1)*5;const coreLoss=0.5;const cuLoss=(load/100)*(load/100)*2.5;const eff=(load*1.2)/(load*1.2+coreLoss+cuLoss)*100;return{load,efficiency:Math.min(99,eff)};})}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                            <XAxis dataKey="load" tick={{fontSize:8,fill:'#6b7280'}} label={{value:'Load %',position:'bottom',fill:'#6b7280',fontSize:9}} />
                            <YAxis tick={{fontSize:8,fill:'#6b7280'}} domain={[80,100]} />
                            <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                            <Area type="monotone" dataKey="efficiency" stroke="#00ff88" fill="#00ff8815" dot={false} name="Efficiency %" />
                          </AreaChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-2">Oil Temperature & Gas Trending</h3>
                      <ResponsiveContainer width="100%" height={160}>
                        <LineChart data={Array.from({length:30},(_,i)=>({time:i+'h',oil_temp:xfmrTemp-5+Math.sin(i*0.3)*8+Math.random()*2,top_oil:xfmrTemp+Math.sin(i*0.2)*5,h2:15+Math.random()*10+i*0.3}))}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                          <XAxis dataKey="time" tick={{fontSize:8,fill:'#6b7280'}} />
                          <YAxis tick={{fontSize:8,fill:'#6b7280'}} />
                          <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                          <Line type="monotone" dataKey="oil_temp" stroke="#ff8800" dot={false} name="Oil Temp" />
                          <Line type="monotone" dataKey="top_oil" stroke="#ff006e" dot={false} name="Top Oil" />
                          <Line type="monotone" dataKey="h2" stroke="#00bbff" dot={false} name="H2 ppm" />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                  <div className="space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Thermometer className="w-3.5 h-3.5 text-[#ff8800]" /> Controls</h3>
                      <div className="space-y-3">
                        {[{label:'Load %',value:xfmrLoadPct,set:setXfmrLoadPct,min:0,max:120,step:1},{label:'Ambient Temp',value:xfmrTemp,set:setXfmrTemp,min:20,max:60,step:1}].map(s=>(
                          <div key={s.label}><div className="flex justify-between text-[10px] mb-1"><span className="text-gray-500">{s.label}</span><span className="text-white font-mono">{s.value.toFixed(0)}</span></div>
                          <input type="range" min={s.min} max={s.max} step={s.step} value={s.value} onChange={e=>s.set(+e.target.value)} className="w-full h-1 bg-[#1a1a2e] rounded-full appearance-none cursor-pointer accent-[#00ff88]" /></div>
                        ))}
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3">OC/SC Test Results</h3>
                      <div className="space-y-1.5 text-[10px]">
                        <div className="text-[#00bbff] font-semibold mb-1">Open Circuit</div>
                        {[{l:'Voc',v:'11,000 V'},{l:'Ioc',v:'2.1 A'},{l:'Poc',v:'45 kW'},{l:'Core Loss',v:'0.45%',c:'text-[#ff8800]'}].map(s=>(<div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+(s.c||'text-white')}>{s.v}</span></div>))}
                        <div className="text-[#ff8800] font-semibold mt-2 mb-1">Short Circuit</div>
                        {[{l:'Vsc',v:'660 V'},{l:'Isc',v:'1,310 A'},{l:'Psc',v:'28 kW'},{l:'Cu Loss',v:'1.12%',c:'text-[#ff006e]'}].map(s=>(<div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+(s.c||'text-white')}>{s.v}</span></div>))}
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3">Performance</h3>
                      <div className="space-y-1.5 text-[10px]">
                        {[{l:'Efficiency',v:(98.5+Math.sin(Date.now()/5000)*0.3).toFixed(2)+'%',c:'text-[#00ff88]'},{l:'Voltage Reg',v:(4.5+xfmrLoadPct*0.02).toFixed(2)+'%',c:'text-[#00bbff]'},{l:'Oil Temp',v:xfmrTemp.toFixed(1)+'C',c:xfmrTemp>80?'text-red-400':'text-[#ff8800]'},{l:'Winding Hot Spot',v:(xfmrTemp+18).toFixed(1)+'C',c:'text-[#ff006e]'},{l:'Tan Delta',v:(0.3+Math.random()*0.1).toFixed(3)+'%',c:'text-[#a855f7]'},{l:'Insulation Class',v:'F (155C)',c:'text-[#00ff88]'}].map(s=>(
                          <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+s.c}>{s.v}</span></div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* ═══ TAB 5: Protection Systems ═══ */}
              {activeTab === 5 && (
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
                  <div className="lg:col-span-3 space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2"><Shield className="w-3.5 h-3.5 text-[#00bbff]" /> Relay Coordination - Time-Current Curves</h3>
                      <ResponsiveContainer width="100%" height={300}>
                        <LineChart data={Array.from({length:50},(_,i)=>{const current=Math.pow(10,0.3+i*0.06);const entry:any={current:current.toFixed(0)};relayCurves.forEach(rc=>{const pt=rc.data.find(p=>p.i<=current)||rc.data[rc.data.length-1];entry[rc.name]=pt?pt.t:0.1;});return entry;})}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                          <XAxis dataKey="current" tick={{fontSize:7,fill:'#6b7280'}} label={{value:'Fault Current (A)',position:'bottom',fill:'#6b7280',fontSize:9}} />
                          <YAxis tick={{fontSize:8,fill:'#6b7280'}} label={{value:'Time (s)',angle:-90,position:'left',fill:'#6b7280',fontSize:9}} />
                          <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                          {relayCurves.map(rc=>(<Line key={rc.name} type="monotone" dataKey={rc.name} stroke={rc.color} dot={false} strokeWidth={2} />))}
                        </LineChart>
                      </ResponsiveContainer>
                      <div className="flex gap-4 mt-2 justify-center">
                        {relayCurves.map(rc=>(<div key={rc.name} className="flex items-center gap-1.5 text-[9px]"><div className="w-3 h-1 rounded" style={{backgroundColor:rc.color}} /><span className="text-gray-400">{rc.name}</span></div>))}
                      </div>
                    </div>
                    <div className="grid grid-cols-3 gap-4">
                      {[{zone:'Zone 1 - Generator',color:COLORS.neon,elements:['GEN-01','XF-01'],fault:'25 kA'},{zone:'Zone 2 - HV Bus',color:COLORS.blue,elements:['BUS-HV','CB1','CB2'],fault:'18 kA'},{zone:'Zone 3 - LV Feeder',color:COLORS.orange,elements:['XF-02','MTR-01','MTR-02'],fault:'12 kA'}].map(z=>(
                        <div key={z.zone} className="glass-panel rounded-xl p-4">
                          <div className="flex items-center gap-2 mb-2"><div className="w-3 h-3 rounded border-2" style={{borderColor:z.color,backgroundColor:z.color+'30'}} /><span className="text-[10px] font-semibold text-white">{z.zone}</span></div>
                          <div className="space-y-1 text-[9px]">
                            <div className="flex justify-between"><span className="text-gray-500">Status</span><span className="text-[#00ff88]">Protected</span></div>
                            <div className="flex justify-between"><span className="text-gray-500">Fault Level</span><span className="text-[#ff8800]">{z.fault}</span></div>
                            {z.elements.map(e=>(<div key={e} className="flex items-center gap-1.5 pl-2"><div className="w-1 h-1 rounded-full" style={{backgroundColor:z.color}} /><span className="text-gray-400">{e}</span></div>))}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                  <div className="space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Settings className="w-3.5 h-3.5 text-[#ff8800]" /> Settings</h3>
                      <div className="space-y-3">
                        {[{label:'Relay Pickup (xFLA)',value:relayPickup,set:setRelayPickup,min:0.8,max:3,step:0.1},{label:'Fault Current (A)',value:faultCurrent,set:setFaultCurrent,min:1000,max:25000,step:100}].map(s=>(
                          <div key={s.label}><div className="flex justify-between text-[10px] mb-1"><span className="text-gray-500">{s.label}</span><span className="text-white font-mono">{s.value}</span></div>
                          <input type="range" min={s.min} max={s.max} step={s.step} value={s.value} onChange={e=>s.set(+e.target.value)} className="w-full h-1 bg-[#1a1a2e] rounded-full appearance-none cursor-pointer accent-[#00ff88]" /></div>
                        ))}
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3">Breaker Status</h3>
                      <div className="space-y-2">
                        {sldComponents.filter(c=>c.type==='breaker').map(b=>(
                          <div key={b.id} className="flex items-center justify-between p-2 rounded bg-[#0a0f1a]">
                            <div className="flex items-center gap-2"><div className={'w-2.5 h-2.5 rounded-full '+(b.status==='closed'?'bg-[#00ff88]':'bg-red-400')} /><span className="text-[10px] text-white">{b.id}</span></div>
                            <div className="flex items-center gap-2"><span className="text-[9px] text-gray-500">{b.status==='closed'?'CLOSED':'OPEN'}</span><button className="text-[9px] px-2 py-0.5 rounded bg-[#1a1a2e] text-gray-400 hover:text-white">{b.status==='closed'?'Trip':'Close'}</button></div>
                          </div>
                        ))}
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3">Fault Calculation</h3>
                      <div className="space-y-1.5 text-[10px]">
                        {[{l:'3-Phase',v:faultCurrent+' A',c:'text-red-400'},{l:'L-G',v:(faultCurrent*0.8).toFixed(0)+' A',c:'text-[#ff8800]'},{l:'L-L',v:(faultCurrent*0.866).toFixed(0)+' A',c:'text-[#ff8800]'},{l:'L-L-G',v:(faultCurrent*0.75).toFixed(0)+' A',c:'text-[#ff8800]'}].map(s=>(
                          <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l} Fault</span><span className={'font-mono '+s.c}>{s.v}</span></div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* ═══ TAB 5b: Advanced Protection ═══ */}
              {activeTab === 5 && (
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-4 mt-4">
                  <div className="lg:col-span-3 space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2"><Shield className="w-3.5 h-3.5 text-[#00bbff]" /> Protection Device Settings Summary</h3>
                      <div className="overflow-auto">
                        <table className="w-full text-[9px]">
                          <thead><tr className="text-gray-500 border-b border-[#1a1a2e]">
                            <th className="text-left py-1 px-2">Device</th><th className="text-left py-1 px-2">Type</th><th className="text-left py-1 px-2">Pickup</th><th className="text-left py-1 px-2">Time Dial</th><th className="text-left py-1 px-2">Curve</th><th className="text-left py-1 px-2">Status</th><th className="text-left py-1 px-2">Last Test</th>
                          </tr></thead>
                          <tbody>
                            {[
                              {dev:'R1 - Generator',type:'Differential (87G)',pickup:'1.2 x FLA',td:'0.5',curve:'Instant.',status:'Armed',test:'2024-01-15'},
                              {dev:'R2 - HV Bus',type:'Overcurrent (51)',pickup:'1200 A',td:'5.0',curve:'Very Inverse',status:'Armed',test:'2024-01-10'},
                              {dev:'R3 - Feeder 1',type:'Overcurrent (50/51)',pickup:'800 A',td:'3.0',curve:'Normal Inverse',status:'Armed',test:'2024-01-08'},
                              {dev:'R4 - Feeder 2',type:'Earth Fault (50N)',pickup:'200 A',td:'2.0',curve:'Definite Time',status:'Armed',test:'2024-01-12'},
                              {dev:'R5 - Motor',type:'Thermal (49)',pickup:'125% FLA',td:'Class 20',curve:'Thermal',status:'Armed',test:'2024-01-14'},
                              {dev:'R6 - Transformer',type:'Buchholz (63)',pickup:'Gas accum.',td:'N/A',curve:'Mechanical',status:'Armed',test:'2024-01-05'},
                            ].map(r=>(
                              <tr key={r.dev} className="border-b border-[#1a1a2e]/50 hover:bg-[#1a1a2e]/30">
                                <td className="py-1 px-2 text-[#00bbff]">{r.dev}</td>
                                <td className="py-1 px-2 text-white">{r.type}</td>
                                <td className="py-1 px-2 text-gray-300">{r.pickup}</td>
                                <td className="py-1 px-2 text-gray-300">{r.td}</td>
                                <td className="py-1 px-2 text-gray-300">{r.curve}</td>
                                <td className="py-1 px-2 text-[#00ff88]">{r.status}</td>
                                <td className="py-1 px-2 text-gray-500">{r.test}</td>
                              </tr>))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Protection Coordination Study</h3>
                        <div className="bg-[#0a0f1a] rounded-lg p-3" style={{height:220}}>
                          <svg viewBox="0 0 400 200" className="w-full h-full">
                            <text x="10" y="15" fill="#666" fontSize="8" fontFamily="monospace">Coordination Diagram</text>
                            {/* Zones */}
                            <rect x="40" y="30" width="80" height="140" fill="#00ff8810" stroke="#00ff88" strokeWidth="1" strokeDasharray="3 3" />
                            <text x="80" y="180" textAnchor="middle" fill="#00ff88" fontSize="7" fontFamily="monospace">Zone 1</text>
                            <rect x="130" y="30" width="80" height="140" fill="#00bbff10" stroke="#00bbff" strokeWidth="1" strokeDasharray="3 3" />
                            <text x="170" y="180" textAnchor="middle" fill="#00bbff" fontSize="7" fontFamily="monospace">Zone 2</text>
                            <rect x="220" y="30" width="80" height="140" fill="#ff880010" stroke="#ff8800" strokeWidth="1" strokeDasharray="3 3" />
                            <text x="260" y="180" textAnchor="middle" fill="#ff8800" fontSize="7" fontFamily="monospace">Zone 3</text>
                            <rect x="310" y="30" width="70" height="140" fill="#ff006e10" stroke="#ff006e" strokeWidth="1" strokeDasharray="3 3" />
                            <text x="345" y="180" textAnchor="middle" fill="#ff006e" fontSize="7" fontFamily="monospace">Zone 4</text>
                            {/* Breaker symbols */}
                            {[80,170,260,345].map((x,i)=>(
                              <g key={i}><rect x={x-8} y={95} width={16} height={10} fill="none" stroke={['#00ff88','#00bbff','#ff8800','#ff006e'][i]} strokeWidth={1.5} />
                              <line x1={x-5} y1={100} x2={x+5} y2={95} stroke={['#00ff88','#00bbff','#ff8800','#ff006e'][i]} strokeWidth={1.5} /></g>))}
                            {/* Time labels */}
                            {[{x:80,t:'0.1s'},{x:170,t:'0.3s'},{x:260,t:'0.8s'},{x:345,t:'2.0s'}].map(l=>(
                              <text key={l.x} x={l.x} y={25} textAnchor="middle" fill="#666" fontSize="7" fontFamily="monospace">{l.t}</text>))}
                          </svg>
                        </div>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Event Log</h3>
                        <div className="space-y-1.5 max-h-[220px] overflow-auto">
                          {[
                            {time:'14:32:01',evt:'R3 pickup initiated - Phase A overcurrent',sev:'warning'},
                            {time:'14:32:01.120',evt:'R3 stage 1 - definite time started (0.3s)',sev:'info'},
                            {time:'14:32:01.420',evt:'CB-3 trip command issued',sev:'critical'},
                            {time:'14:32:01.445',evt:'CB-3 confirmed open - Arc extinguished',sev:'info'},
                            {time:'14:32:01.500',evt:'R3 reset - fault cleared',sev:'info'},
                            {time:'14:28:45',evt:'R1 check - no operation (below pickup)',sev:'info'},
                            {time:'14:15:22',evt:'Buchholz alarm - gas accumulation detected',sev:'warning'},
                            {time:'13:58:10',evt:'R2 self-test completed successfully',sev:'info'},
                            {time:'13:42:00',evt:'Capacitor bank CBnk switching - no trip',sev:'info'},
                          ].map((e,i)=>(
                            <div key={i} className={'p-1.5 rounded text-[9px] '+(e.sev==='critical'?'bg-red-500/10 border border-red-500/20':e.sev==='warning'?'bg-[#ff8800]/10 border border-[#ff8800]/20':'bg-[#1a1a2e]/50')}>
                              <div className="flex justify-between"><span className="text-gray-500">{e.time}</span><span className={e.sev==='critical'?'text-red-400':e.sev==='warning'?'text-[#ff8800]':'text-[#00bbff]'}>{e.sev.toUpperCase()}</span></div>
                              <p className="text-gray-300">{e.evt}</p>
                            </div>))}
                        </div>
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-2">Protection Scheme Overview</h3>
                      <div className="grid grid-cols-4 gap-3">
                        {[
                          {scheme:'Generator Differential',code:'87G',elements:['CT1','CT2'],zone:'Internal',speed:'Instantaneous',color:COLORS.neon},
                          {scheme:'Busbar Differential',code:'87B',elements:['CT3','CT4','CT5'],zone:'Bus HV',speed:'Instantaneous',color:COLORS.blue},
                          {scheme:'Transformer Overcurrent',code:'51T',elements:['CT6','PT1'],zone:'XF-01',speed:'0.3s',color:COLORS.orange},
                          {scheme:'Feeder Overcurrent',code:'51F',elements:['CT7','CT8'],zone:'Feeders',speed:'0.5-2.0s',color:COLORS.purple},
                        ].map(s=>(
                          <div key={s.scheme} className="bg-[#0a0f1a] rounded-lg p-3">
                            <div className="flex items-center gap-1.5 mb-1"><div className="w-2 h-2 rounded-full" style={{backgroundColor:s.color}} /><span className="text-[10px] font-semibold text-white">{s.scheme}</span></div>
                            <div className="text-[#00bbff] font-mono text-sm mb-1">{s.code}</div>
                            <div className="space-y-0.5 text-[9px] text-gray-500">
                              <div>Elements: {s.elements.join(', ')}</div>
                              <div>Zone: {s.zone}</div>
                              <div>Speed: {s.speed}</div>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                  <div className="space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Activity className="w-3.5 h-3.5 text-[#00ff88]" /> Protection Statistics</h3>
                      <div className="space-y-1.5 text-[10px]">
                        {[{l:'Total Operations',v:'1,247',c:'text-[#00bbff]'},{l:'Trip Events (YTD)',v:'23',c:'text-[#ff8800]'},{l:'False Trips',v:'1',c:'text-[#00ff88]'},{l:'Missed Trips',v:'0',c:'text-[#00ff88]'},{l:'Avg Clear Time',v:'85ms',c:'text-[#00bbff]'},{l:'Reliability',v:'99.99%',c:'text-[#00ff88]'},{l:'Last Full Test',v:'2024-01-15',c:'text-gray-400'},{l:'Next Scheduled',v:'2024-04-15',c:'text-gray-400'},{l:'CT Ratio',v:'2000/5A',c:'text-[#00bbff]'},{l:'VT Ratio',v:'132000/110V',c:'text-[#00bbff]'}].map(s=>(
                          <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+s.c}>{s.v}</span></div>
                        ))}
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3">IED Status</h3>
                      <div className="space-y-2">
                        {['SEL-421 (Gen)','SEL-787 (Xfmr)','SEL-751 (Bus)','SEL-351 (Feeder 1)','SEL-351 (Feeder 2)','SEL-700 (Motor)'].map((ied,i)=>(
                          <div key={i} className="flex items-center justify-between p-2 rounded bg-[#0a0f1a] text-[10px]">
                            <div className="flex items-center gap-2"><div className="w-2 h-2 rounded-full bg-[#00ff88]" /><span className="text-white">{ied}</span></div>
                            <div className="flex items-center gap-2"><span className="text-[#00ff88]">Online</span><span className="text-gray-500 text-[9px]">v7.{i+1}.{i*2}</span></div>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* ═══ TAB 6: Motor Drive Systems ═══ */}
              {activeTab === 6 && (
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
                  <div className="lg:col-span-3 space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">VFD PWM Output</h3>
                        <ResponsiveContainer width="100%" height={200}>
                          <LineChart data={Array.from({length:100},(_,i)=>{const t2=i*0.05;const carrier=Math.sin(t2*vfdFreq*2);const mod=Math.sin(t2*6);const pwm=carrier>mod?540:0;return{t:i,pwm,envelope:540*Math.abs(Math.sin(t2*vfdFreq))*0.8};})}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                            <XAxis dataKey="t" tick={{fontSize:8,fill:'#6b7280'}} />
                            <YAxis tick={{fontSize:8,fill:'#6b7280'}} domain={[0,600]} />
                            <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                            <Line type="monotone" dataKey="pwm" stroke="#00ff88" dot={false} strokeWidth={1} name="PWM" />
                            <Line type="monotone" dataKey="envelope" stroke="#ff8800" dot={false} strokeWidth={1.5} strokeDasharray="4 4" name="Envelope" />
                          </LineChart>
                        </ResponsiveContainer>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Torque-Speed</h3>
                        <ResponsiveContainer width="100%" height={200}>
                          <LineChart data={Array.from({length:50},(_,i)=>{const spd=i*30;const slip=Math.max(0.001,(1500-spd)/1500);const torque=350*2*slip/(slip*slip+0.04)*0.02;return{speed:spd,torque:Math.min(400,Math.max(0,torque)),rated:200};})}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                            <XAxis dataKey="speed" tick={{fontSize:8,fill:'#6b7280'}} />
                            <YAxis tick={{fontSize:8,fill:'#6b7280'}} />
                            <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                            <Line type="monotone" dataKey="torque" stroke="#ff8800" dot={false} strokeWidth={2} name="Torque" />
                            <Line type="monotone" dataKey="rated" stroke="#00ff88" dot={false} strokeWidth={1} strokeDasharray="4 4" name="Rated" />
                          </LineChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Acceleration Profile</h3>
                        <ResponsiveContainer width="100%" height={160}>
                          <AreaChart data={Array.from({length:50},(_,i)=>{const t2=i*0.2;const ramp=Math.min(1,t2/5);return{time:t2.toFixed(1)+'s',speed:ramp*driveSpeed,accel:Math.max(0,t2<5?120:0+Math.sin(t2*0.5)*5)};})}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                            <XAxis dataKey="time" tick={{fontSize:8,fill:'#6b7280'}} />
                            <YAxis tick={{fontSize:8,fill:'#6b7280'}} />
                            <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                            <Area type="monotone" dataKey="speed" stroke="#00ff88" fill="#00ff8815" dot={false} name="Speed" />
                            <Area type="monotone" dataKey="accel" stroke="#ff8800" fill="#ff880015" dot={false} name="Accel" />
                          </AreaChart>
                        </ResponsiveContainer>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Drive Efficiency Map</h3>
                        <ResponsiveContainer width="100%" height={160}>
                          <BarChart data={Array.from({length:10},(_,i)=>({load:(i+1)*10+'%',efficiency:85+i*1.2-(i>7?(i-7)*2:0)+Math.random(),regen:brakeMode==='regenerative'?70+i*1.5:0}))}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                            <XAxis dataKey="load" tick={{fontSize:8,fill:'#6b7280'}} />
                            <YAxis tick={{fontSize:8,fill:'#6b7280'}} domain={[60,100]} />
                            <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                            <Bar dataKey="efficiency" fill="#00ff88" radius={[2,2,0,0]} name="Drive Eff %" />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  </div>
                  <div className="space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Settings className="w-3.5 h-3.5 text-[#ff8800]" /> Drive Controls</h3>
                      <div className="space-y-3">
                        <div><div className="flex justify-between text-[10px] mb-1"><span className="text-gray-500">Target Speed (RPM)</span><span className="text-white font-mono">{driveSpeed}</span></div>
                        <input type="range" min={0} max={1500} step={10} value={driveSpeed} onChange={e=>setDriveSpeed(+e.target.value)} className="w-full h-1 bg-[#1a1a2e] rounded-full appearance-none cursor-pointer accent-[#00ff88]" /></div>
                        <div><div className="text-[10px] text-gray-500 mb-1.5">Braking Mode</div>
                        <div className="flex gap-1.5">{['regenerative','dynamic','coast'].map(mode=>(<button key={mode} onClick={()=>setBrakeMode(mode)} className={'flex-1 py-1.5 rounded text-[9px] transition-all '+(brakeMode===mode?'bg-[#00ff88]/15 text-[#00ff88] border border-[#00ff88]/30':'bg-[#1a1a2e] text-gray-500 hover:text-white')}>{mode.charAt(0).toUpperCase()+mode.slice(1)}</button>))}</div></div>
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3">Drive Status</h3>
                      <div className="space-y-1.5 text-[10px]">
                        {[{l:'Output Freq',v:(driveSpeed/30).toFixed(1)+' Hz',c:'text-[#00ff88]'},{l:'Output Voltage',v:(driveSpeed/30*8.3).toFixed(0)+' V',c:'text-[#00bbff]'},{l:'DC Bus',v:(540+Math.sin(Date.now()/800)*8).toFixed(1)+' V',c:'text-[#ff8800]'},{l:'Output Current',v:(loadMW*1000/(gridVoltage*1.732)).toFixed(1)+' A',c:'text-[#00ff88]'},{l:'Heatsink Temp',v:(42+driveSpeed*0.005+Math.random()*2).toFixed(1)+'C',c:'text-[#ff8800]'},{l:'Energy Saved',v:(driveSpeed*0.015).toFixed(1)+' kWh',c:'text-[#00ff88]'},{l:'Brake Resistor',v:brakeMode==='dynamic'?'Active':'Standby',c:brakeMode==='dynamic'?'text-[#ff006e]':'text-gray-500'},{l:'Regen Power',v:brakeMode==='regenerative'?(2.5+Math.random()).toFixed(1)+' kW':'0 kW',c:'text-[#00bbff]'}].map(s=>(
                          <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+s.c}>{s.v}</span></div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* ═══ TAB 7: Power Quality ═══ */}
              {activeTab === 7 && (
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
                  <div className="lg:col-span-3 space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2"><BarChart3 className="w-3.5 h-3.5 text-[#a855f7]" /> Harmonic Spectrum</h3>
                      <ResponsiveContainer width="100%" height={240}>
                        <BarChart data={harmonicData}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                          <XAxis dataKey="h" tick={{fontSize:8,fill:'#6b7280'}} label={{value:'Harmonic Order',position:'bottom',fill:'#6b7280',fontSize:9}} />
                          <YAxis tick={{fontSize:8,fill:'#6b7280'}} label={{value:'Magnitude %',angle:-90,position:'left',fill:'#6b7280',fontSize:9}} />
                          <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                          <Bar dataKey="mag" name="Magnitude">{harmonicData.map((entry,idx)=>(<Cell key={idx} fill={entry.mag>entry.limit?'#ff006e':entry.mag>entry.limit*0.7?'#ff8800':'#00ff88'} />))}</Bar>
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">THD Trend</h3>
                        <ResponsiveContainer width="100%" height={180}>
                          <AreaChart data={thdTrend}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                            <XAxis dataKey="time" tick={{fontSize:8,fill:'#6b7280'}} />
                            <YAxis tick={{fontSize:8,fill:'#6b7280'}} domain={[0,8]} />
                            <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                            <Area type="monotone" dataKey="value" stroke="#a855f7" fill="#a855f715" dot={false} name="THD %" />
                          </AreaChart>
                        </ResponsiveContainer>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Voltage Sag/Swell</h3>
                        <div className="space-y-2">
                          {Array.from({length:6},(_,i)=>{const v=gridVoltage+(Math.random()-0.5)*30;const type=v<gridVoltage*0.9?'sag':v>gridVoltage*1.1?'swell':'normal';return(
                            <div key={i} className={'flex items-center justify-between p-2 rounded text-[10px] '+(type==='sag'?'bg-red-500/10 border border-red-500/20':type==='swell'?'bg-[#ff8800]/10 border border-[#ff8800]/20':'bg-[#1a1a2e]/50')}>
                              <div className="flex items-center gap-2"><div className={'w-1.5 h-1.5 rounded-full '+(type==='sag'?'bg-red-400':type==='swell'?'bg-[#ff8800]':'bg-[#00ff88]')} /><span className="text-gray-400">Phase {['A','B','C'][i%3]}</span></div>
                              <span className={'font-mono '+(type==='sag'?'text-red-400':type==='swell'?'text-[#ff8800]':'text-[#00ff88]')}>{v.toFixed(1)}V</span>
                              <span className={'text-[9px] '+(type==='sag'?'text-red-400':type==='swell'?'text-[#ff8800]':'text-gray-500')}>{type.toUpperCase()}</span>
                            </div>);})}
                        </div>
                      </div>
                    </div>
                  </div>
                  <div className="space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3">PQ Index</h3>
                      <div className="space-y-3">
                        {[{label:'PQ Index',value:92+Math.random()*5,max:100,color:COLORS.neon,unit:'/100'},{label:'THD Voltage',value:2.5+Math.sin(Date.now()/3000)*0.8,max:8,color:COLORS.purple,unit:'%'},{label:'Flicker Pst',value:0.3+Math.random()*0.2,max:1,color:COLORS.orange,unit:''},{label:'Unbalance',value:1.2+Math.random()*0.5,max:3,color:COLORS.blue,unit:'%'}].map(m=>(
                          <div key={m.label}><div className="flex justify-between text-[10px] mb-1"><span className="text-gray-500">{m.label}</span><span className="font-mono" style={{color:m.color}}>{m.value.toFixed(2)}{m.unit}</span></div>
                          <div className="w-full h-1.5 bg-[#1a1a2e] rounded-full overflow-hidden"><div className="h-full rounded-full transition-all duration-500" style={{width:(m.value/m.max*100)+'%',backgroundColor:m.color}} /></div></div>
                        ))}
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Check className="w-3.5 h-3.5 text-[#00ff88]" /> Compliance</h3>
                      <div className="space-y-2">
                        {[{std:'IEEE 519-2014',param:'THD < 5%',status:'pass'},{std:'IEC 61000-4-7',param:'Harmonics',status:'pass'},{std:'IEC 61000-4-30',param:'PQ Measurement',status:'pass'},{std:'EN 50160',param:'Voltage Range',status:'pass'},{std:'IEEE 1159',param:'Flicker Pst<1',status:'pass'}].map(c=>(
                          <div key={c.std} className="flex items-center justify-between p-2 rounded bg-[#0a0f1a] text-[10px]">
                            <div><div className="text-white">{c.std}</div><div className="text-gray-500">{c.param}</div></div>
                            <div className={'flex items-center gap-1 '+(c.status==='pass'?'text-[#00ff88]':'text-red-400')}>{c.status==='pass'?<Check className="w-3 h-3" />:<X className="w-3 h-3" />}{c.status==='pass'?'PASS':'FAIL'}</div>
                          </div>))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* ═══ TAB 8: Renewable Energy ═══ */}
              {activeTab === 8 && (
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
                  <div className="lg:col-span-3 space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2"><Sun className="w-3.5 h-3.5 text-[#ff8800]" /> Solar I-V & P-V Curve</h3>
                        <ResponsiveContainer width="100%" height={220}>
                          <LineChart data={Array.from({length:40},(_,i)=>{const v=i*0.5+0.5;const iMax=solarIrr/100*8.5;const current=Math.max(0,iMax*(1-Math.exp((v-30)/2.5)));return{voltage:v,current,power:v*current};})}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                            <XAxis dataKey="voltage" tick={{fontSize:8,fill:'#6b7280'}} label={{value:'V',position:'bottom',fill:'#6b7280',fontSize:9}} />
                            <YAxis tick={{fontSize:8,fill:'#6b7280'}} />
                            <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                            <Line type="monotone" dataKey="current" stroke="#ff8800" dot={false} strokeWidth={2} name="I (A)" />
                            <Line type="monotone" dataKey="power" stroke="#00ff88" dot={false} strokeWidth={2} name="P (W)" />
                          </LineChart>
                        </ResponsiveContainer>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2"><Wind className="w-3.5 h-3.5 text-[#00bbff]" /> Wind Power Curve</h3>
                        <ResponsiveContainer width="100%" height={220}>
                          <AreaChart data={Array.from({length:40},(_,i)=>{const ws=i+1;const power=ws<4?0:ws<12?2000*Math.pow((ws-4)/8,3):ws<25?2000:0;return{speed:ws,power};})}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                            <XAxis dataKey="speed" tick={{fontSize:8,fill:'#6b7280'}} label={{value:'m/s',position:'bottom',fill:'#6b7280',fontSize:9}} />
                            <YAxis tick={{fontSize:8,fill:'#6b7280'}} />
                            <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                            <Area type="monotone" dataKey="power" stroke="#00bbff" fill="#00bbff15" dot={false} name="Power (kW)" />
                          </AreaChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Battery SOC Cycle</h3>
                        <ResponsiveContainer width="100%" height={160}>
                          <AreaChart data={Array.from({length:48},(_,i)=>({time:i+'h',soc:Math.max(10,Math.min(100,batterySOC+Math.sin(i*0.3)*20+(i>20&&i<35?-i*2:i>35?i*1.5:0)))}))}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                            <XAxis dataKey="time" tick={{fontSize:8,fill:'#6b7280'}} />
                            <YAxis tick={{fontSize:8,fill:'#6b7280'}} />
                            <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                            <Area type="monotone" dataKey="soc" stroke="#00ff88" fill="#00ff8815" dot={false} name="SOC %" />
                          </AreaChart>
                        </ResponsiveContainer>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Energy Forecast</h3>
                        <ResponsiveContainer width="100%" height={160}>
                          <BarChart data={energyForecast.slice(0,24)}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                            <XAxis dataKey="hour" tick={{fontSize:8,fill:'#6b7280'}} />
                            <YAxis tick={{fontSize:8,fill:'#6b7280'}} />
                            <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                            <Bar dataKey="solar" stackId="a" fill="#ff8800" name="Solar" />
                            <Bar dataKey="wind" stackId="a" fill="#00bbff" name="Wind" radius={[2,2,0,0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  </div>
                  <div className="space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Settings className="w-3.5 h-3.5 text-[#ff8800]" /> Controls</h3>
                      <div className="space-y-3">
                        {[{label:'Solar Irradiance (W/m2)',value:solarIrr,set:setSolarIrr,min:0,max:1200,step:10},{label:'Wind Speed (m/s)',value:windSpeed,set:setWindSpeed,min:0,max:30,step:0.5},{label:'Battery SOC (%)',value:batterySOC,set:setBatterySOC,min:0,max:100,step:1}].map(s=>(
                          <div key={s.label}><div className="flex justify-between text-[10px] mb-1"><span className="text-gray-500">{s.label}</span><span className="text-white font-mono">{s.value}</span></div>
                          <input type="range" min={s.min} max={s.max} step={s.step} value={s.value} onChange={e=>s.set(+e.target.value)} className="w-full h-1 bg-[#1a1a2e] rounded-full appearance-none cursor-pointer accent-[#00ff88]" /></div>
                        ))}
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3">Generation Summary</h3>
                      <div className="space-y-1.5 text-[10px]">
                        {[{l:'Solar Output',v:(solarIrr*0.18*0.01).toFixed(2)+' MW',c:'text-[#ff8800]'},{l:'Wind Output',v:(windSpeed>4?Math.min(2,2*Math.pow((windSpeed-4)/8,3)).toFixed(2):'0.00')+' MW',c:'text-[#00bbff]'},{l:'Battery SOC',v:batterySOC.toFixed(0)+'%',c:batterySOC<20?'text-red-400':'text-[#00ff88]'},{l:'Grid Export',v:Math.max(0,solarIrr*0.0018+(windSpeed>4?2*Math.pow((windSpeed-4)/8,3):0)-loadMW).toFixed(2)+' MW',c:'text-[#00ff88]'},{l:'Inverter Eff',v:(97.5+Math.random()*0.5).toFixed(1)+'%',c:'text-[#00ff88]'},{l:'MPPT Status',v:'TRACKING',c:'text-[#00ff88]'}].map(s=>(
                          <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+s.c}>{s.v}</span></div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* ═══ TAB 9: PLC Programming ═══ */}
              {activeTab === 9 && (
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
                  <div className="lg:col-span-3 space-y-4">
                    <div className="glass-panel rounded-xl p-2">
                      <canvas ref={plcCanvasRef} className="w-full rounded-lg" style={{height:'380px'}} />
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Timer & Counter Blocks</h3>
                        <div className="space-y-2">
                          {[{tag:'T4:0',type:'TON',preset:'5000ms',acc:(Math.random()*5000).toFixed(0)+'ms',done:Math.random()>0.5},{tag:'T4:1',type:'TOF',preset:'2000ms',acc:(Math.random()*2000).toFixed(0)+'ms',done:Math.random()>0.3},{tag:'C5:0',type:'CTU',preset:'100',acc:Math.floor(Math.random()*100)+'',done:Math.random()>0.7},{tag:'C5:1',type:'CTD',preset:'50',acc:Math.floor(Math.random()*50)+'',done:false}].map(b=>(
                            <div key={b.tag} className="flex items-center justify-between p-2 rounded bg-[#0a0f1a] text-[10px]">
                              <div className="flex items-center gap-2"><span className="text-[#00bbff] font-bold">{b.tag}</span><span className="text-gray-500">{b.type}</span></div>
                              <div className="flex items-center gap-3"><span className="text-gray-400">P:{b.preset}</span><span className="text-white">A:{b.acc}</span><div className={'w-2 h-2 rounded-full '+(b.done?'bg-[#00ff88]':'bg-[#333]')} /></div>
                            </div>))}
                        </div>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Tag Database</h3>
                        <div className="overflow-auto max-h-[200px]">
                          <table className="w-full text-[9px]">
                            <thead><tr className="text-gray-500 border-b border-[#1a1a2e]"><th className="text-left py-1 px-2">Tag</th><th className="text-left py-1 px-2">Type</th><th className="text-left py-1 px-2">Value</th><th className="text-left py-1 px-2">Status</th></tr></thead>
                            <tbody>
                              {[{tag:'START_PB',type:'BOOL',val:isRunning?'1':'0'},{tag:'MOTOR_SPEED',type:'INT',val:motorRPM+''},{tag:'PRESSURE_AI',type:'REAL',val:setpointPressure.toFixed(2)},{tag:'TANK_LEVEL',type:'REAL',val:tankLevel.toFixed(1)+'%'},{tag:'TEMP_01',type:'REAL',val:xfmrTemp.toFixed(1)+'C'},{tag:'FLOW_RATE',type:'REAL',val:(pumpSpeed*0.15).toFixed(1)+' L/m'},{tag:'ALARM_01',type:'BOOL',val:'0'},{tag:'FAULT_CODE',type:'INT',val:'0'},{tag:'RUN_HOURS',type:'DINT',val:'12,847'},{tag:'PROD_COUNT',type:'DINT',val:'45,231'}].map(t=>(
                                <tr key={t.tag} className="border-b border-[#1a1a2e]/50 hover:bg-[#1a1a2e]/30"><td className="py-1 px-2 text-[#00bbff]">{t.tag}</td><td className="py-1 px-2 text-gray-500">{t.type}</td><td className="py-1 px-2 text-white font-mono">{t.val}</td><td className="py-1 px-2"><div className="w-1.5 h-1.5 rounded-full bg-[#00ff88]" /></td></tr>))}
                            </tbody>
                          </table>
                        </div>
                      </div>
                    </div>
                  </div>
                  <div className="space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Terminal className="w-3.5 h-3.5 text-[#00ff88]" /> I/O Status</h3>
                      <div className="space-y-2">
                        <div className="text-[9px] text-[#00bbff] font-semibold">Digital Inputs</div>
                        {Array.from({length:8},(_,i)=>(<div key={'DI'+i} className="flex items-center justify-between text-[10px]"><span className="text-gray-500">I:0/{i}</span><div className={'w-3 h-3 rounded-sm '+(Math.random()>0.5?'bg-[#00ff88]':'bg-[#1a1a2e]')+' border border-[#333]'} /></div>))}
                        <div className="text-[9px] text-[#ff8800] font-semibold mt-2">Digital Outputs</div>
                        {Array.from({length:8},(_,i)=>(<div key={'DO'+i} className="flex items-center justify-between text-[10px]"><span className="text-gray-500">O:0/{i}</span><div className={'w-3 h-3 rounded-sm '+(i<3&&isRunning?'bg-[#ff8800]':'bg-[#1a1a2e]')+' border border-[#333]'} /></div>))}
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3">PLC Status</h3>
                      <div className="space-y-1.5 text-[10px]">
                        {[{l:'Mode',v:isRunning?'RUN':'STOP',c:isRunning?'text-[#00ff88]':'text-red-400'},{l:'Scan Time',v:(2+Math.sin(Date.now()/1000)*0.3).toFixed(1)+' ms',c:'text-[#00bbff]'},{l:'Program',v:'MAIN_v3.2',c:'text-white'},{l:'Memory Used',v:'34%',c:'text-[#ff8800]'},{l:'Uptime',v:'847h 23m',c:'text-[#00ff88]'}].map(s=>(
                          <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+s.c}>{s.v}</span></div>))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* ═══ TAB 10: SCADA Dashboard ═══ */}
              {activeTab === 10 && (
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
                  <div className="lg:col-span-3 space-y-4">
                    <div className="glass-panel rounded-xl p-2">
                      <canvas ref={scadaCanvasRef} className="w-full rounded-lg" style={{height:'350px'}} />
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Trend Charts</h3>
                        <ResponsiveContainer width="100%" height={160}>
                          <LineChart data={Array.from({length:30},(_,i)=>({time:i+'s',level:tankLevel+Math.sin(i*0.3)*3,pressure:setpointPressure+Math.sin(i*0.5)*0.2,flow:pumpSpeed*0.15+Math.sin(i*0.7)*2}))}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                            <XAxis dataKey="time" tick={{fontSize:8,fill:'#6b7280'}} />
                            <YAxis tick={{fontSize:8,fill:'#6b7280'}} />
                            <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                            <Line type="monotone" dataKey="level" stroke="#00bbff" dot={false} name="Level %" />
                            <Line type="monotone" dataKey="pressure" stroke="#ff8800" dot={false} name="Pressure" />
                            <Line type="monotone" dataKey="flow" stroke="#00ff88" dot={false} name="Flow" />
                          </LineChart>
                        </ResponsiveContainer>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Alarm List</h3>
                        <div className="space-y-1.5 max-h-[160px] overflow-auto">
                          {alarms.slice(0,6).map(a=>(
                            <div key={a.id} className={'p-2 rounded text-[10px] '+(a.sev==='critical'?'bg-red-500/10 border border-red-500/20':a.sev==='warning'?'bg-[#ff8800]/10 border border-[#ff8800]/20':'bg-[#1a1a2e]/50')}>
                              <div className="flex items-center justify-between"><div className="flex items-center gap-1.5">{a.sev==='critical'&&<Flame className="w-3 h-3 text-red-40" />}{a.sev==='warning'&&<AlertTriangle className="w-3 h-3 text-[#ff8800]" />}{a.sev==='info'&&<Info className="w-3 h-3 text-[#00bbff]" />}<span className="text-gray-400">{a.time}</span></div><span className={a.ack?'text-gray-600':a.sev==='critical'?'text-red-400':'text-[#ff8800]'}>{a.ack?'ACK':'ACTIVE'}</span></div>
                              <p className="text-gray-300 mt-0.5">{a.msg}</p>
                            </div>))}
                        </div>
                      </div>
                    </div>
                  </div>
                  <div className="space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Settings className="w-3.5 h-3.5 text-[#ff8800]" /> Setpoints</h3>
                      <div className="space-y-3">
                        {[{label:'Tank Level SP (%)',value:tankLevel,set:setTankLevel,min:0,max:100,step:1},{label:'Pump Speed (RPM)',value:pumpSpeed,set:setPumpSpeed,min:0,max:3000,step:10},{label:'Pressure SP (bar)',value:setpointPressure,set:setSetpointPressure,min:0,max:10,step:0.1}].map(s=>(
                          <div key={s.label}><div className="flex justify-between text-[10px] mb-1"><span className="text-gray-500">{s.label}</span><span className="text-white font-mono">{typeof s.value==='number'&&s.value%1!==0?s.value.toFixed(1):s.value}</span></div>
                          <input type="range" min={s.min} max={s.max} step={s.step} value={s.value} onChange={e=>s.set(+e.target.value)} className="w-full h-1 bg-[#1a1a2e] rounded-full appearance-none cursor-pointer accent-[#00ff88]" /></div>))}
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Activity className="w-3.5 h-3.5 text-[#00ff88]" /> Process Values</h3>
                      <div className="space-y-1.5 text-[10px]">
                        {[{l:'Tank Level',v:tankLevel.toFixed(1)+'%',c:'text-[#00bbff]'},{l:'Pressure',v:setpointPressure.toFixed(2)+' bar',c:'text-[#ff8800]'},{l:'Flow Rate',v:(pumpSpeed*0.15).toFixed(1)+' L/min',c:'text-[#00ff88]'},{l:'Temperature',v:(35+Math.sin(Date.now()/5000)*3).toFixed(1)+'C',c:'text-[#ff006e]'},{l:'Pump Status',v:isRunning?'RUNNING':'STOPPED',c:isRunning?'text-[#00ff88]':'text-red-400'},{l:'Valve Position',v:'75%',c:'text-[#00bbff]'}].map(s=>(
                          <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+s.c}>{s.v}</span></div>))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* ═══ TAB 11: AI Electrical Agent ═══ */}
              {activeTab === 11 && (
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
                  <div className="lg:col-span-3 space-y-4">
                    <div className="grid grid-cols-3 gap-4">
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><AlertTriangle className="w-3.5 h-3.5 text-[#ff8800]" /> Fault Prediction</h3>
                        <div className="space-y-2">
                          {[{eq:'Motor M2 Bearing',prob:82,time:'72h',action:'Replace bearing'},{eq:'T3 Insulation',prob:45,time:'30d',action:'Hipot test'},{eq:'Cap Bank C1',prob:28,time:'90d',action:'ESR check'}].map(item=>(
                            <div key={item.eq} className="p-2 rounded bg-[#0a0f1a] text-[10px]">
                              <div className="flex justify-between"><span className="text-white">{item.eq}</span><span className={item.prob>60?'text-red-400':item.prob>30?'text-[#ff8800]':'text-[#00ff88]'}>{item.prob}%</span></div>
                              <div className="w-full h-1 bg-[#1a1a2e] rounded-full mt-1 overflow-hidden"><div className="h-full rounded-full" style={{width:item.prob+'%',backgroundColor:item.prob>60?'#ff006e':item.prob>30?'#ff8800':'#00ff88'}} /></div>
                              <div className="flex justify-between mt-1 text-[9px] text-gray-500"><span>{item.time}</span><span>{item.action}</span></div>
                            </div>))}
                        </div>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Zap className="w-3.5 h-3.5 text-[#00ff88]" /> Energy Optimization</h3>
                        <div className="space-y-2">
                          {[{title:'PF Correction',savings:'$1,200/mo',action:'Add 3 cap steps'},{title:'Load Shifting',savings:'18% demand',action:'Shift 4MW off-peak'},{title:'VFD Optimize',savings:'8% energy',action:'Reduce speed margin'}].map(item=>(
                            <div key={item.title} className="p-2 rounded bg-[#0a0f1a] text-[10px]">
                              <div className="text-white font-semibold">{item.title}</div>
                              <div className="flex justify-between mt-1"><span className="text-[#00ff88]">{item.savings}</span><span className="text-gray-500">{item.action}</span></div>
                            </div>))}
                        </div>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Activity className="w-3.5 h-3.5 text-[#00bbff]" /> Equipment Health</h3>
                        <div className="space-y-2">
                          {[{eq:'GEN-01',health:94,trend:'stable'},{eq:'XF-01',health:91,trend:'stable'},{eq:'XF-03',health:72,trend:'declining'},{eq:'MTR-01',health:96,trend:'stable'},{eq:'MTR-02',health:81,trend:'declining'}].map(item=>(
                            <div key={item.eq} className="flex items-center gap-2 text-[10px]">
                              <span className="text-gray-400 w-14">{item.eq}</span>
                              <div className="flex-1 h-1.5 bg-[#1a1a2e] rounded-full overflow-hidden"><div className="h-full rounded-full transition-all" style={{width:item.health+'%',backgroundColor:item.health>90?'#00ff88':item.health>75?'#ff8800':'#ff006e'}} /></div>
                              <span className="w-8 text-right font-mono" style={{color:item.health>90?'#00ff88':item.health>75?'#ff8800':'#ff006e'}}>{item.health}%</span>
                              <span className={'w-14 text-right text-[9px] '+(item.trend==='stable'?'text-[#00ff88]':'text-[#ff8800]')}>{item.trend}</span>
                            </div>))}
                        </div>
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><MessageSquare className="w-3.5 h-3.5 text-[#a855f7]" /> Agent Chat</h3>
                      <div className="bg-[#0a0f1a] rounded-lg p-3 max-h-[200px] overflow-auto space-y-2 mb-3">
                        {chatHistory.map((msg,i)=>(
                          <div key={i} className={'flex '+(msg.role==='user'?'justify-end':'justify-start')}>
                            <div className={'max-w-[80%] p-2 rounded-lg text-[10px] '+(msg.role==='user'?'bg-[#00bbff]/15 text-[#00bbff]':'bg-[#a855f7]/10 text-gray-300')}>
                              <div className="text-[8px] text-gray-500 mb-0.5">{msg.role==='agent'?'AI Agent':'You'} | {msg.time}</div>
                              {msg.text}
                            </div>
                          </div>))}
                      </div>
                      <div className="flex gap-2">
                        <input value={chatInput} onChange={e=>setChatInput(e.target.value)} onKeyDown={e=>e.key==='Enter'&&sendChat()} placeholder="Ask the AI agent..." className="flex-1 bg-[#0a0f1a] border border-[#1a1a2e] rounded-lg px-3 py-2 text-[11px] text-white placeholder-gray-600 focus:border-[#a855f7] focus:outline-none" />
                        <button onClick={sendChat} className="px-4 py-2 rounded-lg bg-[#a855f7]/15 text-[#a855f7] text-[11px] hover:bg-[#a855f7]/25 transition-colors">Send</button>
                      </div>
                    </div>
                  </div>
                  <div className="space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3">System Recommendations</h3>
                      <div className="space-y-2 text-[10px]">
                        {['Schedule M2 bearing replacement within 72 hours','Add detuning reactor to prevent capacitor resonance','Shift 4MW load to off-peak for demand reduction','Schedule T3 insulation testing','Optimize VFD speed setpoints for energy savings'].map((rec,i)=>(
                          <div key={i} className="flex items-start gap-2 p-2 rounded bg-[#0a0f1a]">
                            <div className="w-4 h-4 rounded-full bg-[#a855f7]/20 flex items-center justify-center flex-shrink-0 mt-0.5"><span className="text-[8px] text-[#a855f7]">{i+1}</span></div>
                            <span className="text-gray-300">{rec}</span>
                          </div>))}
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3">Anomaly Detection</h3>
                      <div className="space-y-2 text-[10px]">
                        {[{type:'Voltage',desc:'HV bus dip -4.2%',sev:'warning'},{type:'Vibration',desc:'M2 bearing elevated',sev:'warning'},{type:'Temperature',desc:'T3 oil temp high',sev:'critical'},{type:'Harmonic',desc:'THD exceeding limit',sev:'critical'},{type:'Efficiency',desc:'M2 efficiency declining',sev:'info'}].map((a,i)=>(
                          <div key={i} className={'p-2 rounded text-[10px] '+(a.sev==='critical'?'bg-red-500/10 border border-red-500/20':a.sev==='warning'?'bg-[#ff8800]/10 border border-[#ff8800]/20':'bg-[#1a1a2e]/50')}>
                            <div className="flex justify-between"><span className="text-white font-semibold">{a.type}</span><span className={a.sev==='critical'?'text-red-400':a.sev==='warning'?'text-[#ff8800]':'text-[#00bbff]'}>{a.sev.toUpperCase()}</span></div>
                            <p className="text-gray-400">{a.desc}</p>
                          </div>))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* ═══ TAB 12: Cable Sizing ═══ */}
              {activeTab === 12 && (
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
                  <div className="lg:col-span-3 space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2"><Calculator className="w-3.5 h-3.5 text-[#00bbff]" /> Cable Sizing Calculator</h3>
                        <div className="bg-[#0a0f1a] rounded-lg p-4 space-y-4">
                          <div className="grid grid-cols-2 gap-3">
                            {[{label:'Current (A)',value:cableCurrent,set:setCableCurrent,min:10,max:500,step:5},{label:'Length (m)',value:cableLen,set:setCableLen,min:1,max:500,step:1}].map(s=>(
                              <div key={s.label}><div className="flex justify-between text-[10px] mb-1"><span className="text-gray-500">{s.label}</span><span className="text-white font-mono">{s.value}</span></div>
                              <input type="range" min={s.min} max={s.max} step={s.step} value={s.value} onChange={e=>s.set(+e.target.value)} className="w-full h-1 bg-[#1a1a2e] rounded-full appearance-none cursor-pointer accent-[#00ff88]" /></div>))}
                            <div><div className="text-[10px] text-gray-500 mb-1">System Voltage</div><div className="text-white font-mono text-sm">{gridVoltage}V 3-phase</div></div>
                            <div><div className="text-[10px] text-gray-500 mb-1">Power Factor</div><div className="text-white font-mono text-sm">{powerFactor.toFixed(2)}</div></div>
                          </div>
                          <div className="border-t border-[#1a1a2e] pt-3">
                            <h4 className="text-[10px] text-[#00ff88] font-semibold mb-2">Recommended Cable</h4>
                            <div className="grid grid-cols-3 gap-3">
                              {[{l:'Cable Size',v:cableSize+' mm2',c:'text-[#00ff88]'},{l:'Voltage Drop',v:(cableCurrent*cableLen*1.732*0.018/(gridVoltage*1000)*100).toFixed(2)+'%',c:'text-[#00bbff]'},{l:'VD at Load',v:(gridVoltage*(1-cableCurrent*cableLen*1.732*0.018/(gridVoltage*1000))).toFixed(1)+'V',c:'text-[#ff8800]'}].map(s=>(
                                <div key={s.l} className="text-center"><div className={'text-sm font-bold font-mono '+s.c}>{s.v}</div><div className="text-[9px] text-gray-500 mt-1">{s.l}</div></div>))}
                            </div>
                          </div>
                        </div>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2">Voltage Drop vs Distance</h3>
                        <ResponsiveContainer width="100%" height={280}>
                          <AreaChart data={Array.from({length:50},(_,i)=>{const d=(i+1)*10;const vd=cableCurrent*d*1.732*0.018/(gridVoltage*1000)*100;return{distance:d,vdrop:Math.min(10,vd)};})}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e" />
                            <XAxis dataKey="distance" tick={{fontSize:8,fill:'#6b7280'}} label={{value:'Distance (m)',position:'bottom',fill:'#6b7280',fontSize:9}} />
                            <YAxis tick={{fontSize:8,fill:'#6b7280'}} domain={[0,10]} label={{value:'VD %',angle:-90,position:'left',fill:'#6b7280',fontSize:9}} />
                            <ReTip contentStyle={{background:'#0d1117',border:'1px solid #1a1a2e',borderRadius:8,fontSize:10}} />
                            <Area type="monotone" dataKey="vdrop" stroke="#ff8800" fill="#ff880015" dot={false} name="Voltage Drop %" />
                          </AreaChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-2">Current Capacity & Derating Table</h3>
                      <div className="overflow-auto">
                        <table className="w-full text-[9px]">
                          <thead><tr className="text-gray-500 border-b border-[#1a1a2e]">
                            <th className="text-left py-1 px-2">Size (mm2)</th><th className="text-left py-1 px-2">Ampacity (A)</th><th className="text-left py-1 px-2">Derated (A)</th><th className="text-left py-1 px-2">R (ohm/km)</th><th className="text-left py-1 px-2">X (ohm/km)</th><th className="text-left py-1 px-2">Weight (kg/m)</th><th className="text-left py-1 px-2">Status</th>
                          </tr></thead>
                          <tbody>
                            {[{s:'50',a:200,r:0.443,x:0.088,w:0.66},{s:'70',a:255,r:0.320,x:0.083,w:0.89},{s:'95',a:310,r:0.240,x:0.080,w:1.17},{s:'120',a:355,r:0.189,x:0.078,w:1.44},{s:'150',a:405,r:0.153,x:0.077,w:1.78},{s:'185',a:460,r:0.124,x:0.076,w:2.17},{s:'240',a:535,r:0.097,x:0.075,w:2.75},{s:'300',a:610,r:0.077,x:0.074,w:3.39}].map(c=>(
                              <tr key={c.s} className="border-b border-[#1a1a2e]/50 hover:bg-[#1a1a2e]/30">
                                <td className="py-1 px-2 text-[#00bbff]">{c.s} mm2</td>
                                <td className="py-1 px-2 text-white">{c.a} A</td>
                                <td className="py-1 px-2 text-white">{(c.a*0.85).toFixed(0)} A</td>
                                <td className="py-1 px-2 text-gray-400">{c.r}</td>
                                <td className="py-1 px-2 text-gray-400">{c.x}</td>
                                <td className="py-1 px-2 text-gray-400">{c.w}</td>
                                <td className="py-1 px-2"><span className={c.a>=cableCurrent?'text-[#00ff88]':'text-gray-600'}>{c.a>=cableCurrent?'OK':'-'}</span></td>
                              </tr>))}
                          </tbody>
                        </table>
                      </div>
                    </div>
                  </div>
                  <div className="space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Settings className="w-3.5 h-3.5 text-[#ff8800]" /> Installation Method</h3>
                      <div className="space-y-2">
                        {[{m:'Direct Burial',factor:0.85,desc:'Underground in conduit'},{m:'Tray Mounted',factor:0.92,desc:'Open cable tray'},{m:'Conduit',factor:0.80,desc:'In PVC conduit'},{m:'Free Air',factor:1.0,desc:'Direct air exposure'},{m:'Wall Mount',factor:0.95,desc:'Clipped to surface'}].map(inst=>(
                          <div key={inst.m} className="p-2 rounded bg-[#0a0f1a] text-[10px]">
                            <div className="flex justify-between"><span className="text-white">{inst.m}</span><span className="text-[#00bbff]">×{inst.factor}</span></div>
                            <div className="text-gray-500 text-[9px]">{inst.desc}</div>
                          </div>))}
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3">Conduit Fill</h3>
                      <div className="space-y-3">
                        {[{size:'50mm',fill:65,cables:3},{size:'63mm',fill:42,cables:3},{size:'75mm',fill:28,cables:3}].map(c=>(
                          <div key={c.size}>
                            <div className="flex justify-between text-[10px] mb-1"><span className="text-gray-500">{c.size} Conduit ({c.cables} cables)</span><span className={c.fill>40?'text-[#ff8800]':'text-[#00ff88]'}>{c.fill}%</span></div>
                            <div className="w-full h-2 bg-[#1a1a2e] rounded-full overflow-hidden"><div className="h-full rounded-full transition-all" style={{width:c.fill+'%',backgroundColor:c.fill>40?'#ff8800':'#00ff88'}} /></div>
                          </div>))}
                        <div className="text-[9px] text-gray-500 mt-1">Maximum fill: 40% (single cable), 35% (multi-cable)</div>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* ═══ TAB 13: Substation Design ═══ */}
              {activeTab === 13 && (
                <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
                  <div className="lg:col-span-3 space-y-4">
                    <div className="glass-panel rounded-xl p-2">
                      <canvas ref={substationCanvasRef} className="w-full rounded-lg" style={{height:'400px'}} />
                    </div>
                    <div className="grid grid-cols-3 gap-4">
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2"><MapPin className="w-3.5 h-3.5 text-[#ff8800]" /> Equipment Layout</h3>
                        <div className="space-y-2 text-[10px]">
                          {[{eq:'Main Transformer',loc:'Bay 1-2',clearance:'3.05m'},{eq:'132kV Switchgear',loc:'Bay 3-4',clearance:'2.5m'},{eq:'11kV Switchgear',loc:'Bay 5-8',clearance:'1.5m'},{eq:'Capacitor Bank',loc:'Bay 9',clearance:'1.2m'},{eq:'Aux Transformer',loc:'Bay 10',clearance:'1.0m'}].map(item=>(
                            <div key={item.eq} className="p-2 rounded bg-[#0a0f1a]">
                              <div className="flex justify-between"><span className="text-white">{item.eq}</span><span className="text-[#00bbff]">{item.loc}</span></div>
                              <div className="text-gray-500 text-[9px]">Clearance: {item.clearance}</div>
                            </div>))}
                        </div>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2"><Zap className="w-3.5 h-3.5 text-[#00ff88]" /> Grounding Grid</h3>
                        <div className="space-y-1.5 text-[10px]">
                          {[{l:'Grid Resistance',v:(0.8+Math.random()*0.2).toFixed(2)+' ohm',c:'text-[#00ff88]'},{l:'Mesh Voltage',v:(2500+Math.random()*200).toFixed(0)+' V',c:'text-[#ff8800]'},{l:'Step Voltage',v:(1200+Math.random()*100).toFixed(0)+' V',c:'text-[#ff8800]'},{l:'Grid Conductors',v:'70mm2 Cu',c:'text-[#00bbff]'},{l:'Grid Depth',v:'0.5m',c:'text-[#00bbff]'},{l:'Mesh Spacing',v:'3m x 3m',c:'text-[#00bbff]'},{l:'Ground Rods',v:'24 x 3m',c:'text-[#a855f7]'},{l:'GPR Limit',v:'5000 V',c:'text-[#00ff88]'},{l:'Touch Potential',v:'OK (<70V)',c:'text-[#00ff88]'},{l:'Step Potential',v:'OK (<20V)',c:'text-[#00ff88]'}].map(s=>(
                            <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+s.c}>{s.v}</span></div>))}
                        </div>
                      </div>
                      <div className="glass-panel rounded-xl p-4">
                        <h3 className="text-xs font-semibold text-white mb-2 flex items-center gap-2"><Shield className="w-3.5 h-3.5 text-[#a855f7]" /> Protection Systems</h3>
                        <div className="space-y-2 text-[10px]">
                          <div className="text-[#00bbff] font-semibold">Lightning Protection</div>
                          {[{l:'Mast Height',v:'15m'},{l:'Coverage',v:'95%'},{l:'Lightning Current',v:'200kA'},{l:'Surge Arresters',v:'6 x 36kV'},{l:'Shield Wire',v:'2 x OPGW'}].map(s=>(
                            <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className="text-white font-mono">{s.v}</span></div>))}
                          <div className="text-[#ff006e] font-semibold mt-2">Fire Protection</div>
                          {[{l:'Detection',v:'VESDA + IR'},{l:'Suppression',v:'Water Mist'},{l:'Sand Pit',v:'4 x 2000L'},{l:'Fire Rating',v:'2h Walls'},{l:'Emergency Stop',v:'3 locations'}].map(s=>(
                            <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className="text-white font-mono">{s.v}</span></div>))}
                        </div>
                      </div>
                    </div>
                  </div>
                  <div className="space-y-4">
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3">Design Parameters</h3>
                      <div className="space-y-1.5 text-[10px]">
                        {[{l:'Primary Voltage',v:'132 kV',c:'text-[#00bbff]'},{l:'Secondary Voltage',v:'11 kV',c:'text-[#00bbff]'},{l:'Transformer Rating',v:'25 MVA',c:'text-[#00ff88]'},{l:'Impedance',v:'12%',c:'text-[#ff8800]'},{l:'Cooling',v:'ONAN/ONAF',c:'text-[#a855f7]'},{l:'BIL Level',v:'650 kV',c:'text-[#00ff88]'},{l:'Switching',v:'SF6 Gas',c:'text-[#00bbff]'},{l:'Bus Rating',v:'2000A',c:'text-[#ff8800]'},{l:'Short Circuit',v:'25 kA/1s',c:'text-red-400'},{l:'Altitude',v:'<1000m ASL',c:'text-gray-400'}].map(s=>(
                          <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+s.c}>{s.v}</span></div>))}
                      </div>
                    </div>
                    <div className="glass-panel rounded-xl p-4">
                      <h3 className="text-xs font-semibold text-white mb-3">Environmental</h3>
                      <div className="space-y-1.5 text-[10px]">
                        {[{l:'Ambient Temp',v:'40C max',c:'text-[#ff8800]'},{l:'Seismic Zone',v:'Zone 2',c:'text-[#a855f7]'},{l:'IP Rating',v:'IP54',c:'text-[#00ff88]'},{l:'Noise Level',v:'<65 dB(A)',c:'text-[#00bbff]'},{l:'Oil Containment',v:'110% vol',c:'text-[#ff8800]'},{l:'Clearance',v:'IEC 60071',c:'text-[#00ff88]'}].map(s=>(
                          <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className={'font-mono '+s.c}>{s.v}</span></div>))}
                      </div>
                    </div>
                  </div>
                </div>
              )}

            </motion.div>
          </AnimatePresence>
        </div>

        {/* ═══ RIGHT SIDEBAR ═══ */}
        <AnimatePresence>
          {sidebarOpen && (
            <motion.div initial={{width:0,opacity:0}} animate={{width:280,opacity:1}} exit={{width:0,opacity:0}} transition={{duration:0.2}} className="border-l border-[#1a1a2e] bg-[#0d1117]/50 overflow-hidden flex-shrink-0">
              <div className="w-[280px] p-4 space-y-4 max-h-[calc(100vh-120px)] overflow-auto">
                <div className="glass-panel rounded-xl p-4">
                  <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Activity className="w-3.5 h-3.5 text-[#00ff88]" /> Live Telemetry</h3>
                  <div className="space-y-2">
                    {[
                      {l:'Grid Voltage',v:gridVoltage+'V',c:'text-[#00ff88]',icon:Zap},
                      {l:'Frequency',v:frequency.toFixed(1)+'Hz',c:Math.abs(frequency-50)>2?'text-red-400':'text-[#00ff88]',icon:Activity},
                      {l:'Total Load',v:loadMW.toFixed(1)+'MW',c:'text-[#00bbff]',icon:Gauge},
                      {l:'Power Factor',v:powerFactor.toFixed(3),c:'text-[#ff8800]',icon:Percent},
                      {l:'Reactive Power',v:(loadMW*Math.tan(Math.acos(powerFactor))).toFixed(1)+'MVAr',c:'text-[#a855f7]',icon:ZapOff},
                      {l:'Temperature',v:xfmrTemp.toFixed(1)+'C',c:xfmrTemp>80?'text-red-400':'text-[#ff8800]',icon:Thermometer},
                      {l:'Motor RPM',v:motorRPM+'',c:'text-[#00bbff]',icon:RotateCw},
                      {l:'Battery SOC',v:batterySOC.toFixed(0)+'%',c:batterySOC<20?'text-red-400':'text-[#00ff88]',icon:Battery},
                      {l:'Solar',v:(solarIrr*0.0018).toFixed(2)+'MW',c:'text-[#ff8800]',icon:Sun},
                      {l:'Wind',v:(windSpeed>4?Math.min(2,2*Math.pow((windSpeed-4)/8,3)).toFixed(2):'0')+'MW',c:'text-[#00bbff]',icon:Wind},
                    ].map(t=>{
                      const Icon = t.icon;
                      return(
                        <div key={t.l} className="flex items-center justify-between py-1 border-b border-[#1a1a2e]/50">
                          <div className="flex items-center gap-1.5"><Icon className="w-3 h-3 text-gray-500" /><span className="text-[10px] text-gray-400">{t.l}</span></div>
                          <span className={'text-[10px] font-mono font-bold '+t.c}>{t.v}</span>
                        </div>);})}
                  </div>
                </div>
                <div className="glass-panel rounded-xl p-4">
                  <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><AlertTriangle className="w-3.5 h-3.5 text-[#ff8800]" /> Active Alerts</h3>
                  <div className="space-y-1.5 max-h-[180px] overflow-auto">
                    {alarms.filter(a=>!a.ack).slice(0,5).map(a=>(
                      <div key={a.id} className={'p-2 rounded text-[9px] '+(a.sev==='critical'?'bg-red-500/10 border border-red-500/20':a.sev==='warning'?'bg-[#ff8800]/10 border border-[#ff8800]/20':'bg-[#00bbff]/10 border border-[#00bbff]/20')}>
                        <div className="flex items-center justify-between"><span className={a.sev==='critical'?'text-red-400':a.sev==='warning'?'text-[#ff8800]':'text-[#00bbff]'}>{a.time}</span></div>
                        <p className="text-gray-300 mt-0.5">{a.msg}</p>
                      </div>))}
                  </div>
                </div>
                <div className="glass-panel rounded-xl p-4">
                  <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Cpu className="w-3.5 h-3.5 text-[#a855f7]" /> AI Recommendations</h3>
                  <div className="space-y-2">
                    {aiResponses.slice(0,3).map((rec,i)=>(
                      <div key={i} className="p-2 rounded bg-[#0a0f1a] text-[9px] text-gray-300">
                        <div className="flex items-center gap-1 mb-1"><div className="w-1.5 h-1.5 rounded-full bg-[#a855f7]" /><span className="text-[#a855f7] text-[8px]">AI Agent</span></div>
                        {rec.substring(0,120)}...
                      </div>))}
                  </div>
                </div>
                <div className="glass-panel rounded-xl p-4">
                  <h3 className="text-xs font-semibold text-white mb-3 flex items-center gap-2"><Server className="w-3.5 h-3.5 text-[#00bbff]" /> System Info</h3>
                  <div className="space-y-1.5 text-[9px]">
                    {[{l:'Uptime',v:'47d 14h 32m'},{l:'Data Points',v:(1200000+Math.floor(Date.now()/1000)%10000).toLocaleString()},{l:'Refresh Rate',v:'25ms'},{l:'Protocol',v:'IEC 61850'},{l:'Station',v:'SUB-001'},{l:'Version',v:'v3.2.1'},{l:'Last Sync',v:new Date().toLocaleTimeString()}].map(s=>(
                      <div key={s.l} className="flex justify-between py-0.5"><span className="text-gray-500">{s.l}</span><span className="text-white font-mono">{s.v}</span></div>))}
                  </div>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* ═══ STATUS FOOTER ═══ */}
      <div className="border-t border-[#1a1a2e] bg-[#0d1117]/60 backdrop-blur-sm px-4 py-2 flex items-center justify-between text-[9px] text-gray-500">
        <div className="flex items-center gap-6">
          <div className="flex items-center gap-1.5"><div className="w-1.5 h-1.5 rounded-full bg-[#00ff88] animate-pulse" /><span>SCADA Online</span></div>
          <div className="flex items-center gap-1.5"><div className="w-1.5 h-1.5 rounded-full bg-[#00bbff]" /><span>IEC 61850</span></div>
          <div className="flex items-center gap-1.5"><div className="w-1.5 h-1.5 rounded-full bg-[#00ff88]" /><span>OPC UA Connected</span></div>
          <span>Station: SUB-001 (North Region)</span>
          <span>Protocol: IEC 61850 / Modbus TCP / DNP3</span>
        </div>
        <div className="flex items-center gap-6">
          <span>CPU: {(12 + Math.random() * 5).toFixed(1)}%</span>
          <span>RAM: {(45 + Math.random() * 10).toFixed(1)}%</span>
          <span>Network: {(2.1 + Math.random() * 0.5).toFixed(1)} Mbps</span>
          <span>Last Sync: {new Date().toLocaleTimeString()}</span>
          <span className="text-[#00ff88]">Electrical Engineering Hub v3.2.1</span>
        </div>
      </div>
    </div>
  );
}

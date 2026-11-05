import { useEffect, useMemo, useRef, useState, useCallback } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { Box, Cylinder, Sphere, Text, OrbitControls } from '@react-three/drei';
import { Activity, AlertOctagon, AlertTriangle, Bell, Bot, Cpu, Info, Loader2, Pause, Play, Send, Settings, Zap } from 'lucide-react';

type TabId = 'pcb3d' | 'schematic' | 'oscilloscope' | 'pcbLayout' | 'signal' | 'thermal' | 'embedded' | 'power' | 'emc' | 'agent';

interface CircuitComponent { id: string; type: string; package: string; value: string; voltage: number; price: number; stock: number; net: string; temperature: number; power: number; active: boolean; }
interface ScopeSignal { time: number; ch1: number; ch2: number; ch3: number; ch4: number; }
interface BOMEntry { id: string; ref: string; description: string; qty: number; unitCost: number; leadTime: number; supplier: string; }
interface AlertItem { id: string; type: 'info' | 'warning' | 'error' | 'success'; message: string; time: string; source: string; }

const TABS: { id: TabId; label: string; icon: React.ReactNode; color: 'neon-green' | 'neon-blue' | 'orange-400' | 'purple-400' | 'pink-400' }[] = [];
const INIT: CircuitComponent[] = [];
const INIT_BOM: BOMEntry[] = [];
const EMC_DATA: { frequency: number; limit: number; standard: string }[] = [];

function PCBBoard3D() {
  const particlesRef = useRef<THREE.Points>(null);
  const timeRef = useRef(0);
  useFrame((_, delta) => {
    timeRef.current += delta;
    if (particlesRef.current) {
      const pos = particlesRef.current.geometry.attributes.position;
      const arr = pos.array as Float32Array;
      for (let i = 0; i < arr.length; i += 3) {
        arr[i] += delta * 0.5;
        if (arr[i] > 4) arr[i] = -4;
        arr[i + 1] = Math.sin(timeRef.current * 3 + i) * 0.02 + 0.06;
      }
      pos.needsUpdate = true;
    }
  });
  const pp = useMemo(() => {
    const p = new Float32Array(60 * 3);
    for (let i = 0; i < 60; i++) { p[i * 3] = (Math.random() - 0.5) * 8; p[i * 3 + 1] = 0.06; p[i * 3 + 2] = (Math.random() - 0.5) * 4; }
    return p;
  }, []);
  return (
    <group>
      <Box args={[8, 0.1, 4]} position={[0, 0, 0]}><meshStandardMaterial color="#0a3d0a" roughness={0.6} metalness={0.3} /></Box>
      {[[-3, 0.06, -1], [-1, 0.06, 0.5], [1, 0.06, -0.5], [2.5, 0.06, 1], [-2, 0.06, 1.2]].map((pos, i) => (
        <Box key={`t${i}`} args={[2, 0.01, 0.08]} position={pos as [number, number, number]}><meshStandardMaterial color="#cc8800" emissive="#cc8800" emissiveIntensity={0.3} metalness={0.8} /></Box>
      ))}
      {[[-2.5, 0.15, -1], [0.5, 0.15, 0.8], [2, 0.15, -0.8]].map((pos, i) => (
        <group key={`r${i}`} position={pos as [number, number, number]}>
          <Box args={[0.5, 0.12, 0.2]}><meshStandardMaterial color="#2a1a0a" roughness={0.7} /></Box>
          <Box args={[0.06, 0.14, 0.22]} position={[-0.22, 0, 0]}><meshStandardMaterial color="#ff8800" emissive="#ff8800" emissiveIntensity={0.2} /></Box>
          <Box args={[0.06, 0.14, 0.22]} position={[0.22, 0, 0]}><meshStandardMaterial color="#ff8800" emissive="#ff8800" emissiveIntensity={0.2} /></Box>
          <Text position={[0, 0.2, 0]} fontSize={0.1} color="#ff8800" anchorX="center">{`R${i + 1}`}</Text>
        </group>
      ))}
      {[[-1, 0.15, -1.2], [3, 0.15, 0.5]].map((pos, i) => (
        <group key={`c${i}`} position={pos as [number, number, number]}>
          <Cylinder args={[0.15, 0.15, 0.3, 16]}><meshStandardMaterial color="#1a2a4a" roughness={0.5} /></Cylinder>
          <Text position={[0, 0.3, 0]} fontSize={0.1} color="#00d4ff" anchorX="center">{`C${i + 1}`}</Text>
        </group>
      ))}
      {[[-0.5, 0.12, -0.3], [1.5, 0.12, 1]].map((pos, i) => (
        <group key={`ic${i}`} position={pos as [number, number, number]}>
          <Box args={[0.6, 0.08, 0.4]}><meshStandardMaterial color="#1a1a1a" roughness={0.3} metalness={0.2} /></Box>
          {[-0.25, -0.15, -0.05, 0.05, 0.15, 0.25].map((xo, j) => (
            <Box key={`p${j}`} args={[0.03, 0.04, 0.06]} position={[xo, -0.02, 0.22]}><meshStandardMaterial color="#c0c0c0" metalness={0.9} roughness={0.1} /></Box>
          ))}
          <Text position={[0, 0.12, 0]} fontSize={0.08} color="#ff006e" anchorX="center">{`U${i + 1}`}</Text>
        </group>
      ))}
      {[[-3.2, 0.15, 1], [3.2, 0.15, -1]].map((pos, i) => (
        <group key={`led${i}`} position={pos as [number, number, number]}>
          <Sphere args={[0.08, 16, 16]}><meshStandardMaterial color={i === 0 ? '#ff0000' : '#00ff00'} emissive={i === 0 ? '#ff0000' : '#00ff00'} emissiveIntensity={0.8} /></Sphere>
        </group>
      ))}
      {[-3.5, 3.5].map((x, i) => (
        <group key={`conn${i}`} position={[x, 0.1, 0]}><Box args={[0.3, 0.2, 0.8]}><meshStandardMaterial color="#444" metalness={0.6} /></Box></group>
      ))}
      <points ref={particlesRef}>
        <bufferGeometry><bufferAttribute attach="attributes-position" count={60} array={pp} itemSize={3} /></bufferGeometry>
        <pointsMaterial color="#00d4ff" size={0.04} transparent opacity={0.7} />
      </points>
    </group>
  );
}

function Scene3D() {
  return (
    <>
      <ambientLight intensity={0.4} />
      <directionalLight position={[5, 5, 5]} intensity={0.8} />
      <pointLight position={[-3, 2, 0]} color="#00d4ff" intensity={0.5} />
      <pointLight position={[3, 2, 0]} color="#00ff88" intensity={0.3} />
      <PCBBoard3D />
      <OrbitControls enableDamping dampingFactor={0.05} maxPolarAngle={Math.PI / 2} minDistance={3} maxDistance={12} />
    </>
  );
}


export default function ElectronicsEngineering() {
  const circuitCanvasRef = useRef<HTMLCanvasElement>(null);
  const scopeCanvasRef = useRef<HTMLCanvasElement>(null);
  const pcbCanvasRef = useRef<HTMLCanvasElement>(null);
  const thermalCanvasRef = useRef<HTMLCanvasElement>(null);
  const emcCanvasRef = useRef<HTMLCanvasElement>(null);
  const signalCanvasRef = useRef<HTMLCanvasElement>(null);
  const animRef = useRef<number>(0);
  const [activeTab, setActiveTab] = useState<TabId>('pcb3d');
  const [isRunning, setIsRunning] = useState(true);
  const [components, setComponents] = useState<CircuitComponent[]>(INIT);
  const [selectedComp, setSelectedComp] = useState<CircuitComponent | null>(null);
  const [signals, setSignals] = useState<ScopeSignal[]>([]);
  const [frequency, setFrequency] = useState(5);
  const [voltage, setVoltage] = useState(5);
  const [amplitude, setAmplitude] = useState(3.3);
  const [noiseLevel, setNoiseLevel] = useState(0.1);
  const [triggerLevel, setTriggerLevel] = useState(0);
  const [timeDiv, setTimeDiv] = useState(1);
  const [voltDiv, setVoltDiv] = useState(1);
  const [sampleRate, setSampleRate] = useState(1000);
  const [scopeTrigger, setScopeTrigger] = useState<'auto' | 'normal' | 'single'>('auto');
  const [ch1En, setCh1En] = useState(true);
  const [ch2En, setCh2En] = useState(true);
  const [ch3En, setCh3En] = useState(true);
  const [ch4En, setCh4En] = useState(false);
  const [mathMode, setMathMode] = useState<'none' | 'add' | 'subtract' | 'multiply' | 'fft'>('none');
  const [cursorMode, setCursorMode] = useState<'off' | 'horizontal' | 'vertical' | 'both'>('off');
  const [pcbLayer, setPcbLayer] = useState<'top' | 'bottom' | 'inner1' | 'inner2' | 'all'>('all');
  const [showSilk, setShowSilk] = useState(true);
  const [showTraces, setShowTraces] = useState(true);
  const [showVias, setShowVias] = useState(true);
  const [highlightNet, setHighlightNet] = useState<string | null>(null);
  const [drcOn, setDrcOn] = useState(true);
  const [thermalMax, setThermalMax] = useState(85);
  const [coolMode, setCoolMode] = useState<'passive' | 'active' | 'liquid'>('passive');
  const [ambTemp, setAmbTemp] = useState(25);
  const [supV, setSupV] = useState(5);
  const [battCap, setBattCap] = useState(2200);
  const [fftWin, setFftWin] = useState<'hanning' | 'hamming' | 'blackman' | 'rectangular'>('hanning');
  const [centerFreq, setCenterFreq] = useState(1000);
  const [spanFreq, setSpanFreq] = useState(2000);
  const [emcStd, setEmcStd] = useState<'FCC' | 'CE' | 'CISPR' | 'all'>('all');
  const [agentThinking, setAgentThinking] = useState(false);
  const [agentMsgs, setAgentMsgs] = useState<{ role: 'user' | 'agent'; text: string }[]>([
    { role: 'agent', text: 'Circuit analysis ready. I have identified 8 optimization opportunities across power, thermal, EMC, and layout domains.' },
  ]);
  const [agentInput, setAgentInput] = useState('');
  const [healthScore, setHealthScore] = useState(78);
  const [mmMode, setMmMode] = useState<'voltage' | 'current' | 'resistance' | 'continuity' | 'diode'>('voltage');
  const [fgWave, setFgWave] = useState('sine');
  const [fgFreq, setFgFreq] = useState(1000);
  const [fgAmp, setFgAmp] = useState(5);
  const [fgOff, setFgOff] = useState(0);
  const [logicCh, setLogicCh] = useState<boolean[]>([true, true, true, true, false, false, false, false]);
  const [psV, setPsV] = useState(5);
  const [psA, setPsA] = useState(0.5);
  const [psOn, setPsOn] = useState(true);
  const [bom] = useState<BOMEntry[]>(INIT_BOM);
  const [pcbQty, setPcbQty] = useState(100);
  const [asmType, setAsmType] = useState<'SMT' | 'THT' | 'Mixed'>('Mixed');
  const [cSearch, setCSearch] = useState('');
  const [cSort, setCSort] = useState<'name' | 'voltage' | 'price' | 'stock'>('name');
  const [cFilter, setCFilter] = useState('all');
  const [compareList, setCompareList] = useState<string[]>([]);
  const [telemetry, setTelemetry] = useState({ temperature: 25, voltage: 5, current: 0.5, power: 2.5, frequency: 5, humidity: 45, emcMargin: 8, signalIntegrity: 92 });
  const [alerts] = useState<AlertItem[]>([
    { id: 'a1', type: 'warning', message: 'Q2 junction temperature approaching limit', time: '2s ago', source: 'Thermal' },
    { id: 'a2', type: 'info', message: 'DRC: 0 errors, 2 warnings', time: '15s ago', source: 'PCB' },
    { id: 'a3', type: 'success', message: 'EMC pre-scan passed CISPR 32', time: '1m ago', source: 'EMC' },
    { id: 'a4', type: 'error', message: 'Surge test failed IEC 61000-4-5', time: '3m ago', source: 'EMC' },
  ]);

  useEffect(() => {
    if (!isRunning) return;
    const iv = setInterval(() => {
      const t = Date.now() / 1000;
      setSignals(prev => [...prev, {
        time: t,
        ch1: amplitude * Math.sin(2 * Math.PI * frequency * t) + (Math.random() - 0.5) * noiseLevel,
        ch2: amplitude * 0.6 * Math.sin(2 * Math.PI * frequency * t + Math.PI / 3) + (Math.random() - 0.5) * noiseLevel * 0.5,
        ch3: amplitude * 0.4 * Math.cos(2 * Math.PI * frequency * t * 2) + (Math.random() - 0.5) * noiseLevel * 0.3,
        ch4: (Math.random() > 0.5 ? 1 : -1) * amplitude * 0.8,
      }].slice(-400));
      setTelemetry(p => ({
        ...p,
        temperature: Math.max(20, Math.min(85, p.temperature + (Math.random() - 0.48) * 0.3)),
        voltage: voltage + (Math.random() - 0.5) * 0.05,
        current: 0.5 + Math.sin(t * 0.7) * 0.3,
        power: supV * (0.5 + Math.sin(t * 0.7) * 0.3),
        signalIntegrity: Math.min(100, Math.max(80, 92 + (Math.random() - 0.5) * 5)),
      }));
      setComponents(prev => prev.map(c => ({
        ...c,
        temperature: Math.max(15, Math.min(95, c.temperature + (Math.random() - 0.5) * 0.5)),
        power: Math.max(0, c.power + (Math.random() - 0.5) * 0.005),
      })));
    }, 50);
    return () => clearInterval(iv);
  }, [isRunning, amplitude, frequency, noiseLevel, voltage, supV]);


  const drawScope = useCallback(() => {
    const canvas = scopeCanvasRef.current;
    if (!canvas || activeTab !== 'oscilloscope') return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const W = canvas.width, H = canvas.height;
    ctx.fillStyle = '#0a0a12';
    ctx.fillRect(0, 0, W, H);
    const gridColor = 'rgba(0,212,255,0.07)';
    ctx.strokeStyle = gridColor;
    ctx.lineWidth = 0.5;
    for (let x = 0; x <= W; x += W / 10) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
    for (let y = 0; y <= H; y += H / 8) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
    ctx.strokeStyle = 'rgba(0,212,255,0.25)';
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(W / 2, 0); ctx.lineTo(W / 2, H); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(0, H / 2); ctx.lineTo(W, H / 2); ctx.stroke();
    const trigY = H / 2 - (triggerLevel / voltDiv) * (H / 8);
    ctx.strokeStyle = 'rgba(255,136,0,0.4)';
    ctx.lineWidth = 1;
    ctx.setLineDash([4, 4]);
    ctx.beginPath(); ctx.moveTo(0, trigY); ctx.lineTo(W, trigY); ctx.stroke();
    ctx.setLineDash([]);
    ctx.font = '10px monospace'; ctx.fillStyle = '#ff8800';
    ctx.fillText(`T ${triggerLevel.toFixed(1)}V`, 5, trigY - 3);
    const drawCh = (data: number[], color: string, label: string) => {
      if (data.length < 2) return;
      ctx.strokeStyle = color; ctx.lineWidth = 1.5; ctx.beginPath();
      const step = W / 400;
      const baseY = H / 2;
      const scale = (H / 8) / voltDiv;
      for (let i = data.length - 400; i < data.length; i++) {
        const x = (i - (data.length - 400)) * step;
        const y = baseY - data[i] * scale;
        if (i === data.length - 400) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.stroke();
      ctx.fillStyle = color; ctx.font = '11px monospace';
      const ly = 20 + ['ch1', 'ch2', 'ch3', 'ch4'].indexOf(label) * 16;
      ctx.fillText(`${label.toUpperCase()}: ${(data[data.length - 1]).toFixed(2)}V`, W - 150, ly);
    };
    if (ch1En) drawCh(signals.map(s => s.ch1), '#00ff88', 'ch1');
    if (ch2En) drawCh(signals.map(s => s.ch2), '#00bbff', 'ch2');
    if (ch3En) drawCh(signals.map(s => s.ch3), '#ff8800', 'ch3');
    if (ch4En) drawCh(signals.map(s => s.ch4), '#ff006e', 'ch4');
    if (mathMode !== 'none' && ch1En && ch2En) {
      let mathData: number[];
      const d1 = signals.map(s => s.ch1), d2 = signals.map(s => s.ch2);
      if (mathMode === 'add') mathData = d1.map((v, i) => v + d2[i]);
      else if (mathMode === 'subtract') mathData = d1.map((v, i) => v - d2[i]);
      else if (mathMode === 'multiply') mathData = d1.map((v, i) => v * d2[i]);
      else {
        const len = Math.min(d1.length, 256);
        const fftData = new Float32Array(len);
        for (let i = 0; i < len; i++) fftData[i] = (d1[d1.length - len + i] || 0) * (d2[d2.length - len + i] || 0);
        const fftResult: number[] = [];
        const blockSize = Math.floor(len / 100);
        for (let b = 0; b < 100; b++) {
          let sum = 0;
          for (let j = 0; j < blockSize; j++) { const v = fftData[b * blockSize + j]; sum += v * v; }
          fftResult.push(Math.sqrt(sum / blockSize));
        }
        mathData = fftResult;
      }
      ctx.strokeStyle = '#a855f7'; ctx.lineWidth = 1; ctx.beginPath();
      const step = W / mathData.length;
      const maxV = Math.max(...mathData.map(Math.abs)) || 1;
      for (let i = 0; i < mathData.length; i++) {
        const x = i * step;
        const y = H / 2 - (mathData[i] / maxV) * (H / 3);
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.stroke();
      ctx.fillStyle = '#a855f7'; ctx.fillText(`MATH: ${mathMode.toUpperCase()}`, W - 150, 80);
    }
    if (cursorMode !== 'off') {
      ctx.strokeStyle = 'rgba(255,255,255,0.3)'; ctx.lineWidth = 0.5;
      ctx.setLineDash([2, 2]);
      if (cursorMode === 'horizontal' || cursorMode === 'both') { ctx.beginPath(); ctx.moveTo(0, H * 0.3); ctx.lineTo(W, H * 0.3); ctx.stroke(); ctx.beginPath(); ctx.moveTo(0, H * 0.7); ctx.lineTo(W, H * 0.7); ctx.stroke(); }
      if (cursorMode === 'vertical' || cursorMode === 'both') { ctx.beginPath(); ctx.moveTo(W * 0.3, 0); ctx.lineTo(W * 0.3, H); ctx.stroke(); ctx.beginPath(); ctx.moveTo(W * 0.7, 0); ctx.lineTo(W * 0.7, H); ctx.stroke(); }
      ctx.setLineDash([]);
    }
    ctx.fillStyle = 'rgba(0,212,255,0.5)'; ctx.font = '10px monospace';
    ctx.fillText(`T: ${timeDiv}Âµs/div  V: ${voltDiv}V/div  SR: ${sampleRate}kS/s  Trig: ${scopeTrigger.toUpperCase()}`, 10, H - 10);
    const elapsed = signals.length > 0 ? (signals[signals.length - 1].time - signals[0].time).toFixed(2) : '0';
    ctx.fillText(`Tbase: ${elapsed}s`, 10, H - 24);
  }, [signals, activeTab, ch1En, ch2En, ch3En, ch4En, mathMode, timeDiv, voltDiv, sampleRate, scopeTrigger, triggerLevel, cursorMode]);

  const drawPCB = useCallback(() => {
    const canvas = pcbCanvasRef.current;
    if (!canvas || activeTab !== 'pcbLayout') return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const W = canvas.width, H = canvas.height;
    ctx.fillStyle = '#0d1117';
    ctx.fillRect(0, 0, W, H);
    const gridSize = 20;
    ctx.strokeStyle = 'rgba(0,255,136,0.04)'; ctx.lineWidth = 0.5;
    for (let x = 0; x < W; x += gridSize) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
    for (let y = 0; y < H; y += gridSize) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
    ctx.fillStyle = '#0a3d0a';
    ctx.fillRect(W * 0.05, H * 0.1, W * 0.9, H * 0.8);
    ctx.strokeStyle = '#333'; ctx.lineWidth = 1;
    ctx.strokeRect(W * 0.05, H * 0.1, W * 0.9, H * 0.8);
    const padR = 6;
    const copperLayers: Record<string, string> = { top: '#00ff88', bottom: '#ff8800', inner1: '#00bbff', inner2: '#a855f7' };
    const layerColors = pcbLayer === 'all' ? copperLayers : { [pcbLayer]: copperLayers[pcbLayer] || '#00ff88' };
    components.forEach((c, ci) => {
      const cx = W * (0.1 + (ci % 8) * 0.1);
      const cy = H * (0.15 + Math.floor(ci / 8) * 0.2);
      if (c.package === 'QFP' || c.package === 'QFN' || c.package === 'BGA') {
        ctx.fillStyle = '#1a1a1a'; ctx.fillRect(cx - 25, cy - 25, 50, 50);
        ctx.strokeStyle = '#555'; ctx.lineWidth = 1; ctx.strokeRect(cx - 25, cy - 25, 50, 50);
        for (let p = 0; p < 8; p++) { ctx.fillStyle = '#cc8800'; ctx.fillRect(cx - 25, cy - 20 + p * 6, 5, 3); ctx.fillRect(cx + 20, cy - 20 + p * 6, 5, 3); ctx.fillRect(cx - 20 + p * 6, cy - 25, 3, 5); ctx.fillRect(cx - 20 + p * 6, cy + 20, 3, 5); }
        if (showSilk) { ctx.fillStyle = '#fff'; ctx.font = '9px monospace'; ctx.fillText(c.id, cx - 15, cy + 3); }
      } else if (c.package === 'SOT-23' || c.package === 'SOT-223') {
        ctx.fillStyle = '#1a1a1a'; ctx.fillRect(cx - 10, cy - 8, 20, 16);
        ctx.fillStyle = '#cc8800';
        ctx.fillRect(cx - 12, cy - 10, 4, 4); ctx.fillRect(cx - 12, cy + 6, 4, 4); ctx.fillRect(cx + 8, cy - 2, 4, 4);
        if (showSilk) { ctx.fillStyle = '#fff'; ctx.font = '7px monospace'; ctx.fillText(c.id, cx - 8, cy + 2); }
      } else {
        ctx.fillStyle = '#cc8800';
        ctx.beginPath(); ctx.arc(cx - 15, cy, padR, 0, Math.PI * 2); ctx.fill();
        ctx.beginPath(); ctx.arc(cx + 15, cy, padR, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = c.package.includes('0805') || c.package.includes('1206') ? '#2a1a0a' : '#3a2a1a';
        const pw = c.package.includes('0805') ? 20 : c.package.includes('1206') ? 28 : 14;
        ctx.fillRect(cx - pw / 2, cy - 4, pw, 8);
        if (showSilk) { ctx.fillStyle = '#fff'; ctx.font = '7px monospace'; ctx.fillText(c.id, cx - 10, cy - 8); }
      }
    });
    if (showTraces) {
      Object.values(layerColors).forEach(color => {
        components.forEach((c, ci) => {
          const cx = W * (0.1 + (ci % 8) * 0.1);
          const cy = H * (0.15 + Math.floor(ci / 8) * 0.2);
          const next = components[(ci + 1) % components.length];
          const nx = W * (0.1 + ((ci + 1) % 8) * 0.1);
          const ny = H * (0.15 + Math.floor((ci + 1) / 8) * 0.2);
          const sameNet = c.net === next.net;
          ctx.strokeStyle = sameNet ? color : 'rgba(0,255,136,0.15)';
          ctx.lineWidth = sameNet ? 1.5 : 0.5;
          ctx.beginPath();
          if (Math.abs(cx - nx) > Math.abs(cy - ny)) {
            ctx.moveTo(cx + 15, cy); const mx = (cx + nx) / 2 + 30;
            ctx.lineTo(mx, cy); ctx.lineTo(mx, ny); ctx.lineTo(nx - 15, ny);
          } else {
            ctx.moveTo(cx, cy + 10); const my = (cy + ny) / 2 + 20;
            ctx.lineTo(cx, my); ctx.lineTo(nx, my); ctx.lineTo(nx, ny - 10);
          }
          ctx.stroke();
        });
      });
    }
    if (showVias) {
      components.forEach((c, ci) => {
        const cx = W * (0.1 + (ci % 8) * 0.1);
        const cy = H * (0.15 + Math.floor(ci / 8) * 0.2);
        if (c.net !== 'GND' && c.net !== 'VCC') {
          const vx = cx + 20 + Math.random() * 30;
          const vy = cy + (Math.random() - 0.5) * 40;
          ctx.fillStyle = '#cc8800'; ctx.beginPath(); ctx.arc(vx, vy, 3, 0, Math.PI * 2); ctx.fill();
          ctx.fillStyle = '#0d1117'; ctx.beginPath(); ctx.arc(vx, vy, 1.5, 0, Math.PI * 2); ctx.fill();
        }
      });
    }
    if (highlightNet) {
      ctx.strokeStyle = 'rgba(0,212,255,0.6)'; ctx.lineWidth = 2;
      components.filter(c => c.net === highlightNet).forEach((c, ci) => {
        const cx = W * (0.1 + (components.indexOf(c) % 8) * 0.1);
        const cy = H * (0.15 + Math.floor(components.indexOf(c) / 8) * 0.2);
        ctx.strokeRect(cx - 30, cy - 30, 60, 60);
      });
    }
    if (drcOn) {
      ctx.fillStyle = '#00ff88'; ctx.font = '11px monospace';
      ctx.fillText('DRC: 0 errors, 2 warnings', 10, 20);
      ctx.fillStyle = 'rgba(255,136,0,0.5)';
      ctx.strokeRect(W * 0.45 - 30, H * 0.1 - 30, 60, 60);
      ctx.fillStyle = '#ff8800'; ctx.font = '9px monospace';
      ctx.fillText('âš  silk overlap', W * 0.45 - 25, H * 0.1 - 35);
    }
    ctx.fillStyle = 'rgba(0,255,136,0.4)'; ctx.font = '10px monospace';
    ctx.fillText(`Layer: ${pcbLayer.toUpperCase()}  |  Traces: ${showTraces ? 'ON' : 'OFF'}  |  Silk: ${showSilk ? 'ON' : 'OFF'}  |  Vias: ${showVias ? 'ON' : 'OFF'}  |  Components: ${components.length}`, 10, H - 10);
  }, [components, pcbLayer, showSilk, showTraces, showVias, highlightNet, drcOn, activeTab]);

  const drawThermal = useCallback(() => {
    const canvas = thermalCanvasRef.current;
    if (!canvas || activeTab !== 'thermal') return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const W = canvas.width, H = canvas.height;
    ctx.fillStyle = '#0a0a12';
    ctx.fillRect(0, 0, W, H);
    const tToColor = (t: number) => {
      const ratio = Math.max(0, Math.min(1, (t - ambTemp) / (thermalMax - ambTemp)));
      if (ratio < 0.25) return `rgb(0,${Math.floor(80 + ratio * 4 * 175)},255)`;
      if (ratio < 0.5) return `rgb(0,255,${Math.floor(255 - ((ratio - 0.25) * 4) * 255)})`;
      if (ratio < 0.75) return `rgb(${Math.floor((ratio - 0.5) * 4 * 255)},255,0)`;
      return `rgb(255,${Math.floor(255 - ((ratio - 0.75) * 4) * 255)},0)`;
    };
    components.forEach((c, ci) => {
      const cx = W * (0.1 + (ci % 8) * 0.1);
      const cy = H * (0.15 + Math.floor(ci / 8) * 0.2);
      const r = 15 + c.power * 50;
      const grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, r);
      grad.addColorStop(0, tToColor(c.temperature));
      grad.addColorStop(1, 'transparent');
      ctx.fillStyle = grad;
      ctx.fillRect(cx - r, cy - r, r * 2, r * 2);
      ctx.fillStyle = tToColor(c.temperature);
      ctx.fillRect(cx - 12, cy - 8, 24, 16);
      ctx.strokeStyle = '#333'; ctx.lineWidth = 1; ctx.strokeRect(cx - 12, cy - 8, 24, 16);
      ctx.fillStyle = c.temperature > 60 ? '#fff' : '#eee'; ctx.font = '9px monospace';
      ctx.fillText(`${c.temperature.toFixed(0)}Â°C`, cx - 12, cy + 3);
      ctx.fillStyle = '#888'; ctx.font = '7px monospace';
      ctx.fillText(c.id, cx - 8, cy - 10);
    });
    components.forEach((c, ci) => {
      const cx = W * (0.1 + (ci % 8) * 0.1);
      const cy = H * (0.15 + Math.floor(ci / 8) * 0.2);
      if (c.power > 0.03) {
        const arrows = Math.min(8, Math.floor(c.power * 100));
        for (let i = 0; i < arrows; i++) {
          const angle = (Date.now() / 500 + i * (Math.PI * 2 / arrows)) % (Math.PI * 2);
          const dist = 20 + i * 5;
          const ax = cx + Math.cos(angle) * dist;
          const ay = cy + Math.sin(angle) * dist;
          ctx.fillStyle = `rgba(0,180,255,${0.4 - i * 0.04})`;
          ctx.beginPath(); ctx.arc(ax, ay, 2, 0, Math.PI * 2); ctx.fill();
        }
      }
    });
    if (coolMode === 'active') {
      ctx.fillStyle = 'rgba(0,100,255,0.15)';
      ctx.fillRect(0, H * 0.9, W, H * 0.1);
      ctx.fillStyle = '#00aaff'; ctx.font = '10px monospace';
      ctx.fillText('Active Cooling: Fans 2400RPM, Airflow 5.2 CFM', 10, H - 5);
    }
    const legend = [[ambTemp, `${ambTemp}Â°C`], [thermalMax * 0.25, `${(thermalMax * 0.25).toFixed(0)}Â°C`], [thermalMax * 0.5, `${(thermalMax * 0.5).toFixed(0)}Â°C`], [thermalMax * 0.75, `${(thermalMax * 0.75).toFixed(0)}Â°C`], [thermalMax, `${thermalMax}Â°C`]];
    ctx.font = '9px monospace';
    legend.forEach(([t, label], i) => {
      const lx = W - 80;
      const ly = 20 + i * 18;
      ctx.fillStyle = tToColor(t as number);
      ctx.fillRect(lx, ly, 12, 12);
      ctx.fillStyle = '#ccc';
      ctx.fillText(label as string, lx + 16, ly + 10);
    });
    ctx.fillStyle = 'rgba(0,212,255,0.4)'; ctx.font = '10px monospace';
    ctx.fillText(`Ambient: ${ambTemp}Â°C  |  Max Junction: ${thermalMax}Â°C  |  Cooling: ${coolMode.toUpperCase()}  |  Peak: ${Math.max(...components.map(c => c.temperature)).toFixed(1)}Â°C`, 10, H - 25);
  }, [components, ambTemp, thermalMax, coolMode, activeTab]);

  const drawEMC = useCallback(() => {
    const canvas = emcCanvasRef.current;
    if (!canvas || activeTab !== 'emc') return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const W = canvas.width, H = canvas.height;
    ctx.fillStyle = '#0a0a12'; ctx.fillRect(0, 0, W, H);
    const gridColor = 'rgba(0,212,255,0.05)'; ctx.strokeStyle = gridColor; ctx.lineWidth = 0.5;
    for (let x = 0; x <= W; x += W / 12) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
    for (let y = 0; y <= H; y += H / 10) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
    const limits = EMC_DATA.filter(d => emcStd === 'all' || d.standard === emcStd);
    if (limits.length > 0) {
      ctx.strokeStyle = '#ff006e'; ctx.lineWidth = 2; ctx.setLineDash([8, 4]); ctx.beginPath();
      limits.forEach((d, i) => {
        const x = W * ((d.frequency - 100) / 59900);
        const y = H - (d.limit / 80) * H;
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      });
      ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle = '#ff006e'; ctx.font = '10px monospace';
      ctx.fillText(`LIMIT: ${emcStd.toUpperCase()}`, W - 100, 20);
    }
    ctx.strokeStyle = '#00ff88'; ctx.lineWidth = 1.5; ctx.beginPath();
    for (let f = 150; f <= 60000; f += 50) {
      const x = W * ((f - 100) / 59900);
      const base = 30 - Math.log10(f / 100) * 8;
      const harmonic = Math.sin(f / 500) * 5 + Math.sin(f / 200) * 3;
      const spike = f % 1000 < 100 ? 12 : 0;
      const y = H - ((base + harmonic + spike) / 80) * H;
      if (f === 150) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.stroke();
    ctx.fillStyle = 'rgba(0,255,136,0.1)'; ctx.strokeStyle = '#00ff88'; ctx.lineWidth = 1; ctx.beginPath();
    for (let f = 150; f <= 60000; f += 50) {
      const x = W * ((f - 100) / 59900);
      const base = 30 - Math.log10(f / 100) * 8;
      const harmonic = Math.sin(f / 500) * 5 + Math.sin(f / 200) * 3;
      const spike = f % 1000 < 100 ? 12 : 0;
      const y = H - ((base + harmonic + spike) / 80) * H;
      if (f === 150) ctx.moveTo(x, H); ctx.lineTo(x, y);
    }
    ctx.lineTo(W, H); ctx.fill();
    const markers = [{ f: 470, label: 'FM Radio' }, { f: 880, label: 'GSM-900' }, { f: 1800, label: 'DCS-1800' }, { f: 2400, label: 'WiFi' }, { f: 5000, label: '5GHz' }];
    markers.forEach(m => {
      const x = W * ((m.f - 100) / 59900);
      ctx.strokeStyle = 'rgba(255,136,0,0.3)'; ctx.lineWidth = 1; ctx.setLineDash([2, 2]);
      ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle = '#ff8800'; ctx.font = '8px monospace';
      ctx.fillText(m.label, x + 2, 15);
    });
    ctx.fillStyle = '#00ff88'; ctx.font = '10px monospace';
    ctx.fillText('PRE-SCAN PASS', W / 2 - 50, H - 10);
    ctx.fillStyle = 'rgba(0,212,255,0.4)';
    ctx.fillText(`Standard: ${emcStd.toUpperCase()}  |  Freq: 150kHzâ€“6GHz  |  Margin: 8dB avg`, 10, H - 10);
  }, [emcStd, activeTab]);

  const drawSignal = useCallback(() => {
    const canvas = signalCanvasRef.current;
    if (!canvas || activeTab !== 'signal') return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const W = canvas.width, H = canvas.height;
    ctx.fillStyle = '#0a0a12'; ctx.fillRect(0, 0, W, H);
    ctx.strokeStyle = 'rgba(0,212,255,0.05)'; ctx.lineWidth = 0.5;
    for (let x = 0; x <= W; x += W / 12) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
    for (let y = 0; y <= H; y += H / 10) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
    if (signals.length < 10) return;
    const data = signals.slice(-512).map(s => s.ch1);
    const N = data.length;
    const fftSize = Math.pow(2, Math.floor(Math.log2(N)));
    const fftData = data.slice(-fftSize);
    const real = new Float64Array(fftData);
    const imag = new Float64Array(fftSize);
    for (let i = 0; i < fftSize; i++) { const w = fftWin === 'hanning' ? 0.5 * (1 - Math.cos(2 * Math.PI * i / (fftSize - 1))) : fftWin === 'hamming' ? 0.54 - 0.46 * Math.cos(2 * Math.PI * i / (fftSize - 1)) : fftWin === 'blackman' ? 0.42 - 0.5 * Math.cos(2 * Math.PI * i / (fftSize - 1)) + 0.08 * Math.cos(4 * Math.PI * i / (fftSize - 1)) : 1; real[i] *= w; }
    for (let len = 2; len <= fftSize; len *= 2) {
      const half = len / 2;
      for (let i = 0; i < fftSize; i += len) {
        for (let j = 0; j < half; j++) {
          const tr = real[i + j + half] * Math.cos(-2 * Math.PI * j / len) - imag[i + j + half] * Math.sin(-2 * Math.PI * j / len);
          const ti = real[i + j + half] * Math.sin(-2 * Math.PI * j / len) + imag[i + j + half] * Math.cos(-2 * Math.PI * j / len);
          real[i + j + half] = real[i + j] - tr; imag[i + j + half] = imag[i + j] - ti;
          real[i + j] += tr; imag[i + j] += ti;
        }
      }
    }
    const magnitudes = new Float64Array(fftSize / 2);
    for (let i = 0; i < fftSize / 2; i++) magnitudes[i] = Math.sqrt(real[i] * real[i] + imag[i] * imag[i]) / fftSize;
    const fRes = sampleRate * 1000 / fftSize;
    const fStart = Math.max(0, centerFreq - spanFreq / 2);
    const fEnd = centerFreq + spanFreq / 2;
    const binStart = Math.max(0, Math.floor(fStart / fRes));
    const binEnd = Math.min(fftSize / 2, Math.ceil(fEnd / fRes));
    let maxMag = 0;
    for (let i = binStart; i < binEnd; i++) maxMag = Math.max(maxMag, magnitudes[i]);
    if (maxMag === 0) maxMag = 1;
    ctx.strokeStyle = '#00ff88'; ctx.lineWidth = 1.5; ctx.beginPath();
    const bins = binEnd - binStart;
    for (let i = 0; i < bins; i++) {
      const x = (i / bins) * W;
      const db = 20 * Math.log10((magnitudes[binStart + i] / maxMag + 1e-10));
      const y = H - ((db + 60) / 60) * H;
      if (i === 0) ctx.moveTo(x, Math.max(0, y)); else ctx.lineTo(x, Math.max(0, y));
    }
    ctx.stroke();
    ctx.fillStyle = 'rgba(0,255,136,0.1)'; ctx.beginPath(); ctx.moveTo(0, H);
    for (let i = 0; i < bins; i++) {
      const x = (i / bins) * W;
      const db = 20 * Math.log10((magnitudes[binStart + i] / maxMag + 1e-10));
      const y = H - ((db + 60) / 60) * H;
      ctx.lineTo(x, Math.max(0, y));
    }
    ctx.lineTo(W, H); ctx.fill();
    ctx.fillStyle = '#00ff88'; ctx.font = '11px monospace';
    ctx.fillText(`Center: ${centerFreq}Hz  Span: ${spanFreq}Hz  Window: ${fftWin.toUpperCase()}  FFT: ${fftSize}`, 10, 20);
    ctx.fillText(`Resolution: ${fRes.toFixed(1)}Hz  Peak: ${(20 * Math.log10(maxMag + 1e-10)).toFixed(1)}dB`, 10, 34);
    ctx.fillStyle = 'rgba(255,136,0,0.4)'; ctx.font = '9px monospace';
    ctx.fillText(`${fStart.toFixed(0)}Hz`, 5, H - 5); ctx.fillText(`${fEnd.toFixed(0)}Hz`, W - 60, H - 5);
    ctx.fillText('dB', 5, 50); ctx.fillText('-60dB', 5, H - 15);
  }, [signals, centerFreq, spanFreq, fftWin, sampleRate, activeTab]);


  useEffect(() => {
    animRef.current = requestAnimationFrame(function loop() {
      drawScope(); drawPCB(); drawThermal(); drawEMC(); drawSignal();
      animRef.current = requestAnimationFrame(loop);
    });
    return () => cancelAnimationFrame(animRef.current);
  }, [drawScope, drawPCB, drawThermal, drawEMC, drawSignal]);

  const toggleComponent = (id: string) => setComponents(prev => prev.map(c => c.id === id ? { ...c, active: !c.active } : c));
  const addAlert = (type: AlertItem['type'], msg: string) => {};
  const handleAgentSend = () => {
    if (!agentInput.trim()) return;
    const q = agentInput.trim();
    setAgentInput('');
    setAgentMsgs(prev => [...prev, { role: 'user', text: q }]);
    setAgentThinking(true);
    setTimeout(() => {
      const ans = q.toLowerCase().includes('thermal') ? 'Thermal analysis: Q3 at 78Â°C is the hotspot. Recommend adding thermal via array and copper pour on inner layers. A 20mmÂ² copper area reduces junction temp by ~12Â°C.' :
        q.toLowerCase().includes('power') ? 'Power analysis: Total draw 320mA @ 5V = 1.6W. Battery life: ~6.8h with 2200mAh. Recommend LDO to SMPS conversion for 35% efficiency gain. VSense divider needs 0.1% tolerance resistors.' :
        q.toLowerCase().includes('emc') ? 'EMC analysis: Pre-scan shows 8dB margin at 2.4GHz WiFi band. EMI from Q3 switching harmonics detected. Recommend adding ferrite beads on power rails and ground plane stitching vias every Î»/20.' :
        q.toLowerCase().includes('signal') ? 'Signal integrity: Eye diagram shows 15% closure on D1/D2 differential pair. Rise time 2.1ns, target 1.5ns. Recommend series termination resistors (33Î©) and length matching within 5mil tolerance.' :
        'Based on circuit analysis, I recommend: (1) Replace Q3 with efficiency-optimized variant, (2) Add thermal vias under U1, (3) Shield crystal oscillator, (4) Increase ground plane copper weight to 2oz for thermal management, (5) Add bulk capacitors on 3.3V rail.';
      setAgentMsgs(prev => [...prev, { role: 'agent', text: ans }]);
      setAgentThinking(false);
    }, 1200 + Math.random() * 800);
  };
  const totalPower = components.reduce((s, c) => s + (c.active ? c.power : 0), 0);
  const activeCount = components.filter(c => c.active).length;
  const avgTemp = components.reduce((s, c) => s + c.temperature, 0) / components.length;

  const renderTab = () => {
    switch (activeTab) {
      case 'pcb3d': return (
        <div className="h-full relative">
          <div className="absolute top-4 left-4 z-10">
            <div className="flex gap-2 flex-wrap">
              {['Rotate', 'Zoom', 'Pan'].map(a => <button key={a} className="px-2 py-1 rounded text-[10px] bg-cyber-800/50 border border-neon-green/20 text-neon-green/70 hover:bg-neon-green/10">{a}</button>)}
            </div>
            <p className="text-[10px] text-neon-green/40 mt-1 font-mono">Click and drag to interact â€¢ Scroll to zoom</p>
          </div>
          <div className="absolute top-4 right-4 z-10 bg-dark-900/80 border border-neon-green/20 rounded-lg p-3 text-[10px] font-mono space-y-1">
            <div className="text-neon-green/60">Board: 80mm Ã— 40mm</div>
            <div className="text-neon-green/60">Layers: 4 (FR-4)</div>
            <div className="text-neon-green/60">Components: {components.length}</div>
            <div className="text-neon-green/60">Traces: 47 | Vias: 23</div>
            <div className="text-neon-green/60">Copper: 1oz outer, 0.5oz inner</div>
          </div>
          <Canvas camera={{ position: [5, 4, 6], fov: 50 }} className="w-full h-full">
            <Scene3D />
          </Canvas>
        </div>
      );
      case 'schematic': return (
        <div className="h-full">
          <div className="flex items-center gap-2 mb-3 flex-wrap">
            {['wire', 'resistor', 'capacitor', 'inductor', 'diode', 'transistor', 'ic', 'ground', 'vcc', 'probe'].map(t => (
              <button key={t} className="px-2 py-1 rounded text-[10px] bg-cyber-800/50 border border-neon-green/20 text-neon-green/70 hover:bg-neon-green/10 capitalize">{t}</button>
            ))}
            <div className="ml-auto flex gap-2">
              <button className="px-2 py-1 rounded text-[10px] bg-red-500/20 border border-red-500/30 text-red-400">Delete</button>
              <button className="px-2 py-1 rounded text-[10px] bg-neon-green/20 border border-neon-green/30 text-neon-green">Run Sim</button>
            </div>
          </div>
          <div className="relative bg-dark-950 border border-neon-green/10 rounded-lg" style={{ height: 'calc(100% - 50px)' }}>
            <canvas ref={circuitCanvasRef} width={900} height={500} className="w-full h-full" />
            <div className="absolute bottom-3 left-3 bg-dark-900/90 border border-neon-green/20 rounded p-2 text-[10px] font-mono space-y-1">
              <div className="text-neon-green/60">VCC: 5.000V</div><div className="text-neon-green/60">GND: 0.000V</div>
              <div className="text-neon-green/60">I_total: {(totalPower / 5).toFixed(3)}A</div><div className="text-neon-green/60">P_total: {totalPower.toFixed(3)}W</div>
            </div>
            <div className="absolute top-3 right-3 bg-dark-900/90 border border-neon-blue/20 rounded p-2 text-[10px] font-mono text-neon-blue/60">
              SPICE Sim: Converged in 12ms<br />DC: OK | AC: OK | Transient: OK
            </div>
          </div>
        </div>
      );
      case 'oscilloscope': return (
        <div className="h-full">
          <div className="flex items-center gap-2 mb-2 flex-wrap">
            {(['auto', 'normal', 'single'] as const).map(m => <button key={m} onClick={() => setScopeTrigger(m)} className={`px-2 py-1 rounded text-[10px] border ${scopeTrigger === m ? 'bg-neon-green/20 border-neon-green/50 text-neon-green' : 'bg-dark-800/50 border-neon-green/10 text-neon-green/40 hover:bg-neon-green/10'} uppercase`}>{m}</button>)}
            <div className="h-4 w-px bg-neon-green/10 mx-1" />
            {(['off', 'horizontal', 'vertical', 'both'] as const).map(c => <button key={c} onClick={() => setCursorMode(c)} className={`px-2 py-1 rounded text-[10px] border capitalize ${cursorMode === c ? 'bg-neon-blue/20 border-neon-blue/50 text-neon-blue' : 'bg-dark-800/50 border-neon-green/10 text-neon-green/40'}`}>{c}</button>)}
            <div className="h-4 w-px bg-neon-green/10 mx-1" />
            {(['none', 'add', 'subtract', 'multiply', 'fft'] as const).map(m => <button key={m} onClick={() => setMathMode(m)} className={`px-2 py-1 rounded text-[10px] border uppercase ${mathMode === m ? 'bg-purple-500/20 border-purple-500/50 text-purple-400' : 'bg-dark-800/50 border-neon-green/10 text-neon-green/40'}`}>MATH {m}</button>)}
          </div>
          <div className="relative bg-dark-950 border border-neon-green/10 rounded-lg mb-2" style={{ height: 'calc(100% - 100px)' }}>
            <canvas ref={scopeCanvasRef} width={900} height={400} className="w-full h-full" />
            {ch1En && <div className="absolute top-2 right-2 flex items-center gap-1"><div className="w-2 h-2 rounded-full bg-green-400" /><span className="text-[10px] text-green-400 font-mono">CH1</span></div>}
            {ch2En && <div className="absolute top-7 right-2 flex items-center gap-1"><div className="w-2 h-2 rounded-full bg-blue-400" /><span className="text-[10px] text-blue-400 font-mono">CH2</span></div>}
            {ch3En && <div className="absolute top-12 right-2 flex items-center gap-1"><div className="w-2 h-2 rounded-full bg-orange-400" /><span className="text-[10px] text-orange-400 font-mono">CH3</span></div>}
            {ch4En && <div className="absolute top-17 right-2 flex items-center gap-1"><div className="w-2 h-2 rounded-full bg-pink-400" /><span className="text-[10px] text-pink-400 font-mono">CH4</span></div>}
          </div>
          <div className="flex gap-3 items-center flex-wrap">
            {[{ label: 'Freq', val: frequency, set: setFrequency, min: 0.1, max: 50, step: 0.1, unit: 'Hz' }, { label: 'Amp', val: amplitude, set: setAmplitude, min: 0.1, max: 5, step: 0.1, unit: 'V' }, { label: 'Noise', val: noiseLevel, set: setNoiseLevel, min: 0, max: 2, step: 0.01, unit: 'V' }, { label: 'Trig', val: triggerLevel, set: setTriggerLevel, min: -5, max: 5, step: 0.1, unit: 'V' }, { label: 'T/div', val: timeDiv, set: setTimeDiv, min: 0.01, max: 10, step: 0.01, unit: 'Âµs' }, { label: 'V/div', val: voltDiv, set: setVoltDiv, min: 0.1, max: 5, step: 0.1, unit: 'V' }, { label: 'SR', val: sampleRate, set: setSampleRate, min: 100, max: 10000, step: 100, unit: 'kS/s' }].map(({ label, val, set: setter, min, max, step, unit }) => (
              <div key={label} className="flex items-center gap-1">
                <span className="text-[10px] text-neon-green/50 font-mono w-10">{label}</span>
                <input type="range" min={min} max={max} step={step} value={val} onChange={e => setter(Number(e.target.value))} className="w-16 h-1 accent-neon-green" />
                <span className="text-[10px] text-neon-green font-mono w-14">{typeof val === 'number' ? val.toFixed(2) : val} {unit}</span>
              </div>
            ))}
          </div>
          <div className="flex gap-2 mt-2">
            {[
              { l: 'CH1', en: ch1En, set: setCh1En, c: 'neon-green' }, { l: 'CH2', en: ch2En, set: setCh2En, c: 'neon-blue' },
              { l: 'CH3', en: ch3En, set: setCh3En, c: 'orange-400' }, { l: 'CH4', en: ch4En, set: setCh4En, c: 'pink-400' },
            ].map(({ l, en, set: s, c }) => <button key={l} onClick={() => s(!en)} className={`px-2 py-0.5 rounded text-[10px] border font-mono ${en ? `bg-${c}/20 border-${c}/50 text-${c}` : 'bg-dark-800/50 border-neon-green/10 text-neon-green/30'}`}>{l}</button>)}
          </div>
        </div>
      );
      case 'pcbLayout': return (
        <div className="h-full">
          <div className="flex items-center gap-2 mb-3 flex-wrap">
            {(['top', 'bottom', 'inner1', 'inner2', 'all'] as const).map(l => <button key={l} onClick={() => setPcbLayer(l)} className={`px-2 py-1 rounded text-[10px] border uppercase ${pcbLayer === l ? 'bg-neon-green/20 border-neon-green/50 text-neon-green' : 'bg-dark-800/50 border-neon-green/10 text-neon-green/40 hover:bg-neon-green/10'}`}>{l}</button>)}
            <div className="h-4 w-px bg-neon-green/10 mx-1" />
            <label className="flex items-center gap-1 text-[10px] text-neon-green/50"><input type="checkbox" checked={showTraces} onChange={() => setShowTraces(!showTraces)} className="accent-neon-green w-3 h-3" />Traces</label>
            <label className="flex items-center gap-1 text-[10px] text-neon-green/50"><input type="checkbox" checked={showSilk} onChange={() => setShowSilk(!showSilk)} className="accent-neon-green w-3 h-3" />Silk</label>
            <label className="flex items-center gap-1 text-[10px] text-neon-green/50"><input type="checkbox" checked={showVias} onChange={() => setShowVias(!showVias)} className="accent-neon-green w-3 h-3" />Vias</label>
            <label className="flex items-center gap-1 text-[10px] text-neon-green/50"><input type="checkbox" checked={drcOn} onChange={() => setDrcOn(!drcOn)} className="accent-neon-green w-3 h-3" />DRC</label>
            <div className="ml-auto">
              <select value={highlightNet || ''} onChange={e => setHighlightNet(e.target.value || null)} className="bg-dark-900/80 border border-neon-green/20 rounded px-2 py-1 text-[10px] text-neon-green">
                <option value="">Highlight Net...</option>
                {[...new Set(components.map(c => c.net))].map(n => <option key={n} value={n}>{n}</option>)}
              </select>
            </div>
          </div>
          <div className="relative bg-dark-950 border border-neon-green/10 rounded-lg" style={{ height: 'calc(100% - 50px)' }}>
            <canvas ref={pcbCanvasRef} width={900} height={500} className="w-full h-full" />
            <div className="absolute bottom-3 left-3 bg-dark-900/90 border border-neon-green/20 rounded p-2 text-[10px] font-mono text-neon-green/60 space-y-0.5">
              <div>Board: 80Ã—40mm â€¢ 4L FR-4 â€¢ 1.6mm</div><div>Copper: 1oz/0.5oz/0.5oz/1oz</div><div>Min trace: 6mil â€¢ Min via: 8mil drill</div>
            </div>
          </div>
        </div>
      );
      case 'signal': return (
        <div className="h-full">
          <div className="flex items-center gap-2 mb-2 flex-wrap">
            {(['hanning', 'hamming', 'blackman', 'rectangular'] as const).map(w => <button key={w} onClick={() => setFftWin(w)} className={`px-2 py-1 rounded text-[10px] border uppercase ${fftWin === w ? 'bg-neon-green/20 border-neon-green/50 text-neon-green' : 'bg-dark-800/50 border-neon-green/10 text-neon-green/40'}`}>{w}</button>)}
          </div>
          <div className="bg-dark-950 border border-neon-green/10 rounded-lg mb-2" style={{ height: 'calc(100% - 80px)' }}>
            <canvas ref={signalCanvasRef} width={900} height={400} className="w-full h-full" />
          </div>
          <div className="flex gap-3 items-center flex-wrap">
            {[{ l: 'Center', v: centerFreq, s: setCenterFreq, mn: 100, mx: 30000, u: 'Hz' }, { l: 'Span', v: spanFreq, s: setSpanFreq, mn: 100, mx: 30000, u: 'Hz' }].map(({ l, v, s: setter, mn, mx, u }) => (
              <div key={l} className="flex items-center gap-1"><span className="text-[10px] text-neon-green/50 font-mono w-12">{l}</span>
                <input type="range" min={mn} max={mx} step={100} value={v} onChange={e => setter(Number(e.target.value))} className="w-32 h-1 accent-neon-green" />
                <span className="text-[10px] text-neon-green font-mono w-16">{v.toLocaleString()} {u}</span>
              </div>
            ))}
          </div>
        </div>
      );
      case 'thermal': return (
        <div className="h-full">
          <div className="flex items-center gap-2 mb-3 flex-wrap">
            {(['passive', 'active', 'liquid'] as const).map(m => <button key={m} onClick={() => setCoolMode(m)} className={`px-2 py-1 rounded text-[10px] border capitalize ${coolMode === m ? 'bg-neon-blue/20 border-neon-blue/50 text-neon-blue' : 'bg-dark-800/50 border-neon-green/10 text-neon-green/40'}`}>{m}</button>)}
            <div className="flex items-center gap-1 ml-2"><span className="text-[10px] text-neon-green/50 font-mono">Ambient</span><input type="range" min={0} max={50} value={ambTemp} onChange={e => setAmbTemp(Number(e.target.value))} className="w-20 h-1 accent-neon-green" /><span className="text-[10px] text-neon-green font-mono">{ambTemp}Â°C</span></div>
            <div className="flex items-center gap-1 ml-2"><span className="text-[10px] text-neon-green/50 font-mono">Max T</span><input type="range" min={50} max={150} value={thermalMax} onChange={e => setThermalMax(Number(e.target.value))} className="w-20 h-1 accent-neon-green" /><span className="text-[10px] text-neon-green font-mono">{thermalMax}Â°C</span></div>
          </div>
          <div className="bg-dark-950 border border-neon-green/10 rounded-lg mb-3" style={{ height: 'calc(100% - 60px)' }}>
            <canvas ref={thermalCanvasRef} width={900} height={500} className="w-full h-full" />
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
            {components.slice(0, 4).map(c => <div key={c.id} className="bg-dark-900/50 border border-neon-green/10 rounded p-2 text-[10px] font-mono">
              <div className="text-neon-green/60">{c.id} ({c.type})</div>
              <div className={c.temperature > 70 ? 'text-red-400' : c.temperature > 50 ? 'text-orange-400' : 'text-neon-green'}>T: {c.temperature.toFixed(1)}Â°C</div>
              <div className="text-neon-green/50">P: {(c.power * 1000).toFixed(1)}mW</div>
            </div>)}
          </div>
        </div>
      );
      default: return <div className="flex items-center justify-center h-full text-neon-green/30 font-mono text-sm">Loading view...</div>;
    }
  };

  return (
    <div className="min-h-screen bg-dark-950 text-white font-mono">
      <div className="flex h-screen">
        <div className="flex-1 flex flex-col min-w-0">
          <div className="flex items-center justify-between px-4 py-2 border-b border-neon-green/10 bg-dark-900/30 backdrop-blur-sm">
            <div className="flex items-center gap-3">
              <Cpu className="w-5 h-5 text-neon-green" />
              <h1 className="text-sm font-bold tracking-wider text-neon-green">ELECTRONICS ENGINEERING SUITE</h1>
              <span className="text-[10px] text-neon-green/40 bg-dark-800/50 px-2 py-0.5 rounded">v3.2.1</span>
            </div>
            <div className="flex items-center gap-2">
              <button onClick={() => setIsRunning(!isRunning)} className={`flex items-center gap-1 px-2 py-1 rounded text-[10px] border ${isRunning ? 'bg-red-500/20 border-red-500/30 text-red-400 hover:bg-red-500/30' : 'bg-neon-green/20 border-neon-green/30 text-neon-green hover:bg-neon-green/30'}`}>
                {isRunning ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
                {isRunning ? 'Pause' : 'Run'}
              </button>
              <button className="flex items-center gap-1 px-2 py-1 rounded text-[10px] border bg-dark-800/50 border-neon-green/10 text-neon-green/50 hover:bg-neon-green/10"><Settings className="w-3 h-3" />Config</button>
            </div>
          </div>
          <div className="flex gap-1 px-4 py-1.5 border-b border-neon-green/10 overflow-x-auto flex-shrink-0">
            {TABS.map(tab => {
              const Icon = tab.icon;
              return (
                <button key={tab.id} onClick={() => setActiveTab(tab.id)} className={`flex items-center gap-1.5 px-3 py-1.5 rounded text-[10px] transition-all whitespace-nowrap ${activeTab === tab.id ? `bg-${tab.color}/15 border border-${tab.color}/40 text-${tab.color} shadow-[0_0_8px_${tab.color}20]` : 'text-neon-green/40 hover:text-neon-green/70 hover:bg-dark-800/30 border border-transparent'}`}>
                  <Icon className="w-3 h-3" />
                  {tab.label}
                </button>
              );
            })}
          </div>
          <div className="flex-1 p-4 overflow-auto">{renderTab()}</div>
          <div className="px-4 py-1.5 border-t border-neon-green/10 bg-dark-900/30 flex items-center gap-4 flex-wrap">
            <div className="flex items-center gap-1.5"><div className={`w-1.5 h-1.5 rounded-full ${isRunning ? 'bg-neon-green animate-pulse' : 'bg-red-500'}`} /><span className="text-[10px] text-neon-green/50">{isRunning ? 'LIVE' : 'PAUSED'}</span></div>
            <div className="text-[10px] text-neon-green/30">|</div>
            <span className="text-[10px] text-neon-green/40">Vcc: {telemetry.voltage.toFixed(2)}V</span>
            <span className="text-[10px] text-neon-green/40">I: {telemetry.current.toFixed(3)}A</span>
            <span className="text-[10px] text-neon-green/40">P: {totalPower.toFixed(2)}W</span>
            <span className="text-[10px] text-neon-green/40">T: {avgTemp.toFixed(1)}Â°C</span>
            <span className="text-[10px] text-neon-green/40">F: {frequency}Hz</span>
            <span className="text-[10px] text-neon-green/40">SI: {telemetry.signalIntegrity.toFixed(0)}%</span>
            <div className="ml-auto text-[10px] text-neon-green/30">{activeCount}/{components.length} active</div>
          </div>
        </div>

        <div className="w-72 border-l border-neon-green/10 flex flex-col overflow-hidden bg-dark-900/20">
          <div className="p-3 border-b border-neon-green/10">
            <div className="flex items-center gap-2 mb-2">
              <Activity className="w-4 h-4 text-neon-green" />
              <span className="text-[11px] font-bold text-neon-green tracking-wide">LIVE TELEMETRY</span>
            </div>
            <div className="grid grid-cols-2 gap-1.5">
              {[{ l: 'Temp', v: `${telemetry.temperature.toFixed(1)}Â°C`, c: telemetry.temperature > 60 ? 'text-red-400' : 'text-neon-green' }, { l: 'Vcc', v: `${telemetry.voltage.toFixed(2)}V`, c: 'text-neon-blue' }, { l: 'Current', v: `${(telemetry.current * 1000).toFixed(1)}mA`, c: 'text-orange-400' }, { l: 'Power', v: `${telemetry.power.toFixed(2)}W`, c: 'text-neon-green' }, { l: 'Humidity', v: `${telemetry.humidity.toFixed(0)}%`, c: 'text-neon-blue' }, { l: 'EMC Margin', v: `${telemetry.emcMargin}dB`, c: 'text-purple-400' }].map(({ l, v, c }) => (
                <div key={l} className="bg-dark-950/50 border border-neon-green/5 rounded p-1.5"><div className="text-[9px] text-neon-green/30">{l}</div><div className={`text-[11px] font-mono ${c}`}>{v}</div></div>
              ))}
            </div>
          </div>

          <div className="p-3 border-b border-neon-green/10">
            <div className="flex items-center gap-2 mb-2">
              <Bot className="w-4 h-4 text-neon-blue" />
              <span className="text-[11px] font-bold text-neon-blue tracking-wide">AI CIRCUIT AGENT</span>
              {agentThinking && <Loader2 className="w-3 h-3 text-neon-blue animate-spin ml-auto" />}
            </div>
            <div className="space-y-1.5 max-h-32 overflow-y-auto mb-2 scrollbar-thin">
              {agentMsgs.slice(-4).map((m, i) => <div key={i} className={`text-[10px] p-1.5 rounded ${m.role === 'agent' ? 'bg-neon-blue/5 border border-neon-blue/10 text-neon-blue/70' : 'bg-neon-green/5 border border-neon-green/10 text-neon-green/70'}`}>{m.text.slice(0, 120)}{m.text.length > 120 ? '...' : ''}</div>)}
            </div>
            <div className="flex gap-1">
              <input value={agentInput} onChange={e => setAgentInput(e.target.value)} onKeyDown={e => e.key === 'Enter' && handleAgentSend()} placeholder="Ask about circuit..." className="flex-1 bg-dark-950/50 border border-neon-blue/10 rounded px-2 py-1 text-[10px] text-neon-blue placeholder:text-neon-blue/20 outline-none focus:border-neon-blue/30" />
              <button onClick={handleAgentSend} disabled={agentThinking} className="px-2 py-1 rounded bg-neon-blue/20 border border-neon-blue/30 text-neon-blue hover:bg-neon-blue/30 disabled:opacity-30"><Send className="w-3 h-3" /></button>
            </div>
          </div>

          <div className="p-3 border-b border-neon-green/10">
            <div className="flex items-center gap-2 mb-2">
              <Zap className="w-4 h-4 text-yellow-400" />
              <span className="text-[11px] font-bold text-yellow-400 tracking-wide">CIRCUIT HEALTH</span>
            </div>
            <div className="relative w-full bg-dark-950/50 rounded-full h-3 mb-1">
              <div className={`h-full rounded-full transition-all duration-500 ${healthScore > 80 ? 'bg-gradient-to-r from-green-500 to-neon-green' : healthScore > 50 ? 'bg-gradient-to-r from-orange-500 to-yellow-400' : 'bg-gradient-to-r from-red-600 to-red-400'}`} style={{ width: `${healthScore}%` }} />
              <span className="absolute inset-0 flex items-center justify-center text-[9px] text-white font-mono">{healthScore}%</span>
            </div>
            <div className="grid grid-cols-3 gap-1 mt-1">
              {[{ l: 'Power', v: 82, c: 'text-neon-green' }, { l: 'Thermal', v: 68, c: 'text-orange-400' }, { l: 'Signal', v: 95, c: 'text-neon-blue' }, { l: 'EMC', v: 78, c: 'text-purple-400' }, { l: 'Layout', v: 88, c: 'text-neon-green' }, { l: 'Reliability', v: 71, c: 'text-yellow-400' }].map(({ l, v, c }) => (
                <div key={l} className="text-center"><div className={`text-[10px] font-mono ${c}`}>{v}%</div><div className="text-[8px] text-neon-green/30">{l}</div></div>
              ))}
            </div>
          </div>

          <div className="flex-1 p-3 overflow-y-auto scrollbar-thin">
            <div className="flex items-center gap-2 mb-2">
              <Bell className="w-4 h-4 text-orange-400" />
              <span className="text-[11px] font-bold text-orange-400 tracking-wide">ALERTS</span>
            </div>
            <div className="space-y-1.5">
              {alerts.map(a => (
                <div key={a.id} className={`p-2 rounded border text-[10px] ${a.type === 'warning' ? 'bg-yellow-500/5 border-yellow-500/20 text-yellow-400' : a.type === 'error' ? 'bg-red-500/5 border-red-500/20 text-red-400' : a.type === 'success' ? 'bg-green-500/5 border-green-500/20 text-green-400' : 'bg-blue-500/5 border-blue-500/20 text-blue-400'}`}>
                  <div className="flex items-start gap-1.5">
                    {a.type === 'warning' ? <AlertTriangle className="w-3 h-3 mt-0.5 flex-shrink-0" /> : a.type === 'error' ? <AlertOctagon className="w-3 h-3 mt-0.5 flex-shrink-0" /> : <Info className="w-3 h-3 mt-0.5 flex-shrink-0" />}
                    <div><div>{a.message}</div><div className="text-[9px] opacity-50 mt-0.5">{a.source} â€¢ {a.time}</div></div>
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


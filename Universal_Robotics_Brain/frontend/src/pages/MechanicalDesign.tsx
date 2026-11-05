import React, { useState, useEffect, useRef, useCallback, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  BarChart, Bar, LineChart, Line, PieChart, Pie, Cell,
  RadarChart, Radar, PolarGrid, PolarAngleAxis, RadialBarChart, RadialBar
} from 'recharts';
import {
  Settings, Cpu, Activity, Thermometer, Eye, Layers, Zap, Wind,
  AlertTriangle, CheckCircle, TrendingUp, TrendingDown, Gauge, Target,
  Box, Circle, RotateCcw, Play, Pause, ChevronRight, ChevronDown,
  Search, Filter, Download, RefreshCw, Maximize2, Minimize2,
  Flame, Snowflake, ArrowUp, ArrowDown, RotateCw, Ruler,
  Weight, Move, Grid, Crosshair, Compass, Shield,
  Wrench, Cog, Package, Clock, BarChart3, Grid3x3, Lock, Unlock,
  FileText, Save, Edit, Trash2, Copy, Database, Server,
  Binary, Code, Terminal, Atom, FlaskConical, Factory, Ship,
  Timer, Calendar, MapPin, Globe, Radar as RadarIcon, Heart,
  Bell, BookOpen, Award, Star, Layers3, Hexagon, Triangle,
  CircleDot, Disc, Orbit, Satellite, Waves, Dna, Pipette,
  Beaker, TestTubes, Microscope, Binary as BinaryIcon, Braces, Hash
} from 'lucide-react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Box as ThreeBox, Cylinder, Text } from '@react-three/drei';
import * as THREE from 'three';

const NEON_GREEN = '#00ff88';
const NEON_BLUE = '#00bbff';
const NEON_ORANGE = '#ff8800';
const NEON_PURPLE = '#a855f7';
const NEON_RED = '#ff3366';
const NEON_CYAN = '#00ffff';
const BG_GLASS = 'rgba(20,20,40,0.6)';
const BORDER_GLOW = 'rgba(0,255,136,0.3)';

type TabId = 'gear3d' | 'gear2d' | 'fea' | 'thermal' | 'vibration' | 'tolerance' | 'kinematics' | 'cfd' | 'materials' | 'manufacturing' | 'assembly' | 'aiAgent' | 'bearings' | 'springs';

const TABS: { id: TabId; label: string; icon: React.ReactNode }[] = [
  { id: 'gear3d', label: '3D Gear Train', icon: <Cog size={14} /> },
  { id: 'gear2d', label: 'Gear System', icon: <Settings size={14} /> },
  { id: 'fea', label: 'FEA Stress', icon: <Layers size={14} /> },
  { id: 'thermal', label: 'Thermal Sim', icon: <Flame size={14} /> },
  { id: 'vibration', label: 'Vibration', icon: <Activity size={14} /> },
  { id: 'tolerance', label: 'Tolerance', icon: <Ruler size={14} /> },
  { id: 'kinematics', label: 'Kinematics', icon: <Move size={14} /> },
  { id: 'cfd', label: 'CFD Preview', icon: <Wind size={14} /> },
  { id: 'materials', label: 'Materials', icon: <Atom size={14} /> },
  { id: 'manufacturing', label: 'Manufacturing', icon: <Factory size={14} /> },
  { id: 'assembly', label: 'Assembly', icon: <Package size={14} /> },
  { id: 'aiAgent', label: 'AI Agent', icon: <Cpu size={14} /> },
  { id: 'bearings', label: 'Bearings', icon: <CircleDot size={14} /> },
  { id: 'springs', label: 'Springs', icon: <Zap size={14} /> },
];

const MATERIALS_DB = [
  { name: 'AISI 1020 Steel', yield: 350, ultimate: 420, elastic: 200, density: 7850, hardness: 111, fatigue: 210, thermal: 50, cost: 1.2 },
  { name: 'AISI 1045 Steel', yield: 530, ultimate: 625, elastic: 205, density: 7850, hardness: 163, fatigue: 310, thermal: 49, cost: 1.5 },
  { name: 'AISI 4140 Steel', yield: 655, ultimate: 1020, elastic: 210, density: 7850, hardness: 197, fatigue: 490, thermal: 42, cost: 2.8 },
  { name: 'AISI 4340 Steel', yield: 710, ultimate: 1080, elastic: 205, density: 7850, hardness: 217, fatigue: 500, thermal: 44, cost: 3.2 },
  { name: 'AISI 304 Stainless', yield: 215, ultimate: 505, elastic: 193, density: 8000, hardness: 88, fatigue: 210, thermal: 16, cost: 3.5 },
  { name: 'AISI 316 Stainless', yield: 205, ultimate: 515, elastic: 193, density: 8000, hardness: 79, fatigue: 200, thermal: 13, cost: 4.2 },
  { name: 'Inconel 718', yield: 1035, ultimate: 1240, elastic: 200, density: 8190, hardness: 363, fatigue: 560, thermal: 11, cost: 18 },
  { name: 'Inconel 625', yield: 515, ultimate: 827, elastic: 205, density: 8440, hardness: 220, fatigue: 380, thermal: 10, cost: 15 },
  { name: 'Ti-6Al-4V', yield: 880, ultimate: 950, elastic: 114, density: 4430, hardness: 334, fatigue: 510, thermal: 6.7, cost: 25 },
  { name: 'Al 6061-T6', yield: 276, ultimate: 310, elastic: 69, density: 2700, hardness: 95, fatigue: 96, thermal: 167, cost: 2 },
  { name: 'Al 7075-T6', yield: 503, ultimate: 572, elastic: 72, density: 2810, hardness: 150, fatigue: 159, thermal: 130, cost: 4.5 },
  { name: 'Cu C11000', yield: 70, ultimate: 220, elastic: 115, density: 8960, hardness: 45, fatigue: 65, thermal: 385, cost: 6 },
  { name: 'Brass C26000', yield: 125, ultimate: 340, elastic: 110, density: 8530, hardness: 55, fatigue: 95, thermal: 120, cost: 5 },
  { name: 'Bronze C51000', yield: 240, ultimate: 480, elastic: 110, density: 8800, hardness: 70, fatigue: 180, thermal: 50, cost: 7 },
  { name: 'Cast Iron A48', yield: 200, ultimate: 300, elastic: 100, density: 7200, hardness: 200, fatigue: 110, thermal: 46, cost: 1 },
  { name: 'Mg AZ31B', yield: 200, ultimate: 260, elastic: 45, density: 1770, hardness: 56, fatigue: 90, thermal: 96, cost: 8 },
  { name: 'Nickel 200', yield: 148, ultimate: 462, elastic: 205, density: 8900, hardness: 100, fatigue: 140, thermal: 70, cost: 12 },
  { name: 'PEEK', yield: 100, ultimate: 100, elastic: 3.6, density: 1300, hardness: 25, fatigue: 40, thermal: 0.25, cost: 60 },
  { name: 'Carbon Fiber T700', yield: 2100, ultimate: 2550, elastic: 230, density: 1800, hardness: 0, fatigue: 1400, thermal: 7, cost: 25 },
  { name: 'Kevlar 49', yield: 1400, ultimate: 1500, elastic: 131, density: 1440, hardness: 0, fatigue: 700, thermal: 0.04, cost: 15 },
  { name: 'Tungsten Carbide', yield: 3500, ultimate: 4000, elastic: 550, density: 15630, hardness: 1800, fatigue: 1500, thermal: 80, cost: 35 },
  { name: 'Tool Steel D2', yield: 1500, ultimate: 1900, elastic: 210, density: 7700, hardness: 600, fatigue: 700, thermal: 20, cost: 8 },
  { name: 'Hastelloy X', yield: 355, ultimate: 725, elastic: 205, density: 8220, hardness: 180, fatigue: 300, thermal: 11, cost: 22 },
  { name: 'Alumina Al2O3', yield: 1500, ultimate: 2000, elastic: 370, density: 3950, hardness: 1800, fatigue: 600, thermal: 25, cost: 12 },
  { name: 'Silicon Carbide', yield: 2000, ultimate: 2500, elastic: 410, density: 3210, hardness: 2500, fatigue: 800, thermal: 120, cost: 30 },
  { name: 'Zirconia ZrO2', yield: 900, ultimate: 1200, elastic: 200, density: 6050, hardness: 1200, fatigue: 400, thermal: 2.5, cost: 20 },
  { name: 'Nylon 6/6', yield: 80, ultimate: 85, elastic: 2.8, density: 1140, hardness: 12, fatigue: 25, thermal: 0.24, cost: 3.5 },
  { name: 'Delrin POM', yield: 60, ultimate: 70, elastic: 3.1, density: 1420, hardness: 14, fatigue: 20, thermal: 0.23, cost: 4 },
  { name: 'Polycarbonate', yield: 55, ultimate: 65, elastic: 2.4, density: 1200, hardness: 10, fatigue: 18, thermal: 0.19, cost: 4.5 },
  { name: 'PTFE Teflon', yield: 15, ultimate: 25, elastic: 0.5, density: 2200, hardness: 3, fatigue: 5, thermal: 0.25, cost: 10 },
  { name: 'M2 HSS', yield: 1600, ultimate: 2000, elastic: 230, density: 8160, hardness: 650, fatigue: 750, thermal: 24, cost: 12 },
  { name: 'Monel 400', yield: 170, ultimate: 515, elastic: 180, density: 8800, hardness: 120, fatigue: 160, thermal: 22, cost: 14 },
  { name: 'Stellite 6', yield: 450, ultimate: 650, elastic: 210, density: 8440, hardness: 380, fatigue: 280, thermal: 14, cost: 50 },
  { name: 'Basalt Fiber', yield: 600, ultimate: 800, elastic: 89, density: 2650, hardness: 0, fatigue: 300, thermal: 0.05, cost: 5 },
  { name: 'Silicone Rubber', yield: 5, ultimate: 7, elastic: 0.01, density: 1150, hardness: 2, fatigue: 3, thermal: 0.2, cost: 8 },
  { name: 'ABS', yield: 35, ultimate: 45, elastic: 2.1, density: 1050, hardness: 8, fatigue: 12, thermal: 0.17, cost: 2.5 },
  { name: 'W Tungsten', yield: 750, ultimate: 1510, elastic: 410, density: 19300, hardness: 350, fatigue: 400, thermal: 17, cost: 30 },
  { name: 'Mo TZM', yield: 500, ultimate: 670, elastic: 280, density: 10200, hardness: 240, fatigue: 300, thermal: 54, cost: 45 },
  { name: 'Zr Zr702', yield: 240, ultimate: 420, elastic: 99, density: 6510, hardness: 130, fatigue: 180, thermal: 22, cost: 35 },
  { name: 'TiB2', yield: 3000, ultimate: 3500, elastic: 560, density: 4520, hardness: 2000, fatigue: 1200, thermal: 60, cost: 60 },
  { name: 'B4C', yield: 2800, ultimate: 3500, elastic: 450, density: 2520, hardness: 2900, fatigue: 1200, thermal: 30, cost: 80 },
  { name: 'UHMWPE', yield: 18, ultimate: 45, elastic: 0.8, density: 930, hardness: 5, fatigue: 12, thermal: 0.33, cost: 5 },
  { name: 'Sialon', yield: 1000, ultimate: 1400, elastic: 300, density: 3200, hardness: 1600, fatigue: 500, thermal: 20, cost: 40 },
  { name: 'E-Glass', yield: 800, ultimate: 1000, elastic: 72, density: 2540, hardness: 0, fatigue: 400, thermal: 1.3, cost: 3 },
  { name: 'Bamboo Comp', yield: 100, ultimate: 150, elastic: 20, density: 1100, hardness: 0, fatigue: 50, thermal: 0.12, cost: 2 },
  { name: 'Natural Flax', yield: 200, ultimate: 300, elastic: 40, density: 1500, hardness: 0, fatigue: 80, thermal: 0.04, cost: 1.5 },
  { name: 'Al 5052-H32', yield: 193, ultimate: 228, elastic: 70, density: 2680, hardness: 60, fatigue: 115, thermal: 137, cost: 2.2 },
  { name: 'Ductile Iron', yield: 310, ultimate: 450, elastic: 170, density: 7100, hardness: 160, fatigue: 200, thermal: 36, cost: 1.3 },
  { name: 'PEEK CF30', yield: 130, ultimate: 130, elastic: 8.5, density: 1430, hardness: 30, fatigue: 55, thermal: 0.4, cost: 80 },
];

const BEARING_DB = [
  { name: 'Deep Groove Ball', loadCap: 8.5, speed: 0.95, life: 10000, cost: 1 },
  { name: 'Angular Contact', loadCap: 12, speed: 0.9, life: 12000, cost: 1.3 },
  { name: 'Cylindrical Roller', loadCap: 18, speed: 0.85, life: 15000, cost: 1.8 },
  { name: 'Tapered Roller', loadCap: 22, speed: 0.75, life: 18000, cost: 2 },
  { name: 'Spherical Roller', loadCap: 30, speed: 0.65, life: 20000, cost: 2.5 },
  { name: 'Thrust Ball', loadCap: 6, speed: 0.8, life: 8000, cost: 0.8 },
  { name: 'Needle Roller', loadCap: 15, speed: 0.7, life: 11000, cost: 1.5 },
  { name: 'Self-Aligning', loadCap: 7, speed: 0.92, life: 9000, cost: 1.2 },
];

const SPRING_DB = [
  { name: 'Compression', k: 50, maxDef: 0.4, wireDia: 3, coilDia: 25, freeLen: 80, solidLen: 35, stress: 450 },
  { name: 'Extension', k: 35, maxDef: 0.6, wireDia: 2.5, coilDia: 20, freeLen: 120, solidLen: 0, stress: 380 },
  { name: 'Torsion', k: 15, maxDef: 1.2, wireDia: 4, coilDia: 30, freeLen: 0, solidLen: 0, stress: 520 },
  { name: 'Belleville', k: 200, maxDef: 0.15, wireDia: 0, coilDia: 50, freeLen: 8, solidLen: 3, stress: 800 },
  { name: 'Wave Spring', k: 180, maxDef: 0.1, wireDia: 0, coilDia: 40, freeLen: 6, solidLen: 2, stress: 900 },
];

/* ──── Shared Utilities ──── */
function gp(bg = BG_GLASS, border = BORDER_GLOW): React.CSSProperties {
  return { background: bg, backdropFilter: 'blur(12px)', border: `1px solid ${border}`, borderRadius: 12, padding: 16 };
}
function nt(color = NEON_GREEN): React.CSSProperties {
  return { color, textShadow: `0 0 8px ${color}40, 0 0 16px ${color}20` };
}
function GlowBadge({ color, children }: { color: string; children: React.ReactNode }) {
  return <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4, padding: '2px 8px', borderRadius: 6, fontSize: 11, fontFamily: 'monospace', fontWeight: 600, background: `${color}18`, color, border: `1px solid ${color}40` }}>{children}</span>;
}
function Slider({ label, value, min, max, step, unit, color = NEON_GREEN, onChange }: { label: string; value: number; min: number; max: number; step: number; unit: string; color?: string; onChange: (v: number) => void }) {
  return (
    <div style={{ marginBottom: 10 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 11, fontFamily: 'monospace', color: '#aaa', marginBottom: 4 }}>
        <span>{label}</span>
        <span style={{ color }}>{value.toFixed(step < 1 ? 2 : 0)} {unit}</span>
      </div>
      <input type="range" min={min} max={max} step={step} value={value} onChange={e => onChange(parseFloat(e.target.value))}
        style={{ width: '100%', accentColor: color, height: 4, borderRadius: 2, outline: 'none', cursor: 'pointer',
          background: `linear-gradient(to right, ${color} 0%, ${color} ${((value - min) / (max - min)) * 100}%, #333 ${((value - min) / (max - min)) * 100}%, #333 100%)` }} />
    </div>
  );
}
function Metric({ label, value, unit, color = NEON_GREEN, icon }: { label: string; value: string | number; unit: string; color?: string; icon?: React.ReactNode }) {
  return (
    <div style={{ ...gp(), padding: '10px 12px' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4 }}>
        {icon && <span style={{ color, fontSize: 14 }}>{icon}</span>}
        <span style={{ fontSize: 10, color: '#888', fontFamily: 'monospace', textTransform: 'uppercase' as const }}>{label}</span>
      </div>
      <div style={{ display: 'flex', alignItems: 'baseline', gap: 4 }}>
        <span style={{ fontSize: 20, fontWeight: 700, fontFamily: 'monospace', ...nt(color) }}>{value}</span>
        <span style={{ fontSize: 10, color: '#666' }}>{unit}</span>
      </div>
    </div>
  );
}
function StatusDot({ active, label }: { active: boolean; label: string }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: 11, fontFamily: 'monospace' }}>
      <span style={{ width: 8, height: 8, borderRadius: '50%', background: active ? NEON_GREEN : NEON_RED, boxShadow: `0 0 6px ${active ? NEON_GREEN : NEON_RED}` }} />
      <span style={{ color: active ? NEON_GREEN : NEON_RED }}>{label}</span>
    </div>
  );
}
function ToggleBtn({ active, color, label, onClick }: { active: boolean; color: string; label: string; onClick: () => void }) {
  return <button onClick={onClick} style={{ padding: '4px 10px', background: active ? `${color}20` : '#111', color: active ? color : '#666', border: `1px solid ${active ? color : '#333'}40`, borderRadius: 6, cursor: 'pointer', fontFamily: 'monospace', fontSize: 10 }}>{label}</button>;
}
function useAnimFrame(cb: (dt: number) => void) {
  const ref = useRef<number>(0);
  const prev = useRef<number>(0);
  const cbRef = useRef(cb);
  cbRef.current = cb;
  useEffect(() => {
    const loop = (t: number) => {
      const dt = prev.current ? (t - prev.current) / 1000 : 0.016;
      prev.current = t;
      cbRef.current(dt);
      ref.current = requestAnimationFrame(loop);
    };
    ref.current = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(ref.current);
  }, []);
}

/* ═══════════ TAB 1: 3D GEAR TRAIN ═══════════ */
function Gear3D({ radius, teeth, thickness, rpm, color, position }: { radius: number; teeth: number; thickness: number; rpm: number; color: string; position: [number, number, number] }) {
  const ref = useRef<THREE.Group>(null!);
  useFrame((_, dt) => { if (ref.current) ref.current.rotation.z += (rpm * 2 * Math.PI / 60) * dt; });
  const toothMeshes = useMemo(() => {
    const meshes: React.ReactNode[] = [];
    for (let i = 0; i < teeth; i++) {
      const angle = (i / teeth) * Math.PI * 2;
      const x = Math.cos(angle) * (radius + 0.15);
      const y = Math.sin(angle) * (radius + 0.15);
      meshes.push(<ThreeBox key={i} args={[0.12, 0.3, thickness]} position={[x, y, 0]} rotation={[0, 0, angle]}><meshStandardMaterial color={color} metalness={0.7} roughness={0.3} /></ThreeBox>);
    }
    return meshes;
  }, [teeth, radius, thickness, color]);
  return (
    <group ref={ref} position={position}>
      <Cylinder args={[radius, radius, thickness, 32]} rotation={[Math.PI / 2, 0, 0]}><meshStandardMaterial color={color} metalness={0.8} roughness={0.2} /></Cylinder>
      <Cylinder args={[radius * 0.2, radius * 0.2, thickness + 0.2, 16]} rotation={[Math.PI / 2, 0, 0]}><meshStandardMaterial color="#333" metalness={0.9} roughness={0.1} /></Cylinder>
      {toothMeshes}
    </group>
  );
}

function GearTrain3DScene({ rpm }: { rpm: number }) {
  return (
    <Canvas camera={{ position: [0, 2, 6], fov: 50 }} style={{ width: '100%', height: '100%' }}>
      <ambientLight intensity={0.4} />
      <directionalLight position={[5, 5, 5]} intensity={1} />
      <pointLight position={[-3, 3, 3]} intensity={0.5} color={NEON_BLUE} />
      <pointLight position={[3, -3, 3]} intensity={0.5} color={NEON_GREEN} />
      <Gear3D radius={1.2} teeth={24} thickness={0.5} rpm={rpm} color={NEON_GREEN} position={[0, 0, 0]} />
      <Gear3D radius={0.6} teeth={12} thickness={0.5} rpm={rpm * 2} color={NEON_BLUE} position={[1.85, 0, 0]} />
      <Gear3D radius={0.9} teeth={18} thickness={0.5} rpm={rpm * 1.333} color={NEON_ORANGE} position={[-0.25, -1.65, 0]} />
      <Gear3D radius={0.4} teeth={8} thickness={0.5} rpm={rpm * 3} color={NEON_PURPLE} position={[2.55, 1.1, 0]} />
      <mesh rotation={[Math.PI / 2, 0, 0]} position={[0, -2.5, 0]}><planeGeometry args={[20, 20]} /><meshStandardMaterial color="#0a0a1a" metalness={0.5} roughness={0.8} /></mesh>
      <OrbitControls enableDamping dampingFactor={0.05} />
    </Canvas>
  );
}

function Tab3DGearTrain() {
  const [rpm, setRpm] = useState(60);
  const [torque, setTorque] = useState(100);
  const [paused, setPaused] = useState(false);
  const [animSpeed, setAnimSpeed] = useState(1);
  const [module, setModule] = useState(2.5);
  const [pressureAngle, setPressureAngle] = useState(20);
  const [shaftDia, setShaftDia] = useState(20);
  const [faceWidth, setFaceWidth] = useState(20);
  const [backlash, setBacklash] = useState(0.1);
  const [helixAngle, setHelixAngle] = useState(0);
  const [efficiency, setEfficiency] = useState(98);
  const [rootFillet, setRootFillet] = useState(0.38);
  const [surfaceFinish, setSurfaceFinish] = useState(1.6);
  const [dynamicFactor, setDynamicFactor] = useState(1.2);
  const [safetyFactor, setSafetyFactor] = useState(2);
  const [oilTemp, setOilTemp] = useState(45);
  const [showLabels, setShowLabels] = useState(true);
  const [showForces, setShowForces] = useState(false);
  const [vibration, setVibration] = useState(0);
  const [noiseLevel, setNoiseLevel] = useState(0);
  const [temperature, setTemperature] = useState(25);
  const [maxContactStress, setMaxContactStress] = useState(800);
  const [maxBendingStress, setMaxBendingStress] = useState(200);

  useAnimFrame(() => {
    if (!paused) {
      setVibration(Math.sin(Date.now() * 0.01) * 0.5 + Math.random() * 0.3);
      setNoiseLevel(20 + rpm * 0.3 + Math.random() * 5);
      setOilTemp(45 + rpm * 0.05 + Math.sin(Date.now() * 0.002) * 2);
      setTemperature(25 + rpm * 0.03);
      setMaxContactStress(800 + rpm * 0.5 + torque * 0.2);
      setMaxBendingStress(200 + torque * 0.5);
    }
  });

  const transmittedPower = useMemo(() => (2 * Math.PI * rpm * torque) / 60000, [rpm, torque]);
  const stressHistory = useMemo(() => Array.from({ length: 50 }, (_, i) => ({ time: i, bending: maxBendingStress + Math.sin(i * 0.3) * 20 + Math.random() * 5, contact: maxContactStress + Math.cos(i * 0.2) * 30 + Math.random() * 10 })), [maxBendingStress, maxContactStress]);
  const gearData = useMemo(() => [
    { name: 'Driver', teeth: 24, rpm, torque, power: transmittedPower },
    { name: 'Driven 1', teeth: 12, rpm: rpm * 2, torque: torque / 2 * efficiency / 100, power: transmittedPower * efficiency / 100 },
    { name: 'Driven 2', teeth: 18, rpm: rpm * 1.333, torque: torque / 1.333 * efficiency / 100, power: transmittedPower * efficiency / 100 },
    { name: 'Idler', teeth: 8, rpm: rpm * 3, torque: torque / 3 * efficiency / 100, power: transmittedPower * (efficiency / 100) ** 2 },
  ], [rpm, torque, efficiency, transmittedPower]);

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 280px', gap: 12, height: '100%' }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ ...gp(), flex: 1, minHeight: 400, position: 'relative' }}>
          <div style={{ position: 'absolute', top: 12, left: 12, zIndex: 10, display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            <ToggleBtn active={!paused} color={NEON_GREEN} label={paused ? '▶ Play' : '⏸ Pause'} onClick={() => setPaused(!paused)} />
            <ToggleBtn active={showLabels} color={NEON_BLUE} label="Labels" onClick={() => setShowLabels(!showLabels)} />
            <ToggleBtn active={showForces} color={NEON_ORANGE} label="Forces" onClick={() => setShowForces(!showForces)} />
          </div>
          <GearTrain3DScene rpm={paused ? 0 : rpm * animSpeed} />
          {showLabels && (
            <div style={{ position: 'absolute', bottom: 12, left: 12, right: 12, display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              {gearData.map((g, i) => (
                <div key={i} style={{ ...gp(), padding: '6px 10px', fontSize: 10, fontFamily: 'monospace' }}>
                  <div style={{ color: [NEON_GREEN, NEON_BLUE, NEON_ORANGE, NEON_PURPLE][i], fontWeight: 700 }}>{g.name}</div>
                  <div style={{ color: '#888' }}>Z={g.teeth} | RPM={g.rpm.toFixed(0)} | t={g.torque.toFixed(1)}Nm</div>
                </div>
              ))}
            </div>
          )}
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 8 }}>
          <Metric label="Power" value={transmittedPower.toFixed(2)} unit="kW" color={NEON_GREEN} icon={<Zap size={14} />} />
          <Metric label="Contact" value={maxContactStress.toFixed(0)} unit="MPa" color={NEON_ORANGE} icon={<Target size={14} />} />
          <Metric label="Bending" value={maxBendingStress.toFixed(0)} unit="MPa" color={NEON_RED} icon={<Activity size={14} />} />
          <Metric label="Efficiency" value={efficiency.toFixed(1)} unit="%" color={NEON_BLUE} icon={<TrendingUp size={14} />} />
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: '#888', marginBottom: 8 }}>STRESS HISTORY</div>
          <ResponsiveContainer width="100%" height={120}>
            <AreaChart data={stressHistory}><CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="time" stroke="#444" tick={{ fontSize: 9, fill: '#666' }} /><YAxis stroke="#444" tick={{ fontSize: 9, fill: '#666' }} /><Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 11 }} /><Area type="monotone" dataKey="bending" stroke={NEON_RED} fill={`${NEON_RED}20`} strokeWidth={1.5} /><Area type="monotone" dataKey="contact" stroke={NEON_ORANGE} fill={`${NEON_ORANGE}20`} strokeWidth={1.5} /></AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, overflowY: 'auto', maxHeight: '100%' }}>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}><Cog size={14} /> GEAR PARAMETERS</div>
          <Slider label="Input RPM" value={rpm} min={0} max={5000} step={10} unit="rpm" onChange={setRpm} />
          <Slider label="Torque" value={torque} min={0} max={500} step={5} unit="Nm" onChange={setTorque} />
          <Slider label="Module" value={module} min={0.5} max={10} step={0.5} unit="mm" onChange={setModule} />
          <Slider label="Pressure Angle" value={pressureAngle} min={14.5} max={25} step={0.5} unit="deg" onChange={setPressureAngle} />
          <Slider label="Shaft Dia" value={shaftDia} min={10} max={100} step={1} unit="mm" onChange={setShaftDia} />
          <Slider label="Face Width" value={faceWidth} min={5} max={100} step={1} unit="mm" onChange={setFaceWidth} />
          <Slider label="Helix Angle" value={helixAngle} min={0} max={45} step={1} unit="deg" onChange={setHelixAngle} />
          <Slider label="Backlash" value={backlash} min={0} max={0.5} step={0.01} unit="mm" onChange={setBacklash} />
          <Slider label="Root Fillet" value={rootFillet} min={0.2} max={0.8} step={0.01} unit="mm" onChange={setRootFillet} />
          <Slider label="Surface Finish" value={surfaceFinish} min={0.1} max={12.5} step={0.1} unit="Ra" onChange={setSurfaceFinish} />
          <Slider label="Speed Factor" value={animSpeed} min={0.1} max={5} step={0.1} unit="x" onChange={setAnimSpeed} />
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_ORANGE, marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}><Flame size={14} /> THERMAL</div>
          <Slider label="Oil Temp" value={oilTemp} min={20} max={120} step={1} unit="C" onChange={setOilTemp} color={NEON_ORANGE} />
          <Slider label="Dynamic Factor" value={dynamicFactor} min={1} max={2} step={0.05} unit="Kv" onChange={setDynamicFactor} color={NEON_BLUE} />
          <Slider label="Safety Factor" value={safetyFactor} min={1} max={5} step={0.1} unit="SF" onChange={setSafetyFactor} color={safetyFactor >= 2 ? NEON_GREEN : NEON_RED} />
          <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 8 }}>
            <StatusDot active={temperature < 80} label="Temp OK" />
            <StatusDot active={oilTemp < 90} label="Oil OK" />
          </div>
        </div>
      </div>
    </div>
  );
}

/* ═══════════ TAB 2: 2D GEAR SYSTEM ═══════════ */
function Gear2D({ cx, cy, r, teeth, angle, color, label }: { cx: number; cy: number; r: number; teeth: number; angle: number; color: string; label: string }) {
  const toothH = r * 0.15;
  const points: string[] = [];
  for (let i = 0; i < teeth; i++) {
    const a1 = angle + (i / teeth) * Math.PI * 2;
    const a2 = angle + ((i + 0.3) / teeth) * Math.PI * 2;
    const a3 = angle + ((i + 0.5) / teeth) * Math.PI * 2;
    const a4 = angle + ((i + 0.8) / teeth) * Math.PI * 2;
    points.push(`${cx + Math.cos(a1) * r},${cy + Math.sin(a1) * r}`);
    points.push(`${cx + Math.cos(a2) * (r + toothH)},${cy + Math.sin(a2) * (r + toothH)}`);
    points.push(`${cx + Math.cos(a3) * (r + toothH)},${cy + Math.sin(a3) * (r + toothH)}`);
    points.push(`${cx + Math.cos(a4) * r},${cy + Math.sin(a4) * r}`);
  }
  return (
    <g>
      <polygon points={points.join(' ')} fill={`${color}30`} stroke={color} strokeWidth={1.5} />
      <circle cx={cx} cy={cy} r={r * 0.15} fill="#111" stroke={color} strokeWidth={1.5} />
      <line x1={cx} y1={cy} x2={cx + Math.cos(angle) * r * 0.7} y2={cy + Math.sin(angle) * r * 0.7} stroke={color} strokeWidth={2} />
      <text x={cx} y={cy - r - toothH - 8} textAnchor="middle" fill={color} fontSize={10} fontFamily="monospace">{label}</text>
    </g>
  );
}

function TabGearSystem() {
  const [rpm, setRpm] = useState(60);
  const [loadTorque, setLoadTorque] = useState(100);
  const [frictionCoef, setFrictionCoef] = useState(0.04);
  const [numStages, setNumStages] = useState(3);
  const [showMeshPts, setShowMeshPts] = useState(true);
  const [showPowerFlow, setShowPowerFlow] = useState(true);
  const [serviceFactor, setServiceFactor] = useState(1.25);
  const [gearModule, setGearModule] = useState(2.5);
  const [faceWidth, setFaceWidth] = useState(25);
  const [operatingTemp, setOperatingTemp] = useState(60);
  const [designLife, setDesignLife] = useState(20000);
  const [angle1, setAngle1] = useState(0);

  useAnimFrame(dt => setAngle1(a => a + (rpm * 2 * Math.PI / 60) * dt));

  const gears = useMemo(() => [
    { teeth: 24, r: 60, cx: 150, cy: 200, color: NEON_GREEN, label: 'Z1=24' },
    { teeth: 12, r: 30, cx: 240, cy: 200, color: NEON_BLUE, label: 'Z2=12' },
    { teeth: 36, r: 90, cx: 370, cy: 200, color: NEON_ORANGE, label: 'Z3=36' },
    { teeth: 18, r: 45, cx: 510, cy: 200, color: NEON_PURPLE, label: 'Z4=18' },
    { teeth: 30, r: 75, cx: 640, cy: 200, color: NEON_CYAN, label: 'Z5=30' },
  ].slice(0, numStages + 2), [numStages]);

  const angles = useMemo(() => {
    const a = [angle1];
    for (let i = 1; i < gears.length; i++) a.push(-a[i - 1] * (gears[i - 1].teeth / gears[i].teeth));
    return a;
  }, [angle1, gears]);

  const totalRatio = useMemo(() => gears.slice(1).reduce((acc, g, i) => acc * gears[i].teeth / g.teeth, 1), [gears]);
  const stageEff = useMemo(() => gears.slice(1).map(() => (1 - frictionCoef * Math.PI / Math.cos(0)) * 100), [frictionCoef, gears]);
  const overallEff = useMemo(() => stageEff.reduce((a, b) => a * b / 100, 1) * 100, [stageEff]);
  const inputPower = (loadTorque * rpm * 2 * Math.PI) / 60;
  const effData = stageEff.map((e, i) => ({ stage: `S${i + 1}`, eff: e, loss: 100 - e }));
  const torqueData = gears.map((g, i) => ({
    name: `G${i + 1}`,
    torque: i === 0 ? loadTorque : loadTorque * gears.slice(1, i + 1).reduce((a, gg, j) => a * gears[j].teeth / gg.teeth, 1) * overallEff / 100,
  }));

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 260px', gap: 12, height: '100%' }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ ...gp(), flex: 1, minHeight: 380, position: 'relative' }}>
          <div style={{ position: 'absolute', top: 8, left: 8, zIndex: 10, display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            <ToggleBtn active={showMeshPts} color={NEON_ORANGE} label="Mesh Pts" onClick={() => setShowMeshPts(!showMeshPts)} />
            <ToggleBtn active={showPowerFlow} color={NEON_CYAN} label="Power Flow" onClick={() => setShowPowerFlow(!showPowerFlow)} />
          </div>
          <svg width="100%" height="100%" viewBox="0 0 800 400">
            <rect width="800" height="400" fill="#0a0a1a" />
            {gears.map((g, i) => <Gear2D key={i} cx={g.cx} cy={g.cy} r={g.r} teeth={g.teeth} angle={angles[i]} color={g.color} label={g.label} />)}
            {showMeshPts && gears.slice(1).map((g, i) => {
              const prev = gears[i];
              const mx = (prev.cx + g.cx) / 2;
              const my = (prev.cy + g.cy) / 2;
              return (
                <g key={`m-${i}`}>
                  <circle cx={mx} cy={my} r={4} fill={NEON_ORANGE} opacity={0.5 + Math.sin(angle1 * 5) * 0.3}>
                    <animate attributeName="r" values="3;6;3" dur="1s" repeatCount="indefinite" />
                  </circle>
                  <text x={mx} y={my - 12} textAnchor="middle" fill={NEON_ORANGE} fontSize={8} fontFamily="monospace">Mesh</text>
                </g>
              );
            })}
            {showPowerFlow && (
              <g>
                <line x1={gears[0].cx} y1={350} x2={gears[gears.length - 1].cx} y2={350} stroke={NEON_CYAN} strokeWidth={3} strokeDasharray="8 4" opacity={0.6}>
                  <animate attributeName="stroke-dashoffset" from="0" to="-24" dur="1s" repeatCount="indefinite" />
                </line>
                <text x={(gears[0].cx + gears[gears.length - 1].cx) / 2} y={370} textAnchor="middle" fill={NEON_CYAN} fontSize={10} fontFamily="monospace">
                  {(inputPower / 1000).toFixed(2)} kW
                </text>
              </g>
            )}
          </svg>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
          <div style={gp()}>
            <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_ORANGE, marginBottom: 6 }}>STAGE EFFICIENCY</div>
            <ResponsiveContainer width="100%" height={120}>
              <BarChart data={effData}><CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="stage" stroke="#444" tick={{ fontSize: 9, fill: '#666' }} /><YAxis stroke="#444" tick={{ fontSize: 9, fill: '#666' }} domain={[90, 100]} /><Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 11 }} /><Bar dataKey="eff" fill={NEON_GREEN} /></BarChart>
            </ResponsiveContainer>
          </div>
          <div style={gp()}>
            <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_BLUE, marginBottom: 6 }}>TORQUE PER GEAR</div>
            <ResponsiveContainer width="100%" height={120}>
              <BarChart data={torqueData}><CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="name" stroke="#444" tick={{ fontSize: 9, fill: '#666' }} /><YAxis stroke="#444" tick={{ fontSize: 9, fill: '#666' }} /><Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 11 }} /><Bar dataKey="torque" fill={NEON_ORANGE} /></BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, overflowY: 'auto' }}>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 8 }}><Settings size={14} /> GEAR CONFIG</div>
          <Slider label="Input RPM" value={rpm} min={0} max={5000} step={10} unit="rpm" onChange={setRpm} />
          <Slider label="Load Torque" value={loadTorque} min={10} max={500} step={5} unit="Nm" onChange={setLoadTorque} />
          <Slider label="Module" value={gearModule} min={0.5} max={10} step={0.5} unit="mm" onChange={setGearModule} />
          <Slider label="Friction" value={frictionCoef} min={0.01} max={0.15} step={0.005} unit="u" onChange={setFrictionCoef} color={NEON_ORANGE} />
          <Slider label="Stages" value={numStages} min={1} max={4} step={1} unit="" onChange={setNumStages} />
          <Slider label="Face Width" value={faceWidth} min={5} max={100} step={1} unit="mm" onChange={setFaceWidth} />
          <Slider label="Service Factor" value={serviceFactor} min={1} max={2} step={0.05} unit="SF" onChange={setServiceFactor} />
          <Slider label="Design Life" value={designLife} min={1000} max={100000} step={1000} unit="hrs" onChange={setDesignLife} />
          <Slider label="Operating Temp" value={operatingTemp} min={-20} max={200} step={5} unit="C" onChange={setOperatingTemp} color={NEON_ORANGE} />
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_PURPLE, marginBottom: 8 }}><TrendingUp size={14} /> RESULTS</div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6 }}>
            <Metric label="Total Ratio" value={totalRatio.toFixed(2)} unit=":1" color={NEON_GREEN} />
            <Metric label="Overall Eff" value={overallEff.toFixed(1)} unit="%" color={NEON_BLUE} />
            <Metric label="Input Power" value={(inputPower / 1000).toFixed(2)} unit="kW" color={NEON_ORANGE} />
            <Metric label="Output RPM" value={(rpm / totalRatio).toFixed(1)} unit="rpm" color={NEON_PURPLE} />
            <Metric label="Output Torque" value={(loadTorque * totalRatio * overallEff / 100).toFixed(1)} unit="Nm" color={NEON_CYAN} />
            <Metric label="Mesh Freq" value={(rpm * 24 / 60).toFixed(0)} unit="Hz" color={NEON_RED} />
          </div>
        </div>
      </div>
    </div>
  );
}

/* ═══════════ TAB 3: FEA STRESS ANALYSIS ═══════════ */
function TabFEAStress() {
  const [loadForce, setLoadForce] = useState(10000);
  const [beamLen, setBeamLen] = useState(1000);
  const [beamH, setBeamH] = useState(100);
  const [beamW, setBeamW] = useState(50);
  const [youngMod, setYoungMod] = useState(200000);
  const [yieldStr, setYieldStr] = useState(350);
  const [meshDensity, setMeshDensity] = useState(20);
  const [supportType, setSupportType] = useState('cantilever');
  const [loadType, setLoadType] = useState('point');
  const [showDeflection, setShowDeflection] = useState(true);
  const [showContours, setShowContours] = useState(true);
  const [showHole, setShowHole] = useState(false);
  const [stressConc, setStressConc] = useState(2.5);
  const [holePos, setHolePos] = useState(500);
  const [holeDia, setHoleDia] = useState(20);
  const [animLoad, setAnimLoad] = useState(true);
  const [loadAmp, setLoadAmp] = useState(1);
  const [animPhase, setAnimPhase] = useState(0);
  const [maxDisp, setMaxDisp] = useState(0);
  const [vmMax, setVmMax] = useState(0);
  const [sf, setSf] = useState(2);
  const [numElems, setNumElems] = useState(400);
  const [convergence, setConvergence] = useState(98.5);

  useAnimFrame(dt => { if (animLoad) setAnimPhase(p => p + dt * 2); });

  useEffect(() => {
    const I = (beamW * beamH ** 3) / 12;
    const P = loadForce * loadAmp * (animLoad ? (0.8 + 0.2 * Math.sin(animPhase)) : 1);
    const d = supportType === 'cantilever' ? (P * beamLen ** 3) / (3 * youngMod * I) : (5 * P * beamLen ** 4) / (384 * youngMod * I);
    const s = supportType === 'cantilever' ? (P * beamLen * (beamH / 2)) / I : (3 * P * beamLen * (beamH / 2)) / (2 * I);
    const sFinal = showHole ? s * stressConc : s;
    setMaxDisp(d); setVmMax(sFinal); setSf(yieldStr / (sFinal / 1000 || 1));
    setNumElems(Math.floor(meshDensity ** 2 * 0.5)); setConvergence(95 + Math.random() * 4.5);
  }, [loadForce, beamLen, beamH, beamW, youngMod, yieldStr, supportType, loadAmp, animPhase, animLoad, showHole, stressConc, meshDensity]);

  const curve = useMemo(() => Array.from({ length: 50 }, (_, i) => {
    const t = i / 49; const x = t * beamLen;
    let d = supportType === 'cantilever' ? maxDisp * (1 - (1 - t) ** 2) * (3 - (1 - t)) : maxDisp * 16 * t ** 2 * (1 - t) ** 2;
    const s = vmMax * Math.sin(Math.PI * t) * (1 + (showHole && Math.abs(x - holePos) < holeDia * 2 ? stressConc * 0.5 : 0));
    return { pos: x, deflection: d * 1000, stress: s };
  }), [beamLen, maxDisp, vmMax, supportType, showHole, holePos, holeDia, stressConc]);

  const stressColor = (t: number) => t < 0.2 ? NEON_BLUE : t < 0.4 ? NEON_GREEN : t < 0.6 ? '#ffff00' : t < 0.8 ? NEON_ORANGE : NEON_RED;

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 260px', gap: 12, height: '100%' }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ ...gp(), flex: 1, minHeight: 250, position: 'relative' }}>
          <div style={{ position: 'absolute', top: 8, left: 8, zIndex: 10, display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            <ToggleBtn active={showDeflection} color={NEON_GREEN} label="Deflection" onClick={() => setShowDeflection(!showDeflection)} />
            <ToggleBtn active={showContours} color={NEON_ORANGE} label="Contours" onClick={() => setShowContours(!showContours)} />
            <ToggleBtn active={showHole} color={NEON_RED} label="Hole" onClick={() => setShowHole(!showHole)} />
            <ToggleBtn active={animLoad} color={NEON_CYAN} label="Animate" onClick={() => setAnimLoad(!animLoad)} />
          </div>
          <svg width="100%" height="100%" viewBox="0 0 800 300">
            <rect width="800" height="300" fill="#0a0a1a" />
            {showContours && curve.map((pt, i) => {
              const x = 80 + (i / 49) * 640; const ratio = pt.stress / (vmMax || 1);
              const d = showDeflection ? pt.deflection * 0.5 * (i / 49) : 0;
              return <rect key={i} x={x - 7} y={120 + d} width={14} height={beamH * 0.8} fill={stressColor(ratio)} opacity={0.5 + 0.5 * ratio} />;
            })}
            {!showContours && <rect x={80} y={120} width={640} height={beamH * 0.8} fill="#222" stroke="#444" strokeWidth={1} rx={2} />}
            {showHole && (<g>
              <circle cx={80 + (holePos / beamLen) * 640} cy={120 + beamH * 0.4} r={holeDia * 0.4} fill="#0a0a1a" stroke={NEON_RED} strokeWidth={1} strokeDasharray="4 2" />
              <circle cx={80 + (holePos / beamLen) * 640} cy={120 + beamH * 0.4} r={holeDia * 0.8} fill="none" stroke={NEON_RED} strokeWidth={1} strokeDasharray="3 3" opacity={0.5 + Math.sin(animPhase * 3) * 0.3}>
                <animate attributeName="r" values={`${holeDia * 0.6};${holeDia * 1.2};${holeDia * 0.6}`} dur="2s" repeatCount="indefinite" />
              </circle>
              <text x={80 + (holePos / beamLen) * 640} y={120 + beamH * 0.4 - holeDia * 0.8 - 8} textAnchor="middle" fill={NEON_RED} fontSize={9} fontFamily="monospace">Kt={stressConc.toFixed(1)}</text>
            </g>)}
            {supportType === 'cantilever' ? (<g>
              <polygon points="80,115 80,240 60,240 70,115" fill="#333" stroke="#555" strokeWidth={1} />
              <line x1={60} y1={245} x2={90} y2={245} stroke="#555" strokeWidth={2} />
            </g>) : (<g>
              <polygon points="75,240 85,240 80,250" fill="#333" stroke="#555" strokeWidth={1} />
              <circle cx={80} cy={250} r={3} fill="#555" />
              <polygon points="715,240 725,240 720,250" fill="#333" stroke="#555" strokeWidth={1} />
              <circle cx={720} cy={250} r={3} fill="#555" />
            </g>)}
            {loadType === 'point' ? (<g>{[1, 2, 3].map(i => { const x = 80 + 640 * (i / 4); return <g key={i}><line x1={x} y1={70} x2={x} y2={115} stroke={NEON_ORANGE} strokeWidth={2} /><polygon points={`${x - 4},115 ${x + 4},115 ${x},120`} fill={NEON_ORANGE} /></g>; })}</g>) : (<g>{Array.from({ length: 20 }, (_, i) => { const x = 80 + (i / 19) * 640; return <g key={i}><line x1={x} y1={80} x2={x} y2={115} stroke={NEON_ORANGE} strokeWidth={1.5} opacity={0.5 + Math.sin(animPhase + i * 0.3) * 0.3} /><polygon points={`${x - 3},115 ${x + 3},115 ${x},120`} fill={NEON_ORANGE} /></g>; })}</g>)}
            <g>{[NEON_BLUE, NEON_GREEN, '#ffff00', NEON_ORANGE, NEON_RED].map((c, i) => <g key={i}><rect x={700} y={20 + i * 18} width={12} height={12} fill={c} rx={2} /></g>)}</g>
          </svg>
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_ORANGE, marginBottom: 6 }}>DEFLECTION & STRESS</div>
          <ResponsiveContainer width="100%" height={120}>
            <AreaChart data={curve.map(d => ({ pos: d.pos.toFixed(0), deflection: d.deflection, stress: d.stress }))}>
              <CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="pos" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} />
              <YAxis yAxisId="left" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><YAxis yAxisId="right" orientation="right" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} />
              <Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} />
              <Area yAxisId="left" type="monotone" dataKey="deflection" stroke={NEON_GREEN} fill={`${NEON_GREEN}20`} strokeWidth={1.5} name="Deflection mm" />
              <Area yAxisId="right" type="monotone" dataKey="stress" stroke={NEON_RED} fill={`${NEON_RED}20`} strokeWidth={1.5} name="Stress MPa" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 8 }}>
          <Metric label="Max Defl" value={maxDisp.toFixed(3)} unit="mm" color={NEON_GREEN} icon={<ArrowDown size={14} />} />
          <Metric label="Von Mises" value={vmMax.toFixed(1)} unit="MPa" color={NEON_ORANGE} icon={<Target size={14} />} />
          <Metric label="Safety" value={sf.toFixed(2)} unit="SF" color={sf > 2 ? NEON_GREEN : NEON_RED} icon={<Shield size={14} />} />
          <Metric label="Elements" value={numElems} unit="FE" color={NEON_BLUE} icon={<Grid3x3 size={14} />} />
        </div>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, overflowY: 'auto' }}>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 8 }}><Layers size={14} /> BEAM PARAMETERS</div>
          <Slider label="Load Force" value={loadForce} min={100} max={100000} step={100} unit="N" onChange={setLoadForce} />
          <Slider label="Beam Length" value={beamLen} min={100} max={3000} step={10} unit="mm" onChange={setBeamLen} />
          <Slider label="Height" value={beamH} min={20} max={300} step={5} unit="mm" onChange={setBeamH} />
          <Slider label="Width" value={beamW} min={10} max={200} step={5} unit="mm" onChange={setBeamW} />
          <Slider label="Young's Mod" value={youngMod} min={1000} max={400000} step={1000} unit="MPa" onChange={setYoungMod} color={NEON_BLUE} />
          <Slider label="Yield Str" value={yieldStr} min={50} max={2000} step={10} unit="MPa" onChange={setYieldStr} color={NEON_ORANGE} />
          <Slider label="Load Amp" value={loadAmp} min={0.1} max={3} step={0.1} unit="x" onChange={setLoadAmp} color={NEON_RED} />
          <Slider label="Mesh" value={meshDensity} min={5} max={50} step={1} unit="" onChange={setMeshDensity} />
          <div style={{ marginTop: 4 }}>
            <select value={supportType} onChange={e => setSupportType(e.target.value)} style={{ width: '100%', background: '#111', color: NEON_GREEN, border: `1px solid ${BORDER_GLOW}`, borderRadius: 6, padding: '4px 8px', fontFamily: 'monospace', fontSize: 11, marginBottom: 4 }}>
              <option value="cantilever">Cantilever</option><option value="simply-supported">Simply Supported</option>
            </select>
            <select value={loadType} onChange={e => setLoadType(e.target.value)} style={{ width: '100%', background: '#111', color: NEON_BLUE, border: `1px solid ${BORDER_GLOW}`, borderRadius: 6, padding: '4px 8px', fontFamily: 'monospace', fontSize: 11 }}>
              <option value="point">Point Load</option><option value="distributed">Distributed</option>
            </select>
          </div>
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_RED, marginBottom: 8 }}><AlertTriangle size={14} /> STRESS CONCENTRATION</div>
          <Slider label="Kt Factor" value={stressConc} min={1} max={5} step={0.1} unit="x" onChange={setStressConc} color={NEON_RED} />
          {showHole && <><Slider label="Hole Pos" value={holePos} min={50} max={beamLen - 50} step={10} unit="mm" onChange={setHolePos} /><Slider label="Hole Dia" value={holeDia} min={5} max={50} step={1} unit="mm" onChange={setHoleDia} /></>}
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_PURPLE, marginBottom: 8 }}>CONVERGENCE</div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 6 }}>
            <div style={{ flex: 1, height: 8, background: '#222', borderRadius: 4, overflow: 'hidden' }}>
              <div style={{ width: `${convergence}%`, height: '100%', background: `linear-gradient(90deg, ${NEON_BLUE}, ${NEON_GREEN})`, borderRadius: 4 }} />
            </div>
            <span style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN }}>{convergence.toFixed(1)}%</span>
          </div>
          <div style={{ fontSize: 10, fontFamily: 'monospace', color: '#888' }}>
            <div>Nodes: {numElems * 2} | DOFs: {numElems * 6}</div>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ═══════════ TAB 4: THERMAL SIMULATION ═══════════ */
function TabThermalSim() {
  const [ambientTemp, setAmbientTemp] = useState(25);
  const [heatSource, setHeatSource] = useState(500);
  const [thermalCond, setThermalCond] = useState(50);
  const [convCoeff, setConvCoeff] = useState(25);
  const [thickness, setThickness] = useState(20);
  const [finCount, setFinCount] = useState(8);
  const [finHeight, setFinHeight] = useState(30);
  const [finThick, setFinThick] = useState(2);
  const [flowRate, setFlowRate] = useState(1.5);
  const [simTime, setSimTime] = useState(0);
  const [showContours, setShowContours] = useState(true);
  const [showHeatFlow, setShowHeatFlow] = useState(true);
  const [showExpansion, setShowExpansion] = useState(false);
  const [maxTemp, setMaxTemp] = useState(0);
  const [heatFlux, setHeatFlux] = useState(0);
  const [thermalRes, setThermalRes] = useState(0);
  const [finEff, setFinEff] = useState(0);

  useAnimFrame(dt => setSimTime(t => t + dt));

  useEffect(() => {
    const Rcond = thickness / (thermalCond * 0.01); const Rconv = 1 / (convCoeff * 0.01);
    const totalR = Rcond + Rconv; const ht = heatSource / totalR;
    const Tbase = ambientTemp + ht * Rconv;
    const m = Math.sqrt((2 * convCoeff * 0.01) / (thermalCond * finThick / 1000));
    const eff = Math.tanh(m * finHeight / 1000) / (m * finHeight / 1000);
    setMaxTemp(Tbase); setHeatFlux(ht); setThermalRes(totalR); setFinEff(Math.min(0.95, eff));
  }, [ambientTemp, heatSource, thermalCond, convCoeff, thickness, finCount, finHeight, finThick]);

  const tempGrid = useMemo(() => {
    const grid: { x: number; y: number; temp: number }[] = [];
    for (let i = 0; i < 20; i++) for (let j = 0; j < 10; j++) {
      const dist = Math.sqrt(((i - 10) / 10) ** 2 + ((j - 5) / 5) ** 2);
      grid.push({ x: i, y: j, temp: maxTemp - (maxTemp - ambientTemp) * dist + Math.sin(simTime + i * 0.5) * 2 });
    }
    return grid;
  }, [maxTemp, ambientTemp, simTime]);

  const tempToColor = (t: number) => { const r = (t - ambientTemp) / (maxTemp - ambientTemp || 1); return r < 0.25 ? NEON_BLUE : r < 0.5 ? NEON_GREEN : r < 0.75 ? NEON_ORANGE : NEON_RED; };
  const tempHistory = useMemo(() => Array.from({ length: 60 }, (_, i) => ({ time: i, maxT: maxTemp + Math.sin(simTime - i * 0.1) * 5 - i * 0.3, minT: ambientTemp + (maxTemp - ambientTemp) * 0.1 + Math.cos(simTime - i * 0.1) * 3 })), [maxTemp, ambientTemp, simTime]);

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 260px', gap: 12, height: '100%' }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ ...gp(), flex: 1, minHeight: 300, position: 'relative' }}>
          <div style={{ position: 'absolute', top: 8, left: 8, zIndex: 10, display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            <ToggleBtn active={showContours} color={NEON_ORANGE} label="Contours" onClick={() => setShowContours(!showContours)} />
            <ToggleBtn active={showHeatFlow} color={NEON_RED} label="Heat Flow" onClick={() => setShowHeatFlow(!showHeatFlow)} />
            <ToggleBtn active={showExpansion} color={NEON_GREEN} label="Expansion" onClick={() => setShowExpansion(!showExpansion)} />
          </div>
          <svg width="100%" height="100%" viewBox="0 0 700 300">
            <rect width="700" height="300" fill="#0a0a1a" />
            {showContours && tempGrid.map((cell, i) => (<rect key={i} x={50 + cell.x * 28} y={30 + cell.y * 24} width={28} height={24} fill={tempToColor(cell.temp)} opacity={0.5 + 0.3 * Math.sin(simTime + i * 0.1)} rx={2} />))}
            {Array.from({ length: finCount }, (_, i) => {
              const x = 80 + i * (540 / finCount);
              const fh = showExpansion ? finHeight * (1 + (maxTemp - ambientTemp) * 12e-6 * 0.1) : finHeight;
              return (<g key={i}><rect x={x - finThick * 2} y={200} width={finThick * 4} height={-fh * 0.8} fill={`${NEON_ORANGE}40`} stroke={NEON_ORANGE} strokeWidth={1} rx={1} />
                {showHeatFlow && <line x1={x} y1={200 - fh * 0.8} x2={x} y2={200 - fh * 0.8 - 15} stroke={NEON_RED} strokeWidth={1.5} opacity={0.4 + Math.sin(simTime * 2 + i) * 0.3} strokeDasharray="3 3" />}</g>);
            })}
            <rect x={50} y={200} width={600} height={thickness * 1.5} fill={`${NEON_ORANGE}30`} stroke={NEON_ORANGE} strokeWidth={1} rx={2} />
            <rect x={280} y={210 + thickness * 1.5} width={140} height={30} fill={`${NEON_RED}40`} stroke={NEON_RED} strokeWidth={1.5} rx={3}><animate attributeName="opacity" values="0.5;0.8;0.5" dur="2s" repeatCount="indefinite" /></rect>
            <text x={350} y={230 + thickness * 1.5} textAnchor="middle" fill={NEON_RED} fontSize={9} fontFamily="monospace">Heat: {heatSource}W</text>
            {Array.from({ length: 8 }, (_, i) => { const t = i / 7; return <g key={i}><rect x={660} y={20 + i * 30} width={16} height={16} fill={tempToColor(ambientTemp + t * (maxTemp - ambientTemp))} rx={3} /><text x={680} y={32 + i * 30} fill="#888" fontSize={7} fontFamily="monospace">{(ambientTemp + t * (maxTemp - ambientTemp)).toFixed(0)}</text></g>; })}
            <text x={350} y={290} textAnchor="middle" fill="#666" fontSize={9} fontFamily="monospace">t={simTime.toFixed(1)}s | Max: {maxTemp.toFixed(1)}C | Flux: {heatFlux.toFixed(0)} W/m2</text>
          </svg>
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_ORANGE, marginBottom: 6 }}>TEMPERATURE HISTORY</div>
          <ResponsiveContainer width="100%" height={120}>
            <AreaChart data={tempHistory}><CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="time" stroke="#444" tick={{ fontSize: 9, fill: '#666' }} /><YAxis stroke="#444" tick={{ fontSize: 9, fill: '#666' }} /><Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 11 }} /><Area type="monotone" dataKey="maxT" stroke={NEON_RED} fill={`${NEON_RED}20`} name="Max C" /><Area type="monotone" dataKey="minT" stroke={NEON_BLUE} fill={`${NEON_BLUE}20`} name="Min C" /></AreaChart>
          </ResponsiveContainer>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 8 }}>
          <Metric label="Max Temp" value={maxTemp.toFixed(1)} unit="C" color={NEON_RED} icon={<Flame size={14} />} />
          <Metric label="Heat Flux" value={heatFlux.toFixed(0)} unit="W/m2" color={NEON_ORANGE} icon={<TrendingUp size={14} />} />
          <Metric label="Fin Eff" value={(finEff * 100).toFixed(1)} unit="%" color={NEON_GREEN} icon={<Target size={14} />} />
          <Metric label="R-thermal" value={thermalRes.toFixed(3)} unit="K/W" color={NEON_BLUE} icon={<Activity size={14} />} />
        </div>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, overflowY: 'auto' }}>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_ORANGE, marginBottom: 8 }}><Flame size={14} /> THERMAL PARAMETERS</div>
          <Slider label="Ambient Temp" value={ambientTemp} min={-20} max={60} step={1} unit="C" onChange={setAmbientTemp} color={NEON_BLUE} />
          <Slider label="Heat Source" value={heatSource} min={0} max={5000} step={50} unit="W" onChange={setHeatSource} color={NEON_RED} />
          <Slider label="Thermal Cond" value={thermalCond} min={0.1} max={400} step={1} unit="W/mK" onChange={setThermalCond} color={NEON_ORANGE} />
          <Slider label="Convection" value={convCoeff} min={5} max={500} step={5} unit="W/m2K" onChange={setConvCoeff} color={NEON_GREEN} />
          <Slider label="Thickness" value={thickness} min={1} max={100} step={1} unit="mm" onChange={setThickness} />
          <Slider label="Flow Rate" value={flowRate} min={0.1} max={10} step={0.1} unit="m/s" onChange={setFlowRate} color={NEON_CYAN} />
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 8 }}><Target size={14} /> HEAT SINK FINS</div>
          <Slider label="Fin Count" value={finCount} min={2} max={20} step={1} unit="" onChange={setFinCount} />
          <Slider label="Fin Height" value={finHeight} min={5} max={80} step={1} unit="mm" onChange={setFinHeight} color={NEON_GREEN} />
          <Slider label="Fin Thickness" value={finThick} min={0.5} max={5} step={0.5} unit="mm" onChange={setFinThick} />
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_PURPLE, marginBottom: 8 }}>ANALYSIS</div>
          <div style={{ fontSize: 10, fontFamily: 'monospace', color: '#888' }}>
            <div>dL = {(12e-6 * (maxTemp - ambientTemp) * 100).toFixed(4)} mm/m</div>
            <div>Thermal Stress: {(200000 * 12e-6 * (maxTemp - ambientTemp) / 1000).toFixed(1)} MPa</div>
            <div>Biot: {(convCoeff * thickness / 1000 / thermalCond).toFixed(3)}</div>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ═══════════ TAB 5: VIBRATION ANALYSIS ═══════════ */
function TabVibration() {
  const [exciteFreq, setExciteFreq] = useState(50);
  const [amplitude, setAmplitude] = useState(1);
  const [damping, setDamping] = useState(0.05);
  const [natFreq, setNatFreq] = useState(50);
  const [mass, setMass] = useState(10);
  const [stiffness, setStiffness] = useState(1000);
  const [showTime, setShowTime] = useState(true);
  const [showFFT, setShowFFT] = useState(true);
  const [showModes, setShowModes] = useState(true);
  const [showPhase, setShowPhase] = useState(false);
  const [modeMix, setModeMix] = useState(1);
  const [beamNodes, setBeamNodes] = useState(20);
  const [phase, setPhase] = useState(0);

  useAnimFrame(dt => setPhase(p => p + exciteFreq * 2 * Math.PI * dt));

  const ratio = exciteFreq / natFreq;
  const H = 1 / Math.sqrt((1 - ratio ** 2) ** 2 + (2 * damping * ratio) ** 2);
  const dispRMS = (amplitude * H) / Math.sqrt(2);
  const velRMS = dispRMS * exciteFreq * 2 * Math.PI;
  const accRMS = velRMS * exciteFreq * 2 * Math.PI;

  const timeData = useMemo(() => Array.from({ length: 100 }, (_, i) => {
    const t = i / 100;
    return { time: (t * 1000).toFixed(0), displacement: amplitude * H * Math.sin(phase + t * Math.PI * 2),
      velocity: amplitude * H * exciteFreq * Math.cos(phase + t * Math.PI * 2) * 0.01,
      acceleration: -amplitude * H * exciteFreq ** 2 * Math.sin(phase + t * Math.PI * 2) * 0.0001 };
  }), [amplitude, H, exciteFreq, phase]);

  const fftData = useMemo(() => {
    const freqs = [exciteFreq, natFreq * 0.98, natFreq * 1.02];
    return Array.from({ length: 64 }, (_, i) => {
      const f = (i / 64) * 1000; let mag = 0;
      freqs.forEach((ff, idx) => { mag += [1, 0.5, 0.3][idx] * Math.exp(-((f - ff) ** 2) / (50 ** 2)); });
      return { freq: f, magnitude: mag + Math.random() * 0.1 };
    });
  }, [exciteFreq, natFreq]);

  const modeShape = useMemo(() => Array.from({ length: beamNodes }, (_, i) => {
    const x = i / (beamNodes - 1);
    return { node: i, mode1: Math.sin(Math.PI * x), mode2: Math.sin(2 * Math.PI * x), mode3: Math.sin(3 * Math.PI * x) };
  }), [beamNodes]);

  const transData = useMemo(() => Array.from({ length: 50 }, (_, i) => {
    const f = i * 20; const r = f / natFreq;
    return { freq: f, trans: Math.min(1 / Math.sqrt((1 - r ** 2) ** 2 + (2 * damping * r) ** 2), 10), phase: Math.atan2(2 * damping * r, 1 - r ** 2) * 180 / Math.PI };
  }), [natFreq, damping]);

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 260px', gap: 12, height: '100%' }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
          <ToggleBtn active={showTime} color={NEON_GREEN} label="Time Domain" onClick={() => setShowTime(!showTime)} />
          <ToggleBtn active={showFFT} color={NEON_BLUE} label="FFT" onClick={() => setShowFFT(!showFFT)} />
          <ToggleBtn active={showModes} color={NEON_PURPLE} label="Mode Shapes" onClick={() => setShowModes(!showModes)} />
          <ToggleBtn active={showPhase} color={NEON_ORANGE} label="Phase" onClick={() => setShowPhase(!showPhase)} />
        </div>
        {showTime && <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 4 }}>DISPLACEMENT</div>
          <ResponsiveContainer width="100%" height={110}><LineChart data={timeData}><CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="time" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><YAxis stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} /><Line type="monotone" dataKey="displacement" stroke={NEON_GREEN} dot={false} strokeWidth={1.5} /></LineChart></ResponsiveContainer>
        </div>}
        {showTime && <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_ORANGE, marginBottom: 4 }}>VELOCITY & ACCELERATION</div>
          <ResponsiveContainer width="100%" height={90}><LineChart data={timeData}><CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="time" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><YAxis stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} /><Line type="monotone" dataKey="velocity" stroke={NEON_ORANGE} dot={false} strokeWidth={1.5} name="Velocity" /><Line type="monotone" dataKey="acceleration" stroke={NEON_RED} dot={false} strokeWidth={1.5} name="Accel" /></LineChart></ResponsiveContainer>
        </div>}
        {showFFT && <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_BLUE, marginBottom: 4 }}>FFT SPECTRUM</div>
          <ResponsiveContainer width="100%" height={110}><BarChart data={fftData}><CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="freq" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><YAxis stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} /><Bar dataKey="magnitude" fill={NEON_BLUE} /></BarChart></ResponsiveContainer>
        </div>}
        {showModes && <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_PURPLE, marginBottom: 4 }}>MODE SHAPES</div>
          <ResponsiveContainer width="100%" height={100}><LineChart data={modeShape}><CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="node" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><YAxis stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} /><Line type="monotone" dataKey="mode1" stroke={NEON_GREEN} dot={false} strokeWidth={1.5} name="Mode 1" /><Line type="monotone" dataKey="mode2" stroke={NEON_BLUE} dot={false} strokeWidth={1.5} name="Mode 2" /><Line type="monotone" dataKey="mode3" stroke={NEON_PURPLE} dot={false} strokeWidth={1.5} name="Mode 3" /></LineChart></ResponsiveContainer>
        </div>}
        {showPhase && <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_ORANGE, marginBottom: 4 }}>FREQ RESPONSE & PHASE</div>
          <ResponsiveContainer width="100%" height={100}><LineChart data={transData}><CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="freq" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><YAxis yAxisId="l" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><YAxis yAxisId="r" orientation="right" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} /><Line yAxisId="l" type="monotone" dataKey="trans" stroke={NEON_ORANGE} dot={false} strokeWidth={1.5} name="Trans" /><Line yAxisId="r" type="monotone" dataKey="phase" stroke={NEON_PURPLE} dot={false} strokeWidth={1.5} name="Phase" /></LineChart></ResponsiveContainer>
        </div>}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 8 }}>
          <Metric label="Disp RMS" value={dispRMS.toFixed(4)} unit="mm" color={NEON_GREEN} icon={<Move size={14} />} />
          <Metric label="Vel RMS" value={velRMS.toFixed(4)} unit="m/s" color={NEON_ORANGE} icon={<Activity size={14} />} />
          <Metric label="Acc RMS" value={accRMS.toFixed(2)} unit="m/s2" color={NEON_RED} icon={<TrendingUp size={14} />} />
          <Metric label="Transmiss" value={H.toFixed(2)} unit="T" color={NEON_PURPLE} icon={<Target size={14} />} />
        </div>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, overflowY: 'auto' }}>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 8 }}><Activity size={14} /> EXCITATION</div>
          <Slider label="Excite Freq" value={exciteFreq} min={1} max={500} step={1} unit="Hz" onChange={setExciteFreq} />
          <Slider label="Amplitude" value={amplitude} min={0.01} max={5} step={0.01} unit="mm" onChange={setAmplitude} />
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_BLUE, marginBottom: 8 }}><Target size={14} /> SYSTEM</div>
          <Slider label="Natural Freq" value={natFreq} min={1} max={500} step={1} unit="Hz" onChange={setNatFreq} color={NEON_BLUE} />
          <Slider label="Damping" value={damping} min={0} max={0.5} step={0.005} unit="z" onChange={setDamping} color={NEON_PURPLE} />
          <Slider label="Mass" value={mass} min={0.1} max={100} step={0.1} unit="kg" onChange={setMass} />
          <Slider label="Stiffness" value={stiffness} min={10} max={100000} step={10} unit="N/m" onChange={setStiffness} />
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_PURPLE, marginBottom: 8 }}><Layers size={14} /> MODE CONFIG</div>
          <Slider label="Mode Mix" value={modeMix} min={0} max={1} step={0.01} unit="" onChange={setModeMix} color={NEON_PURPLE} />
          <Slider label="Beam Nodes" value={beamNodes} min={5} max={50} step={1} unit="" onChange={setBeamNodes} />
          <div style={{ marginTop: 6, fontSize: 10, fontFamily: 'monospace', color: '#888' }}>
            <div>Ratio r = {ratio.toFixed(3)}</div>
            <div>Resonance: {ratio > 0.95 && ratio < 1.05 ? 'NEAR RESONANCE' : 'OK'}</div>
            <div>Log Dec: {(2 * Math.PI * damping / Math.sqrt(1 - damping ** 2)).toFixed(4)}</div>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ═══════════ TAB 6: TOLERANCE ANALYSIS ═══════════ */
function TabTolerance() {
  const [numComp, setNumComp] = useState(5);
  const [method, setMethod] = useState('statistical');
  const [confidence, setConfidence] = useState(99.73);
  const [nomGap, setNomGap] = useState(0.5);

  const components = useMemo(() => Array.from({ length: numComp }, (_, i) => ({
    name: `Part ${String.fromCharCode(65 + i)}`, nominal: [10, 15, 20, 12, 8, 25, 18, 14][i % 8],
    upper: [0.05, 0.03, 0.08, 0.04, 0.02, 0.06, 0.03, 0.05][i % 8],
    lower: [-0.05, -0.03, -0.08, -0.04, -0.02, -0.06, -0.03, -0.05][i % 8],
    gdt: ['P', '_|_', '//', 'O', 'Cyl'][i % 5], gdtVal: [0.02, 0.03, 0.01, 0.015, 0.025][i % 5],
  })), [numComp]);

  const worstCase = useMemo(() => {
    const totalNom = components.reduce((a, c) => a + c.nominal, 0);
    const upperSum = components.reduce((a, c) => a + c.upper, 0);
    const lowerSum = components.reduce((a, c) => a + c.lower, 0);
    return { upper: totalNom + upperSum, lower: totalNom + lowerSum, gap: upperSum - lowerSum };
  }, [components]);

  const statistical = useMemo(() => {
    const totalNom = components.reduce((a, c) => a + c.nominal, 0);
    const rss = Math.sqrt(components.reduce((a, c) => a + ((c.upper - c.lower) / 2) ** 2, 0));
    return { upper: totalNom + rss, lower: totalNom - rss, sigma: rss };
  }, [components]);

  const cpk = useMemo(() => {
    const usl = nomGap + 0.2; const lsl = nomGap - 0.2;
    const processSigma = (usl - lsl) / 6;
    return Math.min((usl - nomGap) / (3 * processSigma), (nomGap - lsl) / (3 * processSigma));
  }, [nomGap]);

  const cpData = useMemo(() => Array.from({ length: 20 }, (_, i) => {
    const x = nomGap - 0.3 + (i / 19) * 0.6;
    return { x: x.toFixed(3), y: Math.exp(-0.5 * ((x - nomGap) / 0.03) ** 2) / (0.03 * Math.sqrt(2 * Math.PI)) };
  }), [nomGap]);

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 260px', gap: 12, height: '100%' }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 6 }}>COMPONENT STACK-UP</div>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', fontSize: 10, fontFamily: 'monospace', borderCollapse: 'collapse' }}>
              <thead><tr style={{ borderBottom: `1px solid ${BORDER_GLOW}` }}>
                <th style={{ padding: '6px 8px', color: '#888', textAlign: 'left' }}>Part</th>
                <th style={{ padding: '6px 8px', color: '#888', textAlign: 'right' }}>Nominal</th>
                <th style={{ padding: '6px 8px', color: '#888', textAlign: 'right' }}>Upper</th>
                <th style={{ padding: '6px 8px', color: '#888', textAlign: 'right' }}>Lower</th>
                <th style={{ padding: '6px 8px', color: '#888', textAlign: 'center' }}>GD&T</th>
                <th style={{ padding: '6px 8px', color: '#888', textAlign: 'right' }}>Zone</th>
              </tr></thead>
              <tbody>{components.map((c, i) => (
                <tr key={i} style={{ borderBottom: '1px solid #222' }}>
                  <td style={{ padding: '4px 8px', color: [NEON_GREEN, NEON_BLUE, NEON_ORANGE, NEON_PURPLE, NEON_CYAN][i % 5] }}>{c.name}</td>
                  <td style={{ padding: '4px 8px', color: '#ccc', textAlign: 'right' }}>{c.nominal.toFixed(2)}</td>
                  <td style={{ padding: '4px 8px', color: NEON_GREEN, textAlign: 'right' }}>+{c.upper.toFixed(3)}</td>
                  <td style={{ padding: '4px 8px', color: NEON_RED, textAlign: 'right' }}>{c.lower.toFixed(3)}</td>
                  <td style={{ padding: '4px 8px', color: NEON_PURPLE, textAlign: 'center' }}>{c.gdt} {c.gdtVal}</td>
                  <td style={{ padding: '4px 8px', color: '#aaa', textAlign: 'right' }}>{(c.upper - c.lower).toFixed(3)}</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
          <div style={gp()}>
            <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_RED, marginBottom: 6 }}>WORST CASE</div>
            <div style={{ fontSize: 10, fontFamily: 'monospace', color: '#888' }}>
              <div>Upper: <span style={{ color: NEON_GREEN }}>{worstCase.upper.toFixed(3)} mm</span></div>
              <div>Lower: <span style={{ color: NEON_RED }}>{worstCase.lower.toFixed(3)} mm</span></div>
              <div>Gap Range: <span style={{ color: NEON_ORANGE }}>{worstCase.gap.toFixed(3)} mm</span></div>
            </div>
          </div>
          <div style={gp()}>
            <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_BLUE, marginBottom: 6 }}>STATISTICAL (RSS)</div>
            <div style={{ fontSize: 10, fontFamily: 'monospace', color: '#888' }}>
              <div>Upper: <span style={{ color: NEON_GREEN }}>{statistical.upper.toFixed(3)} mm</span></div>
              <div>Lower: <span style={{ color: NEON_RED }}>{statistical.lower.toFixed(3)} mm</span></div>
              <div>Sigma: <span style={{ color: NEON_PURPLE }}>{statistical.sigma.toFixed(4)} mm</span></div>
            </div>
          </div>
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_PURPLE, marginBottom: 6 }}>PROCESS CAPABILITY (Cpk)</div>
          <ResponsiveContainer width="100%" height={150}>
            <AreaChart data={cpData}><CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="x" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><YAxis stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} /><Area type="monotone" dataKey="y" stroke={NEON_PURPLE} fill={`${NEON_PURPLE}30`} strokeWidth={1.5} /></AreaChart>
          </ResponsiveContainer>
          <div style={{ display: 'flex', gap: 12, marginTop: 8 }}>
            <GlowBadge color={cpk >= 1.33 ? NEON_GREEN : cpk >= 1 ? NEON_ORANGE : NEON_RED}>Cpk: {cpk.toFixed(2)}</GlowBadge>
            <GlowBadge color={cpk >= 1.33 ? NEON_GREEN : NEON_RED}>{cpk >= 1.33 ? 'CAPABLE' : 'NOT CAPABLE'}</GlowBadge>
          </div>
        </div>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, overflowY: 'auto' }}>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 8 }}><Ruler size={14} /> TOLERANCE CONFIG</div>
          <Slider label="Components" value={numComp} min={2} max={8} step={1} unit="" onChange={setNumComp} />
          <Slider label="Nominal Gap" value={nomGap} min={0} max={2} step={0.05} unit="mm" onChange={setNomGap} />
          <Slider label="Confidence" value={confidence} min={90} max={99.99} step={0.01} unit="%" onChange={setConfidence} />
          <div style={{ marginTop: 4 }}>
            <select value={method} onChange={e => setMethod(e.target.value)} style={{ width: '100%', background: '#111', color: NEON_GREEN, border: `1px solid ${BORDER_GLOW}`, borderRadius: 6, padding: '4px 8px', fontFamily: 'monospace', fontSize: 11 }}>
              <option value="worst-case">Worst Case</option><option value="statistical">Statistical (RSS)</option>
            </select>
          </div>
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_ORANGE, marginBottom: 8 }}><CheckCircle size={14} /> GD&T SYMBOLS</div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 4, fontSize: 10, fontFamily: 'monospace', color: '#888' }}>
            <div><span style={{ color: NEON_PURPLE }}>P</span> Position</div>
            <div><span style={{ color: NEON_PURPLE }}>_|_</span> Perpendicular</div>
            <div><span style={{ color: NEON_PURPLE }}>//</span> Parallelism</div>
            <div><span style={{ color: NEON_PURPLE }}>O</span> Circularity</div>
            <div><span style={{ color: NEON_PURPLE }}>Cyl</span> Cylindricity</div>
            <div><span style={{ color: NEON_PURPLE }}>Flat</span> Flatness</div>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ═══════════ TAB 7: KINEMATICS ═══════════ */
function TabKinematics() {
  const [crankLen, setCrankLen] = useState(50);
  const [connRodLen, setConnRodLen] = useState(120);
  const [crankRPM, setCrankRPM] = useState(60);
  const [show4Bar, setShow4Bar] = useState(true);
  const [showSlider, setShowSlider] = useState(true);
  const [showCam, setShowCam] = useState(false);
  const [showPath, setShowPath] = useState(true);
  const [animPhase, setAnimPhase] = useState(0);
  const [camLift, setCamLift] = useState(30);
  const [linkLen1, setLinkLen1] = useState(80);
  const [linkLen3, setLinkLen3] = useState(100);
  const [linkLen4, setLinkLen4] = useState(140);
  const [tracePath, setTracePath] = useState<{ x: number; y: number }[]>([]);

  useAnimFrame(dt => setAnimPhase(p => p + crankRPM * 2 * Math.PI * dt / 60));

  const sliderCrankPos = useMemo(() => {
    const x = crankLen * Math.cos(animPhase); const y = crankLen * Math.sin(animPhase);
    const px = x + Math.sqrt(connRodLen ** 2 - y ** 2);
    return { crankX: 350 + x, crankY: 200 + y, sliderX: 350 + px, sliderY: 200 };
  }, [animPhase, crankLen, connRodLen]);

  useEffect(() => {
    setTracePath(prev => {
      const np = [...prev, { x: sliderCrankPos.crankX, y: sliderCrankPos.crankY }];
      return np.length > 200 ? np.slice(-200) : np;
    });
  }, [sliderCrankPos]);

  const fourBarPos = useMemo(() => {
    const a1x = 200, a1y = 250, b1x = a1x + linkLen4, b1y = a1y;
    const cx = a1x + linkLen1 * Math.cos(animPhase), cy = a1y - linkLen1 * Math.sin(animPhase);
    const dx = b1x + linkLen3 * Math.cos(Math.PI + animPhase * 0.5), dy = b1y - linkLen3 * Math.sin(Math.PI + animPhase * 0.5);
    return { a1x, a1y, b1x, b1y, cx, cy, dx, dy };
  }, [animPhase, linkLen1, linkLen3, linkLen4]);

  const camPos = useMemo(() => {
    const baseRadius = 40; const lift = camLift * (0.5 + 0.5 * Math.sin(animPhase));
    return { cx: 550, cy: 150, baseRadius, lift, followerY: 150 - baseRadius - lift };
  }, [animPhase, camLift]);

  const velocity = crankLen * crankRPM * 2 * Math.PI / 60 * Math.abs(Math.sin(animPhase));
  const accel = crankLen * (crankRPM * 2 * Math.PI / 60) ** 2 * Math.abs(Math.cos(animPhase));
  const velData = useMemo(() => Array.from({ length: 50 }, (_, i) => {
    const a = (i / 50) * 2 * Math.PI;
    return { angle: (a * 180 / Math.PI).toFixed(0), vel: crankLen * crankRPM * 2 * Math.PI / 60 * Math.abs(Math.sin(a)), acc: crankLen * (crankRPM * 2 * Math.PI / 60) ** 2 * Math.abs(Math.cos(a)) };
  }), [crankLen, crankRPM]);

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 260px', gap: 12, height: '100%' }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ ...gp(), flex: 1, minHeight: 300, position: 'relative' }}>
          <div style={{ position: 'absolute', top: 8, left: 8, zIndex: 10, display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            <ToggleBtn active={show4Bar} color={NEON_GREEN} label="4-Bar" onClick={() => setShow4Bar(!show4Bar)} />
            <ToggleBtn active={showSlider} color={NEON_BLUE} label="Slider-Crank" onClick={() => setShowSlider(!showSlider)} />
            <ToggleBtn active={showCam} color={NEON_ORANGE} label="Cam" onClick={() => setShowCam(!showCam)} />
            <ToggleBtn active={showPath} color={NEON_PURPLE} label="Trace" onClick={() => setShowPath(!showPath)} />
          </div>
          <svg width="100%" height="100%" viewBox="0 0 700 350">
            <rect width="700" height="350" fill="#0a0a1a" />
            {showPath && tracePath.length > 1 && <polyline points={tracePath.map(p => `${p.x},${p.y}`).join(' ')} fill="none" stroke={NEON_PURPLE} strokeWidth={1} opacity={0.4} />}
            {show4Bar && (<g>
              <line x1={fourBarPos.a1x} y1={fourBarPos.a1y} x2={fourBarPos.cx} y2={fourBarPos.cy} stroke={NEON_GREEN} strokeWidth={3} />
              <line x1={fourBarPos.cx} y1={fourBarPos.cy} x2={fourBarPos.dx} y2={fourBarPos.dy} stroke={NEON_BLUE} strokeWidth={3} />
              <line x1={fourBarPos.dx} y1={fourBarPos.dy} x2={fourBarPos.b1x} y2={fourBarPos.b1y} stroke={NEON_ORANGE} strokeWidth={3} />
              <line x1={fourBarPos.a1x} y1={fourBarPos.a1y} x2={fourBarPos.b1x} y2={fourBarPos.b1y} stroke="#444" strokeWidth={2} strokeDasharray="5 5" />
              {[[fourBarPos.a1x, fourBarPos.a1y], [fourBarPos.cx, fourBarPos.cy], [fourBarPos.dx, fourBarPos.dy], [fourBarPos.b1x, fourBarPos.b1y]].map(([x, y], i) => <circle key={i} cx={x} cy={y} r={4} fill={i < 2 ? NEON_GREEN : NEON_ORANGE} />)}
            </g>)}
            {showSlider && (<g>
              <line x1={350} y1={200} x2={sliderCrankPos.crankX} y2={sliderCrankPos.crankY} stroke={NEON_BLUE} strokeWidth={3} />
              <line x1={sliderCrankPos.crankX} y1={sliderCrankPos.crankY} x2={sliderCrankPos.sliderX} y2={sliderCrankPos.sliderY} stroke={NEON_CYAN} strokeWidth={3} />
              <rect x={sliderCrankPos.sliderX - 10} y={sliderCrankPos.sliderY - 12} width={20} height={24} fill={`${NEON_CYAN}40`} stroke={NEON_CYAN} strokeWidth={1.5} rx={3} />
              <circle cx={350} cy={200} r={4} fill={NEON_GREEN} />
              <line x1={300} y1={200} x2={480} y2={200} stroke="#333" strokeWidth={4} />
            </g>)}
            {showCam && (<g>
              <circle cx={camPos.cx} cy={camPos.cy} r={camPos.baseRadius} fill={`${NEON_ORANGE}20`} stroke={NEON_ORANGE} strokeWidth={2} />
              <circle cx={camPos.cx + 15 * Math.cos(animPhase)} cy={camPos.cy + 15 * Math.sin(animPhase)} r={3} fill={NEON_ORANGE} />
              <line x1={camPos.cx} y1={camPos.followerY} x2={camPos.cx} y2={camPos.cy - camPos.baseRadius} stroke={NEON_RED} strokeWidth={2} />
              <rect x={camPos.cx - 10} y={camPos.followerY - 20} width={20} height={15} fill={`${NEON_RED}40`} stroke={NEON_RED} strokeWidth={1.5} rx={2} />
              <text x={camPos.cx} y={camPos.followerY - 25} fill={NEON_RED} fontSize={9} fontFamily="monospace" textAnchor="middle">Cam: {camPos.lift.toFixed(1)}mm</text>
            </g>)}
          </svg>
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_ORANGE, marginBottom: 6 }}>VELOCITY & ACCELERATION</div>
          <ResponsiveContainer width="100%" height={120}>
            <LineChart data={velData}><CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="angle" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><YAxis yAxisId="l" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><YAxis yAxisId="r" orientation="right" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} /><Line yAxisId="l" type="monotone" dataKey="vel" stroke={NEON_GREEN} dot={false} strokeWidth={1.5} name="Velocity" /><Line yAxisId="r" type="monotone" dataKey="acc" stroke={NEON_RED} dot={false} strokeWidth={1.5} name="Accel" /></LineChart>
          </ResponsiveContainer>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 8 }}>
          <Metric label="Velocity" value={velocity.toFixed(1)} unit="mm/s" color={NEON_GREEN} icon={<Move size={14} />} />
          <Metric label="Accel" value={accel.toFixed(0)} unit="mm/s2" color={NEON_RED} icon={<TrendingUp size={14} />} />
          <Metric label="DOF" value={1} unit="" color={NEON_PURPLE} icon={<Target size={14} />} />
          <Metric label="Crank RPM" value={crankRPM} unit="rpm" color={NEON_BLUE} icon={<RotateCw size={14} />} />
        </div>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, overflowY: 'auto' }}>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 8 }}><Move size={14} /> MECHANISM</div>
          <Slider label="Crank RPM" value={crankRPM} min={1} max={300} step={1} unit="rpm" onChange={setCrankRPM} />
          <Slider label="Crank Length" value={crankLen} min={20} max={100} step={1} unit="mm" onChange={setCrankLen} />
          <Slider label="Conn Rod" value={connRodLen} min={50} max={250} step={1} unit="mm" onChange={setConnRodLen} />
          <Slider label="Link 1" value={linkLen1} min={30} max={150} step={1} unit="mm" onChange={setLinkLen1} />
          <Slider label="Link 3" value={linkLen3} min={30} max={150} step={1} unit="mm" onChange={setLinkLen3} />
          <Slider label="Link 4 (ground)" value={linkLen4} min={50} max={250} step={1} unit="mm" onChange={setLinkLen4} />
          <Slider label="Cam Lift" value={camLift} min={5} max={60} step={1} unit="mm" onChange={setCamLift} color={NEON_ORANGE} />
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_PURPLE, marginBottom: 8 }}>ANALYSIS</div>
          <div style={{ fontSize: 10, fontFamily: 'monospace', color: '#888' }}>
            <div>Grashof: {linkLen1 + linkLen3 <= linkLen4 + 120 ? 'Grashof' : 'Non-Grashof'}</div>
            <div>Mech Adv: {(connRodLen / crankLen).toFixed(2)}</div>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ═══════════ TAB 8: CFD PREVIEW ═══════════ */
function TabCFD() {
  const [flowVel, setFlowVel] = useState(5);
  const [viscosity, setViscosity] = useState(0.001);
  const [density, setDensity] = useState(1.225);
  const [objSize, setObjSize] = useState(50);
  const [showStreamlines, setShowStreamlines] = useState(true);
  const [showPressure, setShowPressure] = useState(true);
  const [showSeparation, setShowSeparation] = useState(true);
  const [turbulence, setTurbulence] = useState(0.1);
  const [objAngle, setObjAngle] = useState(0);
  const [reynolds, setReynolds] = useState(0);
  const [dragCoeff, setDragCoeff] = useState(0);
  const [liftCoeff, setLiftCoeff] = useState(0);
  const [maxPressure, setMaxPressure] = useState(0);
  const [animPhase, setAnimPhase] = useState(0);

  useAnimFrame(dt => setAnimPhase(p => p + dt));

  useEffect(() => {
    const Re = density * flowVel * objSize / 1000 / viscosity; setReynolds(Re);
    setDragCoeff(Re < 1 ? 24 / Re : Re < 1000 ? 24 / Re * (1 + 0.15 * Re ** 0.687) : 0.44);
    setLiftCoeff(0.05 * Math.sin(objAngle * Math.PI / 180));
    setMaxPressure(0.5 * density * flowVel ** 2 * (1 + 2 * Math.cos(objAngle * Math.PI / 180)));
  }, [flowVel, viscosity, density, objSize, objAngle]);

  const streamlines = useMemo(() => Array.from({ length: 12 }, (_, i) => {
    const y0 = 30 + i * 22; const points: string[] = [];
    for (let x = 0; x < 700; x += 5) {
      const dx = x - 350; const dy = y0 - 175; const dist = Math.sqrt(dx * dx + dy * dy);
      const deflect = dist < objSize * 1.5 ? (objSize * 1.5 - dist) * 0.3 * (dy > 0 ? 1 : -1) : 0;
      const turb = turbulence * Math.sin(x * 0.05 + animPhase * 3 + i) * (dist < objSize * 2 ? 5 : 0);
      points.push(`${x},${y0 + deflect + turb}`);
    }
    return points.join(' ');
  }), [objSize, turbulence, animPhase]);

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 260px', gap: 12, height: '100%' }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ ...gp(), flex: 1, minHeight: 350, position: 'relative' }}>
          <div style={{ position: 'absolute', top: 8, left: 8, zIndex: 10, display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            <ToggleBtn active={showStreamlines} color={NEON_CYAN} label="Streamlines" onClick={() => setShowStreamlines(!showStreamlines)} />
            <ToggleBtn active={showPressure} color={NEON_ORANGE} label="Pressure" onClick={() => setShowPressure(!showPressure)} />
            <ToggleBtn active={showSeparation} color={NEON_RED} label="Separation" onClick={() => setShowSeparation(!showSeparation)} />
          </div>
          <svg width="100%" height="100%" viewBox="0 0 700 350">
            <rect width="700" height="350" fill="#0a0a1a" />
            {showPressure && Array.from({ length: 20 }, (_, i) => Array.from({ length: 10 }, (_, j) => {
              const x = i * 35 + 17, y = j * 35 + 17, dx = x - 350, dy = y - 175, dist = Math.sqrt(dx * dx + dy * dy);
              const pressure = dist < objSize * 3 ? (1 - dist / (objSize * 3)) * (dx < 0 ? 1 : -0.5) : 0;
              const color = pressure > 0.3 ? NEON_RED : pressure > 0 ? NEON_ORANGE : pressure < -0.3 ? NEON_BLUE : NEON_GREEN;
              return dist > objSize * 0.8 ? <rect key={`${i}-${j}`} x={x - 16} y={y - 16} width={32} height={32} fill={color} opacity={Math.abs(pressure) * 0.4} rx={2} /> : null;
            }))}
            {showStreamlines && streamlines.map((pts, i) => <polyline key={i} points={pts} fill="none" stroke={NEON_CYAN} strokeWidth={1} opacity={0.5 + Math.sin(animPhase + i * 0.5) * 0.2} />)}
            <ellipse cx={350} cy={175} rx={objSize / 2} ry={objSize / 3} fill="#333" stroke={NEON_GREEN} strokeWidth={2} transform={`rotate(${objAngle} 350 175)`} />
            {showSeparation && (<g>
              <circle cx={350 + objSize * 0.8} cy={175 - objSize * 0.2} r={8} fill="none" stroke={NEON_RED} strokeWidth={1.5} strokeDasharray="3 3" opacity={0.6 + Math.sin(animPhase * 3) * 0.3}>
                <animate attributeName="r" values="5;12;5" dur="1.5s" repeatCount="indefinite" />
              </circle>
              <circle cx={350 + objSize * 0.8} cy={175 + objSize * 0.2} r={8} fill="none" stroke={NEON_RED} strokeWidth={1.5} strokeDasharray="3 3" opacity={0.6 + Math.sin(animPhase * 3 + 1) * 0.3}>
                <animate attributeName="r" values="5;12;5" dur="1.5s" repeatCount="indefinite" />
              </circle>
              <text x={350 + objSize * 1.2} y={175} fill={NEON_RED} fontSize={8} fontFamily="monospace">Separation</text>
            </g>)}
            <text x={350} y={340} textAnchor="middle" fill="#666" fontSize={9} fontFamily="monospace">Re={reynolds.toFixed(0)} | Cd={dragCoeff.toFixed(3)} | Cl={liftCoeff.toFixed(3)}</text>
          </svg>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 8 }}>
          <Metric label="Reynolds" value={reynolds.toFixed(0)} unit="Re" color={NEON_CYAN} icon={<Wind size={14} />} />
          <Metric label="Drag Cd" value={dragCoeff.toFixed(3)} unit="" color={NEON_RED} icon={<Target size={14} />} />
          <Metric label="Lift Cl" value={liftCoeff.toFixed(3)} unit="" color={NEON_BLUE} icon={<ArrowUp size={14} />} />
          <Metric label="Max P" value={maxPressure.toFixed(1)} unit="Pa" color={NEON_ORANGE} icon={<TrendingUp size={14} />} />
        </div>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, overflowY: 'auto' }}>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_CYAN, marginBottom: 8 }}><Wind size={14} /> FLOW PARAMETERS</div>
          <Slider label="Flow Velocity" value={flowVel} min={0.1} max={50} step={0.1} unit="m/s" onChange={setFlowVel} color={NEON_CYAN} />
          <Slider label="Viscosity" value={viscosity} min={0.0001} max={0.1} step={0.0001} unit="Pa.s" onChange={setViscosity} />
          <Slider label="Density" value={density} min={0.1} max={1000} step={0.1} unit="kg/m3" onChange={setDensity} />
          <Slider label="Object Size" value={objSize} min={10} max={150} step={1} unit="mm" onChange={setObjSize} />
          <Slider label="Angle" value={objAngle} min={-30} max={30} step={1} unit="deg" onChange={setObjAngle} color={NEON_ORANGE} />
          <Slider label="Turbulence" value={turbulence} min={0} max={1} step={0.01} unit="" onChange={setTurbulence} color={NEON_PURPLE} />
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_ORANGE, marginBottom: 8 }}>FLOW REGIME</div>
          <div style={{ fontSize: 10, fontFamily: 'monospace', color: '#888' }}>
            <div>Regime: <span style={{ color: reynolds < 2300 ? NEON_GREEN : reynolds < 4000 ? NEON_ORANGE : NEON_RED }}>{reynolds < 2300 ? 'Laminar' : reynolds < 4000 ? 'Transitional' : 'Turbulent'}</span></div>
            <div>Dynamic Pressure: {(0.5 * density * flowVel ** 2).toFixed(1)} Pa</div>
            <div>Drag Force: {(dragCoeff * 0.5 * density * flowVel ** 2 * (objSize / 1000) ** 2 * Math.PI / 4).toFixed(2)} N</div>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ═══════════ TAB 9: MATERIAL SCIENCE ═══════════ */
function TabMaterials() {
  const [mat1Idx, setMat1Idx] = useState(0);
  const [mat2Idx, setMat2Idx] = useState(3);
  const [stressRange, setStressRange] = useState(500);
  const [cycles, setCycles] = useState(6);
  const [showStressStrain, setShowStressStrain] = useState(true);
  const [showSNCurve, setShowSNCurve] = useState(true);
  const [showRadar, setShowRadar] = useState(true);
  const [showCreep, setShowCreep] = useState(false);
  const [creepTemp, setCreepTemp] = useState(400);
  const [creepStress, setCreepStress] = useState(200);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedMat, setSelectedMat] = useState(0);

  const mat1 = MATERIALS_DB[mat1Idx];
  const mat2 = MATERIALS_DB[mat2Idx];

  const ssCurve = useMemo(() => Array.from({ length: 50 }, (_, i) => {
    const strain = (i / 49) * (mat1.elastic > 100 ? 0.005 : 0.2);
    let stress = strain * mat1.elastic * 1000;
    if (stress > mat1.yield) stress = mat1.yield + (mat1.ultimate - mat1.yield) * Math.min(1, (strain - mat1.yield / (mat1.elastic * 1000)) / 0.01);
    return { strain: (strain * 100).toFixed(3), stress: Math.max(0, stress) };
  }), [mat1]);

  const ssCurve2 = useMemo(() => Array.from({ length: 50 }, (_, i) => {
    const strain = (i / 49) * (mat2.elastic > 100 ? 0.005 : 0.2);
    let stress = strain * mat2.elastic * 1000;
    if (stress > mat2.yield) stress = mat2.yield + (mat2.ultimate - mat2.yield) * Math.min(1, (strain - mat2.yield / (mat2.elastic * 1000)) / 0.01);
    return { strain: (strain * 100).toFixed(3), stress: Math.max(0, stress) };
  }), [mat2]);

  const snCurve = useMemo(() => Array.from({ length: 50 }, (_, i) => {
    const logCycles = 3 + (i / 49) * (cycles - 3);
    const endurance = mat1.fatigue;
    const snStress = endurance * Math.pow(10, (3 - logCycles) / 3);
    return { cycles: Math.pow(10, logCycles).toExponential(1), stress: Math.min(snStress, mat1.ultimate) };
  }), [mat1, cycles]);

  const radarData = useMemo(() => [
    { property: 'Yield', m1: mat1.yield / 35, m2: mat2.yield / 35 },
    { property: 'Ultimate', m1: mat1.ultimate / 40, m2: mat2.ultimate / 40 },
    { property: 'Elastic', m1: mat1.elastic / 4, m2: mat2.elastic / 4 },
    { property: 'Fatigue', m1: mat1.fatigue / 15, m2: mat2.fatigue / 15 },
    { property: 'Hardness', m1: mat1.hardness / 30, m2: mat2.hardness / 30 },
    { property: 'Thermal', m1: mat1.thermal / 4, m2: mat2.thermal / 4 },
  ], [mat1, mat2]);

  const creepData = useMemo(() => Array.from({ length: 30 }, (_, i) => {
    const t = i * 100;
    const strain = creepStress / (mat1.elastic * 1000) + 0.001 * Math.pow(t / 1000, 0.3) * Math.exp(-50000 / (8.314 * (creepTemp + 273)));
    return { time: t, strain: strain * 100 };
  }), [creepStress, creepTemp, mat1]);

  const filteredMats = useMemo(() =>
    MATERIALS_DB.filter(m => m.name.toLowerCase().includes(searchTerm.toLowerCase())), [searchTerm]);

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 260px', gap: 12, height: '100%' }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
          <ToggleBtn active={showStressStrain} color={NEON_GREEN} label="Stress-Strain" onClick={() => setShowStressStrain(!showStressStrain)} />
          <ToggleBtn active={showSNCurve} color={NEON_BLUE} label="S-N Curve" onClick={() => setShowSNCurve(!showSNCurve)} />
          <ToggleBtn active={showRadar} color={NEON_PURPLE} label="Radar" onClick={() => setShowRadar(!showRadar)} />
          <ToggleBtn active={showCreep} color={NEON_ORANGE} label="Creep" onClick={() => setShowCreep(!showCreep)} />
        </div>
        {showStressStrain && <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 6 }}>STRESS-STRAIN CURVE</div>
          <ResponsiveContainer width="100%" height={150}>
            <LineChart data={ssCurve}><CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="strain" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} label={{ value: 'Strain %', position: 'insideBottom', offset: -5, fill: '#666', fontSize: 9 }} /><YAxis stroke="#444" tick={{ fontSize: 8, fill: '#666' }} label={{ value: 'Stress MPa', angle: -90, position: 'insideLeft', fill: '#666', fontSize: 9 }} /><Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} /><Line type="monotone" dataKey="stress" stroke={NEON_GREEN} dot={false} strokeWidth={2} name={mat1.name} /><Line type="monotone" dataKey="stress" stroke={NEON_ORANGE} dot={false} strokeWidth={2} strokeDasharray="5 5" name={mat2.name} data={ssCurve2} /></LineChart>
          </ResponsiveContainer>
          <div style={{ display: 'flex', gap: 12, marginTop: 4 }}>
            <GlowBadge color={NEON_GREEN}>{mat1.name}</GlowBadge>
            <GlowBadge color={NEON_ORANGE}>{mat2.name}</GlowBadge>
          </div>
        </div>}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
          {showSNCurve && <div style={gp()}>
            <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_BLUE, marginBottom: 6 }}>S-N FATIGUE CURVE</div>
            <ResponsiveContainer width="100%" height={130}>
              <AreaChart data={snCurve}><CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="cycles" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><YAxis stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} /><Area type="monotone" dataKey="stress" stroke={NEON_BLUE} fill={`${NEON_BLUE}20`} strokeWidth={1.5} /></AreaChart>
            </ResponsiveContainer>
          </div>}
          {showRadar && <div style={gp()}>
            <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_PURPLE, marginBottom: 6 }}>MATERIAL COMPARISON</div>
            <ResponsiveContainer width="100%" height={130}>
              <RadarChart data={radarData}><PolarGrid stroke="#333" /><PolarAngleAxis dataKey="property" tick={{ fontSize: 8, fill: '#888' }} /><Radar name={mat1.name} dataKey="m1" stroke={NEON_GREEN} fill={NEON_GREEN} fillOpacity={0.2} /><Radar name={mat2.name} dataKey="m2" stroke={NEON_ORANGE} fill={NEON_ORANGE} fillOpacity={0.2} /></RadarChart>
            </ResponsiveContainer>
          </div>}
        </div>
        {showCreep && <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_ORANGE, marginBottom: 6 }}>CREEP BEHAVIOR</div>
          <ResponsiveContainer width="100%" height={120}>
            <AreaChart data={creepData}><CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="time" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><YAxis stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} /><Area type="monotone" dataKey="strain" stroke={NEON_ORANGE} fill={`${NEON_ORANGE}20`} strokeWidth={1.5} /></AreaChart>
          </ResponsiveContainer>
        </div>}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 8 }}>
          <Metric label="Yield" value={mat1.yield} unit="MPa" color={NEON_GREEN} icon={<Shield size={14} />} />
          <Metric label="Ultimate" value={mat1.ultimate} unit="MPa" color={NEON_RED} icon={<TrendingUp size={14} />} />
          <Metric label="Fatigue" value={mat1.fatigue} unit="MPa" color={NEON_BLUE} icon={<Activity size={14} />} />
          <Metric label="Density" value={mat1.density} unit="kg/m3" color={NEON_PURPLE} icon={<Weight size={14} />} />
        </div>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, overflowY: 'auto' }}>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 8 }}><Atom size={14} /> MATERIAL SELECTION</div>
          <div style={{ position: 'relative', marginBottom: 8 }}>
            <Search size={14} style={{ position: 'absolute', left: 8, top: 8, color: '#666' }} />
            <input value={searchTerm} onChange={e => setSearchTerm(e.target.value)} placeholder="Search materials..."
              style={{ width: '100%', background: '#111', color: NEON_GREEN, border: `1px solid ${BORDER_GLOW}`, borderRadius: 6, padding: '6px 8px 6px 28px', fontFamily: 'monospace', fontSize: 11 }} />
          </div>
          <div style={{ maxHeight: 150, overflowY: 'auto' }}>
            {filteredMats.map((m, i) => (
              <div key={i} onClick={() => setSelectedMat(MATERIALS_DB.indexOf(m))}
                style={{ padding: '4px 8px', fontSize: 10, fontFamily: 'monospace', cursor: 'pointer', borderRadius: 4, background: selectedMat === MATERIALS_DB.indexOf(m) ? `${NEON_GREEN}20` : 'transparent', color: selectedMat === MATERIALS_DB.indexOf(m) ? NEON_GREEN : '#888', borderBottom: '1px solid #222' }}>
                {m.name} - {m.yield}MPa
              </div>
            ))}
          </div>
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_BLUE, marginBottom: 8 }}><Eye size={14} /> COMPARE</div>
          <Slider label="Material 1" value={mat1Idx} min={0} max={MATERIALS_DB.length - 1} step={1} unit="" onChange={setMat1Idx} />
          <Slider label="Material 2" value={mat2Idx} min={0} max={MATERIALS_DB.length - 1} step={1} unit="" onChange={setMat2Idx} />
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_ORANGE, marginBottom: 8 }}><Flame size={14} /> CREEP CONFIG</div>
          <Slider label="Creep Temp" value={creepTemp} min={100} max={1200} step={10} unit="C" onChange={setCreepTemp} color={NEON_ORANGE} />
          <Slider label="Creep Stress" value={creepStress} min={10} max={1000} step={10} unit="MPa" onChange={setCreepStress} color={NEON_RED} />
          <Slider label="Max Cycles" value={cycles} min={3} max={9} step={0.5} unit="log" onChange={setCycles} />
        </div>
      </div>
    </div>
  );
}

/* ═══════════ TAB 10: MANUFACTURING PROCESSES ═══════════ */
function TabManufacturing() {
  const [spindleSpeed, setSpindleSpeed] = useState(1000);
  const [feedRate, setFeedRate] = useState(0.1);
  const [depthOfCut, setDepthOfCut] = useState(2);
  const [toolDia, setToolDia] = useState(10);
  const [numTeeth, setNumTeeth] = useState(4);
  const [materialHardness, setMaterialHardness] = useState(200);
  const [coolantFlow, setCoolantFlow] = useState(5);
  const [showToolpath, setShowToolpath] = useState(true);
  const [showWear, setShowWear] = useState(true);
  const [showRoughness, setShowRoughness] = useState(true);
  const [toolWear, setToolWear] = useState(0);
  const [surfaceRoughness, setSurfaceRoughness] = useState(0);
  const [mrr, setMrr] = useState(0);
  const [cuttingForce, setCuttingForce] = useState(0);
  const [animPhase, setAnimPhase] = useState(0);

  useAnimFrame(dt => setAnimPhase(p => p + dt));

  useEffect(() => {
    const m = depthOfCut * feedRate * spindleSpeed * Math.PI * toolDia / 1000;
    setMrr(m);
    const fc = 2000 * depthOfCut * feedRate * Math.pow(materialHardness / 200, 0.8);
    setCuttingForce(fc);
    setSurfaceRoughness(feedRate ** 2 / (8 * 0.4) * 1000);
    setToolWear(Math.min(100, toolWear + feedRate * depthOfCut * 0.001 * (materialHardness / 200)));
  }, [spindleSpeed, feedRate, depthOfCut, toolDia, materialHardness, coolantFlow]);

  const toolpathData = useMemo(() => Array.from({ length: 50 }, (_, i) => ({
    x: 100 + i * 10 + Math.sin(i * 0.5 + animPhase) * 5,
    y: 150 + Math.sin(i * 0.3) * 20 + (i > 20 && i < 30 ? depthOfCut * 10 : 0),
    z: Math.cos(i * 0.2) * 3,
  })), [depthOfCut, animPhase]);

  const roughnessData = useMemo(() => Array.from({ length: 20 }, (_, i) => ({
    feed: (i + 1) * 0.05,
    roughness: ((i + 1) * 0.05) ** 2 / (8 * 0.4) * 1000,
  })), []);

  const processComparison = useMemo(() => [
    { name: 'Milling', mrr: mrr, roughness: surfaceRoughness, cost: cuttingForce * 0.001, time: 100 / (feedRate * spindleSpeed) },
    { name: 'Turning', mrr: mrr * 1.2, roughness: surfaceRoughness * 0.8, cost: cuttingForce * 0.0008, time: 80 / (feedRate * spindleSpeed) },
    { name: 'Grinding', mrr: mrr * 0.1, roughness: surfaceRoughness * 0.1, cost: cuttingForce * 0.005, time: 500 / (feedRate * spindleSpeed) },
    { name: 'EDM', mrr: mrr * 0.01, roughness: surfaceRoughness * 0.3, cost: cuttingForce * 0.01, time: 2000 / (feedRate * spindleSpeed) },
  ], [mrr, surfaceRoughness, cuttingForce, feedRate, spindleSpeed]);

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 260px', gap: 12, height: '100%' }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ ...gp(), flex: 1, minHeight: 250, position: 'relative' }}>
          <div style={{ position: 'absolute', top: 8, left: 8, zIndex: 10, display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            <ToggleBtn active={showToolpath} color={NEON_GREEN} label="Toolpath" onClick={() => setShowToolpath(!showToolpath)} />
            <ToggleBtn active={showWear} color={NEON_RED} label="Wear" onClick={() => setShowWear(!showWear)} />
            <ToggleBtn active={showRoughness} color={NEON_BLUE} label="Roughness" onClick={() => setShowRoughness(!showRoughness)} />
          </div>
          <svg width="100%" height="100%" viewBox="0 0 700 300">
            <rect width="700" height="300" fill="#0a0a1a" />
            {showToolpath && (<g>
              <rect x={50} y={200} width={600} height={80} fill="#1a1a2a" stroke="#333" strokeWidth={1} rx={4} />
              <polyline points={toolpathData.map(d => `${d.x},${d.y}`).join(' ')} fill="none" stroke={NEON_GREEN} strokeWidth={2} />
              {toolpathData.filter((_, i) => i % 5 === 0).map((d, i) => <circle key={i} cx={d.x} cy={d.y} r={3} fill={NEON_GREEN} opacity={0.6 + Math.sin(animPhase + i) * 0.3} />)}
              <circle cx={toolpathData[Math.floor(animPhase * 10) % 50]?.x || 100} cy={toolpathData[Math.floor(animPhase * 10) % 50]?.y || 150} r={toolDia / 2} fill={`${NEON_ORANGE}40`} stroke={NEON_ORANGE} strokeWidth={2}>
                <animate attributeName="r" values={`${toolDia / 2 - 1};${toolDia / 2 + 1};${toolDia / 2 - 1}`} dur="0.5s" repeatCount="indefinite" />
              </circle>
              <text x={350} y={280} textAnchor="middle" fill="#666" fontSize={9} fontFamily="monospace">CNC Toolpath | Feed: {feedRate} mm/rev | Speed: {spindleSpeed} RPM</text>
            </g>)}
            {showWear && (<g>
              <rect x={50} y={30} width={200} height={60} fill="#111" stroke="#333" strokeWidth={1} rx={4} />
              <text x={60} y={25} fill={NEON_RED} fontSize={9} fontFamily="monospace">TOOL WEAR: {toolWear.toFixed(1)}%</text>
              <rect x={55} y={35} width={190 * Math.min(toolWear, 100) / 100} height={10} fill={toolWear > 80 ? NEON_RED : toolWear > 50 ? NEON_ORANGE : NEON_GREEN} rx={3} />
              <text x={55} y={60} fill="#666" fontSize={8} fontFamily="monospace">{toolWear > 80 ? 'REPLACE TOOL' : toolWear > 50 ? 'MONITOR' : 'OK'}</text>
            </g>)}
            {showRoughness && (<g>
              <polyline points={roughnessData.map((d, i) => `${60 + i * 30},${80 - d.roughness}`).join(' ')} fill="none" stroke={NEON_BLUE} strokeWidth={1.5} />
              <text x={60} y={85} fill={NEON_BLUE} fontSize={9} fontFamily="monospace">Ra: {surfaceRoughness.toFixed(2)} um</text>
            </g>)}
          </svg>
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_ORANGE, marginBottom: 6 }}>PROCESS COMPARISON</div>
          <ResponsiveContainer width="100%" height={120}>
            <BarChart data={processComparison}><CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="name" stroke="#444" tick={{ fontSize: 9, fill: '#666' }} /><YAxis stroke="#444" tick={{ fontSize: 9, fill: '#666' }} /><Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 11 }} /><Bar dataKey="mrr" fill={NEON_GREEN} name="MRR" /><Bar dataKey="roughness" fill={NEON_BLUE} name="Ra" /><Bar dataKey="cost" fill={NEON_ORANGE} name="Cost" /></BarChart>
          </ResponsiveContainer>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 8 }}>
          <Metric label="MRR" value={mrr.toFixed(1)} unit="mm3/s" color={NEON_GREEN} icon={<Target size={14} />} />
          <Metric label="Surface Ra" value={surfaceRoughness.toFixed(2)} unit="um" color={NEON_BLUE} icon={<Eye size={14} />} />
          <Metric label="Cut Force" value={cuttingForce.toFixed(0)} unit="N" color={NEON_RED} icon={<TrendingUp size={14} />} />
          <Metric label="Tool Wear" value={toolWear.toFixed(1)} unit="%" color={toolWear > 80 ? NEON_RED : NEON_ORANGE} icon={<AlertTriangle size={14} />} />
        </div>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, overflowY: 'auto' }}>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 8 }}><Cog size={14} /> CUTTING PARAMETERS</div>
          <Slider label="Spindle Speed" value={spindleSpeed} min={100} max={10000} step={100} unit="RPM" onChange={setSpindleSpeed} />
          <Slider label="Feed Rate" value={feedRate} min={0.01} max={0.5} step={0.01} unit="mm/rev" onChange={setFeedRate} />
          <Slider label="Depth of Cut" value={depthOfCut} min={0.1} max={10} step={0.1} unit="mm" onChange={setDepthOfCut} />
          <Slider label="Tool Dia" value={toolDia} min={2} max={50} step={1} unit="mm" onChange={setToolDia} color={NEON_ORANGE} />
          <Slider label="Num Teeth" value={numTeeth} min={1} max={8} step={1} unit="" onChange={setNumTeeth} />
          <Slider label="Material Hardness" value={materialHardness} min={50} max={600} step={10} unit="HB" onChange={setMaterialHardness} color={NEON_RED} />
          <Slider label="Coolant Flow" value={coolantFlow} min={0} max={20} step={0.5} unit="L/min" onChange={setCoolantFlow} color={NEON_CYAN} />
        </div>
      </div>
    </div>
  );
}

/* ═══════════ TAB 11: ASSEMBLY PLANNER ═══════════ */
function TabAssembly() {
  const [explodeDist, setExplodeDist] = useState(0);
  const [assemblyStep, setAssemblyStep] = useState(0);
  const [showBOM, setShowBOM] = useState(true);
  const [showSequence, setShowSequence] = useState(true);
  const [showFasteners, setShowFasteners] = useState(true);
  const [animPhase, setAnimPhase] = useState(0);

  useAnimFrame(dt => setAnimPhase(p => p + dt));

  const parts = useMemo(() => [
    { name: 'Base Plate', qty: 1, color: NEON_BLUE, offset: { x: 0, y: 100 }, torque: '-', fastener: 'M8x20 x4', time: 5 },
    { name: 'Bearing Housing', qty: 2, color: NEON_GREEN, offset: { x: 0, y: 50 }, torque: '25 Nm', fastener: 'M6x16 x8', time: 8 },
    { name: 'Main Shaft', qty: 1, color: NEON_ORANGE, offset: { x: 0, y: 0 }, torque: '-', fastener: 'Key 8x7', time: 3 },
    { name: 'Gear 1 (Z24)', qty: 1, color: NEON_PURPLE, offset: { x: -40, y: -30 }, torque: '35 Nm', fastener: 'Set Screw M5', time: 4 },
    { name: 'Gear 2 (Z12)', qty: 1, color: NEON_CYAN, offset: { x: 60, y: -30 }, torque: '20 Nm', fastener: 'Set Screw M4', time: 4 },
    { name: 'Cover Plate', qty: 1, color: NEON_RED, offset: { x: 0, y: -80 }, torque: '15 Nm', fastener: 'M5x12 x6', time: 5 },
    { name: 'Oil Seal', qty: 2, color: '#888', offset: { x: 80, y: 50 }, torque: '-', fastener: 'Press Fit', time: 2 },
    { name: 'Retaining Ring', qty: 3, color: '#aaa', offset: { x: -80, y: -50 }, torque: '-', fastener: 'Snap Ring Plier', time: 1 },
  ], []);

  const totalTime = parts.reduce((a, p) => a + p.time, 0);
  const totalParts = parts.reduce((a, p) => a + p.qty, 0);
  const visibleParts = Math.floor((assemblyStep / 100) * parts.length) + 1;

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 260px', gap: 12, height: '100%' }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ ...gp(), flex: 1, minHeight: 350, position: 'relative' }}>
          <div style={{ position: 'absolute', top: 8, left: 8, zIndex: 10, display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            <ToggleBtn active={showBOM} color={NEON_GREEN} label="BOM" onClick={() => setShowBOM(!showBOM)} />
            <ToggleBtn active={showSequence} color={NEON_BLUE} label="Sequence" onClick={() => setShowSequence(!showSequence)} />
            <ToggleBtn active={showFasteners} color={NEON_ORANGE} label="Fasteners" onClick={() => setShowFasteners(!showFasteners)} />
          </div>
          <svg width="100%" height="100%" viewBox="0 0 700 350">
            <rect width="700" height="350" fill="#0a0a1a" />
            {parts.map((part, i) => {
              const stepThreshold = (i / parts.length) * 100;
              const visible = assemblyStep >= stepThreshold;
              const explode = explodeDist * (i + 1) * 2;
              return visible ? (
                <g key={i} opacity={visible ? 0.8 + Math.sin(animPhase + i) * 0.2 : 0.2}>
                  <rect x={300 + part.offset.x - 30 - explode * 0.5} y={175 + part.offset.y - 15 - explode} width={60} height={30} fill={`${part.color}40`} stroke={part.color} strokeWidth={2} rx={4}>
                    <animate attributeName="opacity" values="0.5;0.9;0.5" dur={`${2 + i * 0.3}s`} repeatCount="indefinite" />
                  </rect>
                  <text x={300 + part.offset.x} y={175 + part.offset.y - explode + 4} textAnchor="middle" fill={part.color} fontSize={9} fontFamily="monospace">{part.name}</text>
                  {showFasteners && part.fastener !== '-' && (
                    <text x={300 + part.offset.x + 35} y={175 + part.offset.y - explode + 4} fill="#666" fontSize={7} fontFamily="monospace">{part.fastener}</text>
                  )}
                </g>
              ) : null;
            })}
            <text x={350} y={340} textAnchor="middle" fill="#666" fontSize={9} fontFamily="monospace">Assembly: {visibleParts}/{parts.length} parts | Step: {assemblyStep.toFixed(0)}%</text>
          </svg>
        </div>
        {showBOM && <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 6 }}>BILL OF MATERIALS</div>
          <div style={{ overflowX: 'auto' }}>
            <table style={{ width: '100%', fontSize: 10, fontFamily: 'monospace', borderCollapse: 'collapse' }}>
              <thead><tr style={{ borderBottom: `1px solid ${BORDER_GLOW}` }}>
                <th style={{ padding: '4px 8px', color: '#888', textAlign: 'left' }}>Part</th>
                <th style={{ padding: '4px 8px', color: '#888' }}>Qty</th>
                <th style={{ padding: '4px 8px', color: '#888' }}>Fastener</th>
                <th style={{ padding: '4px 8px', color: '#888' }}>Torque</th>
                <th style={{ padding: '4px 8px', color: '#888' }}>Time</th>
              </tr></thead>
              <tbody>{parts.map((p, i) => (
                <tr key={i} style={{ borderBottom: '1px solid #222' }}>
                  <td style={{ padding: '3px 8px', color: p.color }}>{p.name}</td>
                  <td style={{ padding: '3px 8px', color: '#ccc', textAlign: 'center' }}>{p.qty}</td>
                  <td style={{ padding: '3px 8px', color: '#888', textAlign: 'center' }}>{p.fastener}</td>
                  <td style={{ padding: '3px 8px', color: p.torque !== '-' ? NEON_ORANGE : '#555', textAlign: 'center' }}>{p.torque}</td>
                  <td style={{ padding: '3px 8px', color: '#888', textAlign: 'center' }}>{p.time}min</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        </div>}
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 8 }}>
          <Metric label="Total Parts" value={totalParts} unit="pcs" color={NEON_GREEN} icon={<Package size={14} />} />
          <Metric label="Assembly Time" value={totalTime} unit="min" color={NEON_BLUE} icon={<Clock size={14} />} />
          <Metric label="Fasteners" value={parts.filter(p => p.fastener !== '-').length} unit="types" color={NEON_ORANGE} icon={<Wrench size={14} />} />
          <Metric label="Progress" value={assemblyStep.toFixed(0)} unit="%" color={NEON_PURPLE} icon={<TrendingUp size={14} />} />
        </div>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, overflowY: 'auto' }}>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 8 }}><Package size={14} /> ASSEMBLY CONTROL</div>
          <Slider label="Explode Distance" value={explodeDist} min={0} max={50} step={1} unit="mm" onChange={setExplodeDist} />
          <Slider label="Assembly Step" value={assemblyStep} min={0} max={100} step={1} unit="%" onChange={setAssemblyStep} />
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_ORANGE, marginBottom: 8 }}><Wrench size={14} /> FASTENER SPECS</div>
          <div style={{ fontSize: 10, fontFamily: 'monospace', color: '#888' }}>
            {parts.filter(p => p.torque !== '-').map((p, i) => (
              <div key={i} style={{ marginBottom: 4 }}>
                <span style={{ color: p.color }}>{p.name}</span>: <span style={{ color: NEON_ORANGE }}>{p.torque}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

/* ═══════════ TAB 12: AI MECHANICAL AGENT ═══════════ */
function TabAIAgent() {
  const [chatInput, setChatInput] = useState('');
  const [messages, setMessages] = useState<{ role: string; content: string; time: string }[]>([
    { role: 'agent', content: 'AI Mechanical Agent initialized. I can analyze your design, suggest optimizations, predict failure modes, and recommend materials. What would you like to analyze?', time: '00:00' }
  ]);
  const [designScore, setDesignScore] = useState(78);
  const [optimizations, setOptimizations] = useState([
    { category: 'Material', suggestion: 'Consider upgrading from AISI 1020 to 4140 steel for 40% higher fatigue resistance', impact: 'high', score: +8 },
    { category: 'Geometry', suggestion: 'Increase root fillet radius from 0.38mm to 0.5mm to reduce stress concentration by 15%', impact: 'medium', score: +5 },
    { category: 'Heat Treat', suggestion: 'Add case hardening (HRC 58-62) to improve wear resistance by 3x', impact: 'high', score: +7 },
    { category: 'Lubrication', suggestion: 'Switch from grease to synthetic oil for 12% efficiency improvement at high RPM', impact: 'medium', score: +3 },
    { category: 'Manufacturing', suggestion: 'Use ground teeth (Ra 0.4) instead of cut (Ra 1.6) for quieter operation', impact: 'low', score: +2 },
  ]);
  const [failureModes, setFailureModes] = useState([
    { mode: 'Tooth Bending Fatigue', severity: 'High', probability: 'Medium', rpn: 12, color: NEON_RED },
    { mode: 'Surface Pitting', severity: 'Medium', probability: 'High', rpn: 15, color: NEON_ORANGE },
    { mode: 'Scuffing/Wear', severity: 'Low', probability: 'Medium', rpn: 6, color: NEON_YELLOW },
    { mode: 'Bearing Failure', severity: 'High', probability: 'Low', rpn: 5, color: NEON_BLUE },
    { mode: 'Shaft Fatigue', severity: 'Critical', probability: 'Low', rpn: 8, color: NEON_PURPLE },
  ]);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [agentMetrics, setAgentMetrics] = useState({ analysesRun: 47, issuesFound: 12, optimizationsSuggested: 8, confidenceLevel: 94 });

  const handleSend = () => {
    if (!chatInput.trim()) return;
    const time = new Date().toLocaleTimeString('en-US', { hour12: false, hour: '2-digit', minute: '2-digit' });
    setMessages(prev => [...prev, { role: 'user', content: chatInput, time }]);
    setChatInput('');
    setIsAnalyzing(true);
    setTimeout(() => {
      const responses = [
        'Analysis complete. Based on the current gear parameters, I recommend increasing the face width by 15% to distribute the load more evenly across the tooth surface.',
        'Your safety factor of 2.0 is adequate for general industrial applications. For aerospace or automotive, consider increasing to 3.0+.',
        'The Von Mises stress at the root fillet is approaching 85% of yield. This leaves limited margin for dynamic overloads. Consider increasing the fillet radius.',
        'Thermal analysis shows the oil temperature is within limits, but the cooling fin efficiency could be improved by 20% with optimized fin spacing.',
        'Based on the vibration spectrum, the dominant frequency matches the gear mesh frequency. No abnormal vibration patterns detected.',
      ];
      setMessages(prev => [...prev, { role: 'agent', content: responses[Math.floor(Math.random() * responses.length)], time }]);
      setIsAnalyzing(false);
      setDesignScore(prev => Math.min(100, prev + Math.floor(Math.random() * 3)));
    }, 1500);
  };

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 280px', gap: 12, height: '100%' }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
          <div style={gp()}>
            <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 8 }}><Cpu size={14} /> DESIGN SCORE</div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
              <div style={{ width: 80, height: 80, borderRadius: '50%', border: `4px solid ${designScore >= 80 ? NEON_GREEN : designScore >= 60 ? NEON_ORANGE : NEON_RED}`, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: `0 0 20px ${designScore >= 80 ? NEON_GREEN : designScore >= 60 ? NEON_ORANGE : NEON_RED}40` }}>
                <span style={{ fontSize: 24, fontWeight: 700, fontFamily: 'monospace', ...nt(designScore >= 80 ? NEON_GREEN : designScore >= 60 ? NEON_ORANGE : NEON_RED) }}>{designScore}</span>
              </div>
              <div style={{ fontSize: 10, fontFamily: 'monospace', color: '#888' }}>
                <div>Status: <span style={{ color: designScore >= 80 ? NEON_GREEN : NEON_ORANGE }}>{designScore >= 80 ? 'OPTIMAL' : 'GOOD'}</span></div>
                <div>Analyses: {agentMetrics.analysesRun}</div>
                <div>Issues: {agentMetrics.issuesFound}</div>
                <div>Confidence: {agentMetrics.confidenceLevel}%</div>
              </div>
            </div>
          </div>
          <div style={gp()}>
            <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_ORANGE, marginBottom: 8 }}><AlertTriangle size={14} /> FAILURE MODES (FMEA)</div>
            <div style={{ maxHeight: 120, overflowY: 'auto' }}>
              {failureModes.map((f, i) => (
                <div key={i} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '3px 0', borderBottom: '1px solid #222', fontSize: 9, fontFamily: 'monospace' }}>
                  <span style={{ color: f.color }}>{f.mode}</span>
                  <div style={{ display: 'flex', gap: 8 }}>
                    <span style={{ color: f.severity === 'Critical' || f.severity === 'High' ? NEON_RED : NEON_ORANGE }}>RPN:{f.rpn}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
        <div style={{ ...gp(), flex: 1, display: 'flex', flexDirection: 'column' }}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_PURPLE, marginBottom: 8 }}><MessageSquare size={14} /> AGENT CHAT</div>
          <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 8, maxHeight: 300, padding: '8px 0' }}>
            {messages.map((msg, i) => (
              <div key={i} style={{ alignSelf: msg.role === 'user' ? 'flex-end' : 'flex-start', maxWidth: '80%' }}>
                <div style={{ padding: '8px 12px', borderRadius: 8, fontSize: 11, fontFamily: 'monospace', background: msg.role === 'user' ? `${NEON_BLUE}20` : `${NEON_GREEN}20`, border: `1px solid ${msg.role === 'user' ? NEON_BLUE : NEON_GREEN}40`, color: '#ccc' }}>
                  {msg.content}
                </div>
                <div style={{ fontSize: 8, color: '#555', marginTop: 2, textAlign: msg.role === 'user' ? 'right' : 'left' }}>{msg.time}</div>
              </div>
            ))}
            {isAnalyzing && <div style={{ padding: '8px 12px', background: `${NEON_PURPLE}20`, border: `1px solid ${NEON_PURPLE}40`, borderRadius: 8, fontSize: 11, fontFamily: 'monospace', color: NEON_PURPLE, alignSelf: 'flex-start' }}>
              <RefreshCw size={12} style={{ display: 'inline', animation: 'spin 1s linear infinite' }} /> Analyzing...
            </div>}
          </div>
          <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
            <input value={chatInput} onChange={e => setChatInput(e.target.value)} onKeyDown={e => e.key === 'Enter' && handleSend()} placeholder="Ask the AI agent..."
              style={{ flex: 1, background: '#111', color: NEON_GREEN, border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, padding: '8px 12px', fontFamily: 'monospace', fontSize: 11 }} />
            <button onClick={handleSend} style={{ background: `${NEON_GREEN}30`, color: NEON_GREEN, border: `1px solid ${NEON_GREEN}60`, borderRadius: 8, padding: '8px 16px', cursor: 'pointer', fontFamily: 'monospace', fontSize: 11 }}>Send</button>
          </div>
        </div>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, overflowY: 'auto' }}>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 8 }}><TrendingUp size={14} /> OPTIMIZATION SUGGESTIONS</div>
          <div style={{ maxHeight: 400, overflowY: 'auto' }}>
            {optimizations.map((opt, i) => (
              <div key={i} style={{ padding: '8px', marginBottom: 6, background: '#111', borderRadius: 6, border: `1px solid ${opt.impact === 'high' ? NEON_GREEN : opt.impact === 'medium' ? NEON_ORANGE : '#333'}40` }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                  <span style={{ fontSize: 10, fontFamily: 'monospace', color: NEON_PURPLE }}>{opt.category}</span>
                  <GlowBadge color={opt.impact === 'high' ? NEON_GREEN : opt.impact === 'medium' ? NEON_ORANGE : '#888'}>+{opt.score}</GlowBadge>
                </div>
                <div style={{ fontSize: 10, fontFamily: 'monospace', color: '#aaa', lineHeight: 1.4 }}>{opt.suggestion}</div>
              </div>
            ))}
          </div>
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_BLUE, marginBottom: 8 }}><Database size={14} /> AGENT STATISTICS</div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6 }}>
            <Metric label="Analyses" value={agentMetrics.analysesRun} unit="" color={NEON_GREEN} />
            <Metric label="Issues" value={agentMetrics.issuesFound} unit="" color={NEON_RED} />
            <Metric label="Suggestions" value={agentMetrics.optimizationsSuggested} unit="" color={NEON_BLUE} />
            <Metric label="Confidence" value={agentMetrics.confidenceLevel} unit="%" color={NEON_PURPLE} />
          </div>
        </div>
      </div>
    </div>
  );
}

/* ═══════════ TAB 13: BEARING ANALYSIS ═══════════ */
function TabBearings() {
  const [bearingIdx, setBearingIdx] = useState(0);
  const [radialLoad, setRadialLoad] = useState(5000);
  const [axialLoad, setAxialLoad] = useState(1000);
  const [bearingSpeed, setBearingSpeed] = useState(3000);
  const [bearingLife, setBearingLife] = useState(20000);
  const [reliability, setReliability] = useState(90);
  const [lubricationVisc, setLubricationVisc] = useState(100);
  const [operatingTemp, setOperatingTemp] = useState(60);
  const [shaftDia, setShaftDia] = useState(25);
  const [showComparison, setShowComparison] = useState(true);
  const [showLife, setShowLife] = useState(true);
  const [selectedBearing, setSelectedBearing] = useState(0);

  const bearing = BEARING_DB[bearingIdx];

  const equivalentLoad = radialLoad + 1.5 * axialLoad;
  const l10Life = useMemo(() => {
    const C = bearing.loadCap * 1000;
    const P = equivalentLoad;
    return Math.pow(C / P, 3) * (1e6 / (60 * bearingSpeed));
  }, [bearing, equivalentLoad, bearingSpeed]);

  const adjustedLife = l10Life * (Math.log(1 / (1 - reliability / 100)) / Math.log(1 / 0.1));
  const speedRating = bearing.speed * 10000;
  const tempFactor = 1 - Math.max(0, (operatingTemp - 70) * 0.01);
  const viscosityRatio = lubricationVisc / 50;
  const dynamicCapacity = bearing.loadCap * 1000 * tempFactor;

  const lifeData = useMemo(() => Array.from({ length: 50 }, (_, i) => {
    const speed = 500 + i * 100;
    const life = Math.pow(dynamicCapacity / equivalentLoad, 3) * (1e6 / (60 * speed));
    return { speed, life: life / 1000 };
  }), [dynamicCapacity, equivalentLoad]);

  const comparisonData = useMemo(() => BEARING_DB.map(b => ({
    name: b.name.substring(0, 8),
    loadCap: b.loadCap,
    speed: b.speed * 100,
    life: b.life / 1000,
    cost: b.cost,
  })), []);

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 260px', gap: 12, height: '100%' }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
          <div style={gp()}>
            <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 6 }}>BEARING LIFE (L10)</div>
            <ResponsiveContainer width="100%" height={150}>
              <AreaChart data={lifeData}><CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="speed" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} label={{ value: 'Speed RPM', position: 'insideBottom', offset: -5, fill: '#666', fontSize: 9 }} /><YAxis stroke="#444" tick={{ fontSize: 8, fill: '#666' }} label={{ value: 'Life kh', angle: -90, position: 'insideLeft', fill: '#666', fontSize: 9 }} /><Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} /><Area type="monotone" dataKey="life" stroke={NEON_GREEN} fill={`${NEON_GREEN}20`} strokeWidth={1.5} /></AreaChart>
            </ResponsiveContainer>
          </div>
          {showComparison && <div style={gp()}>
            <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_ORANGE, marginBottom: 6 }}>BEARING COMPARISON</div>
            <ResponsiveContainer width="100%" height={150}>
              <RadarChart data={comparisonData}><PolarGrid stroke="#333" /><PolarAngleAxis dataKey="name" tick={{ fontSize: 7, fill: '#888' }} /><Radar name="Load" dataKey="loadCap" stroke={NEON_GREEN} fill={NEON_GREEN} fillOpacity={0.15} /><Radar name="Speed" dataKey="speed" stroke={NEON_BLUE} fill={NEON_BLUE} fillOpacity={0.15} /></RadarChart>
            </ResponsiveContainer>
          </div>}
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(5, 1fr)', gap: 8 }}>
          <Metric label="L10 Life" value={(adjustedLife / 1000).toFixed(0)} unit="kh" color={NEON_GREEN} icon={<Clock size={14} />} />
          <Metric label="Equiv Load" value={(equivalentLoad / 1000).toFixed(1)} unit="kN" color={NEON_ORANGE} icon={<Weight size={14} />} />
          <Metric label="Speed Rating" value={speedRating.toFixed(0)} unit="rpm" color={NEON_BLUE} icon={<Gauge size={14} />} />
          <Metric label="Dynamic Cap" value={(dynamicCapacity / 1000).toFixed(1)} unit="kN" color={NEON_PURPLE} icon={<Target size={14} />} />
          <Metric label="Visc Ratio" value={viscosityRatio.toFixed(2)} unit="k" color={NEON_CYAN} icon={<Droplets size={14} />} />
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_PURPLE, marginBottom: 6 }}>BEARING TYPE PROPERTIES</div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(8, 1fr)', gap: 6 }}>
            {BEARING_DB.map((b, i) => (
              <div key={i} onClick={() => setSelectedBearing(i)} style={{ ...gp(selectedBearing === i ? `${NEON_GREEN}15` : '#111', selectedBearing === i ? NEON_GREEN : '#333'), padding: 8, cursor: 'pointer', textAlign: 'center' }}>
                <div style={{ fontSize: 9, fontFamily: 'monospace', color: selectedBearing === i ? NEON_GREEN : '#888', lineHeight: 1.3 }}>{b.name}</div>
                <div style={{ fontSize: 8, color: '#555', marginTop: 4 }}>{b.loadCap}kN | {(b.speed * 10000).toFixed(0)}rpm</div>
              </div>
            ))}
          </div>
        </div>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, overflowY: 'auto' }}>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 8 }}><CircleDot size={14} /> BEARING CONFIG</div>
          <Slider label="Radial Load" value={radialLoad} min={0} max={50000} step={100} unit="N" onChange={setRadialLoad} />
          <Slider label="Axial Load" value={axialLoad} min={0} max={20000} step={100} unit="N" onChange={setAxialLoad} color={NEON_ORANGE} />
          <Slider label="Speed" value={bearingSpeed} min={100} max={20000} step={100} unit="rpm" onChange={setBearingSpeed} color={NEON_BLUE} />
          <Slider label="Target Life" value={bearingLife} min={1000} max={100000} step={1000} unit="hrs" onChange={setBearingLife} />
          <Slider label="Reliability" value={reliability} min={50} max={99.99} step={0.01} unit="%" onChange={setReliability} />
          <Slider label="Oil Viscosity" value={lubricationVisc} min={10} max={500} step={10} unit="cSt" onChange={setLubricationVisc} color={NEON_CYAN} />
          <Slider label="Bearing Temp" value={operatingTemp} min={-20} max={150} step={5} unit="C" onChange={setOperatingTemp} color={NEON_ORANGE} />
          <Slider label="Shaft Dia" value={shaftDia} min={10} max={200} step={1} unit="mm" onChange={setShaftDia} />
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_BLUE, marginBottom: 8 }}><Info size={14} /> SELECTION WIZARD</div>
          <div style={{ fontSize: 10, fontFamily: 'monospace', color: '#888' }}>
            <div>Best Fit: <span style={{ color: NEON_GREEN }}>{BEARING_DB.sort((a, b) => {
              const scoreA = a.loadCap * a.speed * (1 / a.cost);
              const scoreB = b.loadCap * b.speed * (1 / b.cost);
              const adjA = scoreA * (axialLoad > radialLoad ? (a.name.includes('Taper') || a.name.includes('Angular') ? 2 : 1) : 1);
              const adjB = scoreB * (axialLoad > radialLoad ? (b.name.includes('Taper') || b.name.includes('Angular') ? 2 : 1) : 1);
              return adjB - adjA;
            })[0].name}</span></div>
            <div>L10 Required: {bearingLife} hrs</div>
            <div>L10 Actual: {(adjustedLife / 1000).toFixed(0)} kh</div>
            <div>Status: <span style={{ color: adjustedLife / 1000 >= bearingLife / 1000 ? NEON_GREEN : NEON_RED }}>{adjustedLife / 1000 >= bearingLife / 1000 ? 'ADEQUATE' : 'INSUFFICIENT'}</span></div>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ═══════════ TAB 14: SPRING DESIGN ═══════════ */
function TabSprings() {
  const [springIdx, setSpringIdx] = useState(0);
  const [springLoad, setSpringLoad] = useState(50);
  const [wireDia, setWireDia] = useState(3);
  const [coilDia, setCoilDia] = useState(25);
  const [freeLen, setFreeLen] = useState(80);
  const [numCoils, setNumCoils] = useState(8);
  const [shearMod, setShearMod] = useState(79000);
  const [springRate, setSpringRate] = useState(0);
  const [springStress, setSpringStress] = useState(0);
  const [springDeflection, setSpringDeflection] = useState(0);
  const [fatigueLife, setFatigueLife] = useState(0);
  const [animDeflect, setAnimDeflect] = useState(0);
  const [showStress, setShowStress] = useState(true);
  const [showFatigue, setShowFatigue] = useState(true);
  const [selectedSpring, setSelectedSpring] = useState(0);

  useAnimFrame(dt => setAnimDeflect(d => {
    const target = springLoad / (springRate || 1);
    return d + (target - d) * dt * 3;
  }));

  useEffect(() => {
    const G = shearMod;
    const d = wireDia;
    const D = coilDia;
    const n = numCoils;
    const k = (G * d ** 4) / (8 * D ** 3 * n);
    const C = D / d;
    const Ks = 1 + 0.5 / C;
    const stress = Ks * 8 * springLoad * D / (Math.PI * d ** 3);
    const deflection = springLoad / k;
    const tau = stress;
    const fatigue = tau > 0 ? Math.pow(10, 6 - tau / 200) : Infinity;
    setSpringRate(k);
    setSpringStress(stress);
    setSpringDeflection(deflection);
    setFatigueLife(fatigue);
  }, [shearMod, wireDia, coilDia, numCoils, springLoad]);

  const stressHistory = useMemo(() => Array.from({ length: 50 }, (_, i) => {
    const load = i * springLoad / 25;
    const C = coilDia / wireDia;
    const Ks = 1 + 0.5 / C;
    return { load, stress: Ks * 8 * load * coilDia / (Math.PI * wireDia ** 3), deflection: load / (springRate || 1) };
  }), [springLoad, wireDia, coilDia, springRate]);

  const fatigueData = useMemo(() => Array.from({ length: 50 }, (_, i) => {
    const stress = 100 + i * 20;
    return { stress, life: Math.pow(10, 6 - stress / 200) / 1000 };
  }), []);

  return (
    <div style={{ display: 'grid', gridTemplateColumns: '1fr 260px', gap: 12, height: '100%' }}>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        <div style={{ ...gp(), flex: 1, minHeight: 300, position: 'relative' }}>
          <svg width="100%" height="100%" viewBox="0 0 700 350">
            <rect width="700" height="350" fill="#0a0a1a" />
            {/* Spring visualization */}
            <g>
              <rect x={300} y={40} width={100} height={10} fill="#333" stroke="#555" strokeWidth={1} rx={2} />
              <rect x={300} y={40 + freeLen - animDeflect} width={100} height={10} fill="#333" stroke="#555" strokeWidth={1} rx={2} />
              {Array.from({ length: numCoils }, (_, i) => {
                const startY = 50 + i * ((freeLen - animDeflect) / numCoils);
                const endY = 50 + (i + 0.5) * ((freeLen - animDeflect) / numCoils);
                return (
                  <g key={i}>
                    <line x1={310} y1={startY} x2={390} y2={endY} stroke={showStress ? (springStress > 800 ? NEON_RED : springStress > 500 ? NEON_ORANGE : NEON_GREEN) : NEON_PURPLE} strokeWidth={2.5} />
                    <line x1={390} y1={endY} x2={310} y2={50 + (i + 1) * ((freeLen - animDeflect) / numCoils)} stroke={showStress ? (springStress > 800 ? NEON_RED : springStress > 500 ? NEON_ORANGE : NEON_GREEN) : NEON_PURPLE} strokeWidth={2.5} />
                  </g>
                );
              })}
              {/* Load arrow */}
              <line x1={350} y1={40 + freeLen - animDeflect + 15} x2={350} y2={40 + freeLen - animDeflect + 40} stroke={NEON_RED} strokeWidth={2} />
              <polygon points={`346,${40 + freeLen - animDeflect + 40} 354,${40 + freeLen - animDeflect + 40} 350,${40 + freeLen - animDeflect + 48}`} fill={NEON_RED} />
              <text x={370} y={40 + freeLen - animDeflect + 35} fill={NEON_RED} fontSize={10} fontFamily="monospace">{springLoad}N</text>
              {/* Labels */}
              <text x={420} y={50 + (freeLen - animDeflect) / 2} fill={NEON_PURPLE} fontSize={9} fontFamily="monospace">
                Free: {freeLen}mm{'\n'}Loaded: {(freeLen - animDeflect).toFixed(1)}mm{'\n'}Deflection: {animDeflect.toFixed(1)}mm
              </text>
              <text x={240} y={50 + (freeLen - animDeflect) / 2} fill={NEON_GREEN} fontSize={9} fontFamily="monospace" textAnchor="end">
                k = {springRate.toFixed(1)} N/mm{'\n'}Stress = {springStress.toFixed(0)} MPa{'\n'}Life = {fatigueLife > 1e6 ? '>1M' : fatigueLife.toFixed(0)} cycles
              </text>
            </g>
            {/* Spring type selection */}
            <g>
              {SPRING_DB.map((s, i) => (
                <g key={i} onClick={() => setSelectedSpring(i)} style={{ cursor: 'pointer' }}>
                  <rect x={50 + i * 130} y={300} width={120} height={35} fill={selectedSpring === i ? `${NEON_GREEN}20` : '#111'} stroke={selectedSpring === i ? NEON_GREEN : '#333'} strokeWidth={1} rx={6} />
                  <text x={110 + i * 130} y={320} textAnchor="middle" fill={selectedSpring === i ? NEON_GREEN : '#888'} fontSize={9} fontFamily="monospace">{s.name}</text>
                </g>
              ))}
            </g>
          </svg>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
          {showStress && <div style={gp()}>
            <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_ORANGE, marginBottom: 6 }}>STRESS vs LOAD</div>
            <ResponsiveContainer width="100%" height={120}>
              <LineChart data={stressHistory}><CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="load" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><YAxis yAxisId="l" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><YAxis yAxisId="r" orientation="right" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} /><Line yAxisId="l" type="monotone" dataKey="stress" stroke={NEON_ORANGE} dot={false} strokeWidth={1.5} name="Stress MPa" /><Line yAxisId="r" type="monotone" dataKey="deflection" stroke={NEON_BLUE} dot={false} strokeWidth={1.5} name="Deflection mm" /></LineChart>
            </ResponsiveContainer>
          </div>}
          {showFatigue && <div style={gp()}>
            <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_RED, marginBottom: 6 }}>FATIGUE LIFE</div>
            <ResponsiveContainer width="100%" height={120}>
              <AreaChart data={fatigueData}><CartesianGrid strokeDasharray="3 3" stroke="#222" /><XAxis dataKey="stress" stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><YAxis stroke="#444" tick={{ fontSize: 8, fill: '#666' }} /><Tooltip contentStyle={{ background: '#111', border: `1px solid ${BORDER_GLOW}`, borderRadius: 8, fontFamily: 'monospace', fontSize: 10 }} /><Area type="monotone" dataKey="life" stroke={NEON_RED} fill={`${NEON_RED}20`} strokeWidth={1.5} /></AreaChart>
            </ResponsiveContainer>
          </div>}
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 8 }}>
          <Metric label="Spring Rate" value={springRate.toFixed(1)} unit="N/mm" color={NEON_GREEN} icon={<Zap size={14} />} />
          <Metric label="Stress" value={springStress.toFixed(0)} unit="MPa" color={springStress > 800 ? NEON_RED : NEON_ORANGE} icon={<Target size={14} />} />
          <Metric label="Deflection" value={animDeflect.toFixed(1)} unit="mm" color={NEON_BLUE} icon={<Move size={14} />} />
          <Metric label="Fatigue" value={fatigueLife > 1e6 ? '>1M' : fatigueLife.toFixed(0)} unit="cyc" color={NEON_PURPLE} icon={<Activity size={14} />} />
        </div>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 8, overflowY: 'auto' }}>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 8 }}><Zap size={14} /> SPRING PARAMETERS</div>
          <Slider label="Applied Load" value={springLoad} min={0} max={500} step={5} unit="N" onChange={setSpringLoad} />
          <Slider label="Wire Dia" value={wireDia} min={0.5} max={15} step={0.5} unit="mm" onChange={setWireDia} color={NEON_ORANGE} />
          <Slider label="Coil Dia" value={coilDia} min={5} max={80} step={1} unit="mm" onChange={setCoilDia} />
          <Slider label="Free Length" value={freeLen} min={10} max={200} step={1} unit="mm" onChange={setFreeLen} />
          <Slider label="Active Coils" value={numCoils} min={2} max={30} step={1} unit="" onChange={setNumCoils} />
          <Slider label="Shear Modulus" value={shearMod} min={10000} max={120000} step={1000} unit="MPa" onChange={setShearMod} color={NEON_PURPLE} />
        </div>
        <div style={gp()}>
          <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_PURPLE, marginBottom: 8 }}><CheckCircle size={14} /> SPRING SELECTION</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
            {SPRING_DB.map((s, i) => (
              <div key={i} onClick={() => { setSpringIdx(i); setSelectedSpring(i); setWireDia(s.wireDia || wireDia); setCoilDia(s.coilDia); setFreeLen(s.freeLen || freeLen); }}
                style={{ padding: '6px 8px', background: selectedSpring === i ? `${NEON_GREEN}15` : '#111', border: `1px solid ${selectedSpring === i ? NEON_GREEN : '#333'}40`, borderRadius: 4, cursor: 'pointer', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <span style={{ fontSize: 10, fontFamily: 'monospace', color: selectedSpring === i ? NEON_GREEN : '#888' }}>{s.name}</span>
                <span style={{ fontSize: 9, fontFamily: 'monospace', color: '#555' }}>k={s.k} N/mm</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

/* ═══════════ MAIN EXPORT ═══════════ */
export default function MechanicalDesign() {
  const [activeTab, setActiveTab] = useState<TabId>('gear3d');
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [alerts, setAlerts] = useState<{ msg: string; color: string; time: string }[]>([
    { msg: 'System initialized - All modules ready', color: NEON_GREEN, time: '00:00' },
    { msg: 'AI Agent online - 47 analyses completed', color: NEON_BLUE, time: '00:00' },
    { msg: 'Material database loaded - 48 entries', color: NEON_PURPLE, time: '00:00' },
  ]);
  const [liveTime, setLiveTime] = useState(0);
  const [cpuUsage, setCpuUsage] = useState(42);
  const [memUsage, setMemUsage] = useState(67);
  const [diskIO, setDiskIO] = useState(23);

  useAnimFrame(() => {
    setLiveTime(t => t + 0.016);
    setCpuUsage(40 + Math.sin(Date.now() * 0.001) * 10 + Math.random() * 5);
    setMemUsage(65 + Math.sin(Date.now() * 0.0005) * 5 + Math.random() * 3);
    setDiskIO(20 + Math.sin(Date.now() * 0.002) * 10 + Math.random() * 5);
  });

  const tabContent = useMemo(() => {
    switch (activeTab) {
      case 'gear3d': return <Tab3DGearTrain />;
      case 'gear2d': return <TabGearSystem />;
      case 'fea': return <TabFEAStress />;
      case 'thermal': return <TabThermalSim />;
      case 'vibration': return <TabVibration />;
      case 'tolerance': return <TabTolerance />;
      case 'kinematics': return <TabKinematics />;
      case 'cfd': return <TabCFD />;
      case 'materials': return <TabMaterials />;
      case 'manufacturing': return <TabManufacturing />;
      case 'assembly': return <TabAssembly />;
      case 'aiAgent': return <TabAIAgent />;
      case 'bearings': return <TabBearings />;
      case 'springs': return <TabSprings />;
      default: return <Tab3DGearTrain />;
    }
  }, [activeTab]);

  return (
    <div style={{ width: '100%', height: '100vh', background: '#0a0a0f', color: '#fff', fontFamily: 'monospace', display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
      {/* Top Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '8px 16px', background: 'rgba(10,10,20,0.95)', borderBottom: `1px solid ${BORDER_GLOW}`, backdropFilter: 'blur(12px)', minHeight: 48 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Cog size={20} style={{ color: NEON_GREEN }} />
            <span style={{ fontSize: 16, fontWeight: 700, ...nt(NEON_GREEN), letterSpacing: '0.05em' }}>MECHANICAL DESIGN BRAIN</span>
          </div>
          <GlowBadge color={NEON_GREEN}>v3.2.1</GlowBadge>
          <GlowBadge color={NEON_BLUE}>LIVE</GlowBadge>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 16, fontSize: 10, fontFamily: 'monospace' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <Cpu size={12} style={{ color: NEON_GREEN }} />
            <span style={{ color: '#888' }}>CPU:</span>
            <span style={{ color: cpuUsage > 80 ? NEON_RED : NEON_GREEN }}>{cpuUsage.toFixed(0)}%</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <Database size={12} style={{ color: NEON_BLUE }} />
            <span style={{ color: '#888' }}>MEM:</span>
            <span style={{ color: memUsage > 80 ? NEON_RED : NEON_BLUE }}>{memUsage.toFixed(0)}%</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <Activity size={12} style={{ color: NEON_ORANGE }} />
            <span style={{ color: '#888' }}>IO:</span>
            <span style={{ color: NEON_ORANGE }}>{diskIO.toFixed(0)}%</span>
          </div>
          <span style={{ color: '#555' }}>|</span>
          <span style={{ color: '#888' }}>{new Date().toLocaleTimeString()}</span>
          <StatusDot active={true} label="Online" />
        </div>
      </div>

      {/* Tab Bar */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 2, padding: '4px 16px', background: 'rgba(15,15,25,0.95)', borderBottom: '1px solid #1a1a2e', overflowX: 'auto', flexShrink: 0 }}>
        {TABS.map(tab => (
          <motion.button key={tab.id} onClick={() => setActiveTab(tab.id)}
            whileHover={{ scale: 1.02 }} whileTap={{ scale: 0.98 }}
            style={{
              display: 'flex', alignItems: 'center', gap: 6, padding: '6px 14px',
              background: activeTab === tab.id ? `${NEON_GREEN}18` : 'transparent',
              color: activeTab === tab.id ? NEON_GREEN : '#666',
              border: `1px solid ${activeTab === tab.id ? `${NEON_GREEN}40` : 'transparent'}`,
              borderRadius: 6, cursor: 'pointer', fontFamily: 'monospace', fontSize: 11,
              whiteSpace: 'nowrap', transition: 'all 0.2s',
            }}>
            {tab.icon}
            {tab.label}
          </motion.button>
        ))}
      </div>

      {/* Main Content Area */}
      <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
        {/* Tab Content */}
        <div style={{ flex: 1, padding: 12, overflow: 'hidden' }}>
          <AnimatePresence mode="wait">
            <motion.div key={activeTab} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }} transition={{ duration: 0.2 }} style={{ height: '100%' }}>
              {tabContent}
            </motion.div>
          </AnimatePresence>
        </div>

        {/* Right Sidebar */}
        {sidebarOpen && (
          <div style={{ width: 240, borderLeft: `1px solid ${BORDER_GLOW}`, background: 'rgba(10,10,20,0.95)', padding: 12, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: 8, flexShrink: 0 }}>
            <div style={gp()}>
              <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_GREEN, marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}><Cpu size={14} /> LIVE METRICS</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
                {[
                  { label: 'CPU Usage', value: `${cpuUsage.toFixed(0)}%`, color: cpuUsage > 80 ? NEON_RED : NEON_GREEN },
                  { label: 'Memory', value: `${memUsage.toFixed(0)}%`, color: memUsage > 80 ? NEON_RED : NEON_BLUE },
                  { label: 'Disk I/O', value: `${diskIO.toFixed(0)}%`, color: NEON_ORANGE },
                  { label: 'Uptime', value: `${(liveTime / 60).toFixed(1)}m`, color: NEON_PURPLE },
                ].map((m, i) => (
                  <div key={i} style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10, fontFamily: 'monospace' }}>
                    <span style={{ color: '#888' }}>{m.label}</span>
                    <span style={{ color: m.color }}>{m.value}</span>
                  </div>
                ))}
              </div>
            </div>

            <div style={gp()}>
              <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_PURPLE, marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}><Cpu size={14} /> AI RECOMMENDATIONS</div>
              <div style={{ fontSize: 10, fontFamily: 'monospace', color: '#aaa', lineHeight: 1.5 }}>
                <div style={{ marginBottom: 6, padding: '6px 8px', background: `${NEON_GREEN}10`, borderRadius: 4, borderLeft: `2px solid ${NEON_GREEN}` }}>
                  Consider increasing gear module for higher load capacity.
                </div>
                <div style={{ marginBottom: 6, padding: '6px 8px', background: `${NEON_BLUE}10`, borderRadius: 4, borderLeft: `2px solid ${NEON_BLUE}` }}>
                  Material upgrade to 4140 steel recommended for fatigue life.
                </div>
                <div style={{ padding: '6px 8px', background: `${NEON_ORANGE}10`, borderRadius: 4, borderLeft: `2px solid ${NEON_ORANGE}` }}>
                  Thermal management adequate. Monitor oil temperature.
                </div>
              </div>
            </div>

            <div style={gp()}>
              <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_ORANGE, marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}><Bell size={14} /> ALERTS</div>
              <div style={{ maxHeight: 200, overflowY: 'auto' }}>
                {alerts.map((a, i) => (
                  <div key={i} style={{ padding: '4px 6px', marginBottom: 4, background: '#111', borderRadius: 4, borderLeft: `2px solid ${a.color}`, fontSize: 9, fontFamily: 'monospace' }}>
                    <span style={{ color: a.color }}>{a.msg}</span>
                    <div style={{ color: '#444', marginTop: 2 }}>{a.time}</div>
                  </div>
                ))}
              </div>
            </div>

            <div style={gp()}>
              <div style={{ fontSize: 11, fontFamily: 'monospace', color: NEON_CYAN, marginBottom: 8, display: 'flex', alignItems: 'center', gap: 6 }}><Layers3 size={14} /> MODULE STATUS</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                {[
                  { name: '3D Engine', status: true },
                  { name: 'FEA Solver', status: true },
                  { name: 'Thermal Sim', status: true },
                  { name: 'Vibration', status: true },
                  { name: 'CFD Module', status: true },
                  { name: 'AI Agent', status: true },
                  { name: 'Bearing DB', status: true },
                  { name: 'Spring Calc', status: true },
                ].map((m, i) => (
                  <div key={i} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: 10, fontFamily: 'monospace' }}>
                    <span style={{ color: '#888' }}>{m.name}</span>
                    <StatusDot active={m.status} label={m.status ? 'OK' : 'ERR'} />
                  </div>
                ))}
              </div>
            </div>

            <div style={{ marginTop: 'auto', padding: '8px 0', borderTop: '1px solid #1a1a2e' }}>
              <div style={{ fontSize: 9, fontFamily: 'monospace', color: '#444', textAlign: 'center' }}>
                MechanicalDesign Brain v3.2.1
                <br />14 Modules | 100+ Features
                <br />React + Three.js + Recharts
              </div>
            </div>
          </div>
        )}

        {/* Sidebar Toggle */}
        <button onClick={() => setSidebarOpen(!sidebarOpen)} style={{
          position: 'fixed', right: sidebarOpen ? 248 : 8, top: '50%', transform: 'translateY(-50%)',
          width: 20, height: 40, background: `${NEON_GREEN}20`, border: `1px solid ${NEON_GREEN}40`,
          borderRadius: 4, cursor: 'pointer', display: 'flex', alignItems: 'center', justifyContent: 'center',
          color: NEON_GREEN, zIndex: 50, transition: 'right 0.3s',
        }}>
          {sidebarOpen ? <ChevronRight size={12} /> : <ChevronLeft size={12} />}
        </button>
      </div>

      {/* Bottom Status Bar */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '4px 16px', background: 'rgba(10,10,20,0.95)', borderTop: `1px solid ${BORDER_GLOW}`, fontSize: 10, fontFamily: 'monospace', flexShrink: 0 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <span style={{ color: NEON_GREEN }}>●</span>
          <span style={{ color: '#888' }}>Active: {TABS.find(t => t.id === activeTab)?.label}</span>
          <span style={{ color: '#444' }}>|</span>
          <span style={{ color: '#666' }}>14 tabs | 100+ features | 48 materials</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <StatusDot active={true} label="3D Engine" />
          <StatusDot active={true} label="AI Agent" />
          <span style={{ color: '#555' }}>|</span>
          <span style={{ color: '#666' }}>Session: {(liveTime / 60).toFixed(1)}m</span>
        </div>
      </div>
    </div>
  );
}

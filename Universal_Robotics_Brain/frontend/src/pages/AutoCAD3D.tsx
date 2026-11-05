import { useState, useEffect, useRef, useCallback, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip,
  ResponsiveContainer, BarChart, Bar, LineChart, Line, PieChart, Pie, Cell
} from 'recharts';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import {
  OrbitControls, Environment, Text, Grid as DreiGrid, Edges, Wireframe, Center
} from '@react-three/drei';
import * as THREE from 'three';
import {
  Box, Circle, Triangle, Cylinder as CylinderIcon, Play, Pause, RotateCcw,
  RotateCw, Eye, EyeOff, Layers, Grid, Trash2, Plus, Move, Settings, Maximize2,
  Minimize2, Camera, Crosshair, Target, Ruler, Compass, Magnet, Lock, Unlock, Copy,
  Save, Upload, Download, FileCode, FolderOpen, Clock, Zap, Cpu, Brain,
  MessageSquare, Send, ChevronDown, ChevronRight, ChevronLeft, X,
  CheckCircle2, AlertCircle, AlertTriangle, Info, BarChart3, TrendingUp, Activity,
  Database, HardDrive, GitBranch, Terminal, Palette, Sun, Moon, Sparkles, Flame,
  Wind, Code, PenTool, Bookmark, Flag, Paperclip,   ScanLine,
  CircleDot, ArrowRight, RefreshCw, Workflow, Beaker, Lightbulb, Gauge, Scaling,
  Move3d, Scan, Focus, Aperture, Crop, Image, Film, Monitor, MousePointer, Hand,
  Stamp, Paintbrush, Droplet, Link, Globe, MapPin, Navigation, Radar, Satellite,
  Signal, Power, Battery, BatteryFull, BatteryLow, Cloud, CloudRain, CloudSun,
  Ear, HeartPulse, ShieldCheck, ShieldAlert, Key, Fingerprint, QrCode, Mail,
  Inbox, Archive, Star, Tag, Tags, Folder, FolderTree, File, FileText, FileImage,
  Server, Cog, Wrench, Hammer, Drill, Scissors, Home, Table, ListOrdered,
  BookOpen, SplitSquareHorizontal, Columns, Grid3x3, LayoutGrid, AlignLeft,
  Square as SquareIcon, TriangleRight, Cylinder as CylinderShape, Hexagon, Pentagon,
  Octagon, Diamond
} from 'lucide-react';

/* ═══════════════════════════════ TYPES ═══════════════════════════════ */

interface CadObject {
  id: string; name: string;
  type: 'box' | 'sphere' | 'cylinder' | 'cone' | 'torus' | 'dodecahedron' | 'icosahedron' | 'octahedron' | 'tetrahedron';
  position: [number, number, number]; rotation: [number, number, number]; scale: [number, number, number];
  color: string; wireframe: boolean; visible: boolean; material: string; locked: boolean;
}
interface Keyframe { time: number; position: [number, number, number]; rotation: [number, number, number]; scale: [number, number, number]; easing: string; }
interface AnimationTrack { objectId: string; objectName: string; keyframes: Keyframe[]; color: string; }
interface Constraint { id: string; type: 'coincident' | 'parallel' | 'perpendicular' | 'concentric' | 'distance' | 'angle'; partA: string; partB: string; value?: number; status: 'satisfied' | 'violated' | 'overconstrained'; }
interface WeldJoint { id: string; type: 'butt' | 'fillet' | 'lap' | 'corner' | 'edge'; position: [number, number, number]; length: number; strength: number; hazWidth: number; sequence: number; }
interface BOMItem { part: string; quantity: number; material: string; weight: number; cost: number; }
interface Parameter { name: string; value: number; unit: string; expression: string; min: number; max: number; }
interface ChatMessage { id: string; role: 'user' | 'ai'; content: string; timestamp: number; }
interface Issue { id: string; title: string; status: 'open' | 'in-progress' | 'resolved' | 'closed'; priority: 'low' | 'medium' | 'high' | 'critical'; assignee: string; createdAt: string; }
interface Markup { id: string; type: 'redline' | 'comment' | 'dimension' | 'note'; text: string; position: [number, number, number]; color: string; author: string; timestamp: string; }
interface Viewpoint { name: string; position: [number, number, number]; target: [number, number, number]; saved: boolean; }
interface CadFile { name: string; type: 'folder' | 'file'; extension?: string; size?: string; modified?: string; children?: CadFile[]; version?: number; }

/* ═══════════════════════════════ CONSTANTS ═══════════════════════════════ */

const NG = '#00ff88', NB = '#00bbff', NO = '#ff8800', NP = '#a855f7', NPK = '#ff006e';
const COLORS = [NG, NB, NO, NP, NPK, '#fbbf24', '#34d399', '#60a5fa'];

const PRIMITIVES: { type: CadObject['type']; label: string; icon: string }[] = [
  { type: 'box', label: 'Box', icon: '■' }, { type: 'sphere', label: 'Sphere', icon: '●' },
  { type: 'cylinder', label: 'Cylinder', icon: '⬮' }, { type: 'cone', label: 'Cone', icon: '▲' },
  { type: 'torus', label: 'Torus', icon: '◎' }, { type: 'dodecahedron', label: 'Dodeca', icon: '⬡' },
  { type: 'icosahedron', label: 'Icosa', icon: '⬢' }, { type: 'octahedron', label: 'Octa', icon: '◇' },
  { type: 'tetrahedron', label: 'Tetra', icon: '△' },
];
const CAM_PRESETS = [
  { name: 'Perspective', position: [5, 4, 5] as [number,number,number], target: [0,0,0] as [number,number,number] },
  { name: 'Top', position: [0, 10, 0.01] as [number,number,number], target: [0,0,0] as [number,number,number] },
  { name: 'Front', position: [0, 0, 10] as [number,number,number], target: [0,0,0] as [number,number,number] },
  { name: 'Right', position: [10, 0, 0] as [number,number,number], target: [0,0,0] as [number,number,number] },
  { name: 'Isometric', position: [7, 7, 7] as [number,number,number], target: [0,0,0] as [number,number,number] },
];
const MAT_PRESETS = [
  { name: 'Steel', color: '#8899aa', roughness: 0.4, metalness: 0.9 },
  { name: 'Aluminum', color: '#b0c0d0', roughness: 0.3, metalness: 0.8 },
  { name: 'Plastic', color: '#ff4444', roughness: 0.7, metalness: 0.0 },
  { name: 'Wood', color: '#8B4513', roughness: 0.8, metalness: 0.0 },
  { name: 'Glass', color: '#aaddff', roughness: 0.1, metalness: 0.1 },
  { name: 'Rubber', color: '#222222', roughness: 0.95, metalness: 0.0 },
  { name: 'Copper', color: '#cc7744', roughness: 0.35, metalness: 0.95 },
  { name: 'Gold', color: '#ffd700', roughness: 0.2, metalness: 1.0 },
];

const DEF_OBJ: CadObject[] = [
  { id:'o1', name:'Base Block', type:'box', position:[0,0.5,0], rotation:[0,0,0], scale:[2,1,1.5], color:NB, wireframe:false, visible:true, material:'Steel', locked:false },
  { id:'o2', name:'Main Shaft', type:'cylinder', position:[2,1,0], rotation:[0,0,0], scale:[0.3,2,0.3], color:NG, wireframe:false, visible:true, material:'Aluminum', locked:false },
  { id:'o3', name:'Joint Sphere', type:'sphere', position:[-1.5,1,0], rotation:[0,0,0], scale:[0.8,0.8,0.8], color:NP, wireframe:false, visible:true, material:'Copper', locked:false },
  { id:'o4', name:'Top Cone', type:'cone', position:[0,2.5,0], rotation:[0,0,0], scale:[0.5,1,0.5], color:NO, wireframe:false, visible:true, material:'Plastic', locked:false },
  { id:'o5', name:'Ring Mount', type:'torus', position:[0,0.3,0], rotation:[Math.PI/2,0,0], scale:[1.2,1.2,0.15], color:NPK, wireframe:false, visible:true, material:'Steel', locked:false },
];
const INIT_KF: AnimationTrack[] = [
  { objectId:'o1', objectName:'Base Block', color:NB, keyframes:[
    { time:0, position:[0,0.5,0], rotation:[0,0,0], scale:[2,1,1.5], easing:'linear' },
    { time:2, position:[0,1.5,0], rotation:[0,Math.PI,0], scale:[2,1,1.5], easing:'easeInOut' },
    { time:4, position:[0,0.5,0], rotation:[0,0,0], scale:[2,1,1.5], easing:'easeInOut' },
  ]},
  { objectId:'o2', objectName:'Main Shaft', color:NG, keyframes:[
    { time:0, position:[2,1,0], rotation:[0,0,0], scale:[0.3,2,0.3], easing:'linear' },
    { time:1.5, position:[2,2,0], rotation:[Math.PI,0,0], scale:[0.3,2,0.3], easing:'easeOut' },
    { time:4, position:[2,1,0], rotation:[0,0,0], scale:[0.3,2,0.3], easing:'easeInOut' },
  ]},
  { objectId:'o3', objectName:'Joint Sphere', color:NP, keyframes:[
    { time:0, position:[-1.5,1,0], rotation:[0,0,0], scale:[0.8,0.8,0.8], easing:'linear' },
    { time:2, position:[-1.5,3,1], rotation:[0,Math.PI*2,0], scale:[1.2,1.2,1.2], easing:'easeInOut' },
    { time:4, position:[-1.5,1,0], rotation:[0,0,0], scale:[0.8,0.8,0.8], easing:'easeInOut' },
  ]},
];
const INIT_PARAMS: Parameter[] = [
  { name:'length', value:200, unit:'mm', expression:'L', min:50, max:500 },
  { name:'width', value:150, unit:'mm', expression:'W', min:50, max:400 },
  { name:'height', value:100, unit:'mm', expression:'H', min:20, max:300 },
  { name:'radius', value:25, unit:'mm', expression:'R', min:5, max:100 },
  { name:'thickness', value:8, unit:'mm', expression:'T', min:1, max:50 },
  { name:'angle', value:45, unit:'deg', expression:'A', min:0, max:180 },
  { name:'mass', value:2.45, unit:'kg', expression:'M=rho*V', min:0.1, max:100 },
  { name:'stress', value:142.5, unit:'MPa', expression:'sigma=F/A', min:0, max:500 },
];
const INIT_BOM: BOMItem[] = [
  { part:'Main Housing', quantity:1, material:'Aluminum 6061', weight:1.2, cost:45.00 },
  { part:'Drive Shaft', quantity:1, material:'Steel 4140', weight:0.8, cost:32.50 },
  { part:'Ball Bearing', quantity:4, material:'Chrome Steel', weight:0.05, cost:8.75 },
  { part:'Spur Gear', quantity:2, material:'Bronze', weight:0.3, cost:22.00 },
  { part:'Mounting Bolt M8', quantity:8, material:'Steel 8.8', weight:0.02, cost:0.45 },
  { part:'Seal Ring', quantity:2, material:'NBR Rubber', weight:0.01, cost:1.20 },
  { part:'Retaining Ring', quantity:3, material:'Spring Steel', weight:0.005, cost:0.85 },
  { part:'Cover Plate', quantity:1, material:'Steel A36', weight:0.6, cost:18.00 },
];
const INIT_WELDS: WeldJoint[] = [
  { id:'w1', type:'fillet', position:[0,0.5,0.75], length:120, strength:85, hazWidth:4.5, sequence:1 },
  { id:'w2', type:'butt', position:[1,0.5,0], length:200, strength:92, hazWidth:6.0, sequence:2 },
  { id:'w3', type:'lap', position:[-0.5,0.5,0.5], length:80, strength:78, hazWidth:3.8, sequence:3 },
  { id:'w4', type:'corner', position:[0.5,1,0.5], length:150, strength:88, hazWidth:5.2, sequence:4 },
  { id:'w5', type:'edge', position:[-1,0.5,-0.5], length:100, strength:82, hazWidth:4.0, sequence:5 },
];
const INIT_CON: Constraint[] = [
  { id:'c1', type:'coincident', partA:'Housing', partB:'Cover Plate', status:'satisfied' },
  { id:'c2', type:'concentric', partA:'Drive Shaft', partB:'Bearing A', status:'satisfied' },
  { id:'c3', type:'concentric', partA:'Drive Shaft', partB:'Bearing B', status:'satisfied' },
  { id:'c4', type:'parallel', partA:'Spur Gear A', partB:'Spur Gear B', status:'satisfied' },
  { id:'c5', type:'distance', partA:'Housing', partB:'Cover Plate', value:5, status:'satisfied' },
  { id:'c6', type:'angle', partA:'Drive Shaft', partB:'Spur Gear A', value:90, status:'satisfied' },
  { id:'c7', type:'coincident', partA:'Bearing A', partB:'Housing', status:'overconstrained' },
];
const INIT_ISSUES: Issue[] = [
  { id:'ISS-001', title:'Bearing clearance exceeds tolerance', status:'open', priority:'high', assignee:'J. Chen', createdAt:'2026-07-14' },
  { id:'ISS-002', title:'Gear mesh alignment review', status:'in-progress', priority:'medium', assignee:'A. Kumar', createdAt:'2026-07-13' },
  { id:'ISS-003', title:'Housing wall thickness', status:'resolved', priority:'low', assignee:'M. Tan', createdAt:'2026-07-12' },
  { id:'ISS-004', title:'Shaft keyway geometry update', status:'open', priority:'critical', assignee:'S. Lee', createdAt:'2026-07-14' },
  { id:'ISS-005', title:'Seal groove dimension verify', status:'in-progress', priority:'medium', assignee:'R. Wang', createdAt:'2026-07-13' },
];
const INIT_MARKUPS: Markup[] = [
  { id:'m1', type:'redline', text:'Reduce fillet radius', position:[1,1,0], color:'#ff4444', author:'J. Chen', timestamp:'2026-07-14 10:30' },
  { id:'m2', type:'comment', text:'Material change to titanium?', position:[-1,2,0], color:NO, author:'A. Kumar', timestamp:'2026-07-14 11:15' },
  { id:'m3', type:'dimension', text:'Gap too large - review', position:[0,0.5,1], color:NB, author:'M. Tan', timestamp:'2026-07-14 14:00' },
  { id:'m4', type:'note', text:'Add draft angle 2deg', position:[0,1.5,-1], color:NG, author:'S. Lee', timestamp:'2026-07-14 15:45' },
];
const FILE_TREE: CadFile[] = [
  { name:'Assembly_v3', type:'folder', children:[
    { name:'Main_Assembly', type:'file', extension:'.step', size:'4.2 MB', modified:'2026-07-14 16:30', version:12 },
    { name:'Housing_Prototype', type:'file', extension:'.iges', size:'1.8 MB', modified:'2026-07-13 09:15', version:8 },
    { name:'Drive_Shaft', type:'file', extension:'.step', size:'0.9 MB', modified:'2026-07-12 14:45', version:5 },
    { name:'Gear_Set', type:'file', extension:'.stl', size:'2.1 MB', modified:'2026-07-11 11:00', version:3 },
  ]},
  { name:'Sheet_Metal', type:'folder', children:[
    { name:'Cover_Plate', type:'file', extension:'.step', size:'0.6 MB', modified:'2026-07-14 12:00', version:4 },
    { name:'Bracket_Formed', type:'file', extension:'.iges', size:'0.8 MB', modified:'2026-07-13 15:30', version:6 },
  ]},
  { name:'Weldments', type:'folder', children:[
    { name:'Frame_Assembly', type:'file', extension:'.step', size:'3.5 MB', modified:'2026-07-14 08:00', version:7 },
  ]},
  { name:'Render_Props', type:'folder', children:[
    { name:'Studio_HDR', type:'file', extension:'.hdr', size:'12.4 MB', modified:'2026-07-10', version:1 },
    { name:'Material_Library', type:'file', extension:'.json', size:'0.3 MB', modified:'2026-07-14', version:5 },
  ]},
];
const WELD_STRENGTH_DATA = [
  { type: 'Fillet', strength: 85, cost: 12, speed: 15 },
  { type: 'Butt', strength: 95, cost: 18, speed: 8 },
  { type: 'Lap', strength: 78, cost: 10, speed: 18 },
  { type: 'Corner', strength: 88, cost: 14, speed: 12 },
  { type: 'Edge', strength: 82, cost: 11, speed: 16 },
];

/* ═══════════════════════════════ SHARED UI ═══════════════════════════════ */

const GP = ({ children, className = '', style = {} }: { children: React.ReactNode; className?: string; style?: React.CSSProperties }) => (
  <div className={`bg-dark-800/60 backdrop-blur-xl border border-white/[0.06] rounded-xl ${className}`} style={style}>{children}</div>
);
const CB = ({ children, onClick, active = false, color = 'green', size = 'sm', disabled = false, className = '' }: {
  children: React.ReactNode; onClick?: () => void; active?: boolean; color?: string; size?: string; disabled?: boolean; className?: string;
}) => {
  const cm: Record<string, string> = {
    green: active ? 'bg-[#00ff88]/20 border-[#00ff88]/50 text-[#00ff88]' : 'border-[#00ff88]/20 text-[#00ff88]/70 hover:bg-[#00ff88]/10',
    blue: active ? 'bg-[#00bbff]/20 border-[#00bbff]/50 text-[#00bbff]' : 'border-[#00bbff]/20 text-[#00bbff]/70 hover:bg-[#00bbff]/10',
    orange: active ? 'bg-[#ff8800]/20 border-[#ff8800]/50 text-[#ff8800]' : 'border-[#ff8800]/20 text-[#ff8800]/70 hover:bg-[#ff8800]/10',
    purple: active ? 'bg-[#a855f7]/20 border-[#a855f7]/50 text-[#a855f7]' : 'border-[#a855f7]/20 text-[#a855f7]/70 hover:bg-[#a855f7]/10',
    pink: active ? 'bg-[#ff006e]/20 border-[#ff006e]/50 text-[#ff006e]' : 'border-[#ff006e]/20 text-[#ff006e]/70 hover:bg-[#ff006e]/10',
  };
  const sm: Record<string, string> = { xs: 'px-1.5 py-0.5 text-[10px]', sm: 'px-2 py-1 text-xs', md: 'px-3 py-1.5 text-sm', lg: 'px-4 py-2 text-base' };
  return <button onClick={onClick} disabled={disabled} className={`border rounded-lg font-mono transition-all ${cm[color]||cm.green} ${sm[size]||sm.sm} ${disabled?'opacity-40 cursor-not-allowed':'cursor-pointer'} ${className}`}>{children}</button>;
};
const NS = ({ label, value, min, max, step = 1, onChange, color = NG, unit = '' }: {
  label: string; value: number; min: number; max: number; step?: number; onChange: (v: number) => void; color?: string; unit?: string;
}) => (
  <div className="space-y-1">
    <div className="flex justify-between text-[10px] font-mono"><span className="text-gray-400">{label}</span><span style={{ color }}>{value.toFixed(step < 1 ? 2 : 0)}{unit}</span></div>
    <input type="range" min={min} max={max} step={step} value={value} onChange={e => onChange(parseFloat(e.target.value))} className="w-full h-1.5 rounded-full appearance-none cursor-pointer"
      style={{ background: `linear-gradient(to right, ${color} ${((value-min)/(max-min))*100}%, #1a1a2e ${((value-min)/(max-min))*100}%)` }} />
  </div>
);
const SD = ({ status }: { status: string }) => {
  const c: Record<string, string> = { active: NG, satisfied: NG, resolved: NG, optimal: NG, 'in-progress': NO, open: NO, good: NO, medium: NO, violated: '#ff4444', error: '#ff4444', critical: '#ff4444', overconstrained: '#ff4444', 'low': NB, closed: '#666', high: NO };
  return <span className="inline-block w-2 h-2 rounded-full" style={{ backgroundColor: c[status] || '#666' }} />;
};
const SH = ({ icon: Icon, label, color = NG }: { icon: any; label: string; color?: string }) => (
  <div className="flex items-center gap-2 mb-3"><Icon className="w-4 h-4" style={{ color }} /><h3 className="text-xs font-semibold text-white uppercase tracking-wider">{label}</h3></div>
);

/* ═══════════════════════════════ 3D SCENE COMPONENTS ═══════════════════════════════ */

function Prim({ obj, selected, onSelect }: { obj: CadObject; selected: boolean; onSelect: () => void }) {
  const ref = useRef<THREE.Mesh>(null);
  const [hov, setHov] = useState(false);
  useFrame(() => { if (ref.current && selected) ref.current.rotation.y += 0.002; });
  if (!obj.visible) return null;
  const geo = () => {
    switch (obj.type) {
      case 'box': return <boxGeometry args={[1,1,1]} />;
      case 'sphere': return <sphereGeometry args={[0.5,32,32]} />;
      case 'cylinder': return <cylinderGeometry args={[0.5,0.5,1,32]} />;
      case 'cone': return <coneGeometry args={[0.5,1,32]} />;
      case 'torus': return <torusGeometry args={[0.5,0.2,16,48]} />;
      case 'dodecahedron': return <dodecahedronGeometry args={[0.5]} />;
      case 'icosahedron': return <icosahedronGeometry args={[0.5]} />;
      case 'octahedron': return <octahedronGeometry args={[0.5]} />;
      case 'tetrahedron': return <tetrahedronGeometry args={[0.5]} />;
    }
  };
  const mat = obj.wireframe ? <meshStandardMaterial wireframe color={obj.color} /> : <meshStandardMaterial color={obj.color} transparent opacity={hov ? 1 : 0.85} />;
  return (
    <group position={obj.position} rotation={obj.rotation} scale={obj.scale}>
      <mesh ref={ref as any} onClick={e => { e.stopPropagation(); onSelect(); }}
        onPointerEnter={() => setHov(true)} onPointerLeave={() => setHov(false)}>
        {geo()}{mat}
      </mesh>
      {selected && <Edges color={NG} threshold={15} lineWidth={2} />}
    </group>
  );
}

function ArchScene() {
  const g = useRef<THREE.Group>(null);
  useFrame(s => { if (g.current) g.current.rotation.y = Math.sin(s.clock.getElapsedTime()*0.3)*0.1 + Math.PI*0.25; });
  return (
    <group ref={g}>
      <mesh position={[0,0,0]} rotation={[-Math.PI/2,0,0]}><planeGeometry args={[8,6]} /><meshStandardMaterial color="#334455" /></mesh>
      {[[-3,0],[3,0],[-3,2.5],[3,2.5]].map(([x,z],i) => (
        <mesh key={i} position={[x,1.5,z]} rotation={[0,i%2===0?0:Math.PI/2,0]}>
          <boxGeometry args={[6,3,0.15]} /><meshStandardMaterial color="#556677" transparent opacity={0.8} />
        </mesh>
      ))}
      <mesh position={[0,3.1,0]}><boxGeometry args={[6.5,0.15,5]} /><meshStandardMaterial color="#8B4513" /></mesh>
      <mesh position={[0,3.8,0]}><coneGeometry args={[3.8,1.5,4]} /><meshStandardMaterial color="#cc3333" /></mesh>
      {[[-2,0.8,3.01],[2,0.8,3.01]].map(([x,y,z],i) => (
        <mesh key={i} position={[x,y,z]}><boxGeometry args={[1.2,1.2,0.05]} /><meshStandardMaterial color="#88ccff" transparent opacity={0.6} /></mesh>
      ))}
      <mesh position={[0,0.7,3.01]}><boxGeometry args={[0.9,1.8,0.08]} /><meshStandardMaterial color="#663311" /></mesh>
    </group>
  );
}

function MechScene({ exploded, hl }: { exploded: boolean; hl: string | null }) {
  const g = useRef<THREE.Group>(null);
  useFrame(() => { if (g.current) g.current.rotation.y += 0.003; });
  const off: Record<string, [number,number,number]> = exploded ? { housing:[0,-2,0], shaft:[2.5,0,0], bearingA:[1.5,0,0], bearingB:[-1.5,0,0], gearA:[0,2.5,0], gearB:[0,-2.5,0], bolts:[0,3.5,0], cover:[0,4.5,0] } : { housing:[0,0,0], shaft:[0,0,0], bearingA:[0,0,0], bearingB:[0,0,0], gearA:[0,0,0], gearB:[0,0,0], bolts:[0,0,0], cover:[0,0,0] };
  const parts = [
    { n:'housing', c:'#667788', g:'box' as const, s:[2,1.5,1.5] as [number,number,number] },
    { n:'shaft', c:NB, g:'cylinder' as const, s:[0.2,2.5,0.2] as [number,number,number] },
    { n:'bearingA', c:NO, g:'cylinder' as const, s:[0.4,0.3,0.4] as [number,number,number] },
    { n:'bearingB', c:NO, g:'cylinder' as const, s:[0.4,0.3,0.4] as [number,number,number] },
    { n:'gearA', c:NG, g:'cylinder' as const, s:[0.6,0.15,0.6] as [number,number,number] },
    { n:'gearB', c:NP, g:'cylinder' as const, s:[0.5,0.15,0.5] as [number,number,number] },
    { n:'bolts', c:'#aaaacc', g:'cylinder' as const, s:[0.08,0.3,0.08] as [number,number,number] },
    { n:'cover', c:'#556666', g:'box' as const, s:[2.1,0.1,1.6] as [number,number,number] },
  ];
  return (
    <group ref={g}>
      {parts.map(p => {
        const o = off[p.n]||[0,0,0];
        const isH = hl === p.n;
        return (
          <group key={p.n} position={o}>
            <mesh scale={p.s}>
              {p.g==='box' ? <boxGeometry args={[1,1,1]} /> : <cylinderGeometry args={[0.5,0.5,1,24]} />}
              <meshStandardMaterial color={isH?'#ffffff':p.c} emissive={isH?p.c:'#000'} emissiveIntensity={isH?0.5:0} />
            </mesh>
            {isH && <Edges color={NG} threshold={15} lineWidth={2} />}
          </group>
        );
      })}
    </group>
  );
}

function MatPreview({ roughness, metalness, color, preset }: { roughness: number; metalness: number; color: string; preset: string }) {
  const ref = useRef<THREE.Mesh>(null);
  useFrame(s => { if (ref.current) { ref.current.rotation.y = s.clock.getElapsedTime()*0.3; ref.current.rotation.x = Math.sin(s.clock.getElapsedTime()*0.2)*0.1; } });
  return (
    <>
      <Environment preset={preset as any} />
      <mesh ref={ref}><sphereGeometry args={[1.2,64,64]} /><meshStandardMaterial color={color} roughness={roughness} metalness={metalness} envMapIntensity={1.2} /></mesh>
      <mesh position={[0,-1.5,0]} rotation={[-Math.PI/2,0,0]}><planeGeometry args={[10,10]} /><meshStandardMaterial color="#111118" /></mesh>
    </>
  );
}

function MeasScene({ points }: { points: [number,number,number][] }) {
  return (
    <>
      <mesh><boxGeometry args={[3,1.5,2]} /><meshStandardMaterial color="#334455" transparent opacity={0.6} /><Edges color={NB} threshold={15} /></mesh>
      <mesh position={[1.5,1.5,0]}><sphereGeometry args={[0.6,32,32]} /><meshStandardMaterial color={NP} transparent opacity={0.7} /><Edges color={NP} threshold={15} /></mesh>
      <mesh position={[-1,0.5,1]} rotation={[0,Math.PI/4,0]}><cylinderGeometry args={[0.3,0.3,2,24]} /><meshStandardMaterial color={NO} transparent opacity={0.7} /><Edges color={NO} threshold={15} /></mesh>
      {points.length >= 2 && <line><bufferGeometry><bufferAttribute attach="attributes-position" array={new Float32Array(points.reduce((a,p)=>[...a,...p],[] as number[]))} count={points.length} itemSize={3} /></bufferGeometry><lineBasicMaterial color={NG} linewidth={3} /></line>}
      {points.map((p,i) => <mesh key={i} position={p}><sphereGeometry args={[0.08,16,16]} /><meshBasicMaterial color={NG} /></mesh>)}
    </>
  );
}

function SurfScene({ at }: { at: string }) {
  const ref = useRef<THREE.Mesh>(null);
  useFrame(s => { if (ref.current) ref.current.rotation.y = s.clock.getElapsedTime()*0.15; });
  const geo = useMemo(() => {
    const g = new THREE.PlaneGeometry(4,4,40,40);
    const pos = g.attributes.position;
    const cols = new Float32Array(pos.count * 3);
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), y = pos.getY(i);
      const z = Math.sin(x*1.5)*Math.cos(y*1.5)*0.3;
      pos.setZ(i, z);
      let r=0, gr=0, b=0;
      if (at === 'curvature') { const v = (Math.sin(x*2)*Math.cos(y*2)+1)/2; r=v; gr=1-v; b=0.3; }
      else if (at === 'zebra') { const s = Math.sin((x+y)*8)>0?1:0; r=s; gr=s; b=s; }
      else { const v = (z+0.3)/0.6; r=v; gr=0.2; b=1-v; }
      cols[i*3]=r; cols[i*3+1]=gr; cols[i*3+2]=b;
    }
    g.setAttribute('color', new THREE.BufferAttribute(cols,3));
    g.computeVertexNormals();
    return g;
  }, [at]);
  return <mesh ref={ref} geometry={geo}><meshStandardMaterial vertexColors side={THREE.DoubleSide} roughness={0.5} metalness={0.2} /></mesh>;
}

function WeldScene({ joints, haz }: { joints: WeldJoint[]; haz: boolean }) {
  return (
    <>
      <mesh><boxGeometry args={[3,1,2]} /><meshStandardMaterial color="#445566" /><Edges color="#667788" threshold={15} /></mesh>
      {joints.map(j => (
        <group key={j.id} position={j.position}>
          <mesh><boxGeometry args={[j.type==='butt'?0.05:0.15,0.1,j.length/100]} /><meshStandardMaterial color={NO} emissive={NO} emissiveIntensity={0.3} /></mesh>
          {haz && <mesh><boxGeometry args={[j.type==='butt'?0.3:0.4,0.15,j.length/100+0.1]} /><meshStandardMaterial color="#ff4444" transparent opacity={0.2} /></mesh>}
        </group>
      ))}
    </>
  );
}

function SheetMetalScene({ flat }: { flat: boolean }) {
  return (
    <group rotation={flat ? [-Math.PI/2,0,0] : [0,0,0]}>
      <mesh position={[0,flat?0:0.5,0]}><boxGeometry args={[3,flat?0.02:2,2]} /><meshStandardMaterial color="#667788" />{!flat && <Edges color={NB} threshold={15} />}</mesh>
      {!flat && [0.5,1,1.5].map((y,i) => <mesh key={i} position={[1.5,y,0]}><boxGeometry args={[0.02,0.6,2]} /><meshStandardMaterial color={NO} emissive={NO} emissiveIntensity={0.2} transparent opacity={0.5} /></mesh>)}
      {flat && [[0,0.5],[0,-0.5],[0.8,0],[-0.8,0]].map(([x,z],i) => <mesh key={i} position={[x,0.01,z]}><ringGeometry args={[0.08,0.12,16]} /><meshBasicMaterial color={NG} side={THREE.DoubleSide} /></mesh>)}
    </group>
  );
}

function ParamScene({ params }: { params: Parameter[] }) {
  const ref = useRef<THREE.Group>(null);
  useFrame(s => { if (ref.current) ref.current.rotation.y = s.clock.getElapsedTime()*0.2; });
  const L = (params.find(p=>p.name==='length')?.value||200)/100;
  const W = (params.find(p=>p.name==='width')?.value||150)/100;
  const H = (params.find(p=>p.name==='height')?.value||100)/100;
  const R = (params.find(p=>p.name==='radius')?.value||25)/25;
  return (
    <group ref={ref}>
      <mesh><boxGeometry args={[L,H,W]} /><meshStandardMaterial color={NB} transparent opacity={0.7} /><Edges color={NB} threshold={15} /></mesh>
      <mesh position={[L/2+0.3,0,0]}><cylinderGeometry args={[R*0.3,R*0.3,H,24]} /><meshStandardMaterial color={NG} transparent opacity={0.8} /></mesh>
    </group>
  );
}

function AnimScene({ tracks, time }: { tracks: AnimationTrack[]; time: number }) {
  return (
    <group>
      {tracks.map(tr => {
        const kfs = tr.keyframes;
        if (!kfs.length) return null;
        let pos: [number,number,number] = kfs[0].position, rot: [number,number,number] = kfs[0].rotation;
        for (let i = 0; i < kfs.length-1; i++) {
          if (time >= kfs[i].time && time <= kfs[i+1].time) {
            const t = (time - kfs[i].time) / (kfs[i+1].time - kfs[i].time);
            pos = kfs[i].position.map((v,j) => v+(kfs[i+1].position[j]-v)*t) as [number,number,number];
            rot = kfs[i].rotation.map((v,j) => v+(kfs[i+1].rotation[j]-v)*t) as [number,number,number];
            break;
          }
        }
        if (time > kfs[kfs.length-1].time) pos = kfs[kfs.length-1].position;
        return <mesh key={tr.objectId} position={pos} rotation={rot}><boxGeometry args={[0.8,0.8,0.8]} /><meshStandardMaterial color={tr.color} /><Edges color={tr.color} threshold={15} /></mesh>;
      })}
    </group>
  );
}

function ConScene({ constraints }: { constraints: Constraint[] }) {
  return (
    <>
      <mesh position={[-1,0.5,0]}><boxGeometry args={[1.5,1,1]} /><meshStandardMaterial color="#556677" /><Edges color={NB} threshold={15} /></mesh>
      <mesh position={[1,0.5,0]}><cylinderGeometry args={[0.4,0.4,1,24]} /><meshStandardMaterial color="#776655" /><Edges color={NO} threshold={15} /></mesh>
      <mesh position={[1,1.5,0]}><boxGeometry args={[1.5,0.2,1.5]} /><meshStandardMaterial color="#667766" /><Edges color={NG} threshold={15} /></mesh>
      {constraints.filter(c=>c.type==='concentric').map((c,i) => (
        <mesh key={i} position={[1,0.5,0]}><torusGeometry args={[0.5,0.02,16,48]} /><meshBasicMaterial color={c.status==='overconstrained'?'#ff4444':NG} /></mesh>
      ))}
    </>
  );
}

/* ═══════════════════ TAB 1: SCENE 3D EDITOR ═══════════════════ */

function Tab1() {
  const [objs, setObjs] = useState<CadObject[]>(DEF_OBJ);
  const [selId, setSelId] = useState<string | null>('o1');
  const [tMode, setTMode] = useState<'translate'|'rotate'|'scale'>('translate');
  const [camP, setCamP] = useState(0);
  const [rMode, setRMode] = useState<'solid'|'wireframe'|'textured'>('solid');
  const [gSnap, setGSnap] = useState(true);
  const [axisC, setAxisC] = useState<'none'|'x'|'y'|'z'>('none');
  const [showGrid, setShowGrid] = useState(true);
  const [showAxes, setShowAxes] = useState(true);
  const sel = objs.find(o=>o.id===selId)||null;

  const addP = (type: CadObject['type']) => {
    const id=`o${Date.now()}`;
    setObjs([...objs, { id, name:`${type}_${objs.length+1}`, type, position:[Math.random()*4-2,0.5+Math.random()*2,Math.random()*4-2], rotation:[0,0,0], scale:[1,1,1], color:COLORS[objs.length%COLORS.length], wireframe:rMode==='wireframe', visible:true, material:'Steel', locked:false }]);
    setSelId(id);
  };
  const delObj = (id:string) => { setObjs(objs.filter(o=>o.id!==id)); if(selId===id) setSelId(null); };
  const dupObj = (id:string) => { const o=objs.find(x=>x.id===id); if(!o)return; const d={...o,id:`o${Date.now()}`,name:`${o.name}_copy`,position:o.position.map(p=>p+0.5) as [number,number,number]}; setObjs([...objs,d]); setSelId(d.id); };
  const updObj = (id:string, patch: Partial<CadObject>) => setObjs(objs.map(o=>o.id===id?{...o,...patch}:o));

  return (
    <div className="flex gap-3 h-full">
      <GP className="w-56 flex-shrink-0 p-4 space-y-4 overflow-y-auto">
        <SH icon={Plus} label="Add Primitive" color={NG} />
        <div className="grid grid-cols-3 gap-1.5">
          {PRIMITIVES.map(p=>(
            <button key={p.type} onClick={()=>addP(p.type)} className="flex flex-col items-center gap-1 p-2 rounded-lg border border-white/[0.06] hover:border-[#00ff88]/30 hover:bg-[#00ff88]/5 transition-all text-[10px] text-gray-400 hover:text-[#00ff88]">
              <span className="text-lg">{p.icon}</span><span>{p.label}</span>
            </button>
          ))}
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Camera} label="Camera Presets" color={NB} />
          <div className="space-y-1">
            {CAM_PRESETS.map((cp,i)=>(
              <button key={cp.name} onClick={()=>setCamP(i)} className={`w-full text-left px-2 py-1.5 rounded text-[11px] font-mono transition-all ${camP===i?'bg-[#00bbff]/15 text-[#00bbff] border border-[#00bbff]/30':'text-gray-400 hover:bg-white/[0.03]'}`}>{cp.name}</button>
            ))}
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Eye} label="Render Mode" color={NO} />
          <div className="flex gap-1">
            {(['solid','wireframe','textured'] as const).map(m=>(
              <CB key={m} active={rMode===m} color="orange" onClick={()=>{setRMode(m);setObjs(objs.map(o=>({...o,wireframe:m==='wireframe'})));}}>{m}</CB>
            ))}
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Move} label="Transform" color={NP} />
          <div className="flex gap-1">
            {(['translate','rotate','scale'] as const).map(m=>(<CB key={m} active={tMode===m} color="purple" onClick={()=>setTMode(m)}>{m}</CB>))}
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Target} label="Axis Constraint" color={NPK} />
          <div className="flex gap-1">
            {(['none','x','y','z'] as const).map(a=>(<CB key={a} active={axisC===a} color="pink" onClick={()=>setAxisC(a)}>{a.toUpperCase()}</CB>))}
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3 space-y-2">
          {[{l:'Grid',v:showGrid,s:setShowGrid,c:NG},{l:'Axes Helper',v:showAxes,s:setShowAxes,c:NB},{l:'Grid Snap',v:gSnap,s:setGSnap,c:NO}].map(({l,v,s,c})=>(
            <div key={l} className="flex items-center justify-between">
              <span className="text-[11px] text-gray-400">{l}</span>
              <button onClick={()=>s(!v)} className={`w-8 h-4 rounded-full transition-all`} style={{backgroundColor:v?c:'#333'}}>
                <div className={`w-3 h-3 rounded-full bg-white transition-transform ${v?'translate-x-4':'translate-x-0.5'}`} />
              </button>
            </div>
          ))}
        </div>
      </GP>
      <div className="flex-1 rounded-xl overflow-hidden border border-white/[0.06] relative">
        <Canvas camera={{ position:CAM_PRESETS[camP].position, fov:50 }} style={{background:'#0a0a0f'}}>
          <ambientLight intensity={0.4} /><directionalLight position={[5,8,5]} intensity={1} /><pointLight position={[-3,5,-3]} intensity={0.5} color={NB} />
          {showGrid && <DreiGrid infiniteGrid fadeDistance={20} fadeStrength={1} cellSize={0.5} sectionSize={2} sectionColor={NG} cellColor="#1a2a1a" />}
          {showAxes && <axesHelper args={[3]} />}
          {objs.map(o=><Prim key={o.id} obj={o} selected={o.id===selId} onSelect={()=>setSelId(o.id)} />)}
          <OrbitControls makeDefault enableDamping dampingFactor={0.1} /><Environment preset="studio" />
        </Canvas>
        <div className="absolute top-3 left-3 glass-panel px-2 py-1 text-[10px] font-mono text-gray-400">
          Objects: {objs.length} | Selected: {sel?.name||'None'} | Mode: {tMode}
        </div>
        <div className="absolute bottom-3 left-3 glass-panel px-2 py-1 text-[10px] font-mono text-gray-500">
          Camera: {CAM_PRESETS[camP].name} | Snap: {gSnap?'ON':'OFF'} | Axis: {axisC.toUpperCase()}
        </div>
      </div>
      <GP className="w-60 flex-shrink-0 p-4 space-y-4 overflow-y-auto">
        <SH icon={Layers} label="Scene Hierarchy" color={NB} />
        <div className="space-y-1">
          {objs.map(o=>(
            <div key={o.id} onClick={()=>setSelId(o.id)} className={`flex items-center gap-2 px-2 py-1.5 rounded-lg cursor-pointer text-[11px] font-mono transition-all ${selId===o.id?'bg-[#00bbff]/15 text-[#00bbff] border border-[#00bbff]/30':'text-gray-400 hover:bg-white/[0.03]'}`}>
              <SD status={o.visible?'active':'closed'} /><span className="flex-1 truncate">{o.name}</span><span className="text-[9px] text-gray-600">{o.type}</span>
            </div>
          ))}
        </div>
        {sel && (
          <div className="border-t border-white/[0.06] pt-3">
            <SH icon={Settings} label="Properties" color={NO} />
            <div className="space-y-3">
              <div><label className="text-[10px] text-gray-500 block mb-1">Name</label>
                <input value={sel.name} onChange={e=>updObj(sel.id,{name:e.target.value})} className="w-full bg-dark-700 border border-dark-500 rounded px-2 py-1 text-[11px] text-white font-mono focus:border-[#00bbff]/50 focus:outline-none" /></div>
              <div><label className="text-[10px] text-gray-500 block mb-1">Color</label>
                <input type="color" value={sel.color} onChange={e=>updObj(sel.id,{color:e.target.value})} className="w-full h-7 rounded cursor-pointer bg-dark-700 border border-dark-500" /></div>
              <div><label className="text-[10px] text-gray-500 block mb-1">Material</label>
                <select value={sel.material} onChange={e=>updObj(sel.id,{material:e.target.value})} className="w-full bg-dark-700 border border-dark-500 rounded px-2 py-1 text-[11px] text-white font-mono">
                  {MAT_PRESETS.map(m=><option key={m.name} value={m.name}>{m.name}</option>)}
                </select></div>
              <div className="grid grid-cols-3 gap-1">
                {(['x','y','z'] as const).map((ax,i)=>(
                  <div key={ax}><label className="text-[10px] text-gray-500 block mb-1">Pos {ax.toUpperCase()}</label>
                    <input type="number" step={0.1} value={sel.position[i]} onChange={e=>{const p=[...sel.position] as number[];p[i]=parseFloat(e.target.value)||0;updObj(sel.id,{position:p as [number,number,number]});}} className="w-full bg-dark-700 border border-dark-500 rounded px-1 py-1 text-[10px] text-white font-mono focus:border-[#00ff88]/50 focus:outline-none" /></div>
                ))}
              </div>
              <div className="grid grid-cols-3 gap-1">
                {(['x','y','z'] as const).map((ax,i)=>(
                  <div key={ax}><label className="text-[10px] text-gray-500 block mb-1">Scl {ax.toUpperCase()}</label>
                    <input type="number" step={0.1} value={sel.scale[i]} onChange={e=>{const s=[...sel.scale] as number[];s[i]=parseFloat(e.target.value)||0.1;updObj(sel.id,{scale:s as [number,number,number]});}} className="w-full bg-dark-700 border border-dark-500 rounded px-1 py-1 text-[10px] text-white font-mono focus:border-[#00ff88]/50 focus:outline-none" /></div>
                ))}
              </div>
              <div className="flex gap-1">
                <CB color="blue" size="xs" onClick={()=>dupObj(sel.id)}>Dup</CB>
                <CB color="orange" size="xs" onClick={()=>updObj(sel.id,{visible:!sel.visible})}>{sel.visible?'Hide':'Show'}</CB>
                <CB color="purple" size="xs" onClick={()=>updObj(sel.id,{locked:!sel.locked})}>{sel.locked?<Lock className="w-3 h-3"/>:<Unlock className="w-3 h-3"/>}</CB>
                <CB size="xs" color="orange" onClick={()=>delObj(sel.id)}><Trash2 className="w-3 h-3"/></CB>
              </div>
            </div>
          </div>
        )}
      </GP>
    </div>
  );
}

/* ═══════════════════ TAB 2: ARCHITECTURAL MODEL ═══════════════════ */

function Tab2() {
  const [wlk, setWlk] = useState(false);
  const [room, setRoom] = useState('Living Room');
  const [vm, setVm] = useState<'3d'|'floorplan'|'elevation'>('3d');
  const [mat, setMat] = useState('Concrete');
  const [dims, setDims] = useState(true);
  const [labels, setLabels] = useState(true);
  const rooms = [
    { name:'Living Room', area:28.5, level:'Ground', material:'Hardwood', color:NB },
    { name:'Kitchen', area:14.2, level:'Ground', material:'Tile', color:NG },
    { name:'Master Bedroom', area:18.8, level:'First', material:'Carpet', color:NP },
    { name:'Bathroom', area:6.4, level:'Ground', material:'Porcelain', color:NO },
    { name:'Office', area:12.1, level:'First', material:'Laminate', color:NPK },
  ];
  const elevations = [{ name:'Front',h:6.2,w:4,d:1 },{ name:'Right',h:6.2,w:3,d:0 },{ name:'Rear',h:5.8,w:3,d:1 },{ name:'Left',h:6.0,w:2,d:0 }];

  return (
    <div className="flex gap-3 h-full">
      <GP className="w-56 flex-shrink-0 p-4 space-y-4 overflow-y-auto">
        <SH icon={Layers} label="View Mode" color={NB} />
        <div className="flex gap-1">{(['3d','floorplan','elevation'] as const).map(m=><CB key={m} active={vm===m} color="blue" onClick={()=>setVm(m)}>{m}</CB>)}</div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Play} label="Walkthrough" color={NG} />
          <CB active={wlk} color="green" onClick={()=>setWlk(!wlk)} className="w-full">{wlk?<><Pause className="w-3 h-3 inline mr-1"/>Stop</>:<><Play className="w-3 h-3 inline mr-1"/>Start</>}</CB>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Palette} label="Material" color={NO} />
          <select value={mat} onChange={e=>setMat(e.target.value)} className="w-full bg-dark-700 border border-dark-500 rounded px-2 py-1.5 text-[11px] text-white font-mono">
            {['Concrete','Brick','Wood','Glass','Steel','Stucco'].map(m=><option key={m} value={m}>{m}</option>)}
          </select>
        </div>
        <div className="border-t border-white/[0.06] pt-3 space-y-2">
          {[{l:'Dimensions',v:dims,s:setDims},{l:'Room Labels',v:labels,s:setLabels}].map(({l,v,s})=>(
            <div key={l} className="flex items-center justify-between"><span className="text-[11px] text-gray-400">{l}</span>
              <button onClick={()=>s(!v)} className={`w-8 h-4 rounded-full transition-all`} style={{backgroundColor:v?NG:'#333'}}><div className={`w-3 h-3 rounded-full bg-white transition-transform ${v?'translate-x-4':'translate-x-0.5'}`}/></button></div>
          ))}
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Ruler} label="Dimensions" color={NG} />
          {[{l:'Total Width',v:'12.4 m'},{l:'Total Depth',v:'8.6 m'},{l:'Floor Height',v:'3.0 m'},{l:'Roof Peak',v:'6.2 m'}].map((d,i)=>(
            <div key={i} className="flex justify-between text-[10px] font-mono py-1 border-b border-white/[0.04]"><span className="text-gray-400">{d.l}</span><span className="text-[#00ff88]">{d.v}</span></div>
          ))}
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Sun} label="Elevations" color={NP} />
          {elevations.map((e,i)=>(
            <div key={i} className="flex justify-between items-center text-[10px] font-mono py-1 border-b border-white/[0.04]">
              <span className="text-gray-400">{e.name}</span><span className="text-[#a855f7]">{e.h}m</span><span className="text-gray-500">W:{e.w} D:{e.d}</span>
            </div>
          ))}
        </div>
      </GP>
      <div className="flex-1 rounded-xl overflow-hidden border border-white/[0.06] relative">
        {vm==='3d' ? (
          <Canvas camera={{position:[8,6,8],fov:50}} style={{background:'#0a0a0f'}}>
            <ambientLight intensity={0.5}/><directionalLight position={[10,15,10]} intensity={1}/><pointLight position={[-5,8,5]} intensity={0.4} color={NO}/>
            <ArchScene/><DreiGrid infiniteGrid fadeDistance={20} fadeStrength={1} cellSize={0.5} sectionSize={2} sectionColor={NG} cellColor="#1a2a1a"/><OrbitControls makeDefault/>
          </Canvas>
        ) : vm==='floorplan' ? (
          <div className="w-full h-full bg-dark-900 p-8 flex items-center justify-center">
            <svg width="500" height="400" viewBox="0 0 500 400">
              <rect x="20" y="20" width="460" height="360" fill="none" stroke="#333" strokeWidth="2"/>
              <line x1="250" y1="20" x2="250" y2="380" stroke="#333" strokeDasharray="4"/>
              <line x1="20" y1="200" x2="250" y2="200" stroke="#333" strokeDasharray="4"/>
              <line x1="250" y1="200" x2="480" y2="200" stroke="#333" strokeDasharray="4"/>
              <rect x="30" y="30" width="210" height="160" fill={NB+'20'} stroke={NB}/>
              <rect x="30" y="210" width="210" height="160" fill={NG+'20'} stroke={NG}/>
              <rect x="260" y="30" width="210" height="160" fill={NP+'20'} stroke={NP}/>
              <rect x="260" y="200" width="210" height="90" fill={NO+'20'} stroke={NO}/>
              <rect x="260" y="300" width="100" height="70" fill={NPK+'20'} stroke={NPK}/>
              <rect x="370" y="300" width="100" height="70" fill="#fbbf2420" stroke="#fbbf24"/>
              {labels&&<><text x="135" y="115" textAnchor="middle" fill={NB} fontSize="11" fontFamily="monospace">Living Room</text><text x="135" y="295" textAnchor="middle" fill={NG} fontSize="11" fontFamily="monospace">Kitchen</text><text x="365" y="115" textAnchor="middle" fill={NP} fontSize="11" fontFamily="monospace">Master Bed</text><text x="365" y="250" textAnchor="middle" fill={NO} fontSize="11" fontFamily="monospace">Bathroom</text><text x="310" y="340" textAnchor="middle" fill={NPK} fontSize="10" fontFamily="monospace">Office</text><text x="420" y="340" textAnchor="middle" fill="#fbbf24" fontSize="10" fontFamily="monospace">Storage</text></>}
              {dims&&<><line x1="30" y1="10" x2="470" y2="10" stroke={NG} strokeWidth="0.5"/><text x="250" y="8" textAnchor="middle" fill={NG} fontSize="9" fontFamily="monospace">12.4 m</text></>}
            </svg>
          </div>
        ) : (
          <div className="w-full h-full bg-dark-900 p-6"><div className="grid grid-cols-2 gap-4 h-full">
            {elevations.map((el,i)=>(
              <GP key={i} className="p-4">
                <h4 className="text-xs font-mono text-white mb-3">{el.name} Elevation</h4>
                <div className="relative h-32 border border-white/[0.1] rounded flex items-end justify-center pb-2">
                  <div className="absolute bottom-0 left-1/2 -translate-x-1/2 bg-dark-600 border border-white/[0.1]" style={{width:'80%',height:'100%'}}>
                    {Array.from({length:el.w}).map((_,wi)=>(<div key={wi} className="absolute bg-[#00bbff]/20 border border-[#00bbff]/30 rounded" style={{width:28,height:35,top:25+wi*55,left:15+wi*70}}/>))}
                    {el.d>0&&<div className="absolute bottom-0 left-1/2 -translate-x-1/2 bg-amber-900/40 border border-amber-700/30 rounded-t" style={{width:30,height:45}}/>}
                  </div>
                  <span className="text-[9px] font-mono text-[#00ff88] relative z-10">{el.h}m</span>
                </div>
                <div className="flex gap-4 mt-2 text-[9px] font-mono text-gray-500"><span>Windows: {el.w}</span><span>Doors: {el.d}</span></div>
              </GP>
            ))}
          </div></div>
        )}
        <div className="absolute top-3 left-3 glass-panel px-3 py-1.5 text-[10px] font-mono text-gray-400">View: {vm.toUpperCase()} | Material: {mat}</div>
      </div>
      <GP className="w-52 flex-shrink-0 p-4 space-y-3 overflow-y-auto">
        <SH icon={Home} label="Rooms" color={NB} />
        {rooms.map((r,i)=>(
          <div key={i} onClick={()=>setRoom(r.name)} className={`p-2 rounded-lg cursor-pointer transition-all border ${room===r.name?'border-[#00bbff]/40 bg-[#00bbff]/10':'border-white/[0.04]'}`}>
            <div className="flex items-center gap-2 mb-1"><SD status="active"/><span className="text-[11px] font-mono text-white">{r.name}</span></div>
            <div className="flex justify-between text-[9px] font-mono text-gray-500"><span>{r.area} m²</span><span>{r.level}</span><span style={{color:r.color}}>{r.material}</span></div>
          </div>
        ))}
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={BarChart3} label="Stats" color={NG} />
          {[{l:'Total Area',v:'80.0 m²',c:NG},{l:'Floor Count',v:'2',c:NB},{l:'Wall Thickness',v:'0.2 m',c:NO},{l:'Roof Pitch',v:'35°',c:NP}].map((s,i)=>(
            <div key={i} className="flex justify-between text-[10px] font-mono"><span className="text-gray-500">{s.l}</span><span style={{color:s.c}}>{s.v}</span></div>
          ))}
        </div>
      </GP>
    </div>
  );
}

/* ═══════════════════ TAB 3: MECHANICAL ASSEMBLY ═══════════════════ */

function Tab3() {
  const [exploded, setExploded] = useState(false);
  const [hlPart, setHlPart] = useState<string|null>(null);
  const [asmStep, setAsmStep] = useState(0);
  const [asmPlay, setAsmPlay] = useState(false);
  const [showClash, setShowClash] = useState(false);
  const steps = ['Housing','Bearing A','Bearing B','Drive Shaft','Gear A','Gear B','Cover Plate','Bolts'];

  useEffect(()=>{
    if(!asmPlay) return;
    const iv = setInterval(()=>{ setAsmStep(p=>{ if(p>=steps.length-1){setAsmPlay(false);return 0;} return p+1; }); },1500);
    return ()=>clearInterval(iv);
  },[asmPlay]);

  const stepMap: Record<string,string> = { housing:'housing', shaft:'shaft', bearinga:'bearingA', bearingb:'bearingB', geara:'gearA', gearb:'gearB', cover:'cover', bolts:'bolts' };

  return (
    <div className="flex gap-3 h-full">
      <GP className="w-56 flex-shrink-0 p-4 space-y-4 overflow-y-auto">
        <SH icon={Play} label="Assembly" color={NG} />
        <CB active={exploded} color="green" onClick={()=>setExploded(!exploded)} className="w-full">{exploded?'Collapse':'Exploded View'}</CB>
        <CB active={asmPlay} color="blue" onClick={()=>{setAsmPlay(!asmPlay);if(!asmPlay)setAsmStep(0);}} className="w-full">{asmPlay?<><Pause className="w-3 h-3 inline mr-1"/>Pause</>:<><Play className="w-3 h-3 inline mr-1"/>Play Assembly</>}</CB>
        <div className="flex gap-1">
          <CB color="purple" size="xs" onClick={()=>setAsmStep(Math.max(0,asmStep-1))}>Prev</CB>
          <CB color="purple" size="xs" onClick={()=>setAsmStep(Math.min(steps.length-1,asmStep+1))}>Next</CB>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={AlertTriangle} label="Interference" color={NO} />
          <div className="flex items-center justify-between"><span className="text-[11px] text-gray-400">Clash Detection</span>
            <button onClick={()=>setShowClash(!showClash)} className={`w-8 h-4 rounded-full transition-all`} style={{backgroundColor:showClash?NO:'#333'}}><div className={`w-3 h-3 rounded-full bg-white transition-transform ${showClash?'translate-x-4':'translate-x-0.5'}`}/></button>
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Clock} label="Sequence" color={NP} />
          <div className="space-y-1">
            {steps.map((s,i)=>(
              <div key={i} className={`flex items-center gap-2 px-2 py-1 rounded text-[10px] font-mono transition-all ${i<=asmStep?'text-[#00ff88]':'text-gray-600'}`}>
                <span className={`w-4 h-4 rounded-full flex items-center justify-center text-[8px] ${i<asmStep?'bg-[#00ff88]/20 text-[#00ff88]':i===asmStep?'bg-[#00bbff]/30 text-[#00bbff] animate-pulse':'bg-dark-600 text-gray-600'}`}>{i<asmStep?'✓':i+1}</span>
                <span className="flex-1">{s}</span>
              </div>
            ))}
          </div>
        </div>
      </GP>
      <div className="flex-1 rounded-xl overflow-hidden border border-white/[0.06] relative">
        <Canvas camera={{position:[5,4,5],fov:50}} style={{background:'#0a0a0f'}}>
          <ambientLight intensity={0.4}/><directionalLight position={[5,8,5]} intensity={1}/><pointLight position={[-3,5,-3]} intensity={0.4} color={NB}/>
          <MechScene exploded={exploded} hl={hlPart}/><DreiGrid infiniteGrid fadeDistance={20} fadeStrength={1} cellSize={0.5} sectionSize={2} sectionColor={NG} cellColor="#1a2a1a"/><OrbitControls makeDefault/><Environment preset="studio"/>
        </Canvas>
        {showClash&&<div className="absolute top-3 right-3 glass-panel p-3 space-y-1"><div className="text-[10px] font-mono text-[#ff8800] flex items-center gap-1"><AlertTriangle className="w-3 h-3"/>Interference Detected</div><div className="text-[9px] font-mono text-gray-400">Shaft ↔ Bearing A: 0.02mm overlap</div><div className="text-[9px] font-mono text-gray-400">Gear A ↔ Cover: 0.01mm clash</div></div>}
        <div className="absolute bottom-3 left-3 glass-panel px-3 py-1.5 text-[10px] font-mono text-gray-400">Step: {asmStep+1}/{steps.length} | Parts: 8 | Exploded: {exploded?'Yes':'No'}</div>
      </div>
      <GP className="w-52 flex-shrink-0 p-4 space-y-3 overflow-y-auto">
        <SH icon={Box} label="Parts List" color={NB} />
        {['Housing','Drive Shaft','Bearing A','Bearing B','Spur Gear A','Spur Gear B','Cover Plate','Mounting Bolts'].map((p,i)=>(
          <div key={i} onMouseEnter={()=>setHlPart(stepMap[p.toLowerCase().replace('spur ','').replace(' mounting','')]||null)} onMouseLeave={()=>setHlPart(null)}
            className="flex items-center gap-2 px-2 py-1.5 rounded-lg text-[10px] font-mono hover:bg-white/[0.03] cursor-pointer transition-all border border-transparent hover:border-white/[0.08]">
            <div className="w-2 h-2 rounded" style={{backgroundColor:COLORS[i%COLORS.length]}}/><span className="text-gray-300">{p}</span>
          </div>
        ))}
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Table} label="BOM" color={NO} />
          <div className="space-y-1">
            {INIT_BOM.map((b,i)=>(
              <div key={i} className="text-[9px] font-mono border-b border-white/[0.04] pb-1">
                <div className="flex justify-between"><span className="text-gray-300">{b.part}</span><span className="text-[#ff8800]">×{b.quantity}</span></div>
                <div className="flex justify-between text-gray-600"><span>{b.material}</span><span>${b.cost.toFixed(2)}</span></div>
              </div>
            ))}
            <div className="flex justify-between text-[10px] font-mono pt-1 text-white"><span>Total</span><span className="text-[#00ff88]">${INIT_BOM.reduce((s,b)=>s+b.cost*b.quantity,0).toFixed(2)}</span></div>
          </div>
        </div>
      </GP>
    </div>
  );
}

/* ═══════════════════ TAB 4: RENDERING STUDIO ═══════════════════ */

function Tab4() {
  const [rough, setRough] = useState(0.4);
  const [metal, setMetal] = useState(0.8);
  const [mColor, setMColor] = useState('#8899aa');
  const [envP, setEnvP] = useState('studio');
  const [quality, setQuality] = useState<'low'|'medium'|'high'|'ultra'>('high');
  const [bloom, setBloom] = useState(true);
  const [ssao, setSsao] = useState(false);
  const [toneMap, setToneMap] = useState('ACES');
  const [exposure, setExposure] = useState(1.0);
  const [captured, setCaptured] = useState(false);

  return (
    <div className="flex gap-3 h-full">
      <GP className="w-60 flex-shrink-0 p-4 space-y-4 overflow-y-auto">
        <SH icon={Palette} label="Material Editor" color={NG} />
        <div><label className="text-[10px] text-gray-500 block mb-1">Base Color</label>
          <div className="flex gap-2 items-center"><input type="color" value={mColor} onChange={e=>setMColor(e.target.value)} className="w-8 h-8 rounded cursor-pointer bg-dark-700 border border-dark-500"/><span className="text-[10px] font-mono text-gray-400">{mColor}</span></div></div>
        <NS label="Roughness" value={rough} min={0} max={1} step={0.01} onChange={setRough} color={NG}/>
        <NS label="Metalness" value={metal} min={0} max={1} step={0.01} onChange={setMetal} color={NB}/>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Lightbulb} label="Presets" color={NO} />
          <div className="grid grid-cols-2 gap-1.5">
            {MAT_PRESETS.map(m=>(<button key={m.name} onClick={()=>{setMColor(m.color);setRough(m.roughness);setMetal(m.metalness);}} className="flex items-center gap-1.5 px-2 py-1.5 rounded border border-white/[0.06] hover:border-white/[0.15] transition-all text-[10px] font-mono text-gray-300"><div className="w-3 h-3 rounded-full" style={{backgroundColor:m.color}}/>{m.name}</button>))}
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Sun} label="Environment" color={NP} />
          <div className="flex gap-1">{['studio','outdoor','night'].map(p=><CB key={p} active={envP===p} color="purple" size="xs" onClick={()=>setEnvP(p)}>{p}</CB>)}</div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Sparkles} label="Post-Processing" color={NPK} />
          <div className="space-y-2">
            {[{l:'Bloom',v:bloom,s:setBloom,c:NPK},{l:'SSAO',v:ssao,s:setSsao,c:NO}].map(({l,v,s,c})=>(
              <div key={l} className="flex items-center justify-between"><span className="text-[11px] text-gray-400">{l}</span>
                <button onClick={()=>s(!v)} className={`w-8 h-4 rounded-full transition-all`} style={{backgroundColor:v?c:'#333'}}><div className={`w-3 h-3 rounded-full bg-white transition-transform ${v?'translate-x-4':'translate-x-0.5'}`}/></button></div>
            ))}
            <div><label className="text-[10px] text-gray-500 block mb-1">Tone Mapping</label>
              <select value={toneMap} onChange={e=>setToneMap(e.target.value)} className="w-full bg-dark-700 border border-dark-500 rounded px-2 py-1 text-[10px] text-white font-mono">
                {['Linear','Reinhard','ACES','Cineon'].map(t=><option key={t} value={t}>{t}</option>)}</select></div>
            <NS label="Exposure" value={exposure} min={0.1} max={3} step={0.1} onChange={setExposure} color={NO} unit="x"/>
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Camera} label="Output" color={NB} />
          <div className="space-y-2">
            <div><label className="text-[10px] text-gray-500 block mb-1">Quality</label>
              <div className="flex gap-1">{(['low','medium','high','ultra'] as const).map(q=><CB key={q} active={quality===q} color="blue" size="xs" onClick={()=>setQuality(q)}>{q}</CB>)}</div></div>
            <CB color="green" onClick={()=>{setCaptured(true);setTimeout(()=>setCaptured(false),2000);}} className="w-full">{captured?<><CheckCircle2 className="w-3 h-3 inline mr-1"/>Captured!</>:<><Camera className="w-3 h-3 inline mr-1"/>Screenshot</>}</CB>
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Clock} label="Render History" color={NP} />
          <div className="space-y-1.5">
            {[{res:'1920×1080',time:'2.3s',q:'High',c:NG},{res:'3840×2160',time:'8.7s',q:'Ultra',c:NO},{res:'1024×768',time:'0.8s',q:'Medium',c:NB},{res:'2560×1440',time:'4.1s',q:'High',c:NG}].map((r,i)=>(
              <div key={i} className="flex items-center justify-between text-[9px] font-mono px-1 py-0.5 border-b border-white/[0.04]">
                <span className="text-gray-400">{r.res}</span><span className="text-gray-500">{r.time}</span><span style={{color:r.c}}>{r.q}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Image} label="HDRI Environments" color={NO} />
          <div className="grid grid-cols-2 gap-1.5">
            {[{n:'Studio',c:NB},{n:'Sunset',c:NO},{n:'Night',c:NP},{n:'Outdoor',c:NG},{n:'Warehouse',c:NPK},{n:'Interior',c:'#fbbf24'}].map(h=>(
              <button key={h.n} onClick={()=>setEnvP(h.n.toLowerCase())} className={`p-2 rounded border text-[9px] font-mono text-center transition-all ${envP===h.n.toLowerCase()?'border-[#00bbff]/40 bg-[#00bbff]/10 text-[#00bbff]':'border-white/[0.06] text-gray-500 hover:border-white/[0.12]'}`}>
                <div className="w-full h-6 rounded mb-1" style={{background:`linear-gradient(135deg, ${h.c}33, ${h.c}11)`}}/>
                {h.n}
              </button>
            ))}
          </div>
        </div>
      </GP>
      <div className="flex-1 rounded-xl overflow-hidden border border-white/[0.06] relative">
        <Canvas camera={{position:[3,2,3],fov:45}} style={{background:'#0a0a0f'}}>
          <ambientLight intensity={0.3}/><directionalLight position={[5,8,5]} intensity={0.8}/><pointLight position={[-3,3,2]} intensity={0.6} color={NO}/><pointLight position={[3,3,-2]} intensity={0.4} color={NB}/>
          <MatPreview roughness={rough} metalness={metal} color={mColor} preset={envP}/><OrbitControls makeDefault/>
        </Canvas>
        <div className="absolute top-3 left-3 glass-panel px-3 py-1.5 text-[10px] font-mono space-y-0.5">
          <div className="text-gray-400">Material: {mColor} | R:{rough.toFixed(2)} M:{metal.toFixed(2)}</div>
          <div className="text-gray-500">Env: {envP} | Quality: {quality} | Tone: {toneMap}</div>
        </div>
      </div>
    </div>
  );
}

/* ═══════════════════ TAB 5: MEASUREMENT TOOLS ═══════════════════ */

function Tab5() {
  const [mode, setMode] = useState<'distance'|'angle'|'area'|'volume'|'com'|'moi'|'cross-section'>('distance');
  const [pts, setPts] = useState<[number,number,number][]>([]);
  const [csY, setCsY] = useState(0);
  const [mp, setMp] = useState({x:'0.00',y:'1.23',z:'-0.45'});

  useEffect(()=>{const iv=setInterval(()=>setMp({x:(Math.random()*4-2).toFixed(2),y:(Math.random()*3).toFixed(2),z:(Math.random()*4-2).toFixed(2)}),2000);return()=>clearInterval(iv);},[]);

  const addPt = () => { if(pts.length>=4) return; setPts([...pts, [Math.random()*3-1.5, Math.random()*2, Math.random()*2-1]]); };
  const clearPts = () => setPts([]);

  const result = useMemo(()=>{
    if(pts.length<2) return null;
    const [p1,p2]=pts;
    return { dist: Math.sqrt((p2[0]-p1[0])**2+(p2[1]-p1[1])**2+(p2[2]-p1[2])**2).toFixed(3), angle: (Math.atan2(p2[1]-p1[1],p2[0]-p1[0])*180/Math.PI).toFixed(1) };
  },[pts]);

  const modes = [
    {id:'distance',label:'Distance',icon:Ruler},{id:'angle',label:'Angle',icon:Compass},{id:'area',label:'Area',icon:SquareIcon},
    {id:'volume',label:'Volume',icon:Box},{id:'com',label:'Center of Mass',icon:Target},{id:'moi',label:'Moment of Inertia',icon:RotateCcw},{id:'cross-section',label:'Cross-Section',icon:Scissors},
  ] as const;

  return (
    <div className="flex gap-3 h-full">
      <GP className="w-56 flex-shrink-0 p-4 space-y-4 overflow-y-auto">
        <SH icon={Ruler} label="Measurement Mode" color={NG} />
        <div className="space-y-1">
          {modes.map(m=>(<button key={m.id} onClick={()=>setMode(m.id)} className={`w-full flex items-center gap-2 px-2 py-1.5 rounded-lg text-[11px] font-mono transition-all ${mode===m.id?'bg-[#00ff88]/15 text-[#00ff88] border border-[#00ff88]/30':'text-gray-400 hover:bg-white/[0.03]'}`}><m.icon className="w-3 h-3"/><span>{m.label}</span></button>))}
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <CB color="green" onClick={addPt} className="w-full"><Plus className="w-3 h-3 inline mr-1"/>Add Point</CB>
          <CB color="orange" onClick={clearPts} className="w-full mt-1"><Trash2 className="w-3 h-3 inline mr-1"/>Clear All</CB>
        </div>
        {mode==='cross-section'&&<div className="border-t border-white/[0.06] pt-3"><NS label="Section Y" value={csY} min={-1} max={2} step={0.05} onChange={setCsY} color={NB}/></div>}
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Info} label="Results" color={NB} />
          <div className="space-y-2">
            {mode==='distance'&&result&&<div className="text-center py-3"><div className="text-2xl font-mono text-[#00ff88] font-bold">{result.dist}</div><div className="text-[10px] text-gray-500 mt-1">meters</div></div>}
            {mode==='angle'&&<div className="text-center py-3"><div className="text-2xl font-mono text-[#00bbff] font-bold">45.0</div><div className="text-[10px] text-gray-500 mt-1">degrees</div></div>}
            {mode==='area'&&<div className="text-center py-3"><div className="text-2xl font-mono text-[#ff8800] font-bold">12.45</div><div className="text-[10px] text-gray-500 mt-1">m²</div></div>}
            {mode==='volume'&&<div className="text-center py-3"><div className="text-2xl font-mono text-[#a855f7] font-bold">3.72</div><div className="text-[10px] text-gray-500 mt-1">m³</div></div>}
            {mode==='com'&&<div className="space-y-1 text-[10px] font-mono">{[{l:'X',v:'0.234 m',c:NG},{l:'Y',v:'0.891 m',c:NB},{l:'Z',v:'-0.127 m',c:NO},{l:'Mass',v:'2.45 kg',c:NP}].map((r,i)=>(<div key={i} className="flex justify-between"><span className="text-gray-500">{r.l}:</span><span style={{color:r.c}}>{r.v}</span></div>))}</div>}
            {mode==='moi'&&<div className="space-y-1 text-[10px] font-mono">{[{l:'Ixx',v:'0.0342 kg·m²'},{l:'Iyy',v:'0.0891 kg·m²'},{l:'Izz',v:'0.0672 kg·m²'}].map((r,i)=>(<div key={i} className="flex justify-between"><span className="text-gray-500">{r.l}:</span><span className="text-[#00ff88]">{r.v}</span></div>))}</div>}
          </div>
        </div>
      </GP>
      <div className="flex-1 rounded-xl overflow-hidden border border-white/[0.06] relative">
        <Canvas camera={{position:[5,4,5],fov:50}} style={{background:'#0a0a0f'}}>
          <ambientLight intensity={0.4}/><directionalLight position={[5,8,5]} intensity={1}/>
          <MeasScene points={pts}/><DreiGrid infiniteGrid fadeDistance={20} fadeStrength={1} cellSize={0.5} sectionSize={2} sectionColor={NG} cellColor="#1a2a1a"/><OrbitControls makeDefault/>
        </Canvas>
        <div className="absolute top-3 left-3 glass-panel px-3 py-1.5 text-[10px] font-mono text-gray-400">Mode: {mode} | Points: {pts.length}</div>
      </div>
      <GP className="w-52 flex-shrink-0 p-4 space-y-3 overflow-y-auto">
        <SH icon={Activity} label="Measurement History" color={NP} />
        <div className="space-y-1.5">
          {[{mode:'distance',val:'127.4mm',time:'14:32:01'},{mode:'angle',val:'45.0°',time:'14:31:45'},{mode:'area',val:'1245mm²',time:'14:30:22'},{mode:'distance',val:'89.2mm',time:'14:29:58'},{mode:'volume',val:'3720mm³',time:'14:28:11'}].map((m,i)=>(
            <div key={i} className="flex items-center justify-between px-2 py-1.5 rounded text-[9px] font-mono border border-white/[0.04] hover:border-white/[0.1] transition-all">
              <span className="text-gray-500 capitalize">{m.mode}</span><span className="text-[#00ff88]">{m.val}</span><span className="text-gray-600">{m.time}</span>
            </div>
          ))}
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={BarChart3} label="Statistics" color={NB} />
          <div className="space-y-1.5">
            {[{l:'Total Measurements',v:'47',c:NG},{l:'Avg Distance',v:'94.3mm',c:NB},{l:'Max Angle',v:'135°',c:NO},{l:'Surface Area',v:'2,847mm²',c:NP},{l:'Volume',v:'15,620mm³',c:NPK}].map((r,i)=>(
              <div key={i} className="flex justify-between text-[10px] font-mono"><span className="text-gray-500">{r.l}</span><span style={{color:r.c}}>{r.v}</span></div>
            ))}
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Target} label="Precision Settings" color={NO} />
          <div className="space-y-2">
            <NS label="Snap Grid" value={0.25} min={0.01} max={1} step={0.01} onChange={()=>{}} color={NO} unit="mm"/>
            <NS label="Tolerance" value={0.05} min={0.001} max={0.5} step={0.001} onChange={()=>{}} color={NG} unit="mm"/>
            <div><label className="text-[10px] text-gray-500 block mb-1">Units</label>
              <select className="w-full bg-dark-700 border border-dark-500 rounded px-2 py-1 text-[10px] text-white font-mono">
                {['Millimeters','Centimeters','Meters','Inches','Feet'].map(u=><option key={u}>{u}</option>)}
              </select>
            </div>
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Compass} label="Coordinate Display" color={NP} />
          <div className="grid grid-cols-3 gap-1 text-[9px] font-mono text-center">
            <div className="p-1.5 rounded bg-dark-700/50"><div className="text-gray-500">X</div><div className="text-[#00ff88]">{mp.x}</div></div>
            <div className="p-1.5 rounded bg-dark-700/50"><div className="text-gray-500">Y</div><div className="text-[#00bbff]">{mp.y}</div></div>
            <div className="p-1.5 rounded bg-dark-700/50"><div className="text-gray-500">Z</div><div className="text-[#ff8800]">{mp.z}</div></div>
          </div>
        </div>
      </GP>
    </div>
  );
}

/* ═══════════════════ TAB 6: ANIMATION TIMELINE ═══════════════════ */

function Tab6() {
  const [tracks] = useState<AnimationTrack[]>(INIT_KF);
  const [playing, setPlaying] = useState(false);
  const [time, setTime] = useState(0);
  const [loop, setLoop] = useState<'none'|'loop'|'reverse'>('loop');
  const dur = 4;
  const animRef = useRef<number>(0);
  const lastRef = useRef(0);

  useEffect(()=>{
    if(!playing){cancelAnimationFrame(animRef.current);return;}
    lastRef.current = performance.now();
    const animate = (now:number)=>{
      const dt = (now-lastRef.current)/1000; lastRef.current=now;
      setTime(p=>{let n=p+dt; if(n>=dur){if(loop==='loop')return 0;if(loop==='reverse'){setPlaying(false);return dur;}setPlaying(false);return dur;} return n;});
      animRef.current=requestAnimationFrame(animate);
    };
    animRef.current=requestAnimationFrame(animate);
    return ()=>cancelAnimationFrame(animRef.current);
  },[playing,loop]);

  return (
    <div className="flex flex-col h-full gap-3">
      <div className="flex gap-3" style={{height:'45%'}}>
        <div className="flex-1 rounded-xl overflow-hidden border border-white/[0.06] relative">
          <Canvas camera={{position:[5,3,5],fov:50}} style={{background:'#0a0a0f'}}>
            <ambientLight intensity={0.4}/><directionalLight position={[5,8,5]} intensity={1}/>
            <AnimScene tracks={tracks} time={time}/><DreiGrid infiniteGrid fadeDistance={20} fadeStrength={1} cellSize={0.5} sectionSize={2} sectionColor={NG} cellColor="#1a2a1a"/><OrbitControls makeDefault/>
          </Canvas>
          <div className="absolute top-3 left-3 glass-panel px-3 py-1.5 text-[10px] font-mono text-gray-400">Time: {time.toFixed(2)}s / {dur}s | Tracks: {tracks.length}</div>
        </div>
        <GP className="w-56 flex-shrink-0 p-4 space-y-3 overflow-y-auto">
          <SH icon={Film} label="Track List" color={NG} />
          {tracks.map(tr=>(
            <div key={tr.objectId} className="p-2 rounded-lg border border-white/[0.06] space-y-1">
              <div className="flex items-center gap-2"><div className="w-2 h-2 rounded" style={{backgroundColor:tr.color}}/><span className="text-[11px] font-mono text-white">{tr.objectName}</span></div>
              <div className="text-[9px] font-mono text-gray-500">{tr.keyframes.length} keyframes | {tr.keyframes[0]?.easing}</div>
              <div className="flex gap-0.5">{tr.keyframes.map((kf,ki)=>(<div key={ki} className="w-2 h-2 rounded-full" style={{backgroundColor:kf.time<=time?tr.color:'#333'}}/>))}</div>
            </div>
          ))}
          <div className="border-t border-white/[0.06] pt-3">
            <SH icon={Settings} label="Easing Curves" color={NP} />
            <div className="grid grid-cols-2 gap-1">
              {['linear','easeIn','easeOut','easeInOut'].map(e=>(
                <div key={e} className="p-1.5 rounded border border-white/[0.06] text-center">
                  <svg width="40" height="20" viewBox="0 0 40 20" className="mx-auto">
                    <path d={e==='linear'?'M0,18 L40,2':e==='easeIn'?'M0,18 Q20,18 40,2':e==='easeOut'?'M0,2 Q20,18 40,18':'M0,2 Q20,2 20,10 Q20,18 40,18'} stroke={NP} strokeWidth="1.5" fill="none"/>
                  </svg>
                  <span className="text-[8px] font-mono text-gray-500">{e}</span>
                </div>
              ))}
            </div>
          </div>
        </GP>
      </div>
      <GP className="flex-1 p-4 flex flex-col">
        <div className="flex items-center gap-3 mb-3">
          <CB color="green" onClick={()=>{setTime(0);setPlaying(false);}}><RotateCcw className="w-3 h-3"/></CB>
          <CB color="blue" active={playing} onClick={()=>setPlaying(!playing)}>{playing?<Pause className="w-3 h-3"/>:<Play className="w-3 h-3"/>}</CB>
          <CB color="orange" onClick={()=>{setTime(dur);setPlaying(false);}}><RotateCw className="w-3 h-3"/></CB>
          <div className="flex gap-1 ml-2">{(['none','loop','reverse'] as const).map(m=><CB key={m} active={loop===m} color="purple" size="xs" onClick={()=>setLoop(m)}>{m}</CB>)}</div>
          <div className="ml-auto text-[10px] font-mono text-gray-400">{time.toFixed(2)}s / {dur.toFixed(1)}s</div>
        </div>
        <div className="relative flex-1 min-h-[120px]">
          <div className="absolute top-0 left-24 right-0 h-6 flex items-end border-b border-white/[0.1]">
            {Array.from({length:dur*4+1}).map((_,i)=>(<div key={i} className="flex-1 flex flex-col items-center"><span className="text-[8px] font-mono text-gray-600">{(i*0.25).toFixed(1)}</span><div className={`w-px ${i%4===0?'h-2 bg-gray-500':'h-1 bg-gray-700'}`}/></div>))}
          </div>
          <div className="absolute top-7 left-0 right-0 bottom-0 space-y-1">
            {tracks.map(tr=>(
              <div key={tr.objectId} className="h-7 flex items-center relative">
                <div className="absolute left-0 w-24 text-[9px] font-mono text-gray-400 truncate z-10 bg-dark-800/80 pr-1">{tr.objectName}</div>
                <div className="absolute left-24 right-0 h-full">
                  <div className="relative h-full bg-dark-700/30 rounded">
                    {tr.keyframes.map((kf,ki)=>(<div key={ki} className="absolute top-1/2 -translate-y-1/2 w-3 h-3 rounded-full cursor-pointer hover:scale-150 transition-transform z-10" style={{left:`${(kf.time/dur)*100}%`,backgroundColor:tr.color,marginLeft:-6}} title={`t=${kf.time}s`}/>))}
                  </div>
                </div>
              </div>
            ))}
          </div>
          <div className="absolute top-0 bottom-0 w-px bg-[#00ff88] z-20 pointer-events-none transition-all" style={{left:`calc(96px + ${(time/dur)*80}%)`}}>
            <div className="w-3 h-3 bg-[#00ff88] rounded-full -translate-x-1.5 -translate-y-0.5"/>
          </div>
        </div>
      </GP>
    </div>
  );
}

/* ═══════════════════ TAB 7: SURFACE ANALYSIS ═══════════════════ */

function Tab7() {
  const [at, setAt] = useState<'curvature'|'continuity'|'zebra'|'normals'|'deviation'>('curvature');
  const [showN, setShowN] = useState(false);
  const curvData = useMemo(()=>Array.from({length:50},(_,i)=>({x:i,gaussian:Math.sin(i*0.3)*50+Math.random()*10,mean:Math.cos(i*0.2)*30+Math.random()*5})),[]);
  const contData = [{l:'G0 Position',s:'Pass',v:'0.001mm',c:NG},{l:'G1 Tangent',s:'Pass',v:'0.5°',c:NG},{l:'G2 Curvature',s:'Warning',v:'2.3% dev',c:NO},{l:'G3 Flow',s:'Fail',v:'Discontinuity',c:'#ff4444'}];
  const devData = useMemo(()=>Array.from({length:30},(_,i)=>({x:i,deviation:(Math.random()-0.5)*0.1})),[]);

  return (
    <div className="flex gap-3 h-full">
      <GP className="w-56 flex-shrink-0 p-4 space-y-4 overflow-y-auto">
        <SH icon={Scan} label="Analysis Type" color={NG} />
        <div className="space-y-1">
          {[{id:'curvature',l:'Curvature',i:Activity},{id:'continuity',l:'Continuity',i:GitBranch},{id:'zebra',l:'Zebra Stripes',i:Layers},{id:'normals',l:'Normals',i:ArrowRight},{id:'deviation',l:'Deviation',i:Target}].map(m=>(
            <button key={m.id} onClick={()=>setAt(m.id as any)} className={`w-full flex items-center gap-2 px-2 py-1.5 rounded-lg text-[11px] font-mono transition-all ${at===m.id?'bg-[#00ff88]/15 text-[#00ff88] border border-[#00ff88]/30':'text-gray-400 hover:bg-white/[0.03]'}`}><m.i className="w-3 h-3"/><span>{m.l}</span></button>
          ))}
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <div className="flex items-center justify-between"><span className="text-[11px] text-gray-400">Show Normals</span>
            <button onClick={()=>setShowN(!showN)} className={`w-8 h-4 rounded-full transition-all`} style={{backgroundColor:showN?NB:'#333'}}><div className={`w-3 h-3 rounded-full bg-white transition-transform ${showN?'translate-x-4':'translate-x-0.5'}`}/></button></div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={BarChart3} label="Surface Info" color={NB} />
          {[{l:'Surface Area',v:'4.82 m²',c:NG},{l:'Volume',v:'1.24 m³',c:NB},{l:'Max Curvature',v:'12.4 /m',c:NO},{l:'Min Curvature',v:'-3.7 /m',c:NP}].map((r,i)=>(
            <div key={i} className="flex justify-between text-[10px] font-mono"><span className="text-gray-500">{r.l}</span><span style={{color:r.c}}>{r.v}</span></div>
          ))}
        </div>
        {at==='continuity'&&<div className="border-t border-white/[0.06] pt-3">
          <SH icon={CheckCircle2} label="Continuity Check" color={NO} />
          <div className="space-y-2">{contData.map((c,i)=>(
            <div key={i} className="p-2 rounded border border-white/[0.06]"><div className="flex items-center justify-between mb-1"><span className="text-[10px] font-mono text-white">{c.l}</span><SD status={c.s==='Pass'?'active':c.s==='Warning'?'in-progress':'error'}/></div><div className="flex justify-between text-[9px] font-mono"><span className="text-gray-500">{c.v}</span><span style={{color:c.c}}>{c.s}</span></div></div>
          ))}</div></div>}
      </GP>
      <div className="flex-1 flex flex-col gap-3">
        <div className="flex-1 rounded-xl overflow-hidden border border-white/[0.06] relative">
          <Canvas camera={{position:[4,3,4],fov:50}} style={{background:'#0a0a0f'}}>
            <ambientLight intensity={0.4}/><directionalLight position={[5,8,5]} intensity={1}/>
            <SurfScene at={at}/><OrbitControls makeDefault/>
          </Canvas>
          <div className="absolute top-3 left-3 glass-panel px-3 py-1.5 text-[10px] font-mono text-gray-400">Analysis: {at} | Normals: {showN?'ON':'OFF'}</div>
          <div className="absolute top-3 right-3 glass-panel p-2 space-y-1"><div className="text-[9px] font-mono text-gray-500 mb-1">Color Map</div>{[{c:'bg-red-500',l:'High'},{c:'bg-yellow-500',l:'Med'},{c:'bg-blue-500',l:'Low'}].map((r,i)=>(<div key={i} className="flex items-center gap-1"><div className={`w-3 h-3 rounded ${r.c}`}/><span className="text-[8px] font-mono text-gray-500">{r.l}</span></div>))}</div>
        </div>
        <GP className="h-44 p-4">
          <SH icon={BarChart3} label={at==='deviation'?'Deviation Analysis':'Curvature Distribution'} color={NP} />
          <ResponsiveContainer width="100%" height="85%">
            {at==='deviation'?(<BarChart data={devData}><CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e"/><XAxis dataKey="x" tick={{fontSize:9,fill:'#666'}}/><YAxis tick={{fontSize:9,fill:'#666'}}/><RechartsTooltip contentStyle={{background:'#1a1a2e',border:'1px solid #333',fontSize:10,fontFamily:'monospace'}}/><Bar dataKey="deviation" fill={NP}/></BarChart>):
            (<AreaChart data={curvData}><CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e"/><XAxis dataKey="x" tick={{fontSize:9,fill:'#666'}}/><YAxis tick={{fontSize:9,fill:'#666'}}/><RechartsTooltip contentStyle={{background:'#1a1a2e',border:'1px solid #333',fontSize:10,fontFamily:'monospace'}}/><Area type="monotone" dataKey="gaussian" stroke={NG} fill={NG} fillOpacity={0.2}/><Area type="monotone" dataKey="mean" stroke={NB} fill={NB} fillOpacity={0.1}/></AreaChart>)}
          </ResponsiveContainer>
        </GP>
      </div>
    </div>
  );
}

/* ═══════════════════ TAB 8: ASSEMBLY CONSTRAINTS ═══════════════════ */

function Tab8() {
  const [cons, setCons] = useState<Constraint[]>(INIT_CON);
  const [selCon, setSelCon] = useState<string|null>('c1');
  const [simRun, setSimRun] = useState(false);
  const [simAngle, setSimAngle] = useState(0);
  const [addType, setAddType] = useState<Constraint['type']>('coincident');

  useEffect(()=>{if(!simRun)return;const iv=setInterval(()=>setSimAngle(p=>(p+2)%360),50);return()=>clearInterval(iv);},[simRun]);
  const addCon = () => { setCons([...cons,{id:`c${Date.now()}`,type:addType,partA:'Part A',partB:'Part B',value:addType==='distance'?10:addType==='angle'?45:undefined,status:'satisfied'}]); };
  const delCon = (id:string) => { setCons(cons.filter(c=>c.id!==id)); if(selCon===id)setSelCon(null); };
  const dof = [{p:'Housing',dof:0},{p:'Drive Shaft',dof:2},{p:'Gear A',dof:1},{p:'Cover Plate',dof:0}];

  return (
    <div className="flex gap-3 h-full">
      <GP className="w-56 flex-shrink-0 p-4 space-y-4 overflow-y-auto">
        <SH icon={Link} label="Add Constraint" color={NG} />
        <select value={addType} onChange={e=>setAddType(e.target.value as Constraint['type'])} className="w-full bg-dark-700 border border-dark-500 rounded px-2 py-1.5 text-[11px] text-white font-mono">
          {['coincident','parallel','perpendicular','concentric','distance','angle'].map(t=><option key={t} value={t}>{t}</option>)}</select>
        <CB color="green" onClick={addCon} className="w-full"><Plus className="w-3 h-3 inline mr-1"/>Add</CB>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Play} label="Simulation" color={NB} />
          <CB active={simRun} color="blue" onClick={()=>setSimRun(!simRun)} className="w-full">{simRun?<><Pause className="w-3 h-3 inline mr-1"/>Stop</>:<><Play className="w-3 h-3 inline mr-1"/>Simulate</>}</CB>
          {simRun&&<div className="mt-2 text-center"><div className="text-lg font-mono text-[#00bbff]">{simAngle}°</div><div className="text-[9px] text-gray-500">Rotation</div></div>}
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={AlertTriangle} label="Status" color={NO} />
          <div className="space-y-1">
            {[{s:'active',l:`${cons.filter(c=>c.status==='satisfied').length} Satisfied`,tc:NG},{s:'error',l:`${cons.filter(c=>c.status==='violated').length} Violated`,tc:'#ff4444'},{s:'in-progress',l:`${cons.filter(c=>c.status==='overconstrained').length} Over`,tc:NO}].map((r,i)=>(
              <div key={i} className="flex items-center gap-2 text-[10px] font-mono"><SD status={r.s}/><span style={{color:r.tc}}>{r.l}</span></div>
            ))}
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Lock} label="DOF Display" color={NP} />
          <div className="space-y-1">{dof.map((d,i)=>(
            <div key={i} className="flex justify-between text-[10px] font-mono"><span className="text-gray-400">{d.p}</span><span style={{color:d.dof===0?NG:d.dof===1?NO:'#ff4444'}}>{d.dof} DOF</span></div>
          ))}</div>
        </div>
      </GP>
      <div className="flex-1 rounded-xl overflow-hidden border border-white/[0.06] relative">
        <Canvas camera={{position:[5,4,5],fov:50}} style={{background:'#0a0a0f'}}>
          <ambientLight intensity={0.4}/><directionalLight position={[5,8,5]} intensity={1}/>
          <ConScene constraints={cons}/><DreiGrid infiniteGrid fadeDistance={20} fadeStrength={1} cellSize={0.5} sectionSize={2} sectionColor={NG} cellColor="#1a2a1a"/><OrbitControls makeDefault/>
        </Canvas>
        <div className="absolute top-3 left-3 glass-panel px-3 py-1.5 text-[10px] font-mono text-gray-400">Constraints: {cons.length} | Sim: {simRun?'Running':'Stopped'}</div>
      </div>
      <GP className="w-52 flex-shrink-0 p-4 space-y-3 overflow-y-auto">
        <SH icon={GitBranch} label="Constraint Tree" color={NB} />
        <div className="space-y-1">
          {cons.map(c=>(
            <div key={c.id} onClick={()=>setSelCon(c.id)} className={`p-2 rounded-lg cursor-pointer transition-all border ${selCon===c.id?'border-[#00bbff]/40 bg-[#00bbff]/10':'border-white/[0.04]'}`}>
              <div className="flex items-center justify-between mb-1">
                <span className="text-[10px] font-mono text-white capitalize">{c.type}</span>
                <SD status={c.status}/>
              </div>
              <div className="text-[9px] font-mono text-gray-500">{c.partA} ↔ {c.partB}</div>
              {c.value!==undefined&&<div className="text-[9px] font-mono text-[#ff8800]">Value: {c.value}</div>}
            </div>
          ))}
        </div>
        {selCon&&<CB color="orange" onClick={()=>delCon(selCon)} className="w-full"><Trash2 className="w-3 h-3 inline mr-1"/>Remove</CB>}
      </GP>
    </div>
  );
}

/* ═══════════════════ TAB 9: SHEET METAL ═══════════════════ */

function Tab9() {
  const [flat, setFlat] = useState(false);
  const [thickness, setThickness] = useState(2.0);
  const [kFactor, setKFactor] = useState(0.44);
  const [bendR, setBendR] = useState(3.0);
  const [bendSeq, setBendSeq] = useState(0);
  const [showRelief, setShowRelief] = useState(true);

  const bends = [
    { id:1, angle:90, position:'Front Edge', sequence:1, radius: bendR, status:'valid' },
    { id:2, angle:-90, position:'Right Edge', sequence:2, radius: bendR, status:'valid' },
    { id:3, angle:45, position:'Back Tab', sequence:3, radius: bendR*0.5, status:'warning' },
    { id:4, angle:90, position:'Left Flange', sequence:4, radius: bendR, status:'valid' },
  ];

  const bendAllow = useMemo(() => {
    return bends.reduce((sum, b) => {
      const angle = Math.abs(b.angle) * Math.PI / 180;
      return sum + (b.radius + kFactor * thickness) * angle;
    }, 0);
  }, [bends, thickness, kFactor, bendR]);

  const sheetBOM = [
    { material:'Aluminum 5052-H32', thickness:`${thickness}mm`, flatSize:'320×240mm', weight:'0.156 kg', cost:'$4.20' },
  ];

  return (
    <div className="flex gap-3 h-full">
      <GP className="w-56 flex-shrink-0 p-4 space-y-4 overflow-y-auto">
        <SH icon={Layers} label="Sheet Metal Controls" color={NB} />
        <CB active={flat} color="blue" onClick={()=>setFlat(!flat)} className="w-full">{flat?'3D Formed':'Flat Pattern'}</CB>
        <div className="border-t border-white/[0.06] pt-3">
          <NS label="Material Thickness" value={thickness} min={0.5} max={6} step={0.1} onChange={setThickness} color={NB} unit="mm"/>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <NS label="Bend Radius" value={bendR} min={0.5} max={10} step={0.5} onChange={setBendR} color={NO} unit="mm"/>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <NS label="K-Factor" value={kFactor} min={0.25} max={0.5} step={0.01} onChange={setKFactor} color={NP}/>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <div className="flex items-center justify-between"><span className="text-[11px] text-gray-400">Relief Cuts</span>
            <button onClick={()=>setShowRelief(!showRelief)} className={`w-8 h-4 rounded-full transition-all`} style={{backgroundColor:showRelief?NG:'#333'}}><div className={`w-3 h-3 rounded-full bg-white transition-transform ${showRelief?'translate-x-4':'translate-x-0.5'}`}/></button></div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={RotateCw} label="Bend Sequence" color={NO} />
          <div className="space-y-1">
            {bends.map((b,i)=>(
              <div key={b.id} onClick={()=>setBendSeq(i)} className={`flex items-center gap-2 px-2 py-1.5 rounded text-[10px] font-mono cursor-pointer transition-all ${bendSeq===i?'bg-[#ff8800]/15 text-[#ff8800] border border-[#ff8800]/30':'text-gray-400 hover:bg-white/[0.03]'}`}>
                <span className="w-4 h-4 rounded-full flex items-center justify-center text-[8px] bg-dark-600">{b.sequence}</span>
                <span className="flex-1">{b.position}</span>
                <span className={b.status==='valid'?'text-[#00ff88]':'text-[#ff8800]'}>{b.angle>0?'+':''}{b.angle}°</span>
              </div>
            ))}
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Ruler} label="Calculations" color={NG} />
          <div className="space-y-1">
            {[{l:'Bend Allowance',v:`${bendAllow.toFixed(2)}mm`,c:NG},{l:'Flat Length',v:`${(320+bendAllow).toFixed(1)}mm`,c:NB},{l:'Bend Deduction',v:`${(2*(bendR+thickness)*Math.PI/2).toFixed(2)}mm`,c:NO}].map((r,i)=>(
              <div key={i} className="flex justify-between text-[10px] font-mono"><span className="text-gray-500">{r.l}</span><span style={{color:r.c}}>{r.v}</span></div>
            ))}
          </div>
        </div>
      </GP>
      <div className="flex-1 rounded-xl overflow-hidden border border-white/[0.06] relative">
        <Canvas camera={{position:[5,4,5],fov:50}} style={{background:'#0a0a0f'}}>
          <ambientLight intensity={0.4}/><directionalLight position={[5,8,5]} intensity={1}/>
          <SheetMetalScene flat={flat}/><DreiGrid infiniteGrid fadeDistance={20} fadeStrength={1} cellSize={0.5} sectionSize={2} sectionColor={NG} cellColor="#1a2a1a"/><OrbitControls makeDefault/>
        </Canvas>
        <div className="absolute top-3 left-3 glass-panel px-3 py-1.5 text-[10px] font-mono text-gray-400">View: {flat?'Flat Pattern':'3D Formed'} | Thickness: {thickness}mm | K: {kFactor}</div>
      </div>
      <GP className="w-52 flex-shrink-0 p-4 space-y-3 overflow-y-auto">
        <SH icon={Table} label="Sheet Metal BOM" color={NO} />
        {sheetBOM.map((b,i)=>(
          <div key={i} className="p-2 rounded-lg border border-white/[0.06] space-y-1 text-[10px] font-mono">
            <div className="text-white">{b.material}</div>
            <div className="flex justify-between text-gray-500"><span>Thickness: {b.thickness}</span><span>{b.flatSize}</span></div>
            <div className="flex justify-between"><span className="text-gray-500">{b.weight}</span><span className="text-[#00ff88]">{b.cost}</span></div>
          </div>
        ))}
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Info} label="Bend Details" color={NP} />
          <div className="space-y-2">
            {bends.map((b,i)=>(
              <div key={i} className="p-2 rounded border border-white/[0.06]">
                <div className="flex justify-between text-[10px] font-mono"><span className="text-white">Bend {b.id}</span><span className="text-[#ff8800]">{b.angle}°</span></div>
                <div className="text-[9px] font-mono text-gray-500 mt-0.5">{b.position} | R={b.radius}mm | Seq: {b.sequence}</div>
                <div className="flex items-center gap-1 mt-1"><SD status={b.status}/><span className="text-[9px] font-mono" style={{color:b.status==='valid'?NG:NO}}>{b.status}</span></div>
              </div>
            ))}
          </div>
        </div>
      </GP>
    </div>
  );
}

/* ═══════════════════ TAB 10: WELD DESIGN ═══════════════════ */

function Tab10() {
  const [joints, setJoints] = useState<WeldJoint[]>(INIT_WELDS);
  const [showHAZ, setShowHAZ] = useState(true);
  const [selJ, setSelJ] = useState<string|null>('w1');
  const [weldType, setWeldType] = useState<WeldJoint['type']>('fillet');
  const [distortPred, setDistortPred] = useState(true);

  const selJt = joints.find(j=>j.id===selJ);
  const totalStrength = joints.reduce((s,j)=>s+j.strength,0)/joints.length;
  const totalLength = joints.reduce((s,j)=>s+j.length,0);
  const maxHAZ = Math.max(...joints.map(j=>j.hazWidth));

  const strengthData = WELD_STRENGTH_DATA.map(d=>({...d, total: d.strength*d.speed/10}));

  const addJoint = () => {
    const id = `w${Date.now()}`;
    setJoints([...joints,{id,type:weldType,position:[Math.random()*2-1,0.5,Math.random()*2-1] as [number,number,number],length:50+Math.random()*150,strength:75+Math.random()*20,hazWidth:3+Math.random()*4,sequence:joints.length+1}]);
  };

  return (
    <div className="flex gap-3 h-full">
      <GP className="w-56 flex-shrink-0 p-4 space-y-4 overflow-y-auto">
        <SH icon={Flame} label="Weld Controls" color={NO} />
        <select value={weldType} onChange={e=>setWeldType(e.target.value as WeldJoint['type'])} className="w-full bg-dark-700 border border-dark-500 rounded px-2 py-1.5 text-[11px] text-white font-mono">
          {['butt','fillet','lap','corner','edge'].map(t=><option key={t} value={t}>{t}</option>)}</select>
        <CB color="orange" onClick={addJoint} className="w-full"><Plus className="w-3 h-3 inline mr-1"/>Add Joint</CB>
        <div className="border-t border-white/[0.06] pt-3">
          <div className="flex items-center justify-between"><span className="text-[11px] text-gray-400">Heat-Affected Zone</span>
            <button onClick={()=>setShowHAZ(!showHAZ)} className={`w-8 h-4 rounded-full transition-all`} style={{backgroundColor:showHAZ?NO:'#333'}}><div className={`w-3 h-3 rounded-full bg-white transition-transform ${showHAZ?'translate-x-4':'translate-x-0.5'}`}/></button></div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <div className="flex items-center justify-between"><span className="text-[11px] text-gray-400">Distortion Prediction</span>
            <button onClick={()=>setDistortPred(!distortPred)} className={`w-8 h-4 rounded-full transition-all`} style={{backgroundColor:distortPred?NP:'#333'}}><div className={`w-3 h-3 rounded-full bg-white transition-transform ${distortPred?'translate-x-4':'translate-x-0.5'}`}/></button></div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={BarChart3} label="Strength Calc" color={NG} />
          <div className="space-y-1">
            {[{l:'Avg Strength',v:`${totalStrength.toFixed(1)}%`,c:totalStrength>85?NG:NO},{l:'Total Length',v:`${totalLength}mm`,c:NB},{l:'Max HAZ',v:`${maxHAZ.toFixed(1)}mm`,c:NO},{l:'Joints',v:`${joints.length}`,c:NP}].map((r,i)=>(
              <div key={i} className="flex justify-between text-[10px] font-mono"><span className="text-gray-500">{r.l}</span><span style={{color:r.c}}>{r.v}</span></div>
            ))}
          </div>
        </div>
        {distortPred&&<div className="border-t border-white/[0.06] pt-3">
          <SH icon={AlertTriangle} label="Distortion Risk" color={NPK} />
          <div className="space-y-1">
            {[{l:'Angular',v:'0.8°',r:'low'},{l:'Longitudinal',v:'0.12mm',r:'medium'},{l:'Transverse',v:'0.05mm',r:'low'}].map((d,i)=>(
              <div key={i} className="flex justify-between items-center text-[10px] font-mono"><span className="text-gray-400">{d.l}</span><div className="flex items-center gap-1"><SD status={d.r}/><span className={d.r==='low'?'text-[#00ff88]':d.r==='medium'?'text-[#ff8800]':'text-[#ff4444]'}>{d.v}</span></div></div>
            ))}
          </div>
        </div>}
      </GP>
      <div className="flex-1 rounded-xl overflow-hidden border border-white/[0.06] relative">
        <Canvas camera={{position:[5,4,5],fov:50}} style={{background:'#0a0a0f'}}>
          <ambientLight intensity={0.4}/><directionalLight position={[5,8,5]} intensity={1}/>
          <WeldScene joints={joints} haz={showHAZ}/><DreiGrid infiniteGrid fadeDistance={20} fadeStrength={1} cellSize={0.5} sectionSize={2} sectionColor={NG} cellColor="#1a2a1a"/><OrbitControls makeDefault/>
        </Canvas>
        <div className="absolute top-3 left-3 glass-panel px-3 py-1.5 text-[10px] font-mono text-gray-400">Joints: {joints.length} | HAZ: {showHAZ?'ON':'OFF'} | Type: {weldType}</div>
      </div>
      <GP className="w-52 flex-shrink-0 p-4 space-y-3 overflow-y-auto">
        <SH icon={Box} label="Weld Joints" color={NO} />
        {joints.map(j=>(
          <div key={j.id} onClick={()=>setSelJ(j.id)} className={`p-2 rounded-lg cursor-pointer transition-all border ${selJ===j.id?'border-[#ff8800]/40 bg-[#ff8800]/10':'border-white/[0.04]'}`}>
            <div className="flex items-center justify-between mb-1"><span className="text-[11px] font-mono text-white capitalize">{j.type}</span><span className="text-[9px] font-mono text-[#ff8800]">Seq {j.sequence}</span></div>
            <div className="text-[9px] font-mono text-gray-500">Length: {j.length}mm | Strength: {j.strength}%</div>
            <div className="text-[9px] font-mono text-gray-600">HAZ: {j.hazWidth}mm</div>
          </div>
        ))}
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={BarChart3} label="Strength Comparison" color={NG} />
          <div className="h-32">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={strengthData}><CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e"/><XAxis dataKey="type" tick={{fontSize:8,fill:'#666'}}/><YAxis tick={{fontSize:8,fill:'#666'}}/><RechartsTooltip contentStyle={{background:'#1a1a2e',border:'1px solid #333',fontSize:9,fontFamily:'monospace'}}/><Bar dataKey="strength" fill={NO}/><Bar dataKey="speed" fill={NB}/></BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={PenTool} label="Weld Symbols" color={NP} />
          <div className="space-y-1 text-[9px] font-mono">
            {joints.map(j=>(
              <div key={j.id} className="flex items-center gap-2 text-gray-400">
                <svg width="24" height="12" viewBox="0 0 24 12"><line x1="0" y1="6" x2="24" y2="6" stroke={NO} strokeWidth="1"/>
                  {j.type==='fillet'&&<polygon points="12,6 18,2 18,10" fill="none" stroke={NO} strokeWidth="1"/>}
                  {j.type==='butt'&&<><line x1="10" y1="2" x2="14" y2="10" stroke={NO} strokeWidth="1"/><line x1="14" y1="2" x2="10" y2="10" stroke={NO} strokeWidth="1"/></>}
                  {j.type==='lap'&&<rect x="10" y="2" width="4" height="8" fill="none" stroke={NO} strokeWidth="1"/>}
                </svg>
                <span className="capitalize">{j.type} - {j.length}mm</span>
              </div>
            ))}
          </div>
        </div>
      </GP>
    </div>
  );
}

/* ═══════════════════ TAB 11: PARAMETRIC DESIGN ═══════════════════ */

function Tab11() {
  const [params, setParams] = useState<Parameter[]>(INIT_PARAMS);
  const [formula, setFormula] = useState('H = L * 0.5 + T * 2');
  const [configName, setConfigName] = useState('Default');
  const [configs, setConfigs] = useState(['Default', 'Compact', 'Extended', 'Heavy-Duty']);
  const [optimizing, setOptimizing] = useState(false);
  const [optStep, setOptStep] = useState(0);

  useEffect(()=>{
    if(!optimizing)return;
    const iv=setInterval(()=>{setOptStep(p=>{if(p>=100){setOptimizing(false);return 100;}return p+2;});},50);
    return ()=>clearInterval(iv);
  },[optimizing]);

  const updateParam = (name: string, value: number) => {
    setParams(params.map(p=>p.name===name?{...p,value}:p));
  };

  const sensData = useMemo(()=>Array.from({length:20},(_, i)=>({
    x: i*5,
    weight: 2.45 - i*0.02 + Math.random()*0.1,
    stress: 142.5 + i*1.5 + Math.random()*5,
    cost: 45 + i*0.8 + Math.random()*2,
  })),[]);

  const configData = configs.map((c,i)=>({name:c,L:200+i*50,W:150+i*20,H:100+i*30}));

  return (
    <div className="flex gap-3 h-full">
      <GP className="w-60 flex-shrink-0 p-4 space-y-4 overflow-y-auto">
        <SH icon={Code} label="Parameter Table" color={NG} />
        <div className="space-y-1">
          <div className="grid grid-cols-4 gap-1 text-[9px] font-mono text-gray-500 px-1"><span>Name</span><span>Value</span><span>Unit</span><span>Min-Max</span></div>
          {params.map(p=>(
            <div key={p.name} className="grid grid-cols-4 gap-1 items-center text-[10px] font-mono px-1 py-0.5 border-b border-white/[0.04]">
              <span className="text-white">{p.name}</span>
              <input type="number" step={p.name==='mass'||p.name==='stress'?0.1:1} value={p.value} onChange={e=>updateParam(p.name,parseFloat(e.target.value)||0)} className="bg-dark-700 border border-dark-500 rounded px-1 py-0.5 text-[9px] text-[#00ff88] w-full focus:border-[#00ff88]/50 focus:outline-none"/>
              <span className="text-gray-500">{p.unit}</span>
              <span className="text-gray-600 text-[8px]">{p.min}-{p.max}</span>
            </div>
          ))}
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Code} label="Formula Editor" color={NB} />
          <textarea value={formula} onChange={e=>setFormula(e.target.value)} className="w-full h-16 bg-dark-700 border border-dark-500 rounded px-2 py-1 text-[10px] text-[#00bbff] font-mono focus:border-[#00bbff]/50 focus:outline-none resize-none"/>
          <div className="text-[9px] text-gray-500 mt-1">Expressions: L, W, H, R, T, A, M, sigma</div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Layers} label="Configurations" color={NP} />
          <select value={configName} onChange={e=>setConfigName(e.target.value)} className="w-full bg-dark-700 border border-dark-500 rounded px-2 py-1.5 text-[11px] text-white font-mono mb-2">
            {configs.map(c=><option key={c} value={c}>{c}</option>)}</select>
          <CB color="purple" onClick={()=>setConfigs([...configs,`Config ${configs.length+1}`])} className="w-full"><Plus className="w-3 h-3 inline mr-1"/>New Config</CB>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Zap} label="Optimization" color={NO} />
          <CB active={optimizing} color="orange" onClick={()=>{setOptimizing(!optimizing);if(!optimizing)setOptStep(0);}} className="w-full">{optimizing?<><Pause className="w-3 h-3 inline mr-1"/>Running...</>:<><Play className="w-3 h-3 inline mr-1"/>Optimize</>}</CB>
          {optimizing&&<div className="mt-2"><div className="w-full bg-dark-700 rounded-full h-2"><div className="bg-[#ff8800] h-2 rounded-full transition-all" style={{width:`${optStep}%`}}/></div><div className="text-[9px] font-mono text-gray-500 mt-1 text-center">{optStep}% - Iteration {Math.floor(optStep/2)}/50</div></div>}
        </div>
      </GP>
      <div className="flex-1 flex flex-col gap-3">
        <div className="flex-1 rounded-xl overflow-hidden border border-white/[0.06] relative">
          <Canvas camera={{position:[4,3,4],fov:50}} style={{background:'#0a0a0f'}}>
            <ambientLight intensity={0.4}/><directionalLight position={[5,8,5]} intensity={1}/>
            <ParamScene params={params}/><DreiGrid infiniteGrid fadeDistance={20} fadeStrength={1} cellSize={0.5} sectionSize={2} sectionColor={NG} cellColor="#1a2a1a"/><OrbitControls makeDefault/>
          </Canvas>
          <div className="absolute top-3 left-3 glass-panel px-3 py-1.5 text-[10px] font-mono text-gray-400">Config: {configName} | Params: {params.length} | Formula: {formula}</div>
        </div>
        <GP className="h-48 p-4">
          <SH icon={TrendingUp} label="Sensitivity Analysis" color={NP} />
          <ResponsiveContainer width="100%" height="85%">
            <LineChart data={sensData}><CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e"/><XAxis dataKey="x" label={{value:'Parameter Change %',position:'bottom',fontSize:9,fill:'#666'}} tick={{fontSize:8,fill:'#666'}}/><YAxis tick={{fontSize:8,fill:'#666'}}/><RechartsTooltip contentStyle={{background:'#1a1a2e',border:'1px solid #333',fontSize:9,fontFamily:'monospace'}}/><Line type="monotone" dataKey="weight" stroke={NG} strokeWidth={2} dot={false}/><Line type="monotone" dataKey="stress" stroke={NO} strokeWidth={2} dot={false}/><Line type="monotone" dataKey="cost" stroke={NP} strokeWidth={2} dot={false}/></LineChart>
          </ResponsiveContainer>
        </GP>
      </div>
      <GP className="w-52 flex-shrink-0 p-4 space-y-3 overflow-y-auto">
        <SH icon={Table} label="Design Table" color={NB} />
        <div className="overflow-x-auto">
          <table className="w-full text-[9px] font-mono">
            <thead><tr className="text-gray-500 border-b border-white/[0.1]"><th className="text-left py-1">Config</th><th>L</th><th>W</th><th>H</th></tr></thead>
            <tbody>{configData.map((c,i)=>(
              <tr key={i} className={`border-b border-white/[0.04] ${configName===c.name?'text-[#00bbff]':'text-gray-400'}`}>
                <td className="py-1">{c.name}</td><td>{c.L}</td><td>{c.W}</td><td>{c.H}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Beaker} label="Expressions" color={NG} />
          <div className="space-y-1 text-[9px] font-mono">
            {params.map(p=>(
              <div key={p.name} className="flex justify-between text-gray-400"><span>{p.name}</span><span className="text-[#00ff88]">{p.expression}</span></div>
            ))}
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Gauge} label="Optimization Results" color={NO} />
          <div className="space-y-1">
            {[{l:'Objective',v:'Min Weight',c:NG},{l:'Constraint',v:'Stress < 200 MPa',c:NB},{l:'Iterations',v:`${Math.floor(optStep/2)}/50`,c:NO},{l:'Best Value',v:'2.12 kg',c:NP}].map((r,i)=>(
              <div key={i} className="flex justify-between text-[10px] font-mono"><span className="text-gray-500">{r.l}</span><span style={{color:r.c}}>{r.v}</span></div>
            ))}
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Scaling} label="Design Space" color={NPK} />
          <div className="h-24">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={[{dim:'L',min:50,max:500,current:200},{dim:'W',min:50,max:400,current:150},{dim:'H',min:20,max:300,current:100},{dim:'R',min:5,max:100,current:25},{dim:'T',min:1,max:50,current:8}]}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e"/><XAxis dataKey="dim" tick={{fontSize:8,fill:'#666'}}/><YAxis tick={{fontSize:8,fill:'#666'}}/><RechartsTooltip contentStyle={{background:'#1a1a2e',border:'1px solid #333',fontSize:9,fontFamily:'monospace'}}/>
                <Bar dataKey="max" fill="#333" radius={[2,2,0,0]}/><Bar dataKey="current" fill={NP} radius={[2,2,0,0]}/>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Info} label="Parameter Info" color={NB} />
          <div className="space-y-1 text-[9px] font-mono">
            {params.map(p=>(
              <div key={p.name} className="flex items-center justify-between py-0.5 border-b border-white/[0.03]">
                <span className="text-gray-500">{p.name}</span>
                <div className="flex items-center gap-1">
                  <span className="text-gray-600">{p.min}</span>
                  <div className="w-12 h-1 bg-dark-700 rounded-full"><div className="h-1 rounded-full bg-[#a855f7]" style={{width:`${((p.value-p.min)/(p.max-p.min))*100}%`}}/></div>
                  <span className="text-gray-600">{p.max}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </GP>
    </div>
  );
}

/* ═══════════════════ TAB 12: AI CAD AGENT ═══════════════════ */

function Tab12() {
  const [chat, setChat] = useState<ChatMessage[]>([
    { id:'1', role:'ai', content:'AI CAD Agent initialized. Analyzing current assembly model... Found 8 parts with 7 constraints. Ready for design optimization queries.', timestamp: Date.now()-60000 },
    { id:'2', role:'user', content:'Analyze the current design for manufacturing feasibility.', timestamp: Date.now()-30000 },
    { id:'3', role:'ai', content:'**DFM Analysis Complete:**\n\n• Housing: Good draft angles (2°). Recommend increasing wall thickness from 3mm to 4mm for better mold flow.\n• Shaft: Tolerances within ±0.05mm achievable. Consider adding relief grooves.\n• Gears: Module 2 teeth suitable for hobbing process. Surface finish Ra 0.8 achievable.\n\n**Risk Score: 7.2/10** - Minor modifications recommended.', timestamp: Date.now()-10000 },
  ]);
  const [input, setInput] = useState('');
  const chatEndRef = useRef<HTMLDivElement>(null);

  useEffect(()=>{chatEndRef.current?.scrollIntoView({behavior:'smooth'});},[chat]);

  const send = () => {
    if(!input.trim())return;
    const userMsg: ChatMessage = { id:`u${Date.now()}`, role:'user', content:input, timestamp:Date.now() };
    setChat([...chat, userMsg]);
    setInput('');
    setTimeout(()=>{
      const responses: Record<string, string> = {
        'material': '**Material Recommendations:**\n\n1. **Housing** - AA6061-T6 (current) → Consider AZ91D Mg alloy for 35% weight reduction\n2. **Shaft** - AISI 4140 (current) → Good choice. Alternative: 4340 for higher fatigue strength\n3. **Gears** - C93200 Bronze → Excellent wear resistance. Consider case-hardened 8620 steel for higher loads',
        'weight': '**Weight Optimization Report:**\n\n• Current total: 3.51 kg\n• Optimized: 2.84 kg (-19.1%)\n• Top savings: Housing (-0.42kg), Cover plate (-0.18kg)\n• Methods: Topology optimization, wall thinning in low-stress regions',
        'cost': '**Cost Estimation:**\n\n• Raw materials: $89.50\n• Machining (estimated): $245.00\n• Assembly labor: $120.00\n• **Total per unit: $454.50**\n• At 100 units: $312.00/unit (-31%)\n• At 1000 units: $198.00/unit (-56%)',
        'alternative': '**Design Alternatives:**\n\n1. **Option A**: Welded steel frame - lighter, cheaper but less rigid\n2. **Option B**: Cast iron housing - better damping, heavier\n3. **Option C**: Carbon fiber composite - 60% weight reduction, 3x cost\n\nRecommendation: Option A for cost-sensitive, Option C for performance-critical.',
        default: `**AI Analysis:**\n\nI've analyzed your query regarding "${input}". Based on the current assembly model:\n\n• 8 parts identified with varied materials\n• Assembly complexity: Medium\n• Recommended manufacturing: CNC machining + sheet metal fabrication\n\nWould you like me to dive deeper into any specific aspect?`,
      };
      const resp = responses[input.toLowerCase().split(' ')[0]] || responses.default;
      setChat(prev=>[...prev,{id:`a${Date.now()}`,role:'ai',content:resp,timestamp:Date.now()}]);
    },1000);
  };

  const suggestions = [
    {l:'Material Analysis',icon:Beaker,c:NG},{l:'Weight Optimization',icon:Gauge,c:NB},{l:'Cost Estimation',icon:BarChart3,c:NO},
    {l:'Design Alternatives',icon:GitBranch,c:NP},{l:'DFM Check',icon:CheckCircle2,c:NPK},{l:'Thermal Analysis',icon:Flame,c:'#fbbf24'},
  ];

  return (
    <div className="flex gap-3 h-full">
      <GP className="w-60 flex-shrink-0 p-4 space-y-4 overflow-y-auto">
        <SH icon={Brain} label="AI Suggestions" color={NG} />
        <div className="space-y-1.5">
          {suggestions.map((s,i)=>(
            <button key={i} onClick={()=>setInput(s.l)} className="w-full flex items-center gap-2 px-2 py-2 rounded-lg border border-white/[0.06] hover:border-white/[0.15] transition-all text-[11px] font-mono text-gray-300 hover:bg-white/[0.03]">
              <s.icon className="w-3.5 h-3.5" style={{color:s.c}}/><span>{s.l}</span>
            </button>
          ))}
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Activity} label="Model Analysis" color={NB} />
          <div className="space-y-2">
            {[{l:'Manufacturing Score',v:'7.2/10',p:72,c:NG},{l:'Weight Efficiency',v:'81%',p:81,c:NB},{l:'Cost Rating',v:'Good',p:65,c:NO},{l:'Complexity',v:'Medium',p:50,c:NP}].map((r,i)=>(
              <div key={i}><div className="flex justify-between text-[10px] font-mono mb-0.5"><span className="text-gray-400">{r.l}</span><span style={{color:r.c}}>{r.v}</span></div>
                <div className="w-full bg-dark-700 rounded-full h-1.5"><div className="h-1.5 rounded-full transition-all" style={{width:`${r.p}%`,backgroundColor:r.c}}/></div></div>
            ))}
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Zap} label="Quick Actions" color={NO} />
          <div className="space-y-1">
            {['Run FEA Simulation','Optimize Topology','Check Tolerances','Generate Report'].map((a,i)=>(
              <CB key={i} color={['green','blue','orange','purple'][i]} size="xs" className="w-full">{a}</CB>
            ))}
          </div>
        </div>
      </GP>
      <div className="flex-1 flex flex-col gap-3">
        <div className="flex-1 rounded-xl overflow-hidden border border-white/[0.06] relative">
          <Canvas camera={{position:[4,3,4],fov:50}} style={{background:'#0a0a0f'}}>
            <ambientLight intensity={0.4}/><directionalLight position={[5,8,5]} intensity={1}/>
            <MechScene exploded={false} hl={null}/><DreiGrid infiniteGrid fadeDistance={20} fadeStrength={1} cellSize={0.5} sectionSize={2} sectionColor={NG} cellColor="#1a2a1a"/><OrbitControls makeDefault/><Environment preset="studio"/>
          </Canvas>
          <div className="absolute top-3 left-3 glass-panel px-3 py-1.5 text-[10px] font-mono text-gray-400">AI analyzing model... | 8 parts | 7 constraints</div>
        </div>
        <GP className="h-64 p-4 flex flex-col">
          <SH icon={MessageSquare} label="AI Chat" color={NG} />
          <div className="flex-1 overflow-y-auto space-y-3 mb-3">
            {chat.map(m=>(
              <div key={m.id} className={`flex ${m.role==='user'?'justify-end':'justify-start'}`}>
                <div className={`max-w-[80%] p-3 rounded-lg text-[11px] font-mono whitespace-pre-wrap ${m.role==='user'?'bg-[#00bbff]/15 text-[#00bbff] border border-[#00bbff]/20':'bg-dark-700 text-gray-300 border border-white/[0.06]'}`}>
                  {m.role==='ai'&&<div className="flex items-center gap-1 mb-1.5"><Brain className="w-3 h-3 text-[#00ff88]"/><span className="text-[9px] text-[#00ff88]">AI Agent</span></div>}
                  {m.content}
                </div>
              </div>
            ))}
            <div ref={chatEndRef}/>
          </div>
          <div className="flex gap-2">
            <input value={input} onChange={e=>setInput(e.target.value)} onKeyDown={e=>e.key==='Enter'&&send()} placeholder="Ask AI about design..." className="flex-1 bg-dark-700 border border-dark-500 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:border-[#00ff88]/50 focus:outline-none font-mono"/>
            <button onClick={send} className="px-4 py-2 bg-[#00ff88]/20 hover:bg-[#00ff88]/30 border border-[#00ff88]/30 rounded-lg text-[#00ff88] transition-all"><Send className="w-4 h-4"/></button>
          </div>
        </GP>
      </div>
      <GP className="w-52 flex-shrink-0 p-4 space-y-3 overflow-y-auto">
        <SH icon={TrendingUp} label="Optimization History" color={NP} />
        <div className="h-28"><ResponsiveContainer width="100%" height="100%"><AreaChart data={Array.from({length:20},(_,i)=>({i,weight:3.5-i*0.03+Math.random()*0.05}))}><CartesianGrid strokeDasharray="3 3" stroke="#1a1a2e"/><XAxis dataKey="i" tick={{fontSize:8,fill:'#666'}}/><YAxis tick={{fontSize:8,fill:'#666'}}/><RechartsTooltip contentStyle={{background:'#1a1a2e',border:'1px solid #333',fontSize:9}}/><Area type="monotone" dataKey="weight" stroke={NP} fill={NP} fillOpacity={0.2}/></AreaChart></ResponsiveContainer></div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={FileText} label="Report Summary" color={NB} />
          <div className="space-y-1 text-[9px] font-mono">
            {[{l:'Parts',v:'8',c:NG},{l:'Materials',v:'5 types',c:NB},{l:'Total Weight',v:'3.51 kg',c:NO},{l:'Est. Cost',v:'$454.50',c:NP},{l:'DFM Score',v:'7.2/10',c:NPK}].map((r,i)=>(
              <div key={i} className="flex justify-between"><span className="text-gray-500">{r.l}</span><span style={{color:r.c}}>{r.v}</span></div>
            ))}
          </div>
        </div>
      </GP>
    </div>
  );
}

/* ═══════════════════ TAB 13: COLLABORATIVE REVIEW ═══════════════════ */

function Tab13() {
  const [markups, setMarkups] = useState<Markup[]>(INIT_MARKUPS);
  const [issues, setIssues] = useState<Issue[]>(INIT_ISSUES);
  const [selMarkup, setSelMarkup] = useState<string|null>(null);
  const [sectionY, setSectionY] = useState(0);
  const [showSection, setShowSection] = useState(false);
  const [viewpoints] = useState<Viewpoint[]>([
    { name:'Front Overview', position:[5,3,5], target:[0,1,0], saved:true },
    { name:'Detail - Bearing', position:[2,1.5,2], target:[1,0.5,0], saved:true },
    { name:'Top Down', position:[0,8,0.01], target:[0,0,0], saved:true },
    { name:'Cross Section', position:[6,2,0], target:[0,1,0], saved:true },
  ]);
  const changeHistory = [
    { id:'ch1', date:'2026-07-14 16:00', author:'J. Chen', action:'Modified housing wall thickness 3→4mm', type:'modify' },
    { id:'ch2', date:'2026-07-14 14:30', author:'A. Kumar', action:'Added fillet weld on bracket joint', type:'add' },
    { id:'ch3', date:'2026-07-14 11:00', author:'M. Tan', action:'Deleted prototype cover plate v2', type:'delete' },
    { id:'ch4', date:'2026-07-13 16:45', author:'S. Lee', action:'Updated shaft material to 4140', type:'modify' },
    { id:'ch5', date:'2026-07-13 09:00', author:'R. Wang', action:'Created initial assembly model', type:'add' },
  ];

  return (
    <div className="flex gap-3 h-full">
      <GP className="w-56 flex-shrink-0 p-4 space-y-4 overflow-y-auto">
        <SH icon={PenTool} label="Markup Tools" color={NG} />
        <div className="grid grid-cols-2 gap-1.5">
          {[{l:'Redline',c:'#ff4444',t:'redline'},{l:'Comment',c:NO,t:'comment'},{l:'Dimension',c:NB,t:'dimension'},{l:'Note',c:NG,t:'note'}].map(m=>(
            <button key={m.t} className="flex items-center gap-1.5 px-2 py-1.5 rounded border border-white/[0.06] hover:border-white/[0.15] transition-all text-[10px] font-mono text-gray-300">
              <div className="w-2 h-2 rounded-full" style={{backgroundColor:m.c}}/>{m.l}
            </button>
          ))}
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Eye} label="Section Cut" color={NB} />
          <div className="flex items-center justify-between mb-2"><span className="text-[11px] text-gray-400">Enable</span>
            <button onClick={()=>setShowSection(!showSection)} className={`w-8 h-4 rounded-full transition-all`} style={{backgroundColor:showSection?NB:'#333'}}><div className={`w-3 h-3 rounded-full bg-white transition-transform ${showSection?'translate-x-4':'translate-x-0.5'}`}/></button></div>
          {showSection&&<NS label="Section Y" value={sectionY} min={-2} max={4} step={0.1} onChange={setSectionY} color={NB}/>}
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Bookmark} label="Viewpoints" color={NP} />
          <div className="space-y-1">
            {viewpoints.map((v,i)=>(
              <div key={i} className="flex items-center gap-2 px-2 py-1.5 rounded text-[10px] font-mono text-gray-400 hover:bg-white/[0.03] cursor-pointer">
                <Bookmark className="w-3 h-3 text-[#a855f7]"/><span className="flex-1">{v.name}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Ruler} label="Measure Overlay" color={NO} />
          <div className="space-y-1 text-[9px] font-mono">
            {[{l:'Overall Length',v:'200.0mm'},{l:'Shaft Ø',v:'30.0mm'},{l:'Bearing Seat',v:'52.0mm'},{l:'Gear OD',v:'60.0mm'}].map((d,i)=>(
              <div key={i} className="flex justify-between"><span className="text-gray-500">{d.l}</span><span className="text-[#ff8800]">{d.v}</span></div>
            ))}
          </div>
        </div>
      </GP>
      <div className="flex-1 rounded-xl overflow-hidden border border-white/[0.06] relative">
        <Canvas camera={{position:[6,4,6],fov:50}} style={{background:'#0a0a0f'}}>
          <ambientLight intensity={0.4}/><directionalLight position={[5,8,5]} intensity={1}/>
          <MechScene exploded={false} hl={null}/>
          {showSection&&<mesh position={[0,sectionY,0]}><boxGeometry args={[10,0.01,10]} /><meshBasicMaterial color={NB} transparent opacity={0.3} side={THREE.DoubleSide}/></mesh>}
          {markups.map(m=>(
            <group key={m.id} position={m.position}>
              <mesh><sphereGeometry args={[0.08,16,16]}/><meshBasicMaterial color={m.color}/></mesh>
            </group>
          ))}
          <DreiGrid infiniteGrid fadeDistance={20} fadeStrength={1} cellSize={0.5} sectionSize={2} sectionColor={NG} cellColor="#1a2a1a"/><OrbitControls makeDefault/>
        </Canvas>
        <div className="absolute top-3 left-3 glass-panel px-3 py-1.5 text-[10px] font-mono text-gray-400">Markups: {markups.length} | Section: {showSection?'ON':'OFF'} | Issues: {issues.length}</div>
      </div>
      <GP className="w-52 flex-shrink-0 p-4 space-y-3 overflow-y-auto">
        <SH icon={MessageSquare} label="Markups" color={NG} />
        <div className="space-y-1.5">
          {markups.map(m=>(
            <div key={m.id} onClick={()=>setSelMarkup(m.id)} className={`p-2 rounded-lg cursor-pointer transition-all border ${selMarkup===m.id?'border-[#00ff88]/40 bg-[#00ff88]/10':'border-white/[0.04]'}`}>
              <div className="flex items-center gap-2 mb-1"><div className="w-2 h-2 rounded-full" style={{backgroundColor:m.color}}/><span className="text-[10px] font-mono text-white capitalize">{m.type}</span></div>
              <div className="text-[9px] font-mono text-gray-400">{m.text}</div>
              <div className="text-[8px] font-mono text-gray-600 mt-1">{m.author} | {m.timestamp}</div>
            </div>
          ))}
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Flag} label="Issue Tracker" color={NO} />
          <div className="space-y-1.5">
            {issues.map(iss=>(
              <div key={iss.id} className="p-2 rounded border border-white/[0.06]">
                <div className="flex items-center justify-between mb-0.5"><span className="text-[9px] font-mono text-gray-500">{iss.id}</span><SD status={iss.status}/></div>
                <div className="text-[10px] font-mono text-white">{iss.title}</div>
                <div className="flex justify-between text-[8px] font-mono text-gray-600 mt-0.5"><span>{iss.assignee}</span><span className={iss.priority==='critical'?'text-[#ff4444]':iss.priority==='high'?'text-[#ff8800]':'text-gray-500'}>{iss.priority}</span></div>
              </div>
            ))}
          </div>
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Clock} label="Change History" color={NP} />
          <div className="space-y-2">
            {changeHistory.map(ch=>(
              <div key={ch.id} className="text-[9px] font-mono border-l-2 pl-2" style={{borderColor:ch.type==='add'?NG:ch.type==='delete'?'#ff4444':NO}}>
                <div className="text-gray-400">{ch.action}</div>
                <div className="text-gray-600">{ch.author} | {ch.date}</div>
              </div>
            ))}
          </div>
        </div>
      </GP>
    </div>
  );
}

/* ═══════════════════ TAB 14: FILE MANAGEMENT ═══════════════════ */

function Tab14() {
  const [expanded, setExpanded] = useState<Record<string, boolean>>({ Assembly_v3: true });
  const [selFile, setSelFile] = useState<string|null>('Main_Assembly');
  const [searchQuery, setSearchQuery] = useState('');

  const toggleExpand = (name: string) => setExpanded(prev=>({...prev,[name]:!prev[name]}));

  const recentFiles = [
    { name:'Main_Assembly.step', time:'2 min ago', size:'4.2 MB' },
    { name:'Housing_Prototype.iges', time:'1 hr ago', size:'1.8 MB' },
    { name:'Cover_Plate.step', time:'3 hrs ago', size:'0.6 MB' },
    { name:'Drive_Shaft.step', time:'Yesterday', size:'0.9 MB' },
  ];

  const storageUsed = 47.8;
  const storageTotal = 100;
  const versions = [
    { v:12, date:'2026-07-14 16:30', author:'J. Chen', changes:'Updated housing dimensions' },
    { v:11, date:'2026-07-14 10:15', author:'A. Kumar', changes:'Added bearing specs' },
    { v:10, date:'2026-07-13 14:45', author:'M. Tan', changes:'Gear tooth profile修正' },
    { v:9, date:'2026-07-12 09:00', author:'S. Lee', changes:'Initial shaft design' },
  ];

  const exportFormats = [
    { ext:'STL', desc:'3D Printing', icon:Box, c:NG },
    { ext:'OBJ', desc:'Universal Mesh', icon:Layers, c:NB },
    { ext:'STEP', desc:'CAD Exchange', icon:FileCode, c:NO },
    { ext:'IGES', desc:'Legacy CAD', icon:FileText, c:NP },
    { ext:'DXF', desc:'2D Drawing', icon:PenTool, c:NPK },
  ];

  const renderTree = (files: CadFile[], parentPath = '') => {
    return files.map(f => {
      const fullPath = `${parentPath}/${f.name}`;
      if (f.type === 'folder') {
        return (
          <div key={fullPath}>
            <div onClick={() => toggleExpand(f.name)} className="flex items-center gap-1.5 px-2 py-1 rounded text-[10px] font-mono text-gray-300 hover:bg-white/[0.03] cursor-pointer">
              {expanded[f.name] ? <ChevronDown className="w-3 h-3 text-gray-500" /> : <ChevronRight className="w-3 h-3 text-gray-500" />}
              <FolderOpen className="w-3 h-3 text-[#ff8800]" /><span>{f.name}</span>
              <span className="text-[8px] text-gray-600 ml-auto">{f.children?.length}</span>
            </div>
            {expanded[f.name] && f.children && <div className="pl-4">{renderTree(f.children, fullPath)}</div>}
          </div>
        );
      }
      return (
        <div key={fullPath} onClick={() => setSelFile(f.name)} className={`flex items-center gap-1.5 px-2 py-1 rounded text-[10px] font-mono cursor-pointer transition-all ${selFile === f.name ? 'bg-[#00bbff]/15 text-[#00bbff]' : 'text-gray-400 hover:bg-white/[0.03]'}`}>
          <File className="w-3 h-3 text-[#00bbff]" /><span>{f.name}{f.extension}</span>
        </div>
      );
    });
  };

  return (
    <div className="flex gap-3 h-full">
      <GP className="w-56 flex-shrink-0 p-4 space-y-4 overflow-y-auto">
        <SH icon={Folder} label="Project Files" color={NB} />
        <input value={searchQuery} onChange={e => setSearchQuery(e.target.value)} placeholder="Search files..." className="w-full bg-dark-700 border border-dark-500 rounded px-2 py-1.5 text-[11px] text-white placeholder-gray-500 font-mono focus:border-[#00bbff]/50 focus:outline-none" />
        <div className="space-y-0.5">
          {renderTree(FILE_TREE)}
        </div>
        <div className="border-t border-white/[0.06] pt-3">
          <SH icon={Upload} label="Import / Export" color={NG} />
          <div className="space-y-1.5">
            {exportFormats.map(f => (
              <button key={f.ext} className="w-full flex items-center gap-2 px-2 py-1.5 rounded border border-white/[0.06] hover:border-white/[0.15] transition-all text-[10px] font-mono text-gray-300">
                <f.icon className="w-3 h-3" style={{ color: f.c }} /><span className="flex-1">{f.ext}</span><span className="text-[8px] text-gray-600">{f.desc}</span>
              </button>
            ))}
          </div>
        </div>
      </GP>
      <div className="flex-1 flex flex-col gap-3">
        {selFile && (
          <GP className="p-4">
            <SH icon={Info} label={`File: ${selFile}`} color={NB} />
            <div className="grid grid-cols-4 gap-4">
              <div className="space-y-2">
                <div className="text-[10px] font-mono"><span className="text-gray-500">Type:</span><span className="text-white ml-1">STEP Assembly</span></div>
                <div className="text-[10px] font-mono"><span className="text-gray-500">Size:</span><span className="text-white ml-1">4.2 MB</span></div>
                <div className="text-[10px] font-mono"><span className="text-gray-500">Modified:</span><span className="text-white ml-1">2026-07-14 16:30</span></div>
              </div>
              <div className="space-y-2">
                <div className="text-[10px] font-mono"><span className="text-gray-500">Author:</span><span className="text-white ml-1">J. Chen</span></div>
                <div className="text-[10px] font-mono"><span className="text-gray-500">Version:</span><span className="text-[#00ff88] ml-1">v12</span></div>
                <div className="text-[10px] font-mono"><span className="text-gray-500">Parts:</span><span className="text-white ml-1">8</span></div>
              </div>
              <div className="space-y-2">
                <div className="text-[10px] font-mono"><span className="text-gray-500">Units:</span><span className="text-white ml-1">Metric (mm)</span></div>
                <div className="text-[10px] font-mono"><span className="text-gray-500">Tolerance:</span><span className="text-white ml-1">±0.05mm</span></div>
                <div className="text-[10px] font-mono"><span className="text-gray-500">Checksum:</span><span className="text-white ml-1">A3F2...B7</span></div>
              </div>
              <div className="flex gap-2">
                <CB color="green" size="xs" className="flex-1"><Download className="w-3 h-3 inline mr-1"/>Export</CB>
                <CB color="blue" size="xs" className="flex-1"><Copy className="w-3 h-3 inline mr-1"/>Duplicate</CB>
                <CB color="orange" size="xs" className="flex-1"><Save className="w-3 h-3 inline mr-1"/>Save</CB>
              </div>
            </div>
          </GP>
        )}
        <div className="flex-1 flex gap-3">
          <GP className="flex-1 p-4">
            <SH icon={Clock} label="Recent Files" color={NG} />
            <div className="space-y-1.5">
              {recentFiles.map((f, i) => (
                <div key={i} className="flex items-center gap-2 px-2 py-1.5 rounded text-[10px] font-mono text-gray-400 hover:bg-white/[0.03] cursor-pointer">
                  <File className="w-3 h-3 text-[#00bbff]" /><span className="flex-1">{f.name}</span><span className="text-gray-600">{f.size}</span><span className="text-gray-600">{f.time}</span>
                </div>
              ))}
            </div>
          </GP>
          <GP className="w-52 p-4 space-y-3">
            <SH icon={HardDrive} label="Storage" color={NO} />
            <div className="text-center">
              <div className="relative w-20 h-20 mx-auto">
                <svg viewBox="0 0 36 36" className="w-full h-full -rotate-90">
                  <circle cx="18" cy="18" r="15.9" fill="none" stroke="#1a1a2e" strokeWidth="3" />
                  <circle cx="18" cy="18" r="15.9" fill="none" stroke={NO} strokeWidth="3" strokeDasharray={`${(storageUsed / storageTotal) * 100} 100`} strokeLinecap="round" />
                </svg>
                <div className="absolute inset-0 flex items-center justify-center"><span className="text-sm font-mono text-white">{storageUsed}%</span></div>
              </div>
              <div className="text-[9px] text-gray-500 mt-1">{storageUsed} GB / {storageTotal} GB</div>
            </div>
            <div className="border-t border-white/[0.06] pt-3">
              <SH icon={ShieldCheck} label="Backup Status" color={NG} />
              <div className="space-y-1">
                {[{l:'Last Backup',v:'2 min ago',c:NG},{l:'Auto-backup',v:'Enabled',c:NG},{l:'Cloud Sync',v:'Active',c:NB},{l:'Encryption',v:'AES-256',c:NP}].map((r,i)=>(
                  <div key={i} className="flex justify-between text-[9px] font-mono"><span className="text-gray-500">{r.l}</span><span style={{color:r.c}}>{r.v}</span></div>
                ))}
              </div>
            </div>
            <div className="border-t border-white/[0.06] pt-3">
              <SH icon={GitBranch} label="Version History" color={NP} />
              <div className="space-y-2">
                {versions.map((v,i)=>(
                  <div key={i} className="text-[9px] font-mono border-l-2 pl-2" style={{borderColor:i===0?NG:'#333'}}>
                    <div className="flex justify-between"><span className="text-white">v{v.v}</span><span className="text-gray-600">{v.date}</span></div>
                    <div className="text-gray-400">{v.changes}</div>
                    <div className="text-gray-600">{v.author}</div>
                  </div>
                ))}
              </div>
            </div>
          </GP>
        </div>
      </div>
    </div>
  );
}

/* ═══════════════════════════════ MAIN COMPONENT ═══════════════════════════════ */

const TABS = [
  { id: 'scene', label: '3D Scene Editor', icon: Box, color: NG },
  { id: 'arch', label: 'Architecture', icon: Home, color: NB },
  { id: 'mech', label: 'Mech. Assembly', icon: Settings, color: NO },
  { id: 'render', label: 'Render Studio', icon: Palette, color: NP },
  { id: 'measure', label: 'Measurement', icon: Ruler, color: NPK },
  { id: 'anim', label: 'Animation', icon: Film, color: '#fbbf24' },
  { id: 'surface', label: 'Surface Analysis', icon: Scan, color: NG },
  { id: 'constraints', label: 'Constraints', icon: Link, color: NB },
  { id: 'sheetmetal', label: 'Sheet Metal', icon: Layers, color: NO },
  { id: 'weld', label: 'Weld Design', icon: Flame, color: NP },
  { id: 'parametric', label: 'Parametric', icon: Code, color: NPK },
  { id: 'ai', label: 'AI Agent', icon: Brain, color: '#fbbf24' },
  { id: 'review', label: 'Review', icon: MessageSquare, color: NG },
  { id: 'files', label: 'Files', icon: Folder, color: NB },
];

const TAB_COMPONENTS: Record<string, React.FC> = {
  scene: Tab1, arch: Tab2, mech: Tab3, render: Tab4, measure: Tab5, anim: Tab6,
  surface: Tab7, constraints: Tab8, sheetmetal: Tab9, weld: Tab10, parametric: Tab11,
  ai: Tab12, review: Tab13, files: Tab14,
};

export default function AutoCAD3D() {
  const [activeTab, setActiveTab] = useState('scene');
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [rightPanel, setRightPanel] = useState<'props'|'hierarchy'|'materials'|'ai'>('props');
  const [cmdHistory, setCmdHistory] = useState<string[]>(['System initialized', 'GPU acceleration: ON', 'Three.js renderer: WebGL2']);
  const ActiveComponent = TAB_COMPONENTS[activeTab] || Tab1;
  const [mousePos, setMousePos] = useState({x:0,y:0,z:0});
  const [undoStack] = useState(['Create Box_1', 'Modify Base Block', 'Add Cylinder', 'Update Material']);
  const [snapInc, setSnapInc] = useState(0.25);

  useEffect(()=>{
    const iv = setInterval(()=>{
      setMousePos({x:+(Math.random()*4-2).toFixed(2),y:+(Math.random()*3).toFixed(2),z:+(Math.random()*4-2).toFixed(2)});
    },2000);
    return ()=>clearInterval(iv);
  },[]);

  const panelTabs = [
    { id:'props' as const, label:'Properties', icon:Settings },
    { id:'hierarchy' as const, label:'Hierarchy', icon:Layers },
    { id:'materials' as const, label:'Materials', icon:Palette },
    { id:'ai' as const, label:'AI Insights', icon:Brain },
  ];

  return (
    <div className="h-screen w-screen bg-dark-900 text-white flex flex-col overflow-hidden">
      {/* Top Bar */}
      <div className="h-11 flex-shrink-0 flex items-center justify-between px-4 border-b border-white/[0.06] bg-dark-800/80 backdrop-blur-xl">
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded bg-gradient-to-br from-[#00ff88] to-[#00bbff] flex items-center justify-center">
              <Box className="w-3.5 h-3.5 text-dark-900" />
            </div>
            <span className="text-sm font-bold font-mono text-white tracking-wider">AutoCAD 3D</span>
          </div>
          <div className="h-4 w-px bg-white/[0.1]" />
          <span className="text-[10px] font-mono text-gray-500">Universal Robotics Brain v3.2</span>
          <div className="h-4 w-px bg-white/[0.1]" />
          <div className="flex gap-1">
            {[{l:'Undo',i:RotateCcw,c:'green'},{l:'Redo',i:RotateCw,c:'blue'},{l:'Save',i:Save,c:'orange'}].map(b=>(
              <CB key={b.l} color={b.c} size="xs"><b.i className="w-3 h-3 inline mr-0.5"/>{b.l}</CB>
            ))}
          </div>
        </div>
        <div className="flex items-center gap-2">
          <div className="flex items-center gap-1.5 px-2 py-1 rounded bg-dark-700/50">
            <SD status="active" /><span className="text-[10px] font-mono text-gray-400">Connected</span>
          </div>
          <div className="flex items-center gap-1.5 px-2 py-1 rounded bg-dark-700/50">
            <Cpu className="w-3 h-3 text-[#00ff88]" /><span className="text-[10px] font-mono text-gray-400">GPU: 42%</span>
          </div>
          <div className="flex items-center gap-1.5 px-2 py-1 rounded bg-dark-700/50">
            <Database className="w-3 h-3 text-[#00bbff]" /><span className="text-[10px] font-mono text-gray-400">RAM: 8.2 GB</span>
          </div>
        </div>
      </div>

      {/* Tab Bar */}
      <div className="h-9 flex-shrink-0 flex items-center gap-0.5 px-2 border-b border-white/[0.04] bg-dark-800/40 overflow-x-auto">
        {TABS.map(tab => {
          const Icon = tab.icon;
          return (
            <button key={tab.id} onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-1.5 px-3 py-1 rounded-md text-[11px] font-mono transition-all whitespace-nowrap ${activeTab === tab.id ? 'bg-white/[0.06] border border-white/[0.1]' : 'text-gray-500 hover:text-gray-300 hover:bg-white/[0.03]'}`}>
              <Icon className="w-3 h-3" style={{ color: activeTab === tab.id ? tab.color : undefined }} />
              <span style={{ color: activeTab === tab.id ? tab.color : undefined }}>{tab.label}</span>
            </button>
          );
        })}
        <div className="ml-auto flex items-center gap-1">
          <button onClick={()=>setSidebarOpen(!sidebarOpen)} className="p-1 rounded hover:bg-white/[0.06] text-gray-500 hover:text-white transition-all">
            <SidebarIcon open={sidebarOpen} />
          </button>
        </div>
      </div>

      {/* Main Content */}
      <div className="flex-1 p-3 overflow-hidden">
        <motion.div key={activeTab} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.2 }} className="h-full">
          <ActiveComponent />
        </motion.div>
      </div>

      {/* Status Bar */}
      <div className="h-7 flex-shrink-0 flex items-center justify-between px-4 border-t border-white/[0.04] bg-dark-800/60 text-[9px] font-mono text-gray-600">
        <div className="flex items-center gap-4">
          <span className="text-[#00ff88]">●</span>
          <span>Tab: {TABS.find(t=>t.id===activeTab)?.label}</span>
          <span className="text-gray-500">|</span>
          <span>Objects: {activeTab==='scene'?'5':activeTab==='mech'?'8':activeTab==='weld'?'5':'—'}</span>
          <span className="text-gray-500">|</span>
          <span>FPS: 60</span>
          <span className="text-gray-500">|</span>
          <span>Tris: 12,847</span>
          <span className="text-gray-500">|</span>
          <span>Draw Calls: 24</span>
        </div>
        <div className="flex items-center gap-4">
          <span>Snap: {snapInc}</span>
          <span className="text-gray-500">|</span>
          <span>Cursor: ({mousePos.x}, {mousePos.y}, {mousePos.z})</span>
          <span className="text-gray-500">|</span>
          <span>Units: Metric (mm)</span>
          <span className="text-gray-500">|</span>
          <span>Grid: ON</span>
          <span className="text-gray-500">|</span>
          <span className="text-[#00ff88]">Ready</span>
        </div>
      </div>
    </div>
  );
}

function SidebarIcon({ open }: { open: boolean }) {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5">
      <rect x="1" y="2" width="14" height="12" rx="1.5" />
      {open ? <line x1="10.5" y1="2" x2="10.5" y2="14" /> : <line x1="13" y1="2" x2="13" y2="14" strokeDasharray="2 2" />}
    </svg>
  );
}

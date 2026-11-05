import React, { useRef, useMemo, useEffect, useState, Suspense } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import * as THREE from 'three';
import IndustryLivePulse from './IndustryLivePulse';
import IndustryFeaturesPanel from './IndustryFeaturesPanel';

// ──────────────────────────────────────────────────────────────────────
// NEON palette shared across scenes
// ──────────────────────────────────────────────────────────────────────
const NEON = ['#00ff88', '#00bbff', '#ff8800', '#a855f7', '#ff3366', '#00ffff', '#ffd000'];

// ──────────────────────────────────────────────────────────────────────
// 3D SCENE VARIANTS — one per vertical
// ──────────────────────────────────────────────────────────────────────

// 1) Governance: Holographic Wireframe Grid (icosahedron + edge particles)
export function GovernanceScene({ themeColor }: { themeColor: string }) {
  const groupRef = useRef<THREE.Group>(null);
  useFrame((s, delta) => {
    if (groupRef.current) {
      groupRef.current.rotation.y += delta * 0.2;
      groupRef.current.rotation.x += delta * 0.08;
    }
  });
  const edges = useMemo(() => new THREE.EdgesGeometry(new THREE.IcosahedronGeometry(1.6, 1)), []);
  return (
    <group ref={groupRef}>
      <lineSegments>
        <primitive object={edges} attach="geometry" />
        <lineBasicMaterial color={themeColor} transparent opacity={0.7} />
      </lineSegments>
      <mesh>
        <sphereGeometry args={[1.65, 24, 24]} />
        <meshBasicMaterial color={themeColor} transparent opacity={0.03} wireframe />
      </mesh>
      <Nodes count={50} radius={2.4} color={themeColor} />
    </group>
  );
}

// 2) Engineering: Generative CAD Blocks (extruding wireframe city)
export function EngineeringScene({ themeColor }: { themeColor: string }) {
  const ref = useRef<THREE.InstancedMesh>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const count = 80;
  useFrame((s) => {
    if (!ref.current) return;
    const t = s.clock.elapsedTime;      for (let i = 0; i < count; i++) {
      const x = ((i * 53) % count) / count * 20 - 10;
      const z = ((i * 97) % count) / count * 20 - 10;
      const h = (Math.sin(t * 0.6 + i * 0.3) + 1.3) * 0.6;
      dummy.position.set(x, h * 0.5, z);
      dummy.scale.set(0.4, h, 0.4);
      dummy.rotation.y = i * 0.4;
      dummy.updateMatrix();
      ref.current.setMatrixAt(i, dummy.matrix);
    }
    ref.current.instanceMatrix.needsUpdate = true;
  });
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, count]}>
      <boxGeometry args={[1, 1, 1]} />
      <meshStandardMaterial color={themeColor} emissive={themeColor} emissiveIntensity={0.6} wireframe />
    </instancedMesh>
  );
}

// 3) Skills Registry: Constellation nodes connected with lines
export function SkillsScene({ themeColor }: { themeColor: string }) {
  const ref = useRef<THREE.Points>(null);
  const positions = useMemo(() => {
    const arr = new Float32Array(110 * 3);
    for (let i = 0; i < 110; i++) {
      arr[i * 3] = (Math.random() - 0.5) * 10;
      arr[i * 3 + 1] = (Math.random() - 0.5) * 6;
      arr[i * 3 + 2] = (Math.random() - 0.5) * 10;
    }
    return arr;
  }, []);
  useFrame((s, delta) => {
    if (ref.current) {
      ref.current.rotation.y += delta * 0.1;
      ref.current.rotation.x += delta * 0.04;
    }
  });
  return (
    <points ref={ref}><bufferGeometry>
          <bufferAttribute attach="attributes-position" count={110} array={positions} itemSize={3} />
        </bufferGeometry>
        <pointsMaterial color={themeColor} size={0.08} sizeAttenuation transparent opacity={0.7} />
    </points>
  );
}

// 4) Hospitality: Warm tessellation (floating hexagonal prisms)
export function HospitalityScene({ themeColor }: { themeColor: string }) {
  const ref = useRef<THREE.InstancedMesh>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const count = 28;
  useFrame((s) => {
    if (!ref.current) return;
    const t = s.clock.elapsedTime;
    for (let i = 0; i < count; i++) {
      const angle = (i / count) * Math.PI * 2;
      const r = 3 + Math.sin(t + i * 0.1) * 0.5;
      const y = Math.sin(t * 0.5 + i * 0.2) * 1.5;
      dummy.position.set(Math.cos(angle) * r, y, Math.sin(angle) * r);
      dummy.rotation.set(t * 0.4 + i, t * 0.3 + i * 0.5, 0);
      dummy.scale.setScalar(0.35 + Math.sin(t + i) * 0.1);
      dummy.updateMatrix();
      ref.current.setMatrixAt(i, dummy.matrix);
    }
    ref.current.instanceMatrix.needsUpdate = true;
  });
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, count]}>
      <cylinderGeometry args={[1, 1, 0.4, 6]} />
      <meshStandardMaterial color={themeColor} emissive={themeColor} emissiveIntensity={0.5} metalness={0.7} roughness={0.3} />
    </instancedMesh>
  );
}

// 5) Aerospace: Orbital ring array (multiple rings + satellites)
export function AerospaceScene({ themeColor }: { themeColor: string }) {
  const ref = useRef<THREE.Group>(null);
  useFrame((s, delta) => {
    if (ref.current) ref.current.rotation.z += delta * 0.15;
  });
  return (
    <group ref={ref} rotation={[Math.PI / 2.5, 0, 0]}>
      {[2.0, 2.8, 3.6].map((r, i) => (
        <mesh key={i} rotation={[0, 0, i * 0.3]}>
          <torusGeometry args={[r, 0.02, 8, 80]} />
          <meshStandardMaterial color={themeColor} emissive={themeColor} emissiveIntensity={0.7} />
        </mesh>
      ))}
      {Array.from({ length: 6 }).map((_, i) => {
        const angle = (i / 6) * Math.PI * 2;
        const r = 2.0 + (i % 3) * 0.6;
        return (
          <mesh key={i} position={[Math.cos(angle) * r, Math.sin(angle) * r, 0]}>
            <boxGeometry args={[0.15, 0.15, 0.4]} />
            <meshStandardMaterial color={themeColor} emissive={themeColor} emissiveIntensity={0.9} />
          </mesh>
        );
      })}
      <mesh>
        <sphereGeometry args={[0.6, 32, 32]} />
        <meshStandardMaterial color={themeColor} emissive={themeColor} emissiveIntensity={0.6} metalness={0.8} roughness={0.2} />
      </mesh>
    </group>
  );
}

// 6) Biotech: Double Helix particle sim
export function BiotechScene({ themeColor }: { themeColor: string }) {
  const ref = useRef<THREE.InstancedMesh>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const count = 90;
  useFrame((s) => {
    if (!ref.current) return;
    const t = s.clock.elapsedTime * 0.6;
    for (let i = 0; i < count; i++) {
      const y = (i / count) * 14 - 7;
      const phase = i % 2 === 0 ? 0 : Math.PI;
      const x = Math.sin(y * 0.8 + t) * 2.2;
      const z = Math.cos(y * 0.8 + t + phase) * 2.2;
      dummy.position.set(x, y, z);
      dummy.scale.setScalar(0.12);
      dummy.updateMatrix();
      ref.current.setMatrixAt(i, dummy.matrix);
    }
    ref.current.instanceMatrix.needsUpdate = true;
  });
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, count]}>
      <sphereGeometry args={[1, 8, 8]} />
      <meshStandardMaterial color={themeColor} emissive={themeColor} emissiveIntensity={0.7} />
    </instancedMesh>
  );
}

// 7) Hospital: Pulsing network graph (core sphere + orbiting nodes)
export function HospitalScene({ themeColor }: { themeColor: string }) {
  const coreRef = useRef<THREE.Mesh>(null);
  const orbitRef = useRef<THREE.Group>(null);
  useFrame((s, delta) => {
    if (coreRef.current) {
      const k = 1 + Math.sin(s.clock.elapsedTime * 2) * 0.05;
      coreRef.current.scale.setScalar(k);
    }
    if (orbitRef.current) orbitRef.current.rotation.y += delta * 0.4;
  });
  return (
    <group>
      <mesh ref={coreRef}>
        <sphereGeometry args={[1.2, 32, 32]} />
        <meshStandardMaterial color={themeColor} emissive={themeColor} emissiveIntensity={0.6} metalness={0.4} roughness={0.3} transparent opacity={0.95} />
      </mesh>
      <group ref={orbitRef}>
        {Array.from({ length: 8 }).map((_, i) => {
          const angle = (i / 8) * Math.PI * 2;
          const r = 2.4;
          return (
            <group key={i} rotation={[0, angle, 0]}>
              <mesh position={[r, 0, 0]}>
                <sphereGeometry args={[0.18, 16, 16]} />
                <meshStandardMaterial color={themeColor} emissive={themeColor} emissiveIntensity={1} />
              </mesh>
            </group>
          );
        })}
      </group>
      <Nodes count={30} radius={3.6} color={themeColor} />
    </group>
  );
}

// 8) CSuite: Golden Monolith (high-metalness octahedron + particles)
export function CSuiteScene({ themeColor }: { themeColor: string }) {
  const ref = useRef<THREE.Mesh>(null);
  const partRef = useRef<THREE.Points>(null);
  const particles = useMemo(() => {
    const arr = new Float32Array(80 * 3);
    for (let i = 0; i < 80; i++) {
      arr[i * 3] = (Math.random() - 0.5) * 8;
      arr[i * 3 + 1] = (Math.random() - 0.5) * 8;
      arr[i * 3 + 2] = (Math.random() - 0.5) * 8;
    }
    return arr;
  }, []);
  useFrame((s, delta) => {
    if (ref.current) {
      ref.current.rotation.y += delta * 0.3;
      ref.current.rotation.x += delta * 0.1;
    }
    if (partRef.current) partRef.current.rotation.y -= delta * 0.05;
  });
  return (
    <group>
      <mesh ref={ref}>
        <octahedronGeometry args={[1.7, 0]} />
        <meshStandardMaterial color={themeColor} emissive={themeColor} emissiveIntensity={0.4} metalness={0.95} roughness={0.15} />
      </mesh>
      <points ref={partRef}>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" count={80} array={particles} itemSize={3} />
        </bufferGeometry>
        <pointsMaterial color={themeColor} size={0.05} sizeAttenuation transparent opacity={0.55} />
      </points>
    </group>
  );
}

// 9) MasterCatalog: Infinite data matrix (instanced grid of boxes)
export function MasterCatalogScene({ themeColor }: { themeColor: string }) {
  const ref = useRef<THREE.InstancedMesh>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const cols = 12;
  const count = cols * cols;
  useFrame((s) => {
    if (!ref.current) return;
    const t = s.clock.elapsedTime;
    for (let i = 0; i < count; i++) {
      const x = (i % cols) - cols / 2;
      const z = Math.floor(i / cols) - cols / 2;
      const wave = (Math.sin(t * 0.5 + (x + z) * 0.4) + 1) / 2;
      dummy.position.set(x * 0.5, -2 + wave * 4, z * 0.5);
      dummy.scale.setScalar(0.15 + wave * 0.15);
      dummy.updateMatrix();
      ref.current.setMatrixAt(i, dummy.matrix);
    }
    ref.current.instanceMatrix.needsUpdate = true;
  });
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, count]}>
      <boxGeometry args={[1, 1, 1]} />
      <meshStandardMaterial color={themeColor} emissive={themeColor} emissiveIntensity={0.7} />
    </instancedMesh>
  );
}

// Helper: floating nodes around a center
function Nodes({ count, radius, color }: { count: number; radius: number; color: string }) {
  const ref = useRef<THREE.Points>(null);
  const positions = useMemo(() => {
    const arr = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      arr[i * 3] = (Math.random() - 0.5) * radius * 2;
      arr[i * 3 + 1] = (Math.random() - 0.5) * radius * 1.4;
      arr[i * 3 + 2] = (Math.random() - 0.5) * radius * 2;
    }
    return arr;
  }, [count, radius]);
  useFrame((s, delta) => {
    if (ref.current) {
      ref.current.rotation.y += delta * 0.05;
      ref.current.rotation.x += delta * 0.02;
    }
  });
  return (
    <points ref={ref}>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" count={count} array={positions} itemSize={3} />
      </bufferGeometry>
      <pointsMaterial color={color} size={0.06} sizeAttenuation transparent opacity={0.7} />
    </points>
  );
}

// ──────────────────────────────────────────────────────────────────────
// 2D Canvas Background — Radar / Topo Grid w/ Mouse Light
// ──────────────────────────────────────────────────────────────────────
export function FlowCanvas2D({ themeColor = '#00ff88' }: { themeColor?: string }) {
  const ref = useRef<HTMLCanvasElement>(null);
  const mouseRef = useRef({ x: -100, y: -100 });

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const dpr = window.devicePixelRatio || 1;
    const resize = () => {
      canvas.width = canvas.clientWidth * dpr;
      canvas.height = canvas.clientHeight * dpr;
    };
    resize();
    window.addEventListener('resize', resize);

    const handleMouse = (e: MouseEvent) => {
      const r = canvas.getBoundingClientRect();
      mouseRef.current = { x: e.clientX - r.left, y: e.clientY - r.top };
    };
    window.addEventListener('mousemove', handleMouse);

    let raf = 0;
    const packets: { x: number; y: number; tx: number; ty: number; t: number }[] = [];

    const loop = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);        const step = 90 * dpr;
      const w = canvas.width;
      const h = canvas.height;

      // Grid lines
      ctx.strokeStyle = `${themeColor}10`;
      ctx.lineWidth = 1;
      for (let x = 0; x < w; x += step) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, h);
        ctx.stroke();
      }
      for (let y = 0; y < h; y += step) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
        ctx.stroke();
      }

      // Mouse highlight radial
      const m = mouseRef.current;
      if (m.x >= 0) {
        const grd = ctx.createRadialGradient(m.x * dpr, m.y * dpr, 0, m.x * dpr, m.y * dpr, 90 * dpr);
        grd.addColorStop(0, `${themeColor}55`);
        grd.addColorStop(1, `${themeColor}00`);
        ctx.fillStyle = grd;
        ctx.fillRect(0, 0, w, h);
      }

      // Data packets
      if (Math.random() < 0.012) {
        packets.push({
          x: Math.random() * w,
          y: Math.random() * h,
          tx: Math.random() * w,
          ty: Math.random() * h,
          t: 0,
        });
      }
      for (let i = packets.length - 1; i >= 0; i--) {
        const p = packets[i];
        p.t += 0.005;
        const cur = { x: p.x + (p.tx - p.x) * p.t, y: p.y + (p.ty - p.y) * p.t };
        ctx.fillStyle = themeColor;
        ctx.fillRect(cur.x - 1.5, cur.y - 1.5, 3, 3);
        if (p.t >= 1) packets.splice(i, 1);
      }
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener('resize', resize);
      window.removeEventListener('mousemove', handleMouse);
    };
  }, [themeColor]);

  return <canvas ref={ref} style={{ width: '100%', height: '100%', display: 'block' }} />;
}

// ──────────────────────────────────────────────────────────────────────
// Animated SVG Decorations (corner brackets, hex grid accents)
// ──────────────────────────────────────────────────────────────────────
function CornerBracket({ color, pos }: { color: string; pos: 'tl' | 'tr' | 'bl' | 'br' }) {
  const map = {
    tl: { x1: 0, y1: 20, x2: 0, y2: 0, x3: 20, y3: 0 },
    tr: { x1: '100%', y1: 20, x2: '100%', y2: 0, x3: 'calc(100% - 20px)', y3: 0 },
    bl: { x1: 0, y1: 'calc(100% - 20px)', x2: 0, y2: '100%', x3: 20, y3: '100%' },
    br: { x1: '100%', y1: 'calc(100% - 20px)', x2: '100%', y2: '100%', x3: 'calc(100% - 20px)', y3: '100%' },
  } as const;
  const m = map[pos];
  return (
    <svg style={{ position: 'absolute', inset: 0, pointerEvents: 'none', overflow: 'visible' }} width="100%" height="100%">
      <polyline
        points={`${m.x1},${m.y1} ${m.x2},${m.y2} ${m.x3},${m.y3}`}
        fill="none"
        stroke={color}
        strokeWidth={2}
        strokeOpacity={0.55}
      />
    </svg>
  );
}

// ──────────────────────────────────────────────────────────────────────
// The Shell — composes 3D + 2D + animated HUD + feature catalog
// ──────────────────────────────────────────────────────────────────────
export interface IndustryPageShellProps {
  industryId: string;
  industryLabel?: string;
  themeColor: string;
  title: string;
  subtitle?: string;
  Scene3D: React.ComponentType<{ themeColor: string }>;
  children: React.ReactNode;
  agentCount?: number;
  proposalCount?: number;
}

export default function IndustryPageShell({
  industryId,
  industryLabel,
  themeColor,
  title,
  subtitle,
  Scene3D,
  children,
  agentCount,
  proposalCount,
}: IndustryPageShellProps) {
  const label = industryLabel || industryId.replace(/_/g, ' ');

  return (
    <div
      style={{
        position: 'relative',
        width: '100%',
        minHeight: 'calc(100vh - 80px)',
        color: '#e5e7eb',
        fontFamily: 'Inter, system-ui',
        overflow: 'hidden',
        borderRadius: 16,
      }}
    >
      {/* LAYER 1: 2D animated canvas background — subtle */}
      <div style={{ position: 'absolute', inset: 0, opacity: 0.10, pointerEvents: 'none' }}>
        <FlowCanvas2D themeColor={themeColor} />
      </div>

      {/* LAYER 2: 3D Three.js scene — pushed back (smaller on screen) */}
      <div style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}>
        <Canvas dpr={[0.6, 1]} camera={{ position: [0, 0, 16], fov: 42 }} gl={{ alpha: true, antialias: true, powerPreference: 'low-power' }}>
          <ambientLight intensity={0.55} />
          <directionalLight position={[5, 5, 5]} intensity={0.8} />
          <directionalLight position={[-5, -3, -3]} intensity={0.4} color={themeColor} />
          <Suspense fallback={null}>
            <Scene3D themeColor={themeColor} />
          </Suspense>
        </Canvas>
      </div>

      {/* LAYER 3: Floating HUD content */}
      <div style={{ position: 'relative', zIndex: 5, padding: '20px 24px', display: 'flex', flexDirection: 'column', gap: 14 }}>
        {/* HEADER */}
        <motion.div
          initial={{ y: -16, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          transition={{ duration: 0.5 }}
          style={{
            display: 'flex',
            alignItems: 'flex-start',
            justifyContent: 'space-between',
            flexWrap: 'wrap',
            gap: 12,
            position: 'relative',
          }}
        >
          <div style={{ position: 'relative', padding: '10px 16px', flex: '1 1 380px' }}>
            <CornerBracket color={themeColor} pos="tl" />
            <CornerBracket color={themeColor} pos="tr" />
            <div style={{ fontSize: 10, color: themeColor, fontFamily: 'monospace', letterSpacing: 2, textTransform: 'uppercase', marginBottom: 4 }}>
              {label} · 5D Realtime
            </div>
            <h1
              style={{
                margin: 0,
                fontSize: 26,
                color: '#fff',
                fontWeight: 700,
                letterSpacing: -0.5,
                textShadow: `0 0 30px ${themeColor}55`,
              }}
            >
              {title}
            </h1>
            {subtitle && (
              <div style={{ fontSize: 11, color: '#888', fontFamily: 'monospace', marginTop: 6 }}>
                {subtitle}
              </div>
            )}
          </div>
          <div style={{ position: 'relative', padding: '10px 16px' }}>
            <CornerBracket color={themeColor} pos="tr" />
            <CornerBracket color={themeColor} pos="br" />
            <IndustryLivePulse industry={industryId} variant="banner" agentCount={agentCount} proposalCount={proposalCount} />
          </div>
        </motion.div>

        {/* ASYMMETRIC CONTENT — children passed by page (full width, agent rail floats bottom-right) */}
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.15 }}
          style={{ position: 'relative', minWidth: 0, paddingBottom: 280 }}
        >
          {children}
          {/* Floating agent rail — anchored bottom-right of content, doesn't overlap top KPI rows */}
          <motion.div
            initial={{ opacity: 0, x: 24 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.5, delay: 0.45 }}
            style={{
              position: 'absolute',
              bottom: 0,
              right: 0,
              width: 240,
              pointerEvents: 'auto',
              zIndex: 10,
            }}
          >
            <div style={{ position: 'relative' }}>
              <CornerBracket color={themeColor} pos="br" />
              <div
                style={{
                  background: 'rgba(15,18,32,0.78)',
                  backdropFilter: 'blur(18px)',
                  border: `1px solid ${themeColor}55`,
                  borderRadius: 14,
                  padding: 10,
                  boxShadow: `0 0 30px ${themeColor}22`,
                }}
              >
                <div style={{ fontSize: 10, color: themeColor, fontFamily: 'monospace', marginBottom: 6, letterSpacing: 1 }}>
                  ▌ AGENT RAIL · LIVE
                </div>
                <ShellAgentRail themeColor={themeColor} industryId={industryId} />
              </div>
            </div>
          </motion.div>
        </motion.div>

        {/* FEATURE CATALOG — bottom */}
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.3 }}
        >
          <IndustryFeaturesPanel industry={industryId} industryLabel={label} accentColor={themeColor} />
        </motion.div>
      </div>
    </div>
  );
}

// ──────────────────────────────────────────────────────────────────────
// Compact agent rail embedded inside the shell (besides LiveAgentRail
// already in the Layout). Shows domain-relevant agents + proposals.
// ──────────────────────────────────────────────────────────────────────
function ShellAgentRail({ themeColor, industryId }: { themeColor: string; industryId: string }) {
  // Deterministic synthetic data derived from industryId so the rail doesn't change every render
  const seed = useMemo(() => {
    let h = 0;
    for (let i = 0; i < industryId.length; i++) h = (h * 31 + industryId.charCodeAt(i)) >>> 0;
    return h;
  }, [industryId]);
  const agents = useMemo(() => {
    const types = ['planner', 'analyst', 'critic', 'executor', 'observer', 'researcher', 'optimizer'];
    return Array.from({ length: 6 }).map((_, i) => {
      const r = ((seed >> (i * 4)) & 0xff) / 255;
      return {
        name: `${types[i % types.length]}-${((seed + i * 7) >>> 0).toString(36).slice(0, 4)}`,
        score: 0.78 + r * 0.21,
        active: r > 0.4,
      };
    });
  }, [seed]);
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
      {agents.map((a, i) => (
        <motion.div
          key={a.name}
          initial={{ opacity: 0, x: -8 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ delay: 0.4 + i * 0.05 }}
          style={{
            display: 'grid',
            gridTemplateColumns: '1fr auto',
            alignItems: 'center',
            background: 'rgba(0,0,0,0.4)',
            borderLeft: `3px solid ${a.active ? themeColor : '#444'}`,
            borderRadius: 4,
            padding: '6px 10px',
            fontFamily: 'monospace',
            fontSize: 10,
          }}
        >
          <span style={{ color: a.active ? themeColor : '#888' }}>{a.name}</span>
          <span style={{ color: NEON[i % NEON.length], fontWeight: 700 }}>
            {(a.score * 100).toFixed(0)}%
          </span>
        </motion.div>
      ))}
    </div>
  );
}

// ──────────────────────────────────────────────────────────────────────
// Scene registry — exported for easy import by pages
// ──────────────────────────────────────────────────────────────────────
export const SCENE_REGISTRY = {
  governance: GovernanceScene,
  engineering: EngineeringScene,
  skills: SkillsScene,
  skills_registry: SkillsScene,
  hospitality: HospitalityScene,
  aerospace: AerospaceScene,
  biotech: BiotechScene,
  hospital: HospitalScene,
  csuite: CSuiteScene,
  features_catalog: MasterCatalogScene,
  master_catalog: MasterCatalogScene,
} as const;
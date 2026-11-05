// ──────────────────────────────────────────────────────────────────────
// AI HUB SCENES — 14 unique mini 3D scenes, one per topic.
// All scenes honor the shrunk-perf budget: ≤100 instances, small Float32Arrays,
// mesh wireframe + emissive materials, no textures.
// ──────────────────────────────────────────────────────────────────────
import React, { useRef, useMemo } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';

const NEON = ['#00ff88', '#00bbff', '#a855f7', '#ffd000', '#ff8800', '#ff3366'];

// 1. AI — pulsing sphere + neural dendrite lines
export function AIScene({ color }: { color: string }) {
  const core = useRef<THREE.Mesh>(null);
  const lines = useRef<THREE.LineSegments>(null);
  const linePositions = useMemo(() => {
    const arr = new Float32Array(60 * 2 * 3); // 60 line segments
    for (let i = 0; i < 60; i++) {
      const r = 1.6 + Math.random() * 0.6;
      const theta = Math.random() * Math.PI * 2;
      const phi = Math.random() * Math.PI;
      arr[i * 6 + 0] = 0; arr[i * 6 + 1] = 0; arr[i * 6 + 2] = 0;
      arr[i * 6 + 3] = r * Math.sin(phi) * Math.cos(theta);
      arr[i * 6 + 4] = r * Math.sin(phi) * Math.sin(theta);
      arr[i * 6 + 5] = r * Math.cos(phi);
    }
    return arr;
  }, []);
  useFrame((s) => {
    if (core.current) core.current.scale.setScalar(1 + Math.sin(s.clock.elapsedTime * 2) * 0.05);
    if (lines.current) lines.current.rotation.y = s.clock.elapsedTime * 0.1;
  });
  return (
    <>
      <mesh ref={core}>
        <sphereGeometry args={[1.2, 24, 24]} />
        <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.5} wireframe />
      </mesh>
      <lineSegments ref={lines}>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" count={120} array={linePositions} itemSize={3} />
        </bufferGeometry>
        <lineBasicMaterial color={color} transparent opacity={0.55} />
      </lineSegments>
    </>
  );
}

// 2. Agentic AI — Sense → Plan → Act triangle with traveling particle
export function AgenticScene({ color }: { color: string }) {
  const particle = useRef<THREE.Mesh>(null);
  const radius = 2.0;
  useFrame((s) => {
    if (!particle.current) return;
    const t = (s.clock.elapsedTime * 0.4) % 3;
    const angles = [Math.PI / 2, Math.PI / 2 - (2 * Math.PI) / 3, Math.PI / 2 - (4 * Math.PI) / 3];
    const seg = Math.floor(t);
    const f = t - seg;
    const a = angles[seg], b = angles[(seg + 1) % 3];
    const angle = a + (b - a) * f;
    particle.current.position.set(Math.cos(angle) * radius, Math.sin(angle) * radius, 0);
  });
  return (
    <group>
      {[0, 1, 2].map((i) => {
        const a = (Math.PI / 2) - (i * 2 * Math.PI) / 3;
        return (
          <mesh key={i} position={[Math.cos(a) * radius, Math.sin(a) * radius, 0]}>
            <icosahedronGeometry args={[0.4, 0]} />
            <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.7} wireframe />
          </mesh>
        );
      })}
      <mesh ref={particle}>
        <sphereGeometry args={[0.2, 12, 12]} />
        <meshStandardMaterial color="#ffffff" emissive="#ffffff" emissiveIntensity={1} />
      </mesh>
    </group>
  );
}

// 3. Claude — stacked translucent thinking-block planes
export function ClaudeScene({ color }: { color: string }) {
  const group = useRef<THREE.Group>(null);
  useFrame((s, delta) => { if (group.current) group.current.rotation.y += delta * 0.2; });
  return (
    <group ref={group}>
      {Array.from({ length: 7 }).map((_, i) => (
        <mesh key={i} position={[0, i * 0.32 - 1.0, 0]} rotation={[0, i * 0.18, 0]}>
          <boxGeometry args={[1.6 - i * 0.07, 0.05, 1.2 - i * 0.05]} />
          <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.4 - i * 0.04} transparent opacity={0.85 - i * 0.08} />
        </mesh>
      ))}
    </group>
  );
}

// 4. Vector DB — instanced cubes clustering around a hypersphere
export function VectorDBScene({ color }: { color: string }) {
  const ref = useRef<THREE.InstancedMesh>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const count = 70;
  useFrame((s) => {
    if (!ref.current) return;
    const t = s.clock.elapsedTime * 0.4;
    for (let i = 0; i < count; i++) {
      const phi = Math.acos(2 * ((i * 31 + t * 5) % 100) / 100 - 1);
      const theta = (2 * Math.PI * (i * 17 + t * 3)) / 100;
      const r = 2.4 + 0.3 * Math.sin(t + i);
      dummy.position.set(r * Math.sin(phi) * Math.cos(theta), r * Math.sin(phi) * Math.sin(theta), r * Math.cos(phi));
      dummy.scale.setScalar(0.12 + (i % 3) * 0.04);
      dummy.rotation.set(t + i, t * 0.6 + i, 0);
      dummy.updateMatrix();
      ref.current.setMatrixAt(i, dummy.matrix);
    }
    ref.current.instanceMatrix.needsUpdate = true;
  });
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, count]}>
      <boxGeometry args={[1, 1, 1]} />
      <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.6} wireframe />
    </instancedMesh>
  );
}

// 5. MCP — central mesh + ring of "tool" cubes around it
export function MCPScene({ color }: { color: string }) {
  const ring = useRef<THREE.Group>(null);
  const ringRadius = 2.7;
  const toolCount = 8;
  useFrame((s, delta) => { if (ring.current) ring.current.rotation.z += delta * 0.4; });
  return (
    <group>
      <mesh>
        <icosahedronGeometry args={[0.9, 0]} />
        <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.6} wireframe />
      </mesh>
      <group ref={ring}>
        {Array.from({ length: toolCount }).map((_, i) => {
          const angle = (i / toolCount) * Math.PI * 2;
          return (
            <group key={i} rotation={[0, 0, angle]}>
              <mesh position={[ringRadius, 0, 0]}>
                <boxGeometry args={[0.35, 0.35, 0.35]} />
                <meshStandardMaterial color={NEON[i % NEON.length]} emissive={NEON[i % NEON.length]} emissiveIntensity={0.7} wireframe />
              </mesh>
              <line>
                <bufferGeometry>
                  <bufferAttribute attach="attributes-position" count={2} array={new Float32Array([0, 0, 0, ringRadius - 0.2, 0, 0])} itemSize={3} />
                </bufferGeometry>
                <lineBasicMaterial color={color} transparent opacity={0.4} />
              </line>
            </group>
          );
        })}
      </group>
    </group>
  );
}

// 6. LangChain — three chained torus links + traveling token sphere
export function LangChainScene({ color }: { color: string }) {
  const token = useRef<THREE.Mesh>(null);
  useFrame((s) => {
    if (!token.current) return;
    const t = (s.clock.elapsedTime * 0.6) % 6;
    token.current.position.set(t - 3, 0, 0);
  });
  return (
    <group rotation={[0, 0, 0]}>
      {[-3, 0, 3].map((x, i) => (
        <mesh key={i} position={[x, 0, 0]} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[0.7, 0.22, 8, 24]} />
          <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.5} metalness={0.6} roughness={0.3} />
        </mesh>
      ))}
      <mesh ref={token}>
        <sphereGeometry args={[0.22, 12, 12]} />
        <meshStandardMaterial color="#ffffff" emissive="#ffffff" emissiveIntensity={1} />
      </mesh>
    </group>
  );
}

// 7. LangGraph — DAG nodes + glowing pulse along edges
export function LangGraphScene({ color }: { color: string }) {
  const pulse = useRef<THREE.Mesh>(null);
  const nodes = useMemo(() => [
    { x: -2.4, y: 1.5 }, { x: -0.8, y: 1.5 }, { x: 0.8, y: 1.5 }, { x: 2.4, y: 1.5 },
    { x: -1.6, y: 0 }, { x: 0, y: 0 }, { x: 1.6, y: 0 },
    { x: 0, y: -1.5 },
  ], []);
  const edges = useMemo(() => [
    [0, 1], [1, 2], [2, 3], [0, 4], [1, 4], [1, 5], [2, 5], [2, 6], [3, 6],
    [4, 7], [5, 7], [6, 7],
  ], []);
  useFrame((s) => {
    if (!pulse.current) return;
    const edge = edges[Math.floor(s.clock.elapsedTime * 1.5) % edges.length];
    const a = nodes[edge[0]], b = nodes[edge[1]];
    const phase = (s.clock.elapsedTime * 1.5) % 1;
    pulse.current.position.set(a.x + (b.x - a.x) * phase, a.y + (b.y - a.y) * phase, 0);
  });
  return (
    <group>
      {edges.map(([a, b], i) => {
        const A = nodes[a], B = nodes[b];
        return (
          <line key={i}>
            <bufferGeometry>
              <bufferAttribute attach="attributes-position" count={2} array={new Float32Array([A.x, A.y, 0, B.x, B.y, 0])} itemSize={3} />
            </bufferGeometry>
            <lineBasicMaterial color={color} transparent opacity={0.35} />
          </line>
        );
      })}
      {nodes.map((n, i) => (
        <mesh key={i} position={[n.x, n.y, 0]}>
          <sphereGeometry args={[0.25, 12, 12]} />
          <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.5} wireframe />
        </mesh>
      ))}
      <mesh ref={pulse}>
        <sphereGeometry args={[0.18, 10, 10]} />
        <meshStandardMaterial color="#ffffff" emissive="#ffffff" emissiveIntensity={1} />
      </mesh>
    </group>
  );
}

// 8. Prompting — token-like cubes streaming toward a central funnel (LLM)
export function PromptingScene({ color }: { color: string }) {
  const ref = useRef<THREE.InstancedMesh>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const count = 60;
  useFrame((s) => {
    if (!ref.current) return;
    const t = s.clock.elapsedTime;
    for (let i = 0; i < count; i++) {
      const phase = ((t * 0.5 + i * 0.13) % 1);
      const angle = (i / count) * Math.PI * 2;
      const r = 0.4 + phase * 3;
      dummy.position.set(Math.cos(angle) * r * 0.4, (phase - 0.5) * 3.0, Math.sin(angle) * r * 0.4);
      dummy.scale.setScalar(0.16 * (1 - phase * 0.5));
      dummy.updateMatrix();
      ref.current.setMatrixAt(i, dummy.matrix);
    }
    ref.current.instanceMatrix.needsUpdate = true;
  });
  return (
    <>
      <instancedMesh ref={ref} args={[undefined, undefined, count]}>
        <boxGeometry args={[1, 1, 1]} />
        <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.6} />
      </instancedMesh>
      {/* central LLM cube (funnel target) */}
      <mesh>
        <icosahedronGeometry args={[0.45, 0]} />
        <meshStandardMaterial color="#ffffff" emissive={color} emissiveIntensity={0.7} wireframe />
      </mesh>
    </>
  );
}

// 9. RAG — outer document cubes being drawn inward to central context block
export function RAGScene({ color }: { color: string }) {
  const docs = useRef<THREE.InstancedMesh>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const count = 24;
  useFrame((s) => {
    if (!docs.current) return;
    const t = s.clock.elapsedTime;
    for (let i = 0; i < count; i++) {
      const angle = (i / count) * Math.PI * 2;
      const ph = ((t * 0.3 + i * 0.25) % 1);
      const r = 1.4 + ph * 2.2;
      dummy.position.set(Math.cos(angle) * r, Math.sin(angle) * 0.5 * (1 - ph), Math.sin(angle) * r);
      dummy.scale.setScalar(0.22 * (1 - ph * 0.7));
      dummy.rotation.set(t * 0.5 + i, t * 0.3 + i, 0);
      dummy.updateMatrix();
      docs.current.setMatrixAt(i, dummy.matrix);
    }
    docs.current.instanceMatrix.needsUpdate = true;
  });
  return (
    <>
      <instancedMesh ref={docs} args={[undefined, undefined, count]}>
        <boxGeometry args={[1, 1.3, 0.05]} />
        <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.5} wireframe />
      </instancedMesh>
      <mesh>
        <boxGeometry args={[0.9, 0.9, 0.9]} />
        <meshStandardMaterial color="#ffffff" emissive={color} emissiveIntensity={0.7} wireframe />
      </mesh>
    </>
  );
}

// 10. MLOps — 4-stage closed-loop pipe with traveling particles
export function MLOPScene({ color }: { color: string }) {
  const ref = useRef<THREE.InstancedMesh>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const count = 32;
  useFrame((s) => {
    if (!ref.current) return;
    const t = s.clock.elapsedTime;
    for (let i = 0; i < count; i++) {
      const phase = ((t * 0.4 + i / count) % 1);
      // loop from (3,0) through (-3,0) via arcs
      const theta = phase * Math.PI * 2;
      const x = Math.cos(theta) * 2.8;
      const y = Math.sin(theta) * 1.2 - 0.3;
      dummy.position.set(x, y, 0);
      dummy.scale.setScalar(0.14);
      dummy.updateMatrix();
      ref.current.setMatrixAt(i, dummy.matrix);
    }
    ref.current.instanceMatrix.needsUpdate = true;
  });
  return (
    <>
      <mesh rotation={[0, 0, Math.PI / 2]}>
        <torusGeometry args={[2.8, 0.06, 8, 64]} />
        <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.5} wireframe />
      </mesh>
      <instancedMesh ref={ref} args={[undefined, undefined, count]}>
        <sphereGeometry args={[1, 10, 10]} />
        <meshStandardMaterial color="#ffffff" emissive={color} emissiveIntensity={0.6} />
      </instancedMesh>
    </>
  );
}

// 11. Python — falling code-block instanced
export function PythonScene({ color }: { color: string }) {
  const ref = useRef<THREE.InstancedMesh>(null);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const count = 40;
  useFrame((s) => {
    if (!ref.current) return;
    const t = s.clock.elapsedTime;
    for (let i = 0; i < count; i++) {
      const col = i % 5;
      const row = Math.floor(i / 5);
      const fallSpeed = 0.6 + (i % 3) * 0.25;
      const y = -2.2 + (((t * fallSpeed + i * 0.15) % 1) * 4.4);
      dummy.position.set((col - 2) * 0.6, y, row * 0.4 - 1.6);
      dummy.scale.setScalar(0.18);
      dummy.rotation.set(t * 0.4, t * 0.3 + i, 0);
      dummy.updateMatrix();
      ref.current.setMatrixAt(i, dummy.matrix);
    }
    ref.current.instanceMatrix.needsUpdate = true;
  });
  return (
    <instancedMesh ref={ref} args={[undefined, undefined, count]}>
      <boxGeometry args={[1, 1, 1]} />
      <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.7} wireframe />
    </instancedMesh>
  );
}

// 12. Multi-Agents — 5 agents orbiting a central memory cube
export function MultiAgentsScene({ color }: { color: string }) {
  const group = useRef<THREE.Group>(null);
  const N = 5;
  useFrame((s, delta) => { if (group.current) group.current.rotation.y += delta * 0.4; });
  return (
    <group ref={group}>
      {/* central memory cube */}
      <mesh rotation={[Math.PI / 4, Math.PI / 4, 0]}>
        <boxGeometry args={[0.9, 0.9, 0.9]} />
        <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.5} transparent opacity={0.4} wireframe />
      </mesh>
      {Array.from({ length: N }).map((_, i) => {
        const angle = (i / N) * Math.PI * 2;
        const y = Math.sin(i * 0.7) * 1.5;
        const x = Math.cos(angle) * 2.4;
        const z = Math.sin(angle) * 2.4;
        return (
          <group key={i} position={[x, y, z]}>
            <mesh>
              <icosahedronGeometry args={[0.32, 0]} />
              <meshStandardMaterial color={NEON[i % NEON.length]} emissive={NEON[i % NEON.length]} emissiveIntensity={0.7} wireframe />
            </mesh>
            <line>
              <bufferGeometry>
                <bufferAttribute attach="attributes-position" count={2} array={new Float32Array([0, 0, 0, -x * 0.6, -y * 0.6, -z * 0.6])} itemSize={3} />
              </bufferGeometry>
              <lineBasicMaterial color={color} transparent opacity={0.35} />
            </line>
          </group>
        );
      })}
    </group>
  );
}

// 13. NVIDIA NeMo — stacked transformer planes + vertical beams
export function NeMoScene({ color }: { color: string }) {
  const group = useRef<THREE.Group>(null);
  useFrame((s, delta) => { if (group.current) group.current.rotation.y += delta * 0.18; });
  return (
    <group ref={group}>
      {Array.from({ length: 6 }).map((_, i) => (
        <group key={i} position={[0, i * 0.5 - 1.4, 0]}>
          <mesh>
            <boxGeometry args={[2.2, 0.06, 1.4]} />
            <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.4 - i * 0.05} wireframe />
          </mesh>
          {Array.from({ length: 8 }).map((_, j) => (
            <mesh key={j} position={[(j - 3.5) * 0.25, 0.18, 0]}>
              <boxGeometry args={[0.07, 0.3, 0.07]} />
              <meshStandardMaterial color="#ffffff" emissive={color} emissiveIntensity={0.6} />
            </mesh>
          ))}
        </group>
      ))}
    </group>
  );
}

// 14. OpenCLIP — dual funnels converging on a central latent orb (text=blue side, image=orange side)
export function OpenCLIPScene({ color }: { color: string }) {
  const group = useRef<THREE.Group>(null);
  const textColor = '#00bbff';
  useFrame((s, delta) => { if (group.current) group.current.rotation.y += delta * 0.25; });
  const pts = useMemo(() => {
    const arr = new Float32Array(40 * 3);
    for (let i = 0; i < 40; i++) {
      arr[i * 3] = (Math.random() - 0.5) * 5;
      arr[i * 3 + 1] = (Math.random() - 0.5) * 1.5;
      arr[i * 3 + 2] = (Math.random() - 0.5) * 2;
    }
    return arr;
  }, []);
  return (
    <group ref={group}>
      {/* Text side */}
      {Array.from({ length: 6 }).map((_, i) => (
        <mesh key={`t${i}`} position={[-2.3, (i - 2.5) * 0.35, 0]} rotation={[0, 0, Math.PI / 4]}>
          <boxGeometry args={[0.6, 0.04, 0.04]} />
          <meshStandardMaterial color={textColor} emissive={textColor} emissiveIntensity={0.7} />
        </mesh>
      ))}
      {/* Image side */}
      {Array.from({ length: 6 }).map((_, i) => (
        <mesh key={`i${i}`} position={[2.3, (i - 2.5) * 0.35, 0]} rotation={[0, 0, -Math.PI / 4]}>
          <boxGeometry args={[0.6, 0.04, 0.04]} />
          <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.7} />
        </mesh>
      ))}
      {/* Convergence streams */}
      <points>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" count={40} array={pts} itemSize={3} />
        </bufferGeometry>
        <pointsMaterial color="#ffffff" size={0.07} sizeAttenuation transparent opacity={0.7} />
      </points>
      {/* Central latent orb */}
      <mesh>
        <sphereGeometry args={[0.7, 24, 24]} />
        <meshStandardMaterial color="#ffffff" emissive={color} emissiveIntensity={0.7} metalness={0.6} roughness={0.2} wireframe />
      </mesh>
    </group>
  );
}

// Scene registry
export const AI_HUB_SCENE_REGISTRY: Record<string, React.ComponentType<{ color: string }>> = {
  ai: AIScene,
  agentic: AgenticScene,
  claude: ClaudeScene,
  vectordb: VectorDBScene,
  mcp: MCPScene,
  langchain: LangChainScene,
  langgraph: LangGraphScene,
  prompting: PromptingScene,
  rag: RAGScene,
  mlops: MLOPScene,
  python: PythonScene,
  multiagents: MultiAgentsScene,
  nemo: NeMoScene,
  openclip: OpenCLIPScene,
};

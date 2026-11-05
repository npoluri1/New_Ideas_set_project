import { useRef, useState, useEffect, useMemo, Suspense } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { OrbitControls, Environment, Grid, Text, Line, Html, useHelper } from '@react-three/drei';
import * as THREE from 'three';

// Robot types
type RobotType = 'quadruped' | 'humanoid' | 'drone' | 'arm' | 'rover';

interface Robot3D {
  id: string;
  type: RobotType;
  position: [number, number, number];
  rotation: [number, number, number];
  color: string;
  status: 'active' | 'idle' | 'error' | 'charging';
  battery: number;
  task: string;
  velocity: [number, number, number];
}

interface Waypoint {
  id: string;
  position: [number, number, number];
  label: string;
  reached: boolean;
}

interface Obstacle {
  id: string;
  position: [number, number, number];
  size: [number, number, number];
  type: 'wall' | 'box' | 'cylinder';
}

// Quadruped Dog Component
function QuadrupedRobot({ robot, selected, onClick }: { robot: Robot3D; selected: boolean; onClick: () => void }) {
  const groupRef = useRef<THREE.Group>(null);
  const [legPhase, setLegPhase] = useState(0);

  useFrame((state, delta) => {
    if (robot.status === 'active') {
      setLegPhase(prev => prev + delta * 5);
    }
    if (groupRef.current) {
      groupRef.current.position.y = Math.sin(state.clock.elapsedTime * 2) * 0.05;
    }
  });

  const bodyColor = robot.status === 'active' ? robot.color :
    robot.status === 'error' ? '#ff0000' :
      robot.status === 'charging' ? '#fbbf24' : '#6b7280';

  return (
    <group ref={groupRef} position={robot.position} rotation={robot.rotation} onClick={onClick}>
      {/* Body */}
      <mesh position={[0, 0.4, 0]}>
        <boxGeometry args={[0.8, 0.3, 0.4]} />
        <meshStandardMaterial color={bodyColor} metalness={0.6} roughness={0.3} />
      </mesh>

      {/* Head */}
      <mesh position={[0.5, 0.5, 0]}>
        <boxGeometry args={[0.3, 0.2, 0.25]} />
        <meshStandardMaterial color={bodyColor} metalness={0.6} roughness={0.3} />
      </mesh>

      {/* Eyes */}
      <mesh position={[0.65, 0.55, 0.08]}>
        <sphereGeometry args={[0.03, 16, 16]} />
        <meshStandardMaterial color="#00ff88" emissive="#00ff88" emissiveIntensity={0.5} />
      </mesh>
      <mesh position={[0.65, 0.55, -0.08]}>
        <sphereGeometry args={[0.03, 16, 16]} />
        <meshStandardMaterial color="#00ff88" emissive="#00ff88" emissiveIntensity={0.5} />
      </mesh>

      {/* Legs */}
      {[[-0.25, 0, 0.2], [-0.25, 0, -0.2], [0.25, 0, 0.2], [0.25, 0, -0.2]].map((pos, i) => {
        const phase = legPhase + (i % 2 === 0 ? 0 : Math.PI);
        const legAngle = Math.sin(phase) * 0.3;
        return (
          <group key={i} position={pos as [number, number, number]}>
            <mesh position={[0, 0.15, 0]} rotation={[legAngle, 0, 0]}>
              <cylinderGeometry args={[0.04, 0.05, 0.3, 8]} />
              <meshStandardMaterial color={bodyColor} metalness={0.5} roughness={0.4} />
            </mesh>
          </group>
        );
      })}

      {/* Selection indicator */}
      {selected && (
        <mesh position={[0, 0.8, 0]}>
          <coneGeometry args={[0.1, 0.2, 4]} />
          <meshStandardMaterial color="#00d4ff" emissive="#00d4ff" emissiveIntensity={1} />
        </mesh>
      )}

      {/* Battery indicator */}
      <mesh position={[0, 0.6, 0]}>
        <boxGeometry args={[robot.battery / 100 * 0.6, 0.05, 0.05]} />
        <meshStandardMaterial
          color={robot.battery > 50 ? '#00ff88' : robot.battery > 20 ? '#ff8800' : '#ff0000'}
          emissive={robot.battery > 50 ? '#00ff88' : robot.battery > 20 ? '#ff8800' : '#ff0000'}
          emissiveIntensity={0.3}
        />
      </mesh>

      {/* Label */}
      <Text position={[0, 1, 0]} fontSize={0.15} color="white" anchorX="center" anchorY="middle">
        {robot.id}
      </Text>
    </group>
  );
}

// Humanoid Robot Component
function HumanoidRobot({ robot, selected, onClick }: { robot: Robot3D; selected: boolean; onClick: () => void }) {
  const groupRef = useRef<THREE.Group>(null);
  const [walkPhase, setWalkPhase] = useState(0);

  useFrame((state, delta) => {
    if (robot.status === 'active') {
      setWalkPhase(prev => prev + delta * 3);
    }
    if (groupRef.current) {
      groupRef.current.position.y = Math.abs(Math.sin(state.clock.elapsedTime * 3)) * 0.05;
    }
  });

  const bodyColor = robot.status === 'active' ? robot.color :
    robot.status === 'error' ? '#ff0000' :
      robot.status === 'charging' ? '#fbbf24' : '#6b7280';

  return (
    <group ref={groupRef} position={robot.position} rotation={robot.rotation} onClick={onClick}>
      {/* Torso */}
      <mesh position={[0, 0.8, 0]}>
        <boxGeometry args={[0.4, 0.5, 0.25]} />
        <meshStandardMaterial color={bodyColor} metalness={0.6} roughness={0.3} />
      </mesh>

      {/* Head */}
      <mesh position={[0, 1.2, 0]}>
        <sphereGeometry args={[0.15, 16, 16]} />
        <meshStandardMaterial color={bodyColor} metalness={0.6} roughness={0.3} />
      </mesh>

      {/* Eyes */}
      <mesh position={[0.05, 1.22, 0.12]}>
        <sphereGeometry args={[0.02, 8, 8]} />
        <meshStandardMaterial color="#00d4ff" emissive="#00d4ff" emissiveIntensity={0.5} />
      </mesh>
      <mesh position={[-0.05, 1.22, 0.12]}>
        <sphereGeometry args={[0.02, 8, 8]} />
        <meshStandardMaterial color="#00d4ff" emissive="#00d4ff" emissiveIntensity={0.5} />
      </mesh>

      {/* Arms */}
      <mesh position={[0.3, 0.7, 0]} rotation={[Math.sin(walkPhase) * 0.3, 0, 0]}>
        <cylinderGeometry args={[0.05, 0.04, 0.4, 8]} />
        <meshStandardMaterial color={bodyColor} metalness={0.5} roughness={0.4} />
      </mesh>
      <mesh position={[-0.3, 0.7, 0]} rotation={[-Math.sin(walkPhase) * 0.3, 0, 0]}>
        <cylinderGeometry args={[0.05, 0.04, 0.4, 8]} />
        <meshStandardMaterial color={bodyColor} metalness={0.5} roughness={0.4} />
      </mesh>

      {/* Legs */}
      <mesh position={[0.12, 0.35, 0]} rotation={[Math.sin(walkPhase) * 0.4, 0, 0]}>
        <cylinderGeometry args={[0.06, 0.05, 0.5, 8]} />
        <meshStandardMaterial color={bodyColor} metalness={0.5} roughness={0.4} />
      </mesh>
      <mesh position={[-0.12, 0.35, 0]} rotation={[-Math.sin(walkPhase) * 0.4, 0, 0]}>
        <cylinderGeometry args={[0.06, 0.05, 0.5, 8]} />
        <meshStandardMaterial color={bodyColor} metalness={0.5} roughness={0.4} />
      </mesh>

      {/* Selection indicator */}
      {selected && (
        <mesh position={[0, 1.5, 0]}>
          <coneGeometry args={[0.1, 0.2, 4]} />
          <meshStandardMaterial color="#00d4ff" emissive="#00d4ff" emissiveIntensity={1} />
        </mesh>
      )}

      <Text position={[0, 1.7, 0]} fontSize={0.15} color="white" anchorX="center" anchorY="middle">
        {robot.id}
      </Text>
    </group>
  );
}

// Drone Component
function DroneRobot({ robot, selected, onClick }: { robot: Robot3D; selected: boolean; onClick: () => void }) {
  const groupRef = useRef<THREE.Group>(null);
  const [propPhase, setPropPhase] = useState(0);

  useFrame((state, delta) => {
    if (robot.status === 'active') {
      setPropPhase(prev => prev + delta * 20);
    }
    if (groupRef.current) {
      groupRef.current.position.y = robot.position[1] + Math.sin(state.clock.elapsedTime * 2) * 0.1;
    }
  });

  const bodyColor = robot.status === 'active' ? robot.color :
    robot.status === 'error' ? '#ff0000' :
      robot.status === 'charging' ? '#fbbf24' : '#6b7280';

  return (
    <group ref={groupRef} position={robot.position} rotation={robot.rotation} onClick={onClick}>
      {/* Body */}
      <mesh position={[0, 0, 0]}>
        <boxGeometry args={[0.3, 0.1, 0.3]} />
        <meshStandardMaterial color={bodyColor} metalness={0.7} roughness={0.2} />
      </mesh>

      {/* Arms */}
      {[[0.2, 0, 0.2], [-0.2, 0, 0.2], [0.2, 0, -0.2], [-0.2, 0, -0.2]].map((pos, i) => (
        <group key={i} position={pos as [number, number, number]}>
          <mesh>
            <cylinderGeometry args={[0.02, 0.02, 0.2, 8]} />
            <meshStandardMaterial color={bodyColor} metalness={0.5} roughness={0.4} />
          </mesh>
          {/* Propeller */}
          <mesh position={[0, 0.12, 0]} rotation={[0, propPhase + i * Math.PI / 2, 0]}>
            <boxGeometry args={[0.15, 0.01, 0.02]} />
            <meshStandardMaterial color="#888888" metalness={0.8} roughness={0.2} />
          </mesh>
        </group>
      ))}

      {/* Camera */}
      <mesh position={[0, -0.08, 0.15]}>
        <sphereGeometry args={[0.03, 8, 8]} />
        <meshStandardMaterial color="#000000" metalness={0.9} roughness={0.1} />
      </mesh>

      {/* Selection indicator */}
      {selected && (
        <mesh position={[0, 0.3, 0]}>
          <coneGeometry args={[0.1, 0.2, 4]} />
          <meshStandardMaterial color="#00d4ff" emissive="#00d4ff" emissiveIntensity={1} />
        </mesh>
      )}

      <Text position={[0, 0.5, 0]} fontSize={0.12} color="white" anchorX="center" anchorY="middle">
        {robot.id}
      </Text>
    </group>
  );
}

// Industrial Arm Component
function ArmRobot({ robot, selected, onClick }: { robot: Robot3D; selected: boolean; onClick: () => void }) {
  const groupRef = useRef<THREE.Group>(null);
  const [armPhase, setArmPhase] = useState(0);

  useFrame((state, delta) => {
    if (robot.status === 'active') {
      setArmPhase(prev => prev + delta * 2);
    }
  });

  const bodyColor = robot.status === 'active' ? robot.color :
    robot.status === 'error' ? '#ff0000' :
      robot.status === 'charging' ? '#fbbf24' : '#6b7280';

  return (
    <group ref={groupRef} position={robot.position} rotation={robot.rotation} onClick={onClick}>
      {/* Base */}
      <mesh position={[0, 0.1, 0]}>
        <cylinderGeometry args={[0.2, 0.25, 0.2, 16]} />
        <meshStandardMaterial color={bodyColor} metalness={0.7} roughness={0.3} />
      </mesh>

      {/* Arm segments */}
      <mesh position={[0, 0.4, 0]} rotation={[0, 0, Math.sin(armPhase) * 0.3]}>
        <cylinderGeometry args={[0.06, 0.08, 0.4, 8]} />
        <meshStandardMaterial color={bodyColor} metalness={0.6} roughness={0.3} />
      </mesh>
      <mesh position={[0.2, 0.6, 0]} rotation={[0, 0, Math.cos(armPhase) * 0.4]}>
        <cylinderGeometry args={[0.05, 0.06, 0.3, 8]} />
        <meshStandardMaterial color={bodyColor} metalness={0.6} roughness={0.3} />
      </mesh>

      {/* End effector */}
      <mesh position={[0.35, 0.7, 0]}>
        <boxGeometry args={[0.1, 0.05, 0.1]} />
        <meshStandardMaterial color="#ff006e" metalness={0.8} roughness={0.2} />
      </mesh>

      {/* Selection indicator */}
      {selected && (
        <mesh position={[0, 1, 0]}>
          <coneGeometry args={[0.1, 0.2, 4]} />
          <meshStandardMaterial color="#00d4ff" emissive="#00d4ff" emissiveIntensity={1} />
        </mesh>
      )}

      <Text position={[0, 1.2, 0]} fontSize={0.12} color="white" anchorX="center" anchorY="middle">
        {robot.id}
      </Text>
    </group>
  );
}

// Rover Component
function RoverRobot({ robot, selected, onClick }: { robot: Robot3D; selected: boolean; onClick: () => void }) {
  const groupRef = useRef<THREE.Group>(null);
  const [wheelPhase, setWheelPhase] = useState(0);

  useFrame((state, delta) => {
    if (robot.status === 'active') {
      setWheelPhase(prev => prev + delta * 5);
    }
  });

  const bodyColor = robot.status === 'active' ? robot.color :
    robot.status === 'error' ? '#ff0000' :
      robot.status === 'charging' ? '#fbbf24' : '#6b7280';

  return (
    <group ref={groupRef} position={robot.position} rotation={robot.rotation} onClick={onClick}>
      {/* Body */}
      <mesh position={[0, 0.2, 0]}>
        <boxGeometry args={[0.6, 0.2, 0.4]} />
        <meshStandardMaterial color={bodyColor} metalness={0.6} roughness={0.3} />
      </mesh>

      {/* Wheels */}
      {[[-0.25, 0.05, 0.25], [-0.25, 0.05, -0.25], [0.25, 0.05, 0.25], [0.25, 0.05, -0.25]].map((pos, i) => (
        <mesh key={i} position={pos as [number, number, number]} rotation={[wheelPhase, 0, 0]}>
          <cylinderGeometry args={[0.08, 0.08, 0.05, 16]} />
          <meshStandardMaterial color="#333333" metalness={0.5} roughness={0.5} />
        </mesh>
      ))}

      {/* Antenna */}
      <mesh position={[0, 0.4, 0]}>
        <cylinderGeometry args={[0.01, 0.01, 0.2, 8]} />
        <meshStandardMaterial color="#888888" metalness={0.8} roughness={0.2} />
      </mesh>
      <mesh position={[0, 0.5, 0]}>
        <sphereGeometry args={[0.02, 8, 8]} />
        <meshStandardMaterial color="#00ff88" emissive="#00ff88" emissiveIntensity={0.5} />
      </mesh>

      {/* Selection indicator */}
      {selected && (
        <mesh position={[0, 0.7, 0]}>
          <coneGeometry args={[0.1, 0.2, 4]} />
          <meshStandardMaterial color="#00d4ff" emissive="#00d4ff" emissiveIntensity={1} />
        </mesh>
      )}

      <Text position={[0, 0.9, 0]} fontSize={0.12} color="white" anchorX="center" anchorY="middle">
        {robot.id}
      </Text>
    </group>
  );
}

// Path Visualization
function PathVisualization({ path, color }: { path: [number, number, number][]; color: string }) {
  if (path.length < 2) return null;

  return (
    <Line
      points={path}
      color={color}
      lineWidth={2}
      dashed
      dashSize={0.1}
      gapSize={0.05}
    />
  );
}

// Obstacle Component
function Obstacle({ obstacle }: { obstacle: Obstacle }) {
  return (
    <mesh position={obstacle.position}>
      {obstacle.type === 'box' ? (
        <boxGeometry args={obstacle.size} />
      ) : obstacle.type === 'cylinder' ? (
        <cylinderGeometry args={[obstacle.size[0], obstacle.size[0], obstacle.size[1], 16]} />
      ) : (
        <boxGeometry args={obstacle.size} />
      )}
      <meshStandardMaterial color="#444444" metalness={0.5} roughness={0.5} transparent opacity={0.7} />
    </mesh>
  );
}

// Waypoint Component
function WaypointMarker({ waypoint }: { waypoint: Waypoint }) {
  return (
    <group position={waypoint.position}>
      <mesh>
        <sphereGeometry args={[0.1, 16, 16]} />
        <meshStandardMaterial
          color={waypoint.reached ? '#00ff88' : '#ff8800'}
          emissive={waypoint.reached ? '#00ff88' : '#ff8800'}
          emissiveIntensity={0.5}
        />
      </mesh>
      <Text position={[0, 0.2, 0]} fontSize={0.1} color="white" anchorX="center" anchorY="middle">
        {waypoint.label}
      </Text>
    </group>
  );
}

// Main Scene Component
function Scene({
  robots,
  selectedRobot,
  onSelectRobot,
  waypoints,
  obstacles,
  paths,
  showPaths,
  showObstacles,
  showWaypoints,
}: {
  robots: Robot3D[];
  selectedRobot: string | null;
  onSelectRobot: (id: string) => void;
  waypoints: Waypoint[];
  obstacles: Obstacle[];
  paths: Record<string, [number, number, number][]>;
  showPaths: boolean;
  showObstacles: boolean;
  showWaypoints: boolean;
}) {
  return (
    <>
      {/* Lighting */}
      <ambientLight intensity={0.4} />
      <directionalLight position={[10, 10, 5]} intensity={1} castShadow shadow-mapSize={[2048, 2048]} />
      <pointLight position={[-10, 5, -10]} intensity={0.5} color="#00d4ff" />

      {/* Environment */}
      <Environment preset="night" />
      <Grid
        position={[0, -0.01, 0]}
        args={[100, 100]}
        cellSize={0.5}
        cellThickness={0.5}
        cellColor="#1a1a2e"
        sectionSize={5}
        sectionThickness={1}
        sectionColor="#2980b9"
        fadeDistance={50}
        fadeStrength={1}
        followCamera={false}
        infiniteGrid
      />

      {/* Ground plane */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, 0]} receiveShadow>
        <planeGeometry args={[100, 100]} />
        <meshStandardMaterial color="#0a0a1a" transparent opacity={0.8} />
      </mesh>

      {/* Robots */}
      {robots.map(robot => {
        const isSelected = selectedRobot === robot.id;
        const onClick = () => onSelectRobot(robot.id);

        switch (robot.type) {
          case 'quadruped':
            return <QuadrupedRobot key={robot.id} robot={robot} selected={isSelected} onClick={onClick} />;
          case 'humanoid':
            return <HumanoidRobot key={robot.id} robot={robot} selected={isSelected} onClick={onClick} />;
          case 'drone':
            return <DroneRobot key={robot.id} robot={robot} selected={isSelected} onClick={onClick} />;
          case 'arm':
            return <ArmRobot key={robot.id} robot={robot} selected={isSelected} onClick={onClick} />;
          case 'rover':
            return <RoverRobot key={robot.id} robot={robot} selected={isSelected} onClick={onClick} />;
          default:
            return null;
        }
      })}

      {/* Paths */}
      {showPaths && Object.entries(paths).map(([robotId, path]) => (
        <PathVisualization key={robotId} path={path} color="#00d4ff" />
      ))}

      {/* Obstacles */}
      {showObstacles && obstacles.map(obstacle => (
        <Obstacle key={obstacle.id} obstacle={obstacle} />
      ))}

      {/* Waypoints */}
      {showWaypoints && waypoints.map(waypoint => (
        <WaypointMarker key={waypoint.id} waypoint={waypoint} />
      ))}

      {/* Camera controls */}
      <OrbitControls
        makeDefault
        minPolarAngle={0}
        maxPolarAngle={Math.PI / 2.1}
        minDistance={5}
        maxDistance={50}
        enableDamping
        dampingFactor={0.05}
      />
    </>
  );
}

// Main 3D World View Component
export default function World3DView() {
  const [robots, setRobots] = useState<Robot3D[]>([]);
  const [selectedRobot, setSelectedRobot] = useState<string | null>(null);
  const [waypoints, setWaypoints] = useState<Waypoint[]>([]);
  const [obstacles, setObstacles] = useState<Obstacle[]>([]);
  const [paths, setPaths] = useState<Record<string, [number, number, number][]>>({});
  const [showPaths, setShowPaths] = useState(true);
  const [showObstacles, setShowObstacles] = useState(true);
  const [showWaypoints, setShowWaypoints] = useState(true);
  const [cameraMode, setCameraMode] = useState<'orbit' | 'firstPerson' | 'birdEye'>('orbit');

  useEffect(() => {
    // Initialize robots
    const robotTypes: RobotType[] = ['quadruped', 'humanoid', 'drone', 'arm', 'rover'];
    const colors = ['#00d4ff', '#00ff88', '#a855f7', '#ff006e', '#ff8800', '#fbbf24'];

    const initialRobots: Robot3D[] = Array.from({ length: 12 }, (_, i) => ({
      id: `robot-${i}`,
      type: robotTypes[i % robotTypes.length],
      position: [
        (Math.random() - 0.5) * 20,
        robotTypes[i % robotTypes.length] === 'drone' ? 3 + Math.random() * 3 : 0,
        (Math.random() - 0.5) * 20,
      ],
      rotation: [0, Math.random() * Math.PI * 2, 0],
      color: colors[i % colors.length],
      status: i < 8 ? 'active' : i < 10 ? 'idle' : 'charging',
      battery: 30 + Math.random() * 70,
      task: ['Patrol', 'Inspect', 'Deliver', 'Survey', 'Build'][i % 5],
      velocity: [(Math.random() - 0.5) * 0.1, 0, (Math.random() - 0.5) * 0.1],
    }));

    setRobots(initialRobots);

    // Initialize waypoints
    setWaypoints([
      { id: 'wp-1', position: [5, 0, 5], label: 'Start', reached: true },
      { id: 'wp-2', position: [-5, 0, 5], label: 'Checkpoint 1', reached: true },
      { id: 'wp-3', position: [-5, 0, -5], label: 'Checkpoint 2', reached: false },
      { id: 'wp-4', position: [5, 0, -5], label: 'End', reached: false },
    ]);

    // Initialize obstacles
    setObstacles([
      { id: 'obs-1', position: [0, 0.5, 0], size: [2, 1, 2], type: 'box' },
      { id: 'obs-2', position: [3, 0.3, -3], size: [0.5, 0.6, 0.5], type: 'cylinder' },
      { id: 'obs-3', position: [-3, 0.4, 3], size: [1.5, 0.8, 1.5], type: 'box' },
    ]);

    // Initialize paths
    const initialPaths: Record<string, [number, number, number][]> = {};
    initialRobots.forEach(robot => {
      initialPaths[robot.id] = [
        robot.position,
        [(robot.position[0] + 5) % 20 - 10, robot.position[1], (robot.position[2] + 5) % 20 - 10],
        [(robot.position[0] - 5) % 20 + 10, robot.position[1], (robot.position[2] - 5) % 20 + 10],
      ];
    });
    setPaths(initialPaths);
  }, []);

  // Update robot positions
  useEffect(() => {
    const interval = setInterval(() => {
      setRobots(prev => prev.map(robot => {
        if (robot.status !== 'active') return robot;

        const newX = robot.position[0] + robot.velocity[0];
        const newZ = robot.position[2] + robot.velocity[2];

        // Bounce off boundaries
        let newVx = robot.velocity[0];
        let newVz = robot.velocity[2];
        if (Math.abs(newX) > 10) newVx *= -1;
        if (Math.abs(newZ) > 10) newVz *= -1;

        // Add some randomness
        newVx += (Math.random() - 0.5) * 0.02;
        newVz += (Math.random() - 0.5) * 0.02;

        return {
          ...robot,
          position: [
            Math.max(-10, Math.min(10, newX)),
            robot.position[1],
            Math.max(-10, Math.min(10, newZ)),
          ] as [number, number, number],
          velocity: [newVx * 0.99, 0, newVz * 0.99] as [number, number, number],
          battery: Math.max(0, robot.battery - 0.1),
        };
      }));
    }, 100);

    return () => clearInterval(interval);
  }, []);

  return (
    <div className="w-full h-[600px] bg-dark-900 rounded-lg overflow-hidden relative">
      {/* 3D Canvas */}
      <Canvas
        shadows
        camera={{ position: [15, 10, 15], fov: 50 }}
        gl={{ antialias: true, alpha: true }}
      >
        <Suspense fallback={null}>
          <Scene
            robots={robots}
            selectedRobot={selectedRobot}
            onSelectRobot={setSelectedRobot}
            waypoints={waypoints}
            obstacles={obstacles}
            paths={paths}
            showPaths={showPaths}
            showObstacles={showObstacles}
            showWaypoints={showWaypoints}
          />
        </Suspense>
      </Canvas>

      {/* HUD Overlay */}
      <div className="absolute top-4 left-4 space-y-2">
        <div className="glass-panel p-2 rounded-lg">
          <p className="text-[10px] font-mono text-cyber-400">CAMERA</p>
          <p className="text-xs text-white">{cameraMode.toUpperCase()}</p>
        </div>
        <div className="glass-panel p-2 rounded-lg">
          <p className="text-[10px] font-mono text-cyber-400">ROBOTS</p>
          <p className="text-xs text-white">{robots.length}</p>
        </div>
        <div className="glass-panel p-2 rounded-lg">
          <p className="text-[10px] font-mono text-cyber-400">SELECTED</p>
          <p className="text-xs text-white">{selectedRobot || 'None'}</p>
        </div>
      </div>

      {/* View Controls */}
      <div className="absolute top-4 right-4 space-y-2">
        <button
          onClick={() => setShowPaths(!showPaths)}
          className={`glass-panel p-2 rounded-lg text-xs ${showPaths ? 'text-neon-blue' : 'text-gray-500'}`}
        >
          Paths
        </button>
        <button
          onClick={() => setShowObstacles(!showObstacles)}
          className={`glass-panel p-2 rounded-lg text-xs ${showObstacles ? 'text-neon-blue' : 'text-gray-500'}`}
        >
          Obstacles
        </button>
        <button
          onClick={() => setShowWaypoints(!showWaypoints)}
          className={`glass-panel p-2 rounded-lg text-xs ${showWaypoints ? 'text-neon-blue' : 'text-gray-500'}`}
        >
          Waypoints
        </button>
      </div>

      {/* Robot Info Panel */}
      {selectedRobot && (
        <div className="absolute bottom-4 left-4 glass-panel p-4 rounded-lg max-w-xs">
          <h3 className="text-sm font-semibold text-white mb-2">
            {robots.find(r => r.id === selectedRobot)?.id}
          </h3>
          <div className="space-y-1 text-xs">
            <div className="flex justify-between">
              <span className="text-gray-500">Type</span>
              <span className="text-white">{robots.find(r => r.id === selectedRobot)?.type}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-500">Status</span>
              <span className="text-neon-green">{robots.find(r => r.id === selectedRobot)?.status}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-500">Battery</span>
              <span className="text-white">{robots.find(r => r.id === selectedRobot)?.battery.toFixed(1)}%</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-500">Task</span>
              <span className="text-white">{robots.find(r => r.id === selectedRobot)?.task}</span>
            </div>
          </div>
        </div>
      )}

      {/* Camera Mode Buttons */}
      <div className="absolute bottom-4 right-4 flex gap-2">
        {(['orbit', 'firstPerson', 'birdEye'] as const).map(mode => (
          <button
            key={mode}
            onClick={() => setCameraMode(mode)}
            className={`glass-panel px-3 py-1.5 rounded-lg text-xs ${
              cameraMode === mode ? 'text-neon-blue' : 'text-gray-500'
            }`}
          >
            {mode === 'orbit' ? 'Orbit' : mode === 'firstPerson' ? 'FPV' : 'Bird\'s Eye'}
          </button>
        ))}
      </div>
    </div>
  );
}

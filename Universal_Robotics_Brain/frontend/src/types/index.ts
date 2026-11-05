export interface ApiResponse<T = unknown> {
  status: string;
  service?: string;
  endpoint?: string;
  request_id?: string;
  result?: T;
  metrics?: {
    processing_time_ms: number;
    model: string;
    tokens_used?: number;
  };
  timestamp: string;
}

export interface HealthStatus {
  status: string;
  version: string;
  model_active: string;
  model_registry: {
    claude: Record<string, unknown>;
    free_local: Record<string, string>;
  };
  technologies: TechnologyInfo[];
  dependencies: Record<string, boolean>;
  memory_stats: Record<string, number>;
  timestamp: string;
}

export interface TechnologyInfo {
  name: string;
  endpoint: string;
  status: string;
}

export interface MotionResult {
  trajectory: string;
  joint_angles: string;
  velocity_profile: string;
  collision_status: string;
}

export interface PerceptionResult {
  detected_objects: string;
  obstacle_map: string;
  depth_estimation: string;
  semantic_labels: string;
}

export interface TaskPlanResult {
  task_sequence: string;
  resource_allocation: string;
  estimated_duration: string;
  dependencies: string;
}

export interface SwarmResult {
  assignments: string;
  formation: string;
  communication_graph: string;
  conflict_resolution: string;
}

export interface SimulationResult {
  forward_kinematics: string;
  inverse_kinematics: string;
  torque_requirements: string;
  workspace: string;
}

export interface AgentResult {
  status: string;
  agent_id: string;
  agent_type: string;
  model: string;
  provider: string;
  tier: string;
  realtime_data: unknown[];
  reasoning: string[];
  tools_used: string[];
  output: string;
  confidence: number;
  agentic_loop: string[];
  timestamp: string;
}

export interface PromptEntry {
  id: string;
  category: string;
  type: string;
  description: string;
  variables: string[];
  tags: string[];
  version: string;
  priority: number;
  file: string;
}

export interface PromptCatalog {
  system: PromptEntry[];
  agent: PromptEntry[];
  task: PromptEntry[];
  reasoning: PromptEntry[];
  tool_use: PromptEntry[];
  rag: PromptEntry[];
  safety: PromptEntry[];
  domain: PromptEntry[];
  refinement: PromptEntry[];
  evaluation: PromptEntry[];
}

export interface MetricDataPoint {
  time: string;
  value: number;
  [key: string]: string | number;
}

export interface RobotState {
  id: string;
  name: string;
  status: 'active' | 'idle' | 'error' | 'charging';
  battery: number;
  x: number;
  y: number;
  z: number;
  task: string;
  sensors: {
    lidar: number;
    imu: { roll: number; pitch: number; yaw: number };
    camera: boolean;
  };
}

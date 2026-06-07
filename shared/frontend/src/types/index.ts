export interface TechnologyCategory {
  id: string;
  name: string;
  count: number;
  status: 'healthy' | 'degraded' | 'down';
}

export interface HealthStatus {
  overall: 'healthy' | 'degraded' | 'down';
  uptime: number;
  lastChecked: string;
  services: ServiceStatus[];
}

export interface ServiceStatus {
  name: string;
  status: 'healthy' | 'degraded' | 'down';
  latency: number;
}

export interface SystemMetrics {
  timestamp: string;
  cpu: number;
  memory: number;
  requests: number;
  latency: number;
}

export interface DeepLearningFramework {
  id: string;
  name: string;
  version: string;
  status: 'active' | 'inactive' | 'error';
  description: string;
}

export interface TrainingConfig {
  framework: string;
  modelArchitecture: string;
  epochs: number;
  batchSize: number;
  learningRate: number;
  optimizer: string;
  lossFunction: string;
  dataset: string;
  validationSplit: number;
  earlyStopping: boolean;
  gpuCount: number;
  mixedPrecision: boolean;
}

export interface InferenceResult {
  output: string;
  latency: number;
  tokensUsed: number;
  modelInfo: string;
}

export interface LLMProvider {
  id: string;
  name: string;
  description: string;
  models: LLMModel[];
  status: 'online' | 'offline' | 'rate_limited';
  icon: string;
}

export interface LLMModel {
  id: string;
  name: string;
  provider: string;
  contextLength: number;
  pricing: {
    input: number;
    output: number;
  };
  capabilities: string[];
}

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: string;
  model?: string;
  tokens?: number;
  latency?: number;
}

export interface VectorStore {
  id: string;
  name: string;
  type: 'chroma' | 'pinecone' | 'weaviate' | 'qdrant' | 'milvus' | 'pgvector';
  status: 'connected' | 'disconnected' | 'error';
  dimensions: number;
  collectionCount: number;
  documentCount: number;
}

export interface Collection {
  id: string;
  name: string;
  vectorStore: string;
  dimension: number;
  documentCount: number;
  metric: 'cosine' | 'euclidean' | 'dot_product';
  metadata: Record<string, unknown>;
}

export interface VectorSearchResult {
  id: string;
  score: number;
  content: string;
  metadata: Record<string, unknown>;
}

export interface AgentFramework {
  id: string;
  name: string;
  version: string;
  status: 'active' | 'inactive' | 'error';
  description: string;
  capabilities: string[];
}

export interface AgentChain {
  id: string;
  name: string;
  steps: ChainStep[];
  status: 'idle' | 'running' | 'completed' | 'failed';
}

export interface ChainStep {
  id: string;
  name: string;
  type: 'llm' | 'tool' | 'retrieval' | 'transform' | 'output';
  config: Record<string, unknown>;
  status: 'pending' | 'running' | 'completed' | 'failed';
}

export interface Experiment {
  id: string;
  name: string;
  status: 'running' | 'completed' | 'failed' | 'stopped';
  metrics: Record<string, number>;
  params: Record<string, unknown>;
  startedAt: string;
  completedAt?: string;
}

export interface Pipeline {
  id: string;
  name: string;
  status: 'idle' | 'running' | 'completed' | 'failed';
  steps: PipelineStep[];
  createdAt: string;
  updatedAt: string;
}

export interface PipelineStep {
  id: string;
  name: string;
  type: string;
  status: 'pending' | 'running' | 'completed' | 'failed' | 'skipped';
  duration?: number;
  output?: string;
}

export interface Alert {
  id: string;
  name: string;
  severity: 'critical' | 'warning' | 'info';
  metric: string;
  condition: string;
  threshold: number;
  status: 'triggered' | 'ok' | 'unknown';
}

export interface TraceSpan {
  id: string;
  traceId: string;
  name: string;
  service: string;
  duration: number;
  status: 'ok' | 'error';
  startTime: string;
  tags: Record<string, string>;
}

export interface ModelRegistry {
  id: string;
  name: string;
  version: string;
  status: 'registered' | 'validated' | 'deployed' | 'archived';
  framework: string;
  metrics: Record<string, number>;
  createdAt: string;
}

export interface InferenceEndpoint {
  id: string;
  name: string;
  backend: 'vllm' | 'ollama' | 'llamacpp' | 'onnx' | 'tensorrt';
  model: string;
  status: 'running' | 'stopped' | 'error';
  metrics: {
    requestsPerSecond: number;
    avgLatency: number;
    p95Latency: number;
    throughput: number;
  };
}

export interface DriftMetric {
  name: string;
  value: number;
  threshold: number;
  status: 'pass' | 'warning' | 'fail';
  timestamp: string;
}

export interface WorkflowNode {
  id: string;
  type: string;
  label: string;
  position: { x: number; y: number };
  config: Record<string, unknown>;
}

// === Platform Dashboard Types (256 projects) ===
export interface PlatformDashboardHome {
  platform: string;
  version: string;
  total_projects: number;
  total_agents: number;
  total_workflows: number;
  total_robots: number;
  total_tools: number;
  categories: Record<string, number>;
  models_available: { free: number; premium: number };
  vector_collections: Record<string, unknown>;
  quantum_circuits: Record<string, unknown>;
}

export interface ProjectInfo {
  name: string;
  display_name: string;
  description: string;
  category: string;
  tech_stack: string[];
  agent_count: number;
  mcp_tools: number;
  workflows: number;
  model_tier: string;
  use_quantum: boolean;
  use_robotics: boolean;
}

export interface ProjectSpec {
  name: string;
  display_name: string;
  description: string;
  category: string;
  tech_stack: string[];
  agents: Record<string, unknown>[];
  workflows: Record<string, unknown>[];
  mcp_tools: Record<string, unknown>[];
  rag_collections: string[];
  quantum_algorithms: string[];
  robot_types: string[];
  model_tier: string;
  use_quantum: boolean;
  use_robotics: boolean;
  use_rag: boolean;
  requires_realtime: boolean;
}

export interface RealtimeData {
  events: { topic: string; data: Record<string, unknown>; timestamp: string }[];
  ticker: { data: Record<string, unknown>; timestamp: string }[];
  order_book_depth: Record<string, unknown>;
  timestamp: string;
}

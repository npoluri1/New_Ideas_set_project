import axios, { AxiosInstance, AxiosError } from 'axios';

const API_BASE = import.meta.env.VITE_API_URL || '/api';

class ApiClient {
  private client: AxiosInstance;

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE,
      timeout: 60000,
      headers: {
        'Content-Type': 'application/json',
      },
    });

    this.client.interceptors.response.use(
      (response) => response,
      (error: AxiosError) => {
        const message = error.response?.data
          ? (error.response.data as { detail?: string }).detail || error.message
          : error.message;
        return Promise.reject(new Error(message));
      }
    );
  }

  private async get<T>(url: string, params?: Record<string, unknown>): Promise<T> {
    const { data } = await this.client.get<T>(url, { params });
    return data;
  }

  private async post<T>(url: string, body?: unknown): Promise<T> {
    const { data } = await this.client.post<T>(url, body);
    return data;
  }

  private async put<T>(url: string, body?: unknown): Promise<T> {
    const { data } = await this.client.put<T>(url, body);
    return data;
  }

  private async delete<T>(url: string): Promise<T> {
    const { data } = await this.client.delete<T>(url);
    return data;
  }

  async getHealth() {
    return this.get<{ status: string }>('/health');
  }

  async getTechnologyCategories() {
    return this.get<{ categories: import('../types').TechnologyCategory[] }>('/tech/categories');
  }

  async getSystemMetrics() {
    return this.get<{ metrics: import('../types').SystemMetrics[] }>('/system/metrics');
  }

  async getDeepLearningFrameworks() {
    return this.get<{ frameworks: import('../types').DeepLearningFramework[] }>('/dl/frameworks');
  }

  async startTraining(config: import('../types').TrainingConfig) {
    return this.post<{ jobId: string }>('/dl/train', config);
  }

  async runInference(modelId: string, input: string, params?: Record<string, unknown>) {
    return this.post<import('../types').InferenceResult>(`/dl/inference/${modelId}`, { input, ...params });
  }

  async exportModel(modelId: string, format: string) {
    return this.post<{ downloadUrl: string }>(`/dl/export/${modelId}`, { format });
  }

  async getLLMProviders() {
    return this.get<{ providers: import('../types').LLMProvider[] }>('/llm/providers');
  }

  async sendChatMessage(provider: string, model: string, messages: import('../types').ChatMessage[]) {
    return this.post<import('../types').ChatMessage>('/llm/chat', { provider, model, messages });
  }

  async getVectorStores() {
    return this.get<{ stores: import('../types').VectorStore[] }>('/vector/stores');
  }

  async getCollections(storeId: string) {
    return this.get<{ collections: import('../types').Collection[] }>(`/vector/stores/${storeId}/collections`);
  }

  async vectorSearch(storeId: string, collectionId: string, query: string, topK: number = 10) {
    return this.post<{ results: import('../types').VectorSearchResult[] }>(
      `/vector/stores/${storeId}/collections/${collectionId}/search`,
      { query, topK }
    );
  }

  async getAgentFrameworks() {
    return this.get<{ frameworks: import('../types').AgentFramework[] }>('/agents/frameworks');
  }

  async getAgentChains() {
    return this.get<{ chains: import('../types').AgentChain[] }>('/agents/chains');
  }

  async createAgentChain(chain: Partial<import('../types').AgentChain>) {
    return this.post<import('../types').AgentChain>('/agents/chains', chain);
  }

  async runAgentChain(chainId: string, input: string) {
    return this.post<{ output: string; steps: import('../types').ChainStep[] }>(
      `/agents/chains/${chainId}/run`,
      { input }
    );
  }

  async getExperiments() {
    return this.get<{ experiments: import('../types').Experiment[] }>('/mlops/experiments');
  }

  async getPipelines() {
    return this.get<{ pipelines: import('../types').Pipeline[] }>('/pipelines');
  }

  async createPipeline(pipeline: Partial<import('../types').Pipeline>) {
    return this.post<import('../types').Pipeline>('/pipelines', pipeline);
  }

  async runPipeline(pipelineId: string) {
    return this.post<{ runId: string }>(`/pipelines/${pipelineId}/run`);
  }

  async getAlerts() {
    return this.get<{ alerts: import('../types').Alert[] }>('/monitoring/alerts');
  }

  async getTraces() {
    return this.get<{ traces: import('../types').TraceSpan[] }>('/monitoring/traces');
  }

  async getDriftMetrics() {
    return this.get<{ metrics: import('../types').DriftMetric[] }>('/monitoring/drift');
  }

  async getInferenceEndpoints() {
    return this.get<{ endpoints: import('../types').InferenceEndpoint[] }>('/inference/endpoints');
  }

  async createInferenceEndpoint(config: Partial<import('../types').InferenceEndpoint>) {
    return this.post<import('../types').InferenceEndpoint>('/inference/endpoints', config);
  }

  async getModelRegistry() {
    return this.get<{ models: import('../types').ModelRegistry[] }>('/mlops/models');
  }

  async startStreamingChat(provider: string, model: string, messages: import('../types').ChatMessage[]) {
    return this.post<{ streamUrl: string }>('/llm/chat/stream', { provider, model, messages });
  }

  // === Platform Dashboard (256 projects) ===
  async getPlatformDashboard() {
    return this.get<import('../types').PlatformDashboardHome>('/api/platform/dashboard');
  }

  async getPlatformProjects(category?: string, limit?: number, offset?: number) {
    const params: Record<string, unknown> = {};
    if (category) params.category = category;
    if (limit) params.limit = limit;
    if (offset) params.offset = offset;
    return this.get<{ projects: import('../types').ProjectInfo[]; total: number }>('/api/platform/projects', params);
  }

  async getPlatformProjectDetail(name: string) {
    return this.get<{ spec: import('../types').ProjectSpec }>(`/api/platform/projects/${name}`);
  }

  async executeProject(name: string, inputData?: Record<string, unknown>) {
    return this.post<{ status: string; result: Record<string, unknown> }>(`/api/platform/execute/${name}`, inputData);
  }

  async executeAllProjects() {
    return this.post<{ status: string }>('/api/platform/execute/all');
  }

  async getPlatformRealtime() {
    return this.get<import('../types').RealtimeData>('/api/platform/realtime');
  }

  async getPlatformStats() {
    return this.get<Record<string, unknown>>('/api/platform/stats');
  }
}

export const api = new ApiClient();

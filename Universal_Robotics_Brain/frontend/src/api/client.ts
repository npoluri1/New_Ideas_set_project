const BASE_URL = '';

export async function apiGet<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`);
  if (!res.ok) throw new Error(`API Error: ${res.status}`);
  return res.json();
}

export async function apiPost<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`API Error: ${res.status}`);
  return res.json();
}

export async function apiPut<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`API Error: ${res.status}`);
  return res.json();
}

export const API = {
  health: () => apiGet('/api/v1/tech/health'),
  features: () => apiGet('/api/v1/universal-robotics-brain/features'),
  status: () => apiGet('/api/v1/universal-robotics-brain/status'),

  executeAgent: (body: { task: string; agent_type?: string; realtime?: boolean; effort?: string }) =>
    apiPost('/api/v1/tech/agents/execute', body),

  motionControl: (body: { query: string; parameters?: Record<string, unknown> }) =>
    apiPost('/api/v1/universal-robotics-brain/control/motion', body),

  perceiveEnvironment: (body: { query: string; parameters?: Record<string, unknown> }) =>
    apiPost('/api/v1/universal-robotics-brain/perceive/environment', body),

  planTask: (body: { query: string; parameters?: Record<string, unknown> }) =>
    apiPost('/api/v1/universal-robotics-brain/plan/task', body),

  coordinateSwarm: (body: { query: string; parameters?: Record<string, unknown> }) =>
    apiPost('/api/v1/universal-robotics-brain/coordinate/swarm', body),

  simulateKinematics: (body: { query: string; parameters?: Record<string, unknown> }) =>
    apiPost('/api/v1/universal-robotics-brain/simulate/kinematics', body),

  llmComplete: (body: { prompt: string; system?: string; temperature?: number; effort?: string }) =>
    apiPost('/api/v1/tech/llm/complete', body),

  claudeComplete: (body: { prompt: string; system?: string; effort?: string; fast_mode?: boolean }) =>
    apiPost('/api/v1/tech/claude/complete', body),

  vectorQuery: (body: { query: string; collection?: string; top_k?: number }) =>
    apiPost('/api/v1/tech/vector-db/query', body),

  ragQuery: (body: { query: string; collection?: string; top_k?: number }) =>
    apiPost('/api/v1/tech/rag/query', body),

  memoryStore: (body: { content: string; memory_type?: string; importance?: number }) =>
    apiPost('/api/v1/tech/memory/store', body),

  memoryRecall: (query: string) =>
    apiGet(`/api/v1/tech/memory/recall?query=${encodeURIComponent(query)}`),

  knowledgeGraph: (query: string) =>
    apiPost(`/api/v1/tech/knowledge-graph/query?query=${encodeURIComponent(query)}`, {}),

  agiReason: (body: { query: string; depth?: string }) =>
    apiPost('/api/v1/tech/agi/reason', body),

  quantumCompute: (body: { problem_type?: string; qubits?: number; algorithm?: string }) =>
    apiPost('/api/v1/tech/quantum/compute', body),

  digitalTwin: (body: { domain: string; entity_id: string; sync_mode?: string }) =>
    apiPost('/api/v1/tech/digital-twin/simulate', body),

  roboticsCommand: (body: { robot_id: string; command: string; parameters?: Record<string, unknown> }) =>
    apiPost('/api/v1/tech/robotics/command', body),

  visionAnalyze: (body: { task?: string; image_url?: string }) =>
    apiPost('/api/v1/tech/vision/analyze', body),

  rlTrain: (body: { environment: string; algorithm?: string; episodes?: number }) =>
    apiPost('/api/v1/tech/rl/train', body),

  edgeInfer: (body: { device_id: string; model?: string }) =>
    apiPost('/api/v1/tech/edge-ai/infer', body),

  iotCommand: (body: { device_type: string; action: string }) =>
    apiPost('/api/v1/tech/iot/command', body),

  multiAgent: (body: { objective: string; agents: string[]; coordination?: string }) =>
    apiPost('/api/v1/tech/multi-agent/orchestrate', body),

  dynamicWorkflow: (body: { objective: string; subagent_count?: number; effort?: string }) =>
    apiPost('/api/v1/tech/dynamic-workflow/run', body),

  crossTechOrchestrate: (body: { objective: string; technologies: string[] }) =>
    apiPost('/api/v1/tech/orchestrate', body),

  // ─── 8 Best-In-Class Industries‐Leading Features ──────────────────────
  cyberThreat: (body: { sector?: string; scan_depth?: string }) =>
    apiPost('/api/v1/tech/cybersec/threat-intel', body),
  mobilityFSD: (body: { vehicle_id?: string; location?: string; sensor_mode?: string }) =>
    apiPost('/api/v1/tech/mobility/fsd-vector', body),
  bioFold: (body: { target_protein?: string; modality?: string }) =>
    apiPost('/api/v1/tech/healthcare/protein-fold', body),
  factory: (body: { factory_id?: string; oee_target?: number }) =>
    apiPost('/api/v1/tech/manufacturing/omniverse', body),
  multimodalGen: (body: { prompt: string; modalities?: string[] }) =>
    apiPost('/api/v1/tech/multimodal/generate', body),
  climateCarbon: (body: { region?: string; timeframe_hrs?: number }) =>
    apiPost('/api/v1/tech/climate/carbon-model', body),
  missionTelemetry: (body: { operation_id?: string; domains?: string[] }) =>
    apiPost('/api/v1/tech/mission-control/telemetry', body),
  financeRisk: (body: { portfolio?: string; horizon_hrs?: number }) =>
    apiPost('/api/v1/tech/finance/algorithmic-risk', body),

  // ─── 7 NEW VERTICALS: ERP, CMS, Banking, Insurance, Transport, DevOps, Retail 3D
  erpDashboard: (body: { company_id?: string; module?: string }) =>
    apiPost('/api/v1/tech/erp/dashboard', body),
  cmsStudio: (body: { topic?: string; channels?: string[] }) =>
    apiPost('/api/v1/tech/cms/studio', body),
  banking: (body: { customer_segment?: string; desk?: string }) =>
    apiPost('/api/v1/tech/banking/kyc-aml', body),
  insurance: (body: { line_of_business?: string; region?: string }) =>
    apiPost('/api/v1/tech/insurance/claims', body),
  transport: (body: { fleet_id?: string; time_horizon_min?: number }) =>
    apiPost('/api/v1/tech/transport/fleet', body),
  devops: (body: { cluster?: string; scope?: string }) =>
    apiPost('/api/v1/tech/devops/toolgate', body),
  mall3d: (body: { mall_id?: string }) =>
    apiPost('/api/v1/tech/retail/mall-3d', body),

  // ─── 7 NEW VERTICALS (v4 expansion): Blockchain, Oil&Gas, DataEng, SaaS, CRM, HR, Mining
  blockchainNode: (body: { chain?: string; account?: string }) =>
    apiPost('/api/v1/tech/blockchain/network-node', body),
  oilgasRig: (body: { rig_id?: string; op?: string }) =>
    apiPost('/api/v1/tech/oilgas/rig-command', body),
  oilgasProblemsStats: () => apiGet('/api/v1/tech/oilgas/problems/stats'),
  oilgasProblemsList: (body: any) =>
    apiPost('/api/v1/tech/oilgas/problems/list', body),
  oilgasProblemsSimulate: (body: any) =>
    apiPost('/api/v1/tech/oilgas/problems/simulate', body),
  oilgasProblemsAction: (body: any) =>
    apiPost('/api/v1/tech/oilgas/problems/action', body),
  dataengPipelines: (body: { cluster?: string }) =>
    apiPost('/api/v1/tech/dataeng/pipelines', body),
  saasTenants: (body: { tenant?: string }) =>
    apiPost('/api/v1/tech/saas/multi-tenant', body),
  crmSales: (body: { region?: string }) =>
    apiPost('/api/v1/tech/crm/sales-cloud', body),
  hr: (body: { company?: string }) =>
    apiPost('/api/v1/tech/hr/people-ops', body),
  mining: (body: { mine_id?: string }) =>
    apiPost('/api/v1/tech/mining/geo-ops', body),

  // ─── Mining Problem Solver (mirrors Oil & Gas pattern) ───────────────
  miningProblemsStats: () => apiGet('/api/v1/tech/mining/problems/stats'),
  miningProblemsList: (body: any) =>
    apiPost('/api/v1/tech/mining/problems/list', body),
  miningProblemsSimulate: (body: any) =>
    apiPost('/api/v1/tech/mining/problems/simulate', body),
  miningProblemsAction: (body: any) =>
    apiPost('/api/v1/tech/mining/problems/action', body),

  // ─── AI Solution Architect & Designer Master Playbook (v5 expansion) ──
  designerPersona:        ()                       => apiGet('/api/v1/tech/designer/persona'),
  designerPrinciples:     ()                       => apiGet('/api/v1/tech/designer/principles'),
  designerContrarian:     ()                       => apiGet('/api/v1/tech/designer/contrarian'),
  designerGovernance:     ()                       => apiGet('/api/v1/tech/designer/governance'),
  designerIndustries:     ()                       => apiGet('/api/v1/tech/designer/industries'),
  designerCoordination:   ()                       => apiGet('/api/v1/tech/designer/coordination'),
  designerRecommend:      (body: { industry_id: string; problem_text: string; constraints?: Record<string, unknown> }) =>
    apiPost('/api/v1/tech/designer/recommend', body),

  // ─── Healthcare (Clinical Decision-Support only, NEVER decision-making) ─
  healthcareCDS:           (body: any) => apiPost('/api/v1/tech/healthcare/cds', body),
  healthcareBedsStaffing:  ()          => apiGet('/api/v1/tech/healthcare/beds-staffing'),

  // ─── Education (Adaptive Learning + Socratic + Formative-only grading) ──
  eduLearnerState:         ()          => apiGet('/api/v1/tech/edu/learner-state'),
  eduGradingQueue:         ()          => apiGet('/api/v1/tech/edu/grading-queue'),

  // ─── Telecom (Postmortem-indexed NOC RCA) ───────────────────────────────
  telecomNocAlerts:        ()          => apiGet('/api/v1/tech/telecom/noc-alerts'),

  // ─── Logistics (OR-Tools solver + LangGraph NL translator) ──────────────
  logisticsDisruption:     (body: any) => apiPost('/api/v1/tech/logistics/disruption', body),
  logisticsLabor:          ()          => apiGet('/api/v1/tech/logistics/labor'),

  // ─── Energy Grid (SCADA + uncertainty-banded forecast) ──────────────────
  energyGrid:              ()          => apiGet('/api/v1/tech/energy/grid'),
  energyForecast:          (body: any) => apiPost('/api/v1/tech/energy/forecast', body),

  // ─── Government / Civic (PDPA, one-way data-diode OT→IT) ────────────────
  govCivicQueue:           ()          => apiGet('/api/v1/tech/gov/civic-queue'),
  govIncidents:            ()          => apiGet('/api/v1/tech/gov/incidents'),

  // ─── Social & Communication Hub (11 platforms) ────────────────────────────
  socialYouTube:    (body: { platform?: string; handle?: string; scope?: string } = {}) =>
    apiPost('/api/v1/tech/social/youtube',  body),
  socialFacebook:   (body: { platform?: string; handle?: string; scope?: string } = {}) =>
    apiPost('/api/v1/tech/social/facebook', body),
  socialInstagram:  (body: { platform?: string; handle?: string; scope?: string } = {}) =>
    apiPost('/api/v1/tech/social/instagram', body),
  socialTikTok:     (body: { platform?: string; handle?: string; scope?: string } = {}) =>
    apiPost('/api/v1/tech/social/tiktok',   body),
  socialTwitter:    (body: { platform?: string; handle?: string; scope?: string } = {}) =>
    apiPost('/api/v1/tech/social/twitter',  body),
  socialSlack:      (body: { platform?: string; handle?: string; scope?: string } = {}) =>
    apiPost('/api/v1/tech/social/slack',    body),
  socialTeams:      (body: { platform?: string; handle?: string; scope?: string } = {}) =>
    apiPost('/api/v1/tech/social/teams',    body),
  socialSkype:      (body: { platform?: string; handle?: string; scope?: string } = {}) =>
    apiPost('/api/v1/tech/social/skype',    body),
  socialDiscord:    (body: { platform?: string; handle?: string; scope?: string } = {}) =>
    apiPost('/api/v1/tech/social/discord',  body),
  socialWhatsapp:   (body: { platform?: string; handle?: string; scope?: string } = {}) =>
    apiPost('/api/v1/tech/social/whatsapp', body),
  socialTelegram:   (body: { platform?: string; handle?: string; scope?: string } = {}) =>
    apiPost('/api/v1/tech/social/telegram', body),

  // ─── Python Learning Hub (56 tutorials · 11 categories) ─────────────────
  pythonCatalog:    (body: { include_difficulty?: boolean } = {}) =>
    apiPost('/api/v1/learn/python/catalog',    body),
  pythonTutorials:  (body: { category?: string; difficulty?: string; search?: string; limit?: number } = {}) =>
    apiPost('/api/v1/learn/python/tutorials',  body),
  pythonTutorial:   (body: { id: string }) =>
    apiPost('/api/v1/learn/python/tutorial',   body),

  // ─── "AI with Python" 22-chapter course (Tutorials Point mirror) ───────
  pythonAICourse:   () =>
    apiPost('/api/v1/learn/python/ai-course', {}),
  pythonAIChapter:  (body: { id: string }) =>
    apiPost('/api/v1/learn/python/ai-course/chapter', body),
  pythonBs4Course:  () =>
    apiPost('/api/v1/learn/python/bs4-course', {}),
  pythonBs4Chapter: (body: { id: string }) =>
    apiPost('/api/v1/learn/python/bs4-course/chapter', body),
  pythonBehaveCourse:    () =>
    apiPost('/api/v1/learn/python/behave-course', {}),
  pythonBehaveChapter:   (body: { id: string }) =>
    apiPost('/api/v1/learn/python/behave-course/chapter', body),
  pythonBiopythonCourse: () =>
    apiPost('/api/v1/learn/python/biopython-course', {}),
  pythonBiopythonChapter:(body: { id: string }) =>
    apiPost('/api/v1/learn/python/biopython-course/chapter', body),
  pythonBokehCourse:     () =>
    apiPost('/api/v1/learn/python/bokeh-course', {}),
  pythonBokehChapter:    (body: { id: string }) =>
    apiPost('/api/v1/learn/python/bokeh-course/chapter', body),
  pythonConcurrencyCourse:  () =>
    apiPost('/api/v1/learn/python/concurrency-course', {}),
  pythonConcurrencyChapter:(body: { id: string }) =>
    apiPost('/api/v1/learn/python/concurrency-course/chapter', body),
  pythonCryptographyCourse:  () =>
    apiPost('/api/v1/learn/python/cryptography-course', {}),
  pythonCryptographyChapter:(body: { id: string }) =>
    apiPost('/api/v1/learn/python/cryptography-course/chapter', body),

  // ─── 3 NEW courses (May 2026 wave — FastAPI, Jupyter, Jython) ──────
  pythonFastApiCourse:  () =>
    apiPost('/api/v1/learn/python/fastapi-course', {}),
  pythonFastApiChapter: (body: { id: string }) =>
    apiPost('/api/v1/learn/python/fastapi-course/chapter', body),

  pythonJupyterCourse:  () =>
    apiPost('/api/v1/learn/python/jupyter-course', {}),
  pythonJupyterChapter: (body: { id: string }) =>
    apiPost('/api/v1/learn/python/jupyter-course/chapter', body),

  pythonJythonCourse:   () =>
    apiPost('/api/v1/learn/python/jython-course', {}),
  pythonJythonChapter:  (body: { id: string }) =>
    apiPost('/api/v1/learn/python/jython-course/chapter', body),

  // ─── Tutorials Point mirrors: ML with Python (31 ch) + Matplotlib (35 ch) ──
  pythonMlCourse:        () =>
    apiPost('/api/v1/learn/python/ml-course', {}),
  pythonMlChapter:       (body: { id: string }) =>
    apiPost('/api/v1/learn/python/ml-course/chapter', body),
  pythonMatplotlibCourse:   () =>
    apiPost('/api/v1/learn/python/matplotlib-course', {}),
  pythonMatplotlibChapter:  (body: { id: string }) =>
    apiPost('/api/v1/learn/python/matplotlib-course/chapter', body),

  // ─── 13-Week AI Stack Mastery: Phase 0 (Flask) → Phase 5 (LoRA) ────────
  pythonFlaskCourse:            () =>
    apiPost('/api/v1/learn/python/flask-course', {}),
  pythonFlaskChapter:           (body: { id: string }) =>
    apiPost('/api/v1/learn/python/flask-course/chapter', body),
  pythonPromptingCourse:        () =>
    apiPost('/api/v1/learn/python/prompting-course', {}),
  pythonPromptingChapter:       (body: { id: string }) =>
    apiPost('/api/v1/learn/python/prompting-course/chapter', body),
  pythonRagVectorCourse:        () =>
    apiPost('/api/v1/learn/python/rag-vector-course', {}),
  pythonRagVectorChapter:       (body: { id: string }) =>
    apiPost('/api/v1/learn/python/rag-vector-course/chapter', body),
  pythonLangGraphAgenticCourse: () =>
    apiPost('/api/v1/learn/python/langgraph-agentic-course', {}),
  pythonLangGraphAgenticChapter:(body: { id: string }) =>
    apiPost('/api/v1/learn/python/langgraph-agentic-course/chapter', body),
  pythonMcpCourse:              () =>
    apiPost('/api/v1/learn/python/mcp-course', {}),
  pythonMcpChapter:             (body: { id: string }) =>
    apiPost('/api/v1/learn/python/mcp-course/chapter', body),
  pythonFineTuningLoraCourse:   () =>
    apiPost('/api/v1/learn/python/fine-tuning-lora-course', {}),
  pythonFineTuningLoraChapter:  (body: { id: string }) =>
    apiPost('/api/v1/learn/python/fine-tuning-lora-course/chapter', body),
};

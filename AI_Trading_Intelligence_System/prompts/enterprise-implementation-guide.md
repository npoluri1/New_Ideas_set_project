# Enterprise & Banking AI Technology Implementation Guide

The condensed, actionable version of the *Enterprise & Banking AI Technology
Implementation Guide*. This file maps the guide's 37 technology checklists to
concrete code in this repository so every prompt and feature request can be
implemented end-to-end with meaningful, commented code.

## How to use this file
1. Find your technology in the sections below.
2. Read the "Enterprise Implementation" bullet points — each is a concrete,
   checkable requirement.
3. Open the listed files; each one implements the requirement with code.
4. Add new code following the `# AUTO-DOCUMENTATION` header convention and the
   `Purpose:` / `Important:` comment style used throughout `src/`.

---

## 1. Agent (Multi-Agent System)
**Enterprise implementation:**
- [x] Multiple specialist agents with explicit roles (`planner`, `researcher`,
      `analyst`, `executor`, `critic`, `code_agent`, `data_agent`, `validation_agent`)
- [x] Agent identity: name, role, capabilities, system prompt version
- [x] ReAct loop per agent for tool-augmented reasoning
- [x] Task delegation and hand-off between agents
- [x] Per-agent guardrails and PII masking
- [x] Agent decisions logged with run IDs for audit

Files: `src/agents/base_agent.py`, `src/agents/orchestrator.py`,
`src/core/react_engine.py`, `src/core/awareness.py`

## 2. Agent Awareness
**Enterprise implementation:**
- [x] Agent identity: immutable `AgentIdentity` (id, role, org, model version)
- [x] Explicit user context + entitlements, PII-free `UserContext`
- [x] Declarative `ScopePolicy` (allowed/forbidden actions, read_only)
- [x] Fail-closed `assert_scope` (compliance holds → forbidden → read_only → allowlist)
- [x] Low-confidence escalation to human (`should_escalate`, `max_confidence_gap`)
- [x] Time/region/regulation awareness injected via `to_prompt_fragment()`
- [x] Data-source awareness: `allowed_data_sources` / `blocked_data_sources`

Files: `src/core/awareness.py` · API: `/api/v1/platform/awareness/*`

## 3. AI Design Patterns
**Enterprise implementation:**
- [x] `PATTERN_CATALOG`: 18 documented patterns with category, when_to_use, risks
- [x] Pattern allowlist enforcement via `PatternRegistry.is_approved`
- [x] Pattern activation audit trail (`PatternActivation`)
- [x] Human-oversight flags for high-risk patterns
- [x] Implementation references tie each pattern to a real code path

Files: `src/core/patterns.py` · API: `/api/v1/platform/patterns/*`

## 4. Agent Loops / Looping
**Enterprise implementation:**
- [x] Budgeted loop execution: `LoopBudget` (iterations, wall-clock, tokens, cost USD)
- [x] No-progress detection: `VisitedStateRegistry` fingerprints + oscillation guard
- [x] Kill-switch abort, backoff between iterations, per-run checkpoint state
- [x] Cost and token accounting per iteration (`tokens_used`, `cost_usd`)

Files: `src/core/loops.py` · API: `/api/v1/platform/loops/*`

## 5. REAct Pattern / REAct Engine
**Enterprise implementation:**
- [x] Regex-parsed `ACTION:` / `FINAL:` structured protocol
- [x] Action allowlist — unknown tools are denied before any side effect
- [x] Awareness scope enforcement integrated into the loop
- [x] Sanitized observations (results treated as untrusted input)
- [x] Iteration + wall-clock budgets; per-run stats

Files: `src/core/react_engine.py` · API: `/api/v1/platform/react/*`

## 6. Tool/Function Calling
**Enterprise implementation:**
- [x] `ToolRegistry`: every tool has purpose, JSON schema, owner, risk tier
- [x] Schema validation of arguments before execution
- [x] Allowlist enforcement (model never invokes unregistered tools)
- [x] Per-(user, tool) sliding-window rate limiting
- [x] Full call audit log with masked argument previews
- [x] Standardized `ToolResult` (ok / error / retryable)

Files: `src/mcp/tools/registry.py`, `src/mcp/tools/financial.py`,
`src/mcp/tools/safety.py` · API: `/api/v1/mcp/tools/*`

## 7. Multi-Provider LLM
**Enterprise implementation:**
- [x] `MultiProvider` abstraction: Anthropic, OpenAI, Groq, Local
- [x] Provider failover + model routing by task/cost
- [x] Token and cost accounting per request
- [x] Configurable via `settings` (API keys via env only)

Files: `src/llm/provider.py`, `src/core/gateway.py`

## 8. AI Gateway (API Gateway)
**Enterprise implementation:**
- [x] `AIGateway.process` with request/response pipeline
- [x] `ModelRouter` (select model by prompt type), `ResponseCache`, `RateLimiter`
- [x] `CostTracker` with daily budget checks
- [x] Middleware hooks for observability
- [x] Guardrail + PII masking integrated into the gateway path

Files: `src/core/gateway.py` · API: `/api/v1/gateway/*`

## 9. Memory Management
**Enterprise implementation:**
- [x] `MemoryManager` with per-user recall, scoped retrieval
- [x] Backend-agnostic stores (in-memory, file, vector, DB)
- [x] Memory TTL and size limits
- [x] Exposed as governed MCP tool `memory_recall`

Files: `src/core/memory/store.py`, `src/alternatives/memory_backends.py`,
`src/mcp/tools/safety.py`

## 10. Agent Orchestrator
**Enterprise implementation:**
- [x] `AgentOrchestrator` with 5 collaboration patterns:
      sequence, parallel, hierarchical, reflect, tool-call
- [x] Per-task agent selection, result routing, error handling
- [x] Hand-off and message passing between agents

Files: `src/agents/orchestrator.py` · API: `/api/v1/agents/*`

## 11. RAG (Retrieval-Augmented Generation)
**Enterprise implementation:**
- [x] `RAGPipeline`: ingest → chunk → embed → retrieve → rerank → generate
- [x] Query transformation and context assembly
- [x] Knowledge base via local vector store / SQLite fallback
- [x] RAG query prompt templates in `prompts/rag-instruction-*.md`

Files: `src/rag/pipeline.py` · API: `/api/v1/rag/*`

## 12. Vector Databases
**Enterprise implementation:**
- [x] Embedding generation + similarity search abstraction
- [x] `Retriever`: cosine-ANN vector store with top-k ranking and persistence hooks
- [x] Collection/document management (`insert`, `search`, `clear`)
- [x] Reranker stage for precision improvement

Files: `src/rag/retriever.py`, `src/rag/embeddings.py`, `src/rag/reranker.py`

## 13. MCP (Model Context Protocol)
**Enterprise implementation:**
- [x] `MCPProtocol`: tool/resource/prompt registration + call lifecycle
- [x] `MCPServer` exposes tools via HTTP: `/api/v1/mcp/tools`, `/tools/call`
- [x] Governed tool library (10 tools) wired through `ToolRegistry`
- [x] Tool discovery + stats endpoints

Files: `src/mcp/protocol.py`, `src/mcp/server.py`, `src/mcp/tools/`

## 14. AI Graphs / Graph Engineering
**Enterprise implementation:**
- [x] Universal `GraphEngine` (worklist scheduler) executing all 10 topology types:
      chain, DAG, cyclic, conditional, parallel, supervisor, state-machine,
      streaming, consensus, retry
- [x] 11 production presets: research, trading_analysis, data_analysis, rag_query,
      risk_review, news_sentiment, portfolio_health, multi_agent_supervisor,
      consensus, retry_fetch, cyclic_optimizer
- [x] Cycle guard + max-nodes budget
- [x] Human-in-the-loop interrupt (`awaiting_approval` + `approve_node` + `resume`)
- [x] Checkpointing per run, compensation on failure, kill switch
- [x] Recent-run pruning and stats
- [x] Topology auto-detection (`detect_topology`) + JSON-serialisable definitions
- [x] Design-diagram generation (Mermaid / Graphviz DOT / ASCII / JSON schema)
- [x] Governed read-only MCP tools (`graph_run`, `graph_visualize`, ...)
- [x] End-to-end demo script + 19-test suite

Files: `src/core/graph/*` · API: `/api/v1/graph-engineering/*`, `/api/v1/platform/graphs/*`

## 15. Prompt Engineering
**Enterprise implementation:**
- [x] 20+ prompt files across 10 categories (identity, instruction, template,
      chain, expertise, guardrail, format, constraint, RAG, evaluation)
- [x] Prompt assembly with priority ordering (`ProjectEngine`)
- [x] Prompt catalog in machine-readable JSON

Files: `prompts/`, `prompts/prompt-catalog.json`

## 16. Guardrails & Safety
**Enterprise implementation:**
- [x] `GuardrailPipeline` (input validation, injection detection, PII detection,
      output moderation, schema enforcement)
- [x] `PIIDetector` masks NRIC / credit card / phone with `[REDACTED_*]`
- [x] Injection patterns block "ignore previous instructions" style attacks
- [x] Severity-based results with suggested actions

Files: `src/core/guardrails/pipeline.py` · API: `/api/v1/security/*`

## 17. Observability
**Enterprise implementation:**
- [x] `Tracer` for span/run tracing, `MetricsRegistry` for counters/histograms
- [x] Structured JSON logging
- [x] Trace-to-metric correlation; per-module stats endpoints

Files: `src/observability/tracer.py`, `src/observability/metrics.py` ·
API: `/api/v1/observability/*`

## 18. Evaluation & Benchmarking
**Enterprise implementation:**
- [x] `Evaluator` (correctness, faithfulness, relevance, toxicity)
- [x] `Benchmarks` registry with suites
- [x] Human feedback capture
- [x] Extended evals in `src/alternatives/evals_extended.py`

Files: `src/evaluation/` · API: `/api/v1/evaluations/*`

## 19. Fine-Tuning / LoRA / QLoRA
**Enterprise implementation:**
- [x] `FTTrainer` orchestrating LoRA-style adapter training
- [x] Dataset prep, tokenizer hooks, checkpointing, eval-on-train
- [x] Pure-stdlib shims documented (no heavy ML deps required to run)

Files: `src/fine_tuning/ft_trainer.py` · API: `/api/v1/fine-tuning/*`

## 20. MLOps
**Enterprise implementation:**
- [x] `ExperimentTracker`, `ModelRegistry`, `FeatureStore`
- [x] `PipelineOrchestrator`, `DeploymentOrchestrator`
- [x] Runs, metrics, artifacts, versioning, deployment states

Files: `src/mlops/tracking.py` · API: `/api/v1/mlops/*` (see main.py wiring)

## 21. Cloud Deployments (AWS/Azure/GCP)
**Enterprise implementation:**
- [x] Service catalogues + IaC templates per provider
- [x] Deployment instructions, cost estimates, region mapping
- [x] Pure-stdlib implementations (no SDKs required)

Files: `src/cloud/aws.py`, `src/cloud/azure.py`, `src/cloud/gcp.py`

## 22. Security & Access Control
**Enterprise implementation:**
- [x] `BlockedUserAgentMiddleware`, `SimpleRateLimiter`, `SecurityHeadersMiddleware`,
      `RequestIDMiddleware`
- [x] Env-driven security middleware in `main.py`
- [x] Guardrail PII masking, tool allowlists, audit logs

Files: `main.py`, `src/core/guardrails/`, `src/mcp/tools/registry.py`

## 23. Alternative Implementations (Reference Patterns)
**Enterprise implementation:**
- [x] `agent_loops`, `evals_extended`, `guardrails_extended`, `memory_backends`,
      `orchestrator_patterns`, `prompting_extended`, `rag_strategies`
- [x] Each alternative is documented as a reusable variant of a core module

Files: `src/alternatives/`

---

## Checklist contract
For any new feature request, apply the 37-technology checklist and mark each
item **done** only after the implementing code is written and verified
(`pytest`, `python -m compileall`).

## 27. 2026 Agentic AI Learning Roadmap (6 Phases)

The order AI engineers in 2026 learn the stack — and where each phase's project lives in **this repo**.

### 27.1 Phase Overview

| Phase | Weeks | Topic | Files in this repo |
|---|---|---|---|
| 1 | 4–6 | **Python Foundation** (syntax, async/await, OOP) | entire `src/**/*.py` |
| 2 | 2–3 | **LLM APIs** (OpenAI/Claude, prompts, streaming, function calling) | `src/llm/provider.py:41/87/127` + `src/llm/prompt_templates/` |
| 3 | 2–3 | **RAG + Vector DB** (embeddings, chunking, retrieval) | `src/rag/{pipeline,embeddings,chunker,retriever,reranker,generator}.py` |
| 4 | 3–4 | **LangGraph & Agents** (state graphs, nodes, edges, tool calling) | `src/workflows/{state,nodes,graphs/*}.py` |
| 5 | 3–4 | **MCP & Multi-Agent** (servers, supervisor/worker) | `src/mcp/{protocol,server}.py` + `src/agents/orchestrator.py` |
| 6 | ongoing | **Production** (Langfuse-style observability, DeepEval-style eval, sandboxed exec, persistence) | `src/observability/` + `src/evaluation/` + `src/fine_tuning/` |

### 27.2 Phase 1 — Python Foundation (4–6 weeks)

- Syntax, data types, loops, functions, OOP
- Async/await, error handling
- Build: a small CLI chatbot that talks to `MultiProvider.complete()` directly (no FastAPI, no agents)

### 27.3 Phase 2 — LLM Fundamentals (2–3 weeks)

- API calls to OpenAI/Claude via `AnthropicProvider` (`provider.py:41`) and `OpenAIProvider` (`provider.py:87`)
- Streaming via `MultiProvider` (any provider supports it)
- Token limits, context windows, temperature, effort (`high|medium|low`)
- Structured output via `InstructionTemplate` (`instruction.py:4`) + `SchemaEnforcer` (`pipeline.py:154`)
- Function calling via the JSON action contract in `BaseAgent.act()` (`base_agent.py:165`)
- **Build:** a CLI chatbot with **memory** — use `MemoryManager.store` (`src/core/memory/store.py:235`)

### 27.4 Phase 3 — RAG & Vector DBs (2–3 weeks)

- Embeddings — `EmbeddingEngine.embed()` (`src/rag/embeddings.py`)
- Chunking — `DocumentChunker` (`src/rag/chunker.py`) — fixed/sentence/recursive
- Retrieval — `Retriever.search()` (`src/rag/retriever.py`) cosine top-k
- Reranking — `Reranker.rerank()` (`src/rag/reranker.py`) cross-encoder
- Generation — `RAGGenerator.generate()` (`src/rag/generator.py`) direct/CoT/refine
- **Build:** a Q&A bot over your own documents via `POST /api/v1/chat` with `use_rag=true` (`main.py:259`)

### 27.5 Phase 4 — LangGraph & Agents (3–4 weeks)

- State graphs — `WorkflowState` (`src/workflows/state.py:45`) with `add_node` / `add_edge`
- Nodes — `GraphNodes` (`src/workflows/nodes.py:13`) with `llm_node / tool_node / reflect_node`
- Edges — conditional routing via `GraphEdge.condition` (`state.py:38`)
- 3 production graphs: `ResearchGraph`, `TradingGraph`, `AnalysisGraph` (`src/workflows/graphs/`)
- Tool calling — JSON action contract from §9
- Human-in-the-loop — add a `wait_for_approval` node to `TradingGraph` before the OMS step
- **Build:** a single research agent with web search + summarization — wire `ResearcherAgent` (`researcher_agent.py`) to MCP `web_search` tool

### 27.6 Phase 5 — MCP & Multi-Agent (3–4 weeks)

- MCP servers — `MCPServer` (`src/mcp/server.py:23`) registers tools and serves via REST
- 5 tools already registered in `main.py` boot: `web_search / calculator / database_query / file_read / api_call`
- Multi-agent patterns — `AgentOrchestrator` (`src/agents/orchestrator.py`) supports hierarchical/parallel/sequential/federated/debate
- Supervisor/worker — `BaseAgent` is the worker; `AgentOrchestrator._hierarchical()` is the supervisor
- **Build:** researcher → coder → reviewer pipeline using the existing `Planner/Researcher/Analyst/Executor/Critic` agents

### 27.7 Phase 6 — Production (ongoing)

- Observability — `Tracer` (`src/observability/tracing.py:33`) traces every span; `MetricsCollector` (`src/observability/metrics.py:15`) aggregates
- Evaluation — `Evaluator` (`src/evaluation/evaluator.py`) LLM-as-Judge + `BenchmarkSuite`
- Sandboxed code execution — wrap `CodeAgent` (`src/agents/subagents/code_agent.py`) in a subprocess with no network
- Persistence — `EpisodicMemory` (`src/core/memory/store.py:72`) + `SemanticMemory:144` give long-term state
- Cost control — `CostTracker` (`src/core/gateway.py:49`)
- Rate limiting — `RateLimiter` (`src/core/gateway.py:104`)
- Caching — `ResponseCache` (`src/core/gateway.py:135`)
- Fallback routing — `ModelRouter` (`src/core/gateway.py:179`) → always falls back to `LocalProvider:167`

### 27.8 Quick-start by skill level

- **Day 1?** → Phase 1 — `python src/main.py` and `curl http://localhost:8189/api/v1/chat`
- **Built an agent?** → Phase 4 — modify `src/workflows/graphs/research_graph.py:12`
- **Going to production?** → Phase 6 — read §15 (AI Gateway), §18 (Governance)

---
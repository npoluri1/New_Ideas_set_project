## 33. Real-Time Use Cases · Scenarios · Project Ideas

Concrete scenarios where this codebase already shines, plus a project bank keyed to the file:line level so you can build each one in 1–3 days.

### 33.1 Use Case Bank (12 scenarios)

| # | Use Case | Stack path | File:Line |
|---|---|---|---|
| 1 | **Legal research** — "Find precedents for X under Y jurisdiction" | RAG → ReAct agent → Critic | `main.py:259` `chat(use_rag=true, use_agents=true)` → `RAGPipeline` → `ResearcherAgent` → `CriticAgent` |
| 2 | **Code review** — "Review this PR for security issues" | Multi-agent parallel + Tool (file_read) | `CriticAgent` (`src/agents/critic_agent.py`) + MCP `file_read` |
| 3 | **Customer support** — "My order hasn't arrived" | Function-calling + RAG over orders DB | `BaseAgent.act()` (`base_agent.py:165`) + `RAGGenerator` |
| 4 | **Real-time trading** — "Analyse AAPL now" | Live data → 50+ indicators → AI agents | `src/api/trading.py` `market/snapshot/AAPL` + `src/analytics/technicals.py` + `src/trading/ai_agents.py` |
| 5 | **Portfolio rebalancing** | Risk → AI consensus → OMS | `/risk/portfolio` (`trading.py:1434`) → `ai/consensus` (`trading.py:1165`) → `place_order` (`trading.py:429`) |
| 6 | **News-driven trade signal** | News sentiment → regime → agent | `/news?limit=5` (`trading.py:1762`) → `regime/detect` (`analytics.py:559`) → `ExecutorAgent` |
| 7 | **Backtest a strategy** | Backtest engine + Pandas | `/backtest/run` (`trading.py:1944`) |
| 8 | **Options surface** | Vol surface + Greeks + straddle | `/options/vol-surface/{symbol}` (`analytics.py:700`) + `/options/straddle` (`trading.py:1888`) |
| 9 | **Compliance audit** | Audit log + Settings knobs | `AIGateway._request_log` (`src/core/gateway.py:214`) + `Settings` (`src/core/config.py:21`) |
| 10 | **Multi-agent research** | Planner → Researcher → Analyst → Critic | `AgentOrchestrator._hierarchical` (`src/agents/orchestrator.py`) |
| 11 | **Self-improvement loop** | Critic review → fine-tune data → LoRA | `CriticAgent` → `DatasetBuilder` (`src/fine_tuning/dataset.py:10`) → `LoRATrainer:49` |
| 12 | **Compliance Q&A** | RAG over GDPR docs + SchemaEnforcer | `RAGPipeline` + `SchemaEnforcer` (`pipeline.py:154`) |

### 33.2 Project Ideas (Build-Your-Own — each ties to concrete files)

#### Beginner (1 day)

**P-1 — Hello-World Agent**
- Wire `BaseAgent` to MCP `calculator` tool
- File: new `agents/hello_agent.py` subclassing `BaseAgent`
- Verify: `curl -X POST localhost:8189/api/v1/chat -d '{"message":"What is 15% of 2300?","use_agents":true}'`

**P-2 — RAG over your notes**
- Drop 10 markdown files into `DATA_DIR/notes/`
- Use `RAGPipeline.ingest_batch(notes)` then `query("summarise")`
- File: `src/rag/pipeline.py:1`

**P-3 — Prompt-template playground**
- Modify each of the 7 templates in `src/llm/prompt_templates/` and observe output diffs
- Use `PromptTemplateRegistry.render(name, ...)` (`__init__.py:11`)

#### Intermediate (3 days)

**P-4 — Multi-agent debate on a controversial topic**
- 2 `AnalystAgent` instances with opposing `system` prompts + 1 `CriticAgent`
- Use `AgentOrchestrator._debate()` (`src/agents/orchestrator.py`)
- Render the debate as a transcript

**P-5 — Real-time options Greeks dashboard**
- Combine `/options/vol-surface/{symbol}` + `/options/gex/{symbol}` + `/options/straddle` into a single tab
- Frontend tab at `frontend/src/app/page.tsx`

**P-6 — LoRA fine-tune a small model on your support tickets**
- `DatasetBuilder` (`src/fine_tuning/dataset.py:10`) → `LoRATrainer` (`src/fine_tuning/lora.py:49`) → `FineTuningTrainer.run_pipeline`
- Eval via `Evaluator` (`src/evaluation/evaluator.py`)

**P-7 — BM25 keyword extension of `Retriever`**
- Add `BM25KeywordStore` subclass of `VectorStore` (§28.5)
- Use in `Retriever.search()` alongside cosine

#### Advanced (1 week)

**P-8 — Voice-to-Trade pipeline**
- Whisper transcription → `AnalystAgent` → `/place_order`
- Stack: `Whisper API` + `AnalystAgent` (`src/agents/analyst_agent.py`) + `OrderManagement.place_order` (`src/trading/order_management.py`)

**P-9 — Multi-region compliance audit**
- Plug 4 jurisdiction blocks (GDPR, CCPA, PDPA, LGPD) into the Universal Prompt (§32)
- Wire to `Settings` (`src/core/config.py:21`)
- Use `GuardrailPipeline.validate_input` to enforce per-region rules

**P-10 — Agent Loop Visualisation**
- Render the ReAct `think/act/observe/reflect` chain as an interactive timeline
- File: `frontend/src/components/AgentTraceTimeline.tsx`
- Data: `Tracer.get_trace(trace_id)` (`src/observability/tracing.py:33`)

**P-11 — Self-RAG with reflection loop**
- After `RAGGenerator.generate()`, call `CriticAgent` to verify the answer cites retrieved chunks
- If citations missing → re-query with `MultiQueryRetriever`
- File: `src/rag/self_rag.py` (new) wiring `RAGPipeline` + `CriticAgent`

**P-12 — Production gateway with cost dashboard**
- Extend `AIGateway.process()` to log per-user cost
- Frontend tab: per-user spend chart + rate-limit graph
- File: `src/core/gateway.py:214` + `frontend/src/app/page.tsx`

### 33.3 Real-Time Scenarios — Tracer Output Examples

| Scenario | Tracer span | Latency | Cost |
|---|---|---|---|
| Simple chat | `chat → llm_provider.complete` | 320 ms | $0.0004 |
| RAG query | `chat → rag.query (retrieve 2.1k + rerank 0.4k + generate 1.5k)` | 4.0 s | $0.012 |
| Agent (5-step ReAct) | `chat → agent.execute × 5 (think 1.2k, act tool-call, observe)` | 8.2 s | $0.038 |
| Multi-agent debate (3 rounds) | `chat → orchestrator.debate (3× Analyst + 1× Critic)` | 22 s | $0.18 |

---
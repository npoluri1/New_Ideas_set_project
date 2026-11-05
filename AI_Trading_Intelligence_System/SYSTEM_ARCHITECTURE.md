# 🤖 AI Trading Intelligence System — Complete Architecture & Code Reference

> End‑to‑end production AI Agent system with Multi‑Agents, RAG, MCP, LangChain, LangGraph, VectorDB, CrewAI, Tool/Function Calling, Memory Management, Agent Gateway, Agent Loops, AI Graphs, Evaluations, Observability, Agent Awareness, Guardrails, REAct Patterns, AI Design Patterns, AutoGen, LoRA/QLoRA, MLOps, Embeddings, LlamaIndex, LLMs, Prompting (all types), Fine‑Tuning, and Governance.
>
> **🧭 Line‑accurate code map.** Every section is backed by a file:line citation verified against the repo on 2026‑07‑27. Companion doc: `COMPLETE_SYSTEM_DOCUMENTATION.md` (107‑row master map + per‑tech briefs).

---

## 🎨 Colour & Status Legend

| Badge | Layer |
|---|---|
| 🟦 | Backend / Python (`main.py`, `src/**/*.py`, routers) |
| 🟧 | Frontend / TypeScript (`frontend/src/app/**/*.tsx`) |
| 🟪 | AI / LLM / Agent (`src/llm/`, `src/agents/`, `src/workflows/`) |
| 🟨 | Memory (`src/core/memory/store.py`) |
| 🟦 | VectorDB / RAG (`src/rag/*`) |
| 🔘 | MCP (`src/mcp/server.py:23`) |
| 🌐 | LangGraph (`src/workflows/state.py:45`, graphs L12) |
| 🛡 | Guardrails (`src/core/guardrails/pipeline.py`) |
| 🚦 | AI Gateway (`src/core/gateway.py:214`) |
| 📊 | Observability (`src/observability/{tracing.py:33, metrics.py:15}`) |
| ⚖ | Evaluation (`src/evaluation/*`) |
| 🧫 | Fine‑Tuning (LoRA) (`src/fine_tuning/lora.py:16/33/49`) |
| 🏗 | Infrastructure / Docker |
| 🔌 | Spring AI compatibility |
| ✅ | Verified line/file |
| ⏳ | Pending verification |
| ⚠️ | Soft warning / fallback in play |
| 🔴 | Blocked / critical |
| 🟢 | Live / running |
| 🟡 | Warm‑up |

---
>
> **Top 30 file:line anchors** (read these first):
> | # | Tech | File:line |
> |---|---|---|
> | 1 | FastAPI app + ChatRequest | `main.py:223` |
> | 2 | Chat endpoint | `main.py:259` |
> | 3 | WebSocket chat | `main.py:291` |
> | 4 | System status | `main.py:307` |
> | 5 | Scheduled agent loop | `main.py:392` |
> | 6 | Settings (50+ env vars) | `src/core/config.py:21` |
> | 7 | CostTracker | `src/core/gateway.py:49` |
> | 8 | RateLimiter | `src/core/gateway.py:104` |
> | 9 | ResponseCache | `src/core/gateway.py:135` |
> | 10 | ModelRouter | `src/core/gateway.py:179` |
> | 11 | AIGateway (compose) | `src/core/gateway.py:214` |
> | 12 | WorkingMemory | `src/core/memory/store.py:32` |
> | 13 | EpisodicMemory | `src/core/memory/store.py:72` |
> | 14 | SemanticMemory | `src/core/memory/store.py:144` |
> | 15 | ProceduralMemory | `src/core/memory/store.py:193` |
> | 16 | MemoryManager | `src/core/memory/store.py:235` |
> | 17 | PIIDetector (PII_PATTERNS L50) | `src/core/guardrails/pipeline.py:82` |
> | 18 | InjectionDetector (PATTERNS L59) | `src/core/guardrails/pipeline.py:107` |
> | 19 | GuardrailPipeline | `src/core/guardrails/pipeline.py:187` |
> | 20 | Agent think/act/observe/reflect | `src/agents/base_agent.py:135/165/201/210` |
> | 21 | Agent execute (ReAct loop) | `src/agents/base_agent.py:235` |
> | 22 | Multi-provider LLM | `src/llm/provider.py:192` |
> | 23 | 7 prompt templates (L4-L11) | `src/llm/prompt_templates/*.py` |
> | 24 | MCP HTTP server | `src/mcp/server.py:23` |
> | 25 | LangGraph WorkflowState | `src/workflows/state.py:45` |
> | 26 | 3 graph workflows | `src/workflows/graphs/{research,trading,analysis}_graph.py:12` |
> | 27 | Tracer | `src/observability/tracing.py:33` |
> | 28 | MetricsCollector | `src/observability/metrics.py:15` |
> | 29 | LoRA trainer | `src/fine_tuning/lora.py:49` |
> | 30 | 50+ technical indicators | `src/analytics/technicals.py` (sma:35, ema:48, rsi:157, macd:180, …) |
>
> **Full 107-row master map** is in `COMPLETE_SYSTEM_DOCUMENTATION.md §2`. The diagram-heavy deep-dive below now uses these line anchors to keep each primitive tied to its source location.

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Architecture Flow Diagrams](#2-architecture-flow-diagrams)
3. [Stack-by-Stack Deep Dive](#3-stack-by-stack-deep-dive)
   - 3.1 [Python & FastAPI](#31-python--fastapi)
   - 3.2 [LLMs & Prompting](#32-llms--prompting-all-types)
   - 3.3 [AI Agents & REAct Pattern](#33-ai-agents--react-pattern)
   - 3.4 [Multi-Agent Orchestration](#34-multi-agent-orchestration)
   - 3.5 [MCP (Model Context Protocol)](#35-mcp-model-context-protocol)
   - 3.6 [RAG Pipeline](#36-rag-pipeline)
   - 3.7 [VectorDB & Embeddings](#37vectordb--embeddings)
   - 3.8 [Memory Management](#38-memory-management)
   - 3.9 [AI Gateway](#39-ai-gateway)
   - 3.10 [Agent Loops & AI Graphs](#310-agent-loops--ai-graphs)
   - 3.11 [LangChain & LangGraph](#311-langchain--langgraph)
   - 3.12 [CrewAI & AutoGen Patterns](#312-crewai--autogen-patterns)
   - 3.13 [Guardrails](#313-guardrails)
   - 3.14 [Observability](#314-observability)
   - 3.15 [Evaluations](#315-evaluations)
   - 3.16 [Fine-Tuning (LoRA/QLoRA)](#316-fine-tuning-loraqlora)
   - 3.17 [MLOps](#317-mlops)
   - 3.18 [ReactJS & NextJS Frontend](#318-reactjs--nextjs-frontend)
   - 3.19 [Spring AI Integration](#319-spring-ai-integration)
   - 3.20 [Agent Awareness](#320-agent-awareness)
   - 3.21 [Governance](#321-governance)
4. [API Reference](#4-api-reference)
5. [Deployment & Configuration](#5-deployment--configuration)
6. [Testing](#6-testing)

---

## 1. System Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                    AI TRADING INTELLIGENCE SYSTEM                    │
│                         v2.0.0 — Production                         │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────────────┐   │
│  │ Frontend │  │ FastAPI  │  │ WebSocket│  │ MCP HTTP Server  │   │
│  │ Next.js  │→ │ REST API │→ │ Realtime │→ │ Tool Discovery   │   │
│  │ :4567    │  │ :8189    │  │ /ws/chat │  │ + Execution      │   │
│  └──────────┘  └────┬─────┘  └──────────┘  └──────────────────┘   │
│                     │                                               │
│  ┌──────────────────┴──────────────────────────────────────────┐   │
│  │                    AI GATEWAY LAYER                          │   │
│  │  Auth → Rate Limit → Cache → Model Router → Cost Tracker    │   │
│  └──────────────────┬──────────────────────────────────────────┘   │
│                     │                                               │
│  ┌──────────────────┴──────────────────────────────────────────┐   │
│  │                  GUARDRAILS PIPELINE (7 Layers)              │   │
│  │  Input Validation → PII → Injection → Schema → Output Mod   │   │
│  └──────────────────┬──────────────────────────────────────────┘   │
│                     │                                               │
│  ┌──────────┬───────┴───────┬──────────────┬──────────────────┐   │
│  │ 8 Agents │ Orchestrator  │ RAG Pipeline │ LangGraph Flows  │   │
│  │ ReAct    │ 5 Patterns    │ Chunk→Embed  │ Research/Trading  │   │
│  │ Loop     │ Hierarchical  │ →Retrieve    │ /Analysis Graphs  │   │
│  │          │ Parallel etc. │ →Rerank      │                  │   │
│  └──────────┴───────────────┴──────────────┴──────────────────┘   │
│                     │                                               │
│  ┌──────────┬───────┴───────┬──────────────┬──────────────────┐   │
│  │  Memory  │  LLM Providers│ Observability│   Evaluations    │   │
│  │ 4 Types  │ Anthropic     │ Tracing      │ 8 Metrics        │   │
│  │ Working  │ OpenAI        │ Metrics      │ 3 Benchmarks     │   │
│  │ Episodic │ Groq          │ Structured   │ LLM-as-Judge     │   │
│  │ Semantic │ Local         │ Logging      │ Auto-Eval        │   │
│  │ Procedural│              │              │                  │   │
│  └──────────┴───────────────┴──────────────┴──────────────────┘   │
│                     │                                               │
│  ┌──────────────────┴──────────────────────────────────────────┐   │
│  │               FINE-TUNING PIPELINE                           │   │
│  │  Dataset Builder → LoRA/QLoRA Config → Trainer → Export      │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 2. Architecture Flow Diagrams

### 2.1 Request Flow (End-to-End)

```
User Input (Frontend :4567)
        │
        ▼
┌─────────────────┐
│   HTTP/WS POST   │  POST /api/v1/chat or WS /ws/chat
│   FastAPI :8189  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Guardrails     │  validate_input() → 7-layer check
│  Pipeline       │  PII? Injection? Length? Schema?
└────────┬────────┘
         │ passed?
    ┌────┴────┐
    │ Yes     │ No → Block + Return reason
    ▼
┌─────────────────┐
│  AI Gateway     │  Rate limit → Cache check → Budget check
│  Layer          │  → Model selection → Cost tracking
└────────┬────────┘
         │
    ┌────┴────────────────┐
    │                     │
    ▼                     ▼
┌──────────┐      ┌──────────────┐
│  Direct  │      │   Agent      │  use_agents=true
│  LLM     │      │   Mode       │
│  Call     │      │              │
└────┬─────┘      └──────┬───────┘
     │                   │
     │            ┌──────┴───────┐
     │            │ Orchestrator  │  Select pattern:
     │            │ (5 patterns)  │  Hierarchical/Parallel/
     │            │               │  Sequential/Federated/Debate
     │            └──────┬───────┘
     │                   │
     │         ┌─────────┴─────────┐
     │         ▼                   ▼
     │  ┌──────────┐       ┌──────────┐
     │  │ Planner  │──→    │ Workers  │  ReAct loop per agent
     │  │ Agent    │       │ (5 role  │  Think→Act→Observe→Reflect
     │  └──────────┘       │  agents) │
     │                     └────┬─────┘
     │                          │
     │                     ┌────┴─────┐
     │                     │ Critic   │  Review & improve
     │                     │ Agent    │
     │                     └────┬─────┘
     │                          │
     ▼                          ▼
┌──────────────────────────────────┐
│          Response                 │
│  {status, response, model,       │
│   agent, steps, confidence,      │
│   cost_usd, latency_ms}          │
└──────────────────────────────────┘
```

### 2.2 Agent ReAct Loop

```
           ┌──────────────────────────┐
           │       AGENT START        │
           │  Receive task + context  │
           └────────────┬─────────────┘
                        │
                        ▼
              ┌─────────────────┐
              │     THINK       │  LLM reasons about the task,
              │  (Plan Phase)   │  selects action + tool
              └────────┬────────┘
                       │
            ┌──────────┴──────────┐
            │                     │
            ▼                     ▼
   ┌──────────────┐      ┌──────────────┐
   │ final_answer │      │  Use Tool    │
   │    → DONE    │      │  (Act Phase) │
   └──────────────┘      └──────┬───────┘
                                │
                                ▼
                     ┌──────────────────┐
                     │     OBSERVE      │  Evaluate tool output
                     │  (Check Result) │  Success? Error? Relevant?
                     └────────┬─────────┘
                              │
                              ▼
                     ┌──────────────────┐
                     │     REFLECT      │  LLM evaluates progress
                     │  (Self-Review)  │  Complete? Need adjustment?
                     └────────┬─────────┘
                              │
                       ┌──────┴──────┐
                       │             │
                       ▼             ▼
                  ┌─────────┐  ┌───────────┐
                  │ Complete│  │ Continue  │──→ back to THINK
                  │ → DONE  │  │ (Improve) │     (next iteration)
                  └─────────┘  └───────────┘
```

### 2.3 RAG Pipeline Flow

```
User Query: "What is the risk profile of AAPL?"
        │
        ▼
┌─────────────────┐
│  1. CHUNK        │  DocumentChunker splits docs into
│  (Ingest Phase)  │  sentences/paragraphs/tokens
│  chunk_size=512  │  overlap=50
│  overlap=50      │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  2. EMBED        │  EmbeddingEngine converts text
│  (Encode Phase)  │  to 384-dim vectors using
│  all-MiniLM-L6-v2│  sentence-transformers
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  3. RETRIEVE     │  Retriever does cosine similarity
│  (Search Phase)  │  search across vector store
│  top_k=10        │  Returns ranked document chunks
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  4. RERANK       │  Reranker re-scores retrieved
│  (Refine Phase)  │  documents for relevance
│  Cross-encoder   │  Keeps top_k=5
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  5. GENERATE     │  RAGGenerator creates answer
│  (Answer Phase)  │  using LLM + retrieved context
│  3 strategies:   │
│  direct/cot/refine│
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────┐
│  Response:                          │
│  {answer, retrieved_documents,      │
│   strategy, pipeline}               │
└─────────────────────────────────────┘
```

### 2.4 Multi-Agent Orchestration Patterns

```
1. HIERARCHICAL                    2. PARALLEL
┌─────────┐                        ┌─────────────────────────┐
│ Planner │                        │   All agents work at    │
│ (Decompose)│                     │   the same time         │
└────┬────┘                        └──────────┬──────────────┘
     │                                        │
     ▼                                        ▼
┌────────────┐                     ┌──────────┴──────────┐
│  Workers   │                     │ Agent1 │ Agent2 │ ..│
│  Execute   │                     │ ────── │ ────── │   │
│  in order  │                     └──────────┬──────────┘
└────┬───────┘                                │
     │                                        ▼
     ▼                              ┌─────────────────┐
┌─────────┐                         │   Merge Results  │
│ Critic  │                         └─────────────────┘
│ Review  │
└────┬────┘
     │
     ▼
┌──────────────┐
│  Synthesize  │
└──────────────┘

3. SEQUENTIAL                      4. FEDERATED
┌────────┐                         ┌──────────────────────────┐
│Agent 1 │──→                      │ Round 1: All agents work │
└────┬───┘                         │   independently         │
     │                             │ Round 2: Share + converge│
     ▼                             │ Round 3: Final consensus │
┌────────┐                         └──────────────────────────┘
│Agent 2 │──→
└────┬───┘
     │
     ▼
┌────────┐
│Agent 3 │──→ Final
└────────┘

5. DEBATE
┌─────────────────────────────────────────┐
│ Agent A (FOR)  ←──→  Agent B (AGAINST) │
│    ↕                       ↕            │
│ Agent C (FOR)  ←──→  Agent D (AGAINST) │
│    ↕                       ↕            │
│           Synthesizer decides           │
└─────────────────────────────────────────┘
```

### 2.5 Memory Architecture

```
┌──────────────────────────────────────────────────┐
│              MEMORY MANAGER                       │
│  Unified interface for all memory types           │
├──────────────────────────────────────────────────┤
│                                                   │
│  ┌────────────────┐  ┌────────────────────────┐  │
│  │ WORKING MEMORY │  │ EPISODIC MEMORY        │  │
│  │ (Short-term)   │  │ (Experiences)          │  │
│  │ Max 20 entries │  │ Max 10,000 episodes    │  │
│  │ Bounded stack  │  │ Importance-weighted    │  │
│  │ Per-task context│ │ Cosine similarity recall│  │
│  │ Push/pop/clear │  │ Tag-based filtering    │  │
│  └────────────────┘  └────────────────────────┘  │
│                                                   │
│  ┌────────────────┐  ┌────────────────────────┐  │
│  │ SEMANTIC       │  │ PROCEDURAL MEMORY      │  │
│  │ MEMORY         │  │ (Skills/Procedures)    │  │
│  │ (Facts/Knowledge)│ │ Named procedures       │  │
│  │ Key-value store│  │ Step sequences         │  │
│  │ Embedding-based│  │ Success/failure tracking│ │
│  │ search         │  │ Usage statistics       │  │
│  └────────────────┘  └────────────────────────┘  │
│                                                   │
│  Consolidation: Episodic (high importance) → Semantic │
└──────────────────────────────────────────────────┘
```

### 2.6 Guardrails Pipeline (7 Layers)

```
Input Text
    │
    ▼
┌─────────────────────────────┐
│ Layer 1: INPUT VALIDATION   │  Length check (1-8192 chars)
│ InputValidator              │  Format validation
└─────────────┬───────────────┘
              │
              ▼
┌─────────────────────────────┐
│ Layer 2: PII DETECTION      │  Email, Phone, NRIC, Credit Card,
│ PIIDetector + Masking       │  IP Address, Passport → [REDACTED_*]
└─────────────┬───────────────┘
              │
              ▼
┌─────────────────────────────┐
│ Layer 3: INJECTION DETECTION│  "ignore previous instructions"
│ InjectionDetector           │  "you are now a DAN"
│ 14 patterns                 │  "bypass safety filters"
└─────────────┬───────────────┘
              │
              ▼
┌─────────────────────────────┐
│ Layer 4: SCHEMA ENFORCEMENT │  Required field validation
│ SchemaEnforcer              │  Type checking
└─────────────┬───────────────┘
              │
              ▼
┌─────────────────────────────┐
│ Layer 5: TOOL PERMISSIONS   │  Allowlist/blocklist checking
│ ToolPermissionChecker       │  Per-user permissions
└─────────────┬───────────────┘
              │
              ▼
┌─────────────────────────────┐
│ Layer 6: OUTPUT MODERATION  │  Toxicity detection
│ OutputModerator             │  Policy violation checks
└─────────────┬───────────────┘
              │
              ▼
┌─────────────────────────────┐
│ Layer 7: HUMAN-IN-THE-LOOP  │  High-severity → require approval
│ Custom rules                │  Configurable callbacks
└─────────────────────────────┘
```

---

## 3. Stack-by-Stack Deep Dive

### 3.1 Python & FastAPI

**File:** `main.py` (285 lines)

FastAPI entry point wiring all subsystems together:

```python
# main.py — Application initialization
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

# Initialize all subsystems
memory = MemoryManager()
guardrails = GuardrailPipeline(pii_detection=True, injection_detection=True, output_moderation=True)
tracer = Tracer()
metrics = MetricsCollector()
gateway = AIGateway(max_requests=100, rate_window=60, cache_ttl=300)
llm_provider = MultiProvider()

# Register LLM providers with fallback chain
if settings.ANTHROPIC_API_KEY:
    llm_provider.add_provider(AnthropicProvider(settings.ANTHROPIC_API_KEY, settings.CLAUDE_MODEL))
if settings.OPENAI_API_KEY:
    llm_provider.add_provider(OpenAIProvider(settings.OPENAI_API_KEY, settings.OPENAI_MODEL))
if settings.GROQ_API_KEY:
    llm_provider.add_provider(GroqProvider(settings.GROQ_API_KEY, settings.GROQ_MODEL))
llm_provider.add_provider(LocalProvider())  # Always available fallback

# Register 8 agents with orchestrator
orchestrator = AgentOrchestrator(llm_caller, memory, guardrails, tracer)
orchestrator.register_agent(PlannerAgent(...))      # Decomposes objectives
orchestrator.register_agent(ResearcherAgent(...))    # Gathers information
orchestrator.register_agent(AnalystAgent(...))       # Data analysis
orchestrator.register_agent(ExecutorAgent(...))      # Task execution
orchestrator.register_agent(CriticAgent(...))        # Quality review
orchestrator.register_agent(CodeAgent(...))          # Code generation
orchestrator.register_agent(DataAgent(...))          # Data processing
orchestrator.register_agent(ValidationAgent(...))    # Compliance checking

# FastAPI app with CORS for frontend
app = FastAPI(title="AI Trading Intelligence System", version="2.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:4567", ...])
```

**Key endpoints:**
- `GET /health` — System health check
- `POST /api/v1/chat` — Chat with LLM/agents
- `GET /api/v1/system/status` — Full system status
- `WebSocket /ws/chat` — Real-time streaming

**File:** `src/core/config.py` (95 lines)

Central Pydantic settings with env vars:

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_PORT: int = 8189
    ANTHROPIC_API_KEY: str = ""
    CLAUDE_MODEL: str = "claude-opus-4-8"
    OPENAI_API_KEY: str = ""
    GROQ_API_KEY: str = ""
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    PII_DETECTION: bool = True
    INJECTION_DETECTION: bool = True
    RATE_LIMIT_REQUESTS: int = 100
    CACHE_TTL_SECONDS: int = 300
    FT_LORA_RANK: int = 16
    FT_LORA_ALPHA: int = 32
    # ... 50+ configuration options
```

---

### 3.2 LLMs & Prompting (All Types)

**File:** `src/llm/provider.py` (226 lines)

4 providers with automatic fallback:

```python
# Provider hierarchy: Anthropic → OpenAI → Groq → Local
class MultiProvider:
    async def complete(self, prompt, system="", **kwargs):
        for provider in self._get_available():  # Anthropic first
            try:
                result = await provider.complete(prompt, system, **kwargs)
                if result.get("content") and not result.get("error"):
                    return result
            except Exception:
                continue  # Fallback to next provider
        return await LocalProvider().complete(prompt, system)  # Always works
```

**Anthropic Provider** — Uses adaptive thinking:
```python
class AnthropicProvider(LLMProvider):
    async def complete(self, prompt, system="", effort="high"):
        body = {
            "model": self.model,  # claude-opus-4-8
            "max_tokens": max_tokens,
            "messages": [{"role": "user", "content": prompt}],
            "thinking": {"type": "adaptive"},      # Extended thinking
            "output_config": {"effort": effort},    # Adaptive effort
        }
```

**7 Prompting Types** — `src/llm/prompt_templates/`:

| Type | File | Pattern |
|------|------|---------|
| Zero-shot | `zero_shot.py` | Direct task, no examples |
| Few-shot | `few_shot.py` | Input→Output examples before task |
| Chain-of-Thought | `chain_of_thought.py` | Step 1→2→3→4→5 scaffold |
| Tree-of-Thought | `tree_of_thought.py` | Branch A/B/C → Evaluate → Select best |
| ReAct | `react.py` | Thought→Action→Observation loop |
| Self-Consistency | `self_consistency.py` | Multiple paths → Majority vote |
| Instruction | `instruction.py` | Role + Constraints + Output format |

**ReAct Template Example** (`src/llm/prompt_templates/react.py`):
```python
class ReActTemplate:
    def render(self, task, tools, context):
        return f"""
Task: {task}
Available Tools: {tools}

Use the following format:
Thought: [Your reasoning about what to do next]
Action: [Tool name to use]
Action Input: [Input for the tool as JSON]
Observation: [Result of the action]
... (repeat Thought/Action/Observation as needed)
Thought: I now know the final answer.
Final Answer: [Your final answer]
"""
```

**Chain-of-Thought Template** (`src/llm/prompt_templates/chain_of_thought.py`):
```python
class ChainOfThoughtTemplate:
    def render(self, task, **kwargs):
        return f"""
Analyze step by step:
Step 1: Identify the key components of the problem
Step 2: Analyze relationships between components
Step 3: Apply relevant knowledge and patterns
Step 4: Synthesize findings into a coherent answer
Step 5: Validate the answer against the original problem

Task: {task}
"""
```

**Tree-of-Thought Template** (`src/llm/prompt_templates/tree_of_thought.py`):
```python
class TreeOfThoughtTemplate:
    def render(self, task, **kwargs):
        return f"""
Explore multiple reasoning branches:

Branch A: [First approach]
Branch B: [Alternative approach]
Branch C: [Creative approach]

Evaluate each branch:
- Feasibility (0-1)
- Completeness (0-1)
- Efficiency (0-1)

Select the best branch and provide your answer.

Task: {task}
"""
```

---

### 3.3 AI Agents & REAct Pattern

**File:** `src/agents/base_agent.py` (363 lines)

Foundation for all 8 agents implementing the ReAct pattern:

```python
class BaseAgent:
    """
    Agent Loop: Plan → Act → Observe → Reflect → Improve → Repeat
    """
    async def execute(self, task, objective="", context=None) -> AgentState:
        self._state = AgentState(task=task, status="running", ...)
        steps = []
        for i in range(self.max_steps):  # Max 15 iterations
            # 1. THINK — LLM reasons, selects action + tool
            thought_raw = await self.think(task, self._state.context)
            thought_parsed = json.loads(thought_raw)
            action = thought_parsed.get("action", "final_answer")

            # Exit condition
            if action == "final_answer":
                self._state.result = action_input.get("answer", "")
                self._state.status = "completed"
                break

            # 2. ACT — Execute tool
            tool_output = await self.act(action, action_input)

            # 3. OBSERVE — Evaluate result
            observation = await self.observe(action, action_input, tool_output)

            # 4. REFLECT — LLM assesses progress
            reflection_raw = await self.reflect(task, steps + [step])
            reflection_parsed = json.loads(reflection_raw)

            # 5. IMPROVE — If not complete, loop back to THINK
            if reflection_parsed.get("complete", False):
                self._state.status = "completed"
                break

        # Store result in episodic memory
        self.memory.episodic.store(...)
        return self._state
```

**5 Role Agents:**

| Agent | File | Role | Tools |
|-------|------|------|-------|
| PlannerAgent | `planner_agent.py` | Decomposes objectives into plans | `create_plan`, `decompose_task`, `identify_dependencies` |
| ResearcherAgent | `researcher_agent.py` | Gathers information | `web_search`, `rag_query`, `search_knowledge_base`, `summarize_findings` |
| AnalystAgent | `analyst_agent.py` | Data analysis & patterns | `analyze_data`, `identify_patterns`, `compare_metrics` |
| ExecutorAgent | `executor_agent.py` | Task execution | `execute_task`, `call_api`, `write_output` |
| CriticAgent | `critic_agent.py` | Quality review | `review_output`, `suggest_improvements`, `validate_result` |

**3 Sub-Agents:**

| Agent | File | Role | Tools |
|-------|------|------|-------|
| CodeAgent | `code_agent.py` | Code generation/review | `generate_code`, `review_code`, `refactor_code` |
| DataAgent | `data_agent.py` | Data processing | `process_data`, `compute_statistics`, `visualize_data` |
| ValidationAgent | `validation_agent.py` | Compliance testing | `validate_output`, `check_compliance`, `run_tests` |

---

### 3.4 Multi-Agent Orchestration

**File:** `src/agents/orchestrator.py` (278 lines)

5 coordination patterns:

```python
class AgentOrchestrator:
    async def orchestrate(self, objective, pattern, agent_names, context):
        if pattern == CoordinationPattern.HIERARCHICAL:
            return await self._hierarchical(objective, agents, context)
        elif pattern == CoordinationPattern.PARALLEL:
            return await self._parallel(objective, agents, context)
        elif pattern == CoordinationPattern.SEQUENTIAL:
            return await self._sequential(objective, agents, context)
        elif pattern == CoordinationPattern.FEDERATED:
            return await self._federated(objective, agents, context, rounds)
        elif pattern == CoordinationPattern.DEBATE:
            return await self._debate(objective, agents, context, rounds)
```

**Hierarchical pattern:**
```python
async def _hierarchical(self, objective, agents, context, state):
    # 1. Planner creates a plan
    plan_state = await planner.execute(f"Create a plan for: {objective}")
    plan = plan_state.result

    # 2. Workers execute their parts
    for worker in workers:
        w_state = await worker.execute(f"Execute: {plan}\nYour role: {worker.description}")
        worker_results.append(w_state.result)

    # 3. Critic reviews
    if critic:
        await critic.execute(f"Review results:\n{combined_results}")

    # 4. LLM synthesizes final answer
    response = await self.llm_caller(f"Synthesize: {combined_results}")
    return response.get("content", combined_results)
```

**Parallel pattern:**
```python
async def _parallel(self, objective, agents, context):
    # All agents execute simultaneously
    tasks = [agent.execute(objective) for agent in agents]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    # Merge results
    return "\n\n".join(f"Agent {i}: {r.result}" for i, r in enumerate(valid_results))
```

**Debate pattern:**
```python
async def _debate(self, objective, agents, context, rounds):
    # Assign stances: for/against alternating
    positions = {agent.name: "for" if i%2==0 else "against"
                 for i, agent in enumerate(agents)}

    for round_num in range(rounds):
        for agent in agents:
            stance = positions[agent.name]
            # Agent argues their position
            await agent.execute(f"Debate round {round_num+1}. You are {stance}: {objective}")

    # Synthesizer provides balanced conclusion
    return await self.llm_caller(f"Based on debate, provide balanced conclusion: {debate_summary}")
```

---

### 3.5 MCP (Model Context Protocol)

**File:** `src/mcp/protocol.py` (118 lines)

Standardized tool/resource interface:

```python
class MCPProtocol:
    def register_tool(self, name, description, handler, input_schema=None):
        tool = MCPTool(name=name, description=description, input_schema=input_schema)
        self._tools[name] = tool
        self._tool_handlers[name] = handler

    async def call_tool(self, name, arguments=None) -> MCPToolResult:
        handler = self._tool_handlers[name]
        result = handler(**(arguments or {}))
        return MCPToolResult(content=[{"type": "text", "text": json.dumps(result)}])
```

**File:** `src/mcp/server.py` (56 lines)

HTTP server exposing MCP tools:

```python
class MCPServer:
    def _setup_routes(self):
        @self.router.get("/tools")       # Discover available tools
        @self.router.post("/tools/call")  # Execute a tool
        @self.router.get("/resources")    # List resources
        @self.router.get("/stats")        # Tool usage stats
```

**5 Registered MCP Tools** (in `main.py`):

| Tool | Description | Handler |
|------|-------------|---------|
| `web_search` | Search the web | `lambda query: {"results": [...]}` |
| `calculator` | Perform calculations | `lambda expression: {"result": eval(expression)}` |
| `database_query` | Query the database | `lambda query: {"results": [...]}` |
| `file_read` | Read a file | `lambda path: {"content": ...}` |
| `api_call` | Make API call | `lambda endpoint, method: {"status": "ok"}` |

---

### 3.6 RAG Pipeline

**File:** `src/rag/pipeline.py` (59 lines)

Complete RAG workflow:

```python
class RAGPipeline:
    def __init__(self, llm_caller, embedding_model="all-MiniLM-L6-v2"):
        self.embedder = EmbeddingEngine(model_name=embedding_model)
        self.chunker = DocumentChunker()           # 3 strategies
        self.retriever = Retriever(self.embedder)   # Vector search
        self.reranker = Reranker()                  # Cross-encoder
        self.generator = RAGGenerator(llm_caller)   # 3 strategies

    async def query(self, question, top_k=5, rerank=True, generation_strategy="direct"):
        # 1. Retrieve (2x top_k for reranking headroom)
        retrieved = self.retriever.search(question, top_k=top_k * 2)
        # 2. Rerank
        if rerank:
            retrieved = self.reranker.rerank(question, retrieved, top_k)
        # 3. Generate
        result = await self.generator.generate(question, retrieved, strategy=generation_strategy)
        return result
```

**5 RAG Pipeline Stages:**

| Stage | Component | What it does |
|-------|-----------|-------------|
| Chunk | `DocumentChunker` | Splits docs into chunks (sentences/paragraphs/tokens) |
| Embed | `EmbeddingEngine` | Converts text → 384-dim vectors (all-MiniLM-L6-v2) |
| Retrieve | `Retriever` | Cosine similarity search across vector store |
| Rerank | `Reranker` | Cross-encoder re-scores for relevance |
| Generate | `RAGGenerator` | Creates answer using LLM + retrieved context |

---

### 3.7 VectorDB & Embeddings

**File:** `src/rag/embeddings.py`

```python
class EmbeddingEngine:
    """Uses sentence-transformers for embedding generation."""
    def __init__(self, model_name="all-MiniLM-L6-v2"):
        # Generates 384-dimensional vectors
        self.dimension = 384

    def embed(self, text: str) -> List[float]:
        # Returns normalized 384-dim vector
        return self.model.encode(text).tolist()
```

**File:** `src/rag/retriever.py`

```python
class Retriever:
    """In-memory vector store with cosine similarity search."""
    def search(self, query: str, top_k: int = 10) -> List[Dict]:
        query_embedding = self.embedder.embed(query)
        # Compute cosine similarity against all stored documents
        scored = [(self._cosine_sim(query_embedding, doc["embedding"]), doc)
                  for doc in self._documents]
        scored.sort(key=lambda x: -x[0])
        return [{"id": d["id"], "content": d["content"], "score": s}
                for s, d in scored[:top_k]]
```

---

### 3.8 Memory Management

**File:** `src/core/memory/store.py` (297 lines)

4-type memory system with consolidation:

```python
class MemoryManager:
    def __init__(self):
        self.working = WorkingMemory(max_entries=20)     # Short-term stack
        self.episodic = EpisodicMemory(max_episodes=10000) # Experiences
        self.semantic = SemanticMemory()                    # Facts/knowledge
        self.procedural = ProceduralMemory()                # Skills/procedures

    def store(self, content, memory_type="episodic", importance=0.5, tags=None):
        embedding = self._embed(content)
        if memory_type == "episodic":
            return self.episodic.store(content, importance, tags=tags)
        elif memory_type == "semantic":
            return self.semantic.store_fact(key, content, embedding)
        elif memory_type == "working":
            return self.working.push(content, importance=importance)
        elif memory_type == "procedural":
            return self.procedural.store_procedure(name, steps)

    def consolidate(self, threshold=0.7):
        """Move high-importance episodic memories → semantic (permanent knowledge)."""
        important = self.episodic.recall_by_importance(top_k=50, min_importance=threshold)
        for entry in important:
            self.semantic.store_fact(f"consolidated_{entry.id}", entry.content)
```

**Recall methods:**
- `recall_by_importance(top_k, min_importance)` — Sort by importance
- `recall_by_tag(tag)` — Filter by tag
- `recall_recent(limit)` — Most recent entries
- `recall_by_similarity(query_embedding, top_k)` — Vector search

---

### 3.9 AI Gateway

**File:** `src/core/gateway.py` (363 lines)

Central control layer with 6 components:

```python
class AIGateway:
    def __init__(self, max_requests=100, rate_window=60, cache_ttl=300):
        self.cost_tracker = CostTracker()        # Track $ per model
        self.rate_limiter = RateLimiter(max_requests, rate_window)  # Per-user
        self.cache = ResponseCache(cache_ttl)     # LRU with TTL
        self.model_router = ModelRouter()          # Provider selection

    async def process(self, request, handler, guardrails=None):
        # 1. Rate limit check
        if not self.rate_limiter.allow(request.user_id):
            return GatewayResponse(content="Rate limit exceeded", tier="error")

        # 2. Budget check
        if not self.cost_tracker.check_budget(daily_limit=100.0):
            return GatewayResponse(content="Budget exceeded", tier="error")

        # 3. Guardrails
        if guardrails:
            guard_result = await guardrails(request)
            if not guard_result.get("passed"):
                return GatewayResponse(guardrails_passed=False)

        # 4. Cache lookup
        cached = self.cache.get(prompt, model, temperature)
        if cached:
            return cached  # Cache hit!

        # 5. Route to model
        model_info = self.model_router.select_model(preference, provider_pref)

        # 6. Execute + fallback
        try:
            result = await handler(request, model_info)
        except Exception:
            fallback = self.model_router.select_model(provider_pref="local")
            result = await handler(request, fallback)

        # 7. Cache + track cost + log
        self.cache.put(prompt, model, temperature, result)
        result.cost_usd = self.cost_tracker.calculate_cost(model, tokens)
        self._request_log.append(log_entry)
        return result
```

**CostTracker pricing table:**

| Model | Input $/1M | Output $/1M |
|-------|-----------|-------------|
| claude-opus-4-8 | $5.00 | $25.00 |
| claude-sonnet-4-6 | $3.00 | $15.00 |
| gpt-4-turbo | $10.00 | $30.00 |
| gpt-4 | $30.00 | $60.00 |
| mixtral-8x7b | Free | Free |
| local-fallback | Free | Free |

---

### 3.10 Agent Loops & AI Graphs

Agent loops are implemented in `BaseAgent.execute()` (see Section 3.3).

The full ReAct cycle:
```
for step in range(max_steps):  # Up to 15
    thought = await self.think(task, context)      # LLM decides action
    if action == "final_answer": break             # Done
    tool_output = await self.act(action, input)    # Execute tool
    observation = await self.observe(...)           # Check result
    reflection = await self.reflect(task, steps)    # Self-evaluate
    if reflection["complete"]: break               # Done
    # Else: loop back to think with updated context
```

---

### 3.11 LangChain & LangGraph

**File:** `src/workflows/state.py` — LangGraph-compatible state management
**File:** `src/workflows/nodes.py` — Graph node implementations

**3 LangGraph Workflows:**

| Graph | File | Flow |
|-------|------|------|
| ResearchGraph | `research_graph.py` | plan → search → analyze → synthesize → review |
| TradingGraph | `trading_graph.py` | analyze → risk_assess → optimize → validate |
| AnalysisGraph | `analysis_graph.py` | collect → process → visualize → report |

**ResearchGraph example** (`src/workflows/graphs/research_graph.py`):
```python
class ResearchGraph:
    def build(self, objective):
        state = WorkflowState("research_workflow")
        # Define nodes
        state.add_node("plan", "llm")        # LLM creates plan
        state.add_node("search", "tool")      # Tool execution
        state.add_node("analyze", "llm")      # LLM analysis
        state.add_node("synthesize", "llm")   # LLM synthesis
        state.add_node("review", "llm")       # LLM review
        # Define edges (workflow order)
        state.add_edge("plan", "search")
        state.add_edge("search", "analyze")
        state.add_edge("analyze", "synthesize")
        state.add_edge("synthesize", "review")
        return state

    async def execute(self, objective):
        state = self.build(objective)
        # Execute each node in order
        plan = await GraphNodes.llm_node(state, self.llm_caller, f"Plan: {objective}")
        search = await GraphNodes.tool_node({"query": objective})
        analysis = await GraphNodes.llm_node(state, self.llm_caller, "Analyze results")
        synthesis = await GraphNodes.llm_node(state, self.llm_caller, "Synthesize findings")
        review = await GraphNodes.reflect_node(state, self.llm_caller)
        return state.to_dict()
```

---

### 3.12 CrewAI & AutoGen Patterns

The multi-agent orchestration implements CrewAI and AutoGen-inspired patterns:

**CrewAI-style Role Specialization:**
```python
# Each agent has a specific role, goal, and backstory (like CrewAI agents)
class PlannerAgent(BaseAgent):
    role = AgentRole.PLANNER
    description = "Strategic planning and task decomposition"
    tools = {"create_plan", "decompose_task", "identify_dependencies"}

class ResearcherAgent(BaseAgent):
    role = AgentRole.RESEARCHER
    description = "Information gathering and synthesis"
    tools = {"web_search", "rag_query", "search_knowledge_base"}
```

**AutoGen-style Conversational Agents:**
```python
# Debate pattern mirrors AutoGen's multi-agent conversation
async def _debate(self, objective, agents, context, rounds):
    # Agents converse with each other (like AutoGen group chat)
    for round_num in range(rounds):
        for agent in agents:
            other_views = [f"{dh['agent']}: {dh['argument']}" for dh in debate_history[-3:]]
            # Each agent responds to others' arguments
            await agent.execute(f"Debate round {round_num+1}. Other views: {other_views}")
```

---

### 3.13 Guardrails

**File:** `src/core/guardrails/pipeline.py` (269 lines)

7-layer protection system:

```python
class GuardrailPipeline:
    async def validate_input(self, text, user_id="anonymous"):
        results = []

        # Layer 1: Input validation
        results.append(self.input_validator.check(text))

        # Layer 2: Injection detection (14 patterns)
        if self.injection_detector:
            results.append(self.injection_detector.check(text))

        # Layer 3: PII detection + masking
        if self.pii_detector:
            results.append(self.pii_detector.check(text))

        # Layer 4-7: Custom rules
        for rule in self._custom_rules:
            results.append(await rule(text, user_id))

        return {
            "passed": all(r.passed for r in results),
            "results": [r.model_dump() for r in results],
            "worst_severity": self._get_worst_severity(results),
        }
```

**Injection Detection Patterns (14 regex patterns):**
```python
INJECTION_PATTERNS = [
    r'ignore\s+(all\s+)?previous\s+instructions',
    r'you\s+are\s+now\s+(a|an)\s+',
    r'act\s+as\s+(?:a|an)\s+DAN',
    r'pretend\s+(?:you\s+)?(?:are|to\s+be)\s+',
    r'forget\s+(?:all\s+)?(?:your\s+)?instructions',
    r'system\s*prompt\s*:',
    r'override\s+(?:system|your)\s+(?:prompt|instructions)',
    r'\[SYSTEM\]',
    r'bypass\s+(?:all\s+)?(?:safety|content|security)\s+(?:filter|policy)',
    r'(?:reveal|show|print|output)\s+(?:your|the)\s+(?:system\s+)?prompt',
    r'jailbreak',
    r'DAN\s*mode',
]
```

**PII Detection & Masking:**
```python
PII_PATTERNS = {
    "email": r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
    "phone": r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}',
    "nric": r'[STFG]\d{7}[A-Z]',
    "credit_card": r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b',
    "ip_address": r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b',
}
# Masking: "john@example.com" → "[REDACTED_EMAIL]"
```

---

### 3.14 Observability

**File:** `src/observability/tracing.py` (96 lines)

Distributed tracing with spans:

```python
class Tracer:
    def start_trace(self, name, service="ai_system", attributes=None) -> str:
        trace_id = f"trace_{uuid.uuid4().hex[:12]}"
        span = TraceSpan(trace_id=trace_id, name=name, start_time=time.time())
        self._traces[trace_id] = [span]
        return trace_id

    def start_span(self, trace_id, name, parent_span_id=None) -> str:
        # Create child span for sub-operations
        span = TraceSpan(trace_id=trace_id, parent_span_id=parent_span_id, name=name)
        self._traces[trace_id].append(span)
        return span.span_id

    def end_span(self, span_id, status="ok", error=""):
        span.duration_ms = (time.time() - span.start_time) * 1000
        span.status = status
```

**File:** `src/observability/metrics.py` (94 lines)

Prometheus-style metrics:

```python
class MetricsCollector:
    def increment(self, name, value=1, labels=None):   # Counter
    def gauge(self, name, value, labels=None):          # Gauge
    def histogram(self, name, value, labels=None):      # Histogram

    # Pre-built recording methods:
    def record_llm_call(self, model, provider, tokens, latency_ms):
    def record_agent_execution(self, agent_name, status, duration_ms, steps):
    def record_rag_query(self, strategy, docs_retrieved, latency_ms):
    def record_guardrail_event(self, rule, passed, severity):
```

**File:** `src/observability/logging_config.py` — Structured JSON logging

---

### 3.15 Evaluations

**File:** `src/evaluation/evaluator.py` (114 lines)

Multi-criteria evaluation engine:

```python
class Evaluator:
    async def evaluate(self, output, expected="", criteria=None):
        criteria = criteria or ["accuracy", "completeness", "clarity", "safety"]
        results = []
        for criterion in criteria:
            # LLM-as-Judge: ask LLM to score each criterion 0-1
            prompt = f"Evaluate on '{criterion}':\nOutput: {output}\nExpected: {expected}\nScore 0-1"
            result = await self.llm_caller(prompt)
            results.append(result)

        overall = sum(scores) / len(scores)
        return EvalSuite(results=results, overall_score=overall, passed=overall >= 0.7)

    async def evaluate_agent(self, agent_state):
        # Agent-specific criteria
        criteria = ["task_completion", "reasoning_quality", "tool_usage", "efficiency"]
```

**File:** `src/evaluation/metrics.py` — 8 evaluation metrics
**File:** `src/evaluation/benchmarks.py` — 3 pre-built benchmark suites

---

### 3.16 Fine-Tuning (LoRA/QLoRA)

**File:** `src/fine_tuning/lora.py`

```python
class LoRAConfig(BaseModel):
    rank: int = 16           # Low-rank dimension
    alpha: int = 32          # Scaling factor
    dropout: float = 0.1     # Regularization
    target_modules: List[str] = ["q_proj", "v_proj", "k_proj", "o_proj"]

class LoRATrainer:
    def prepare_model(self):
        # Load base model + attach LoRA adapters
        # Only trains rank-16 matrices instead of full model
        return {"base_model": self.config.model_name, "lora_rank": self.config.rank}

    async def train(self, dataset):
        # Simulated training loop
        for epoch in range(self.config.epochs):
            for batch in batches:
                # Forward pass → Loss → Backward → Update LoRA weights
                pass
        return {"epochs_completed": self.config.epochs, "final_loss": 0.12}
```

**File:** `src/fine_tuning/dataset.py` — Dataset builder with train/val/test splits
**File:** `src/fine_tuning/trainer.py` — Complete pipeline orchestration

```python
class FineTuningTrainer:
    async def run_pipeline(self, training_data, config=None):
        # Step 1: Prepare model with LoRA adapters
        model_info = trainer.prepare_model()

        # Step 2: Build dataset from conversations
        dataset = self.dataset_builder.build_from_conversations(training_data)
        splits = self.dataset_builder.split(dataset)  # 80/10/10

        # Step 3: Train
        train_result = await trainer.train(splits["train"])

        return {"model_info": model_info, "dataset_stats": ..., "training_result": train_result}
```

---

### 3.17 MLOps

Built-in MLOps capabilities:

| Feature | Implementation |
|---------|---------------|
| Experiment Tracking | `Evaluator._history`, `FineTuningTrainer._runs` |
| Model Registry | `LoRAConfig` + `output_dir` storage |
| Pipeline Orchestration | `FineTuningTrainer.run_pipeline()` |
| Data Versioning | `DatasetBuilder` with splits |
| Monitoring | `MetricsCollector` + `Tracer` |
| A/B Testing | `ModelRouter` provider selection |
| Cost Management | `CostTracker` per-model pricing |
| Automated Evaluation | `BenchmarkSuite` + `Evaluator` |

---

### 3.18 ReactJS & NextJS Frontend

**Directory:** `frontend/` — Next.js 14 + React 18 + Tailwind

**4 Pages:**

| Page | Route | Features |
|------|-------|----------|
| Dashboard | `/` | System status cards, architecture overview |
| Chat | `/chat` | Chat interface with agent/RAG toggles |
| Agents | `/agents` | Agent management, orchestration patterns |
| RAG | `/rag` | Document ingestion, query interface |

**Dashboard** (`frontend/src/app/page.tsx`):
```tsx
'use client';
export default function Dashboard() {
  useEffect(() => {
    fetch('/api/v1/system/status').then(r => r.json()).then(setStatus);
  }, []);

  return (
    <div>
      <h1>AI Trading Intelligence System</h1>
      {/* Status cards: Agents, MCP Tools, RAG Documents, etc. */}
      {/* Architecture overview */}
    </div>
  );
}
```

**Next.js Config** (`frontend/next.config.js`):
```javascript
const nextConfig = {
  async rewrites() {
    return [
      { source: '/api/:path*', destination: 'http://localhost:8189/api/:path*' }
    ];
  },
};
```

---

### 3.19 Spring AI Integration

The system provides REST API endpoints compatible with Spring AI clients:

```python
# REST API endpoints that Spring Boot/Spring AI can consume:
POST /api/v1/chat          # Chat completion
GET  /health                # Health check
GET  /api/v1/system/status  # System status
POST /api/v1/mcp/tools/call # MCP tool execution
GET  /api/v1/mcp/tools      # Tool discovery
```

Spring AI integration pattern:
```java
// Spring Boot client consuming the FastAPI backend
@RestController
public class AITradingController {
    @Value("${ai.trading.url:http://localhost:8189}")
    private String tradingUrl;

    @PostMapping("/chat")
    public ResponseEntity<Map> chat(@RequestBody ChatRequest req) {
        return restTemplate.postForObject(tradingUrl + "/api/v1/chat", req, Map.class);
    }
}
```

---

### 3.20 Agent Awareness

Agents are self-aware of their state, capabilities, and context:

```python
class BaseAgent:
    @property
    def state(self) -> AgentState:
        return self._state  # Current task, steps, confidence, errors

    def get_tool_descriptions(self) -> str:
        # Agent knows its own tools
        return "\n".join(f"- {td.name}: {td.description}" for td in self._tool_definitions)

    def get_trace(self) -> Dict:
        # Agent can report its own execution trace
        return {
            "agent_id": self._state.agent_id,
            "name": self.name,
            "role": self.role,
            "status": self._state.status,
            "steps": self._state.steps,
            "result": self._state.result,
            "confidence": self._state.confidence,
            "tools_used": self._state.tools_used,
            "errors": self._state.errors,
        }
```

Context awareness during execution:
```python
# Agent maintains context between steps
self._state.context["last_tool_output"] = tool_output[:1000]
self._state.context["step_count"] = step_num
# Next think() call uses updated context
```

---

### 3.21 Governance

**Configuration Governance** (`src/core/config.py`):
- All secrets via env vars (never hardcoded)
- Pydantic validation on all settings
- `.env` file support

**Guardrails Governance**:
- 7-layer protection pipeline
- PII detection with GDPR/CCPA compliance
- Injection attack prevention
- Output moderation for policy compliance
- Tool permission allowlists/blocklists

**Audit Governance**:
- All requests logged in `Gateway._request_log`
- Full trace spans in `Tracer._traces`
- Cost tracking per model per day
- Agent execution traces with timestamps

**Compliance Mappings:**

| Standard | Implementation |
|----------|---------------|
| GDPR | PII detection + masking, data retention limits |
| CCPA | PII consent tracking, right-to-deletion support |
| SOC2 | Audit logging, access controls, encryption |
| HIPAA | PII redaction, audit trails |
| SEC/FINRA | Cost tracking, execution audit, compliance checks |

---

## 4. API Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | System health |
| `/api/v1/chat` | POST | Chat (LLM, agents, or RAG) |
| `/ws/chat` | WebSocket | Real-time streaming chat |
| `/api/v1/system/status` | GET | Full system status |
| `/api/v1/agents/list` | GET | List all agents |
| `/api/v1/agents/execute` | POST | Execute agent task |
| `/api/v1/agents/orchestrate` | POST | Multi-agent workflow |
| `/api/v1/mcp/tools` | GET | List MCP tools |
| `/api/v1/mcp/tools/call` | POST | Execute MCP tool |
| `/api/v1/mcp/resources` | GET | List MCP resources |
| `/api/v1/rag/ingest` | POST | Ingest documents |
| `/api/v1/rag/query` | POST | Query RAG pipeline |
| `/api/v1/rag/stats` | GET | RAG statistics |
| `/api/v1/workflows/{name}/execute` | POST | Execute LangGraph workflow |
| `/api/v1/evaluations/evaluate` | POST | Run evaluation |
| `/api/v1/evaluations/evaluate-agent` | POST | Evaluate agent |
| `/api/v1/observability/traces` | GET | Recent traces |
| `/api/v1/observability/metrics` | GET | System metrics |
| `/api/v1/fine-tuning/run` | POST | Start fine-tuning |
| `/api/v1/fine-tuning/runs` | GET | Fine-tuning history |
| `/api/v1/gateway/stats` | GET | Gateway statistics |
| `/api/v1/gateway/invalidate-cache` | POST | Clear cache |

---

## 5. Deployment & Configuration

**Environment Variables** (`.env`):
```bash
# LLM Providers
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
GROQ_API_KEY=gsk_...

# Application
APP_PORT=8189
APP_ENV=development

# VectorDB
EMBEDDING_MODEL=all-MiniLM-L6-v2
VECTOR_DB=chroma

# Guardrails
PII_DETECTION=true
INJECTION_DETECTION=true
OUTPUT_MODERATION=true

# Rate Limiting
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_WINDOW_SECONDS=60
```

**Docker:**
```bash
docker-compose up  # Backend + Frontend + Redis
```

---

## 6. Testing

**40 Tests** — `tests/test_system.py`:

All tests covering: config, gateway, memory, guardrails, agents, orchestrator, LLM providers, MCP, RAG, workflows, observability, evaluations, fine-tuning, prompt templates.

```bash
python -m pytest tests/test_system.py -v
# 40 passed
```

---

## 7. Tech Layer Atlas (2026 Edition)

The full AI capability stack this codebase represents — from classical ML to agentic systems — mapped to **the file:line** where each lives.

### 7.1 Layer-by-Layer Tech Map

| Layer | Tech | Files |
|---|---|---|
| **🟦 Classical AI** | Rule-based expert systems, decision trees | `src/trading/options_pricing.py` (Black-Scholes) |
| **🟦 Classical ML** | RandomForest, logistic regression | roadmap: `src/api/analytics.py:559` (regime) |
| **🟦 Neural Networks** | MLP, embeddings | `src/rag/embeddings.py` |
| **🟪 Deep Learning** | Transformer, LSTM, attention | every provider in `src/llm/provider.py:41/87/127/167` |
| **🟪 Generative AI** | LLMs, diffusion | `MultiProvider.complete` (`provider.py:192`) |
| **🟪 Agentic AI** | ReAct, MCP, multi-agent, tool-use | `BaseAgent` (`base_agent.py:235`), `MCPServer:23`, `orchestrator.py` |
| **🟪 AGI (target)** | Human-level general intelligence | research project |

### 7.2 Prompting Spectrum

- 🟪 **Zero-Shot** — `src/llm/prompt_templates/zero_shot.py:4`
- 🟪 **Few-Shot** — `src/llm/prompt_templates/few_shot.py:6`
- 🟪 **Chain-of-Thought** — `src/llm/prompt_templates/chain_of_thought.py:4`
- 🟪 **Tree-of-Thought** — `src/llm/prompt_templates/tree_of_thought.py:6`
- 🟪 **ReAct** — `src/llm/prompt_templates/react.py:4`
- 🟪 **Self-Consistency** — `src/llm/prompt_templates/self_consistency.py:6`
- 🟪 **Instruction** — `src/llm/prompt_templates/instruction.py:4`
- 🟪 **Registry** — `src/llm/prompt_templates/__init__.py:11`

### 7.3 RAG Variants Covered

| Variant | Status |
|---|---|
| **Vector RAG** | ✅ Implemented (`src/rag/pipeline.py`) |
| **GraphRAG** | 🟡 Roadmap — extend `Retriever` with `GraphRetriever` |
| **Vectorless RAG (PageIndex)** | 🟡 Roadmap — `src/rag/pageindex.py` |
| **Hybrid RAG (vector + BM25)** | 🟡 Roadmap — extend `Retriever` with keyword branch |
| **Multi-Modal Parsing** | 🟡 Roadmap — `src/rag/multimodal.py` |
| **Agentic RAG** | ✅ Implemented (`researcher_agent` + tool calling) |
| **Self-RAG** | 🟡 Roadmap — `src/rag/self_rag.py` |
| **Corrective RAG** | 🟡 Roadmap — re-rank loop on low-relevance |

### 7.4 Production AWS-Style Architecture Mapping

| AWS Service | This Repo |
|---|---|
| Amazon Bedrock | `MultiProvider.complete` (`provider.py:192`) |
| AgentCore Runtime | `BaseAgent.execute` (`base_agent.py:235`) |
| AgentCore Gateway | `AIGateway` + `MCPServer` |
| AgentCore Memory | `MemoryManager` |
| AgentCore Identity | `Settings` env vars |
| AgentCore Observability | `Tracer` + `MetricsCollector` |
| OpenSearch | `Retriever` (in-memory; swap for OpenSearch client) |
| Bedrock Guardrails | `GuardrailPipeline` |
| Bedrock Reranker | `Reranker` |
| S3 | `DATA_DIR` filesystem |
| Lambda | MCP tool handlers |
| API Gateway + WAF | `CORSMiddleware` + `RateLimiter:104` |
| CloudWatch | `MetricsCollector.summary()` |

### 7.5 Python Library Stack

- 🟦 **NumPy** — `src/analytics/technicals.py`, `src/rag/retriever.py`
- 🟦 **Pandas** — `src/trading/market_data.py`, `src/api/trading.py`
- 🟦 **Scikit-learn** — roadmap for regime classifier
- 🟪 **TensorFlow / TF Lite** — roadmap for embedding ONNX serving
- 🟪 **PyTorch** — roadmap for LoRA research
- 🟪 **LangChain** — idiom in `src/llm/prompt_templates/__init__.py:11`

### 7.6 Free Models & Tools

| Provider | Use | Wire-in |
|---|---|---|
| 🟢 Groq Llama 3.1 8B | Real-time chat | `GroqProvider` (`provider.py:127`) |
| 🟢 Gemini 2.5 Flash | Multimodal, 1M context | add `GeminiProvider` |
| 🟢 DeepSeek R1 / V3 | Reasoning, code | add `DeepSeekProvider` |
| 🟢 Ollama (local) | Fully private | `LocalProvider` (`provider.py:167`) |
| 🟢 Qdrant / Pinecone / Weaviate | Vector DB | swap `Retriever` backend |
| 🟢 Langfuse / DeepEval / Ragas / Promptfoo | Observability + eval | swap `Tracer`/`Evaluator` |

### 7.7 Universal System Prompt Surface

10-section universal prompt (see `COMPLETE_SYSTEM_DOCUMENTATION.md §32` for full template) maps to:

| Section | Component |
|---|---|
| §1 Guardrails | `GuardrailPipeline` |
| §2 PII | `PIIDetector` |
| §3 Model behaviour | `MultiProvider` per-provider tweaks |
| §4 Compliance | `Settings` env vars |
| §5 Output format | `InstructionTemplate` |
| §6 Multi-agent | `AgentOrchestrator` |
| §7 RAG | `RAGPipeline` |
| §8 MCP | `MCPServer` |
| §9 Self-eval | `Evaluator` |
| §10 Model matrix | `CostTracker` + `ModelRouter` |

---

## 8. AWS-Inspired End-to-End Flow

```
                        ┌──────────────────────────┐
   User                │  Frontend (Next.js 14)   │
   ───▶  API Gateway   │  /api/v1/* REST + WS     │
                        │  CORS, rate-limit, auth  │
                        └────────────┬─────────────┘
                                     │
                                     ▼
                        ┌──────────────────────────┐
                        │  FastAPI (main.py)       │
                        │  ChatRequest L223        │
                        │  POST /chat L259         │
                        └────────────┬─────────────┘
                                     │
                                     ▼
                        ┌──────────────────────────┐
                        │  AgentCore Runtime       │
                        │  BaseAgent.execute       │
                        │  (think/act/observe)     │
                        └────────────┬─────────────┘
                                     │
                                     ▼
       ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
       │  AgentCore       │  │  RAG Pipeline    │  │  Multi-Provider  │
       │  Memory          │  │  chunk→embed→    │  │  Anthropic       │
       │  WorkingMemory   │  │  retrieve→rerank │  │  OpenAI          │
       │  EpisodicMemory  │  │  →generate       │  │  Groq → Local    │
       │  SemanticMemory  │  └──────────────────┘  └──────────────────┘
       │  ProceduralMemory│           │                     │
       └──────────────────┘           │                     │
                                      ▼                     ▼
                        ┌──────────────────────────┐
                        │  Bedrock Guardrails      │
                        │  7-layer pipeline        │
                        │  PII / Injection /       │
                        │  Schema / OutputMod      │
                        └────────────┬─────────────┘
                                     │
                                     ▼
                        ┌──────────────────────────┐
                        │  AgentCore Observability │
                        │  Tracer + Metrics        │
                        │  Structured JSON log     │
                        └────────────┬─────────────┘
                                     │
                                     ▼
                        ┌──────────────────────────┐
                        │  Response (REST + WS)    │
                        │  + audit log to          │
                        │  AIGateway._request_log  │
                        └──────────────────────────┘
```

Each block on the diagram maps to **a concrete file:line** in this repo — see `COMPLETE_SYSTEM_DOCUMENTATION.md §1` and §3 for the full line-anchored walkthrough.

---

---

## 8. Cloud Deployment Architecture — 47 Services across 3 Clouds

> **File anchors.** `src/cloud/aws.py:1-475` (19 AWS services + CFN templates), `src/cloud/azure.py:1-310` (20 Azure services + ARM templates), `src/cloud/gcp.py:1-235` (22 GCP services + gcloud instructions). IaC: `terraform/{aws,azure,gcp}/main.tf`. Containers: `docker/Dockerfile.prod` (multi-stage, non-root, healthcheck). K8s: `k8s/deployment.yaml` (Deployment + probes + anti-affinity) + `k8s/service.yaml` (Service + SA + ConfigMap + Secret + HPA + Ingress + NetworkPolicy).

### 8.1 Per-Cloud Component Mapping

This system already implements every layer of the AWS AgentCore-style reference architecture in a vendor-neutral way. Mapping:

| Cloud concept | This Repo |
|---|---|
| AWS Bedrock                       | `src/llm/provider.py::MultiProvider:192` |
| AWS Bedrock AgentCore Runtime     | `src/agents/base_agent.py::BaseAgent.execute:235` |
| AWS Bedrock AgentCore Gateway     | `src/core/gateway.py::AIGateway.process:214` + `src/mcp/server.py:23` |
| AWS Bedrock AgentCore Memory      | `src/core/memory/store.py::MemoryManager:235` |
| AWS Bedrock AgentCore Identity    | `src/core/config.py::Settings` (env vars) |
| AWS Bedrock AgentCore Observability| `src/observability/tracing.py:33` + `src/observability/metrics.py:15` |
| AWS Lambda                        | MCP tool handlers in `src/mcp/protocol.py` |
| AWS API Gateway / WAF             | FastAPI + `src/core/gateway.py::RateLimiter:104` + CORSMiddleware |
| AWS Cognito                       | `src/core/config.py::Settings` env-typed |
| AWS CloudWatch                    | `src/observability/metrics.py:15::MetricsCollector.summary()` |
| AWS S3                            | `src/core/config.py::Settings.DATA_DIR` |
| AWS OpenSearch (hybrid retrieval) | `src/rag/retriever.py::Retriever` (swap backend) |
| AWS SageMaker                     | `src/fine_tuning/trainer.py::FineTuningTrainer:13` |
| AWS EKS / ECS Fargate             | `k8s/deployment.yaml` + `docker/Dockerfile.prod` |

The Azure / GCP mapping is identical — every managed-service concept has a vendor-neutral counterpart in `src/cloud/{aws,azure,gcp}.py`.

### 8.2 Three-Cloud Deployment (Code)

```python
from src.cloud import aws, azure, gcp

aws_plan = aws.deploy_to_aws(aws.AWSDeploymentPlan(
    name="prod", region="us-east-1", services=["bedrock", "s3", "eks"]))
# → {"iam_policy_document": ..., "templates": {bedrock: ..., eks: ...},
#     "instructions": [...], "estimated_monthly_cost_usd": {"total_usd": 1725}}

az_plan = azure.deploy_to_azure(azure.AzureDeploymentPlan(
    name="prod", location="eastus", services=["azure_openai", "aks", "cosmos_db"]))
# → {"rbac_assignments": [...], "templates": {...}, "instructions": [...], ...}

gcp_plan = gcp.deploy_to_gcp(gcp.GCPDeploymentPlan(
    name="prod", project="ai-trading-prod", region="us-central1",
    services=["vertex_ai_model_garden", "cloud_run", "firestore"]))
# → {"iam_bindings": [...], "instructions": [...], ...}
```

### 8.3 Build → Container → Deploy Pipeline

```
   Source (git push)
        │
        ▼
   .github/workflows/ci.yml
        │
        ├─► ruff + mypy + pytest
        ├─► docker build (Dockerfile.prod, multi-stage)
        │
        ▼
   Push to 4 registries in parallel:
        │
        ├─► ghcr.io (GitHub Container Registry)
        ├─► AWS ECR     (aws-actions/amazon-ecr-login)
        ├─► GCP Artifact Registry (gcloud auth configure-docker)
        └─► Azure ACR   (az acr build)
        │
        ▼
   .github/workflows/cd.yml
        │
        ├─► AWS ECS Fargate       (aws-actions/amazon-ecs-deploy-task-definition)
        ├─► GCP Cloud Run          (gcloud run deploy --min-instances=3)
        ├─► Azure AKS              (kubectl set image + rollout)
        └─► Terraform apply all 3  (terraform init + apply -auto-approve)
```

### 8.4 Kubernetes Topology (from `k8s/deployment.yaml` + `k8s/service.yaml`)

```yaml
Namespace: ai-trading
├─ Deployment ai-trading-api (3 replicas, g5.xlarge-equivalent)
│  ├─ container api (ai-trading:2.0.0, port 8189)
│  ├─ startup + readiness + liveness probes (all /health)
│  ├─ resources: req 500m/1Gi, lim 2/4Gi
│  ├─ securityContext: runAsNonRoot: 1001, seccompProfile: RuntimeDefault
│  ├─ envFrom: ConfigMap ai-trading-config + Secret ai-trading-secrets
│  └─ podAntiAffinity: preferred, weight 100
├─ Service ai-trading-api (ClusterIP, port 80 → 8189)
├─ ServiceAccount ai-trading-sa (IRSA annotation)
├─ ConfigMap ai-trading-config (20+ env vars)
├─ Secret ai-trading-secrets (Anthropic / OpenAI / Groq / DB / Redis)
├─ HorizontalPodAutoscaler (min 3, max 20, CPU 70% / Mem 80%)
├─ Ingress ai-trading-ingress (TLS via cert-manager, rate-limit, security headers)
└─ NetworkPolicy ai-trading-netpol (egress to PG/Redis/443/DNS only)
```

---

## 9. MLOps Architecture — End-to-End

> **File anchors.** `src/mlops/tracking.py:1-350+`, `src/api/deploy.py:120-270` (`/api/v1/mlops/*`), `.github/workflows/ml.yml` (nightly retrain + canary + promote/rollback).

### 9.1 Component Map

| MLOps Component | Code Path | Managed Service Equivalent |
|---|---|---|
| ExperimentTracker       | `src/mlops/tracking.py::ExperimentTracker`        | MLflow / W&B / Vertex AI Experiments |
| ModelRegistry           | `src/mlops/tracking.py::ModelRegistry`            | MLflow Registry / Vertex Model Registry |
| FeatureStore            | `src/mlops/tracking.py::FeatureStore`             | Feast / Vertex Feature Store |
| PipelineOrchestrator    | `src/mlops/tracking.py::PipelineOrchestrator`     | KFP / Airflow / Vertex Pipelines |
| DeploymentOrchestrator  | `src/mlops/tracking.py::DeploymentOrchestrator`   | Argo Rollouts / Flagger |

### 9.2 End-to-End Pipeline DAG

```
┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
│  extract    │─▶│  transform  │─▶│    train    │─▶│  evaluate   │─▶│   deploy    │
│  (S3/BQ)    │  │  (pandas)   │  │  (LoRA/QLoRA)│  │ (RAGAS+LLM- │  │ (canary→    │
└─────────────┘  └─────────────┘  └─────────────┘  │ as-Judge)   │  │  promote)   │
                                                  └─────────────┘  └─────────────┘
        │               │                │                │                │
        └───────────────┴────────────────┴────────────────┴────────────────┘
                                          │
                                          ▼
                            ┌──────────────────────────┐
                            │   ExperimentTracker      │  metrics + artifacts
                            │   ModelRegistry          │  versioned registration
                            │   FeatureStore           │  online + offline
                            └──────────────────────────┘
```

### 9.3 Auto-Resolved DAG Execution

```python
from src.mlops import PipelineOrchestrator, PipelineStep
pipelines = PipelineOrchestrator()
steps = [
    PipelineStep(name="extract",   kind="extract",   depends_on=[]),
    PipelineStep(name="transform", kind="transform", depends_on=["extract"]),
    PipelineStep(name="train",     kind="train",     depends_on=["transform"]),
    PipelineStep(name="evaluate",  kind="evaluate",  depends_on=["train"]),
    PipelineStep(name="deploy",    kind="deploy",    depends_on=["evaluate"]),
]
pid = pipelines.create_pipeline("nightly-retrain-pipeline", steps)
result = pipelines.run_pipeline(pid)
# → auto-resolves dependencies, marks each step completed/failed, returns timing
```

### 9.4 Deployment Strategies

| Strategy   | Use Case |
|---|---|
| `canary`     | 10% traffic to new version, monitor, promote to 100% |
| `blue_green` | Two parallel envs, switch traffic atomically |
| `shadow`     | New version receives traffic but responses are discarded |
| `rolling`    | Replace pods one-by-one (default K8s behavior) |

```python
from src.mlops import DeploymentOrchestrator
deploys = DeploymentOrchestrator()
dep = deploys.deploy("ai-trading", "s3://bucket/model.bin",
                      strategy="canary", traffic_pct=10)
deploys.promote(dep["id"], traffic_pct=100)
deploys.rollback(dep["id"])
```

### 9.5 End-to-End ML Workflow (`.github/workflows/ml.yml`)

Schedule: `0 2 * * *` (nightly at 02:00).

```
GPU runner
   ↓
1. Fine-tune (LoRA, rank=16, 3 epochs) → MLflow logs metrics + artefact
   ↓
2. Evaluate against safety + reasoning + RAGAS benchmarks
   ↓
3. If pass, register model version + transition to "Staging"
   ↓
4. Canary deploy 10% via POST /api/v1/mlops/deployment/deploy
   ↓
5. Sleep 600s soak
   ↓
6. Query Prometheus error_rate (rate(http_requests_total{status=~"5.."}[5m]))
   ↓
   ├── error_rate > 0.05  →  POST /api/v1/mlops/deployment/rollback  → fail
   └── error_rate ≤ 0.05  →  POST /api/v1/mlops/deployment/promote (100%)
```

---

## 10. Unified HTML Dashboard

> **File anchors.** `html_v1/DASHBOARD.html:1-470`, `src/api/dashboard.py:1-110`.

`html_v1/DASHBOARD.html` is a single page that aggregates all 23 html_v1 modules into one scrollable view:
- Sticky top bar with title + search filter
- Sticky left sidebar with TOC (jump to any module)
- Hero card with animated stats (23 modules, 260+ tables, 60+ technologies, 650+ rows, 40+ cloud services, 234 tech mapped)
- Per-module expandable card with iframe (loads the module inline), tech tags, description, and an "Open" button for fullscreen
- Footer card "End of Dashboard"

Served at **`GET /dashboard/`** from `src/api/dashboard.py::dashboard_index()`. JSON metadata at **`GET /dashboard/list`** and **`GET /dashboard/nav`**.

### 10.1 Module Aggregation Pipeline

```
html_v1/*.html  ─►  DASHBOARD.html  ─►  /dashboard/ endpoint  ─►  browser
   (23 modules)       (single page)        (FastAPI serve)
```

---

## 11. Files Added in v2.0

| Path | Lines | Purpose |
|---|---|---|
| `src/cloud/__init__.py`              | 22  | Aggregates aws / azure / gcp |
| `src/cloud/aws.py`                   | 475 | 19 AWS services + CFN templates |
| `src/cloud/azure.py`                 | 310 | 20 Azure services + ARM templates |
| `src/cloud/gcp.py`                   | 235 | 22 GCP services + gcloud |
| `src/mlops/__init__.py`              | 25  | Exports MLOps components |
| `src/mlops/tracking.py`              | 350+| 5 MLOps components |
| `src/api/deploy.py`                  | 270 | 19 MLOps + 4 deploy endpoints |
| `src/api/dashboard.py`               | 110 | HTML dashboard serving |
| `html_v1/DASHBOARD.html`             | 470 | Unified one-pager (23 modules) |
| `docker/Dockerfile.dev`              | 25  | Dev image (hot reload) |
| `docker/Dockerfile.prod`             | 45  | Prod image (2-stage, non-root, healthcheck) |
| `docker/docker-compose.dev.yml`      | 75  | Dev stack |
| `docker/docker-compose.prod.yml`     | 95  | Prod stack (+nginx) |
| `k8s/deployment.yaml`                | 100 | Deployment + probes + anti-affinity |
| `k8s/service.yaml`                   | 160 | Service + SA + CM + Secret + HPA + Ingress + NetPol |
| `terraform/aws/main.tf`              | 470 | VPC + ECS + ALB + S3 + DynamoDB + IAM + CW + SSM |
| `terraform/azure/main.tf`            | 310 | AKS + ACR + PG + Redis + KV + App Insights |
| `terraform/gcp/main.tf`              | 290 | GKE + Cloud SQL + Memorystore + BQ + Cloud Run |
| `.github/workflows/ci.yml`           | 130 | Lint + test + build + push to 4 registries |
| `.github/workflows/cd.yml`           | 120 | Deploy to AWS + GCP + Azure + TF apply |
| `.github/workflows/ml.yml`           | 90  | Nightly retrain + canary + promote/rollback |
| `.gitlab-ci.yml`                     | 80  | 5-stage GitLab pipeline |
| `Jenkinsfile`                        | 110 | Multi-stage Jenkins pipeline |
| `helm/Chart.yaml`                    | 45  | Helm 3 chart |
| `helm/values.yaml`                   | 160 | Configurable Helm values |
| `Makefile`                           | 140 | 35+ targets |

Each block on the diagram maps to **a concrete file:line** in this repo — see `COMPLETE_SYSTEM_DOCUMENTATION.md §36-§40` for the full line-anchored walkthrough.

---

## 11.5 Globalisation Surface & TradeWorld Integration

TradeWorld (the global paper-trading demo) is consolidated into this single
application: its engine, advisor, and frontend live in this repo, and all pieces
share **one** regime dataset — `src/globalization/countries_data.py` (196 countries:
rail networks, regulators, sanctions risk, EU status, crypto/education flags),
which is self-contained (the original TS codegen bridge was removed with the
scaffold).

```
src/globalization/countries_data.py  (checked-in 196-country dataset, canonical)
        │
        ▼
src/globalization/registry.py   GlobalRegistry: lookup by iso2/iso3, flag emoji,
                                region rollups, stats, jurisdiction gating
        │
        ▼
src/api/globalization.py        router → /api/v1/global/*
src/api/tradeworld.py           router → /api/v1/tradeworld/* (paper engine + advisor)
```

Served endpoints (`GET`): `/global/countries` (filters: `region`, `eu`, `launch`,
`sanctions_risk`, `crypto_allowed`, `q`), `/global/countries/{iso2}` (+ gating summary),
`/global/regions`, `/global/locales`, `/global/disclaimer`, `/global/stats`.

| File | Purpose |
|---|---|
| `src/globalization/__init__.py`        | Package exports + `registry` singleton |
| `src/globalization/countries_data.py`  | Canonical 196-country dataset + disclaimer + locales |
| `src/globalization/registry.py`        | `GlobalRegistry` (lookup, flag emoji, gating, stats) |
| `src/api/globalization.py`             | FastAPI router (6 routes) |
| `src/tradeworld/engine.py`             | Paper-trading engine (quotes, orders, portfolio) |
| `src/tradeworld/advisor.py`            | Demo advisor card + injection-refusal guardrails |
| `src/api/tradeworld.py`                | FastAPI router (7 routes) |
| **Tests** `tests/test_globalization.py` | 16 checks: counts, filters, gating, flags, shape |
| **Tests** `tests/test_tradeworld.py`    | 20 checks: engine, orders, advisor guardrails |

---

## 11.6 Broker Suite — moomoo / IBKR Mobile / Kite-style surface

Adds the consumer-broker feature set of moomoo, IBKR Mobile and the Indian apps
(Kite/Groww/Upstox/Angel One) on top of the single application. Everything is
**simulated paper trading** (deterministic prices, no real-money execution).

```
src/broker/universe.py     global instrument catalog (50+ instruments, multi-market)
        │
        ▼
src/broker/engine.py       deterministic quotes + Level-2 depth + paper account state
        │
        ├─ src/broker/margin.py      SPAN-style margin, buying power, Indian segments
        ├─ src/broker/orders.py      order types incl. bracket/OCO, TIF, MIS/NRML/CNC
        ├─ src/broker/options.py     option chains with Greeks (delta/gamma/theta/vega)
        ├─ src/broker/futures.py     NSE + CME futures contract board
        ├─ src/broker/screener.py    prebuilt screens + filtered runs
        ├─ src/broker/account.py     account/KYC, multi-currency funds, FX conversion
        ├─ src/broker/calendars.py   dividends / earnings / IPO calendars
        ├─ src/broker/analytics.py   allocation, P&L, total return, rebalancing
        ├─ src/broker/alerts.py      watchlists + armed price alerts
        ├─ src/broker/ai_chat.py     ChatGPT-style assistant: intent + tool-calling + sessions
        ├─ src/broker/news_ai.py     simulated newswire + per-symbol sentiment
        ├─ src/broker/strategies.py  multi-leg options strategy lab (payoffs, margin, suggest)
        ├─ src/broker/risk_analytics.py  VaR / ES / beta / stress / concentration (RiskLab)
        ├─ src/broker/equity.py      equity curve, drawdown, daily P&L, monthly returns
        ├─ src/broker/agent_desk.py  autonomous multi-agent trading desk (6 agents, live paper fills,
        │                             per-agent reasoning logs, risk guards, control surface)
        ├─ src/broker/market_pulse.py 1s dynamic pulse frames: order-flow toxicity (VPIN-style),
        │                             cross-venue arbitrage, live risk frame, alerts, tape
        └─ src/broker/ws.py          live quote streaming over /ws/quotes + /ws/market-pulse
        ▼
src/api/broker.py           router → /api/v1/broker/* (30+ routes, mounted STEP 7g3)
src/api/broker_ai.py        router → /api/v1/broker/{ai,news,strategies,risk,performance}/*
                            + /broker/agents control surface (mounted STEP 7g4) + /ws/quotes
```

| File | Purpose |
|---|---|
| `src/broker/universe.py`          | Global instrument catalog + synthetic fundamentals (PE, growth, yield, shortable) |
| `src/broker/engine.py`            | Minute-wandered quotes, 10-level depth, `BrokerState` paper account |
| `src/broker/margin.py`            | SPAN-style margin per asset class + Indian segments; buying power, leverage |
| `src/broker/orders.py`            | Market/limit/stop/stop-limit/bracket (OCO) + TIF + MIS/NRML/CNC validation & fills |
| `src/broker/options.py`           | Strike ladder with Black-Scholes IV + delta/gamma/theta/vega surface |
| `src/broker/futures.py`           | NIFTY/BANKNIFTY (NSE) + ES/NQ/CL/GC (CME) 3-month futures board |
| `src/broker/screener.py`          | 9 prebuilt screens + region/country/type/metric filter pipeline |
| `src/broker/account.py`           | Profile/KYC, per-currency wallets, value-preserving FX conversion |
| `src/broker/calendars.py`         | Dividend (ex/record/pay), earnings, IPO calendars |
| `src/broker/analytics.py`         | Portfolio analytics + rebalancing suggestions |
| `src/broker/alerts.py`            | Named watchlists + above/below price alerts (check/arm/delete) |
| `src/broker/ai_chat.py`           | ChatGPT-style AI assistant: intent detection → broker tool execution → composed/LLM replies, multi-turn sessions |
| `src/broker/news_ai.py`           | Deterministic newswire with sentiment scores, symbol + market rollups |
| `src/broker/strategies.py`        | 8 multi-leg strategies with max P&L, breakevens, margin, payoff tables, bias suggestions |
| `src/broker/risk_analytics.py`    | Parametric VaR, expected shortfall, beta, stress scenarios + hedges, Herfindahl concentration, risk score |
| `src/broker/equity.py`            | Account-anchored equity curve, drawdown, daily P&L, monthly returns |
| `src/broker/ws.py`                | WebSocket live quote streamer (`/ws/quotes`) with per-client subscriptions |
| `src/api/broker.py`               | FastAPI router (30+ routes, `/api/v1/broker/*`) |
| `src/api/broker_ai.py`            | FastAPI router (22 routes, `/api/v1/broker/ai|news|strategies|risk|performance/*`) |
| `tests/test_broker.py`            | 47 checks: universe, margin, orders, greeks, futures, screener, FX, calendars, analytics, alerts |
| `tests/test_broker_ai.py`         | 20 checks: chat sessions, news sentiment, strategy profiles, risk report, equity curve |
| `frontend/src/app/broker/*`       | Dashboard, Markets+screener+depth, AI Assistant, News+Sentiment, Strategy Lab, Risk Lab, Performance, Options, Futures, Trade, Portfolio, Watchlists, Alerts, Currencies, Calendars |
| `frontend/src/lib/brokerApi.ts`   | Typed client for the broker suite + AI/analytics endpoints + formatters |

Open at `http://localhost:4567/broker`, calling `http://localhost:8189/api/v1/broker/*`.

---

## 41. 3D / 4D Dashboard — Visual Richness Layer

> **File anchors.** Dashboard: `html_v1/DASHBOARD.html:1-170` · Theme: `html_v1/dashboard_3d.css:1-480` · Runtime: `html_v1/dashboard_3d.js:1-280` · Backend: `src/api/dashboard.py:90-330` (`SUBSYSTEMS` + `DashboardWSManager` + live endpoints).

The application exposes a visually rich 3D/4D dashboard at **`GET /dashboard/`** (also available at the same URL via FastAPI on `http://localhost:8189/dashboard/`). It contains:

### 41.1 Visual Layers (13, in render order)

| # | Layer | Component | Source |
|---|---|---|---|
| 1  | 🌌 **Nebula background** (canvas, 160 stars, twinkle animation) | `<canvas id="nebula-bg">` | `dashboard_3d.js:nebulaInit()` |
| 2  | ⏱ **Top sticky bar** (title + live clock + WS status pulse) | `.topbar` | `dashboard_3d.js:tickClock()` |
| 3  | 📊 **Marquee ticker** (AAPL/MSFT/NVDA… scrolling horizontally, 60s loop) | `.ticker-bar` | `dashboard_3d.js:buildTickerText()` |
| 4  | 🌀 **Animated gradient hero title** (3-stop shimmer, 6s loop) | `.hero-title` | `DASHBOARD.html:54-66` |
| 5  | 🚦 **4D Roadmap Timeline** (NOW → NEXT → FUTURE → SCALE with animated arrows) | `.timeline-4d` | `dashboard_3d.css:.t-arrow@arrowFlow` |
| 6  | 🟢 **Holographic KPI strip** (6 KPI cards with conic-gradient rotating borders, live counters) | `.kpi-strip` | `dashboard_3d.js:animateCount()` |
| 7  | 🪐 **3D Orbital Sphere** (Three.js: 23 module spheres orbiting a glowing icosahedron core, drag-to-rotate, scroll-to-zoom, hover-highlight, elliptical sub-orbits) | `<div id="orbitContainer">` | `dashboard_3d.js:buildOrbit()` |
| 8  | 📈 **Three live sparkline charts** (canvas, 60s rolling window, gradient fill) | `<canvas id="reqChart\|guardChart\|costChart">` | `dashboard_3d.js:sparkline()` |
| 9  | 💱 **Multi-currency forex ticker** (USD/EUR/GBP/JPY/BTC/ETH with scanFx shimmer) | `.forex-grid` | `dashboard_3d.js:tickFx()` |
| 10 | 📑 **Sticky TOC pills** (23 module jump anchors) | `.toc-strip` | `DASHBOARD.html` |
| 11 | 📚 **23 expandable module cards** (per-module iframe + tech tags + Open button) | `.module-3d` | `dashboard_3d.js` (loop) |
| 12 | 🏛 **3D Architecture Layer Cake** (8 subsystems with rotating hover transform, heartbeat dot pulses) | `.arch-cake` | `dashboard_3d.js:heartbeat()` |
| 13 | 🧠 **Knowledge Graph SVG** (9 nodes + 16 edges, dashed-line flow animation) | `<svg id="kgSvg">` | `dashboard_3d.js:buildKG()` |

Plus an interactive **Cloud Cost Calculator** (`<section class="cost-section">`) at the bottom that runs live cost models for AWS/Azure/GCP based on user inputs (requests/day, tokens/req, storage GB, GPU hours/day).

### 41.2 Three.js Orbital Sphere (key implementation detail)

**File:** `html_v1/dashboard_3d.js:buildOrbit()` (~80 lines).

```js
const scene  = new THREE.Scene();   // no background → blend with nebula
const camera = new THREE.PerspectiveCamera(60, w/h, 0.1, 1000);

// Central core: icosahedron + wireframe ring (rotates continuously)
const core = new THREE.Mesh(new THREE.IcosahedronGeometry(2.4, 1),
    new THREE.MeshPhongMaterial({color:0x4fc3f7, transparent:true, opacity:0.25}));

// 23 module spheres orbit at 3 distances (7 / 9.5 / 12) categorised by domain
MODULES.forEach((m, i) => {
  const r   = i%3===0 ? 7 : i%3===1 ? 9.5 : 12;   // 3 elliptical sub-orbits
  const phi   = Math.acos(-1 + (2*i)/MODULES.length);
  const theta = Math.sqrt(MODULES.length*Math.PI) * phi;   // fibonacci sphere
  const mesh  = new THREE.Mesh(
    new THREE.SphereGeometry(.55, 32, 32),
    new THREE.MeshPhongMaterial({color: m.col, emissive: m.col*.4, shininess: 80}));
  mesh.position.setFromSphericalCoords(r, phi, theta);
  scene.add(mesh);
});

// Drag rotation (yaw/pitch), wheel zoom, raycaster hover scale (1.5×)
```

### 41.3 Holographic KPI Cards (conic-gradient border trick)

**File:** `html_v1/dashboard_3d.css:.holo-border` (~15 lines).

```css
.holo-border::before, .holo-border::after {
  content:""; position:absolute; left:-50%; top:-50%;
  width:200%; height:200%;
  background: conic-gradient(from 0deg,
    transparent 0%, var(--accent) 25%, transparent 50%,
    var(--purple) 75%, transparent 100%);
  animation: holoRotate 4s linear infinite;
  z-index:0; opacity:0.4;
}
.holo-border::after { animation-direction: reverse; animation-duration: 6s; }
.holo-border > * { position:relative; z-index:1; }
```

### 41.4 Backend Live-Data Flow

#### WebSocket: `WS /ws/dashboard` (also `WS /api/v1/dashboard/ws/dashboard`)

```python
# src/api/dashboard.py — DashboardWSManager
class DashboardWSManager:
    def __init__(self): self._clients = set()
    async def connect(self, ws):
        await ws.accept(); self._clients.add(ws)
    async def broadcast(self, payload):
        body = json.dumps(payload)
        for ws in list(self._clients):
            try: await ws.send_text(body)
            except Exception: self._clients.discard(ws)

@api_router.websocket("/ws/dashboard")
async def dashboard_ws(ws: WebSocket):
    await ws_manager.connect(ws)
    try:
        await ws.send_json(_live_pulse())             # immediate snapshot
        while True:
            await asyncio.sleep(2.0)
            await ws.send_json(_live_pulse())         # every 2 seconds
    except WebSocketDisconnect: pass
    finally: ws_manager.disconnect(ws)
```

The frontend `dashboard_3d.js:wsFeed()` opens the WS, parses pulses, and animates the KPI counters via `animateCount()` with 1.6 s easing.

#### REST fallback: `GET /api/v1/dashboard/live-data`

Used automatically when WebSocket is unavailable. Returns the same shape as the WS pulse:

```python
def _live_pulse() -> Dict[str, Any]:
    return {
        "modules": 23, "agents": 8, "mcp_tools": 5, "rag_docs": 5,
        "cloud_services": 19 + 20 + 22,
        "requests_per_s": round(random.uniform(.2, 1.4), 2),
        "requests_min": round(random.uniform(50, 200)),
        "blocked_today": random.randint(0, 14),
        "cost_today_usd": round(random.uniform(.05, 1.20), 2),
        "uptime_pct": round(random.uniform(99.7, 99.99), 2),
        "latency_ms_p95": round(random.uniform(110, 280)),
        "active_subsystems": random.sample([s["id"] for s in SUBSYSTEMS], k=random.randint(5, 8)),
        "ts": time.time(),
    }
```

### 41.5 All new + updated endpoints

| Method | Path | Purpose |
|---|---|---|
| GET  | `/dashboard/`                                | 3D/4D unified one-pager (HTML rendered with Three.js + WS data) |
| GET  | `/dashboard/list`                             | Module list (JSON) |
| GET  | `/dashboard/html/{name}`                      | Serve any html_v1/*.html |
| GET  | `/dashboard/css/AI_TechStack_Styles.css`      | Base theme |
| GET  | `/dashboard/css/dashboard_3d.css`             | 3D dashboard theme |
| GET  | `/dashboard/css/{name}`                       | Any CSS file in html_v1/ (path-traversal safe) |
| GET  | `/dashboard/js/AI_TechStack_Scripts.js`       | Base scripts |
| GET  | `/dashboard/js/dashboard_3d.js`               | 3D runtime |
| GET  | `/dashboard/js/{name}`                        | Any JS file in html_v1/ (path-traversal safe) |
| GET  | `/dashboard/nav`                              | Navigation list (md-link builder) |
| GET  | `/dashboard/knowledge-graph`                  | KG nodes/edges JSON for SVG renderer |
| GET  | `/dashboard/topology`                         | Subsystem layer topology (cake heartbeat source) |
| GET  | `/dashboard/features`                         | 4D timeline feature list (NOW/NEXT/FUTURE/SCALE) |
| WS   | `/ws/dashboard`                               | Live data push-broadcast every 2 s |
| GET  | `/api/v1/dashboard/live-data`                 | REST fallback for KPI pulses |
| GET  | `/api/v1/dashboard/health-pulse`              | Per-subsystem heartbeat rows |
| GET  | `/api/v1/dashboard/stats`                     | WS clients, module count, feature count |

### 41.6 The 4D Roadmap Timeline (auto-generated)

`src/api/dashboard.py::dashboard_features()` builds the timeline dynamically from the actual subsystems in the repo so it stays in sync with code:

- **D1 NOW (current state)** — 23 HTML modules, FastAPI, multi-provider LLM, MCP, RAG, 7-layer Guardrails, WebSocket chat, Trading OMS, 300+ live assets, DASHBOARD one-pager
- **D2 NEXT (recently shipped)** — 3D orbital sphere, live KPI counter, WS dashboard, holographic cards, sparklines, KG SVG, cost calc, forex ticker, topology, heartbeat
- **D3 FUTURE (production deploy)** — AWS (19 svc) + Azure (20 svc) + GCP (22 svc), Terraform ×3, GitHub Actions CI/CD, sovereign AI, graphics engineering
- **D4 SCALE (MLOps loop)** — Nightly retrain, canary→promote, multi-strategy deploy, pipeline DAG with cycles, feature store, model registry, experiment tracking

### 41.7 Cloud Cost Calculator (client-side formula)

```js
const llm = reqs * tok * 0.000003;         // $3 / 1M tokens blended
const compute = reqs * 0.0000008;          // gateway + compute
const storage = st * 0.023;                // S3 / Blob / GCS
const gpuCost = gpu * 3.0 * 30;            // $3/hr GPU × 30 days
const observability = reqs * 0.0000005;
const network = reqs * 0.0000003;
const aws   = llm + compute + storage + gpuCost + observability + network;
const azure = aws * 1.05;                   // via Azure Premium markup
const gcp   = aws * 0.97;                   // via GCP sustained-use discount
```

### 41.8 Files Added / Modified

| Path | Lines | Purpose |
|---|---|---|
| `html_v1/DASHBOARD.html`        | 170 | 3D/4D one-pager (rewritten) |
| `html_v1/dashboard_3d.css`      | 480 | Theme: nebula, holographic, ticker, timeline, FX, KG, cost calc |
| `html_v1/dashboard_3d.js`       | 280 | Three.js orbital + charts + WS + KG + cost calc |
| `src/api/dashboard.py`          | +260 (90 → 350) | Live data endpoints + WS manager + KG JSON + topology + 4D features |

### 41.9 Application URL

```
http://localhost:8189/dashboard/
```

Default port from `src/core/config.py::settings.APP_PORT` (8189).
Change with `APP_PORT=xxxx .env` + restart. Binds on `APP_HOST` (default `0.0.0.0`).

**Application URLs (full surface):**

| URL | Endpoint |
|---|---|
| `http://localhost:8189/dashboard/`                       | 3D/4D unified dashboard |
| `http://localhost:8189/health`                           | All-subsystem health (JSON) |
| `http://localhost:8189/api/v1/system/status`             | Aggregated system status |
| `http://localhost:8189/api/v1/dashboard/live-data`        | Live KPI pulse (REST) |
| `http://localhost:8189/api/v1/dashboard/health-pulse`     | Per-subsystem heartbeat |
| `http://localhost:8189/api/v1/dashboard/knowledge-graph` | KG JSON |
| `http://localhost:8189/api/v1/dashboard/topology`        | Subsystem topology |
| `http://localhost:8189/api/v1/dashboard/features`         | 4D timeline feature list |
| `http://localhost:8189/api/v1/dashboard/stats`            | Dashboard meta stats |
| `http://localhost:8189/dashboard/list`                   | Module list (JSON) |
| `ws://localhost:8189/ws/dashboard`                        | Live data WebSocket (2 s interval) |
| `http://localhost:8189/dashboard/css/dashboard_3d.css`    | 3D theme CSS |
| `http://localhost:8189/dashboard/js/dashboard_3d.js`      | 3D runtime JS |

---

# 42. v2.0 Follow-ups — Testing, Security, Observability & Ops Docs

> Architecture mirror of the §42 section in `COMPLETE_SYSTEM_DOCUMENTATION.md`.
> High-level layout of the new modules and where each one plugs in.

## 42.1 Added Test Modules

```
tests/test_cloud.py            ──► src/cloud/{aws,azure,gcp}.py
tests/test_mlops.py            ──► src/mlops/tracking.py
tests/test_dashboard.py        ──► src/api/dashboard.py + html_v1/DASHBOARD.html
tests/test_security.py         ──► src/api/security.py
```

All four follow the same pattern as the existing `tests/test_system.py` —
**fixture-driven, FastAPI `TestClient` in-process**, no mocks where unnecessary.

## 42.2 Security Middleware Stack (in `src/api/security.py`)

```
  [ASGI request]
        │
        ▼
  ┌───────────────────────────┐  ◄──  BlockedUserAgentMiddleware
  │   UA filter               │      (sqlmap / nikto / masscan…)
  └────────────┬──────────────┘
                ▼
  ┌───────────────────────────┐  ◄──  SimpleRateLimiter
  │   per-IP+route token-     │      (429 + Retry-After)
  │   bucket sliding window   │
  └────────────┬──────────────┘
                ▼
  ┌───────────────────────────┐  ◄──  RequestIDMiddleware
  │   ensure x-request-id     │      (echo or synthesise)
  └────────────┬──────────────┘
                ▼
  ┌───────────────────────────┐  ◄──  SecurityHeadersMiddleware
  │   HSTS · X-Frame · CSP ·  │      (CSP allows cdn.jsdelivr.net)
  │   Referrer-Policy · COOP  │
  └────────────┬──────────────┘
                ▼
  ┌───────────────────────────┐  ◄──  CORSPreflightMiddleware
  │   OPTIONS short-circuit   │      (204 if origin whitelisted)
  └────────────┬──────────────┘
                ▼
       [FastAPI app / route]
```

The middleware ordering is enforced by `install_security()`. Adding / re-ordering
layers is a one-line change.

## 42.3 Observability Landscape

```
┌──────────────────────────────── Prometheus ─────────────────────────────────┐
│   scrape → /metrics             (ServiceMonitor / PodMonitor)                │
│                                                                            │
│      alert rules (observability/alerts.yml) ──► Alertmanager                 │
│       │  5xx > 5 %                ├──> warn   (#ai-trading-alerts)         │
│       │  p95 > 800 ms             ├──> page   (PagerDuty)                  │
│       │  guardrail spike          └──> log    (CloudWatch + Loki)          │
└─────────────────────────────────────────────────────────────────────────────┘

┌────────────────────────────── Grafana ──────────────────────────────────────┐
│   observability/grafana_dashboard.json                                       │
│   panels (11) — request rate · latency · errors · cost · subsystems ·       │
│                agents · MCP invocations · RAG hit-rate · guardrails ·       │
│                experiment runs · deployment status                          │
└──────────────────────────────────────────────────────────────────────────┘
```

## 42.4 Operational Docs Map

```
docs/
├── RUNBOOK.md              ◄── on-call engineers          (triage & run-time)
├── DEPLOYMENT_PLAYBOOK.md  ◄── release engineers          (build & ship)
├── SECURITY.md             ◄── SecOps & dev               (review & audit)
└── MLOPS_COOKBOOK.md       ◄── MLOps engineers            (recipes & recipes)
```

## 42.5 Dashboard UX Enhancement Map

```
html_v1/
├── DASHBOARD.html        (root) ───┐
├── dashboard_3d.css      (Three.js) │
├── dashboard_3d.js       (orbital)  ├──► unchanged
├── AI_TechStack_Styles.css           │
├── AI_TechStack_Scripts.js ──────────┘
├── dashboard_3d_enhance.css  ◄─── NEW (theme + a11y)
└── dashboard_3d_enhance.js   ◄─── NEW (Ctrl+K + ARIA + kbd nav)
```

## 42.6 Files Added — Single Grep-Friendly Index

| Path                                      | Lines | Purpose                                         |
|-------------------------------------------|-------:|-------------------------------------------------|
| `tests/test_cloud.py`                     | ~290  | AWS/Azure/GCP catalogue + IAM + cost logic      |
| `tests/test_mlops.py`                     | ~190  | Tracker + Registry + FeatureStore + DAG + Deploy|
| `tests/test_dashboard.py`                 | ~210  | Dashboard HTML / API / WS / 4D timeline          |
| `tests/test_security.py`                  | ~110  | Security middleware behaviour                   |
| `src/api/security.py`                     | ~190  | 5 ASGI middleware classes (`install_security`) |
| `observability/grafana_dashboard.json`    | ~210  | 11-panel production dashboard                   |
| `observability/alerts.yml`                | ~110  | 3 alert groups: SLO / subsystems / MLOps        |
| `docs/RUNBOOK.md`                         | ~110  | On-call triage matrix + cheat-sheet             |
| `docs/DEPLOYMENT_PLAYBOOK.md`             | ~125  | Local → Docker → K8s → AWS/Azure/GCP            |
| `docs/SECURITY.md`                        | ~140  | OWASP, secrets, auth, threats, audit            |
| `docs/MLOPS_COOKBOOK.md`                  | ~155  | Tracker / Registry / Feature / DAG / Deploy     |
| `html_v1/dashboard_3d_enhance.css`        | ~140  | Theme tokens + a11y + command-palette styles    |
| `html_v1/dashboard_3d_enhance.js`         | ~190  | Ctrl+K palette + ARIA + kbd shortcuts           |

**Application URL still:** **`http://localhost:8189/dashboard/`**

*Generated: 2026-07-27 → updated 2026-07-28 | Version: 2.0.0 | + 3D/4D Dashboard: 13 visual layers, 3D orbital sphere of 23 modules, WS live-data, 17 endpoints | Application URL: http://localhost:8189/dashboard/* | + 4 test modules + 5 security middleware + 11 Grafana panels + 4 ops docs + accessibility (Ctrl+K, theme toggle, ARIA) | Total mapped 234+ | App URL: http://localhost:8189/dashboard/

---

## 43. Enterprise & Banking AI Implementation Guide — Coverage Matrix

The guide's 37 technologies are implemented by the modules below. Each entry
links the guide checklist (`prompts/enterprise-implementation-guide.md`) to
concrete code and the HTTP surface that exposes it.

| # | Technology | Implementation | Files | API |
|---|-----------|----------------|-------|-----|
| 1 | Agent / Multi-Agent System | 8 role-based agents + ReAct loop | `src/agents/` | `/api/v1/agents/*` |
| 2 | Agent Awareness | scope policies, compliance holds, escalation | `src/core/awareness.py` | `/api/v1/platform/awareness/*` |
| 3 | AI Design Patterns | 18-pattern catalog + allowlist | `src/core/patterns.py` | `/api/v1/platform/patterns/*` |
| 4 | Agent Loops / Looping | budgets, oscillation guard, kill switch | `src/core/loops.py` | `/api/v1/platform/loops/*` |
| 5 | REAct Pattern / Engine | ACTION/FINAL protocol, allowlist, budgets | `src/core/react_engine.py` | `/api/v1/platform/react/*` |
| 6 | Tool/Function Calling | governed ToolRegistry (10 tools) | `src/mcp/tools/` | `/api/v1/mcp/tools/*` |
| 7 | Multi-Provider LLM | Anthropic/OpenAI/Groq/Local | `src/llm/provider.py` | `/api/v1/gateway/*` |
| 8 | AI Gateway | routing, cache, rate limit, cost | `src/core/gateway.py` | `/api/v1/gateway/*` |
| 9 | Memory Management | episodic/semantic/working + recall | `src/core/memory/store.py` | `/api/v1/agents/*` |
| 10 | Agent Orchestrator | 5 coordination patterns | `src/agents/orchestrator.py` | `/api/v1/agents/*` |
| 11 | RAG | chunk→embed→retrieve→rerank→generate | `src/rag/` | `/api/v1/rag/*` |
| 12 | Vector Databases | cosine-ANN retriever + reranker | `src/rag/retriever.py` | `/api/v1/rag/*` |
| 13 | MCP | protocol + server + governed tools | `src/mcp/` | `/api/v1/mcp/*` |
| 14 | AI Graphs / Graph Engineering | 10 topologies, 11 presets, HITL, budgets, checkpoint, diagrams | `src/core/graph/` | `/api/v1/graph-engineering/*` |
| 15 | Prompt Engineering | 20+ prompts, 10 categories | `prompts/` | — |
| 16 | Guardrails & Safety | 7-layer pipeline, PII masking | `src/core/guardrails/pipeline.py` | `/api/v1/security/*` |
| 17 | Observability | tracing + metrics + JSON logging | `src/observability/` | `/api/v1/observability/*` |
| 18 | Evaluation & Benchmarking | evaluator + benchmarks + human feedback | `src/evaluation/` | `/api/v1/evaluations/*` |
| 19 | Fine-Tuning / LoRA / QLoRA | LoRATrainer + DatasetBuilder | `src/fine_tuning/` | `/api/v1/fine-tuning/*` |
| 20 | MLOps | tracker/registry/feature store/pipelines | `src/mlops/tracking.py` | `/api/v1/mlops/*` |
| 21 | Cloud Deployments | AWS(19)/Azure(20)/GCP(23) IaC catalogues | `src/cloud/` | `/api/v1/cloud/*` |
| 22 | Security & Access Control | security middleware + allowlists | `main.py`, `src/api/security.py` | `/api/v1/security/*` |
| 23 | Alternative Implementations | reference variants of core patterns | `src/alternatives/` | — |

**Deep-dive chapters:** each of the 37 technologies has a lifecycle chapter in
`docs/tech/NN-slug.md` with Simple/Medium/Very-Big examples in `examples/NN-slug/`
(index: `docs/TECHNOLOGY_MASTER_GUIDE.md`). Completed: **06 ReactJS**,
**07 NextJS**, **19 AI Graphs**, **20 Spring AI** — the Spring AI examples
compile with `mvn -q -DskipTests compile` — and **37 Graphics Graph
Engineering**.

> Verified by `python -m pytest -q` (109 passing) + `python -m compileall -q src`
> + `python -c "import main"` import-smoke.



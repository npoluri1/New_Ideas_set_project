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
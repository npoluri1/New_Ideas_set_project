### 2.13 Expanded Tech Stack (2026 Edition) — Classical AI → AGI + AWS AgentCore + Free Tools

The expanded tech surface this codebase maps to. Rows marked `[NEW]` are additions beyond the original 107-row map.

| # | Tech | File | Lines / Where |
|---|---|---|---|
| 108 | **[NEW] LLM (Large Language Model)** | `src/llm/provider.py` | `LLMProvider(ABC):15`; `MultiProvider:192` walks the chain |
| 109 | **[NEW] Foundation Model (Claude/GPT/Gemini/Llama)** | `src/llm/provider.py` | Anthropic:41, OpenAI:87, Groq:127, Local:167 |
| 110 | **[NEW] Tokenization** | `src/rag/chunker.py` | `DocumentChunker` (sentence/recursive split ≈ token-aware) |
| 111 | **[NEW] Attention mechanism** | `src/observability/tracing.py` | `Tracer:33` — per-span attribution makes attention visible |
| 112 | **[NEW] Transformer architecture** | (server-side in every provider) | `src/llm/provider.py` wraps it |
| 113 | **[NEW] Softmax + Beam Search** | `src/llm/prompt_templates/self_consistency.py:6` + `tree_of_thought.py:6` | client-side approximation via majority vote / branch explore |
| 114 | **[NEW] Classical AI (rules / expert systems / decision trees)** | `src/trading/options_pricing.py` | Black-Scholes closed-form = symbolic rules |
| 115 | **[NEW] Classical ML (supervised / RL / RandomForest)** | `src/analytics/technicals.py` | 50+ handcrafted features; ideal for sklearn regime classifier |
| 116 | **[NEW] Neural Networks (perceptron / MLP / activations)** | `src/rag/embeddings.py` | `EmbeddingEngine` is a tiny NN |
| 117 | **[NEW] Deep Learning (Transformers / CNNs / LSTMs)** | every LLM provider in `src/llm/provider.py` | server-side DL models |
| 118 | **[NEW] Generative AI** | `MultiProvider.complete` (`provider.py:192`) | text/code/image generation |
| 119 | **[NEW] Agentic AI** | `BaseAgent.execute` (`base_agent.py:235`) | plan → act → observe → reflect loop |
| 120 | **[NEW] NumPy** | `src/analytics/technicals.py`, `src/rag/retriever.py` | N-dim arrays, cosine sim, vectorized math |
| 121 | **[NEW] Pandas** | `src/trading/market_data.py`, `src/api/trading.py` | DataFrame, time-series, CSV I/O |
| 122 | **[NEW] Scikit-learn** | roadmap: `src/api/analytics.py` `regime/detect L559` | classification/clustering/dim-reduction |
| 123 | **[NEW] TensorFlow / TF Serving / TF Lite** | roadmap: `src/rag/embeddings.py`, `src/fine_tuning/` | NN training + serving |
| 124 | **[NEW] PyTorch** | roadmap: `src/fine_tuning/lora.py:49` | dynamic graphs, autograd |
| 125 | **[NEW] LangChain (idiom)** | `src/llm/prompt_templates/__init__.py:11` + `src/workflows/` | chain composition; one-import swap to actual LangChain |
| 126 | **[NEW] Vector RAG** | `src/rag/pipeline.py` | chunk → embed → retrieve → rerank → generate |
| 127 | **[NEW] GraphRAG** | roadmap: extend `src/rag/retriever.py` with `GraphRetriever` | entities + relationships stored in `EpisodicMemory:72` |
| 128 | **[NEW] Vectorless RAG (PageIndex)** | roadmap: `src/rag/pageindex.py` | structure-aware retrieval over complex docs |
| 129 | **[NEW] Hybrid RAG (vector + BM25)** | roadmap: extend `Retriever` (`src/rag/retriever.py`) | keyword precision + semantic recall |
| 130 | **[NEW] Multi-Modal Parsing** | roadmap: `src/rag/multimodal.py` | text + image + table parsing |
| 131 | **[NEW] Privacy-Preserving ML / Local LLM** | `LocalProvider` (`provider.py:167`) | fully offline path |
| 132 | **[NEW] Function Calling (reliable structured outputs)** | `BaseAgent.act` (`base_agent.py:165`) ↔ `MCPProtocol.call_tool` | JSON action contract |
| 133 | **[NEW] Tool-Augmented LLM** | `MCPServer` (`src/mcp/server.py:23`) — 5 tools | web_search / calculator / database_query / file_read / api_call |
| 134 | **[NEW] Domain-Specific Fine-Tuning** | `DatasetBuilder` (`src/fine_tuning/dataset.py:10`) → `LoRATrainer:49` | finance/healthcare/legal verticals |
| 135 | **[NEW] LoRA + QLoRA + Distillation** | `src/fine_tuning/lora.py:16/33/49` | low-rank adapters + 4-bit quant + teacher-student |
| 136 | **[NEW] AI Evals (LLM-as-Judge)** | `src/evaluation/evaluator.py` + `benchmarks.py` | regression + benchmark suite |
| 137 | **[NEW] Langfuse-style Observability** | `Tracer` (`src/observability/tracing.py:33`) | drop-in swap to Langfuse |
| 138 | **[NEW] DeepEval-style Eval** | `Evaluator` (`src/evaluation/evaluator.py`) | drop-in swap to DeepEval |
| 139 | **[NEW] Sandboxed Code Execution** | roadmap: wrap `CodeAgent` in subprocess | no network, no FS escape |
| 140 | **[NEW] Persistence / Checkpointing** | `EpisodicMemory:72` + `SemanticMemory:144` | long-term state |
| 141 | **[NEW] Production Latency Optimization** | `ResponseCache:135`, `ModelRouter:179`, `CostTracker:49` | caching, right-model routing, cost control |
| 142 | **[NEW] AWS Bedrock (vendor-neutral abstraction)** | `MultiProvider.complete` (`provider.py:192`) | drop-in for Bedrock InvokeModel |
| 143 | **[NEW] AWS AgentCore Runtime** | `BaseAgent.execute` (`base_agent.py:235`) | serverless agent execution |
| 144 | **[NEW] AWS AgentCore Gateway** | `AIGateway.process` (`src/core/gateway.py:214`) + `MCPServer:23` | MCP-compatible tool routing |
| 145 | **[NEW] AWS AgentCore Memory** | `MemoryManager` (`src/core/memory/store.py:235`) | short + long-term |
| 146 | **[NEW] AWS AgentCore Identity** | `Settings` env vars (`src/core/config.py:21`) | auth, pluggable |
| 147 | **[NEW] AWS AgentCore Observability** | `Tracer:33` + `MetricsCollector:15` | traces + metrics |
| 148 | **[NEW] Amazon OpenSearch (hybrid retrieval)** | roadmap: swap `Retriever` backend | vector + BM25 |
| 149 | **[NEW] Amazon Bedrock Reranker** | `Reranker` (`src/rag/reranker.py`) | cross-encoder re-score |
| 150 | **[NEW] Amazon Bedrock Guardrails** | `GuardrailPipeline` (`src/core/guardrails/pipeline.py:187`) | 7-layer safety |
| 151 | **[NEW] Amazon S3 (knowledge repo)** | `DATA_DIR` (`src/core/config.py`) | document storage |
| 152 | **[NEW] PostgreSQL (metadata)** | roadmap: SQL-backed MemoryManager | structured metadata |
| 153 | **[NEW] AWS Lambda / API Gateway / WAF** | `RateLimiter:104` + `CORSMiddleware` + FastAPI | edge protection |
| 154 | **[NEW] AWS Cognito (identity)** | `Settings` env vars | pluggable auth |
| 155 | **[NEW] AWS CloudWatch (observability)** | `MetricsCollector.summary()` | drop-in |
| 156 | **[NEW] Voice AI (Whisper)** | roadmap: `src/agents/whisper_agent.py` | speech-to-text → agent → order |
| 157 | **[NEW] SQL (PostgreSQL)** | roadmap: `src/core/memory/store.py` SQL backend | structured queries |
| 158 | **[NEW] LangSmith / W&B Tracing** | `Tracer` (`src/observability/tracing.py:33`) | swap-in for LangSmith |
| 159 | **[NEW] Ragas (RAG eval)** | roadmap: `src/evaluation/ragas.py` | RAGAS-style scoring |
| 160 | **[NEW] Promptfoo (prompt regression)** | roadmap: `src/evaluation/promptfoo.py` | prompt A/B |
| 161 | **[NEW] Spring AI client compatibility** | every REST endpoint in `main.py` | drop-in Spring Boot consumer |
| 162 | **[NEW] Universal System Prompt template** | new `prompts/universal_system_prompt.md` | 10-section copy-paste template |
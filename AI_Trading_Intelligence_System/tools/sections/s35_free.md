## 35. Free Models & Tools Catalog (Production-Friendly, 2026)

A vendor-neutral catalog of free / freemium models, tools, and providers you can plug into `MultiProvider` (`src/llm/provider.py:192`). Free tier limits are accurate to mid-2026.

### 35.1 Free LLM APIs

| Provider | Model | Free Tier | Best For | Wire-in |
|---|---|---|---|---|
| 🟢 **Groq** | Llama 3.1 8B Instant | 30 req/min, 14.4K req/day | Real-time chat, dev | `GroqProvider` (`provider.py:127`) |
| 🟢 **Groq** | Mixtral 8x7B | 30 req/min | Creative writing | same |
| 🟢 **Groq** | Gemma 2 9B IT | 30 req/min | Lightweight | same |
| 🟢 **Google AI Studio** | Gemini 2.5 Flash | 15 RPM, 1M tok/min | Multimodal, 1M context | add `GeminiProvider` |
| 🟢 **Google AI Studio** | Gemini 2.0 Flash | 15 RPM | Vision, function calling | same |
| 🟢 **Cohere Trial** | Command R+ | 1K req/mo | RAG, tool use | add `CohereProvider` |
| 🟢 **Mistral La Plateforme** | Mistral Small | 1 req/s | Multilingual | add `MistralProvider` |
| 🟢 **DeepSeek** | DeepSeek R1 | OpenAI-compatible, free API tier | Reasoning, COT | add `DeepSeekProvider` |
| 🟢 **DeepSeek** | DeepSeek V3 | OpenAI-compatible | Code, math | same |
| 🟢 **OpenRouter** | Many | $1 free credit | Multi-model A/B | add `OpenRouterProvider` |
| 🟢 **Together AI** | Llama 3.1 70B | $5 free credit/mo | Open-source frontier | add `TogetherProvider` |
| 🟢 **HuggingFace Inference** | Many open models | Limited free API | BGE embeddings, rerankers | already used by `EmbeddingEngine` |

### 35.2 Local Models (fully free, fully private)

| Model | Size | Use | Run via |
|---|---|---|---|
| 🟦 **Ollama** | 4B–70B+ | Any local | `LocalProvider` (`provider.py:167`) over `http://localhost:11434/v1` |
| 🟦 **llama.cpp** | 7B–70B | CPU/GPU | same |
| 🟦 **vLLM** | any HF model | High-throughput server | add `VLLMProvider` |
| 🟦 **LM Studio** | any GGUF | Desktop GUI | expose OpenAI-compatible endpoint |
| 🟦 **GPT4All** | 7B–13B | Desktop, no GPU needed | same |
| 🟦 **Jan** | open-source | Local ChatGPT-style UI | same |

### 35.3 Free Vector Databases

| Tool | Type | Free Tier | Notes |
|---|---|---|---|
| 🟢 **Qdrant Cloud** | Managed | 1 GB free | swap into `Retriever` (`src/rag/retriever.py`) |
| 🟢 **Pinecone** | Managed | 1 index free | same |
| 🟢 **Weaviate Cloud** | Managed | 10K objects free | same |
| 🟢 **Chroma** | Self-hosted | Unlimited (OSS) | local |
| 🟢 **pgvector** | Postgres ext | OSS | + your existing PG |
| 🟢 **LanceDB** | Embedded | Unlimited (OSS) | in-process |

### 35.4 Free Embedding & Reranking APIs

| Tool | Model | Free Tier |
|---|---|---|
| 🟢 HuggingFace | sentence-transformers/all-MiniLM-L6-v2 | Free inference API (rate-limited) |
| 🟢 HuggingFace | BAAI/bge-large-en-v1.5 | same |
| 🟢 Cohere Trial | embed-english-v3.0 | 1K req/mo |
| 🟢 Jina AI | jina-embeddings-v2-base | 1M tokens/mo |
| 🟢 Voyage AI | voyage-3 | 50M tokens (initial credit) |

### 35.5 Free Dev Tools

| Tool | Use |
|---|---|
| 🟪 **GitHub Copilot Free** | 50 completions/mo |
| 🟪 **Cursor** | AI editor, free tier |
| 🟪 **Continue.dev** | Open-source AI coding (VS Code) |
| 🟪 **Aider** | AI pair programming in terminal |
| 🟪 **Ollama + Open WebUI** | Self-hosted ChatGPT UI |

### 35.6 Free Observability & Eval

| Tool | Use | Wire-in |
|---|---|---|
| 🟪 **Langfuse** | Tracing, eval, prompt mgmt | swap-in for `Tracer` (`src/observability/tracing.py:33`) |
| 🟪 **DeepEval** | LLM unit tests | swap-in for `Evaluator` (`src/evaluation/evaluator.py`) |
| 🟪 **Phoenix (Arize)** | Tracing | same |
| 🟪 **Weights & Biases** | Experiments, sweeps | same |
| 🟪 **Ragas** | RAG eval | add `src/evaluation/ragas.py` |
| 🟪 **Promptfoo** | Prompt regression | swap-in |
| 🟪 **OpenLLMetry** | OpenTelemetry-style | swap-in |

### 35.7 Free Deployment Targets

| Target | Use |
|---|---|
| 🟪 **Fly.io** | Free tier VMs |
| 🟪 **Render** | Free web services |
| 🟪 **Railway** | $5 free credit/mo |
| 🟪 **Hugging Face Spaces** | Free Gradio/Streamlit |
| 🟪 **Modal** | Free serverless GPU hours |
| 🟪 **Replicate** | Free CPU, $0.0001/GPU-sec |

### 35.8 Code Snippet — register 3 free providers with one line each

**💻 Code (python):**
```python
# in main.py boot — alongside the existing providers
from src.llm.provider import MultiProvider, GroqProvider  # already wired

# 1. Free Groq (already there — re-stated for reference)
llm.add_provider(GroqProvider(api_key=settings.GROQ_API_KEY, model="llama-3.1-8b-instant"))

# 2. Free Gemini Flash (drop-in addition)
from src.llm.provider import GeminiProvider  # subclass to add
llm.add_provider(GeminiProvider(api_key=settings.GEMINI_API_KEY, model="gemini-2.5-flash"))

# 3. Free local Ollama (already there — re-stated)
from src.llm.provider import LocalProvider
llm.add_provider(LocalProvider(base_url="http://localhost:11434/v1", model="qwen2.5-coder:7b"))
```

Result: `MultiProvider` walks the chain (paid → free → local) with zero hard-coded preference. Falls back to local even if all APIs are down — `LocalProvider.complete()` always returns deterministic text.

---
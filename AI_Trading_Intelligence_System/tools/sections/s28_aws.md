## 28. AWS AgentCore-Inspired Reference Architecture

A reference architecture (AWS-style) that this repo **already implements** in a vendor-neutral form. Each component on the left maps to a concrete file/line on the right.

### 28.1 Reference Components vs This Repo

| AWS-style Component | Description | This repo |
|---|---|---|
| 🌐 **API Gateway + WAF** | Edge protection, rate limit, auth | `main.py` `app.add_middleware(CORSMiddleware)` + `RateLimiter:104` |
| 🟪 **AgentCore Runtime** | Serverless execution, scaling, isolation | `BaseAgent.execute()` (`src/agents/base_agent.py:235`) + `asyncio` loop |
| 🟪 **Agent Frameworks** (Strands / LangGraph / CrewAI / LlamaIndex) | Orchestration + tools | `src/workflows/graphs/{research,trading,analysis}_graph.py:12` + `src/agents/orchestrator.py` |
| 🚦 **AgentCore Gateway** | MCP-compatible tool routing | `src/mcp/server.py:23` + `src/core/gateway.py:214` |
| 🟨 **AgentCore Memory** | Short-term + long-term | `WorkingMemory:32` + `EpisodicMemory:72` + `SemanticMemory:144` + `ProceduralMemory:193` |
| 🟢 **Knowledge Ingestion** | S3 → chunk → embed → index | `DocumentChunker` (`src/rag/chunker.py`) + `EmbeddingEngine` (`src/rag/embeddings.py`) + `Retriever` (`src/rag/retriever.py`) |
| 🟢 **Hybrid Retrieval** | Vector + BM25 keyword | `Retriever.search()` (cosine) + future BM25 keyword branch — `src/rag/retriever.py` |
| 🟢 **Relevance Optimization** | Bedrock Reranker | `Reranker.rerank()` cross-encoder (`src/rag/reranker.py`) |
| 🛡 **Bedrock Guardrails** | Content filter, PII redaction, denied topics | `GuardrailPipeline` (`src/core/guardrails/pipeline.py:187`) — 7 layers |
| 🔘 **Tool Calling / Enterprise Actions** | Lambda-backed actions, human-in-the-loop | `MCPServer` (`src/mcp/server.py:23`) — 5 tools; bracket orders need approval in `OrderManagement` (`src/trading/order_management.py`) |
| 🏷 **Identity & Security** | Cognito-style auth | `Settings` env vars (`src/core/config.py:21`) — pluggable |
| 📊 **Observability & Evaluation** | CloudWatch + X-Ray | `Tracer:33` (`src/observability/tracing.py`) + `MetricsCollector:15` (`src/observability/metrics.py`) + `Evaluator` (`src/evaluation/evaluator.py`) |
| 🏷 **Governance & Approval Gates** | Centralised policy, CAB approval | `Settings` (`src/core/config.py:21`) — 50+ env-typed knobs |
| 🟦 **S3-style repository** | Document storage | `DATA_DIR` (`src/core/config.py`) + filesystem |
| 🟦 **PostgreSQL-style metadata** | Structured metadata | future: swap `MemoryManager` store for SQL backend |
| 🟪 **Bedrock Generation** | Final response with citations | `RAGGenerator.generate()` (`src/rag/generator.py`) — `direct / chain_of_thought / refine` strategies |

### 28.2 Skills you build exercising every layer

```
✅ Reason        — SelfConsistencyTemplate (self_consistency.py:6)
✅ Plan          — PlannerAgent (planner_agent.py) + ResearchGraph
✅ Use tools     — MCP server (src/mcp/server.py:23) — 5 tools
✅ Access knowledge — RAG pipeline (src/rag/pipeline.py)
✅ Make decisions — CriticAgent (critic_agent.py) + AgentOrchestrator._debate()
✅ Execute workflows — TradingGraph (trading_graph.py:12) + OrderManagement (order_management.py)
```

### 28.3 Production MCP stack

- `MCPs` — Anthropic's open standard; `src/mcp/protocol.py` is the in-process server
- `agent workflows` — `src/workflows/graphs/`
- `backend integration` — `src/api/` 7 routers
- `data pipelines` — `src/rag/pipeline.py` ingest + query
- `security` — Guardrails (§13), Gateway (§15), Governance (§18)
- `deployment` — §24 + `docker/`

### 28.4 Reference AWS services that map 1-to-1

| AWS Service | This repo |
|---|---|
| Amazon Bedrock | `MultiProvider.complete()` (`provider.py:192`) |
| AgentCore (Runtime) | `BaseAgent.execute()` (`base_agent.py:235`) |
| AgentCore (Gateway) | `MCPServer` + `AIGateway` |
| AgentCore (Memory) | `MemoryManager` |
| AgentCore (Identity) | `Settings` env vars |
| AgentCore (Observability) | `Tracer` + `MetricsCollector` |
| OpenSearch Service | `Retriever` (in-memory cosine; swap for OpenSearch client) |
| Bedrock Guardrails | `GuardrailPipeline` |
| Bedrock Reranker | `Reranker` |
| AWS Lambda | MCP tool handlers |
| Cognito | auth layer (pluggable) |
| S3 | `DATA_DIR` filesystem |
| PostgreSQL | future: SQL-backed MemoryManager |
| CloudWatch | `MetricsCollector.summary()` |
| API Gateway | `main.py` FastAPI |
| AWS WAF | `RateLimiter:104` + `CORSMiddleware` |

### 28.5 Code Snippet — pluggable vector store (mock S3+OpenSearch swap)

**💻 Code (python):**
```python
# src/rag/retriever.py — extend with a vector_store backend
from abc import ABC, abstractmethod

class VectorStore(ABC):
    @abstractmethod
    def upsert(self, id: str, vector: list[float], metadata: dict): ...
    @abstractmethod
    def search(self, vector: list[float], top_k: int) -> list[dict]: ...

class InMemoryStore(VectorStore):
    def __init__(self): self._docs: dict[str, dict] = {}
    def upsert(self, id, vector, metadata):
        self._docs[id] = {"vector": vector, "metadata": metadata}
    def search(self, vector, top_k):
        import numpy as np
        q = np.array(vector)
        scored = []
        for id, d in self._docs.items():
            sim = float(np.dot(q, np.array(d["vector"])) / (np.linalg.norm(q) * np.linalg.norm(d["vector"]) + 1e-9))
            scored.append({"id": id, "score": sim, **d["metadata"]})
        return sorted(scored, key=lambda x: -x["score"])[:top_k]

# Swap to OpenSearch by subclassing — same interface
class OpenSearchStore(VectorStore):
    def __init__(self, host: str, index: str): ...
    def upsert(self, id, vector, metadata): ...
    def search(self, vector, top_k): ...
```

---
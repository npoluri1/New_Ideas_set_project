## 30. LLM Architecture Choice Matrix — 10 Architectures

Choosing the right LLM architecture starts with one question: **what does your application actually need the model to do?**

Different workloads require different combinations of knowledge, reasoning, tools, privacy, latency, and autonomy.

### 30.1 The 10 Architectures (decision matrix)

| # | Architecture | When to choose | File/Pattern in this repo |
|---|---|---|---|
| 🟪 **1. Prompt-Based LLM** | Quick answers from general model knowledge | `MultiProvider.complete()` direct call (`src/llm/provider.py:192`); use when `use_agents=false, use_rag=false` in `main.py:259` |
| 🟢 **2. RAG (Vector)** | Responses from private docs / frequently updated info | `RAGPipeline.query()` (`src/rag/pipeline.py`); use `use_rag=true` |
| 🟢 **3. GraphRAG** | Retrieval depends on entities, connections, relationships | roadmap: layer `GraphRetriever` over `Retriever.search()` (`src/rag/retriever.py`) — relationships stored in `EpisodicMemory` (`store.py:72`) |
| 🟢 **4. Hybrid RAG** | Semantic + keyword (BM25) when either alone misses context | roadmap: `Retriever` (cosine) + `BM25KeywordSearch` extension |
| 🟧 **5. Fine-Tuned LLM** | Consistent terminology, formatting, response style | `LoRATrainer` (`src/fine_tuning/lora.py:49`) + `FineTuningTrainer` (`src/fine_tuning/trainer.py:13`) |
| 🟧 **6. Domain-Specific Fine-Tuning** | Deeper expertise — healthcare, finance, law, engineering | `DatasetBuilder` (`src/fine_tuning/dataset.py:10`) → `FineTuningTrainer.run_pipeline` |
| 🟪 **7. Function Calling** | Reliable structured outputs for predefined actions | JSON `{action, action_input}` contract in `BaseAgent.act()` (`base_agent.py:165`) ↔ MCP `MCPProtocol.call_tool` (`src/mcp/protocol.py`) |
| 🔘 **8. Tool-Augmented LLM** | Access to APIs, DBs, search, calculators | 5 MCP tools (`web_search / calculator / database_query / file_read / api_call`) registered in `main.py` boot |
| 🟪 **9. Agentic Architecture** | Autonomous, multi-step tasks: planning + execution + verification | `BaseAgent.execute` ReAct loop (`base_agent.py:235`) — `think:135, act:165, observe:201, reflect:210` |
| 🟪 **10. Multi-Agent Architecture** | Multiple specialised agents coordinating to one objective | `AgentOrchestrator` (`src/agents/orchestrator.py`) — 5 patterns: hierarchical / parallel / sequential / federated / debate |

### 30.2 Decision Flow (mental model)

```
Need private / updated knowledge?
├── Yes → Need relationships?
│        ├── Yes → GraphRAG (#3)
│        ├── Need keyword precision? → Hybrid RAG (#4)
│        └── Default → RAG (#2)
├── Need consistent style / format / terminology?
│        ├── General → Fine-Tuned LLM (#5)
│        └── Domain  → Domain-Specific Fine-Tuning (#6)
└── No → Need structured outputs for actions?
         ├── Predefined actions → Function Calling (#7)
         ├── External APIs/DBs   → Tool-Augmented LLM (#8)
         └── Multi-step autonomous → Agentic (#9) → multi-agent (#10)
Default → Prompt-Based LLM (#1)
```

### 30.3 Code Snippet — adapter pattern lets you switch architectures

**💻 Code (python):**
```python
# src/llm/architectures.py — uniform interface
from abc import ABC, abstractmethod

class LLMArchitecture(ABC):
    @abstractmethod
    async def answer(self, query: str, context: dict) -> dict: ...

class PromptBased(LLMArchitecture):
    def __init__(self, provider): self.provider = provider
    async def answer(self, query, context):
        r = await self.provider.complete(query, "")
        return {"answer": r.get("content",""), "arch": "prompt_based"}

class RAGArch(LLMArchitecture):
    def __init__(self, rag): self.rag = rag
    async def answer(self, query, context):
        r = await self.rag.query(query)
        return {"answer": r["answer"], "sources": r["sources"], "arch": "rag"}

class Agentic(LLMArchitecture):
    def __init__(self, agent): self.agent = agent
    async def answer(self, query, context):
        state = await self.agent.execute(query, context=context)
        return {"answer": state.result, "steps": len(state.steps), "arch": "agentic"}
```

The `main.py:259` `chat()` handler effectively picks one of these three classes based on `use_agents` / `use_rag` flags.

### 30.4 When **not** to use which

| Don't pick | Reason |
|---|---|
| Fine-Tuning for fresh data | Use RAG instead — fine-tuning costs $$ and goes stale |
| GraphRAG for tiny corpora | Graph index is overkill below ~10K docs |
| Multi-Agent for single-step tasks | Latency + cost > benefit; use Prompt-Based |
| Agentic for < 2 steps of planning | ReAct loop overhead > actual work |

---
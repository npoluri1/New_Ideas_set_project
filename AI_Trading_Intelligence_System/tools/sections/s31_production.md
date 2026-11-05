## 31. Production AI Optimization Patterns (7 Patterns)

Building constraint-driven production AI systems is about **balancing latency, quality, cost, and scalability** — not just making the agent work.

### 31.1 The 7 Patterns

| # | Pattern | Trade-off | Where in this repo |
|---|---|---|---|
| 📊 **1. Measure Before You Optimize** | Without observability, bottlenecks remain hidden | `Tracer.start_trace` (`src/observability/tracing.py:33`); `MetricsCollector` (`src/observability/metrics.py:15`) |
| 📊 **2. Find the Bottleneck** | Optimize the biggest bottleneck first | per-component latency in `Tracer._traces`; LLM vs tool vs retrieval breakdown |
| 📊 **3. Eliminate Unnecessary Work** | Semantic caching, tool caching, prompt optimization, context compression | `ResponseCache` (`src/core/gateway.py:135`) — TTL + LRU; `ContextCompressor` (future) |
| 🟪 **4. Right Model for the Right Task** | FAQ → small, RAG → medium, complex → frontier | `ModelRouter` (`src/core/gateway.py:179`) picks model by prompt complexity heuristics |
| 🟪 **5. Execute in Parallel** | Parallelize independent tool calls; conditional routing | `asyncio.gather` in `src/api/analytics.py` `/risk/correlation L325` |
| 🟪 **6. Stream Responses** | Improves perceived latency without reducing total time | `MultiProvider.complete()` streaming via any provider that supports it; frontend `useWebSocket.ts` |
| 🟪 **7. Reduce Token Processing** | Top-K retrieval, compress context, prune history | `Retriever.search(..., top_k=5)`; `Reranker.rerank(question, candidates, top_k=5)`; `WorkingMemory` (`store.py:32`) bounded push/pop |

### 31.2 Worked Example — "Your Customer Support Agent has 2s SLA but P95 Latency is 8s"

Apply each pattern in order:

1. **Measure** — `Tracer.stats()` reveals: 4s LLM, 2.5s retrieval, 1s tool, 0.5s guardrail.
2. **Find bottleneck** — LLM is biggest. Move from frontier model to medium model (Haiku-class).
3. **Eliminate unnecessary work** — `ResponseCache` on `assistant_id + prompt_hash` removes ~40% of repeat traffic.
4. **Right model** — Routing rule: `prompt_tokens < 200` → small model, `tokens < 1000` → medium, else frontier.
5. **Parallel** — If the agent calls 3 independent tools, run them with `asyncio.gather`.
6. **Stream** — Stream the LLM response via WS; user sees first token in 200ms.
7. **Reduce tokens** — Top-K=5 not 20; compress retrieved chunks; drop chat history older than 10 turns.

Result: P95 ≈ 2.1s. ✅

### 31.3 Code Snippet — Model Router with right-model selection

**💻 Code (python):**
```python
# src/core/gateway.py — extract from ModelRouter.select_model (L179)
from dataclasses import dataclass

@dataclass
class TaskProfile:
    estimated_tokens: int
    needs_tools: bool
    needs_reasoning: bool
    latency_budget_ms: int

def select_model(profile: TaskProfile) -> str:
    if profile.estimated_tokens < 200 and not profile.needs_reasoning:
        return "claude-haiku-4-5"        # small + fast
    if profile.latency_budget_ms < 1500:
        return "groq-llama-3.1-8b-instant" # medium + fast
    if profile.needs_reasoning:
        return "claude-sonnet-4-5"        # frontier + reasoning
    return "claude-sonnet-4-5"            # default
```

### 31.4 Production Traps to Avoid

| Trap | Why it bites |
|---|---|
| Calling the same tool twice in a row | Cache the result by `(tool_name, args_hash)` for at least 60s |
| Sending full chat history every turn | Keep last N turns; summarise older ones |
| Re-ranking 100 docs to pick top 5 | First retrieve top 20, then rerank — 5x cheaper |
| Streaming only after full LLM response | Stream chunks immediately — perceived latency ↓↓↓ |
| Same model for everything | Mix small/medium/frontier — cost ↓ 60-80% |

### 31.5 Verification — bench yourself

- Add a load test: `tests/test_system.py` already covers single-request flow.
- For 100 RPS: `wrk -t8 -c100 -d60s http://localhost:8189/api/v1/chat`
- Track P50/P95/P99 latency per pattern via `MetricsCollector.summary()`.

---
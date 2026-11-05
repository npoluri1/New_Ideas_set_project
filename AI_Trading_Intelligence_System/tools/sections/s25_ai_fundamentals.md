## 25. AI Fundamentals — LLMs · Foundation Models · Tokens · Embeddings · Attention · Transformers · Softmax · Beam Search

Building blocks for every AI layer in this codebase. Each concept is **mapped to the existing repo** where it concretely appears.

### 25.1 Layer-by-Layer Mental Model

| Concept | What it does | Where it lives in this repo |
|---|---|---|
| 🟪 **LLM (Large Language Model)** | Probabilistic next-token predictor trained on huge corpora | `src/llm/provider.py:15` (`LLMProvider` ABC) |
| 🟪 **Foundation Model** | Pre-trained base reused across tasks (Claude Opus/Sonnet/Haiku, GPT-4o, Gemini, Llama) | `src/llm/provider.py:41/87/127/167` (Anthropic/OpenAI/Groq/Local adapters) |
| 🟢 **Tokenization** | Text → integer IDs the model embeds | `src/rag/chunker.py` `DocumentChunker` (sentence/recursive split ≈ token-aware chunking) |
| 🟢 **Embeddings** | 384-dim unit vector per chunk/token | `src/rag/embeddings.py` `EmbeddingEngine.embed()` |
| 🟪 **Attention** | Soft lookup over context window | implicit in every LLM call; visualised via `src/observability/tracing.py:33` (which retrieved chunk "attended" to the prompt) |
| 🟪 **Transformer** | Self-attention + MLP block stack | the LLM providers wrap a Transformer endpoint; no extra config needed |
| 🟪 **Softmax** | Turn logits into a probability distribution | server-side; we approximate it client-side with `SelfConsistencyTemplate` (`self_consistency.py:6`) sampling paths and majority-voting |
| 🟪 **Beam Search** | Top-k sequence expansion at decode time | implicit in provider; we approximate it with `TreeOfThoughtTemplate` (`tree_of_thought.py:6`) exploring `branches=3` |

### 25.2 From basics → advanced (concrete exercises against this repo)

1. **What are LLMs & Foundation Models** — set `ANTHROPIC_API_KEY`, point `src/llm/provider.py:41` at `claude-sonnet-4-5`, call `MultiProvider.complete()` (`provider.py:192`). Swap providers by changing one config var.
2. **Tokenization, embeddings, attention** — `EmbeddingEngine.embed("hello world")` returns a 384-d unit vector; nearest-neighbor lookup via `Retriever.search()` (`src/rag/retriever.py`) is semantic search; attention flow is in the trace json.
3. **Transformers, softmax, beam search** — every provider in §4 wraps one. Softmax+beam-search are exercised by the `TreeOfThoughtTemplate` and `SelfConsistencyTemplate` (`tree_of_thought.py:6`, `self_consistency.py:6`).
4. **Fine-tuning, LoRA, distillation** — see §19 (`src/fine_tuning/lora.py:16/33/49`) and §20 (MLOps).
5. **RAG, MoE, prompt engineering** — see §7 (RAG), §5 (Prompting), §6 (Embeddings), §12 (Multi-Agent). MoE shows up in `LocalProvider` (`provider.py:167`) which can route to multiple local model variants.
6. **Real-world challenges & limitations** — see §13 (Guardrails), §15 (Gateway), §18 (Governance).

### 25.3 AI Evals — built into this repo

| Eval primitive | File | Line | Purpose |
|---|---|---|---|
| LLM-as-Judge loop | `src/evaluation/evaluator.py` | `Evaluator` | `evaluate(output, expected, criteria)` scores any output |
| Benchmark suites | `src/evaluation/benchmarks.py` | `BenchmarkSuite` | `accuracy_basic / reasoning / safety` runs |
| Metrics aggregation | `src/evaluation/metrics.py` | `EvaluationMetrics:8` | per-task rolling score |
| Offline regression | `tests/test_system.py` | – | pytest harness over golden prompts |

### 25.4 System Design reference points (this doc IS the design)

- §1 — end-to-end system diagram
- §3 — request walkthrough (line-anchored)
- §23 — flow diagrams (Request / ReAct / RAG / Multi-Agent)
- §15 — AI Gateway & inference economics

### 25.5 Code Snippet — softmax + beam-search-style majority vote (5 paths)

**💻 Code (python):**
```python
from src.llm.provider import MultiProvider
from src.llm.prompt_templates import PromptTemplateRegistry

async def majority_vote(question: str, paths: int = 5) -> dict:
    """Softmax-of-thought: ask the same question `paths` times and majority-vote."""
    registry = PromptTemplateRegistry()
    provider = MultiProvider()
    votes = []
    for i in range(paths):
        prompt = registry.render("self_consistency", task=question, num_paths=1)
        out = await provider.complete(prompt, "")
        votes.append(out.get("content", "").strip())
    winner = max(set(votes), key=votes.count)
    return {"answer": winner, "all_paths": votes,
            "votes_for_winner": votes.count(winner),
            "strategy": "softmax_majority_vote"}
```

This is the in-repo analogue of softmax + beam-search: each path is an independent sample, the majority vote is the temperature-0 best-of-N.

---
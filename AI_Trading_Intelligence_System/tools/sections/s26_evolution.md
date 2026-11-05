## 26. AI Evolution Layers — Predictive → Generative → Agentic → AGI (7 Layers)

The AI capability stack from symbolic rules to artificial general intelligence. Each layer maps to **where in this repo** you can see it exercised.

### 26.1 The 7 Layers (top-down)

| # | Layer | What changed | Concrete signal in this repo |
|---|---|---|---|
| 🟦 **L1 — Classical AI** | Rule-based systems, expert systems, decision trees | `src/trading/options_pricing.py` (Black-Scholes-style closed-form pricing = symbolic rules) |
| 🟦 **L2 — Classical ML** | Supervised, RL, Random Forests | `src/analytics/technicals.py` (50+ hand-coded indicators ≈ handcrafted ML features) |
| 🟦 **L3 — Neural Networks** | Perceptron, MLP, activations | implicit — `EmbeddingEngine` (`src/rag/embeddings.py`) is a small NN; `EmbeddingModel` |
| 🟪 **L4 — Deep Learning** | Transformers, CNNs, LSTMs, attention | every LLM provider in `src/llm/provider.py:41/87/127/167` is a DL model |
| 🟪 **L5 — Generative AI** | LLMs, diffusion, Claude/GPT/Gemini | `MultiProvider.complete()` (`provider.py:192`) |
| 🟪 **L6 — Agentic AI** | MCP, multi-agent, tool use, plan-act-reflect | `BaseAgent.execute` (`src/agents/base_agent.py:235`), `MCPServer` (`src/mcp/server.py:23`) |
| 🟪 **L7 — AGI** | Human-level across all topics | **not here yet**; every layer below points to it |

### 26.2 Progression arrows

```
Predictive AI ──▶ Generative AI ──▶ Agentic AI ──▶ AGI
   (L1–L4)            (L5)             (L6)           (L7)
```

### 26.3 What you can build TODAY with each layer

| Layer | Project idea (this repo) | Touches |
|---|---|---|
| L1 Classical AI | Add a rule-based "circuit-breaker" to `RiskManagement` (`src/trading/risk_management.py`): if portfolio VaR > 5%, auto-flatten within 60s | 🟦 🛡 |
| L2 Classical ML | Train an `if-then-else` regime classifier on the regime features at `src/api/analytics.py` `regime/detect L559` | 🟦 📊 |
| L3 Neural Nets | Replace `EmbeddingEngine` hash fallback with a tiny trained MLP for niche corpora | 🟦 🟢 |
| L4 Deep Learning | Add a fine-tuned BERT sentence-pair classifier as the `Reranker` (`src/rag/reranker.py`) | 🟪 🟢 |
| L5 Generative AI | `POST /api/v1/chat` (`main.py:259`) with no `use_agents` / `use_rag` flags = pure LLM call | 🟪 🟦 |
| L6 Agentic AI | `POST /api/v1/chat` with `use_agents=true` triggers `BaseAgent.execute` loop | 🟪 🟦 🔘 |
| L7 AGI | **Research project** — feed `TradingGraph` (`src/workflows/graphs/trading_graph.py:12`) a meta-controller that picks between strategies autonomously | 🟪 🌐 |

### 26.4 Why "layers" matter for production

- Production systems stack layers, never pick one. Example: a trade recommendation may use **L1 rule** (no trade if symbol halted) → **L2 ML** (regime classifier) → **L5 Generative** (narrative reasoning) → **L6 Agentic** (auto-route to OMS).
- This repo already mixes all layers: `RiskManagement` (L1), `technicals.py` (L2/L3), `EmbeddingEngine` (L3/L4), every LLM provider (L4/L5), `BaseAgent` (L6).

---
## 29. Python ML / DL Library Stack

The Python libraries any serious AI engineer must know — and **how each is used (or would be used) in this repo**.

### 29.1 Quick Reference Table

| Library | Primary use | Where this repo uses / would use it |
|---|---|---|
| 🟦 **NumPy** | N-dim arrays, linear algebra, FFT, RNG, vectorized math | `src/analytics/technicals.py` (50+ indicators use numpy); `EmbeddingEngine.embed()` (cosine sim); `src/rag/retriever.py` (vector ops) |
| 🟦 **Pandas** | DataFrame/Series, CSV/Excel I/O, groupby, merge, pivot, time-series | `src/trading/market_data.py` (top_gainers/losers/active); `src/api/trading.py` (portfolio positions); `src/analytics/technicals.py` (candles DF) |
| 🟦 **Scikit-learn** | Classification, regression, clustering, dim-reduction, train/test split, cross-val | ideal for: regime classifier (`src/api/analytics.py:559` `regime/detect`); sentence-feature TF-IDF in `src/rag/`; A/B eval harness in `src/evaluation/benchmarks.py` |
| 🟦 **TensorFlow** | Neural nets, GPU/TPU, TF Serving, TF Lite | alternative backend for `EmbeddingEngine` (`src/rag/embeddings.py`); production serving of a fine-tuned model from `src/fine_tuning/` |
| 🟪 **PyTorch** | Dynamic compute graphs, autograd, GPU tensors, torch.nn, torchaudio | alternative backend for fine-tuning in `src/fine_tuning/lora.py:49` (`LoRATrainer`); research-friendly agent policy nets |
| 🟪 **LangChain** | Chains, RAG pipelines, agent orchestration, prompt mgmt, vector store integrations, streaming | this repo implements the **idiom directly** in `src/llm/prompt_templates/__init__.py:11` (registry) and `src/workflows/` — a future swap-in is a one-import change |

### 29.2 Quick-comparison cheat sheet

| Task | Which library |
|---|---|
| Math on arrays/matrices | **NumPy** |
| Load CSV, clean data, group stats | **Pandas** |
| Regression, classification, clustering | **Scikit-learn** |
| Neural networks, transformers, GPU training | **PyTorch** or **TensorFlow** |
| LLM chains, agents, RAG | **LangChain** (idiom; this repo reimplements) |
| Prototype DL research | **PyTorch** (more pythonic, debug-friendly) |
| Production DL deployment | **TensorFlow** (TF Serving, TF Lite) or **PyTorch** (TorchServe) |

### 29.3 Project Ideas (each scope is realistic in 1–3 days)

| # | Project | Stack | Touches |
|---|---|---|---|
| P1 | Add a `scikit-learn` regime classifier (`RandomForestClassifier`) to replace the rules in `regime/detect` (`src/api/analytics.py:559`) | Pandas + sklearn + NumPy | 🟦 📊 |
| P2 | Train a tiny PyTorch sequence model (LSTM) on candles → next-day return | PyTorch + Pandas + NumPy | 🟪 🟦 📊 |
| P3 | Convert `EmbeddingEngine` to a sentence-transformer ONNX model + serve with TF Lite | TensorFlow / TF Lite | 🟪 🟢 |
| P4 | Build a `langchain`-style `Chain` abstraction in `src/llm/chains.py` | LangChain idiom | 🟪 |
| P5 | Pandas-based backtester over 10y of candles (extension of `backtest/run` `src/api/trading.py:1944`) | Pandas + NumPy | 🟦 📊 |

### 29.4 When to use which (decision flow)

```
Need GPU for DL training?
├── Yes, research-friendly  → PyTorch
├── Yes, production serve   → TensorFlow / TF Serving / TF Lite
└── No, classical ML        → Scikit-learn
Need tabular data?
├── Yes → Pandas + NumPy
└── No, just vectors      → NumPy
Need LLM orchestration?
└── Yes → LangChain idiom (this repo reimplements it)
```

---
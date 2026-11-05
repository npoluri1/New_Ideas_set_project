# Real-Time Stack Roadmap — From This Codebase to Institutional Grade

Maps the professional real-time trading architecture (Kafka/ClickHouse/Flink/ONNX/quantum)
to what this repository already has, what to add next, and the AGI/ASI/quantum horizon.
Everything shipped today is **paper-trading safe** — no real-money execution anywhere.

## What exists in this repo TODAY (v2.2)

| Professional concept | Already implemented here |
|---|---|
| Tick engine (low-latency feed handler) | **Go tick engine** `tickcore/` (:9191) — WS fanout, 50 instruments, 1s ticks, non-blocking broadcast, zero external deps |
| Multi-market broker surface | `src/broker/*` — 50+ instruments across US/NSE/SGX/HKEX/TSE/ASX/LSE + crypto/FX, Level-2 depth, margin, options Greeks, futures |
| AI signal generation | `src/broker/signals.py` — consensus fusion: fundamentals + news AI + technicals + 4 senior-broker personas + Go engine (+ live Yahoo context) |
| Sentiment analysis | `src/broker/news_ai.py` — day-seeded newswire with per-item sentiment + symbol/market rollups |
| Risk engine (basic) | `src/broker/risk_analytics.py` — parametric VaR, ES, beta, stress scenarios, concentration |
| **Monte Carlo risk (10k paths)** | `src/broker/montecarlo.py` — 3 vol scenarios, VaR 95/99, CVaR, drawdown distribution, margin-call probability |
| Kelly sizing | `src/broker/montecarlo.py::kelly_position_size` — optimal + fractional with drawdown cap |
| Stat-arb pairs | `src/broker/stat_arb.py` — correlation, OLS hedge ratio, z-score, AR(1) half-life, entry/exit |
| Natural-language trading | `src/broker/nl_orders.py` — parse/arm/evaluate/execute conditional rules ("buy 10 AAPL if RSI < 30") |
| Conversational execution | WS agent `ws_broker_chat` — streaming replies + live data cards (signals/quote/research/risk/pairs/kelly/conditional) |
| Prompt library | `src/broker/prompt_library.py` — 25 desk prompts, category-grouped, chat-executable |
| Real-time UI | Next.js dashboard: live ticker tape (WS), Live Signals board, Quant Lab, streaming AI assistant |
| Observability | `src/observability/*` tracing + metrics; tickcore /stats; health probes |

## Phase 1 — Harder Real-Time (weeks, no new infra)

| Gap | Action |
|---|---|
| Tick engine is simulated | Wire real exchange feeds: Kite Connect WS (NSE), Alpaca/IBKR WS (US), CCXT (crypto) → feed `tickcore.Instrument` states |
| Python consensus recomputes per request | Move scoring into tickcore (Go) triggered on-tick; Python subscribes as a client |
| 1-factor Monte Carlo | Upgrade to full covariance Cholesky correlation matrix in `montecarlo.py` (still pure Python, still deterministic seeds) |
| NL rules evaluated on demand | Add a 5s asyncio monitor loop in main.py startup calling `nl_orders.evaluate()` + pushing triggers to `/ws/agent-feed` |
| No persistence of chat/rules | Persist sessions + armed rules to SQLite (`src/storage`) so restarts keep state |

## Phase 2 — Institutional Data Plane (1–2 months)

| Stack item | Purpose here |
|---|---|
| **Redpanda/Kafka** | Replace in-proc WS fanout with a durable tick/event log; tickcore + Python + future services become consumer groups |
| **ClickHouse or QuestDB** | Persist every tick + order + fill for backtests (replaces the synthetic hash-seeded history with real replayable tape) |
| **Redis/Dragonfly** | Hot order-book snapshots, session state, armed-rule cache |
| **Feast-style feature store** | Materialize RSI/beta/momentum features used by `signals.py` so training == serving |
| **Apache Flink / ksqlDB** | Streaming signal computation (z-scores, VPIN, correlation breaks) instead of on-request computation |

## Phase 3 — ML & Execution (2–4 months)

| Stack item | Action |
|---|---|
| **ONNX Runtime / TensorRT** | Train gradient-boosting/LSTM signal models offline (PyTorch), export ONNX, serve sub-ms inference inside tickcore via cgo or sidecar |
| **Ray Serve / BentoML** | Model versioning + A/B for the consensus weights (persona weights become learned parameters) |
| **Ray RLlib** | RL execution agent optimizing order slicing against the simulated book (gym env wrapping `engine.py`) |
| **QuickFIX / FIX engine** | Broker connectivity when (and only when) going beyond paper — behind the existing human-in-the-loop gates |
| **Smart order router** | Extend `orders.py` fill model with venue routing + impact-aware slicing (TWAP/VWAP) |

## Phase 4 — Scale & Ops (ongoing)

| Stack item | Action |
|---|---|
| **Kubernetes + Istio** | tickcore, FastAPI, Next.js already containerize cleanly (`docker/`); add HPA on WS connection count |
| **Prometheus + Grafana + OTel** | Export tickcore counters (ticks pushed, fanout drops) + FastAPI tracer into OTel collector |
| **ArgoCD + canary** | Ship signal-weight changes as canary deployments with the evaluation harness gating promotion |

## AGI / ASI / Quantum feature tracker

| Horizon feature | Nearest implementable step here | Status |
|---|---|---|
| Natural-language trading | `nl_orders.py` full parse→arm→execute loop | ✅ shipped |
| Strategy explainability | Every signal carries named reasons + per-desk votes (`analysts`) | ✅ shipped |
| Autonomous strategy discovery | Grid/random search over consensus weights using the evaluation harness + Monte Carlo objective | 🟡 design |
| Adaptive risk models | Volatility-regime switch on scenario weights (calm/normal/crisis) in `montecarlo.py` | 🟡 partial |
| Self-evolving portfolio | Rebalance loop consuming `analytics.portfolio()` rebalance suggestions on a schedule | 🟡 design |
| Counterfactual trading | Replay engine over ClickHouse tape: "what if this fill was sliced" | 🔴 needs Phase 2 |
| Market regime oracle | HMM/change-point detection on tick features streaming in Flink | 🔴 needs Phase 2 |
| Perfect prediction (ASI) | Theoretical — not implementable; treat all claims skeptically | 🔴 research only |
| Quantum portfolio optimization (QAOA) | The 50-asset book is solved exactly in ms classically; quantum only wins at thousands of assets + complex constraints | 🔴 not yet useful |
| Quantum Monte Carlo speedup | Amplitude estimation needs fault-tolerant hardware; keep classical MC (already 10k paths < 1s) | 🔴 not yet useful |
| Post-quantum crypto | Swap TLS stacks when standards mandate; no app change | 🔴 tracked |

## Performance reference (this codebase, measured)

| Path | Measured |
|---|---|
| Go tick loop (50 symbols) | 1s cadence, sub-ms per tick batch, zero allocs in fanout hot path |
| Consensus scan (50 symbols × 5 sources) | ~200 ms end-to-end (Python) |
| Monte Carlo 10k paths × 10 days × 3 scenarios | ~2–4 s (pure Python; Phase 1 target < 500 ms via numpy vectorization) |
| WS agent round-trip (tool + streamed reply) | ~400 ms |
| NL rule arm + evaluate pass | < 5 ms per pass |

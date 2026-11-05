# AI Trading Intelligence System

## Description
AI-powered Trading platform for intelligent monitoring, control, and automated operations

## Architecture

The AI Trading Intelligence System follows a layered microservices architecture:

1. **API Gateway Layer** - Routes requests through /api/v1/ai-trading-intelligence-system/* endpoints with authentication, rate limiting, and request validation
2. **Orchestration Layer** - Manages workflow execution, state coordination, and inter-service communication
3. **Processing Layer** - Core intelligence engine for data analysis, pattern recognition, and decision-making
4. **Storage Layer** - Persistent storage for configuration, historical data, and generated artifacts
5. **Monitoring Layer** - Real-time telemetry collection, health checks, and performance metrics

Components communicate via asynchronous message passing with event-driven triggers for automated workflows.


## Unified Tech Stack

| Technology | Implementation | Purpose |
|-----------|---------------|---------|
| AI Agents | LangChain AgentExecutor | Autonomous task execution |
| Agentic AI | ReAct + Plan-Execute | Self-directed reasoning loops |
| MCP | MCP Tool Server | Standardized tool execution |
| LangGraph | StateGraph | Multi-step workflow orchestration |
| LangChain | Chains, Runnables | Composable LLM pipelines |
| Vector DB | Qdrant / Chroma | Semantic search |
| Long-Term Memory | Episodic + Semantic | Persistent knowledge |
| Knowledge Graphs | Neo4j / NetworkX | Entity-relationship storage |
| RAG | Retrieve → Augment → Generate | Context-aware LLM responses |
| AGI Concepts | Self-reflection, Meta-learning | Advanced reasoning |
| LLMs | GPT-4, Claude, LLaMA | Language understanding |
| Robotics | ROS 2 | Physical world interaction |
| Quantum Computing | Qiskit | Quantum optimization |
| Digital Twins | Real-time simulation | Virtual physical replicas |
| Edge AI | ONNX Runtime | On-device inference |
| IoT | MQTT | Device telemetry |
| Computer Vision | YOLO / ResNet | Object detection |
| Reinforcement Learning | PPO / DQN | Optimal policy learning |
| Multi-Agent Systems | Agent communication | Collaborative solving |

## API Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/v1/ai-trading-intelligence-system/process | Process input data and return results |
| POST | /api/v1/ai-trading-intelligence-system/analyze | Analyze data and generate insights |
| GET | /api/v1/ai-trading-intelligence-system/status | Get system status and health metrics |
| PUT | /api/v1/ai-trading-intelligence-system/configure | Update system configuration parameters |
| POST | /api/v1/ai-trading-intelligence-system/predict | Generate predictions based on input |
| GET | /api/v1/ai-trading-intelligence-system/report | Generate comprehensive summary report |
| POST | /api/v1/ai-trading-intelligence-system/optimize | Optimize system resources and parameters |
| GET | /api/v1/global/countries | List 196-country regimes (filters: region, eu, launch, sanctions_risk, q) |
| GET | /api/v1/global/countries/{iso2} | Country regime + jurisdiction gating summary |
| GET | /api/v1/global/stats | Regime statistics (regions, EU, crypto, sanctions risk) |
| GET | /api/v1/global/locales · /api/v1/global/regions · /api/v1/global/disclaimer | Locales, region rollups, legal disclaimer |


## TradeWorld Integration (consolidated into the single app)

TradeWorld — the global paper-trading & education demo — is no longer a separate
Next.js/NestJS/Go monorepo. Its features are ported **into this one application**:
the FastAPI backend serves the paper-trading + advisor surface, and the Next.js
frontend serves the TradeWorld pages under `/tradeworld`. Regime data lives in
`src/globalization/countries_data.py` (196 countries, self-contained).

### Native port (FastAPI + Next.js)

The TradeWorld paper-trading engine and advisor are ported into the Python platform and
served by the main app — no Node/Go services needed:

| Piece | Where | Notes |
|-------|-------|-------|
| Paper-trading engine | `src/tradeworld/engine.py` | 17 instruments, FNV-1a quotes, lot/tick rules, SGX 0.1% stamp duty, deterministic paper portfolio + paper orders |
| AI advisor card | `src/tradeworld/advisor.py` | Guardrailed advisor (injection/guarantee refusal), deterministic card, disclaimer from `countries_data` |
| API router | `src/api/tradeworld.py` | `GET/POST /api/v1/tradeworld/health · countries · instruments · quote/{symbol} · portfolio · orders · advisor` (7 routes, mounted in `main.py` STEP 7g2) |
| Tests | `tests/test_tradeworld.py` | 20 tests for engine, orders, advisor guardrails, and HTTP contracts |
| Frontend section | `frontend/src/app/tradeworld/*` | Landing, Countries, Trade, Portfolio, Advisor, Learn pages under `/tradeworld`; i18n (`en`/`ar` + 11 locales, RTL) via `frontend/src/components/tradeworld/locale.tsx`; API client `frontend/src/lib/tradeworldApi.ts` |

Open the demo at `http://localhost:4567/tradeworld`, calling `http://localhost:8189/api/v1/tradeworld/*`.

## Broker Suite (moomoo · IBKR Mobile · Kite-style features)

The **Broker Suite** adds the consumer-broker feature set of moomoo, IBKR Mobile and the
Indian apps (Kite/Groww/Upstox/Angel One) into the same single app — a multi-market paper
account with global markets, derivatives, advanced orders and portfolio analytics:

| Feature area | Where | Notes |
|-------|-------|-------|
| Instrument universe | `src/broker/universe.py` | 50+ instruments across US/NSE/SGX/HKEX/TSE/ASX/LSE + commodities, crypto and FX; synthetic screener fundamentals (PE, EPS growth, yield, RSI, shortable/borrow fee) |
| Quotes / Level-2 depth | `src/broker/engine.py` | Deterministic minute-wandered quotes + 10-level bid/ask ladder; persistent paper account state |
| Margin & buying power | `src/broker/margin.py` | SPAN-style rates by asset class + Indian segments (CNC 100% / MIS 20%); buying power, maintenance margin, leverage |
| Orders | `src/broker/orders.py` | Market / limit / stop / stop-limit / **bracket (OCO take-profit + stop-loss)**; TIF DAY/GTC/GTD/IOC; Indian MIS/NRML/CNC; margin checks; short-sell eligibility |
| Options chain + Greeks | `src/broker/options.py` | Strike ladder with IV, delta/gamma/theta/vega, OI, volume; NSE-style instrument codes |
| Futures & F&O board | `src/broker/futures.py` | NSE (NIFTY/BANKNIFTY) and CME (ES/NQ/CL/GC) 3-month contract board with lot sizes |
| Screener | `src/broker/screener.py` | 9 prebuilt screens (gainers, most-active, oversold, dividends, growth, india-large, US tech…) + filtered runs |
| Account / KYC / funds | `src/broker/account.py` | Profile + KYC level, per-currency wallets, value-preserving FX conversion |
| Calendars | `src/broker/calendars.py` | Dividends (ex/record/pay dates), earnings, IPO calendars |
| Portfolio analytics | `src/broker/analytics.py` | Allocation by class/region, P&L, total return, rebalancing suggestions |
| Watchlists & alerts | `src/broker/alerts.py` | Named multi-symbol watchlists with live snapshots; armed above/below price alerts |
| API router | `src/api/broker.py` | 30+ routes under `/api/v1/broker/*` (mounted in `main.py` STEP 7g3) |
| AI chat assistant | `src/broker/ai_chat.py` | ChatGPT-style trading assistant: intent detection + tool-calling over quotes/portfolio/options/screener/futures, multi-turn sessions, LLM replies with deterministic fallback |
| AI news + sentiment | `src/broker/news_ai.py` | Simulated newswire with per-item sentiment scores, symbol/market sentiment rollups, plus a deterministic archive: date-range fetch (old news back 92 days), country and per-company filters, category selection, `GET /broker/news/archive` + `/broker/news/filters` |
| Options strategy lab | `src/broker/strategies.py` | 8 multi-leg strategies (covered call, straddles, spreads, iron condor/butterfly) with max P&L, breakevens, margin, payoff tables, bias-based suggestions |
| Risk Lab | `src/broker/risk_analytics.py` | VaR, expected shortfall, beta, stress scenarios with hedges, Herfindahl concentration, combined risk score (IBKR RiskLab style) |
| Performance | `src/broker/equity.py` | Account-anchored equity curve, drawdown analysis, daily P&L, monthly returns |
| MarketPulse engine | `src/broker/market_pulse.py` | 1-second dynamic frames: VPIN-style order-flow toxicity from the L2 book (wall/spoof/iceberg/imbalance flags), 5-venue cross-venue arbitrage scanner net of fees+slippage, live risk frame with breach detection, deduped pulse alerts, rolling tape |
| WS quote streaming | `src/broker/ws.py` | Live tick push over `/ws/quotes` with per-client symbol subscriptions + `/ws/market-pulse` single-stream dynamic backbone (mounted with the `/ws` family) |
| Autonomous agent desk | `src/broker/agent_desk.py` | 6 specialized AI agents (momentum, contrarian, scalper, macro, risk, news) trading the shared paper book on a background cycle — per-agent positions/realized P&L/decision logs with structured reasoning, symbol-exclusivity across desks, global risk multiplier, toggle/flatten/reset controls, fills pushed to `/ws/agent-feed` |
| AI & analytics router | `src/api/broker_ai.py` | 22 routes under `/api/v1/broker/{ai,news,strategies,risk,performance}/*` + `/broker/agents` control surface (mounted in `main.py` STEP 7g4) |
| Tests | `tests/test_broker.py` | 47 tests across every module + HTTP contract smoke |
| Tests | `tests/test_broker_ai.py` | 20 tests covering chat/news/strategies/risk/performance endpoints |
| Frontend section | `frontend/src/app/broker/*` | Dashboard (account/margin/markets + live WS ticker + AI insights), Markets+screener+depth, **AI Assistant chat box (streaming WS agent)**, **AI News+Sentiment**, **Strategy Lab**, **Risk Lab**, **Performance (equity curve)**, **Live Signals (buy/sell consensus + pairs)**, **Quant Lab (Monte Carlo/Kelly/pairs)**, **AI Agents Desk (autonomous live trading)**, **Pulse Terminal (1s dynamic stream: order flow, venue arbitrage, live risk, alerts, tape)**, Options chain, Futures, Trade (all order types + Indian segments), Portfolio analytics, Watchlists, Alerts, Currencies, Calendars |

All broker features are **simulated paper trading** — deterministic prices, no real-money
execution. Open at `http://localhost:4567/broker`, calling `http://localhost:8189/api/v1/broker/*`.

## Real-Time AI Integration

This project integrates **all 19 AI/ML technologies** with real-time data capabilities:

| Capability | Implementation |
|-----------|---------------|
| **Real-Time Data** | Web search (DuckDuckGo, Wikipedia, NewsAPI) |
| **Free AI Models** | Phi-3, MiniLM, Florence-2 (via transformers) |
| **Premium Models** | GPT-4, Claude 3, Groq (via API keys) |
| **Model Config** | Set `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GROQ_API_KEY` env vars |
| **Auto Fallback** | Premium → Free local → Template-based generation |

### Quick Start
```bash
# Install dependencies
pip install -r requirements.txt

# Run with free models (no API key needed)
python src/main.py

# Or with premium models
set OPENAI_API_KEY=your_key_here
python src/main.py
```

### All 19 Technologies Integrated
1. **AI Agents** — LangChain AgentExecutor with real web search + LLM
2. **Agentic AI** — ReAct (perceive→reason→act→observe→reflect→iterate)
3. **MCP** — Model Context Protocol tool server
4. **LangGraph** — StateGraph workflow orchestration with branching
5. **LangChain** — Composable pipelines (Prompt→LLM→Parse→Memory→Tool)
6. **Vector DB** — Real embeddings via sentence-transformers, cosine similarity search
7. **Long-Term Memory** — Episodic, semantic, procedural with importance consolidation
8. **Knowledge Graphs** — NetworkX DiGraph with relationship traversal
9. **RAG** — Full pipeline: retrieve → augment → generate with real context
10. **AGI Concepts** — Chain-of-thought, self-reflection, meta-learning
11. **LLMs** — Multi-model gateway (Phi-3, GPT-4, Claude, Groq)
12. **Robotics** — Simulated ROS 2 control with sensor feedback
13. **Quantum Computing** — Qiskit-style circuit simulation (QAOA, Grover, VQE)
14. **Digital Twins** — Real-time state synchronization with predictions
15. **Edge AI** — Quantized inference (INT8/FP16), NPU/GPU acceleration
16. **IoT** — MQTT/CoAP device telemetry and command
17. **Computer Vision** — YOLO/Florence-2 object detection and scene understanding
18. **Reinforcement Learning** — PPO/DQN/SAC training with reward curves
19. **Multi-Agent Systems** — Hierarchical/federated agent coordination

## Claude Opus 4.8 + AI Technology Stack (May 2026)

| Technology | Model/Version | Status |
|-----------|---------------|--------|
| **Claude Opus 4.8** | `claude-opus-4-8` | **Latest (May 28, 2026)** — 6/7 benchmark leader |
| Claude Sonnet 4.6 | `claude-sonnet-4-6` | Balanced speed/intelligence |
| Claude Haiku 4.5 | `claude-haiku-4-5` | Fastest model |
| Claude Mythos Preview | Coming weeks | Next tier above Opus — Project Glasswing |
| Effort Control | low/medium/high/xhigh/max | Per-request thinking depth |
| Dynamic Workflows | Parallel subagent orchestration | Claude Code feature |
| Adaptive Thinking | Per-turn reasoning decisions | Opus 4.8 native |
| Fast Mode | 2.5x speed | $10/$50 per MTok |
| Mid-Conversation System | In-messages array | Active learning |

### Claude Opus 4.8 Benchmarks
| Benchmark | Score |
|-----------|-------|
| SWE-bench Pro | 69.2% |
| Terminal-Bench 2.1 | 74.6% |
| GDPval-AA | 1890 Elo |
| OSWorld-Verified | 83.4% |
| Online-Mind2Web | 84% |

### Quick Start
```bash
# Free (no API key)
python src/main.py

# With Claude Opus 4.8 (latest, best quality)
set ANTHROPIC_API_KEY=sk-ant-...
python src/main.py

# With Effort Control (Opus 4.8 feature)
set ANTHROPIC_API_KEY=sk-ant-...
set CLAUDEEFFORT=max
python src/main.py

# With Fast Mode (2.5x speed)
set ANTHROPIC_API_KEY=sk-ant-...
set CLAUDE_FAST_MODE=true
python src/main.py
```

### All 19 Technologies
AI Agents · Agentic AI · MCP · LangGraph · LangChain · Vector DB · Long-Term Memory · Knowledge Graphs · RAG · AGI Concepts · LLMs · Robotics · Quantum Computing · Digital Twins · Edge AI · IoT · Computer Vision · Reinforcement Learning · Multi-Agent Systems

## Enterprise & Banking AI Implementation Guide — Coverage Matrix
This repository also implements the **37-technology Enterprise & Banking AI
Implementation Guide**. The authoritative checklist lives in
`prompts/enterprise-implementation-guide.md`. New code, features, and bug fixes
must follow the guide end-to-end (see `AGENTS.md`).

| # | Technology | Implementation | Files | API |
|---|-----------|----------------|-------|-----|
| 1 | Agent / Multi-Agent System | 8 role-based agents + ReAct loop | `src/agents/` | `/api/v1/agents/*` |
| 2 | Agent Awareness | scope policies, compliance holds, escalation | `src/core/awareness.py` | `/api/v1/platform/awareness/*` |
| 3 | AI Design Patterns | 18-pattern catalog + allowlist | `src/core/patterns.py` | `/api/v1/platform/patterns/*` |
| 4 | Agent Loops / Looping | budgets, oscillation guard, kill switch | `src/core/loops.py` | `/api/v1/platform/loops/*` |
| 5 | REAct Pattern / Engine | ACTION/FINAL protocol, allowlist, budgets | `src/core/react_engine.py` | `/api/v1/platform/react/*` |
| 6 | Tool/Function Calling | governed ToolRegistry (10 tools) | `src/mcp/tools/` | `/api/v1/mcp/tools/*` |
| 7 | Multi-Provider LLM | Anthropic/OpenAI/Groq/Local | `src/llm/provider.py` | `/api/v1/gateway/*` |
| 8 | AI Gateway | routing, cache, rate limit, cost | `src/core/gateway.py` | `/api/v1/gateway/*` |
| 9 | Memory Management | episodic/semantic/working + recall | `src/core/memory/store.py` | `/api/v1/agents/*` |
| 10 | Agent Orchestrator | 5 coordination patterns | `src/agents/orchestrator.py` | `/api/v1/agents/*` |
| 11 | RAG | chunk→embed→retrieve→rerank→generate | `src/rag/` | `/api/v1/rag/*` |
| 12 | Vector Databases | cosine-ANN retriever + reranker | `src/rag/retriever.py` | `/api/v1/rag/*` |
| 13 | MCP | protocol + server + governed tools | `src/mcp/` | `/api/v1/mcp/*` |
| 14 | AI Graphs / Graph Engineering | 10 topologies, 11 presets, HITL, budgets, checkpoint, diagrams | `src/core/graph/` | `/api/v1/graph-engineering/*` |
| 15 | Prompt Engineering | 20+ prompts, 10 categories | `prompts/` | — |
| 16 | Guardrails & Safety | 7-layer pipeline, PII masking | `src/core/guardrails/pipeline.py` | `/api/v1/security/*` |
| 17 | Observability | tracing + metrics + JSON logging | `src/observability/` | `/api/v1/observability/*` |
| 18 | Evaluation & Benchmarking | evaluator + benchmarks + human feedback | `src/evaluation/` | `/api/v1/evaluations/*` |
| 19 | Fine-Tuning / LoRA / QLoRA | LoRATrainer + DatasetBuilder | `src/fine_tuning/` | `/api/v1/fine-tuning/*` |
| 20 | MLOps | tracker/registry/feature store/pipelines | `src/mlops/tracking.py` | `/api/v1/mlops/*` |
| 21 | Cloud Deployments | AWS(19)/Azure(20)/GCP(23) IaC catalogues | `src/cloud/` | `/api/v1/cloud/*` |
| 22 | Security & Access Control | security middleware + allowlists | `main.py`, `src/api/security.py` | `/api/v1/security/*` |
| 23 | Alternative Implementations | reference variants of core patterns | `src/alternatives/` | — |

**Deep-dive chapters:** the 37 technologies each have a full lifecycle chapter in
`docs/tech/NN-slug.md` with runnable Simple/Medium/Very-Big projects in
`examples/NN-slug/` — index: `docs/TECHNOLOGY_MASTER_GUIDE.md`. Latest completed
chapters: **10 MCP** (`docs/tech/10-mcp.md`, `examples/10-mcp/`), **11 LangChain**
(`docs/tech/11-langchain.md`, `examples/11-langchain/`), **12 LangGraph**
(`docs/tech/12-langgraph.md`, `examples/12-langgraph/`), **24 GuardRails**
(`docs/tech/24-guardrails.md`, `examples/24-guardrails/`), **35 Governance**
(`docs/tech/35-governance.md`, `examples/35-governance/`), plus earlier
**06 ReactJS**, **07 NextJS**, **19 AI Graphs**, **20 Spring AI** (compiles with
`mvn -q -DskipTests compile`), and **37 Graphics Graph Engineering**.

> Verified by `python -m pytest -q` (128 passing) + `python -m compileall -q src`
> + `python -c "import main"` import-smoke.

## Functional domain blueprint screen

The frontend now exposes the enterprise and fintech blueprint at **`/domains`**.
It is intentionally one reusable screen rather than 305 duplicated pages:

- `frontend/src/data/functionalDomains.ts` contains the typed catalog with all
  **37 technology rows** and all **305 numbered fintech functional-domain rows**.
- `frontend/src/app/domains/page.tsx` provides search, category filtering, AI
  stack filtering, a technology/functional-domain switcher, and a selected-row
  detail panel.
- Each selected row renders the same explicit lifecycle: **1. Frame → 2.
  Discover → 3. Design → 4. Build → 5. Validate → 6. Release → 7. Operate →
  8. Improve**, with a control gate at every step.
- The existing trading dashboard links to the route without changing its
  internal SPA navigation state.

The catalog is a maintainability boundary: repeated controls are generated from
shared typed builders, while domain rows remain numbered and integrity-checked.
Regulatory and production decisions still require jurisdiction-specific review
(MAS, RBI, SEC, FCA, IM8, PDPA/GDPR, PCI-DSS, and applicable local rules).

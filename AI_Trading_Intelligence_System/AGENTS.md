# AGENTS.md — Working Agreement for AI Coding Agents

This repository is an **AI Trading Intelligence System**. It also serves as the
implementation home of the **Enterprise & Banking AI Technology Implementation
Guide** (37 technologies). Every prompt, bug fix, or feature request must apply
the guide end-to-end: plan → code with meaningful comments → update docs →
verify.

## Repository layout (quick map)
- `main.py` — real application entry (FastAPI, port 8189, `/api/v1` prefix).
- `src/agents/` — multi-agent system (BaseAgent ReAct loop, AgentOrchestrator).
- `src/core/` — AIGateway, MemoryManager, GuardrailPipeline, and the new
  enterprise engine modules: `awareness.py`, `loops.py`, `react_engine.py`,
  `patterns.py`, `graph_engine.py` (facade), `graph/` (universal graph engine:
  models, runtime, engine, topologies, visualization, presets, factory),
  `config.py`.
- `src/mcp/` — MCP protocol + server + governed tool library (`mcp/tools/`).
- `src/rag/` — RAG pipeline, embeddings, retriever, reranker, generator.
- `src/llm/` — MultiProvider (Anthropic/OpenAI/Groq/Local) + prompt templates.
- `src/evaluation/`, `src/fine_tuning/`, `src/mlops/`, `src/observability/`,
  `src/cloud/` — evals, LoRA-style fine-tuning, MLOps, tracing/metrics, IaC.
- `src/api/` — 19 routers incl. `trading`, `analytics`, `dashboard`, `ws`,
  `features_plus` (13 real-time features), `graph_engineering` (universal graph
  engine control surface), and `platform` (enterprise engine control surface).
- `src/alternatives/` — reference variant implementations of core patterns.
- `prompts/` — 20+ prompt files across 10 categories + `enterprise-implementation-guide.md`.
- `frontend/` — Next.js dashboard with live charts, websocket feeds, 3D graphs.

## How to apply the Enterprise & Banking AI Implementation Guide
Read `prompts/enterprise-implementation-guide.md`. For any new prompt/feature:
1. Identify which of the 37 technologies it touches.
2. Follow that technology's "Enterprise implementation" checklist.
3. Implement with **meaningful, commented code** (see code conventions below).
4. Wire it through `main.py` if it needs HTTP endpoints.
5. Update the coverage matrix in the docs (README, SYSTEM_ARCHITECTURE,
   COMPLETE_SYSTEM_DOCUMENTATION).
6. Verify: `pytest`, `python -m compileall src`, import-smoke `main`.

## Code conventions (MANDATORY)
- **AUTO-DOCUMENTATION header** at the top of every module:
  ```python
  # AUTO-DOCUMENTATION: logical comments: <file path>
  # Purpose: Explain the module's responsibility without changing runtime behavior.
  # Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
  ```
- **Purpose:/Important:** comment block above every public class/function
  (preserve this boundary when changing callers, lifecycle order, or returned data).
- **No comments that repeat the code**; comments explain why/what/boundaries.
- Config values live in `src/core/config.py` (`Settings`); read via
  `from src.core.config import settings`. API keys come from env vars only.
- New routers: define `router = APIRouter(...)`, keep route handlers thin,
  prefer lazy imports (`from src.api import trading as _t`) inside handlers.
- Optional routers are mounted in `main.py` inside `try/except ImportError`
  so the app never fails startup.
- English everywhere (code, comments, messages).

## Verification commands
- `python -m pytest -q` — full suite (currently ~128 passing).
- `python -m compileall -q src` — syntax check all modules.
- `python -c "import main"` — import-smoke the whole app.
- Windows PowerShell environment; avoid `&&` (not supported), use `;`.

## Architecture notes
- The system implements LangChain/LangGraph/CrewAI-style concepts via custom
  orchestrators/engines (`src/agents/`, `src/core/`) rather than external
  frameworks — documented as such throughout.
- `src/main.py` is a legacy mock (port 9084); **real app is root `main.py`**.
- Trading singletons (`market_engine`, `portfolio`, `risk_mgr`, `news_engine`)
  live in `src/api/trading.py`.
- The governed MCP tool library (`ToolRegistry`) is the single execution
  surface for agents, REAct, and the MCP server.
- Human-in-the-loop: high-impact actions (order placement, approvals) stay
  behind explicit gates; MCP financial tools are read-only by design.

## Git
- Do not commit unless explicitly asked.
- Review `git status` / `git diff` before any commit; never commit secrets.

# Enterprise & Banking AI — 37-Technology Master Guide

The authoritative, end-to-end learning and implementation reference for the
37 technologies in the Enterprise & Banking AI Technology Implementation Guide.
Every technology is documented with:

1. **The complete lifecycle** — Frame -> Discover -> Design -> Build -> Validate ->
   Release -> Operate -> Improve, the same 8-phase lifecycle the `/domains`
   blueprint screen renders.
2. **How it really works** — the internals: architecture, data flow, core
   mechanism, failure modes. No black boxes.
3. **Working code at three scales** — a Simple project, a Medium project, and a
   Very Big (bank-grade) project, each with runnable code in `examples/`.
4. **Three mastery levels** — Basic, Medium, Advanced — so you can see what a
   technology looks like at each stage of maturity.

The deep-dive chapters live in `docs/tech/NN-slug.md` and their runnable
examples live in `examples/NN-slug/`.

---

## 1. The 37 technologies

The catalog order below is the same one used in
`frontend/src/data/functionalDomains.ts` (`TECHNOLOGY_NAMES`) and the
`prompts/enterprise-implementation-guide.md` checklist.

| # | Technology | Deep dive | Examples | Group |
|---|-----------|-----------|----------|-------|
| 1 | AI Artificial Intelligence | [01-artificial-intelligence.md](tech/01-artificial-intelligence.md) | `examples/01-artificial-intelligence/` | Model & data |
| 2 | ML Machine Learning | [02-machine-learning.md](tech/02-machine-learning.md) | `examples/02-machine-learning/` | Model & data |
| 3 | AI Agents | [03-ai-agents.md](tech/03-ai-agents.md) | `examples/03-ai-agents/` | Agentic core |
| 4 | Python | [04-python.md](tech/04-python.md) | `examples/04-python/` | Engineering & web |
| 5 | FastAPI | [05-fastapi.md](tech/05-fastapi.md) | `examples/05-fastapi/` | Engineering & web |
| 6 | ReactJS | [06-reactjs.md](tech/06-reactjs.md) | `examples/06-reactjs/` | Engineering & web |
| 7 | NextJS | [07-nextjs.md](tech/07-nextjs.md) | `examples/07-nextjs/` | Delivery & platform |
| 8 | Multi Agents | [08-multi-agents.md](tech/08-multi-agents.md) | `examples/08-multi-agents/` | Agentic core |
| 9 | RAG | [09-rag.md](tech/09-rag.md) | `examples/09-rag/` | Model & data |
| 10 | MCP Model Context Protocol | [10-mcp.md](tech/10-mcp.md) | `examples/10-mcp/` | Frameworks & protocols |
| 11 | LangChain | [11-langchain.md](tech/11-langchain.md) | `examples/11-langchain/` | Frameworks & protocols |
| 12 | LangGraph | [12-langgraph.md](tech/12-langgraph.md) | `examples/12-langgraph/` | Frameworks & protocols |
| 13 | VectorDB | [13-vectordb.md](tech/13-vectordb.md) | `examples/13-vectordb/` | Model & data |
| 14 | CrewAI | [14-crewai.md](tech/14-crewai.md) | `examples/14-crewai/` | Frameworks & protocols |
| 15 | Tool Function Calling | [15-tool-function-calling.md](tech/15-tool-function-calling.md) | `examples/15-tool-function-calling/` | Agentic core |
| 16 | Memory Management | [16-memory-management.md](tech/16-memory-management.md) | `examples/16-memory-management/` | Agentic core |
| 17 | Agent Gateway | [17-agent-gateway.md](tech/17-agent-gateway.md) | `examples/17-agent-gateway/` | Agentic core |
| 18 | Agent Loops | [18-agent-loops.md](tech/18-agent-loops.md) | `examples/18-agent-loops/` | Agentic core |
| 19 | AI Graphs | [19-ai-graphs.md](tech/19-ai-graphs.md) | `examples/19-ai-graphs/` | Graphs & engineering |
| 20 | Spring AI | [20-spring-ai.md](tech/20-spring-ai.md) | `examples/20-spring-ai/` | Graphs & engineering |
| 21 | Evaluations | [21-evaluations.md](tech/21-evaluations.md) | `examples/21-evaluations/` | Delivery & platform |
| 22 | Observability | [22-observability.md](tech/22-observability.md) | `examples/22-observability/` | Delivery & platform |
| 23 | Agent Awareness | [23-agent-awareness.md](tech/23-agent-awareness.md) | `examples/23-agent-awareness/` | Agentic core |
| 24 | GuardRails | [24-guardrails.md](tech/24-guardrails.md) | `examples/24-guardrails/` | Agentic core |
| 25 | REAct Patterns | [25-react-patterns.md](tech/25-react-patterns.md) | `examples/25-react-patterns/` | Agentic core |
| 26 | AI Design Patterns | [26-ai-design-patterns.md](tech/26-ai-design-patterns.md) | `examples/26-ai-design-patterns/` | Agentic core |
| 27 | AutoGen | [27-autogen.md](tech/27-autogen.md) | `examples/27-autogen/` | Frameworks & protocols |
| 28 | LORA QLORA | [28-lora-qlora.md](tech/28-lora-qlora.md) | `examples/28-lora-qlora/` | Model & data |
| 29 | MLOps | [29-mlops.md](tech/29-mlops.md) | `examples/29-mlops/` | Delivery & platform |
| 30 | Embeddings | [30-embeddings.md](tech/30-embeddings.md) | `examples/30-embeddings/` | Model & data |
| 31 | LlamaIndex | [31-llamaindex.md](tech/31-llamaindex.md) | `examples/31-llamaindex/` | Frameworks & protocols |
| 32 | LLMs | [32-llms.md](tech/32-llms.md) | `examples/32-llms/` | Model & data |
| 33 | Prompting | [33-prompting.md](tech/33-prompting.md) | `examples/33-prompting/` | Model & data |
| 34 | Fine Tuning | [34-fine-tuning.md](tech/34-fine-tuning.md) | `examples/34-fine-tuning/` | Model & data |
| 35 | Governance | [35-governance.md](tech/35-governance.md) | `examples/35-governance/` | Agentic core |
| 36 | Looping | [36-looping.md](tech/36-looping.md) | `examples/36-looping/` | Agentic core |
| 37 | Graphics Graph Engineering | [37-graphics-graph-engineering.md](tech/37-graphics-graph-engineering.md) | `examples/37-graphics-graph-engineering/` | Graphs & engineering |

## 2. The universal lifecycle

Every technology chapter follows the same 8-phase lifecycle. It is the contract
the `/domains` blueprint screen renders and the checklist
`prompts/enterprise-implementation-guide.md` verifies.

| Phase | Question it answers | Typical activities | Gate (control) |
|-------|--------------------|--------------------|----------------|
| 1. Frame | What problem and what outcome? | Success criteria, scope, stakeholders, risk appetite, regulatory mapping | Approved business case + risk register |
| 2. Discover | What data, models, tools exist? | Data source inventory, model selection, benchmark existing solutions, vendor/framework evaluation | Data & technology readiness review |
| 3. Design | What is the architecture? | Sequence diagrams, data contracts, security model, failover, cost model, compliance design | Architecture review board |
| 4. Build | Can we implement it? | Code the pipeline, wire the tools, write tests, keep humans-in-the-loop where required | Code review + CI green |
| 5. Validate | Does it actually work? | Offline evals, synthetic + golden datasets, bias/toxicity checks, shadow deployment | Evaluation sign-off |
| 6. Release | Is it safe to ship? | Canary rollout, feature flags, rollback plan, audit logging on, runbooks updated | Release approval + change ticket |
| 7. Operate | Does it keep working? | Monitoring, alerting, cost tracking, incident response, model drift detection | SLOs met, incidents resolved |
| 8. Improve | How do we make it better? | Feedback loops, eval suite expansion, retraining, cost optimization, replan | Versioned improvement backlog |

In regulated banking/AI contexts each gate maps to a named control: MAS Notice
703 / AAIS-GenAI, RBI, SEC, FCA, IM8, PDPA/GDPR, and PCI-DSS — the chapters flag
the compliance surface per technology.

## 3. The three mastery levels

Each chapter explains the technology at three maturity levels.

- **Level 1 — Basic.** A single-purpose implementation. One model, one path,
  correctness over everything. What you build when you first learn the tech.
- **Level 2 — Medium.** A realistic product slice. Multiple components, error
  handling, minimal observability, structured configuration. What a small team
  ships in a sprint or two.
- **Level 3 — Advanced (bank-grade).** Distributed, resilient, secure,
  governed, cost-controlled, auditable. What a regulated institution runs in
  production with an SLO, an incident process, and a model-risk framework.

## 4. The three project scales

- **Simple project** — one file or a few files, in-memory data, no external
  services. Run it and read the output. It isolates the core mechanism.
- **Medium project** — a small service: a few modules, a persistence layer, an
  HTTP API, structured errors, basic tests. It shows the technology in a
  realistic wiring.
- **Very Big project** — the enterprise blueprint: multi-node, queue/broker
  backed, failover + circuit breaking, caching, rate limiting, full
  observability, audit trails, compliance controls. It shows the technology at
  the scale a bank or fund operator needs.

Every `examples/NN-slug/` folder mirrors this: `simple.py` (or the appropriate
language file), `medium.py` (or a small multi-file service), and `advanced.py`
(or key slices of the big-system architecture).

## 5. How to read a chapter

Each `docs/tech/NN-slug.md` has the identical skeleton:

1. **What it is** — 3-5 lines, plain language.
2. **End-to-end lifecycle** — the 8 phases with activities and repo mapping.
3. **How it really works** — internals: architecture diagram, request/data flow,
   core mechanism, failure modes.
4. **Repo reference implementation** — the real files in this repository that
   implement the technology.
5. **Level 1 Basic / simple project** — full runnable code + what it teaches.
6. **Level 2 Medium / medium project** — architecture + code.
7. **Level 3 Advanced / very big bank-grade project** — enterprise architecture +
   key code slices + compliance + cost + SLO.
8. **Simple vs Medium vs Very Big** — comparison table.
9. **Verification** — how to prove the examples work.

## 6. Cross-technology dependency map

```
                        Level: foundation -> agents -> orchestration -> platform
                 +---------------------------------------------------------------+
   Model & data  | LLMs 32 -> Prompting 33 -> Embeddings 30 -> VectorDB 13       |
                 |  -> RAG 09 -> Fine Tuning 34 -> LORA/QLORA 28                 |
                 |  -> ML 02 -> AI 01                                            |
                 +---------------------------------------------------------------+
   Agentic core  | AI Agents 03 -> Tool Calling 15 -> REAct 25 -> Memory 16       |
                 |  -> Loops 18/36 -> Multi Agents 08 -> Awareness 23            |
                 |  -> Gateway 17 -> GuardRails 24 -> Design Patterns 26         |
                 |  -> Governance 35                                              |
                 +---------------------------------------------------------------+
   Frameworks    | MCP 10 -> LangChain 11 -> LangGraph 12 -> LlamaIndex 31       |
                 |  -> CrewAI 14 -> AutoGen 27 -> Spring AI 20                   |
                 +---------------------------------------------------------------+
   Graphs        | AI Graphs 19 -> Graphics Graph Engineering 37                 |
   +-------------------------------------------------------------------------+
   Engineering   | Python 04 -> FastAPI 05 -> ReactJS 06 -> NextJS 07         |
   Platform      | Observability 22 -> Evaluations 21 -> MLOps 29             |
   +-------------------------------------------------------------------------+
```

Read order suggestion: start at 32-33-30-13, then 03-15-25, then 09, then 10-11-12,
then 24-23-17, then 21-22-29, and finally the engineering/web and graph chapters.
Every chapter is self-contained, so you can jump to whatever you are working on.

## 7. Repository conventions the chapters obey

- `# AUTO-DOCUMENTATION` header at the top of every Python module.
- `Purpose:` / `Important:` comment blocks above public classes and functions.
- Comments explain why/what/boundaries, never repeat the code.
- English only, no emojis.
- Config values read from environment variables, never hard-coded secrets.
- High-impact actions (orders, approvals) stay behind human-in-the-loop gates;
  MCP financial tools are read-only by design.

## 8. Verification

- Examples that are pure Python can be syntax-checked with
  `python -m compileall -q examples`.
- The repository suite is `python -m pytest -q`; the full app import-smokes with
  `python -c "import main"`.
- Each chapter's Verification section lists the exact commands for its examples.

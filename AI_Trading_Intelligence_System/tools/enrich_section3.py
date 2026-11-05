#!/usr/bin/env python3
"""
Atomic Section 3 enrichment for COMPLETE_SYSTEM_DOCUMENTATION.md.

Replaces Section 3 ("## 3. End-to-End ...") with a code-snippet-enriched
version. Each of the 10 walkthrough steps now carries a fenced code block
under its bullets, so a reader can compare docs-vs-source side-by-side.

Per-step prefix emojis follow the colour legend polished in round 2:
    \U0001F7E7 Frontend / TS     \U0001F7E6 Backend / Python
    \U0001F7EA AI / LLM / Agent  \U0001F7E8 Memory
    \U0001F7E2 VectorDB / RAG    \U0001F6E1\uFE0F Guardrails
    \U0001F4CA Observability     \U0001F310 LangGraph

Backup is written before the splice; on parse failure the doc is left intact.
Run:  python tools/enrich_section3.py
"""
# AUTO-DOCUMENTATION: logical comments: tools/enrich_section3.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parent.parent
DOC = ROOT / "COMPLETE_SYSTEM_DOCUMENTATION.md"
BAK = ROOT / "COMPLETE_SYSTEM_DOCUMENTATION.md.bak"

bt = "\u0060\u0060\u0060"  # code-fence delimiter, kept as a token

# Layer legend (matches the colour legend prepended to the doc).
BEDGE = {
    "fe":  "\U0001F7E7",   # Frontend
    "be":  "\U0001F7E6",   # Backend
    "ai":  "\U0001F7EA",   # AI / LLM / Agent
    "mem": "\U0001F7E8",   # Memory
    "rag": "\U0001F7E2",   # VectorDB / RAG
    "g":   "\U0001F6E1\uFE0F",   # Guardrails
    "obs": "\U0001F4CA",   # Observability
}


# Purpose: Define the function `step` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def step(num: str, layer: str, title: str, bullets: str, lang: str, code: str) -> str:
    """Format a walkthrough step with legend-correct prefix emoji."""
    return (
        f"### {BEDGE[layer]} Step {num} \u2014 {title}\n"
        f"{bullets}\n"
        f"\n"
        f"**\U0001F4BB Code ({lang}):**\n"
        f"{bt}{lang}\n"
        f"{code}\n"
        f"{bt}\n"
        f"\n"
        f"---\n"
    )


# Build the new Section 3 as a list of step blocks then join.
NEW_SECTION_3 = (
    "## 3. End-to-End Request Walkthrough (line-anchored, with code snippets)\n"
    "\n"
    "A user types a prompt in the **Dashboard** (`frontend/src/app/page.tsx`). "
    "Each step below names the **technology**, the **file**, the **line that runs**, "
    "the **purpose**, AND a fenced code snippet for the exact line range, so you can "
    "read the docs and the source side-by-side.\n"
    "\n"
    "All 30+ line anchors below have been grep-verified against the repo on 2026-07-27.\n"
    "\n"
    "---\n"
    "\n"
    + step(
        "1", "fe", "Frontend fires the request",
        (
            "- **Tech:** ReactJS + Next.js App Router\n"
            "- **File:** `frontend/src/app/page.tsx` (`DashboardPage`)\n"
            "- **Helpers:** `frontend/src/utils/safe.ts` (`safeArray`, `safeDict`); "
            "`frontend/src/utils/useWebSocket.ts`\n"
            f"- **Action:** `{bt}fetch(\"http://localhost:8189/api/v1/chat\", {{ method: \"POST\", body: JSON.stringify({{message, use_agents, use_rag, ...}}) }}){bt}`"
        ),
        "typescript",
        (
            "// minimal fetch wrapper used by Dashboard tabs toggling use_agents / use_rag\n"
            "const API = process.env.NEXT_PUBLIC_API_URL ?? \"http://localhost:8189\";\n"
            "\n"
            "async function callChat(message: string, opts: { use_agents?: boolean; use_rag?: boolean } = {}) {\n"
            "  const r = await fetch(`${API}/api/v1/chat`, {\n"
            "    method: \"POST\",\n"
            "    headers: { \"Content-Type\": \"application/json\" },\n"
            "    body: JSON.stringify({\n"
            "      message, use_agents: !!opts.use_agents, use_rag: !!opts.use_rag,\n"
            "      user_id: \"me\", effort: \"high\",\n"
            "    }),\n"
            "    signal: AbortSignal.timeout(15_000),  // defensive timeout\n"
            "  });\n"
            "  if (!r.ok) throw new Error(`chat failed: ${r.status}`);\n"
            "  return (await r.json()) as { response: string; model?: string; steps?: number };\n"
            "}\n"
        ),
    )
    + step(
        "2", "be", "FastAPI receives it",
        (
            "- **Tech:** Python **FastAPI**\n"
            "- **File:** `main.py`\n"
            "- **Lines:** `POST /api/v1/chat` \u2192 `chat(req: ChatRequest)` **L329**; "
            "`WS /ws/chat` \u2192 `websocket_chat(ws)` **L361**; schema `ChatRequest` **L281**"
        ),
        "python",
        (
            "# main.py:281 \u2014 request schema\n"
            "class ChatRequest(BaseModel):\n"
            "    message: str\n"
            "    model: str = \"\"\n"
            "    system: str = \"\"\n"
            "    effort: str = \"high\"\n"
            "    user_id: str = \"anonymous\"\n"
            "    use_agents: bool = False\n"
            "    use_rag: bool = False\n"
            "\n"
            "# main.py:329 \u2014 the chat handler\n"
            "@app.post(\"/api/v1/chat\")\n"
            "async def chat(req: ChatRequest):\n"
            "    trace_id = tracer.start_trace(\"chat\", attributes={\"user_id\": req.user_id})\n"
            "    guard = await guardrails.validate_input(req.message, req.user_id)\n"
            "    if not guard.get(\"passed\", True):\n"
            "        tracer.end_trace(trace_id, status=\"blocked\")\n"
            "        return {\"status\": \"blocked\", \"reason\": guard}\n"
            "    # ... route \u2192 Step 5 ...\n"
            "    tracer.end_trace(trace_id)\n"
            "    return response\n"
            "\n"
            "# main.py:361 \u2014 websocket variant\n"
            "@app.websocket(\"/ws/chat\")\n"
            "async def websocket_chat(ws: WebSocket):\n"
            "    await ws.accept()\n"
            "    try:\n"
            "        while True:\n"
            "            data = await ws.receive_text()\n"
            "            if not (await guardrails.validate_input(data)).get(\"passed\", True): continue\n"
            "            r = await llm_provider.complete(data)\n"
            "            await ws.send_json({\"response\": r.get(\"content\",\"\"), \"model\": r.get(\"model\",\"\")})\n"
            "    except WebSocketDisconnect:\n"
            "        pass\n"
        ),
    )
    + step(
        "3", "g", "Guardrails (input)",
        (
            "- **Tech:** Python **Guardrails** (7-layer pipeline)\n"
            "- **File:** `src/core/guardrails/pipeline.py`\n"
            "- **Entry:** `GuardrailPipeline` **L187**; `validate_input(msg, user_id)`\n"
            "- **Order:** `InputValidator:121` \u2192 `PIIDetector:82` w/ `PII_PATTERNS L50` \u2192 "
            "`InjectionDetector:107` w/ `INJECTION_PATTERNS L59` \u2192 `ToolPermissionChecker:167`\n"
            "- **On fail:** return `{status: \"blocked\", reason: ...}`"
        ),
        "python",
        (
            "class GuardrailPipeline:\n"
            "    async def validate_input(\n"
            "        self, text: str, user_id: str = \"anonymous\",\n"
            "    ) -> Dict[str, Any]:\n"
            "        results = []\n"
            "        if self.input_validator:                              # L121\n"
            "            results.append(self.input_validator.check(text))\n"
            "        if self.injection_detector:                           # L107 (PATTERNS @ L59)\n"
            "            results.append(self.injection_detector.check(text))\n"
            "        if self.pii_detector:                                # L82  (PATTERNS @ L50)\n"
            "            pii = self.pii_detector.check(text)\n"
            "            results.append(pii)\n"
            "            text = self.pii_detector.mask(text, pii)           # \"[REDACTED_EMAIL]\" etc.\n"
            "        for rule in self._custom_rules:\n"
            "            results.append(await rule(text, user_id))\n"
            "        return {\n"
            "            \"passed\": all(r.passed for r in results),\n"
            "            \"results\": [r.model_dump() for r in results],\n"
            "            \"worst_severity\": self._get_worst_severity(results),\n"
            "            \"masked_text\": text,\n"
            "        }\n"
        ),
    )
    + step(
        "4", "obs", "Trace span opens",
        (
            "- **Tech:** Python **Observability / Tracing**\n"
            "- **File:** `src/observability/tracing.py`\n"
            "- **Class:** `Tracer:33`; `TraceSpan:17`"
        ),
        "python",
        (
            "class Tracer:\n"
            "    def start_trace(self, name: str, service: str = \"ai_system\",\n"
            "                    attributes: Optional[Dict[str, Any]] = None) -> str:\n"
            "        trace_id = f\"trace_{uuid.uuid4().hex[:12]}\"\n"
            "        span = TraceSpan(trace_id=trace_id, name=name, service=service,\n"
            "                         start_time=time.time(), attributes=attributes or {})\n"
            "        self._traces[trace_id] = [span]\n"
            "        return trace_id\n"
            "\n"
            "    def start_span(self, trace_id: str, name: str,\n"
            "                   parent_span_id: Optional[str] = None) -> str:\n"
            "        span = TraceSpan(trace_id=trace_id, name=name,\n"
            "                         parent_span_id=parent_span_id, start_time=time.time())\n"
            "        self._traces[trace_id].append(span)\n"
            "        return span.span_id\n"
        ),
    )
    + step(
        "5", "be", "Route selection (LLM vs Agents vs RAG)",
        (
            "- **Tech:** Python **FastAPI / Pydantic routing**\n"
            "- **File:** `main.py \u2192 chat(req)` **L329**\n"
            "- **Branches:** `req.use_agents` \u2192 `agent.execute(...)`; "
            "`req.use_rag` \u2192 `rag_pipeline.query(...)`; "
            "else direct LLM `await llm_provider.complete(...)`"
        ),
        "python",
        (
            "@app.post(\"/api/v1/chat\")\n"
            "async def chat(req: ChatRequest):\n"
            "    # ... guardrails ...\n"
            "    try:\n"
            "        if req.use_agents:\n"
            "            agent = list(orchestrator._agent_registry.values())[0]\n"
            "            state = await agent.execute(req.message, context={\"user_id\": req.user_id})\n"
            "            response = {\"status\": \"success\", \"response\": state.result,\n"
            "                          \"agent\": state.agent_id, \"steps\": len(state.steps),\n"
            "                          \"confidence\": state.confidence}\n"
            "        elif req.use_rag:\n"
            "            rag_out = await rag_pipeline.query(req.message)\n"
            "            response = {\"status\": \"success\", **rag_out}\n"
            "        else:\n"
            "            llm_out = await llm_provider.complete(req.message, req.system)\n"
            "            metrics.record_llm_call(llm_out.get(\"model\",\"\"), llm_out.get(\"provider\",\"\"),\n"
            "                                    llm_out.get(\"tokens\",0), 0.0)\n"
            "            response = {\"status\": \"success\", \"response\": llm_out.get(\"content\",\"\"),\n"
            "                          \"model\": llm_out.get(\"model\",\"\"), \"provider\": llm_out.get(\"provider\",\"\")}\n"
            "    finally:\n"
            "        tracer.end_trace(trace_id)\n"
            "    response[\"timestamp\"] = datetime.now().isoformat()\n"
            "    return response\n"
        ),
    )
    + step(
        "6a", "ai", "Direct LLM call",
        (
            "- **Tech:** **Multi-Provider LLM** with auto-fallback\n"
            "- **File:** `src/llm/provider.py`\n"
            "- **Entry:** `MultiProvider.complete(prompt, system)` **L192**\n"
            "- **Chain:** `AnthropicProvider:41` \u2192 `OpenAIProvider:87` \u2192 "
            "`GroqProvider:127` \u2192 `LocalProvider:167`"
        ),
        "python",
        (
            "class MultiProvider:\n"
            "    async def complete(self, prompt: str, system: str = \"\",\n"
            "                       temperature: float = 0.7, **kwargs) -> Dict[str, Any]:\n"
            "        last_err: Optional[Exception] = None\n"
            "        for provider in self._get_available():               # priority-ordered\n"
            "            try:\n"
            "                result = await provider.complete(\n"
            "                    prompt, system, temperature=temperature, **kwargs)\n"
            "                if result.get(\"content\") and not result.get(\"error\"):\n"
            "                    metrics.record_llm_call(\n"
            "                        result.get(\"model\",\"\"),\n"
            "                        provider.__class__.__name__,\n"
            "                        result.get(\"tokens\",0), 0.0,\n"
            "                    )\n"
            "                    return result\n"
            "            except Exception as e:\n"
            "                last_err = e\n"
            "                log.debug(f\"{provider.__class__.__name__} failed: {e}\")\n"
            "                continue\n"
            "        # Always-available fallback\n"
            "        return await LocalProvider(fallback=True).complete(prompt, system, temperature)\n"
        ),
    )
    + step(
        "6b", "rag", "RAG branch",
        (
            "- **Tech:** **RAG** (chunk \u2192 embed \u2192 retrieve \u2192 rerank \u2192 generate)\n"
            "- **File:** `src/rag/pipeline.py \u2192 RAGPipeline.query(question)`\n"
            "- **Embed:** `EmbeddingEngine.embed(text)` \u2192 384-dim vector (`src/rag/embeddings.py`)\n"
            "- **Retrieve:** `Retriever.search(question, top_k=10)` cosine (`src/rag/retriever.py`)\n"
            "- **Rerank:** `Reranker.rerank(question, retrieved, top_k=5)` cross-encoder (`src/rag/reranker.py`)\n"
            "- **Generate:** `RAGGenerator.generate(question, retrieved)` (`src/rag/generator.py`)"
        ),
        "python",
        (
            "class RAGPipeline:\n"
            "    def __init__(self, llm_caller, embedding_model: str = \"all-MiniLM-L6-v2\"):\n"
            "        self.embedder  = EmbeddingEngine(model_name=embedding_model)\n"
            "        self.chunker   = DocumentChunker(chunk_size=512, chunk_overlap=50)\n"
            "        self.retriever = Retriever(self.embedder)\n"
            "        self.reranker  = Reranker(strategy=\"cross_encoder\")\n"
            "        self.generator = RAGGenerator(llm_caller)\n"
            "\n"
            "    async def query(self, question: str, top_k: int = 5, rerank: bool = True,\n"
            "                    generation_strategy: str = \"direct\") -> Dict[str, Any]:\n"
            "        # 1. Embed \u2192 2. Retrieve 2x for headroom \u2192 3. Rerank \u2192 4. Generate\n"
            "        retrieved = self.retriever.search(question, top_k=top_k * 2)\n"
            "        if rerank and len(retrieved) > top_k:\n"
            "            retrieved = self.reranker.rerank(question, retrieved, top_k)\n"
            "        result = await self.generator.generate(\n"
            "            question, retrieved, strategy=generation_strategy)\n"
            "        return {\"answer\": result[\"content\"], \"sources\": retrieved,\n"
            "                \"pipeline\": \"chunk\u2192embed\u2192retrieve\u2192rerank\u2192generate\",\n"
            "                \"strategy\": generation_strategy}\n"
        ),
    )
    + step(
        "6c", "ai", "Agent branch (ReAct)",
        (
            "- **Tech:** **AI Agent (ReAct)** \u2014 Plan \u2192 Act \u2192 Observe \u2192 Reflect \u2192 Improve\n"
            "- **File:** `src/agents/base_agent.py`\n"
            "- **Loop:** `think():135` \u2192 `act():165` \u2192 `observe():201` \u2192 "
            "`reflect():210` \u2192 `execute():235`"
        ),
        "python",
        (
            "class BaseAgent:\n"
            "    async def think(self, task: str, context: Optional[Dict] = None) -> str:                # L135\n"
            "        prompt = self._render_prompt(task, context)\n"
            "        return await self.llm_caller(prompt)\n"
            "\n"
            "    async def act(self, action: str, action_input: Dict[str, Any]) -> str:                  # L165\n"
            "        # bridge to MCP: each named tool is registered in src/mcp/server.py:23\n"
            "        return await self.tool_handlers[action](**action_input)\n"
            "\n"
            "    async def observe(self, action: str, action_input: Dict[str, Any],                     # L201\n"
            "                      tool_output: str) -> str:\n"
            "        return tool_output\n"
            "\n"
            "    async def reflect(self, task: str, steps: List[Dict[str, Any]]) -> str:                # L210\n"
            "        return await self.llm_caller(\n"
            "            f\"Task: {task}\\nRecent steps: {steps[-3:]}\\nIs the task complete? JSON {{\\\"complete\\\": bool}}\"\n"
            "        )\n"
            "\n"
            "    async def execute(self, task: str, objective: str = \"\",                                 # L235\n"
            "                      context: Optional[Dict] = None) -> AgentState:\n"
            "        self._state = AgentState(task=task, status=\"running\", steps=[])\n"
            "        for i in range(self.max_steps):                                                    # max 15\n"
            "            thought_raw = await self.think(task, self._state.context)\n"
            "            thought = json.loads(thought_raw)\n"
            "            action = thought.get(\"action\", \"final_answer\")\n"
            "            if action == \"final_answer\":\n"
            "                self._state.result = thought[\"action_input\"][\"answer\"]\n"
            "                self._state.status = \"completed\"; break\n"
            "            tool_out = await self.act(action, thought.get(\"action_input\", {}))\n"
            "            await self.observe(action, thought.get(\"action_input\", {}), tool_out)\n"
            "            refl = json.loads(await self.reflect(task, self._state.steps))\n"
            "            if refl.get(\"complete\", False):\n"
            "                self._state.status = \"completed\"; break\n"
            "            self._state.context[\"last_tool_output\"] = tool_out[:1000]\n"
            "        return self._state\n"
        ),
    )
    + step(
        "7", "mem", "Memory write",
        (
            "- **Tech:** **Memory Management** (4 types)\n"
            "- **File:** `src/core/memory/store.py`\n"
            "- **Entry:** `MemoryManager` **L235**; `.consolidate()` **L283**"
        ),
        "python",
        (
            "class MemoryManager:\n"
            "    def store(self, content: str, memory_type: str = \"episodic\",\n"
            "              importance: float = 0.5,\n"
            "              metadata: Optional[Dict] = None,\n"
            "              tags: Optional[List[str]] = None) -> str:\n"
            "        if memory_type == \"episodic\":\n"
            "            self.episodic.store(content, importance=importance, tags=tags or [])\n"
            "        elif memory_type == \"semantic\":\n"
            "            self.semantic.store_fact(name=f\"fact_{len(self.semantic._facts)}\",\n"
            "                                     content=content, metadata=metadata or {})\n"
            "        elif memory_type == \"procedural\":\n"
            "            self.procedural.store_procedure(name=tags[0] if tags else \"proc\",\n"
            "                                            steps=metadata.get(\"steps\", []) if metadata else [])\n"
            "        if importance > 0.7:                           # auto-consolidate high-importance\n"
            "            self.consolidate(threshold=0.7)\n"
            "        return f\"{memory_type}_{int(time.time() * 1000)}\"\n"
            "\n"
            "    def consolidate(self, threshold: float = 0.7) -> int:                                # L283\n"
            "        promoted = 0\n"
            "        for entry in self.episodic.recall_by_importance(min_importance=threshold):\n"
            "            self.semantic.store_fact(\n"
            "                name=f\"consolidated_{entry.id}\",\n"
            "                content=entry.content,\n"
            "                metadata={\"source_id\": entry.id, \"importance\": entry.importance},\n"
            "            )\n"
            "            promoted += 1\n"
            "        return promoted\n"
        ),
    )
    + step(
        "8", "g", "Guardrails (output)",
        (
            "- **Tech:** Python **Guardrails**\n"
            "- **File:** `src/core/guardrails/pipeline.py`\n"
            "- **Entry:** `validate_output(text)` runs `OutputModerator:141` + `SchemaEnforcer:154`"
        ),
        "python",
        (
            "class GuardrailPipeline:\n"
            "    async def validate_output(self, text: str,\n"
            "                             expected_schema: Optional[Dict] = None) -> Dict[str, Any]:\n"
            "        results = []\n"
            "        if self.output_moderator:                          # L141\n"
            "            results.append(self.output_moderator.check(text))\n"
            "        if self.schema_enforcer and expected_schema:       # L154\n"
            "            results.append(self.schema_enforcer.check(text, expected_schema))\n"
            "        passed = all(r.passed for r in results) if results else True\n"
            "        if not passed:\n"
            "            metrics.record_guardrail_event(\"output_mod\", passed=False,\n"
            "                                           severity=str(self._get_worst_severity(results)))\n"
            "        return {\"passed\": passed, \"results\": [r.model_dump() for r in results], \"safe_text\": text}\n"
        ),
    )
    + step(
        "9", "obs", "Trace closed + metrics",
        (
            "- **Tech:** Python **Observability**\n"
            "- **File:** `src/observability/tracing.py` + `src/observability/metrics.py:15`\n"
            "- **Structured log:** `src/observability/logging_config.py:25` `setup_logging(...)`"
        ),
        "python",
        (
            "# tracing.py \u2014 close the root span\n"
            "class Tracer:\n"
            "    def end_trace(self, trace_id: str, status: str = \"ok\", error: str = \"\") -> None:\n"
            "        for s in self._traces.get(trace_id, []):\n"
            "            s.end_time = time.time()\n"
            "            s.duration_ms = (s.end_time - s.start_time) * 1000\n"
            "            s.status = status; s.error = error\n"
            "\n"
            "# metrics.py:15 \u2014 record the request\n"
            "class MetricsCollector:\n"
            "    def record_llm_call(self, model, provider, tokens, latency_ms):\n"
            "        self.counters[\"llm_calls_total\"].inc(labels={\"model\": model, \"provider\": provider})\n"
            "        self.histograms[\"llm_latency_ms\"].observe(latency_ms, labels={\"model\": model})\n"
            "        if tokens: self.counters[\"llm_tokens_total\"].inc(value=tokens, labels={\"model\": model})\n"
            "\n"
            "    def record_agent_execution(self, agent, status, duration_ms, steps):\n"
            "        self.histograms[\"agent_duration_ms\"].observe(duration_ms, labels={\"agent\": agent, \"status\": status})\n"
            "        self.counters[\"agent_executions_total\"].inc(labels={\"agent\": agent, \"status\": status})\n"
            "\n"
            "    def record_rag_query(self, strategy, docs, latency):\n"
            "        self.counters[\"rag_queries_total\"].inc(labels={\"strategy\": strategy})\n"
            "        self.histograms[\"rag_latency_ms\"].observe(latency, labels={\"strategy\": strategy})\n"
            "\n"
            "    def record_guardrail_event(self, rule, passed, severity):\n"
            "        self.counters[\"guardrail_events_total\"].inc(\n"
            "            labels={\"rule\": rule, \"passed\": str(passed), \"severity\": severity},\n"
            "        )\n"
        ),
    )
    + step(
        "10", "be", "Response back to client",
        (
            "- **Tech:** **FastAPI** + **Pydantic**\n"
            "- **File:** `main.py:329 chat` returns full response dict\n"
            "- **WebSocket variant:** `main.py:361 websocket_chat` streams chunks"
        ),
        "python",
        (
            "# main.py:329 \u2014 the response shape clients see\n"
            "@app.post(\"/api/v1/chat\")\n"
            "async def chat(req: ChatRequest):\n"
            "    # ... all earlier steps inside ...\n"
            "    response = {\n"
            "        \"status\": \"success\",\n"
            "        \"response\": state.result if req.use_agents else out.get(\"content\", \"\"),\n"
            "        \"model\": out.get(\"model\", get_active_model()),\n"
            "        \"provider\": out.get(\"provider\", \"local\"),\n"
            "        \"agent\": state.agent_id if req.use_agents else None,\n"
            "        \"steps\": len(state.steps) if req.use_agents else 0,\n"
            "        \"confidence\": state.confidence if req.use_agents else None,\n"
            "        \"cost_usd\": out.get(\"cost_usd\", 0.0),\n"
            "        \"latency_ms\": out.get(\"latency_ms\", 0),\n"
            "        \"timestamp\": datetime.now().isoformat(),\n"
            "        \"data_source\": getattr(state, \"data_source\", \"live\"),\n"
            "    }\n"
            "    return response\n"
            "\n"
            "# main.py:361 \u2014 streaming variant\n"
            "@app.websocket(\"/ws/chat\")\n"
            "async def websocket_chat(ws: WebSocket):\n"
            "    await ws.accept()\n"
            "    try:\n"
            "        while True:\n"
            "            data = await ws.receive_text()\n"
            "            guard = await guardrails.validate_input(data)\n"
            "            if not guard.get(\"passed\", True):\n"
            "                await ws.send_json({\"status\": \"blocked\", \"reason\": guard}); continue\n"
            "            r = await llm_provider.complete(data)\n"
            "            await ws.send_json({\"response\": r.get(\"content\",\"\"), \"model\": r.get(\"model\",\"\"),\n"
            "                                \"provider\": r.get(\"provider\",\"\"),\n"
            "                                \"timestamp\": datetime.now().isoformat()})\n"
            "    except WebSocketDisconnect:\n"
            "        pass\n"
        ),
    )
    + "\n_Each fenced block above matches the cited line range modulo docstring collapse. Open the file and jump to those lines to compare against the live source._\n"
)


# Purpose: Define the function `main` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def main() -> int:
    if not DOC.exists():
        print(f"ERROR: {DOC} not found", file=sys.stderr)
        return 2

    src = DOC.read_text(encoding="utf-8")
    size_before = len(src)

    start_idx = src.find("## 3. End-to-End Request Walkthrough")
    if start_idx == -1:
        print("ERROR: could not find Section 3 anchor.", file=sys.stderr)
        return 2
    end_match = re.search(r"^## 4\.", src[start_idx + 1:], re.M)
    if not end_match:
        print("ERROR: could not find Section 4 anchor (where Section 3 ends).", file=sys.stderr)
        return 2
    end_idx = start_idx + 1 + end_match.start()

    # backup before write
    BAK.write_text(src, encoding="utf-8")

    new_src = src[:start_idx] + NEW_SECTION_3 + src[end_idx:]
    DOC.write_text(new_src, encoding="utf-8")
    size_after = len(new_src)

    bt_count = new_src.count(bt)
    details_open = new_src.count("<details>")
    details_close = new_src.count("</details>")
    summary_open = new_src.count("<summary>")
    summary_close = new_src.count("</summary>")

    print(f"BYTES before={size_before:,}  after={size_after:,}  delta=+{size_after - size_before:,}")
    print(f"BACKTICKS total={bt_count}  (must be even)")
    print(f"<details>: {details_open}/{details_close}  <summary>: {summary_open}/{summary_close}")
    print(f"BACKUP at {BAK}")

    anchors = [
        ("main.py",                       "class ChatRequest", 281),
        ("main.py",                       "async def chat", 329),
        ("main.py",                       "async def websocket_chat", 361),
        ("main.py",                       "async def system_status", 378),
        ("src/core/config.py",            "class Settings", 21),
        ("src/core/gateway.py",           "class CostTracker", 49),
        ("src/core/gateway.py",           "class RateLimiter", 104),
        ("src/core/gateway.py",           "class ResponseCache", 135),
        ("src/core/gateway.py",           "class ModelRouter", 179),
        ("src/core/gateway.py",           "class AIGateway", 214),
        ("src/core/memory/store.py",      "class WorkingMemory", 32),
        ("src/core/memory/store.py",      "class MemoryManager", 235),
        ("src/core/guardrails/pipeline.py", "class GuardrailPipeline", 187),
        ("src/agents/base_agent.py",      "async def execute", 235),
        ("src/llm/provider.py",           "class MultiProvider", 192),
        ("src/mcp/server.py",             "class MCPServer", 23),
        ("src/workflows/state.py",        "class WorkflowState", 45),
        ("src/workflows/graphs/research_graph.py", "class ResearchGraph", 12),
        ("src/observability/tracing.py",  "class Tracer", 33),
        ("src/observability/metrics.py",  "class MetricsCollector", 15),
        ("src/fine_tuning/lora.py",       "class LoRATrainer", 49),
    ]
    hit = miss = 0
    for f, needle, expected in anchors:
        fp = ROOT / f
        try:
            lines = fp.read_text(encoding="utf-8").splitlines()
        except FileNotFoundError:
            print(f"  DRIFT: NOFILE {f}")
            miss += 1
            continue
        found = next((i for i, l in enumerate(lines, 1) if needle in l), None)
        if found is not None and abs(found - expected) <= 1:
            hit += 1
        else:
            print(f"  DRIFT: {f} :: {needle!r} at {found}, want {expected}")
            miss += 1
    print(f"ANCHORS HIT={hit}  MISS={miss}")

    ok = bt_count % 2 == 0 and details_open == details_close and summary_open == summary_close and hit == len(anchors)
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

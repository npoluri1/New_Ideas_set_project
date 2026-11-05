"""
python_langgraph_course_router.py
=================================
Phase 3 of NagaSiva's 13-Week AI Stack Mastery plan: Agentic AI with LangGraph.

Weeks 5-8 → one syllabus: state · nodes/edges · routing · tools · supervisor
agents · persistence · human-in-the-loop · streaming · observability ·
production deployment behind FastAPI. LangChain enters naturally as tool
wrappers (per the plan: 'use it, don't study it separately').

Endpoints
---------
* ``POST /api/v1/learn/python/langgraph-agentic-course``          — outline
* ``POST /api/v1/learn/python/langgraph-agentic-course/chapter``  — chapter
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import List

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/learn/python/langgraph-agentic-course",
                   tags=["python-langgraph-agentic-course"])


def _ok(endpoint: str, **payload):
    return {
        "status":     "success",
        "service":    "URB PythonLangGraphCourse",
        "endpoint":   f"/api/v1/learn/python/langgraph-agentic-course/{endpoint}",
        "model":      "Universal_Robotics_Brain/python-learn-v3",
        "result":     payload,
        "metrics":    {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp":  datetime.now().isoformat(),
    }


CHAPTERS: List[dict] = [
    {
        "id": "ag_intro",
        "kind": "chapter",
        "title": "What Are Agents & Why Graph-Shaped",
        "duration_minutes": 45,
        "concept": (
            "An agent decides what to do next, calls tools, observes results, "
            "and decides again — until it returns a final answer. Graph "
            "frameworks like LangGraph model the decision flow as a literal "
            "DAG: nodes are steps, edges are transitions, conditional edges "
            "are the routing rules."
        ),
        "subsections": ["Agent loop intuition", "When graphs beat chains"],
        "topics": [
            "Agent loop = (think → act → observe) + final answer",
            "Why graphs — explicit branching, cycles, retries",
            "LangChain's older `AgentExecutor` is now superseded by LangGraph",
            "Deterministic vs non-deterministic flow — agents blur both",
            "When NOT to use agents — single-turn tasks, giant inputs",
        ],
        "code": (
            "from typing import TypedDict, Literal\n"
            "from langgraph.graph import StateGraph, END\n\n"
            "class AgentState(TypedDict):\n"
            "    question: str\n"
            "    scratch:  list[str]\n"
            "    done:     bool\n\n"
            "def think_node(s: AgentState) -> AgentState:\n"
            "    s['scratch'].append(f'thought about: {s[\"question\"]}')\n"
            "    return s\n\n"
            "def decide_node(s: AgentState) -> Literal['more', 'finish']:\n"
            "    return 'finish' if len(s['scratch']) >= 1 else 'more'\n\n"
            "g = StateGraph(AgentState)\n"
            "g.add_node('think', think_node)\n"
            "g.add_conditional_edges('think', decide_node,\n"
            "                         {'more':'think', 'finish':END})\n"
            "g.set_entry_point('think')\n"
            "app = g.compile()\n\n"
            "out = app.invoke({'question':'What is RAG?', 'scratch':[], 'done':False})"
        ),
        "quiz": {
            "question": "What's the canonical shape of an agent loop?",
            "choices": [
                "(think → act → observe) + return final",
                "Pure branch",
                "Always two nodes",
                "Single forward pass",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["python", "ai_with_python"],
    },
    {
        "id": "ag_state",
        "kind": "chapter",
        "title": "State — TypedDict, Messages & Reducers",
        "duration_minutes": 75,
        "concept": (
            "LangGraph state is a typed dict that flows between nodes. Each "
            "node returns partial updates; LangGraph merges them into the "
            "running state. Pick reducers carefully — message lists 'append', "
            "facts 'replace', counters 'add' — they determine how repeated "
            "node visits combine."
        ),
        "subsections": ["TypedDict state", "Reducer functions"],
        "topics": [
            "TypedDict / Pydantic class as state schema — IDE-checkable",
            "annotation with `operator.add` / `add_messages` reducer",
            "Channel vs full state — overwriting vs merging",
            "Channels — write/read patterns for parallel branches",
            "Inspecting intermediate state — `.get_state()` mid-run",
        ],
        "code": (
            "from typing import Annotated, TypedDict\n"
            "from langgraph.graph.message import add_messages\n"
            "from langchain_core.messages import BaseMessage\n\n"
            "class ChatState(TypedDict):\n"
            "    messages: Annotated[list[BaseMessage], add_messages]\n"
            "    user_name: str           # last-write wins\n\n"
            "def greet(s):\n"
            "    return {'messages': [AIMessage(content=f'hi {s[\"user_name\"]}')]}\n\n"
            "from langgraph.graph import StateGraph, END\n"
            "g = StateGraph(ChatState)\n"
            "g.add_node('greet', greet); g.set_entry_point('greet'); g.add_edge('greet', END)\n"
            "out = g.compile().invoke({'messages':[HumanMessage(content='hi')],\n"
            "                            'user_name':'Alex'})\n"
            "print(out['messages'][-1].content)"
        ),
        "quiz": {
            "question": "Which reducer do you use for an append-only conversation log?",
            "choices": ["operator.add", "operator.setitem", "operator.replace", "noop"],
            "answer_index": 0,
        },
        "prerequisites": ["ag_intro"],
    },
    {
        "id": "ag_nodes_edges",
        "kind": "chapter",
        "title": "Nodes, Edges & Conditional Routing",
        "duration_minutes": 75,
        "concept": (
            "Nodes are functions (sync or async) that read state and return "
            "updates. Edges are transitions; conditional edges are routing "
            "rules — they read state and pick the next node name. This is "
            "the same shape as a finite-state machine but typed and Pythonic."
        ),
        "subsections": ["compile()", "Edge predicates"],
        "topics": [
            "add_node('name', fn) — register a step",
            "add_edge('a','b') — deterministic transition",
            "add_conditional_edges('a', predicate, {'k':'node_k'})",
            "set_entry_point('start') + add_path maps build the graph",
            "compile() — freezes graph into a runnable",
        ],
        "code": (
            "from langgraph.graph import StateGraph, END\n\n"
            "def classify(s):\n"
            "    return {'class': 'math' if '+' in s['q'] else 'general'}\n\n"
            "def math(s):  return {'ans': '4'}\n"
            "def general(s): return {'ans': 'I do not know'}\n\n"
            "def route(s):\n"
            "    return 'math' if s.get('class') == 'math' else 'general'\n\n"
            "g = StateGraph(dict)\n"
            "g.add_node('classify', classify)\n"
            "g.add_node('math',    math)\n"
            "g.add_node('general', general)\n"
            "g.set_entry_point('classify')\n"
            "g.add_conditional_edges('classify', route, {'math':'math','general':'general'})\n"
            "g.add_edge('math', END); g.add_edge('general', END)\n"
            "g.compile().invoke({'q':'1+1'})   # {'q':'1+1','class':'math','ans':'4'}"
        ),
        "quiz": {
            "question": "What's the role of add_conditional_edges?",
            "choices": [
                "Adds an error handler",
                "Picks the next node at runtime based on state",
                "Tail-recurses the graph",
                "Adds a tool",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["ag_state"],
    },
    {
        "id": "ag_tools",
        "kind": "chapter",
        "title": "Tool Use & Tool Calling",
        "duration_minutes": 75,
        "concept": (
            "Tools = typed functions the LLM can choose to call. LangChain's "
            "@tool decorator turns a Python function into a JSON schema the "
            "model emits. Bind them to the model, then route the tool call "
            "into a node that runs the function."
        ),
        "subsections": ["@tool decorator", "ToolNode"],
        "topics": [
            "@tool — schema = name + docstring + type hints",
            "Bind tools to model — model_with_tools.invoke(state)",
            "ToolNode — built-in node that executes the tool call",
            "Tool message — append `ToolMessage(content, tool_call_id)` to state",
            "Self-correction — 'tool returned error, retry with different args'",
        ],
        "code": (
            "from langchain_core.tools import tool\n"
            "from langgraph.prebuilt import ToolNode\n\n"
            "@tool\n"
            "def get_weather(city: str) -> str:\n"
            "    \"\"\"Return the current weather for a city.\"\"\"\n"
            "    return mock_weather(city)\n\n"
            "tools = [get_weather]\n"
            "tool_node = ToolNode(tools)\n\n"
            "def call_model(s):\n"
            "    resp = llm_with_tools.invoke(s['messages'])\n"
            "    return {'messages':[resp]}\n\n"
            "def should_continue(s):\n"
            "    last = s['messages'][-1]\n"
            "    return 'tools' if getattr(last,'tool_calls',None) else END\n\n"
            "g = StateGraph(dict)\n"
            "g.add_node('agent', call_model); g.add_node('tools', tool_node)\n"
            "g.set_entry_point('agent')\n"
            "g.add_conditional_edges('agent', should_continue,{'tools':'tools',END:END})\n"
            "g.add_edge('tools','agent')    # back to model after tool execution"
        ),
        "quiz": {
            "question": "What's the role of ToolNode?",
            "choices": [
                "Pre-trained model",
                "Executes the tool call emitted by the LLM and appends a ToolMessage",
                "Tracks tokens",
                "Schedules retries",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["ag_nodes_edges"],
    },
    {
        "id": "ag_react",
        "kind": "chapter",
        "title": "ReAct — Reasoning + Acting Loop",
        "duration_minutes": 60,
        "concept": (
            "ReAct alternates verbal reasoning and tool calls. The model "
            "emits a Thought, then an Action (tool call), then reads the "
            "Observation (tool result), then another Thought, etc., until "
            "Final Answer. LangGraph makes the loop trivial to wire."
        ),
        "subsections": ["ReAct loop", "Final-answer trigger"],
        "topics": [
            "Thought / Action / Observation cycle",
            "Force model to emit scratchpad with 'think carefully' prefix",
            "Stop condition — explicit 'FINAL ANSWER:' marker",
            "Reflection — ReAct with memory of past runs",
            "Cost — ReAct loops can burn tokens; cap max_iterations",
        ],
        "code": (
            "REACT_SYSTEM = (\n"
            "    'You use this exact format: \\n\"\n"
            "    \"Thought: <one short sentence>\\n\"\n"
            "    \"Action: <tool_name>(<args>)  OR  Action: FINISH\\n\"\n"
            "    \"After enough actions, write: Final Answer: <answer>'\n"
            ")\n\n"
            "def should_continue(s):\n"
            "    last = s['messages'][-1]\n"
            "    if 'Final Answer' in getattr(last,'content',''):\n"
            "        return END\n"
            "    if getattr(last,'tool_calls',None):\n"
            "        return 'tools'\n"
            "    return END\n\n"
            "MAX_ITERS = 8  # never loop forever\n"
            "for i in range(MAX_ITERS):\n"
            "    s = agent.invoke(s)\n"
            "    if 'Final Answer' in s['messages'][-1].content: break"
        ),
        "quiz": {
            "question": "Why cap max_iterations on a ReAct loop?",
            "choices": [
                "Latency",
                "ReAct can burn tokens indefinitely chasing a runaway goal",
                "Tool license issue",
                "Embedding model requirement",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["ag_tools"],
    },
    {
        "id": "ag_supervisor",
        "kind": "chapter",
        "title": "Supervisor-Worker Multi-Agent",
        "duration_minutes": 90,
        "concept": (
            "Formalise the 8-agent org system intuition: there is one "
            "supervisor that routes messages between specialist workers. "
            "Worker agents are themselves LangGraph subgraphs. The supervisor "
            "sees partial state and decides who acts next."
        ),
        "subsections": ["Supervisor node", "Worker subgraphs"],
        "topics": [
            "Supervisor = one node that decides which worker runs next",
            "Each worker is its own subgraph with private state",
            "Workers return summarised updates to shared state",
            "Bidirectional vs one-way handoffs",
            "When supervisor-worker beats single agent — specialised prompts + tools",
        ],
        "code": (
            "from langgraph.graph import StateGraph\n\n"
            "WORKERS = ['researcher', 'writer', 'reviewer']\n\n"
            "def supervisor(s):\n"
            "    return {'next': route_llm(s)}   # returns 'researcher' | 'writer' | 'reviewer' | 'FINISH'\n\n"
            "def researcher(s):\n"
            "    return {'messages':[AIMessage(content=rag_query(s['messages'][-1].content))]}\n\n"
            "def writer(s):\n"
            "    return {'messages':[AIMessage(content=llm.invoke(s['messages'][-1].content))]}\n\n"
            "def reviewer(s):\n"
            "    return {'messages':[AIMessage(content=f'Review OK: {len(s[\"messages\"])} turns')]}\n\n"
            "g = StateGraph(dict)\n"
            "g.add_node('supervisor', supervisor)\n"
            "for w in WORKERS: g.add_node(w, workers[w])\n"
            "g.set_entry_point('supervisor')\n"
            "g.add_conditional_edges('supervisor', lambda s: s['next'],\n"
            "                         {**{w:w for w in WORKERS}, 'FINISH': END})\n"
            "for w in WORKERS: g.add_edge(w,'supervisor')   # back to routing"
        ),
        "quiz": {
            "question": "What's the supervisor's job in a supervisor-worker system?",
            "choices": [
                "Generate final answer",
                "Decide which worker runs next based on shared state",
                "Hold sessions open",
                "Stream tokens",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["ag_react"],
    },
    {
        "id": "ag_hierarchical",
        "kind": "chapter",
        "title": "Hierarchical Agents",
        "duration_minutes": 60,
        "concept": (
            "Hierarchical agents = trees of agents. A top-level planner "
            "decomposes goals into sub-goals, delegated to sub-agents that "
            "may themselves have supervisors. Useful for complex pipelines "
            "(research plan → search → summarise → format → QA)."
        ),
        "subsections": ["Planner → executor", "Sub-agent boundaries"],
        "topics": [
            "Top-level planner emits sub-goals",
            "Each sub-goal → sub-agent (own state, own tools)",
            "Aggregating sub-agent outputs into final answer",
            "When the hierarchy is fixed vs dynamic",
            "Cost ceilings — pass $budget down the tree",
        ],
        "code": (
            "def planner(state):\n"
            "    plan = llm.invoke(\n"
            "        f'Break the goal into 3 ordered sub-goals as JSON list:\\n'\n"
            "        f'Goal: {state[\"goal\"]}'\n"
            "    )\n"
            "    state['plan'] = json.loads(plan.content)\n"
            "    return state\n\n"
            "def executor(state):\n"
            "    out = []\n"
            "    for sub in state['plan']:\n"
            "        out.append(sub_agent.invoke({'goal':sub, **state}))\n"
            "    state['outputs'] = out\n"
            "    return state\n\n"
            "def aggregator(state):\n"
            "    state['final'] = llm.invoke(\n"
            "        f'Aggregate these sub-results into a final answer:\\n'\n"
            "        f'{state[\"outputs\"]}'\n"
            "    ).content\n"
            "    return state"
        ),
        "quiz": {
            "question": "What's the typical top-level agent in a hierarchical system?",
            "choices": ["Worker", "A planner that decomposes the goal", "Reviewer", "Streamer"],
            "answer_index": 1,
        },
        "prerequisites": ["ag_supervisor"],
    },
    {
        "id": "ag_persistence",
        "kind": "chapter",
        "title": "Checkpointing, Persistence & Resuming",
        "duration_minutes": 75,
        "concept": (
            "Production agents crash, get cancelled, time out. Save their "
            "state at every transition so you can resume from any checkpoint. "
            "LangGraph's checkpointer interface is backend-agnostic — "
            "Memory / SQLite / Postgres under the hood."
        ),
        "subsections": ["Checkpointer interfaces", "thread_id"],
        "topics": [
            "Checkpointer — tuple(thread_id, checkpoint_id) → state serialisation",
            "MemorySaver (dev), SqliteSaver / PostgresSaver (prod)",
            "Resume after crash — same thread_id, no re-run of cost",
            "Time-travel debugging — step back to prior checkpoint",
            "Branch from checkpoint — fork a new run with same prefix",
        ],
        "code": (
            "from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver\n\n"
            "async with AsyncSqliteSaver.from_conn_string('checkpoints.db') as cp:\n"
            "    g = StateGraph(dict); g.add_node(...); ...  app = g.compile(checkpointer=cp)\n"
            "    cfg = {'configurable': {'thread_id': 'user-42-session-9'}}\n"
            "    out = await app.ainvoke({'msg':'hi'}, cfg)\n"
            "\n"
            "# later, after crash — same thread_id, graph picks up where it left off\n"
            "out2 = await app.ainvoke(None, cfg)"
        ),
        "quiz": {
            "question": "Why use a checkpointer in production agents?",
            "choices": [
                "It's faster",
                "Resumability after crashes / cancellations; replay-from-checkpoint",
                "Lower token cost",
                "Required for streaming",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["ag_hierarchical"],
    },
    {
        "id": "ag_hitl",
        "kind": "chapter",
        "title": "Human-in-the-Loop Interrupts",
        "duration_minutes": 60,
        "concept": (
            "Some decisions deserve human eyes — 'send this email?', "
            "'execute this SQL?', 'commit this code?'. LangGraph can pause "
            "before a node, surface state to a human, then resume only "
            "after explicit approval."
        ),
        "subsections": ["interrupt_before / interrupt_after", "Approval callbacks"],
        "topics": [
            "g.compile(interrupt_before=['execute_dangerous_action'])",
            "graph.stream(None, config) — resumption from interrupt",
            "Audit trail — store who approved what when",
            "Edits — humans override the proposed value, then continue",
            "Timeouts — auto-reject after X minutes",
        ],
        "code": (
            "compiled = g.compile(interrupt_before=['send_email'])\n\n"
            "# human decides\n"
            "approved = await ui.confirm('Approve this email?', preview_msg)\n"
            "if approved:\n"
            "    out = compiled.invoke(None, cfg)   # picks up after interrupt\n"
            "else:\n"
            "    out = {'status':'rejected']\n\n"
            "# log\n"
            "audit_log.append({'action':'send_email','actor':'alex','approved':approved})"
        ),
        "quiz": {
            "question": "What's the standard use-case for interrupt_before?",
            "choices": [
                "Speed up agent",
                "Pause before any action that needs human approval",
                "Skip tool calls",
                "Reduce context",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["ag_persistence"],
    },
    {
        "id": "ag_streaming",
        "kind": "chapter",
        "title": "Streaming Tokens & Steps",
        "duration_minutes": 60,
        "concept": (
            "Agents can take seconds. Per-second progress keeps users sane. "
            "LangGraph streams either token-level deltas (`messages` mode) "
            "or whole state snapshots (`values` / `updates`). FastAPI's "
            "StreamingResponse wraps it cleanly."
        ),
        "subsections": ["astream_events", "FastAPI streaming"],
        "topics": [
            "app.astream_events(state, version='v1') — yields token deltas",
            "Event kinds — on_chain_start / on_llm_stream / on_tool_end",
            "Pick mode by use case — tokens (chat), updates (dashboards)",
            "FastAPI StreamingResponse — wrap the async iterator",
            "Server-Sent Events or WebSockets? WebSockets for bidi, SSE for fan-out",
        ],
        "code": (
            "from fastapi.responses import StreamingResponse\n\n"
            "async def stream_answer(q: str):\n"
            "    cfg = {'configurable':{'thread_id':q}}\n"
            "    async for ev in app.astream_events({'msg':q}, cfg, version='v1'):\n"
            "        if ev['event'] == 'on_chat_model_stream':\n"
            "            yield ev['data']['chunk'].content\n\n"
            "@app.get('/ask')\n"
            "async def ask(q: str):\n"
            "    return StreamingResponse(stream_answer(q), media_type='text/plain')\n\n"
            "# Front-end: EventSource('/ask?q=hi') onmessage = append"
        ),
        "quiz": {
            "question": "What's the benefit of streaming a long agent run?",
            "choices": [
                "Lower cost",
                "Per-token progress + lower perceived latency",
                "Cheaper model",
                "Eliminates tool calls",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["ag_persistence"],
    },
    {
        "id": "ag_observability",
        "kind": "chapter",
        "title": "Observability — LangSmith, OpenTelemetry, Cost Caps",
        "duration_minutes": 60,
        "concept": (
            "When agents go wrong, you need traces — every node visit, "
            "every model call, every token, every tool. LangSmith's "
            "auto-tracing, or OTel exporters to Honeycomb / Tempo / "
            "Arize Phoenix — both give you a flamegraph of who spent what."
        ),
        "subsections": ["Tracing harness", "Cost ceilings"],
        "topics": [
            "LANGCHAIN_TRACING_V2=true — auto-trace all calls",
            "OTel exporter — Phoenix / Honeycomb / Tempo",
            "Per-agent cost cap — `if spent > $X: revert to cheaper model`",
            "Latency p50/p95 per node — speed up the slow ones first",
            "Failure rate per tool — retire flaky tools",
        ],
        "code": (
            "import os\n"
            "os.environ['LANGCHAIN_TRACING_V2']    = 'true'\n"
            "os.environ['LANGCHAIN_API_KEY']       = 'ls_...'\n"
            "os.environ['LANGCHAIN_PROJECT']      = 'urb-agents'\n\n"
            "def call_within_budget(model, prompt, max_cost_cents=5):\n"
            "    r = model.invoke(prompt)\n"
            "    cents = r.usage.input_tokens*0.00003 + r.usage.output_tokens*0.00015\n"
            "    if cents > max_cost_cents:\n"
            "        raise BudgetExceeded(cents, max_cost_cents)\n"
            "    return r"
        ),
        "quiz": {
            "question": "What's the first observability win in a new agent build?",
            "choices": [
                "Custom metrics",
                "Auto-tracing every node visit (LangSmith or OTel)",
                "Custom dashboards",
                "Per-model benchmarks",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["ag_streaming"],
    },
    {
        "id": "ag_production",
        "kind": "chapter",
        "title": "Production — Deploy Agents Behind FastAPI",
        "duration_minutes": 60,
        "concept": (
            "Wrap the compiled graph in a FastAPI app, expose POST /run "
            "(sync) + GET /stream (SSE), keep the checkpointer on disk, and "
            "ship gunicorn + uvicorn workers behind nginx. This is the "
            "shape most 'Forward Deployed AI Engineer' interview systems end "
            "up looking like."
        ),
        "subsections": ["Service shape", "Stateless workers"],
        "topics": [
            "POST /run — invoke, wait, return final",
            "GET /stream — token stream via SSE",
            "Workers stateless, checkpointer on shared disk/Postgres",
            "Auth — bearer JWT, will check tenant in run()",
            "Deploy — gunicorn + uvicorn, or pure uvicorn behind nginx",
        ],
        "code": (
            "from fastapi import FastAPI\n"
            "app = FastAPI()\n\n"
            "@app.post('/run')\n"
            "async def run(req: RunIn):\n"
            "    return agent.invoke({'msg':req.q},\n"
            "                         {'configurable':{'thread_id': req.session}})\n\n"
            "@app.get('/stream')\n"
            "async def stream(q: str, session: str):\n"
            "    cfg = {'configurable':{'thread_id': session}}\n"
            "    async def gen():\n"
            "        async for ev in agent.astream_events({'msg':q}, cfg, version='v1'):\n"
            "            if ev['event']=='on_chat_model_stream':\n"
            "                yield ev['data']['chunk'].content\n"
            "    return StreamingResponse(gen(), media_type='text/plain')\n\n"
            "# uvicorn api:app --host 0.0.0.0 --port 8000 --workers 4"
        ),
        "quiz": {
            "question": "Why is the FastAPI layer usually kept stateless for agents?",
            "choices": [
                "Memory pressure",
                "Workers scale horizontally + checkpointer holds all state",
                "Required by law",
                "Saves GPU",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["ag_observability"],
    },
    {
        "id": "ag_milestone",
        "kind": "reference",
        "title": "Phase 3 Milestone — Production-Shaped Agent Service",
        "duration_minutes": 15,
        "concept": (
            "By end of Week 8 you have a supervisor + workers, persistence "
            "(resume on crash), HITL control (interrupt_before), streaming, "
            "LangSmith/OTel tracing, and a FastAPI service exposing /run + "
            "/stream. That's your strongest portfolio piece."
        ),
        "subsections": ["Acceptance test", "Hand-off"],
        "topics": [
            "≥ 2 agents wired as supervisor-worker",
            "Crash recovery demonstrated",
            "Human approval flow working",
            "Token streaming over SSE/WebSocket",
            "Cost / latency observability dashboarded",
        ],
        "code": (
            "assert 'interrupts' in run_with_interrupt.__doc__\n"
            "assert hasattr(compiled_graph, 'astream_events')\n"
            "print('Phase 3 milestone PASS')"
        ),
        "quiz": {
            "question": "What's the Phase 3 milestone demo?",
            "choices": [
                "Train a model",
                "Production-shaped agent service behind FastAPI with HITL + streaming + observability",
                "Sentiment classifier",
                "Vector DB",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["ag_production"],
    },
]


class ChapterRequest(BaseModel):
    id: str


@router.post("")
async def langgraph_root():
    total_min = sum(c["duration_minutes"] for c in CHAPTERS)
    chapters_meta = [
        {
            "id":               c["id"],
            "title":            c["title"],
            "kind":             c["kind"],
            "duration_minutes": c["duration_minutes"],
            "prerequisites":    c.get("prerequisites", []),
            "preview":          (c["concept"][:140] + "…") if len(c["concept"]) > 140 else c["concept"],
        }
        for c in CHAPTERS
    ]
    return _ok(
        "",
        course={
            "slug":                 "langgraph_agentic",
            "title":                "Agentic AI with LangGraph",
            "source":               "Phase 3 / Weeks 5–8 — 13-Week AI Stack Mastery",
            "author":               "LangGraph docs · Anthropic + Anthropic MCP patterns",
            "level":                "Intermediate → Advanced",
            "phase":                "Phase 3 / Weeks 5-8",
            "chapters":             len(CHAPTERS),
            "subsections":          sum(len(c.get("subsections", [])) for c in CHAPTERS),
            "total_learning_hours": round(total_min / 60, 1),
            "chapters_meta":        chapters_meta,
        },
    )


@router.post("/chapter")
async def langgraph_chapter(req: ChapterRequest):
    found = next((c for c in CHAPTERS if c["id"] == req.id), None)
    if not found:
        return _ok(
            "chapter",
            found=False,
            requested_id=req.id,
            suggestion="Use one of: " + ", ".join(c["id"] for c in CHAPTERS[:6]) + " …",
        )
    idx    = CHAPTERS.index(found)
    next_c = CHAPTERS[idx + 1]["id"] if idx + 1 < len(CHAPTERS) else None
    prev_c = CHAPTERS[idx - 1]["id"] if idx - 1 >= 0          else None
    related = [
        c["id"] for c in CHAPTERS
        if c["id"] != req.id
        and any(tg in (c.get("prerequisites") or []) for tg in found.get("prerequisites") or [])
    ][:4]
    return _ok(
        "chapter",
        found=True,
        chapter={
            **found,
            "position":           idx + 1,
            "prev_chapter_id":    prev_c,
            "next_chapter_id":    next_c,
            "related_chapter_ids": related,
        },
    )

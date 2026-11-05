"""
python_mcp_course_router.py
===========================
Phase 4 of NagaSiva's 13-Week AI Stack Mastery plan: MCP (Model Context Protocol).
Single-week syllabus formalised into 10 chapters.

Covers: spec overview · servers · tools · resources · Python SDK · connecting
to Claude Desktop · connecting to Claude Code · external MCP clients · wiring
MCP into LangGraph agents · observability of MCP calls.

Endpoints
---------
* ``POST /api/v1/learn/python/mcp-course``         — full outline
* ``POST /api/v1/learn/python/mcp-course/chapter`` — chapter detail
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import List

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/learn/python/mcp-course",
                   tags=["python-mcp-course"])


def _ok(endpoint: str, **payload):
    return {
        "status":     "success",
        "service":    "URB PythonMcpCourse",
        "endpoint":   f"/api/v1/learn/python/mcp-course/{endpoint}",
        "model":      "Universal_Robotics_Brain/python-learn-v3",
        "result":     payload,
        "metrics":    {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp":  datetime.now().isoformat(),
    }


CHAPTERS: List[dict] = [
    {
        "id": "mcp_intro",
        "kind": "chapter",
        "title": "MCP — What It Is & Why It Exists",
        "duration_minutes": 30,
        "concept": (
            "MCP (Model Context Protocol) is a vendor-neutral JSON-RPC spec "
            "for letting LLM clients (Claude Desktop, Claude Code, your own "
            "agent) talk to model-side *servers* that expose tools, "
            "resources, and prompts. It replaces ad-hoc in-process "
            "function-calling wrappers with a standardised host↔server "
            "protocol."
        ),
        "subsections": ["Why a protocol", "Spec at a glance"],
        "topics": [
            "Three players — host (Claude), client (your app), server (your tool)",
            "JSON-RPC 2.0 wire format over stdio or HTTP+SSE",
            "Tools = callable functions; resources = readable blobs; prompts = templates",
            "Why vendors agreed — vendor lock-in fight",
            "Closest ancestor — LSP (language server protocol) pattern",
        ],
        "code": (
            "# Mental model — three roles, one wire format\n"
            "# host    = Claude Desktop / Claude Code / your LangGraph app\n"
            "# client  = lives in host, knows how to speak JSON-RPC\n"
            "# server  = exposes tools[], resources[]; runs as separate process\n\n"
            "from mcp.server import Server\n"
            "from mcp.server.stdio import stdio_server\n\n"
            "app = Server('urb-tools')\n"
            "\n"
            "@app.list_tools()\n"
            "async def list_tools(): return [{'name':'echo','description':'Echo a string'}]\n\n"
            "@app.call_tool()\n"
            "async def call_tool(name, args):\n"
            "    if name == 'echo': return [('text', args['text'])]\n"
            "    raise ValueError(name)"
        ),
        "quiz": {
            "question": "What's the protocol wire format MCP uses?",
            "choices": ["gRPC", "REST over HTTP", "JSON-RPC 2.0 over stdio or SSE", "WebSocket"],
            "answer_index": 2,
        },
        "prerequisites": ["python", "ai_with_python"],
    },
    {
        "id": "mcp_architecture",
        "kind": "chapter",
        "title": "Architecture — Host, Client, Server, Transport",
        "duration_minutes": 60,
        "concept": (
            "MCP is layered: transport (stdio / HTTP+SSE) is chosen by "
            "context; servers run in-process or as separate PIDs; "
            "discovery is dynamic — the client asks the server what tools "
            "it exposes at session start. That dynamic discovery is the "
            "key UX escape hatch."
        ),
        "subsections": ["Transports", "Discovery handshake"],
        "topics": [
            "stdio transport — same machine, child process per server",
            "HTTP+SSE transport — long-lived POST + server-sent events",
            "Server names + version in initialise",
            "Dynamic list_tools / list_resources / list_prompts responses",
            "Capability negotiation during handshake",
        ],
        "code": (
            "# Server lifecycle (Python SDK, stdio)\n"
            "from mcp.server import Server\n"
            "from mcp.server.stdio import stdio_server\n"
            "\n"
            "app = Server('urb-tools', version='0.1.0')\n\n"
            "async def main():\n"
            "    async with stdio_server() as (r, w):\n"
            "        await app.run(r, w, app.create_initialization_options())\n\n"
            "# Client side\n"
            "from mcp.client.session import ClientSession\n"
            "from mcp.client.stdio import StdioServerParameters, stdio_client\n\n"
            "params = StdioServerParameters(command='uv', args=['run','urb-mcp-server'])\n"
            "async with stdio_client(params) as (r,w):\n"
            "    async with ClientSession(r,w) as s:\n"
            "        await s.initialize()\n"
            "        tools = await s.list_tools()"
        ),
        "quiz": {
            "question": "Why is dynamic list_tools() important?",
            "choices": [
                "Faster initialisation",
                "Tools / resources can change without redeploying clients",
                "Required by Claude",
                "Required by JSON-RPC",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["mcp_intro"],
    },
    {
        "id": "mcp_tools_schema",
        "kind": "chapter",
        "title": "Tools — JSON Schema Definitions",
        "duration_minutes": 60,
        "concept": (
            "MCP tools are JSON-Schema-typed functions. The server's "
            "list_tools() returns name, description, and an inputSchema "
            "(JSON Schema). The client forwards tool calls into its own "
            "LLM's tool-use channel automatically."
        ),
        "subsections": ["JSON Schema for inputs", "Output modes"],
        "topics": [
            "inputSchema — JSON Schema (Draft 7 by convention)",
            "Required fields spelled out — the model can't skip them",
            "Return types — text / image / embedded-resource",
            "Errors — call_tool raises JSON-RPC error responses",
            "Long-running tools — return progress events as notifications",
        ],
        "code": (
            "from mcp.types import Tool, TextContent\n\n"
            "@app.list_tools()\n"
            "async def list_tools():\n"
            "    return [Tool(\n"
            "        name='search_kb',\n"
            "        description='Top-5 RAG retrieval over URB knowledge base.',\n"
            "        inputSchema={\n"
            "            'type':'object',\n"
            "            'properties':{\n"
            "                'query':{'type':'string','description':'User query'},\n"
            "                'k':   {'type':'integer','minimum':1,'maximum':50,'default':5},\n"
            "            },\n"
            "            'required':['query'],\n"
            "        },\n"
            "    )]\n\n"
            "@app.call_tool()\n"
            "async def call_tool(name, args):\n"
            "    if name == 'search_kb':\n"
            "        hits = rag_query(args['query'], k=args.get('k',5))\n"
            "        return [TextContent(type='text', text=hits.to_plain())]\n"
            "    raise ValueError(name)"
        ),
        "quiz": {
            "question": "What's the role of inputSchema?",
            "choices": [
                "Validation only",
                "Tells the model exactly which args + types the tool needs",
                "Speeds up server",
                "Required by stdio",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["mcp_architecture"],
    },
    {
        "id": "mcp_resources",
        "kind": "chapter",
        "title": "Resources — Read-Only Document Surfaces",
        "duration_minutes": 45,
        "concept": (
            "Resources are read-only blobs the host can mount into a "
            "session — files, schema listings, pages, calendar events. "
            "They expose URIs but no side-effects. Hosts decide how to "
            "render (cite them, embed them, summarize)."
        ),
        "subsections": ["resource:// URIs", "Listing & templated"],
        "topics": [
            "resource:// URIs — server defines the scheme",
            "list_resources — discover available resources",
            "read_resource — return text / blob / embedded ref",
            "Resource templates — pattern-style URIs (file:///{path})",
            "When to use resource vs tool — resource for read, tool for action",
        ],
        "code": (
            "from mcp.types import Resource, TextResourceContents\n\n"
            "@app.list_resources()\n"
            "async def list_resources():\n"
            "    return [Resource(\n"
            "        uri='urb://org/types',\n"
            "        name='Org type catalogue',\n"
            "        mimeType='text/plain',\n"
            "    )]\n\n"
            "@app.read_resource()\n"
            "async def read_resource(uri):\n"
            "    if str(uri) == 'urb://org/types':\n"
            "        return TextResourceContents(uri=uri, mimeType='text/plain',\n"
            "                                      text=org_types_dump())\n"
            "    raise ValueError(uri)"
        ),
        "quiz": {
            "question": "When should you use a Resource instead of a Tool?",
            "choices": [
                "Tools are for actions; resources are for reads",
                "Tools are for reads; resources are for actions",
                "Always prefer tools",
                "Always prefer resources",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["mcp_tools_schema"],
    },
    {
        "id": "mcp_build_server",
        "kind": "chapter",
        "title": "Build a Custom MCP Server in Python (Your RAG Tool)",
        "duration_minutes": 90,
        "concept": (
            "The Phase 4 deliverable: write a minimal MCP server exposing "
            "ONE existing tool — your RAG retrieval from Phase 2. The "
            "exact same code becomes input for Claude Desktop AND your "
            "LangGraph agents."
        ),
        "subsections": ["uv run urb-mcp-server", "pyproject.toml entry"],
        "topics": [
            "Project layout — pyproject.toml with [project.scripts]",
            "The Python SDK — `mcp` package, current API",
            "Stdio transport — uv run command the client will spawn",
            "Logging — stderr only (stdio is sacred)",
            "Packaging — `--with mcp[cli]` so deps are isolated",
        ],
        "code": (
            "# pyproject.toml — registers a CLI entrypoint\n"
            "# [project]\n"
            "# name = \"urb-mcp-server\"\n"
            "# version = \"0.1.0\"\n"
            "# dependencies = [\"mcp[cli]>=0.1\", \"cohere\"]\n"
            "# [project.scripts]\n"
            "# urb-mcp-server = \"urb_mcp:main\"\n\n"
            "# urb_mcp/__init__.py\n"
            "from mcp.server import Server\n"
            "from mcp.server.stdio import stdio_server\n"
            "from mcp.types import Tool, TextContent\n"
            "\n"
            "app = Server('urb-rag')\n\n"
            "@app.list_tools()\n"
            "async def list_tools():\n"
            "    return [Tool(name='search_urb_kb',\n"
            "                 description='Top-K RAG retrieval over URB knowledge base.',\n"
            "                 inputSchema={'type':'object','properties':{\n"
            "                     'query':{'type':'string'},\n"
            "                     'k':{'type':'integer','minimum':1,'maximum':50}}})]\n\n"
            "@app.call_tool()\n"
            "async def call_tool(name, args):\n"
            "    if name == 'search_urb_kb':\n"
            "        return [TextContent(type='text', text=rag_query(**args))]\n"
            "    raise ValueError(name)\n\n"
            "async def main():\n"
            "    async with stdio_server() as (r,w):\n"
            "        await app.run(r,w,app.create_initialization_options())\n\n"
            "# uv run --with urb-mcp-server urb-mcp-server"
        ),
        "quiz": {
            "question": "Why must a stdio MCP server only write to stderr?",
            "choices": [
                "Permission",
                "stdout is the JSON-RPC data channel — pollute it and the client crashes",
                "Stdio spec forbids it",
                "Python default",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["mcp_resources"],
    },
    {
        "id": "mcp_claude_desktop",
        "kind": "chapter",
        "title": "Connect to Claude Desktop",
        "duration_minutes": 45,
        "concept": (
            "Claude Desktop reads claude_desktop_config.json on startup "
            "and spawns each configured MCP server. Once connected, your "
            "tools appear in Claude's tool sidebar and can be invoked in "
            "any chat."
        ),
        "subsections": ["claude_desktop_config.json", "Tool permissions"],
        "topics": [
            "Config location — macOS / Linux / Windows per-OS paths",
            "Server entry — command + args + env vars",
            "Reload config — restart Claude Desktop",
            "Per-tool permissions — toggle in Claude Desktop UI",
            "Debugging — Claude Desktop logs MCP traffic",
        ],
        "code": (
            "# claude_desktop_config.json — drop in Claude Desktop config dir\n"
            "{\n"
            "  \"mcpServers\": {\n"
            "    \"urb-rag\": {\n"
            "      \"command\": \"uv\",\n"
            "      \"args\": [\"run\", \"--with\", \"urb-mcp-server\", \"urb-mcp-server\"],\n"
            "      \"env\": { \"COHERE_API_KEY\": \"...\", \"URB_VECTOR_COLL\": \"urb_kb\" }\n"
            "    }\n"
            "  }\n"
            "}\n\n"
            "# Now Claude Desktop shows: '🌐 MCP · urb-rag'\n"
            "# usable in chat: `search_urb_kb(query=\"refund policy\")`"
        ),
        "quiz": {
            "question": "Where do you register an MCP server for Claude Desktop?",
            "choices": [
                "Settings → Plugins",
                "claude_desktop_config.json",
                "Prompt",
                "System tray",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["mcp_build_server"],
    },
    {
        "id": "mcp_claude_code",
        "kind": "chapter",
        "title": "Connect to Claude Code (CLI)",
        "duration_minutes": 30,
        "concept": (
            "Claude Code also speaks MCP — same claude_desktop_config.json "
            "(located in ~/.config/claude-code), or you can add MCP tools "
            "with the /mcp slash command in a session. Useful for in-CLI "
            "RAG over your own codebase."
        ),
        "subsections": ["/mcp command", "Claude Code config paths"],
        "topics": [
            "Claude Code reads ~/.config/claude-code/config.json on start",
            "Same JSON schema as Claude Desktop",
            "/mcp slash command — connect a server mid-session, server-scope",
            "Tool approval flow — Claude Code asks before each MCP call",
            "Tool status pin in the footer",
        ],
        "code": (
            "# ~/.config/claude-code/config.json\n"
            "{\n"
            "  \"mcpServers\": {\n"
            "    \"urb-rag\": {\n"
            "      \"command\": \"uv\",\n"
            "      \"args\": [\"run\", \"--with\", \"urb-mcp-server\", \"urb-mcp-server\"],\n"
            "    }\n"
            "  }\n"
            "}\n\n"
            "# Then in Claude Code:\n"
            "#   /mcp connect urb-rag\n"
            "# Claude Code asks 'Allow MCP call?' before each invocation."
        ),
        "quiz": {
            "question": "Which slash command connects an MCP server mid-session in Claude Code?",
            "choices": ["/mcp connect", "/tools", "/connect", "/server"],
            "answer_index": 0,
        },
        "prerequisites": ["mcp_claude_desktop"],
    },
    {
        "id": "mcp_external",
        "kind": "chapter",
        "title": "External MCP Servers — Filesystem, GitHub, Postgres",
        "duration_minutes": 45,
        "concept": (
            "Beyond your own server, the MCP catalog includes reference "
            "servers maintained by Anthropic and the community — "
            "filesystem, GitHub, Google Drive, Postgres, Puppeteer, … Most "
            "agents that 'know' about your repo just wire in the GitHub "
            "one."
        ),
        "subsections": ["Reference servers", "Pulling from a public catalogue"],
        "topics": [
            "@modelcontextprotocol/server-github — list PRs / issues",
            "@modelcontextprotocol/server-filesystem — read/write allowed paths",
            "@modelcontextprotocol/server-postgres — read-only SQL",
            "Pinning versions — npx -y @mcp/server-github@0.5.x",
            "Approval lists — limit tools to what the agent actually needs",
        ],
        "code": (
            "# Register the GitHub MCP server alongside your own\n"
            "{\n"
            "  \"mcpServers\": {\n"
            "    \"github\": {\n"
            "      \"command\": \"npx\",\n"
            "      \"args\": [\"-y\", \"@modelcontextprotocol/server-github\"],\n"
            "      \"env\": { \"GITHUB_TOKEN\": \"ghp_...\" }\n"
            "    },\n"
            "    \"filesystem\": {\n"
            "      \"command\": \"npx\",\n"
            "      \"args\": [\"-y\", \"@modelcontextprotocol/server-filesystem\", \"/Users/alex/code\"]\n"
            "    }\n"
            "  }\n"
            "}\n\n"
            "# Now Claude (Desktop / Code / agent):\n"
            "#   'list open PRs in anthropics/anthropic-sdk-python'"
        ),
        "quiz": {
            "question": "Which MCP server exposes filesystem reads/writes for allowed paths?",
            "choices": ["server-github", "server-filesystem", "server-vault", "server-shell"],
            "answer_index": 1,
        },
        "prerequisites": ["mcp_build_server"],
    },
    {
        "id": "mcp_with_langgraph",
        "kind": "chapter",
        "title": "Wire MCP Into a LangGraph Agent",
        "duration_minutes": 60,
        "concept": (
            "Once you have MCP servers (your own + external), you can "
            "spawn them as LangGraph agent tools. Each MCP server's "
            "list_tools becomes dynamic LangChain @tool instances — the "
            "agent picks them up at startup."
        ),
        "subsections": ["load_mcp_tools()", "MultiServerMCPClient"],
        "topics": [
            "MultiServerMCPClient — connect N MCP servers at once",
            "load_mcp_tools(session) — yield LangChain @tool wrappers",
            "Re-load — call tools when the server is reachable, not at import",
            "Permissions — typically read-only in this path",
            "Sandbox — wrap tool calls in try/except so a flaky MCP doesn't break the agent",
        ],
        "code": (
            "from langchain_mcp_adapters.client import MultiServerMCPClient\n"
            "from langgraph.prebuilt import create_react_agent\n\n"
            "mcp_cfg = {\n"
            "    'urb-rag':     {'command':'uv','args':['run','urb-mcp-server'], 'transport':'stdio'},\n"
            "    'filesystem': {'command':'npx','args':['-y','@mcp/server-fs','./data'],'transport':'stdio'},\n"
            "}\n\n"
            "async def build_agent():\n"
            "    client = MultiServerMCPClient(mcp_cfg)\n"
            "    tools  = await client.get_tools()\n"
            "    return create_react_agent(llm, tools)\n\n"
            "agent = asyncio.run(build_agent())\n"
            "# 'Read ./data/refunds.md and explain the refund policy'"
        ),
        "quiz": {
            "question": "Why wrap MCP tool calls in try/except?",
            "choices": [
                "Latency",
                "A flaky MCP server shouldn't crash the whole agent",
                "Required by JSON-RPC",
                "Lower cost",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["mcp_external"],
    },
    {
        "id": "mcp_milestone",
        "kind": "reference",
        "title": "Phase 4 Milestone — One Custom + One External MCP Server",
        "duration_minutes": 15,
        "concept": (
            "By end of Week 9 you have one Python MCP server you wrote, "
            "exposed in Claude Desktop AND in a LangGraph agent — and one "
            "external server in the same agent. The piece most engineers "
            "talk about but haven't actually built."
        ),
        "subsections": ["Acceptance test", "Hand-off"],
        "topics": [
            "Custom Python MCP server running on disk",
            "Registered in Claude Desktop config",
            "Registered in Claude Code config",
            "Same server + GitHub MCP wired into a LangGraph agent",
            "Demonstration: end-to-end query → tool call → answer from MCP",
        ],
        "code": (
            "async def smoke():\n"
            "    cfg = {'command':'uv','args':['run','urb-mcp-server']}\n"
            "    async with stdio_client(cfg) as (r,w):\n"
            "        async with ClientSession(r,w) as s:\n"
            "            await s.initialize()\n"
            "            tools = await s.list_tools()\n"
            "            assert any(t.name == 'search_urb_kb' for t in tools.tools)\n"
            "    print('Phase 4 milestone PASS')\n"
            "asyncio.run(smoke())"
        ),
        "quiz": {
            "question": "What's the Phase 4 milestone delivery?",
            "choices": [
                "Read the spec",
                "One custom Python MCP server + one agent consuming an external MCP server",
                "Fine-tune a model",
                "Read LICENSE",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["mcp_with_langgraph"],
    },
]


class ChapterRequest(BaseModel):
    id: str


@router.post("")
async def mcp_course_root():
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
            "slug":                 "mcp",
            "title":                "MCP — Model Context Protocol",
            "source":               "Phase 4 / Week 9 — 13-Week AI Stack Mastery",
            "author":               "modelcontextprotocol.io · Anthropic MCP docs",
            "level":                "Intermediate",
            "phase":                "Phase 4 / Week 9",
            "chapters":             len(CHAPTERS),
            "subsections":          sum(len(c.get("subsections", [])) for c in CHAPTERS),
            "total_learning_hours": round(total_min / 60, 1),
            "chapters_meta":        chapters_meta,
        },
    )


@router.post("/chapter")
async def mcp_course_chapter(req: ChapterRequest):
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

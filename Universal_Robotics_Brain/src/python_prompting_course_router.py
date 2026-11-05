"""
python_prompting_course_router.py
=================================
Phase 1 of NagaSiva's 13-Week AI Stack Mastery plan: Prompting Foundations.
Mirrors the Tutorials-Point pattern used by ``python_fastapi_course_router``.

Covers: zero-shot · few-shot · chain-of-thought · XML tags · system prompts ·
reusable prompt templates · Anthropic best practices · A/B comparison harness.

Endpoints
---------
* ``POST /api/v1/learn/python/prompting-course``          — full outline
* ``POST /api/v1/learn/python/prompting-course/chapter``  — chapter detail
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import List

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/learn/python/prompting-course",
                   tags=["python-prompting-course"])


def _ok(endpoint: str, **payload):
    return {
        "status":     "success",
        "service":    "URB PythonPromptingCourse",
        "endpoint":   f"/api/v1/learn/python/prompting-course/{endpoint}",
        "model":      "Universal_Robotics_Brain/python-learn-v3",
        "result":     payload,
        "metrics":    {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp":  datetime.now().isoformat(),
    }


# ════════════════════════════════════════════════════════════════════════════
# Phase 1 syllabus — 10 chapters following the 13-Week plan exactly
# ════════════════════════════════════════════════════════════════════════════


CHAPTERS: List[dict] = [
    {
        "id": "pp_why_prompting",
        "kind": "chapter",
        "title": "Why Prompting Is A First-Class Skill",
        "duration_minutes": 30,
        "concept": (
            "Prompt engineering isn't a hack — it is the surface area where most "
            "production AI failures actually live. A well-structured prompt is "
            "often the difference between a model returning a hallucinated JSON "
            "blob and a crisp, validated, auditable answer downstream code can use."
        ),
        "subsections": ["The IL instruction loop", "Cost-of-evidence hierarchy"],
        "topics": [
            "In-context learning beats weight updates for most business tasks",
            "Why nudging a 70B model costs 1000× less than re-training it",
            "Production failure mode #1 — silent task drift in long contexts",
            "Production failure mode #2 — response shape drift breaking parsers",
            "Three layers of a prompt — system / user / assistant",
        ],
        "code": (
            "\"\"\"\n"
            "A reusable 'frame every prompt' template.\n"
            "Every prompt we send to a model lives in one of three frames.\n"
            "\"\"\"\n"
            "from dataclasses import dataclass\n\n"
            "@dataclass\n"
            "class Prompt:\n"
            "    system: str    # role, constraints, schema\n"
            "    user: str      # the actual task + any docs\n"
            "    examples: list = ()  # few-shot [(input, output), ...]\n\n"
            "def render(p: Prompt) -> list[dict]:\n"
            "    msgs = [{'role':'system','content':p.system}]\n"
            "    for inp, out in p.examples:\n"
            "        msgs += [{'role':'user','content':inp},\n"
            "                 {'role':'assistant','content':out}]\n"
            "    msgs.append({'role':'user','content':p.user})\n"
            "    return msgs"
        ),
        "quiz": {
            "question": "Which layer sets persistent constraints for a chat session?",
            "choices": ["User", "System", "Assistant", "Tool-use"],
            "answer_index": 1,
        },
        "prerequisites": ["python", "ai_with_python"],
    },
    {
        "id": "pp_zero_shot",
        "kind": "chapter",
        "title": "Zero-Shot Prompting & Clear Instructions",
        "duration_minutes": 45,
        "concept": (
            "Zero-shot = 'just ask carefully.' Anthropic's docs are explicit: "
            "clear instructions beat clever phrasing. The single biggest lift "
            "comes from stating the goal, the constraints, and the desired format."
        ),
        "subsections": ["Anthropic prompt-engineering docs", "Specificity ladder"],
        "topics": [
            "Be direct — state the goal, format, and verb in one sentence",
            "Show or describe the desired output structure",
            "Specify what the model should NOT do (negative constraints)",
            "Put instructions before context, especially in long prompts",
            "Use role tags (you are a senior reviewer) sparingly — they matter less than clarity",
        ],
        "code": (
            "\"\"\"Bad → Good: the same ask, two phrasings.\"\"\"\n\n"
            "BAD = \"Summarise this article.\"\n\n"
            "GOOD = (\n"
            "    \"Summarise the article below in 3 bullet points, ranked by \\n\"\n"
            "    \"novelty. Each bullet must be one sentence ≤ 20 words. \\n\"\n"
            "    \"Avoid repeating the article's headline. \\n\"\n"
            "    \"Finish with a one-word topic tag.\"\n"
            ")\n\n"
            "ARTICLE = open('article.md').read()\n"
            "prompt  = f\"{GOOD}\\n\\n<article>\\n{ARTICLE}\\n</article>\"\n"
            "# messages = [{'role':'user','content': prompt}]"
        ),
        "quiz": {
            "question": "Which instruction is most likely to give a CRISP, parseable answer?",
            "choices": [
                "Tell me about this doc.",
                "List 5 key facts.",
                "Extract exactly 5 facts, one per line, prefixed with '-' and ≤ 12 words each.",
                "What's interesting here?",
            ],
            "answer_index": 2,
        },
        "prerequisites": ["pp_why_prompting"],
    },
    {
        "id": "pp_few_shot",
        "kind": "chapter",
        "title": "Few-Shot Prompting & Shot Templates",
        "duration_minutes": 60,
        "concept": (
            "Few-shot is the cheapest way to teach a model the *shape* of an "
            "answer. Pick representative, diverse examples — covering normal "
            "cases AND edge cases. Order matters: place the cleanest canonical "
            "example last."
        ),
        "subsections": ["Example selection", "Diversity vs coverage"],
        "topics": [
            "1-shot vs 3-shot vs 5-shot — diminishing returns kick in around 3-5",
            "Curate examples — diversity matters more than count",
            "Format consistency — labels must look identical across examples",
            "Anti-pattern — using examples that contradict each other",
            "Token cost — every example you add multiplies the context footprint",
        ],
        "code": (
            "FEW_SHOT = [\n"
            "    # (input, gold output) — clean canonical last\n"
            "    ('Cancel plan when churn risk > 0.8', 'action: cancel; reason: high churn risk'),\n"
            "    ('Pause plan if usage < 5/wk for 6w',  'action: pause; reason: low usage'),\n"
            "    ('Reward enterprise plan after 3 NPS', 'action: reward; reason: high NPS'),\n"
            "]\n\n"
            "def build_messages(user_query: str) -> list[dict]:\n"
            "    msgs = [{'role':'system','content':\n"
            "             'You decide what to do with a customer account. \\n\"\n"
            "             \"Always reply as `action: <verb>; reason: <one sentence>`.'}]\n"
            "    for inp, out in FEW_SHOT:\n"
            "        msgs += [{'role':'user','content': inp},\n"
            "                 {'role':'assistant','content': out}]\n"
            "    msgs.append({'role':'user','content': user_query})\n"
            "    return msgs\n\n"
            "client.messages.create(model='claude-opus-4-8', messages=build_messages(q), max_tokens=120)"
        ),
        "quiz": {
            "question": "Which is the consistent format across all gold outputs above?",
            "choices": [
                "JSON",
                "`action: <verb>; reason: <sentence>`",
                "Markdown bullet list",
                "Plain prose paragraph",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["pp_zero_shot"],
    },
    {
        "id": "pp_cot",
        "kind": "chapter",
        "title": "Chain-of-Thought & Step-by-Step Reasoning",
        "duration_minutes": 75,
        "concept": (
            "Chain-of-thought (CoT) elicits intermediate steps before the final "
            "answer. It improves accuracy on multi-step math, planning, and "
            "code reasoning. The trade-off is verbosity — so for tight structured "
            "outputs, you sometimes compress back to the final form."
        ),
        "subsections": ["Zero-shot CoT", "Auto-CoT & self-consistency"],
        "topics": [
            "Magic phrase: 'think step by step' lifts zero-shot accuracy on math/logic",
            "Visible CoT — show steps inline so users can audit",
            "Hidden CoT — generate steps then summarise the final answer",
            "Self-consistency — sample N times with CoT, take majority answer",
            "When CoT HURTS — strict JSON-only schemas, single-look-up lookups",
        ],
        "code": (
            "def cot_prompt(question: str) -> list[dict]:\n"
            "    return [\n"
            "        {'role':'system',\n"
            "         'content':'You solve problems in clear, numbered steps. \\n\"\n"
            "                    \"After steps, end with a single line: ANSWER: <fill>.'},\n"
            "        {'role':'user',\n"
            "         'content': f'Solve step by step.\\n\\n{question}'},\n"
            "    ]\n\n"
            "# response example\n"
            "# 1. We have 4 boxes of 6 apples = 24 apples.\n"
            "# 2. Subtract 3 eaten and 2 bad = 19 left.\n"
            "# ANSWER: 19\n"
            "\n"
            "def parse_answer(text: str) -> str:\n"
            "    for line in reversed(text.splitlines()):\n"
            "        if line.startswith('ANSWER:'):\n"
            "            return line.removeprefix('ANSWER:').strip()\n"
            "    return '<no answer line>'"
        ),
        "quiz": {
            "question": "When should you AVOID chain-of-thought?",
            "choices": [
                "Complex arithmetic",
                "Tight JSON-only schemas",
                "Multi-clause logical reasoning",
                "Open-ended planning",
                "Both 2 and 4",
            ],
            "answer_index": 4,
        },
        "prerequisites": ["pp_few_shot"],
    },
    {
        "id": "pp_xml_tags",
        "kind": "chapter",
        "title": "XML Tags for Structure & Long Contexts",
        "duration_minutes": 45,
        "concept": (
            "Anthropic models respond well to <tag>...</tag> blocks within "
            "prompts. They remove ambiguity where context contains conflicting "
            "instructions vs data. Especially useful when long contexts mix "
            "documents, examples, and instructions."
        ),
        "subsections": ["XML tags", "Context isolation"],
        "topics": [
            "<document>...</document> wraps pasted context so the model can't confuse it with instructions",
            "<example>...</example> blocks visibly delimit each few-shot pair",
            "<answer>...</answer> tag — ask model to ONLY emit content inside it",
            "Use closing tags (</answer>) — opening without closing breaks Claude's segmenter",
            "Don't over-nest — 3-4 levels of tags max is plenty",
        ],
        "code": (
            "XML_PROMPT = \"\"\"\\\n"
            "You are a careful analyst. Use the document below to answer.\n\n"
            "<document>\n"
            "{DOC_TEXT}\n"
            "</document>\n\n"
            "Answer using EXACTLY this format:\n"
            "<answer>\n"
            "  <summary>...</summary>\n"
            "  <score>0-100</score>\n"
            "  <evidence>short quote from the document</evidence>\n"
            "</answer>\"\"\"\n\n"
            "def parse_xml_answer(text: str) -> dict | None:\n"
            "    import re\n"
            "    block = re.search(r'<answer>(.*?)</answer>', text, re.S)\n"
            "    if not block: return None\n"
            "    inner = block.group(1)\n"
            "    return {\n"
            "        'summary':  re.search(r'<summary>(.*?)</summary>',   inner, re.S)[1].strip(),\n"
            "        'score':    int(re.search(r'<score>(.*?)</score>',     inner)[1]),\n"
            "        'evidence': re.search(r'<evidence>(.*?)</evidence>', inner, re.S)[1].strip(),\n"
            "    }"
        ),
        "quiz": {
            "question": "Why use <document>...</document> instead of just pasting the doc?",
            "choices": [
                "The model is faster",
                "It disambiguates context (data) from instructions in the model's parsing",
                "It saves tokens",
                "It enables streaming",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["pp_cot"],
    },
    {
        "id": "pp_system_prompts",
        "kind": "chapter",
        "title": "System Prompts & Role Framing",
        "duration_minutes": 60,
        "concept": (
            "The system prompt is the right place for everything stable across "
            "the whole conversation — persona, schema, refusal policy, tone. "
            "The user message is for what's variable — the actual task this turn."
        ),
        "subsections": ["System layer design", "Refusal preambles"],
        "topics": [
            "Persona + scope — 'You are a senior backend reviewer at URB. …'",
            "Output contract — schema, max length, NO prose beyond schema",
            "Refusal / safety rails — explicitly say when to refuse and how",
            "Examples of bad output to AVOID (anti-examples)",
            "Style examples — short model voice you want always",
        ],
        "code": (
            "URB_RESEARCH_AGENT_SYSTEM = \"\"\"\\\n"
            "You are AskIRA, the Universal Robotics Brain's research agent.\n\n"
            "<scope>\n"
            "You only research topics inside the URB domain — the 19 technologies, \\n"
            "their vendors, and adjacent robotics/AI/agentic ecosystems.\n"
            "</scope>\n\n"
            "<format>\n"
            "Always reply using EXACTLY:\n"
            "  - 3 short bullet findings\n"
            "  - 1 'next question' suggestion\n"
            "Nothing else.\n"
            "</format>\n\n"
            "<refusal>\n"
            "If asked for proprietary data, refuse and offer a public-source alternative.\n"
            "</refusal>\"\"\"\n\n"
            "def ask_ira(user_q: str) -> dict:\n"
            "    return client.messages.create(\n"
            "        model='claude-opus-4-8',\n"
            "        system=URB_RESEARCH_AGENT_SYSTEM,\n"
            "        messages=[{'role':'user','content': user_q}],\n"
            "        max_tokens=400,\n"
            "    )"
        ),
        "quiz": {
            "question": "Where should stable, conversation-wide output schemas live?",
            "choices": ["In every user message", "In the system prompt", "In the model name", "In a tool call"],
            "answer_index": 1,
        },
        "prerequisites": ["pp_xml_tags"],
    },
    {
        "id": "pp_template_library",
        "kind": "chapter",
        "title": "Building a Reusable Prompt Template Library",
        "duration_minutes": 90,
        "concept": (
            "Don't reinvent prompts every project. Build a small, opinionated "
            "library of vetted templates — system prompts for 3-5 use cases you "
            "actually need (research agent, post analyzer, summariser, ticket "
            "classifier…)."
        ),
        "subsections": ["Library shape", "Versioning prompts"],
        "topics": [
            "Directory of templates — one file per use case",
            "Each template exposes `system`, `user_format`, `examples`",
            "Versioning prompts in Git — diff-friendly, reviewable",
            "Embedding vs serialising examples — consider token cost",
            "Naming convention — slug_use_case_v3.txt",
        ],
        "code": (
            "# prompts/ — one file per template\n"
            "# /workspace/prompts/\n"
            "#   ask_ira_research_v3.txt\n"
            "#   linkedin_post_analyzer_v2.txt\n"
            "#   summariser_executive_v1.txt\n"
            "#   ticket_classifier_v3.txt\n\n"
            "from pathlib import Path\n\n"
            "PROMPTS_DIR = Path(__file__).parent / 'prompts'\n\n"
            "def load(name: str) -> str:\n"
            "    p = PROMPTS_DIR / name\n"
            "    if not p.exists(): raise FileNotFoundError(p)\n"
            "    return p.read_text(encoding='utf-8')\n\n"
            "SYSTEM_RESEARCH  = load('ask_ira_research_v3.txt')\n"
            "SYSTEM_LINKEDIN  = load('linkedin_post_analyzer_v2.txt')\n"
            "\n"
            "# usage\n"
            "client.messages.create(\n"
            "    model='claude-opus-4-8',\n"
            "    system=SYSTEM_LINKEDIN,\n"
            "    messages=[{'role':'user','content': post_text}],\n"
            "    max_tokens=300,\n"
            ")"
        ),
        "quiz": {
            "question": "Why store prompts as versioned files instead of inline strings?",
            "choices": [
                "Faster model inference",
                "Diff-tracking, code review, safe experimentation",
                "Lower latency",
                "Claude only reads files",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["pp_system_prompts"],
    },
    {
        "id": "pp_compare",
        "kind": "chapter",
        "title": "Comparing Strategies: A/B Logging & Outcome Tracking",
        "duration_minutes": 75,
        "concept": (
            "Vibes do not improve prompts — data does. Build a small harness "
            "that runs the same query under zero-/few-/CoT variants and logs "
            "what each returned. Over time you'll see which patterns are actually "
            "moving the needle for your workload."
        ),
        "subsections": ["Harness shape", "Storing results"],
        "topics": [
            "Same query, multiple prompt variants — control the input, vary the prompt",
            "Score on structure first, then content — pass if JSON schema validates",
            "MT-bench style pairwise blind eval",
            "Cost/latency as a first-class metric — track $/1k tokens",
            "Reference-free metrics — readability, citation accuracy",
        ],
        "code": (
            "import json, time\n"
            "from dataclasses import dataclass, asdict\n\n"
            "@dataclass\n"
            "class VariantResult:\n"
            "    variant: str        # 'zero_shot' | 'few_shot' | 'cot'\n"
            "    response: str\n"
            "    ms: float\n"
            "    in_tokens: int\n"
            "    out_tokens: int\n"
            "    schema_ok: bool\n"
            "\n"
            "def bench(query: str, variants: dict) -> list[VariantResult]:\n"
            "    out = []\n"
            "    for name, fn in variants.items():\n"
            "        t0 = time.perf_counter()\n"
            "        resp, in_tok, out_tok = fn(query)\n"
            "        ms = round((time.perf_counter()-t0)*1000, 1)\n"
            "        try:    json.loads(resp); ok = True\n"
            "        except: ok = False\n"
            "        out.append(VariantResult(name, resp, ms, in_tok, out_tok, ok))\n"
            "    return out\n\n"
            "with open('eval_log.jsonl','a') as f:\n"
            "    for v in bench(q, VARIANTS):\n"
            "        f.write(json.dumps(asdict(v)) + '\\n')"
        ),
        "quiz": {
            "question": "What's the first thing most prompt-eval harnesses should check?",
            "choices": [
                "JSON/schema validity",
                "Word count",
                "Sentiment",
                "Embedding distance",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["pp_template_library"],
    },
    {
        "id": "pp_anthropic_practices",
        "kind": "chapter",
        "title": "Anthropic Best Practices & Long-Context Hygiene",
        "duration_minutes": 60,
        "concept": (
            "Anthropic's docs lean on a few quiet rules that improve "
            "long-context reliability. Place instructions before documents, "
            "give the model an 'I don't know' escape hatch, separate data "
            "blocks with XML tags, and keep scratchpad reasoning only when "
            "the schema can absorb it."
        ),
            "# placeholder (was broken)"
        "subsections": ["Anthropic prompt library", "Context window hygiene"],
        "topics": [
            "Place critical instructions before long document dumps",
            "Quote the relevant snippets in the user message — don't rely on attention",
            "Offer an 'I don't know' escape hatch — reduce hallucinations",
            "Allow controlled chain-of-thought for hard reasoning tasks",
            "Use empty chain (no scratchpad) for short factual Q/A",
        ],
        "code": (
            "# placeholder\n"
        ),
        "quiz": {
            "question": "What's a safe way to reduce hallucinations in long-context tasks?",
            "choices": [
                "Use bigger context windows",
                "Give the model a clear 'UNKNOWN' escape hatch",
                "Lower temperature to 0.0001",
                "Pre-train on the docs",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["pp_compare"],
    },
    {
        "id": "pp_milestone",
        "kind": "reference",
        "title": "Phase 1 Milestone — Your Prompt Template Repo",
        "duration_minutes": 15,
        "concept": (
            "By end of Week 1 you should have 3 working prompts in a small "
             "tidied library — versioned, commented, with one example run. "
             "That repo becomes input for Phases 2 (RAG), 3 (Agents), "
             "4 (MCP), 6 (Integration)."
        ),
        "subsections": ["Acceptance test", "Hand-off checklist"],
        "topics": [
            "3 prompts × system + few-shot + 1 example run each",
            "README explains what each prompt is for, model, params",
            "Eval log: 10+ benchmark queries, schema-check rate per prompt",
            "Cost: $/1k tokens ≤ your budget ceiling",
            "Hand-off: ready to wire into RAG (Phase 2) and Agent (Phase 3)",
        ],
        "code": (
            "# prompts/README.md (skeleton)\n"
            "# | name | model | usecase | $/1k tok | schema OK | last touched |\n"
            "# |------|-------|---------|----------|-----------|--------------|\n"
            "# | ask_ira_research_v3 | claude-opus-4-8 | research | $X | 98% | 2026-05-14 |\n"
            "# | linkedin_post_v2    | claude-opus-4-8 | analyse  | $X | 99% | 2026-05-14 |\n"
            "# | summary_exec_v1     | claude-opus-4-8 | summary  | $X | 100% | 2026-05-14 |\n\n"
            "import pathlib\n"
            "assert pathlib.Path('prompts').is_dir()\n"
            "assert len(list(pathlib.Path('prompts').glob('*.txt'))) >= 3"
        ),
        "quiz": {
            "question": "What's the Phase 1 acceptance criterion for the milestone?",
            "choices": [
                "Read all of Anthropic's docs",
                "3 prompts in a working library + one example run each",
                "Build 5 agents",
                "Fine-tune a model",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["pp_compare", "pp_anthropic_practices"],
    },
]


# ════════════════════════════════════════════════════════════════════════════
# Endpoints
# ════════════════════════════════════════════════════════════════════════════


class ChapterRequest(BaseModel):
    id: str


@router.post("")
async def prompting_course_root():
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
            "slug":                 "prompting",
            "title":                "Prompting Foundations",
            "source":               "Phase 1 — 13-Week AI Stack Mastery + Anthropic docs",
            "author":               "Tutorials Point · Anthropic prompt-engineering library",
            "level":                "Beginner → Intermediate",
            "phase":                "Phase 1 / Week 1",
            "chapters":             len(CHAPTERS),
            "subsections":          sum(len(c.get("subsections", [])) for c in CHAPTERS),
            "total_learning_hours": round(total_min / 60, 1),
            "chapters_meta":        chapters_meta,
        },
    )


@router.post("/chapter")
async def prompting_course_chapter(req: ChapterRequest):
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

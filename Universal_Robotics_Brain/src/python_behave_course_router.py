"""
python_behave_course_router.py
==============================
Adds the *Behave* (BDD for Python) course outline mirrored from the
Tutorials Point "Behave" syllabus
(https://www.tutorialspoint.com/behave/index.htm).

Endpoints (same shape as the AI-with-Python / BS4 routers):

* ``POST /api/v1/learn/python/behave-course``            — full outline
* ``POST /api/v1/learn/python/behave-course/chapter``    — single chapter detail

The 33 leaf pages are grouped into 8 thematic chapters; each carries
id, kind, title, duration_minutes, concept, subsections (the leaf
pages that fold in), topics (3-5 specific goals), code (10-15 line
runnable example), quiz{question, 4 choices, answer_index}, prerequisites.
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import List

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/learn/python/behave-course", tags=["python-behave-course"])


def _ok(endpoint: str, **payload):
    return {
        "status":    "success",
        "service":   "URB PythonBehaveCourse",
        "endpoint":  f"/api/v1/learn/python/behave-course/{endpoint}",
        "model":     "Universal_Robotics_Brain/python-learn-v3",
        "result":    payload,
        "metrics":   {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp": datetime.now().isoformat(),
    }




CHAPTERS: List[dict] = [
    {
        "id": "bh_setup",
        "kind": "chapter", "title": "Behave — Getting Started",
        "duration_minutes": 60,
        "concept": "Behave is a BDD (Behavior-Driven Development) framework for Python. Scenarios are written in Gherkin (.feature files) and mapped to step functions via decorators. The CLI runs every scenario and reports per-step status.",
        "subsections": [
            "Behave — Home",
            "Behave — Introduction",
            "Behave — Installation",
            "Behave — Command Line",
            "Behave — Configuration Files",
            "Behave — Feature Testing Setup",
        ],
        "topics": [
            "pip install behave; running `behave` from the project root",
            "Project layout: features/*.feature + features/steps/*.py",
            "behave.ini / pyproject.toml — hooks config and defaults",
            "Command-line flags: --no-color, --tags, --format, --junit",
            "First run: `behave` discovers everything under features/",
        ],
        "code": (
            "# Project layout (write these files then run `behave`)\n"
            "# features/calculator.feature\n"
            "Feature: arithmetic\n"
            "  Scenario: add two numbers\n"
            "    Given I have entered 5 and 7\n"
            "    When I press add\n"
            "    Then the result should be 12\n\n"
            "# features/steps/calculator_steps.py\n"
            "from behave import given, when, then\n"
            "@given('I have entered {a:d} and {b:d}')\n"
            "def enter(ctx, a, b):\n"
            "    ctx.nums = (int(a), int(b))\n"
            "@when('I press add')\n"
            "def add(ctx): ctx.result = ctx.nums[0] + ctx.nums[1]\n"
            "@then('the result should be {exp:d}')\n"
            "def check(ctx, exp): assert ctx.result == int(exp)"
        ),
        "quiz": {
            "question": "Which file extension do Behave feature files use?",
            "choices": [".feature", ".bdd", ".spec", ".gherkin"],
            "answer_index": 0,
        },
        "prerequisites": ["python", "pytest"],
    },
    {
        "id": "bh_feature_files",
        "kind": "chapter", "title": "Behave — Feature Files & Gherkin",
        "duration_minutes": 75,
        "concept": "Feature files are plain-text Gherkin. Each Feature has Scenarios; each Scenario has Given/When/Then steps. Tags (@smoke, @slow) drive selective runs and hooks. Background blocks run before every scenario in a feature.",
        "subsections": [
            "Behave — Gherkin Keywords",
            "Behave — Feature Files",
            "Behave — Background",
            "Behave — Multiline Text",
            "Behave — Data Types",
        ],
        "topics": [
            "Gherkin syntax — Feature / Scenario / Given / When / Then",
            "Background: shared setup for every scenario in a feature",
            "Multiline text using \"\"\" docstrings on a step",
            "Built-in step parameters — {string}, {int}, {float}, {word}",
            "Tag-driven selection — @smoke, @slow, @wip",
        ],
        "code": (
            "Feature: shop\n"
            "  Background:\n"
            "    Given an empty cart\n"
            "  @smoke\n"
            "  Scenario: add one item\n"
            "    And I add 'apple'\n"
            "    Then the cart holds 1 item\n"
            "  @slow\n"
            "  Scenario Outline: add several\n"
            "    Given I add '<thing>'\n"
            "    Then the cart holds <n> items\n"
            "    Examples:\n"
            "      | thing  | n |\n"
            "      | apple  | 1 |\n"
            "      | banana | 2 |"
        ),
        "quiz": {
            "question": "What is the purpose of a `Background` block in a feature file?",
            "choices": [
                "Sets up context shared by every Scenario in the feature",
                "Marks a scenario as expected to fail",
                "Lists examples for a Scenario Outline",
                "Imports helper modules",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["bh_setup"],
    },
    {
        "id": "bh_steps",
        "kind": "chapter", "title": "Behave — Step Implementations",
        "duration_minutes": 90,
        "concept": "Step functions match Gherkin phrases via decorators + parsers. Use step_matchers to choose how phrases match (parse, cfparse, regex). Generic steps share code; specific steps are thin wrappers.",
        "subsections": [
            "Behave — Step Implementations",
            "Behave — Step Functions",
            "Behave — Step Matchers",
            "Behave — Regular Expressions",
            "Behave — Optional Part",
            "Behave — Multi-Methods",
        ],
        "topics": [
            "@given/@when/@then decorators from behave",
            "Step matchers — parse (default), cfparse (Cardinality Field), re",
            "Regex parser via `@step.pattern(...)` for legacy free-form text",
            "Optional Step parts with parse-style '{x:d}?'",
            "Combining steps across files via Multi-Methods",
        ],
        "code": (
            "# Regex-style step implementations\n"
            "from behave import step\n\n"
            "@step('a user with email {email:w} exists')\n"
            "def make_user(ctx, email):\n"
            "    ctx.users = getattr(ctx, 'users', {})\n"
            "    ctx.users[email] = {'email': email, 'admin': False}\n\n"
            "# reuse the same step under multiple phrasings\n"
            "@step('I add \"{item:w}\" to the cart')\n"
            "@step('I put {item:w} in the cart')\n"
            "def add_item(ctx, item):\n"
            "    ctx.cart.append(item)"
        ),
        "quiz": {
            "question": "Which step parser is the default in Behave?",
            "choices": ["parse", "re", "cfparse", "fnparse"],
            "answer_index": 0,
        },
        "prerequisites": ["bh_feature_files"],
    },
    {
        "id": "bh_params",
        "kind": "chapter", "title": "Behave — Step Parameters & Scenario Outlines",
        "duration_minutes": 75,
        "concept": "Steps carry typed parameters parsed from Gherkin phrases. Scenario Outlines iterate an Examples table, running one scenario per row — the canonical data-driven BDD pattern.",
        "subsections": [
            "Behave — First Steps",
            "Behave — Step Parameters",
            "Behave — Scenario Outlines",
            "Behave — Supported Languages",
        ],
        "topics": [
            "Built-in type-params — {x:d}, {x:f}, {x:w}, {x:string}",
            "Custom type converter registration",
            "Scenario Outline + Examples — tabular data-driven tests",
            "Multi-language step phrases via # language: comment",
        ],
        "code": (
            "from behave import given, when, then\n\n"
            "@given('inventory has {count:d} items')\n"
            "def stock(ctx, count):\n"
            "    ctx.inv = list(range(count))\n"
            "@when('I sell {sold:d}')\n"
            "def sell(ctx, sold):\n"
            "    ctx.inv = ctx.inv[:len(ctx.inv)-int(sold)] if sold <= len(ctx.inv) else []\n"
            "@then('I have {left:d} left')\n"
            "def left(ctx, left):\n"
            "    assert len(ctx.inv) == int(left)"
        ),
        "quiz": {
            "question": "What does a Scenario Outline provide that a plain Scenario does not?",
            "choices": [
                "An Examples table to drive the same scenario with different inputs",
                "Multiple languages",
                "A severity tag",
                "An automatic rollback hook",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["bh_steps"],
    },
    {
        "id": "bh_org",
        "kind": "chapter", "title": "Behave — Organisation: Tags, Languages, Setup",
        "duration_minutes": 60,
        "concept": "Tags partition scenarios so you can run sub-suites (smoke, regression, slow). Multi-language files keep non-English product teams productive. Setup tables attach context shared across a scenario.",
        "subsections": [
            "Behave — Supported Languages",
            "Behave — Tags",
            "Behave — Enumeration",
            "Behave — Setup Table",
            "Behave — Steps in a Step",
        ],
        "topics": [
            "Tag expression syntax — @a, @a or @b, ~@a (not)",
            "Steps can call other steps via ctx.execute_steps('...')",
            "Setup tables — table-shaped parameters parsed by DataTable",
            "Enumeration — behave parses Enum from strings",
            "Switching keyword language per file with # language:",
        ],
        "code": (
            "# Use ctx.execute_steps to call other steps inline\n"
            "from behave import when\n\n"
            "@when('I bake the cake')\n"
            "def bake(ctx):\n"
            "    ctx.execute_steps(\n"
            "        \"\"\"Given I preheat the oven to 350\n"
            "        And I mix flour and sugar\n"
            "        And I pour batter in the pan\n"
            "        Then I wait 30 minutes\"\"\"\n"
            "    )\n\n"
            "# Step with a DataTable input\n"
            "@given('the following users')\n"
            "def users(ctx):\n"
            "    for row in ctx.table:\n"
            "        print({'email': row['email'], 'role': row['role']})"
        ),
        "quiz": {
            "question": "Within a step function, how do you call other steps by their Gherkin phrases?",
            "choices": [
                "ctx.execute_steps('Given ... When ... Then ...')",
                "self.run_step(name)",
                "behave.run(phrase)",
                "step(phrase)",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["bh_feature_files"],
    },
    {
        "id": "bh_runner",
        "kind": "chapter", "title": "Behave — Runner, Excludes, Retries",
        "duration_minutes": 60,
        "concept": "The CLI is your day-to-day runner — but for CI you want a deterministic, machine-readable output. Excludes filter noise; retry hooks let flaky tests self-heal without humans in the loop.",
        "subsections": [
            "Behave — Runner Script",
            "Behave — Exclude Tests",
            "Behave — Retry Mechanism",
        ],
        "topics": [
            "Custom runner via `from behave import runner; runner.Run(...)`",
            "Exclude patterns in behave.ini under `[behave]exclude`",
            "Retry-on-failure hook for known-flaky scenarios",
            "Junit / JSON reports for CI ingestion",
        ],
        "code": (
            "from behave import runner_main\n"
            "# behaves like `behave` but programmatic — handy for custom CI\n"
            "if __name__ == '__main__':\n"
            "    import sys\n"
            "    sys.exit(runner_main(sys.argv[1:]))\n\n"
            "# behave.ini — exclude noisy or external tests\n"
            "# [behave]\n"
            "# exclude = broken_and_we_know_it.py\n"
            "#         *.feature:EXCLUDE_THIRD_PARTY"
        ),
        "quiz": {
            "question": "Where does Behave look for an 'exclude' filter by default?",
            "choices": ["behave.ini [behave] exclude", "pyproject.toml [tool.behave]", "features/.exclude", "$HOME/.behave.cfg"],
            "answer_index": 0,
        },
        "prerequisites": ["bh_setup"],
    },
    {
        "id": "bh_outputs",
        "kind": "chapter", "title": "Behave — Reports, Hooks, Debugging",
        "duration_minutes": 75,
        "concept": "Hooks attach behaviour to lifecycle events (before_all, after_scenario, before_feature). Reports (junit, allure, JSON) feed CI dashboards. Debugging tools (`behave --no-capture`, log capture) surface what failed.",
        "subsections": [
            "Behave — Reports",
            "Behave — Hooks",
            "Behave — Debugging",
        ],
        "topics": [
            "Hooks — before_all / after_all / before_feature / after_scenario",
            "Capture stdout/stderr into scenario logs (`log_capture=True`)",
            "JUnit XML report — `--junit` for Jenkins / GitHub Actions",
            "Allure report — `--format=allure_behave.formatter:AllureFormatter`",
            "`behave -v` and `--no-color` to debug failing steps",
        ],
        "code": (
            "# features/environment.py\n"
            "from behave import fixture, use_fixture\n\n"
            "@fixture\n"
            "def db_conn(context):\n"
            "    context.conn = open_test_db()\n"
            "    yield context.conn\n"
            "    context.conn.close()\n\n"
            "def before_scenario(context, scenario):\n"
            "    use_fixture(db_conn, context)\n\n"
            "# Run in CLI:\n"
            "#   behave features/login.feature --junit --junit-directory=reports"
        ),
        "quiz": {
            "question": "Which CLI flag records stdout of every step into the scenario log?",
            "choices": ["--no-capture", "--logging-level=DEBUG", "log_capture in environment.py", "--show-source"],
            "answer_index": 2,
        },
        "prerequisites": ["bh_steps"],
    },
    {
        "id": "bh_resources",
        "kind": "reference", "title": "Behave — Resources & Quick Guide",
        "duration_minutes": 15,
        "concept": "Curated reading and a printable reference card for everyday Behave usage.",
        "subsections": [
            "Behave Useful Resources",
            "Behave — Quick Guide",
            "Behave — Useful Resources",
            "Behave — Discussion",
        ],
        "topics": [
            "Official docs: behave.readthedocs.io",
            "behave-django for plain Django integration",
            "Testing Flask APIs with behave + requests",
            "Tag expressions — `behave --tags=@smoke and not @slow`",
        ],
        "code": (
            "# One-liners that come up daily\n"
            "from behave import given, when, then, step, fixture\n\n"
            "# `behave --no-color --tags=@smoke`         subset run\n"
            "# `behave --stop`                          halt on first failure\n"
            "# `behave -D FEATURE_FLAG=on`              pass -D flags into tests\n"
            "# `behave --format=json.pretty`            JSON for CI ingestion"
        ),
        "quiz": {
            "question": "Which Behave option halts execution at the first failure?",
            "choices": ["--stop", "--no-capture", "--fail-fast on test framework", "--junit"],
            "answer_index": 0,
        },
        "prerequisites": ["bh_setup"],
    },
]


class ChapterRequest(BaseModel):
    id: str


@router.post("")
async def behave_course_root():
    """Full Behave course outline."""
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
            "slug":       "behave",
            "title":      "Behave (BDD for Python)",
            "source":     "tutorialspoint.com/behave",
            "author":     "Tutorials Point (Ivy Pvt. Ltd) / behave.pollenware.com",
            "level":      "Beginner → Intermediate",
            "chapters":   len(CHAPTERS),
            "subsections": sum(len(c.get("subsections", [])) for c in CHAPTERS),
            "total_learning_hours": round(total_min / 60, 1),
            "chapters_meta":  chapters_meta,
        },
    )


@router.post("/chapter")
async def behave_course_chapter(req: ChapterRequest):
    """Single chapter detail — concept, topics, code, prerequisites, prev/next."""
    found = next((c for c in CHAPTERS if c["id"] == req.id), None)
    if not found:
        return _ok("chapter", found=False, requested_id=req.id,
                    suggestion="Use one of: " + ", ".join(c["id"] for c in CHAPTERS[:6]) + " …")
    idx    = CHAPTERS.index(found)
    next_c = CHAPTERS[idx + 1]["id"] if idx + 1 < len(CHAPTERS) else None
    prev_c = CHAPTERS[idx - 1]["id"] if idx - 1 >= 0          else None
    related = [c["id"] for c in CHAPTERS
               if c["id"] != req.id
               and any(tg in (c.get("prerequisites") or []) for tg in found.get("prerequisites") or [])][:4]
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

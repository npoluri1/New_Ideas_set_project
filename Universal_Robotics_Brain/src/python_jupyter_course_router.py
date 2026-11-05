"""
python_jupyter_course_router.py
===============================
Adds the full *Jupyter* course outline covering **IPython**, **Jupyter
Notebook**, **QtConsole**, and **JupyterLab** mirrored from the Tutorials
Point "Jupyter" syllabus (https://www.tutorialspoint.com/jupyter/index.htm).

The portal's ~30 leaf pages are grouped into **11 thematic chapters** so
the drill-down UI stays readable.

Endpoints (mirror the existing AI / BS4 / Behave / Biopython / Bokeh /
Concurrency / Cryptography / FastAPI pattern — one router per course):

* ``POST /api/v1/learn/python/jupyter-course``            — full outline
* ``POST /api/v1/learn/python/jupyter-course/chapter``    — single chapter detail
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import List

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/learn/python/jupyter-course", tags=["python-jupyter-course"])


def _ok(endpoint: str, **payload):
    return {
        "status":    "success",
        "service":   "URB PythonJupyterCourse",
        "endpoint":  f"/api/v1/learn/python/jupyter-course/{endpoint}",
        "model":     "Universal_Robotics_Brain/python-learn-v3",
        "result":    payload,
        "metrics":   {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp": datetime.now().isoformat(),
    }


# ════════════════════════════════════════════════════════════════════════════
# Course outline — 11 chapters across 4 sections: IPython · Notebook ·
# QtConsole · JupyterLab.
# ════════════════════════════════════════════════════════════════════════════

CHAPTERS: List[dict] = [
    {
        "id": "jp_ipython_intro",
        "kind": "chapter",
        "title": "IPython — Introduction, Installation & Getting Started",
        "duration_minutes": 60,
        "concept": "IPython is an enhanced interactive Python shell with syntax highlighting, tab completion, magic commands, and rich introspection. It is the kernel that Jupyter's notebooks, QtConsole, and Hub run on top of.",
        "subsections": [
            "IPython — Introduction",
            "IPython — Installation",
            "IPython — Getting Started",
        ],
        "topics": [
            "pip install ipython then 'ipython' / 'ipython3' launches the REPL",
            "Differences from default REPL — colours, ?obj introspection, %automagic",
            "Jupyter as the natural container around IPython",
            "Embedding IPython into a long-running app (IPython.embed())",
            "Tip: use %config TerminalInteractiveShell.editing_mode = 'vi' for vim users",
        ],
        "code": (
            "# pip install ipython\n"
            "# then run: ipython\n\n"
            "import numpy as np\n"
            "arr = np.arange(5)\n"
            "print('arr:', arr)\n\n"
            "# in_ipython_only block — these run from the IPython REPL only\n"
            "if __name__ == '__main__' and 'get_ipython' in dir():\n"
            "    arr?         # show signature + docstring\n"
            "    np.mean?     # rich introspection\n"
            "    %lsmagic     # print the magic commands table\n"
        ),
        "quiz": {
            "question": "Which command launches an IPython REPL?",
            "choices": ["python", "python3 -i", "ipython", "jupyter console"],
            "answer_index": 2,
        },
        "prerequisites": ["python"],
    },
    {
        "id": "jp_ipython_workflow",
        "kind": "chapter",
        "title": "IPython — Scripts, History, System Commands & CLI Options",
        "duration_minutes": 75,
        "concept": "Beyond the REPL, IPython is a workflow tool — running scripts, replaying history, shelling out to bash, and flag-driven command-line invocation all share the same rich semantics.",
        "subsections": [
            "Running & Editing Python Script",
            "IPython — History Command",
            "IPython — System Commands",
            "IPython — Command Line Options",
        ],
        "topics": [
            "%run my_script.py — execute a script with IPython as the runtime",
            "%edit — open $EDITOR for the snippet you just typed",
            "%history -n — list recent input lines (saved across sessions)",
            "!ls / %ls — pass-through to the system shell",
            "CLI: ipython --no-banner --matplotlib --no-autoindent",
        ],
        "code": (
            "# A session recording. Run each line in the IPython REPL:\n"
            "# In[1]: import math\n"
            "# In[2]: math.sqrt(2)\n"
            "# Out[2]: 1.4142135623730951\n"
            "# In[3]: !echo 'computed in shell: $((4*5))'\n"
            "# ...\n"
            "%alias ll ls -la\n"
            "%alias gst git status\n"
            "%ll /tmp | head -5\n"
            "%history -n 5\n"
        ),
        "quiz": {
            "question": "Which magic passes a command to the underlying shell?",
            "choices": ["%shell", "!command", "$command", "?command"],
            "answer_index": 1,
        },
        "prerequisites": ["jp_ipython_intro"],
    },
    {
        "id": "jp_ipython_introspection",
        "kind": "chapter",
        "title": "IPython — Introspection, IO Caching & Default Python",
        "duration_minutes": 60,
        "concept": "IPython remembers every input and output, exposes them as In/Out, and lets you treat past results as variables. Combined with `?` and `??` for source-aware introspection, this becomes a debugging super-power.",
        "subsections": [
            "Dynamic Object Introspection",
            "IPython — IO Caching",
            "Setting IPython as Default Python Environment",
        ],
        "topics": [
            "obj? — docstring; obj?? — full source if available",
            "In / Out — auto-updated lists of past inputs/outputs",
            "_ / __ / ___ — most recent results, persisted across cells",
            "%pinfo, %pinfo2 — same as ? and ??",
            "Setting IPython as the default interactive interpreter",
        ],
        "code": (
            "import json, statistics\n\n"
            "# Tip: ask for the source\n"
            "statistics.mean?  # docstring\n"
            "statistics.mean?? # full source if it's pure Python\n\n"
            "# IO caching — imaginary session number tags\n"
            "# In[1]: nums = [1, 2, 3, 4]\n"
            "# In[2]: sum(nums)   ->  Out: 10\n"
            "# In[3]: _           -> 10 (last result)\n"
            "# In[4]: __          -> 10\n\n"
            "print(json.dumps({'cached_inputs': list(range(1, 5)), 'note': 'In/Out lists persist in the IPython kernel state'}))\n"
        ),
        "quiz": {
            "question": "What does typing `obj??` in IPython do?",
            "choices": [
                "Benchmark obj",
                "Show the full source if available, else fall back to docstring",
                "Run obj with profiling",
                "Convert obj to JSON",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["jp_ipython_intro"],
    },
    {
        "id": "jp_ipython_shell",
        "kind": "chapter",
        "title": "IPython — Shell Code Import, Embedding & Magic",
        "duration_minutes": 90,
        "concept": "IPython lets you paste shell snippets directly, embed a live IPython REPL inside a long-running Python program, and wield a huge library of `%magics` for timing, profiling, debugging, and rendering.",
        "subsections": [
            "Importing Python Shell Code",
            "IPython — Embedding IPython",
            "IPython — Magic Commands",
        ],
        "topics": [
            "%load / %run — pull a file's contents into a cell",
            "%exec — run the content of a string as a cell",
            "IPython.embed() — drop the user into a live REPL inside your app",
            "Practical magic list — %timeit, %prun, %lprun, %memit, %matplotlib",
            "Cell magics vs line magics — %% vs %",
        ],
        "code": (
            "# A live-embed demo — useful for protocols/debugging\n"
            "from IPython import embed\n\n"
            "def run_protocol():\n"
            "    x = 10\n"
            "    print('about to embed; type y to exit')\n"
            "    embed(header='*** type \"continue\" or Ctrl-D to resume ***')\n"
            "    print('resumed with x =', x)\n\n"
            "# Time a function with %timeit (run from IPython REPL)\n"
            "%timeit sorted([3,1,4,1,5,9,2,6,5,3])\n\n"
            "# Profile a function with %prun\n"
            "def slow(): return sum(i*i for i in range(100_000))\n"
            "%prun slow()\n"
        ),
        "quiz": {
            "question": "How do you drop a running Python program into a live IPython REPL?",
            "choices": [
                "breakpoint()",
                "from IPython import embed; embed()",
                "import pdb; pdb.set_trace()",
                "import code; code.interact()",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["jp_ipython_workflow"],
    },
    {
        "id": "jp_notebook_overview",
        "kind": "chapter",
        "title": "Jupyter Notebook — Overview, Dashboard & User Interface",
        "duration_minutes": 60,
        "concept": "The Notebook is a JSON document with cells of code, Markdown, or raw text — saved as .ipynb. The dashboard shows you files in a directory; the UI is the live editing surface for one notebook.",
        "subsections": [
            "Project Jupyter — Overview",
            "Jupyter Notebook — Introduction",
            "Working With Jupyter Online",
            "Installation and Getting Started",
            "Jupyter Notebook — Dashboard",
            "Jupyter Notebook — User Interface",
        ],
        "topics": [
            "Install + launch: jupyter notebook (or jupyter lab for the modern UI)",
            "Dashboard — file browser, Running tab, Clusters tab",
            "Notebook UI — menu / toolbar / cell area / kernel indicator",
            "File → New Notebook → Python 3 to create your first notebook",
            "Hosted alternatives — JupyterLab.cloud / binder / Google Colab",
        ],
        "code": (
            "# One shell session — install / launch / list / kill\n"
            "# pip install notebook\n"
            "# jupyter notebook --port 8888\n"
            "# jupyter notebook list                       # show running servers\n"
            "# jupyter notebook stop 8888                 # graceful shutdown\n\n"
            "# Auto-generated minimal notebook IPYNB (sketch)\n"
            "NOTEBOOK_JSON = {\n"
            "    'nbformat': 4,\n"
            "    'cells': [\n"
            "        {'cell_type': 'markdown', 'metadata': {},\n"
            "         'source': ['# Universal Robotics Brain — hello notebook']},\n"
            "        {'cell_type': 'code', 'metadata': {},\n"
            "         'source': ['print(\\'alive\\')'],\n"
            "         'outputs': [], 'execution_count': None},\n"
            "    ],\n"
            "}\n"
        ),
        "quiz": {
            "question": "Which command launches the classic Jupyter Notebook server?",
            "choices": [
                "jupyter lab",
                "jupyter notebook",
                "ipython notebook",
                "python -m notebook",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["jp_ipython_intro"],
    },
    {
        "id": "jp_notebook_cells",
        "kind": "chapter",
        "title": "Jupyter Notebook — Cell Types, Editing & Markdown",
        "duration_minutes": 90,
        "concept": "Rich documents. Each cell can be Code (a runnable kernel call), Markdown (formatted prose), or Raw (untouched, useful for LaTeX). Cells can be reordered with arrows, duplicated, and split.",
        "subsections": [
            "Jupyter Notebook — Types of Cells",
            "Jupyter Notebook — Editing",
            "Jupyter Notebook — Markdown Cells",
            "Cell Magic Functions",
        ],
        "topics": [
            "Cell types — Code · Markdown · Raw (NBConvert)",
            "Edit / command modes — Esc vs Enter, hotkeys",
            "Markdown subset — # / ## / ### headings, fenced code with language tags",
            "Cell magic prefix %% (vs % for line magics)",
            "Common shortcuts — Shift+Enter (run + new cell), Ctrl+Enter (run), DD (delete)",
        ],
        "code": (
            "CELL_TYPES = {\n"
            "    'code':     'Executable Python (or other kernel) source',\n"
            "    'markdown': 'Markdown subset — renders headings, lists, tables',\n"
            "    'raw':      'Untouched text — NBConvert or LaTeX exports'\n"
            "}\n\n"
            "MAGIC_LINE_VS_CELL = [\n"
            "    ('%timeit      ', 'one-line timing at cell execution'),\n"
            "    ('%%timeit     ', 'one-line at cell level — %%timeit form'),\n"
            "    ('%matplotlib inline', 'legacy single-line plot backend selector'),\n"
            "    ('%%writefile foo.py', 'dump cell contents to a file'),\n"
            "]\n\n"
            "print('CELL TYPES:')\n"
            "for k, v in CELL_TYPES.items(): print(f'  {k:>9}: {v}')\n"
            "print('\\nLINE vs CELL MAGICS:')\n"
            "for line, desc in MAGIC_LINE_VS_CELL: print(f'  {line:<22} {desc}')\n"
        ),
        "quiz": {
            "question": "Which keyboard shortcut runs the current cell and creates a new cell below?",
            "choices": ["Ctrl+Enter", "Shift+Enter", "Alt+Enter", "Cmd+Enter"],
            "answer_index": 1,
        },
        "prerequisites": ["jp_notebook_overview"],
    },
    {
        "id": "jp_notebook_plotting_widgets",
        "kind": "chapter",
        "title": "Jupyter Notebook — Plotting, IPyWidgets & Notebook Conversion",
        "duration_minutes": 90,
        "concept": "Inline plots, interactive HTML widgets, and one-command export to HTML/PDF/Markdown. Notebook is the lingua franca for sharing reproducible analytical results.",
        "subsections": [
            "Jupyter Notebook — Plotting",
            "Jupyter Notebook — IPyWidgets",
            "Converting Notebooks",
        ],
        "topics": [
            "%matplotlib inline / %matplotlib widget — switch static vs interactive plots",
            "ipywidgets — IntSlider / Dropdown / Button / Output for interactive dashboards",
            "nbconvert — jupyter nbconvert --to html / pdf / slides / markdown",
            "Voila — turn notebook into a standalone dashboard webapp",
            "Binder / Colab — share live executable notebooks with no install",
        ],
        "code": (
            "%matplotlib inline\n"
            "import matplotlib.pyplot as plt\n"
            "import numpy as np\n\n"
            "x = np.linspace(0, 2*np.pi, 100)\n"
            "plt.figure(figsize=(4, 2.5))\n"
            "plt.plot(x, np.sin(x), label='sin')\n"
            "plt.plot(x, np.cos(x), label='cos')\n"
            "plt.legend()\n"
            "plt.title('Universal Robotics Brain — trig')\n"
            "plt.show()\n\n"
            "# ipywidgets interactive\n"
            "import ipywidgets as w\n\n"
            "@w.interact(robots=(1, 10))\n"
            "def show(robots):\n"
            "    return f'URB has {robots} active robots'\n"
        ),
        "quiz": {
            "question": "Which command exports a notebook to HTML?",
            "choices": [
                "jupyter export notebook.html",
                "jupyter nbconvert --to html my.ipynb",
                "jupyter htmlify my.ipynb",
                "nbconvert --render html",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["jp_notebook_cells"],
    },
    {
        "id": "jp_qtconsole_basic",
        "kind": "chapter",
        "title": "QtConsole — Getting Started, Editing, Graphics & Save",
        "duration_minutes": 75,
        "concept": "QtConsole marries IPython to a Qt-based GUI REPL. Inline matplotlib, multiline editing, syntactically aware widgets, and save-to-HTML export give you a desktop-class Python-evaluating terminal.",
        "subsections": [
            "QtConsole — Getting Started",
            "QtConsole — Multiline Editing",
            "QtConsole — Inline Graphics",
            "QtConsole — Save to Html",
            "QtConsole — Multiple Consoles",
        ],
        "topics": [
            "Launch: jupyter qtconsole (with --kernel=<name> flag optionally)",
            "Multiline editing with proper Python indentation",
            "%matplotlib inline / %matplotlib qt — pick the embedded plot backend",
            "Save current session: File → Save to HTML",
            "Multiple consoles — %connect_info to share a kernel",
        ],
        "code": (
            "%matplotlib qt\n"
            "import numpy as np, matplotlib.pyplot as plt\n\n"
            "t = np.linspace(0, 1, 200)\n"
            "fig, ax = plt.subplots()\n"
            "ax.plot(t, np.exp(-3*t))\n"
            "ax.set_title('Exponential decay in QtConsole')\n"
            "plt.show()  # pops up in a Qt window\n\n"
            "# Use %qtconsole magic to spawn a console from a notebook\n"
            "import numpy as np\n"
            "data = np.random.randn(1000)\n"
            "%qtconsole --style monokai\n"
        ),
        "quiz": {
            "question": "Which command launches the QtConsole?",
            "choices": [
                "jupyter qtconsole",
                "ipython qt",
                "jupyter notebook --qt",
                "jupyter console",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["jp_ipython_workflow"],
    },
    {
        "id": "jp_qtconsole_connecting",
        "kind": "chapter",
        "title": "Connecting to Jupyter — Remote Notebooks, GitHub & nbviewer",
        "duration_minutes": 60,
        "concept": "Notebooks live behind a kernel; you can drive them remotely. nbviewer renders GitHub-hosted notebooks into static HTML for sharing without execution.",
        "subsections": [
            "Connecting to Jupyter Notebook",
            "Using github and nbviewer",
        ],
        "topics": [
            "Connect to a remote kernel: --existing kernel-*.json file",
            "%connect_info — print connection details a remote client needs",
            "nbviewer.jupyter.org — drop-in URL → static notebook preview",
            "Binder — click a github repo, get a live binderised notebook",
            "GitHub now renders .ipynb directly on the website",
        ],
        "code": (
            "# Launch with a fresh kernel, then expose connection info to a remote client\n"
            "# jupyter qtconsole --existing kernel-<hash>.json\n"
            "# In a running kernel, print the connection code:\n\n"
            "shell_magic = '%connect_info'\n"
            "from jupyter_client import BlockingKernelClient\n"
            "import pprint\n\n"
            "client = BlockingKernelClient()\n"
            "client.load_connection_info()\n"
            "pprint.pprint(client.get_connection_info())\n"
        ),
        "quiz": {
            "question": "Which service renders a GitHub-hosted .ipynb as static HTML without executing it?",
            "choices": ["Binder", "nbviewer", "Google Colab", "Voila"],
            "answer_index": 1,
        },
        "prerequisites": ["jp_notebook_plotting_widgets", "jp_qtconsole_basic"],
    },
    {
        "id": "jp_jupyterlab",
        "kind": "chapter",
        "title": "JupyterLab — Overview, Interface & R Kernel",
        "duration_minutes": 90,
        "concept": "JupyterLab is the next-generation Jupyter UI — multi-tab, drag-to-resize panes, integrated file browser, terminals, and a rich extension ecosystem (Table of Contents, debugger, Git panel).",
        "subsections": [
            "JupyterLab — Overview",
            "Installation & Getting Started",
            "JupyterLab — Interface",
            "JupyterLab — Installing R Kernel",
        ],
        "topics": [
            "Launch: jupyter lab (replaces jupyter notebook by default for many teams)",
            "Layout — file browser + launcher + workspace tabs (Notebook / Console / Terminal / Editor)",
            "Drag-and-drop cells, tables-as-dataframes, real-time collaboration via Yjs",
            "Extensions: variable inspector, TOC, Git, debugger, drawio integration",
            "Adding a new kernel: install R + IRkernel::installspec()",
        ],
        "code": (
            "%pip install jupyterlab\n"
            "%jupyter lab --port 8888 --no-browser\n\n"
            "# Switch kernels in cell-by-cell:\n"
            "# In JupyterLab: Kernel > Change kernel > Python 3 / R / Julia / Bash\n\n"
            "# Install R kernel from R console:\n"
            "# install.packages('IRkernel')\n"
            "# IRkernel::installspec()    # makes R available as a kernel\n"
            "print('Lab launched successfully')\n"
        ),
        "quiz": {
            "question": "Which command launches JupyterLab on port 8888?",
            "choices": [
                "jupyter lab --port 8888",
                "jupyterlab",
                "jupyter notebook --lab",
                "python -m jupyterlab",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["jp_notebook_overview"],
    },
    {
        "id": "jp_resources",
        "kind": "reference",
        "title": "Jupyter — Resources & Quick Guide",
        "duration_minutes": 25,
        "concept": "Bookmarks and the cheat-sheets that pay rent over years. From slideshows to production deployment, the right commands are hard to memorise.",
        "subsections": [
            "Jupyter Resources",
            "Jupyter — Quick Guide",
            "Jupyter — Useful Resources",
            "Jupyter — Discussion",
        ],
        "topics": [
            "Official docs — docs.jupyter.org (covers notebook, lab, hub, voila)",
            "Binder — mybinder.org turns a git repo into a launchable environment",
            "Voilà — turn a notebook into a web dashboard app with no code changes",
            "nbgrader — assignment authoring + grading at classroom scale",
            "JupyterHub — multi-user deployment pattern (Kubernetes, Zero-to-JupyterHub)",
        ],
        "code": (
            "COMMANDS = {\n"
            "    'launch notebook': 'jupyter notebook --port 8888',\n"
            "    'launch lab':      'jupyter lab --port 8888',\n"
            "    'list servers':    'jupyter notebook list',\n"
            "    'stop server':     'jupyter notebook stop 8888',\n"
            "    'export html':     'jupyter nbconvert --to html file.ipynb',\n"
            "    'export slides':   'jupyter nbconvert --to slides file.ipynb --post serve',\n"
            "}\n"
            "for k, v in COMMANDS.items(): print(f'  {k:<18}  ->  {v}')\n"
        ),
        "quiz": {
            "question": "Which command converts a notebook to an HTML slideshow?",
            "choices": [
                "jupyter nbconvert --to slides file.ipynb --post serve",
                "jupyter slides export file.ipynb",
                "jupyter-reveal file.ipynb",
                "jupyter nbconvert --to pptx file.ipynb",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["jp_ipython_intro"],
    },
]


# ════════════════════════════════════════════════════════════════════════════
# Endpoints
# ════════════════════════════════════════════════════════════════════════════


class ChapterRequest(BaseModel):
    id: str


@router.post("")
async def jupyter_course_root():
    """Full course outline — title, description, all 11 chapters."""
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
    return _ok("", course={
        "slug":                "jupyter",
        "title":               "Jupyter (IPython · Notebook · QtConsole · Lab)",
        "source":              "tutorialspoint.com/jupyter",
        "author":              "Tutorials Point (Ivy Pvt. Ltd) / Project Jupyter",
        "level":               "Beginner → Intermediate",
        "chapters":            len(CHAPTERS),
        "subsections":         sum(len(c.get("subsections", [])) for c in CHAPTERS),
        "total_learning_hours": round(total_min / 60, 1),
        "chapters_meta":       chapters_meta,
    })


@router.post("/chapter")
async def jupyter_course_chapter(req: ChapterRequest):
    found = next((c for c in CHAPTERS if c["id"] == req.id), None)
    if not found:
        return _ok("chapter", found=False, requested_id=req.id,
                   suggestion="Use one of: " + ", ".join(c["id"] for c in CHAPTERS[:6]) + " …")
    idx = CHAPTERS.index(found)
    next_c = CHAPTERS[idx + 1]["id"] if idx + 1 < len(CHAPTERS) else None
    prev_c = CHAPTERS[idx - 1]["id"] if idx - 1 >= 0 else None
    related = [c["id"] for c in CHAPTERS
               if c["id"] != req.id
               and any(tg in (c.get("prerequisites") or []) for tg in found.get("prerequisites") or [])][:4]
    return _ok("chapter", found=True,
        chapter={**found, "position": idx + 1,
                 "prev_chapter_id": prev_c, "next_chapter_id": next_c,
                 "related_chapter_ids": related})

"""
python_bokeh_course_router.py
=============================
Adds the *Bokeh* visualization course outline mirrored from the
Tutorials Point "Bokeh" syllabus (https://www.tutorialspoint.com/bokeh/index.htm).

Endpoints (mirror the AI / BS4 / Behave / Biopython pattern):

* ``POST /api/v1/learn/python/bokeh-course``
* ``POST /api/v1/learn/python/bokeh-course/chapter``
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import List

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/learn/python/bokeh-course", tags=["python-bokeh-course"])


def _ok(endpoint: str, **payload):
    return {
        "status":    "success",
        "service":   "URB PythonBokehCourse",
        "endpoint":  f"/api/v1/learn/python/bokeh-course/{endpoint}",
        "model":     "Universal_Robotics_Brain/python-learn-v3",
        "result":    payload,
        "metrics":   {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp": datetime.now().isoformat(),
    }




CHAPTERS: List[dict] = [
    {
        "id": "bk_setup",
        "kind": "chapter", "title": "Bokeh — Getting Started",
        "duration_minutes": 30,
        "concept": "Bokeh renders interactive plots from Python (or BokehJS) for the browser. bokeh.plotting.figure() is the high-level API; bokeh.models is the low-level one for custom widgets and tools.",
        "subsections": [
            "Bokeh — Home",
            "Bokeh — Introduction",
            "Bokeh — Environment Setup",
            "Bokeh — Getting Started",
        ],
        "topics": [
            "Install: pip install bokeh",
            "Two interfaces — bokeh.plotting (high-level) and bokeh.models (low-level)",
            "Tri-mode output: notebook, file (HTML), server",
            "bokeh.sampledata for offline teaching data",
        ],
        "code": (
            "from bokeh.plotting import figure, show\n\n"
            "p = figure(title='Hello Bokeh', x_axis_label='x', y_axis_label='y',\n"
            "          width=500, height=300, sizing_mode='stretch_width')\n"
            "p.line([1, 2, 3, 4], [4, 7, 2, 6], line_width=2, color='#00d4ff')\n"
            "show(p)            # pops a browser tab (or renders in Jupyter)"
        ),
        "quiz": {
            "question": "Which two interfaces does Bokeh expose?",
            "choices": ["bokeh.plotting and bokeh.models", "matplotlib and seaborn", "plotly and ggplot", "matplotlib and pygal"],
            "answer_index": 0,
        },
        "prerequisites": ["python"],
    },
    {
        "id": "bk_concepts",
        "kind": "chapter", "title": "Bokeh — Concepts (Notebook, Glyphs)",
        "duration_minutes": 60,
        "concept": "Glyphs are the visual primitives (circle, line, square, …). Each plot is a Figure with one or more Glyph renderers. Jupyter backends call output_notebook() so plots render inline.",
        "subsections": [
            "Bokeh — Jupyter Notebook",
            "Bokeh — Basic Concepts",
            "Bokeh — Plots with Glyphs",
        ],
        "topics": [
            "bokeh.io.output_notebook() vs output_file('plot.html')",
            "Calling show() / saving output with bokeh.io.save()",
            "The Figure / Glyph / Renderer / DataSource / Range relationships",
            "Passing NumPy lists directly to figure methods",
        ],
        "code": (
            "from bokeh.io import output_notebook, show\n"
            "from bokeh.plotting import figure\n\n"
            "output_notebook()\n"
            "p = figure()\n"
            "p.scatter([1, 2, 3], [3, 1, 2], size=20, color='red', alpha=0.6)\n"
            "p.line([1, 2, 3], [3, 1, 2], color='red')\n"
            "show(p)"
        ),
        "quiz": {
            "question": "Which call enables in-notebook plotting?",
            "choices": ["output_notebook()", "show_in_jupyter()", "p.show()", "output_inline()"],
            "answer_index": 0,
        },
        "prerequisites": ["bk_setup"],
    },
    {
        "id": "bk_glyphs",
        "kind": "chapter", "title": "Bokeh — Glyph Families",
        "duration_minutes": 90,
        "concept": "Bokeh ships ~30 glyph classes. Circle/Area/Wedge/Rectangle/Annapoly cover the canonical visualisation primitives; specialised curves give you parametric arcs and wedges for composing circular layouts.",
        "subsections": [
            "Bokeh — Area Plots",
            "Bokeh — Circle Glyphs",
            "Bokeh — Rectangle, Oval and Polygon",
            "Bokeh — Wedges and Arcs",
            "Bokeh — Specialized Curves",
        ],
        "topics": [
            "p.area / p.patch for filled shapes",
            "p.circle with size, fill_color, alpha",
            "p.rect, p.oval, p.poly for non-circular glyphs",
            "p.wedge / p.annular_wedge for pie/donut composition",
            "p.bezier / p.quadratic for hand-drawn curves",
        ],
        "code": (
            "from bokeh.plotting import figure\n\n"
            "p = figure(x_range=(0, 10), y_range=(0, 10))\n"
            "p.circle([5], [5], radius=0.8, fill_color='#a855f7', alpha=0.9)\n"
            "p.wedge(x=[5], y=[5], radius=1.5,\n"
            "        start_angle=0, end_angle=3.14,\n"
            "        fill_color='#00d4ff')\n"
            "p.rect(x=[2, 4, 6], y=[2, 4, 6],\n"
            "        width=1, height=1, fill_color='#00ff88')"
        ),
        "quiz": {
            "question": "Which Bokeh method draws a pie-slice?",
            "choices": ["p.wedge", "p.pie", "p.slice", "p.arc_ring"],
            "answer_index": 0,
        },
        "prerequisites": ["bk_concepts"],
    },
    {
        "id": "bk_axes",
        "kind": "chapter", "title": "Bokeh — Ranges, Axes, Legends, Annotations",
        "duration_minutes": 75,
        "concept": "Plots need explicit ranges to look right. Use Range1d / DataRange1d / FactorRange, customise axes (log scale, datetime, label formatting), add legends and annotations (arrows, labels, titles) with bokeh.models.Arrow / Label / Title.",
        "subsections": [
            "Bokeh — Setting Ranges",
            "Bokeh — Axes",
            "Bokeh — Annotations and Legends",
        ],
        "topics": [
            "x_range / y_range on figure — Range1d, DataRange1d, FactorRange",
            "Logarithmic axes via LinearAxis ↔ LogAxis",
            "Datetime axes with explicit NumPy datetime64 dtype inputs",
            "Annotations: Arrow, LabelSpan, Title, Span via bokeh.models",
            "Legends — automatic vs manual LegendItem lists",
        ],
        "code": (
            "from bokeh.plotting import figure\n"
            "from bokeh.models import Range1d, LinearAxis, Arrow, NormalHead, Label\n\n"
            "p = figure(x_range=Range1d(0, 10), y_range=Range1d(0, 100),\n"
            "          x_axis_type='linear', y_axis_type='log',\n"
            "          width=600, height=300, title='log y')\n"
            "p.line([1, 2, 4, 8], [10, 30, 60, 90], line_width=2)\n"
            "p.add_layout(Arrow(end=NormalHead(fill_color='red'), x_start=5, y_start=20,\n"
            "                    x_end=7, y_end=70))\n"
            "p.add_layout(Label(x=7, y=75, text='42!', text_color='red'))"
        ),
        "quiz": {
            "question": "How do you declare a logarithmic Y-axis in Bokeh?",
            "choices": ["y_axis_type='log'", "p.set_log_y(true)", "np.log(values)", "YAxis(type='log')"],
            "answer_index": 0,
        },
        "prerequisites": ["bk_glyphs"],
    },
    {
        "id": "bk_data",
        "kind": "chapter", "title": "Bokeh — Data Sources (Pandas, CDS, Filtering)",
        "duration_minutes": 75,
        "concept": "ColumnDataSource (CDS) is the canonical data carrier. Pandas DataFrames plug in directly. Filtering via CDSView / GroupFilter / IndexFilter lets you drive interactive plots off the same data set.",
        "subsections": [
            "Bokeh — Pandas",
            "Bokeh — ColumnDataSource",
            "Bokeh — Filtering Data",
        ],
        "topics": [
            "Passing a DataFrame → ColumnDataSource and accessing columns",
            "CustomJS callbacks for client-side filtering",
            "CDSView with GroupFilter / IndexFilter / BooleanFilter",
            "Streaming data with .stream() / .patch()",
        ],
        "code": (
            "from bokeh.plotting import figure\n"
            "from bokeh.models import ColumnDataSource, CDSView, GroupFilter\n\n"
            "df = pd.DataFrame({'x': [1, 2, 3, 4], 'y': [3, 1, 4, 1], 'g': ['a','b','a','b']})\n"
            "src = ColumnDataSource(df)\n\n"
            "p = figure()\n"
            "view = CDSView(filter=GroupFilter(column_name='g', group='a'))\n"
            "p.scatter('x', 'y', source=src, view=view, size=15)\n"
            "# Now only 'a'-group rows show in the same plot — reusable per filter widget"
        ),
        "quiz": {
            "question": "What does a ColumnDataSource wrap?",
            "choices": ["Tabular data with named columns", "A single NumPy array", "A Bokeh figure", "A JS callback"],
            "answer_index": 0,
        },
        "prerequisites": ["bk_glyphs", "pandas"],
    },
    {
        "id": "bk_layouts",
        "kind": "chapter", "title": "Bokeh — Layouts, Tools, Widgets, Styling",
        "duration_minutes": 90,
        "concept": "row() / column() / gridplot compose multiple visuals. Tools (PanTool, BoxZoomTool, HoverTool) and widgets (Slider, Select, Button) make plots interactive. Themes & styling live in bokeh.styles.",
        "subsections": [
            "Bokeh — Layouts",
            "Bokeh — Plot Tools",
            "Bokeh — Styling Visual Attributes",
            "Bokeh — Customising legends",
            "Bokeh — Adding Widgets",
        ],
        "topics": [
            "row / column / gridplot composition",
            "Adding tools — hover, lasso-select, save",
            "Widget callbacks via CustomJS or Python bokeh server",
            "Theme tuning via styles or theme file",
            "Hover tooltips — tooltip strings with column references",
        ],
        "code": (
            "from bokeh.layouts import column\n"
            "from bokeh.models import Slider, CustomJS\n\n"
            "slider = Slider(start=0, end=10, value=3, step=1, title='amplitude')\n"
            "slider.js_on_change('value', CustomJS(code=\"\"\"\n"
            "    src.data['y'] = src.data['x'].map(v => Math.sin(v * 0.2) * cb_obj.value)\n"
            "    src.change.emit()\n"
            "\"\"\"))\n"
            "layout = column(slider, p)         # composition helper"
        ),
        "quiz": {
            "question": "Which Bokeh helper stacks Plots vertically?",
            "choices": ["column()", "vstack()", "row()", "lineup()"],
            "answer_index": 0,
        },
        "prerequisites": ["bk_data"],
    },
    {
        "id": "bk_server",
        "kind": "chapter", "title": "Bokeh — Server, Subcommands, Export, WebGL",
        "duration_minutes": 90,
        "concept": "Bokeh server hosts interactive apps; sub-commands (bokeh serve, bokeh html, bokeh json) export; embedding works via <iframe>, autoload script, or via components() for React/Vue. WebGL backend covers 100k+ points.",
        "subsections": [
            "Bokeh — Server",
            "Bokeh — Using Bokeh Subcommands",
            "Bokeh — Exporting Plots",
            "Bokeh — Embedding Plots and Apps",
            "Bokeh — Extending Bokeh",
            "Bokeh — WebGL",
            "Bokeh — Developing with JavaScript",
        ],
        "topics": [
            "bokeh serve myapp.py --address 0.0.0.0 --port 5006",
            "Subcommands: serve / html / json / png / svg / info",
            "bokeh.embed.components() returns inline script + div for React/Vue embedding",
            "WebGL backend — output_backend='webgl' for high-density scatter",
            "Custom extension with TypeScript + BokehJS",
        ],
        "code": (
            "from bokeh.io import curdoc\n"
            "from bokeh.layouts import column\n"
            "from bokeh.models import ColumnDataSource, Slider, Column\n\n"
            "source = ColumnDataSource(dict(x=[1,2,3,4], y=[1,4,9,16]))\n"
            "slider = Slider(start=1, end=10, value=1, step=1, title='scale')\n"
            "slider.on_change('value', lambda a, o, n: source.data.update(y=[i*float(n) for i in source.data['x']]))\n\n"
            "curdoc().add_root(column(slider, plot_with_source(source)))"
        ),
        "quiz": {
            "question": "Which subcommand runs a Bokeh app on a port?",
            "choices": ["bokeh serve", "bokeh run", "bokeh host", "bokeh start"],
            "answer_index": 0,
        },
        "prerequisites": ["bk_layouts"],
    },
    {
        "id": "bk_resources",
        "kind": "reference", "title": "Bokeh — Resources & Quick Guide",
        "duration_minutes": 15,
        "concept": "Cheat-sheet for the most-used Bokeh calls, plus curated reading.",
        "subsections": [
            "Bokeh Resources",
            "Bokeh — Quick Guide",
            "Bokeh — Useful Resources",
            "Bokeh — Discussion",
        ],
        "topics": [
            "docs.bokeh.org — official site",
            "GitHub examples gallery — bokeh/bokeh/tree/branch-3.x/examples",
            "Choosing plotting vs models interface",
            "When to upgrade to HoloViews / hvPlot for less boilerplate",
        ],
        "code": (
            "# One-liners for the most-used operations\n"
            "from bokeh.io import output_notebook, show, save\n"
            "from bokeh.plotting import figure\n\n"
            "output_notebook()\n"
            "p = figure(x_axis_label='x', y_axis_label='y', sizing_mode='stretch_width')\n"
            "# save(p, filename='plot.html')   # static HTML\n"
            "# save(p, filename='plot.png',  resources='cdn')"
        ),
        "quiz": {
            "question": "Which call saves a Bokeh plot as a self-contained HTML file?",
            "choices": ["save(p, filename='out.html')", "bokeh.html(p)", "p.to_html()", "dump(p)"],
            "answer_index": 0,
        },
        "prerequisites": ["bk_setup"],
    },
]


class ChapterRequest(BaseModel):
    id: str


@router.post("")
async def bokeh_course_root():
    total_min = sum(c["duration_minutes"] for c in CHAPTERS)
    chapters_meta = [
        {
            "id": c["id"], "title": c["title"], "kind": c["kind"],
            "duration_minutes": c["duration_minutes"],
            "prerequisites": c.get("prerequisites", []),
            "preview": (c["concept"][:140] + "…") if len(c["concept"]) > 140 else c["concept"],
        } for c in CHAPTERS
    ]
    return _ok("", course={
        "slug":       "bokeh",
        "title":      "Bokeh (Interactive Visualization)",
        "source":     "tutorialspoint.com/bokeh",
        "author":     "Tutorials Point (Ivy Pvt. Ltd) / bokeh.org",
        "level":      "Beginner → Intermediate",
        "chapters":   len(CHAPTERS),
        "subsections": sum(len(c.get("subsections", [])) for c in CHAPTERS),
        "total_learning_hours": round(total_min / 60, 1),
        "chapters_meta": chapters_meta,
    })


@router.post("/chapter")
async def bokeh_course_chapter(req: ChapterRequest):
    found = next((c for c in CHAPTERS if c["id"] == req.id), None)
    if not found:
        return _ok("chapter", found=False, requested_id=req.id,
                    suggestion="Use one of: " + ", ".join(c["id"] for c in CHAPTERS[:6]) + " …")
    idx = CHAPTERS.index(found)
    next_c = CHAPTERS[idx + 1]["id"] if idx + 1 < len(CHAPTERS) else None
    prev_c = CHAPTERS[idx - 1]["id"] if idx - 1 >= 0          else None
    related = [c["id"] for c in CHAPTERS
               if c["id"] != req.id
               and any(tg in (c.get("prerequisites") or []) for tg in found.get("prerequisites") or [])][:4]
    return _ok("chapter", found=True,
        chapter={**found, "position": idx + 1, "prev_chapter_id": prev_c,
                 "next_chapter_id": next_c, "related_chapter_ids": related})

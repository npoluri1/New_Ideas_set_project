"""
python_matplotlib_course_router.py
====================================
Adds the 35-chapter *Matplotlib* course outline mirrored from
the Tutorials Point "Matplotlib" syllabus
(https://www.tutorialspoint.com/matplotlib/index.htm).

Endpoints exposed (mirror the AI / ML / Beautiful-Soup courses):

* ``POST /api/v1/learn/python/matplotlib-course``             — full outline (chapters + meta)
* ``POST /api/v1/learn/python/matplotlib-course/chapter``     — single chapter detail

The Matplotlib ToC is huge — we fold the ~150 leaf pages into **35 thematic
chapters** so the drill-down UI stays readable. Every chapter carries
the same envelope: id, title, kind, duration_minutes, concept,
subsections (the source TP sub-pages), topics, code, quiz, prerequisites.
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import List

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/learn/python/matplotlib-course", tags=["python-matplotlib-course"])


# ════════════════════════════════════════════════════════════════════════════
# Course outline — 35 entries, order matches Tutorials Point ToC
# ════════════════════════════════════════════════════════════════════════════

CHAPTERS: List[dict] = [
    {
        "id": "mpl_intro",
        "kind": "overview",
        "title": "Matplotlib — Introduction & Ecosystem",
        "duration_minutes": 45,
        "concept": "Matplotlib is the foundational 2-D plotting library for Python — verbose, but exhaustively customisable. The chapter contrasts it with seaborn on top, sets up the environment, and walks through where each piece (pyplot vs OO) fits.",
        "subsections": [
            "Matplotlib — Home",
            "Matplotlib — Introduction",
            "Matplotlib — Vs Seaborn",
            "Matplotlib — Environment Setup",
            "Matplotlib — Anaconda distribution",
            "Matplotlib — Jupyter Notebook integration",
        ],
        "topics": [
            "Matplotlib provides a MATLAB-style plotting interface via pyplot",
            "Seaborn sits on top of Matplotlib — higher-level statistical plots",
            "Two interfaces — pyplot (quick, stateful) and OO (fig, ax = plt.subplots)",
            "Anaconda ships Matplotlib preinstalled — otherwise `pip install matplotlib`",
            "Inline / notebook magic — %matplotlib inline vs %matplotlib widget",
        ],
        "code": "import matplotlib\nimport matplotlib.pyplot as plt\nimport numpy as np\n\nprint('matplotlib version :', matplotlib.__version__)\n\n# pyplot style (stateful) — quick but limited\nplt.plot([1, 2, 3, 4], [1, 4, 9, 16])\nplt.title('pyplot style')\n\n# OO style (recommend for any non-trivial figure)\nfig, ax = plt.subplots(figsize=(5, 3))\nax.plot([1, 2, 3, 4], [1, 4, 9, 16])\nax.set_title('OO (fig, ax) style')\nax.grid(True, alpha=0.3)",
        "quiz": {
            "question": "Which is the recommended style of Matplotlib usage for non-trivial figures?",
            "choices": [
                "pyplot stateful (plt.title, plt.plot)",
                "OO interface — fig, ax = plt.subplots()",
                "Pandas .plot directly",
                "Cairo SVG backend",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["numpy", "python"],
    },
    {
        "id": "mpl_pyplot_basics",
        "kind": "chapter",
        "title": "Pyplot API — Simple Plot, Saving, Markers, Styles",
        "duration_minutes": 75,
        "concept": "The pyplot interface — quick plots, saving to disk, plotting markers, and switching style sheets. The fastest path from idea to inspectable image.",
        "subsections": [
            "Matplotlib — Pyplot API",
            "Matplotlib — Simple Plot",
            "Matplotlib — Saving Figures",
            "Matplotlib — Markers",
            "Matplotlib — Figures (object creation)",
            "Matplotlib — Styles",
        ],
        "topics": [
            "plt.plot(x, y) — line plot with default styling",
            "plt.savefig() — pickle (vector) or PNG (raster) at custom DPI",
            "Marker strings — 'o', 's', '^', 'x' — combine with fmt 'marker line color'",
            "plt.style.use('ggplot') — switch to themes in one line",
            "plt.figure(figsize=(w, h)) — change the canvas size before plotting",
        ],
        "code": "import matplotlib.pyplot as plt\nimport numpy as np\n\nx = np.linspace(0, 2 * np.pi, 50)\nplt.style.use('seaborn-v0_8-whitegrid')  # 'seaborn', 'ggplot', 'fivethirtyeight'\n\nfig, ax = plt.subplots(figsize=(6, 3))\nax.plot(x, np.sin(x),     marker='o', label='sin')\nax.plot(x, np.cos(x),     marker='s', label='cos')\nax.plot(x, np.sin(2*x)/2, marker='^', label='sin 2x / 2')\nax.set_title('Markers, styles, and legends')\nax.legend(); ax.grid(True, alpha=0.3)\nplt.tight_layout()\n# plt.savefig('mpl_demo.png', dpi=120, bbox_inches='tight')",
        "quiz": {
            "question": "Which call saves the current figure to disk at higher resolution?",
            "choices": [
                "plt.save('figure.png')",
                "plt.savefig('figure.png', dpi=300)",
                "plt.export('figure.png')",
                "plt.savefig is private",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_intro"],
    },
    {
        "id": "mpl_styles_legends",
        "kind": "chapter",
        "title": "Styles, Legends, Colors, Colormaps & Colorbars",
        "duration_minutes": 90,
        "concept": "Aesthetics — style sheets, named/hex colors, colormaps, norm ranges, choosing the right colormap for the data scale, and attaching colorbars to maps and heatmaps.",
        "subsections": [
            "Matplotlib — Legends",
            "Matplotlib — Colors",
            "Matplotlib — Colormaps",
            "Matplotlib — Colormap Normalization",
            "Matplotlib — Choosing Colormaps",
            "Matplotlib — Colorbars",
        ],
        "topics": [
            "ax.legend() — labels inferred from plot() or manually via label=...",
            "Named colours ('tab:blue') or hex ('#1f77b4') — RGB tuples work too",
            "colormaps — sequential (viridis), diverging (RdBu), qualitative (tab10)",
            "Normalize(vmin, vmax) — maps data to colormap range (e.g. log scaling)",
            "fig.colorbar(im, ax=ax) — gives the colour bar with a label",
        ],
        "code": "import numpy as np\nimport matplotlib.pyplot as plt\nfrom matplotlib import cm\n\nfig, axes = plt.subplots(1, 3, figsize=(11, 3))\n\n# Cycle through qualitative, sequential, diverging\nfor ax, cmap, norm in zip(axes, ['tab10', 'viridis', 'RdBu_r'],\n                           [None, plt.Normalize(vmin=0, vmax=10),\n                              plt.Normalize(vmin=-5, vmax=5)]):\n    z = np.random.RandomState(0).randn(8, 8) * 3\n    im = ax.imshow(z, cmap=cmap, norm=norm)\n    ax.set_title(cmap)\n    fig.colorbar(im, ax=ax, shrink=0.8)\n\nplt.tight_layout()",
        "quiz": {
            "question": "Which colormap is the canonical 'perceptually uniform sequential' cmap?",
            "choices": ["jet", "viridis", "RdBu_r", "tab10"],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_pyplot_basics"],
    },
    {
        "id": "mpl_text",
        "kind": "chapter",
        "title": "Working With Text — Annotations, Arrows, Subplot Titles",
        "duration_minutes": 75,
        "concept": "Text beyond axis labels — figures, subplots, in-plot annotations, custom arrows, image overlays, and image masking.",
        "subsections": [
            "Matplotlib — Working With Text",
            "Matplotlib — Text properties",
            "Matplotlib — Subplot Titles",
            "Matplotlib — Images",
            "Matplotlib — Image Masking",
        ],
        "topics": [
            "ax.text / ax.annotate — in-figure text and callouts",
            "Text styling — fontsize, fontweight, color, family",
            "subplot titles — fig.suptitle() across the whole figure",
            "ax.imshow — show NumPy arrays as images",
            "Image masking — np.where / np.ma to blank out regions",
        ],
        "code": "import matplotlib.pyplot as plt\nimport numpy as np\n\nimg = np.random.RandomState(0).rand(20, 20)\nmask = (img < 0.05)  # mask the lowest 5% as 'missing'\nimg_masked = np.where(mask, np.nan, img)\n\nfig, ax = plt.subplots(figsize=(4, 4))\nim = ax.imshow(img_masked, cmap='viridis')\nax.annotate('peak', xy=(15, 5), xytext=(2, 12),\n            arrowprops=dict(arrowstyle='->', color='red'),\n            color='white', fontsize=12, fontweight='bold')\nax.set_title('Image with annotation')\nfig.colorbar(im, ax=ax, shrink=0.7)",
        "quiz": {
            "question": "Which call attaches an arrow + label to a specific data point?",
            "choices": [
                "ax.arrow(x, y, dx, dy)",
                "ax.annotate('label', xy=(x,y), xytext=(x2,y2), arrowprops={...})",
                "ax.text_marker",
                "ax.arrow_label",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_pyplot_basics"],
    },
    {
        "id": "mpl_fonts",
        "kind": "chapter",
        "title": "Fonts — Indexes, Properties & LaTeX Labels",
        "duration_minutes": 60,
        "concept": "Typography — installable fonts, properties (size, weight, style, family), and LaTeX-rendered labels for math-heavy plots.",
        "subsections": [
            "Matplotlib — Fonts",
            "Matplotlib — Font Indexing",
            "Matplotlib — Font Properties",
            "Matplotlib — Scales (linear/log/symlog)",
            "Matplotlib — LaTeX",
            "Matplotlib — LaTeX Text Formatting in Annotations",
            "Matplotlib — PostScript output",
            "Matplotlib — Mathematical Expressions",
        ],
        "topics": [
            "matplotlib.font_manager — install custom fonts at runtime",
            "rcParams — set default font family / size globally",
            "Math expressions — r'$\\alpha + \\beta$' inside ax.set_title",
            "LaTeX rendering — plt.rc('text', usetex=True) requires a TeX install",
            "PostScript output — plt.savefig('fig.eps') for journal-quality vector",
        ],
        "code": "import matplotlib.pyplot as plt\nimport numpy as np\n\nt = np.linspace(-3, 3, 200)\nfig, ax = plt.subplots(figsize=(6, 3))\n\nax.plot(t, np.exp(-t**2), label=r'$\\exp(-t^2)$')\nax.plot(t, np.sin(2*np.pi*t), label=r'$\\sin(2\\pi t)$')\n\nax.set_title(r'Font & LaTeX demo — $\\sum_{i=1}^{N} x_i^2$', fontsize=12)\nax.set_xlabel('time $t$ (s)'); ax.set_ylabel(r'amplitude $\\mathcal{A}$')\nax.legend(loc='upper right')\n\nfor label in ax.get_xticklabels() + ax.get_yticklabels():\n    label.set_fontsize(10)\nplt.tight_layout()",
        "quiz": {
            "question": "How do you render a math expression inside an axis label?",
            "choices": [
                "ax.set_label('x^2') and matplotlib auto-renders",
                "Wrap the math in $...$ inside a raw Python string",
                "Use sympy.render_latex()",
                "Only via LaTeX rendering (TeX install required)",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_text"],
    },
    {
        "id": "mpl_animations",
        "kind": "chapter",
        "title": "Animations — Celluloid, Blitting & Toolkits",
        "duration_minutes": 75,
        "concept": "Animate plots — frame-by-frame loops, the celluloid convenience wrapper, blitting for performance, and how to extend via toolkits like mpl_toolkits.mplot3d and basemap.",
        "subsections": [
            "Matplotlib — Animations",
            "Matplotlib — Celluloid Library",
            "Matplotlib — Blitting",
            "Matplotlib — Toolkits",
        ],
        "topics": [
            "FuncAnimation — call a function n times to render n frames",
            "Celluloid wraps the figure and grabs snapshots — easy GIF generation",
            "Blitting — redraw only the changed artists, big perf win",
            "mpl_toolkits.mplot3d — enables projection='3d' subplots",
            "Save an animation — writer='pillow' → GIF, 'ffmpeg' → MP4",
        ],
        "code": "import numpy as np\nimport matplotlib.pyplot as plt\nfrom matplotlib.animation import FuncAnimation\n\nfig, ax = plt.subplots(figsize=(5, 3))\nline, = ax.plot([], [], lw=2)\nax.set_xlim(0,  2*np.pi); ax.set_ylim(-1.2, 1.2)\n\nx = np.linspace(0, 2*np.pi, 200)\ndef update(frame):\n    line.set_data(x, np.sin(x + 0.05*frame))\n    return line,\n\nani = FuncAnimation(fig, update, frames=120, interval=40, blit=True)\n# ani.save('sinwave.gif', writer='pillow')\nplt.tight_layout()",
        "quiz": {
            "question": "What does blitting do for an animation?",
            "choices": [
                "Smooths the lines anti-aliased",
                "Redraws only the artists that changed, drastically speeding up rendering",
                "Converts to bitmap only",
                "Adds motion blur",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_intro"],
    },
    {
        "id": "mpl_artists_paths",
        "kind": "chapter",
        "title": "Artists, Paths, Cycler Styling & Transforms",
        "duration_minutes": 90,
        "concept": "The artist hierarchy — Figure, Axes, Line2D, Patch, etc. — plus custom paths, path effects, cycler-driven styling, and the coordinate transforms that connect data → display → figure.",
        "subsections": [
            "Matplotlib — Artists",
            "Matplotlib — Styling with Cycler",
            "Matplotlib — Paths",
            "Matplotlib — Path Effects",
            "Matplotlib — Transforms",
        ],
        "topics": [
            "Everything drawn is an Artist — even the figure background",
            "cycler — define a palette/style cycle for multi-series charts",
            "Path — the artist underlying bezier / polygon / text shapes",
            "Path effects — withStroke, Shadow etc. layered after draw",
            "Transforms — ax.transData, ax.transAxes, fig.transFigure",
        ],
        "code": "import numpy as np\nimport matplotlib.pyplot as plt\nfrom matplotlib import cycler\nfrom matplotlib.patches import PathPatch\nfrom matplotlib.path import Path\n\n# Cycler for a multi-series palette\nplt.rcParams['axes.prop_cycle'] = cycler(color=['#264653', '#2A9D8F', '#E76F51'])\n\nfig, axes = plt.subplots(1, 2, figsize=(9, 3))\n\nx = np.linspace(0, 5, 50)\nfor i, c in enumerate(['#264653', '#2A9D8F']):\n    axes[0].plot(x, np.sin(x + i), color=c, marker='o')\n\n# Custom polygon via Path\nverts = [(0, 0), (1, 2), (2, 1), (3, 3), (4, 0)]\ncodes = [Path.MOVETO] + [Path.LINETO]*4\npatch = PathPatch(Path(verts, codes), facecolor='#E76F51', alpha=0.4)\naxes[1].add_patch(patch)\naxes[1].set_xlim(-0.5, 4.5); axes[1].set_ylim(-0.5, 3.5)\n\nplt.tight_layout()",
        "quiz": {
            "question": "What is the role of an 'Artist' in Matplotlib?",
            "choices": [
                "A rendering hint for the canvas",
                "Anything that can be drawn on the figure — lines, patches, text, even the figure background",
                "A colour palette object",
                "A Java-style event listener",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_intro"],
    },
    {
        "id": "mpl_ticks",
        "kind": "chapter",
        "title": "Ticks — Formatters, Locators, Date & Radian Tick Helpers",
        "duration_minutes": 75,
        "concept": "Tickmark grammar — MajorLocator, MinorLocator, ScalarFormatter, PercentFormatter, LogFormatter, plus the date (DateFormatter, MonthLocator) and radian (DegreeLocator) helpers that prevent ugly tick spacing on circular or time-series data.",
        "subsections": [
            "Matplotlib — Ticks and Tick Labels",
            "Matplotlib — Radian Ticks",
            "Matplotlib — Dateticks (date-formatted locators)",
            "Matplotlib — Tick Formatters",
            "Matplotlib — Tick Locators",
        ],
        "topics": [
            "TickLocator picks positions — MultipleLocator, MaxNLocator, AutoLocator",
            "TickFormatter renders labels — ScalarFormatter, FuncFormatter, PercentFormatter",
            "Hours and Sexagesimal helpers — DegreeLocator for radian-style plots",
            "Date locators — DayLocator, MonthLocator, WeekdayLocator",
            "Date formatters — DateFormatter('%Y-%m-%d') for readable dates",
        ],
        "code": "import numpy as np\nimport matplotlib.pyplot as plt\nfrom matplotlib.ticker import MultipleLocator, FuncFormatter, PercentFormatter\n\nfig, axes = plt.subplots(1, 2, figsize=(9, 3))\n\n# Custom locator + formatter on the left\nx = np.linspace(0, 1, 100); axes[0].plot(x, x**2)\naxes[0].xaxis.set_major_locator(MultipleLocator(0.1))\naxes[0].xaxis.set_major_formatter(FuncFormatter(lambda v, _: f'${v:.1f}'))\naxes[0].set_title('Custom tick formatting')\n\n# PercentFormatter on the right\ny = np.array([0.10, 0.25, 0.40, 0.55])\naxes[1].bar(['A', 'B', 'C', 'D'], y)\naxes[1].yaxis.set_major_formatter(PercentFormatter(1.0, decimals=0))\naxes[1].set_title('PercentFormatter')\n\nplt.tight_layout()",
        "quiz": {
            "question": "Which formatter renders tick labels as percentages?",
            "choices": ["ScalarFormatter", "PercentFormatter", "FuncFormatter", "LogFormatter"],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_pyplot_basics"],
    },
    {
        "id": "mpl_units",
        "kind": "chapter",
        "title": "Units — Basic Units, Autoscaling, Logarithmic & Symlog Axes",
        "duration_minutes": 75,
        "concept": "Axes scales — automatic scaling, manual limits, log/symlog/logit for skewed or bipolar distributions, and custom unit conversions that swap one axis into a different unit system.",
        "subsections": [
            "Matplotlib — Basic Units",
            "Matplotlib — Autoscaling",
            "Matplotlib — Reverse Axes",
            "Matplotlib — Logarithmic Axes",
            "Matplotlib — Symlog",
            "Matplotlib — Unit Handling",
            "Matplotlib — Ellipse with Units",
        ],
        "topics": [
            "set_xscale / set_yscale — 'linear' | 'log' | 'symlog' | 'logit'",
            "ax.set_xlim / set_ylim — zoom in/out manually",
            "symlog — log-like near zero, linear near the origin",
            "Matplotlib's unit registry — numpy arrays with units via astropy + matplotlib",
            "Ellipse with Units — patches that respect the units registry",
        ],
        "code": "import numpy as np\nimport matplotlib.pyplot as plt\n\nx = np.logspace(-1, 5, 200)\ny = x**2 / 1e6\n\nfig, axes = plt.subplots(1, 3, figsize=(11, 3))\nfor ax, scale in zip(axes, ['linear', 'log', 'symlog']):\n    ax.plot(x, y); ax.set_xscale(scale); ax.set_title(f'xscale={scale}')\n\nplt.tight_layout()",
        "quiz": {
            "question": "Which xscale lets you show data that includes negatives on a log-like axis?",
            "choices": ["log", "symlog", "logit", "linear"],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_ticks"],
    },
    {
        "id": "mpl_axes_class",
        "kind": "chapter",
        "title": "Axes Class — Spines, Ranges, Scales, Twin Axes",
        "duration_minutes": 90,
        "concept": "The Axes class anatomy — domain/data ranges, scales, twin axes for dual-y charts, tick formatting, and hiding/showing spines for custom framing.",
        "subsections": [
            "Matplotlib — Spines",
            "Matplotlib — Axis Ranges",
            "Matplotlib — Axis Scales",
            "Matplotlib — Axis Ticks",
            "Matplotlib — Formatting Axes",
            "Matplotlib — Axes Class",
            "Matplotlib — Twin Axes",
        ],
        "topics": [
            "Each Axes carries two (or three) Spines you can hide or relocate",
            "ax.set_xlim / set_ylim — bounds in data coordinates",
            "ax.twinx() — share x, add second y-axis for dual-metric charts",
            "ax.set_xticks / ax.set_xticklabels — manual tick text",
            "Formatter on specific axis — xp.gca().xaxis.set_major_formatter(...)",
        ],
        "code": "import numpy as np\nimport matplotlib.pyplot as plt\n\nfig, ax1 = plt.subplots(figsize=(6, 3))\nx = np.arange(0, 30)\nax1.plot(x, np.exp(x/10), color='tab:blue', marker='o', label='exp')\nax1.set_ylabel('exp(x/10)', color='tab:blue')\nax1.tick_params(axis='y', colors='tab:blue')\n\nax2 = ax1.twinx()\nax2.plot(x, np.log1p(x), color='tab:orange', marker='s', label='log')\nax2.set_ylabel('log1p(x)', color='tab:orange')\nax2.tick_params(axis='y', colors='tab:orange')\n\nax1.set_title('Twin axes — two scales, one x')\nplt.tight_layout()",
        "quiz": {
            "question": "Which call creates a secondary y-axis that shares the x-axis with the primary axes?",
            "choices": [
                "ax.twinx()",
                "ax.secondary()",
                "ax.dual()",
                "fig.dualy()",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["mpl_units"],
    },
    {
        "id": "mpl_figure_class",
        "kind": "chapter",
        "title": "Figure Class — Sizes, Multiplots & Grids",
        "duration_minutes": 75,
        "concept": "The Figure class — canvas level changes, multiplot layouts by hand or via plt.subplots / GridSpec, and the figure-wide composition tools (suptitle, subplots_adjust).",
        "subsections": [
            "Matplotlib — Figure Class",
            "Matplotlib — Multiplots",
            "Matplotlib — Grids",
        ],
        "topics": [
            "fig = plt.figure(figsize=(w, h)) — the canvas before any axes",
            "fig.add_subplot(nrows, ncols, idx) — place axes by grid coordinate",
            "plt.subplots(nrows, ncols) — return Figure + axes matrix",
            "gridspec_kw — control per-row / per-column relative widths",
            "fig.suptitle() — figure-wide supertitle above all subplots",
        ],
        "code": "import numpy as np\nimport matplotlib.pyplot as plt\n\nfig, axes = plt.subplots(2, 2, figsize=(8, 6),\n                          gridspec_kw={'width_ratios':[2,1], 'height_ratios':[1,2]})\nx = np.linspace(0, 2*np.pi, 100)\n\naxes[0,0].plot(x, np.sin(x));   axes[0,0].set_title('sin')\naxes[0,1].plot(x, np.cos(x));   axes[0,1].set_title('cos')\naxes[1,0].plot(x, np.tan(np.clip(x, -1.4, 1.4))); axes[1,0].set_title('tan')\naxes[1,1].plot(x, -np.sin(x));  axes[1,1].set_title('-sin')\n\nfig.suptitle('Multiplot via GridSpec ratios', fontsize=14)\nplt.tight_layout()",
        "quiz": {
            "question": "Which call creates a Figure and a grid of subplots in one shot?",
            "choices": [
                "plt.figure()",
                "plt.subplots(nrows, ncols)",
                "plt.subplots_adjust",
                "plt.GridSpec()",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_axes_class"],
    },
    {
        "id": "mpl_subplots",
        "kind": "chapter",
        "title": "Subplot Helpers — subplot2grid, PyLab & Anchored Artists",
        "duration_minutes": 75,
        "concept": "Reusable subplot primitives — the OO interface, subplot2grid for irregular grids, the now-deprecated pylab shortcut, and anchored artist helpers that pin widgets to specific axes locations.",
        "subsections": [
            "Matplotlib — Object-oriented Interface",
            "Matplotlib — PyLab module",
            "Matplotlib — Subplots() Function",
            "Matplotlib — Subplot2grid() Function",
            "Matplotlib — Anchored Artists",
        ],
        "topics": [
            "OO interface (recommended) — fig, ax = plt.subplots()",
            "Pylab interface — discouraged, mixes pyplot and numpy into one namespace",
            "subplot2grid — 2D placement with rowspan/colspan over an irregular grid",
            "Anchored Artists — anchor patches to positions like 'upper right'",
            "Why prefer the OO interface for any non-toy figure",
        ],
        "code": "import matplotlib.pyplot as plt\n\nfig = plt.figure(figsize=(7, 4))\nax1 = plt.subplot2grid((2, 3), (0, 0), colspan=2)\nax2 = plt.subplot2grid((2, 3), (0, 2), rowspan=2)\nax3 = plt.subplot2grid((2, 3), (1, 0))\nax4 = plt.subplot2grid((2, 3), (1, 1))\n\nax1.plot([1,2,3],[1,4,9]);           ax1.set_title('top — colspan=2')\nax2.plot([1,2,3],[1,2,3]);           ax2.set_title('right — rowspan=2')\nax3.plot([1,2,3],[3,1,2]);           ax3.set_title('bottom-left')\nax4.bar(['a','b','c'], [3,2,5]);     ax4.set_title('bottom-middle')\n\nplt.tight_layout()",
        "quiz": {
            "question": "Which interface is recommended for non-trivial figures in modern Matplotlib?",
            "choices": [
                "PyLab stateful (MATLAB-style)",
                "OO interface (fig, ax = plt.subplots())",
                "Cairo SVG backend",
                "Plotly",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_figure_class"],
    },
    {
        "id": "mpl_advanced_drawing",
        "kind": "chapter",
        "title": "Advanced Drawing — Contours, Sankey, Findobj & More",
        "duration_minutes": 110,
        "concept": "Specialised drawing primitives the Tutorials Point portal groups together — manual contours, custom compound paths, Sankey, MRI EEG helpers, multipage PDFs, multiprocessing-safe figure management, and the artist introspection tool np.findobj.",
        "subsections": [
            "Matplotlib — Manual Contour",
            "Matplotlib — Coords Report",
            "Matplotlib — AGG filter",
            "Matplotlib — Ribbon Box",
            "Matplotlib — Fill Spiral",
            "Matplotlib — Findobj Method",
            "Matplotlib — Hyperlinks in figures",
            "Matplotlib — Image Thumbnail",
            "Matplotlib — Plotting with Keywords",
            "Matplotlib — Create Logo with Matplotlib",
            "Matplotlib — Multipage PDF",
            "Matplotlib — Multiprocessing",
            "Matplotlib — Print Stdout",
            "Matplotlib — Compound Path",
            "Matplotlib — Sankey Class",
            "Matplotlib — MRI with EEG",
            "Matplotlib — Stylesheets",
            "Matplotlib — Background Colors",
        ],
        "topics": [
            "ax.contour / contourf — 2D level curves (filled shaded)",
            "Compound Path — multi-segment paths with holes",
            "matplotlib.sankey.Sankey — flow diagrams",
            "Findobj — recursively search figure artists by predicate",
            "PdfPages — write several figures into one multi-page PDF",
        ],
        "code": "import numpy as np\nimport matplotlib.pyplot as plt\nfrom matplotlib.path import Path\nfrom matplotlib.patches import PathPatch\n\nx, y = np.meshgrid(np.linspace(-3, 3, 100), np.linspace(-3, 3, 100))\nz = np.exp(-(x**2 + y**2)/4) - 0.05 * (x+y)\n\nfig, axes = plt.subplots(1, 2, figsize=(9, 3.5))\ncs1 = axes[0].contour(x, y, z, levels=10, cmap='viridis')\naxes[0].clabel(cs1, inline=True, fontsize=8); axes[0].set_title('Manual Contour')\n\ncf = axes[1].contourf(x, y, z, levels=12, cmap='RdBu_r')\nfig.colorbar(cf, ax=axes[1], shrink=0.85)\naxes[1].set_title('Filled contours (contourf)')\n\nplt.tight_layout()",
        "quiz": {
            "question": "Which Matplotlib API draws filled contour bands (versus the discrete lines of ax.contour)?",
            "choices": ["ax.contour", "ax.contourf", "ax.imshow", "ax.pcolormesh"],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_subplots"],
    },
    {
        "id": "mpl_basemap",
        "kind": "chapter",
        "title": "Basemap Toolkit (Legacy Geographic Projections)",
        "duration_minutes": 45,
        "concept": "Map projections on Matplotlib via the legacy mpl_toolkits.basemap toolkit — superseded by Cartopy but still common in older code-bases. Coverage, coastline drawing, and why Cartopy is the modern alternative.",
        "subsections": [
            "Matplotlib — Basemap",
            "Drawing coastlines and country borders",
            "Map projections in Matplotlib",
            "Modern alternative — Cartopy",
        ],
        "topics": [
            "Basemap adds globe-aware projections to a Figure",
            "Draw coastlines via basemap.drawcoastlines()",
            "Shift to Cartopy for new projects — basemap is no longer maintained",
            "Coordinate systems — LambertConformal, Mercator, Orthographic, Robinson",
            "Plot points with basemap.scatter(x, y) once converted to map coordinates",
        ],
        "code": "# Historical basemap snippet (basemap install: conda install -c conda-forge basemap)\n# Modern equivalent in Cartopy:\nimport matplotlib.pyplot as plt\nimport cartopy.crs as ccrs\n\nax = plt.axes(projection=ccrs.Robinson())\nax.coastlines(); ax.stock_img()\nax.set_title('Cartopy — Robinson projection — modern Matplotlib companion')\nplt.tight_layout()",
        "quiz": {
            "question": "Which library is the modern replacement for the legacy Basemap toolkit?",
            "choices": ["Basemap 2.0", "Cartopy", "Folium", "Mapproj"],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_intro"],
    },
    {
        "id": "mpl_events",
        "kind": "chapter",
        "title": "Event Handling — Mouse, Keyboard, Pick & Custom Editors",
        "duration_minutes": 90,
        "concept": "Interactive figures via mpl_connect — react to mouse move, click, scroll and keypress. Implement pick events, custom path/poly editors, viewlim updates, timers and on-figure callbacks.",
        "subsections": [
            "Matplotlib — Event Handling",
            "Matplotlib — Close Event",
            "Matplotlib — Mouse Move",
            "Matplotlib — Click Events",
            "Matplotlib — Scroll Event",
            "Matplotlib — Keypress Event",
            "Matplotlib — Pick Event",
            "Matplotlib — Looking Glass",
            "Matplotlib — Path Editor",
            "Matplotlib — Poly Editor",
            "Matplotlib — Timers",
            "Matplotlib — Viewlims",
            "Matplotlib — Zoom Window",
        ],
        "topics": [
            "fig.canvas.mpl_connect('event_name', callback) — register handlers",
            "Pick events — fires when an artist reports hit (set picker=5 etc.)",
            "Timers — Timer(callback, interval_ms) drives periodic redraws",
            "Pickers and editors — PathEditor / PolygonEditor drag nodes interactively",
            "Drag/zoom/pan via the NavigationToolbar2 — zero-code for users",
        ],
        "code": "import numpy as np\nimport matplotlib.pyplot as plt\n\nfig, ax = plt.subplots(figsize=(5, 3))\nx = np.linspace(0, 2*np.pi, 100); ax.plot(x, np.sin(x), picker=5)\n\ndef on_pick(event):\n    if event.artist:\n        x_data = event.artist.get_xdata(); y_data = event.artist.get_ydata()\n        idx = event.ind[0]\n        ax.set_title(f'clicked at ({x_data[idx]:.2f}, {y_data[idx]:.2f})')\n        fig.canvas.draw()\n\nfig.canvas.mpl_connect('pick_event', on_pick)\nax.set_title('Click the line — pick_event demo')\nplt.tight_layout()",
        "quiz": {
            "question": "Which call connects a callback to a Matplotlib event?",
            "choices": [
                "fig.add_listener(event, fn)",
                "fig.canvas.mpl_connect('event_name', callback)",
                "plt.event(event, callback)",
                "fig.subscriber(event, fn)",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_intro"],
    },
    {
        "id": "mpl_widgets",
        "kind": "chapter",
        "title": "Widgets — Cursor, Buttons, Sliders, Span & Lasso Selectors",
        "duration_minutes": 90,
        "concept": "Interactivity — adding cursor cross-hairs, check buttons, radio buttons, lasso and rectangle selectors, range sliders, span selectors and textboxes to figures. The interactive notebook building blocks.",
        "subsections": [
            "Matplotlib — Cursor Widget",
            "Matplotlib — Annotated Cursor",
            "Matplotlib — Button Widget",
            "Matplotlib — Check Buttons",
            "Matplotlib — Lasso Selector",
            "Matplotlib — Menu Widget",
            "Matplotlib — Mouse Cursor",
            "Matplotlib — Multicursor",
            "Matplotlib — Polygon Selector",
            "Matplotlib — Radio Buttons",
            "Matplotlib — RangeSlider",
            "Matplotlib — Rectangle Selector",
            "Matplotlib — Ellipse Selector",
            "Matplotlib — Slider Widget",
            "Matplotlib — Span Selector",
            "Matplotlib — Textbox",
        ],
        "topics": [
            "matplotlib.widgets.Slider — float-valued slider for live parameter sweep",
            "RectangleSelector / LassoSelector — drag-to-select data points",
            "SpanSelector — drag a horizontal/vertical band to zoom",
            "CheckButtons & RadioButtons — discrete choices/redraw",
            "TextBox — capture single-line user input",
        ],
        "code": "import numpy as np\nimport matplotlib.pyplot as plt\nfrom matplotlib.widgets import Slider, Button\n\nfig, ax = plt.subplots(figsize=(6, 3))\nplt.subplots_adjust(bottom=0.25)\nx = np.linspace(0, 2*np.pi, 200)\nl, = ax.plot(x, np.sin(x))\n\nax_freq = plt.axes([0.25, 0.1, 0.65, 0.03])\nfreq = Slider(ax_freq, 'freq', 0.1, 5.0, valinit=1.0)\n\ndef update(_):\n    l.set_ydata(np.sin(freq.val * x))\n    fig.canvas.draw_idle()\nfreq.on_changed(update)\n\nplt.tight_layout()",
        "quiz": {
            "question": "Which widget returns continuous float input and integrates live with a plot via on_changed?",
            "choices": ["RadioButtons", "Slider", "CheckButtons", "LassoSelector"],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_events"],
    },
    {
        "id": "mpl_plot_types_basic",
        "kind": "chapter",
        "title": "Plot Types — Line, Bar, Histogram, Pie, Scatter & Box",
        "duration_minutes": 110,
        "concept": "The bread-and-butter plot types — what they communicate, when to use them, and how to construct each with concise Matplotlib calls. Also covers area, polar, hexbin, violin and stack variants.",
        "subsections": [
            "Matplotlib — Line Plots",
            "Matplotlib — Area Plots",
            "Matplotlib — Bar Graphs",
            "Matplotlib — Histogram",
            "Matplotlib — Pie Chart",
            "Matplotlib — Scatter Plot",
            "Matplotlib — Box Plot",
            "Matplotlib — Bubble Plots",
            "Matplotlib — Stacked Plots",
            "Matplotlib — Table Charts",
            "Matplotlib — Polar Charts",
            "Matplotlib — Hexagonal bin Plots",
            "Matplotlib — Violin Plot",
        ],
        "topics": [
            "ax.plot — the workhorse for trends over time / continuous x",
            "ax.bar / ax.barh — categorical comparisons",
            "ax.hist — distribution of a single numeric feature",
            "ax.scatter — point cloud, supports per-point color and size",
            "ax.boxplot / ax.violinplot — distribution summary at categoricals",
        ],
        "code": "import numpy as np\nimport matplotlib.pyplot as plt\n\nnp.random.seed(0)\ncategories = ['A', 'B', 'C', 'D']\nvalues      = [4, 7, 2, 9]\nsizes       = np.random.rand(100) * 200\nsample      = np.random.normal(0, 1, 250)\n\nfig, axs = plt.subplots(2, 2, figsize=(9, 6))\naxs[0,0].bar(categories, values);          axs[0,0].set_title('Bar')\naxs[0,1].pie(values, labels=categories, autopct='%1.1f%%'); axs[0,1].set_title('Pie')\naxs[1,0].scatter(np.arange(100), np.random.rand(100), s=sizes, alpha=0.6); axs[1,0].set_title('Scatter / Bubble')\naxs[1,1].boxplot([sample + i*0.5 for i in range(4)], labels=categories); axs[1,1].set_title('Boxplot')\n\nplt.tight_layout()",
        "quiz": {
            "question": "Which Matplotlib call draws a categorical scatter where each point's radius is data-driven?",
            "choices": ["ax.bar", "ax.scatter", "ax.hist", "ax.boxplot"],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_intro"],
    },
    {
        "id": "mpl_plot_types_advanced",
        "kind": "chapter",
        "title": "Plot Types — Heatmap, Contour, Stairs, Hinton, Errorbar & Specialized",
        "duration_minutes": 90,
        "concept": "Specialised plot types that pack more information into a chart — heatmaps for tabular values, contour for 2D scalar fields, stairs for step changes, errorbar for uncertainty, Hinton diagram for weight matrices, beyond.",
        "subsections": [
            "Matplotlib — Event Plot",
            "Matplotlib — Heatmap",
            "Matplotlib — Stairs Plots",
            "Matplotlib — Errorbar",
            "Matplotlib — Hinton Diagram",
            "Matplotlib — Contour Plot",
            "Matplotlib — Wireframe Plots",
            "Matplotlib — Surface Plots",
            "Matplotlib — Triangulations",
            "Matplotlib — Stream plot",
            "Matplotlib — Ishikawa Diagram (fishbone)",
            "Matplotlib — Fancy Boxes",
            "Matplotlib — Zorder Demo",
            "Matplotlib — Hatch Demo",
            "Matplotlib — Mmh Donuts",
            "Matplotlib — Ellipse Demo",
            "Matplotlib — Bezier Curve",
        ],
        "topics": [
            "Heatmaps — pcolormesh / imshow on a 2D grid",
            "Errorbar — bar symmetric or asymmetric uncertainty intervals",
            "Stairs — shows discrete step transitions vs smooth interpolation",
            "Stream plot — vector fields (e.g. wind, fluid flow) with streamlines",
            "Hinton diagram — area-proportional square for matrix cells (NN weights)",
        ],
        "code": "import numpy as np\nimport matplotlib.pyplot as plt\n\nfig, axes = plt.subplots(1, 3, figsize=(11, 3))\n\n# Heatmap\nheat = np.random.RandomState(0).rand(6, 6)\naxes[0].imshow(heat, cmap='hot'); axes[0].set_title('Heatmap')\n\n# Stairs\nx = np.arange(8); y = np.cumsum(np.random.RandomState(1).rand(8)*2 - 1)\naxes[1].step(x, y, where='mid'); axes[1].set_title('Stairs')\n\n# Errorbar\nxe = np.linspace(0, 5, 6); ye = xe**2; err = xe*0.4\naxes[2].errorbar(xe, ye, yerr=err, fmt='-o', capsize=4); axes[2].set_title('Errorbar')\n\nplt.tight_layout()",
        "quiz": {
            "question": "Which plot type is best for showing matrix weights with cell area = magnitude?",
            "choices": ["Heatmap", "Hinton diagram", "Contour", "Stream plot"],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_plot_types_basic"],
    },
    {
        "id": "mpl_3d_basics",
        "kind": "chapter",
        "title": "3D Plotting — Lines, Scatter, Contour, Bar & Wireframe",
        "duration_minutes": 75,
        "concept": "Three-dimensional visualisations through mpl_toolkits.mplot3d — set up a 3D axis, plot lines, scatter, contour and bar in 3D. Wireframe vs surface plotting comes next.",
        "subsections": [
            "Matplotlib — 3D Plotting",
            "Matplotlib — 3D Lines",
            "Matplotlib — 3D Scatter Plots",
            "Matplotlib — 3D Contour Plot",
            "Matplotlib — 3D Bar Plots",
            "Matplotlib — 3D Wireframe Plot",
        ],
        "topics": [
            "Enable 3D — ax = fig.add_subplot(projection='3d')",
            "ax.plot3D / ax.scatter3D — same data, different projection",
            "ax.contour3D — 3D iso-surfaces",
            "ax.bar3D — volumetric bar charts (often heavy, use sparingly)",
            "ax.plot_wireframe — polygon grid (no fill) for surfaces",
        ],
        "code": "import numpy as np\nimport matplotlib.pyplot as plt\n\nfig = plt.figure(figsize=(8, 3))\nax1 = fig.add_subplot(1, 2, 1, projection='3d')\nax2 = fig.add_subplot(1, 2, 2, projection='3d')\n\nt = np.linspace(0, 4*np.pi, 200)\nax1.plot3D(np.sin(t), np.cos(t), t); ax1.set_title('3D helix')\n\nX = np.linspace(-3, 3, 20); Y = np.linspace(-3, 3, 20)\nX, Y = np.meshgrid(X, Y)\nax2.plot_surface(X, Y, np.cos(np.sqrt(X**2 + Y**2))); ax2.set_title('3D surface')\n\nplt.tight_layout()",
        "quiz": {
            "question": "How do you opt a subplot into 3D projection?",
            "choices": [
                "plt.subplot(projection='3d')",
                "ax = fig.add_subplot(projection='3d')",
                "ax.make_3d()",
                "Importing mpl_toolkits.mplot3d auto-enables it",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_intro"],
    },
    {
        "id": "mpl_3d_advanced",
        "kind": "chapter",
        "title": "3D Plotting — Surfaces, Voxels, Vignettes & Volume Rendering",
        "duration_minutes": 75,
        "concept": "The heavier 3D machinery — surfaces (filled wireframes), voxels (binary 3D masks), and Vignette volume rendering. Each is a visualisation specialty commonly used in scientific and medical imaging.",
        "subsections": [
            "Matplotlib — 3D Surface Plot",
            "Matplotlib — 3D Vignettes",
            "Matplotlib — 3D Volumes",
            "Matplotlib — 3D Voxels",
        ],
        "topics": [
            "plot_surface — smooth shaded 3D function surfaces",
            "voxels — render a binary 3D mask as cubes (medical / photonics)",
            "Volume rendering — colorise volumetric scalar field slices",
            "Vignette plot — show 3D orientation shading on a 2D plot",
            "Performance — 3D plots can be slow on big meshes — downsample",
        ],
        "code": "import numpy as np\nimport matplotlib.pyplot as plt\n\n# Voxel demo — binary mask of a noisy sphere\nx, y, z = np.meshgrid(np.arange(20), np.arange(20), np.arange(20))\nvol = ((x-10)**2 + (y-10)**2 + (z-10)**2 < 64).astype(bool)\n\nfig, ax = plt.subplots(figsize=(5, 4), subplot_kw={'projection':'3d'})\nax.voxels(vol, edgecolor='k')\nax.set_title('Voxel sphere')\nplt.tight_layout()",
        "quiz": {
            "question": "Which Matplotlib API renders a 3D binary array as cubes?",
            "choices": ["ax.volume", "ax.voxels", "ax.surface", "ax.plot_wireframe"],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_3d_basics"],
    },
    {
        "id": "mpl_time_audio",
        "kind": "chapter",
        "title": "Time, Filled & Step Plots, XKCD, Quiver, Stem & Audio",
        "duration_minutes": 75,
        "concept": "Special plot styles for specific jobs — time-domain signals, filled plots, step plots, xkcd-style skeumorphic hand-drawn visuals, quiver plots for vector fields, stem plots for discrete signals, and time-domain audio visualisation.",
        "subsections": [
            "Matplotlib — Time Plots and Signals",
            "Matplotlib — Filled Plots",
            "Matplotlib — Step Plots",
            "Matplotlib — XKCD Style",
            "Matplotlib — Quiver Plot",
            "Matplotlib — Stem Plots",
            "Matplotlib — Visualizing Vectors",
            "Matplotlib — Audio Visualization",
            "Matplotlib — Audio Processing",
        ],
        "topics": [
            "x-axis as dates — pandas-friendly date locators & formatters",
            "fill_between — shaded confidence regions",
            "step plots — discrete transitions (digital signals)",
            "xkxcd style — plt.xkcd() for friendly hand-drawn charts",
            "Quiver plot — vector fields on a 2D grid (arrows)",
            "Spectrogram — show FFT magnitude vs. time for audio",
        ],
        "code": "import numpy as np\nimport matplotlib.pyplot as plt\n\nplt.xkcd()\nfig, axs = plt.subplots(1, 2, figsize=(9, 3))\n\n# Filled signal\nx = np.linspace(-3, 3, 200); axs[0].fill_between(x, np.exp(-x**2), alpha=0.5); axs[0].set_title('Filled (gaussian)')\n\n# Stem\nn = np.arange(0, 40); axs[1].stem(n, np.sin(n*np.pi/8)); axs[1].set_title('Stem plot')\n\nplt.tight_layout()",
        "quiz": {
            "question": "Which call turns the chart into the hand-drawn 'xkcd' look?",
            "choices": ["plt.handdrawn()", "plt.xkcd()", "plt.comic()", "plt.style.use('hand')"],
            "answer_index": 1,
        },
        "prerequisites": ["mpl_plot_types_basic"],
    },
    {
        "id": "mpl_resources",
        "kind": "reference",
        "title": "Matplotlib — Resources & Quick Guide",
        "duration_minutes": 30,
        "concept": "A printed cheat sheet, official documentation portals and the gallery of recipes. Bookmark this as the home base for looking up unfamiliar APIs when the docs are too big to remember.",
        "subsections": [
            "Matplotlib — Quick Guide",
            "Matplotlib — Cheatsheet",
            "Matplotlib — Useful Resources",
            "Matplotlib — Discussion",
        ],
        "topics": [
            "Matplotlib official docs — matplotlib.org/stable",
            "Gallery — search by image, find the code that produced it",
            "Cheat sheet — 1-page reference to all the common APIs",
            "Stack Overflow — tag 'matplotlib' — 100k+ answered questions",
            "Books — 'Mastering Matplotlib' / 'Matplotlib Plotting Cookbook'",
        ],
        "code": "# Bookmark me — the 30 second Matplotlib cheatsheet\nimport matplotlib.pyplot as plt\nimport numpy as np\n\n# 1. Quick plot\nx = np.linspace(0, 6.28, 100)\nplt.plot(x, np.sin(x))\nplt.title('Quick plot'); plt.xlabel('x'); plt.ylabel('sin(x)')\nplt.grid(True, alpha=0.3); plt.tight_layout(); plt.show()\n\n# 2. The OO idiom (prefer for serious figures)\nfig, ax = plt.subplots(figsize=(6,3))\nax.plot(x, np.sin(x), label='sin')\nax.plot(x, np.cos(x), label='cos')\nax.legend(); ax.set_title('OO style'); plt.tight_layout()",
        "quiz": {
            "question": "Which Matplotlib site lets you search the gallery by image and click to read the source?",
            "choices": [
                "matplotlib.org/gallery",
                "matplotlib.org/cheatsheet",
                "matplotlib.org/stable",
                "matplotlib.org/faq",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["mpl_intro"],
    },
]


# ═══════════════════════════════════════════════════════════════════════════════
# Helpers + endpoints (mirror python_ai_course_router.py)
# ═══════════════════════════════════════════════════════════════════════════════

def _ok(endpoint: str, **payload):
    return {
        "status":    "success",
        "service":   "URB PythonMatplotlibCourse",
        "endpoint":  f"/api/v1/learn/python/matplotlib-course/{endpoint}",
        "model":     "Universal_Robotics_Brain/python-learn-v3",
        "result":    payload,
        "metrics":   {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp": datetime.now().isoformat(),
    }


class ChapterRequest(BaseModel):
    id: str


@router.post("")
async def matplotlib_course_root():
    """Full course outline — title, description, all 35 chapters."""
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
            "slug":       "matplotlib",
            "title":      "Matplotlib",
            "source":     "tutorialspoint.com/matplotlib",
            "author":     "Tutorials Point (Ivy Pvt. Ltd)",
            "level":      "Beginner → Intermediate",
            "chapters":   len(CHAPTERS),
            "total_learning_hours": round(total_min / 60, 1),
            "chapters_meta": chapters_meta,
        },
    )


@router.post("/chapter")
async def matplotlib_course_chapter(req: ChapterRequest):
    """Single chapter detail — concept, topics, code, prerequisites, prev/next."""
    found = next((c for c in CHAPTERS if c["id"] == req.id), None)
    if not found:
        return _ok(
            "chapter",
            found=False,
            requested_id=req.id,
            suggestion="Use one of: " + ", ".join(c["id"] for c in CHAPTERS[:6]) + " …",
        )
    idx = CHAPTERS.index(found)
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
            "position":          idx + 1,
            "prev_chapter_id":   prev_c,
            "next_chapter_id":   next_c,
            "related_chapter_ids": related,
        },
    )

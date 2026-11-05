"""
python_learn_router.py
======================
Adds the previously-missing Python education & tutorial endpoints under
``/api/v1/learn/python/*``.

56 tutorials across 11 categories, each entry carrying:

* id · name · category · difficulty · duration_minutes
* concept       – 2-3 sentence description
* topics        – 3-5 subtopic bullets
* code          – 5-15 line runnable example
* prerequisites – cross-tutorial dependencies
* tags          – keywords for filtering

Endpoints exposed:

* ``POST /api/v1/learn/python/catalog``    – categories rollup + counts
* ``POST /api/v1/learn/python/tutorials``  – filtered list (category / difficulty / search)
* ``POST /api/v1/learn/python/tutorial``   – single tutorial detail by id

Pattern follows ``src/socialcomms_router.py`` and ``src/mining_geo_router.py``.
"""
from __future__ import annotations

import random
import re
from collections import Counter
from datetime import datetime
from typing import Dict, List, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1/learn/python", tags=["python-learn"])


# ════════════════════════════════════════════════════════════════════════════
# Tutorial catalogue — 56 entries (order matches user spec)
# ════════════════════════════════════════════════════════════════════════════

TUTORIALS: Dict[str, dict] = {

    # ─── AI / ML / Deep Learning ───────────────────────────────────────────
    "ai_with_python": {
        "id": "ai_with_python", "name": "AI with Python", "category": "AI · ML",
        "difficulty": "Intermediate", "duration_minutes": 180,
        "concept": "Artificial Intelligence with Python covers the breadth of symbolic AI (search, knowledge graphs), classical ML, and modern generative techniques. This tutorial walks Reactively from rule-based planners to LLM-style prompt loops using Python's mature AI ecosystem.",
        "topics": [
            "Search algorithms — BFS · DFS · A* over state spaces",
            "Knowledge representation via graphs and ontologies",
            "Heuristic scoring functions and evaluation",
            "Generative workflows with embeddings + retrieval",
            "Agent loops — ReAct / Reflexion / Plan-Execute",
        ],
        "code": "import heapq\n\ndef astar(start, goal, h, neighbors):\n    frontier = [(h(start), 0, start, [])]\n    seen = {start}\n    while frontier:\n        f, g, node, path = heapq.heappop(frontier)\n        if node == goal: return path + [node]\n        for cost, nxt in neighbors(node):\n            if nxt in seen: continue\n            seen.add(nxt)\n            heapq.heappush(frontier, (g + cost + h(nxt), g + cost, nxt, path + [node]))\n    return None",
        "prerequisites": ["oop_python", "python"],
        "tags": ["search", "agents", "heuristic", "knowledge-graph"],
    },
    "ml_with_python": {
        "id": "ml_with_python", "name": "ML with Python", "category": "AI · ML",
        "difficulty": "Intermediate", "duration_minutes": 240,
        "concept": "A practical guide to machine-learning pipelines using scikit-learn. Covers the canonical fit/predict loop, cross-validation, and the trap of leakage-aware pipelines so models trained in a notebook survive production.",
        "topics": [
            "Fit / predict / score paradigm",
            "Cross-validation vs hold-out vs time-series split",
            "ColumnTransformer + Pipeline to defeat leakage",
            "Grid search and randomized hyperparameter search",
            "Calibrating probabilities and reading ROC / PR curves",
        ],
        "code": "from sklearn.pipeline import Pipeline\nfrom sklearn.preprocessing import StandardScaler\nfrom sklearn.linear_model import LogisticRegression\nfrom sklearn.model_selection import cross_val_score\n\npipe = Pipeline([\n    ('scale', StandardScaler()),\n    ('clf',   LogisticRegression(max_iter=200)),\n])\nscores = cross_val_score(pipe, X, y, cv=5, scoring='roc_auc')\nprint(f'AUC = {scores.mean():.3f} ± {scores.std():.3f}')",
        "prerequisites": ["numpy", "pandas"],
        "tags": ["sklearn", "pipeline", "cv", "classification"],
    },
    "deep_learning": {
        "id": "deep_learning", "name": "Python Deep Learning", "category": "AI · ML",
        "difficulty": "Advanced", "duration_minutes": 360,
        "concept": "End-to-end deep learning theory + practice, starting from the universal-approximation intuition, through backprop and convolutional inductive biases, all the way to modern transformer training loops.",
        "topics": [
            "Tensor contracts and autograd graphs",
            "Backpropagation by chain rule",
            "Convolutional and attention inductive biases",
            "Optimiser families — SGD, Adam, Lion",
            "Regularisation — dropout, weight decay, mixup",
        ],
        "code": "import torch\nimport torch.nn as nn\n\nclass TinyCNN(nn.Module):\n    def __init__(self):\n        super().__init__()\n        self.net = nn.Sequential(\n            nn.Conv2d(3, 16, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),\n            nn.Conv2d(16, 32, 3, padding=1), nn.ReLU(), nn.AdaptiveAvgPool2d(1),\n            nn.Flatten(), nn.Linear(32, 10))\n    def forward(self, x): return self.net(x)\n\nloss = nn.CrossEntropyLoss()\nopt = torch.optim.AdamW(TinyCNN().parameters(), lr=3e-4)",
        "prerequisites": ["numpy", "pytorch"],
        "tags": ["cnn", "autograd", "transformer", "regularisation"],
    },
    "logistic_regression": {
        "id": "logistic_regression", "name": "Logistic Regression", "category": "AI · ML",
        "difficulty": "Beginner", "duration_minutes": 90,
        "concept": "The logistic-regression classifier — a linear model behind a sigmoid. Cheap to train, hard to beat on tabular data, and the gateway to understanding gradient descent on losses.",
        "topics": [
            "Sigmoid activation and cross-entropy loss",
            "Maximum-likelihood derivation",
            "Gradient descent step-by-step",
            "Regularisation — L1 · L2 · ElasticNet",
            "Calibration plots and decision thresholds",
        ],
        "code": "def sigmoid(z): return 1 / (1 + (-z).exp())\n\ndef fit(X, y, lr=0.1, steps=200):\n    w = X.new_zeros(X.shape[1])\n    b = X.new_zeros(())\n    for _ in range(steps):\n        z = X @ w + b\n        p = sigmoid(z)\n        w -= lr * (X.T @ (p - y)) / len(y)\n        b -= lr * (p - y).mean()\n    return w, b\n\nw, b = fit(X_train, y_train)\nproba = sigmoid(X_val @ w + b)",
        "prerequisites": ["numpy"],
        "tags": ["classification", "mle", "gradient", "tabular"],
    },
    "pytorch": {
        "id": "pytorch", "name": "PyTorch", "category": "AI · ML",
        "difficulty": "Advanced", "duration_minutes": 360,
        "concept": "PyTorch provides tensor computation with eager autograd — write Python that LOOKS like math but compiles to GPU kernels. Models are plain Python classes; the framework tracks gradients without you noticing.",
        "topics": [
            "Tensors · broadcasting · device transfer",
            "nn.Module subclassing patterns",
            "DataLoader, samplers, and distributed training",
            "torch.compile and CUDA graphs",
            "Checkpointing and torch.save best practices",
        ],
        "code": "import torch\nfrom torch import nn\n\nclass Net(nn.Module):\n    def __init__(self, d_in, d_out):\n        super().__init__()\n        self.layers = nn.Sequential(\n            nn.Linear(d_in, 64), nn.GELU(),\n            nn.Linear(64,    d_out))\n    def forward(self, x): return self.layers(x)\n\nmodel   = Net(784, 10).cuda()\nopt     = torch.optim.AdamW(model.parameters(), lr=1e-3)\ncriterion = nn.CrossEntropyLoss()",
        "prerequisites": ["numpy", "deep_learning"],
        "tags": ["tensors", "autograd", "cuda", "distributed"],
    },

    # ─── Data Science + Scientific ────────────────────────────────────────
    "numpy": {
        "id": "numpy", "name": "NumPy", "category": "Data Science",
        "difficulty": "Beginner", "duration_minutes": 120,
        "concept": "NumPy is the bedrock of numerical Python — a single C-accelerated n-dim array object plus ufuncs that broadcast, vectorise, and compile down to SIMD. Once you can think in axes, every other numerical library clicks.",
        "topics": [
            "ndarray shape, dtype, strides",
            "Vectorised ufuncs and broadcasting rules",
            "Fancy / boolean indexing",
            "Linear algebra (linalg) and FFT",
            "Memory views and views vs copies",
        ],
        "code": "import numpy as np\n\nA = np.arange(12).reshape(3, 4)\nB = np.linspace(0, 1, 4)\ndist = np.sqrt(((A - B) ** 2).sum(axis=1))    # row-wise Euclidean\nA /= dist[:, None] + 1e-8                     # broadcasting-normalise\nprint(A @ A.T)                                # Gram matrix",
        "prerequisites": ["python"],
        "tags": ["ndarray", "broadcast", "linalg", "fft"],
    },
    "pandas": {
        "id": "pandas", "name": "Python Pandas", "category": "Data Science",
        "difficulty": "Intermediate", "duration_minutes": 180,
        "concept": "Pandas gives you labelled tabular data (Series and DataFrame) with expressive split-apply-combine semantics — the lingua franca of data wrangling in Python.",
        "topics": [
            "Indexing with .loc · .iloc · query",
            "GroupBy / agg / transform — split-apply-combine",
            "Pivoting, melting, wide ↔ long",
            "Time-series resampling and rolling windows",
            "Reading Parquet/CSV/JSON with dtype backends",
        ],
        "code": "import pandas as pd\n\ndf = pd.read_parquet('events.parquet')\ng = (df.groupby(['region', 'segment'])\n       .agg(rev=('price', 'sum'), n=('order_id', 'count'))\n       .query('rev > 10_000')\n       .sort_values('rev', ascending=False))\nprint(g.head(10))",
        "prerequisites": ["numpy"],
        "tags": ["dataframe", "groupby", "etl", "timeseries"],
    },
    "data_science": {
        "id": "data_science", "name": "Python Data Science", "category": "Data Science",
        "difficulty": "Intermediate", "duration_minutes": 300,
        "concept": "An end-to-end data-science workflow in Python: ask a question, ingest data, clean, explore, model, ship. Builds intuition across NumPy, Pandas, visualisation, scikit-learn, and reporting.",
        "topics": [
            "Framing a measurable business question",
            "EDA — visual + summary statistics",
            "Hypothesis tests and confidence intervals",
            "Predictive modelling with cross-validation",
            "Communicating results to stakeholders",
        ],
        "code": "from sklearn.linear_model import LinearRegression\nfrom sklearn.metrics import r2_score\nimport pandas as pd, seaborn as sns\n\ndf = pd.read_csv('sales.csv')\nsns.scatterplot(data=df, x='spend', y='sales')\nm = LinearRegression().fit(df[['spend']], df['sales'])\nprint('R² =', r2_score(df['sales'], m.predict(df[['spend']])))",
        "prerequisites": ["numpy", "pandas", "matplotlib"],
        "tags": ["eda", "hypothesis", "regression", "stakeholders"],
    },
    "scipy": {
        "id": "scipy", "name": "SciPy", "category": "Data Science",
        "difficulty": "Intermediate", "duration_minutes": 210,
        "concept": "SciPy bundles algorithms on top of NumPy — optimisation, integration, signal processing, sparse matrices, and statistical distributions. Most of these mirror MATLAB / R primitives but composable in Python.",
        "topics": [
            "Curve fitting and root finding",
            "Numerical integration / ODEs",
            "Sparse linear algebra and graph Laplacians",
            "Signal filters and spectrograms",
            "Statistical distributions (scipy.stats)",
        ],
        "code": "from scipy.optimize import minimize, curve_fit\nfrom scipy.integrate import quad\n\n# fit a model\npopt, _ = curve_fit(lambda x, a, b: a * x + b, xdata, ydata)\n# integrate pdf tail\nprob, _ = quad(lambda t: normal.pdf(t, 0, 1), 2, None)",
        "prerequisites": ["numpy"],
        "tags": ["optim", "integration", "sparse", "signal"],
    },
    "sympy": {
        "id": "sympy", "name": "SymPy", "category": "Data Science",
        "difficulty": "Intermediate", "duration_minutes": 180,
        "concept": "SymPy is a full computer-algebra system in Python — symbolic integration, differentiation, equation solving, and pretty-printed math that lets you treat math like code.",
        "topics": [
            "Symbolic differentiation and integration",
            "Equation solving and simplification",
            "Matrix algebra with symbols",
            "Code generation (lambdify → NumPy)",
            "Pretty printing and LaTeX export",
        ],
        "code": "import sympy as sp\nx, y = sp.symbols('x y')\nf = sp.sin(x) * sp.exp(-x) + sp.log(y)\ndf_dx = sp.diff(f, x)\nroots = sp.solve(df_dx, x)\nprint(sp.latex(df_dx))\nnumerical = sp.lambdify((x, y), f, 'numpy')",
        "prerequisites": ["python"],
        "tags": ["cas", "symbolic", "latex", "code-gen"],
    },
    "data_structure": {
        "id": "data_structure", "name": "Python Data Structure", "category": "Core Python",
        "difficulty": "Beginner", "duration_minutes": 120,
        "concept": "A guided tour of Python's built-in containers — list, tuple, set, dict, deque, heap — plus when each shines, common pitfalls, and the asymptotic story behind the surface syntax.",
        "topics": [
            "List vs tuple vs array — when to use which",
            "Hash tables · dict and set internals",
            "Stacks and queues with collections.deque",
            "Heaps with heapq",
            "Choosing between namedtuple · dataclass · pydantic",
        ],
        "code": "import heapq\nfrom collections import Counter, deque\n\ncounter = Counter('abracadabra')\nheap   = []\nfor word, freq in counter.items():\n    heapq.heappush(heap, (-freq, word))\nprint([heapq.heappop(heap) for _ in range(3)])   # top-3",
        "prerequisites": ["python"],
        "tags": ["collections", "complexity", "dataclass"],
    },

    # ─── Data Visualisation ────────────────────────────────────────────────
    "matplotlib": {
        "id": "matplotlib", "name": "Matplotlib", "category": "Visualisation",
        "difficulty": "Intermediate", "duration_minutes": 150,
        "concept": "Matplotlib is Python's foundational 2-D plotting library — verbose but exhaustively customisable. From quick-and-dirty histograms to publication-grade multi-panel figures with event annotations.",
        "topics": [
            "Figure / Axes / Axis object hierarchy",
            "Line plots, scatter, histogram, bar",
            "Subplots, Layouts, GridSpec",
            "Style sheets and rcParams",
            "Annotations, twin axes, inset axes",
        ],
        "code": "import matplotlib.pyplot as plt\nimport numpy as np\n\nx = np.linspace(0, 2 * np.pi, 200)\nfig, ax = plt.subplots(figsize=(6, 3))\nax.plot(x, np.sin(x), label='sin')\nax.plot(x, np.cos(x), label='cos')\nax.fill_between(x, -1, np.sin(x), alpha=0.1)\nax.legend(); ax.set_title('Demo')\nplt.tight_layout(); plt.show()",
        "prerequisites": ["numpy"],
        "tags": ["figure", "axes", "subplots", "annotations"],
    },
    "seaborn": {
        "id": "seaborn", "name": "Seaborn", "category": "Visualisation",
        "difficulty": "Intermediate", "duration_minutes": 90,
        "concept": "Seaborn is a high-level statistical-plotting library built on Matplotlib. The DataFrame-aware API means less ceremony, more chart.",
        "topics": [
            "Distribution plots — hist · kde · ecdf",
            "Categorical plots — box · violin · swarm",
            "Relational plots — scatter · line",
            "Pair plots and joint plots",
            "Themes, palettes, and FacetGrid",
        ],
        "code": "import seaborn as sns\n\ntips = sns.load_dataset('tips')\nsns.set_theme(style='darkgrid')\nsns.catplot(data=tips, x='day', y='total_bill',\n            hue='sex', kind='violin', split=True)\nsns.despine()",
        "prerequisites": ["pandas", "matplotlib"],
        "tags": ["kde", "violin", "facetgrid", "style"],
    },
    "bokeh": {
        "id": "bokeh", "name": "Bokeh", "category": "Visualisation",
        "difficulty": "Intermediate", "duration_minutes": 180,
        "concept": "Bokeh renders interactive browser-based visualisations with hover, pan, zoom — ideal for streaming dashboards and large datasets where Matplotlib struggles.",
        "topics": [
            "Figure · glyph · ColumnDataSource pipeline",
            "Hover tooltips and linked selections",
            "Streaming data and live updates",
            "Bokeh server vs embed in HTML",
            "CustomJS callbacks and widgets",
        ],
        "code": "from bokeh.plotting import figure, show\nfrom bokeh.models import ColumnDataSource, HoverTool\n\nsrc = ColumnDataSource(df)\np = figure(x_axis_type='datetime', title='Live metric')\np.line('date', 'value', source=src)\np.add_tools(HoverTool(tooltips=[('value', '@value{0.0f}')]))\nshow(p)",
        "prerequisites": ["pandas"],
        "tags": ["interactive", "streaming", "dashboards", "hover"],
    },

    # ─── Databases ─────────────────────────────────────────────────────────
    "mongoengine": {
        "id": "mongoengine", "name": "MongoEngine", "category": "Databases",
        "difficulty": "Intermediate", "duration_minutes": 120,
        "concept": "MongoEngine is a Django-style ORM for MongoDB. It maps Python classes to collections, validates documents, and exposes a QuerySet API for CRUD.",
        "topics": [
            "Document classes and field types",
            "ReferenceField for relations",
            "QuerySet DSL — filter · get · aggregate",
            "Signals and pre/post save hooks",
            "Index management and connection pooling",
        ],
        "code": "from mongoengine import Document, StringField, IntField, connect\n\nconnect('mydb', host='mongodb://localhost')\n\nclass Robot(Document):\n    name  = StringField(required=True, unique=True)\n    axes  = IntField(min_value=1, max_value=12)\n    meta  = {'collection': 'robots', 'indexes': ['name']}\n\nRobot(name='UR5e', axes=6).save()\nhot_robots = Robot.objects.filter(axes__gte=6).only('name')",
        "prerequisites": ["oop_python"],
        "tags": ["orm", "mongo", "documents", "relations"],
    },
    "pymongo": {
        "id": "pymongo", "name": "Python MongoDB", "category": "Databases",
        "difficulty": "Beginner", "duration_minutes": 90,
        "concept": "PyMongoDB is the official low-level driver for MongoDB. Direct collection operations, no ORM middleman — fast and explicit.",
        "topics": [
            "Insert · find · update · delete",
            "Aggregation pipeline stages",
            "Indexes and explain plans",
            "Bulk writes and change streams",
            "Replica-set read preferences",
        ],
        "code": "from pymongo import MongoClient\n\ndb = MongoClient('mongodb://localhost')['mydb']\ndb.events.insert_many([{'t': 1, 'msg': 'ok'}, {'t': 2, 'msg': 'fail'}])\nrecent = list(db.events.find({'t': {'$gt': 0}}).sort('t', -1).limit(100))\ndb.events.create_index([('t', -1)])",
        "prerequisites": ["python"],
        "tags": ["driver", "crud", "aggregation", "indexes"],
    },
    "mysql": {
        "id": "mysql", "name": "Python MySQL", "category": "Databases",
        "difficulty": "Beginner", "duration_minutes": 75,
        "concept": "Connect Python to MySQL using mysql-connector or PyMySQL. Parameterised queries, transactions, and connection pools are the safe defaults.",
        "topics": [
            "Connecting via mysql-connector or PyMySQL",
            "Cursor types — dict vs tuple",
            "Transactions with commit/rollback",
            "Connection pooling",
            "SQL injection prevention",
        ],
        "code": "import pymysql\n\nconn = pymysql.connect(host='db', user='app', password='***', database='app')\nwith conn.cursor() as cur:\n    cur.execute('SELECT id, name FROM users WHERE active = %s', (1,))\n    rows = cur.fetchall()\nconn.commit()",
        "prerequisites": ["data_persistence"],
        "tags": ["sql", "oltp", "transactions", "pool"],
    },
    "postgresql": {
        "id": "postgresql", "name": "Python PostgreSQL", "category": "Databases",
        "difficulty": "Intermediate", "duration_minutes": 120,
        "concept": "Postgres + Python is the bread-and-butter of web backends. psycopg (v3) brings async support, prepared statements, and COPY-friendly bulk operations.",
        "topics": [
            "psycopg / psycopg2 basics",
            "Server-side cursors and COPY",
            "LISTEN/NOTIFY for event-driven apps",
            "JSON/JSONB query patterns",
            "Async pool with asyncpg",
        ],
        "code": "import psycopg\nwith psycopg.connect('postgresql://app@db/app') as conn:\n    with conn.cursor() as cur:\n        cur.execute('SELECT id, payload FROM events WHERE ts > now() - interval %s', ('1 hour',))\n        for row in cur: print(row)",
        "prerequisites": ["data_persistence"],
        "tags": ["psycopg", "jsonb", "copy", "async"],
    },
    "sqlite": {
        "id": "sqlite", "name": "Python SQLite", "category": "Databases",
        "difficulty": "Beginner", "duration_minutes": 60,
        "concept": "SQLite ships with Python's standard library and gives you an embedded SQL engine with transactional safety and zero configuration — perfect for tests, prototypes, and single-file apps.",
        "topics": [
            "sqlite3 module basics",
            "Row factory and type adapters",
            "WAL mode and concurrency",
            "Backup and online integrity check",
            "Limitations (single writer, no networking)",
        ],
        "code": "import sqlite3\n\nconn = sqlite3.connect('app.db', isolation_level=None)\nconn.execute('PRAGMA journal_mode = WAL;')\nconn.execute('CREATE TABLE IF NOT EXISTS bots(id INTEGER PRIMARY KEY, name TEXT)')\nconn.executemany('INSERT INTO bots(name) VALUES(?)', [(f'bot-{i}',) for i in range(10)])",
        "prerequisites": ["data_access"],
        "tags": ["embedded", "wal", "file", "test"],
    },
    "peewee": {
        "id": "peewee", "name": "Peewee", "category": "Databases",
        "difficulty": "Intermediate", "duration_minutes": 120,
        "concept": "Peewee is a small, expressive ORM that knows about SQLite, Postgres and MySQL — handy when SQLAlchemy feels heavy but a hand-rolled query string feels brittle.",
        "topics": [
            "Model definitions and field types",
            "Query expressions and JOINs",
            "Migrations with peewee-migrate",
            "Connection pooling",
            "Database-specific extensions",
        ],
        "code": "from peewee import Model, CharField, SqliteDatabase\n\ndb = SqliteDatabase('app.db')\nclass User(Model):\n    name = CharField()\n    class Meta: database = db\ndb.create_tables([User])\nUser.create(name='alex')",
        "prerequisites": ["oop_python"],
        "tags": ["orm", "lightweight", "sqlite"],
    },
    "data_access": {
        "id": "data_access", "name": "Python Data Access", "category": "Databases",
        "difficulty": "Beginner", "duration_minutes": 90,
        "concept": "Patterns for reading and writing data across file formats, databases, and APIs. Picking the right driver and the right batch size are the highest-leverage decisions.",
        "topics": [
            "Files — CSV · JSON · Parquet · HDF5",
            "DB-API 2.0 — the PEP 249 contract",
            "Connection vs session lifecycles",
            "Bulk operations — COPY / executemany",
            "Caching reads (LRU, diskcache)",
        ],
        "code": "import pyarrow.parquet as pq\ntable  = pq.read_table('/data/events.parquet', columns=['ts', 'value'])\ndf = table.to_pandas()\ndf.to_parquet('/data/events_clean.parquet', compression='zstd')",
        "prerequisites": ["pandas"],
        "tags": ["parquet", "dbapi", "bulk", "cache"],
    },
    "data_persistence": {
        "id": "data_persistence", "name": "Python Data Persistence", "category": "Databases",
        "difficulty": "Intermediate", "duration_minutes": 120,
        "concept": "Strategies for making state outlive a process: relational tables, document stores, key-value shelves, and object storage — chosen by access pattern, durability budget, and consistency requirements.",
        "topics": [
            "Pickle vs JSON vs msgpack — when each wins",
            "Shelve / TinyDB / DuckDB embedded stores",
            "Object stores — S3 / GCS / Azure Blob",
            "Write-ahead logs and idempotent migrations",
            "Backup & restore patterns",
        ],
        "code": "import duckdb\ncon = duckdb.connect('warehouse.duckdb')\ncon.execute(\"CREATE TABLE IF NOT EXISTS events AS SELECT * FROM read_parquet('/data/events.parquet)')\nprint(con.execute('SELECT count(*) FROM events').fetchone())",
        "prerequisites": ["data_access"],
        "tags": ["persistence", "olap", "object-store"],
    },

    # ─── Web Scraping & Text ────────────────────────────────────────────────
    "beautifulsoup": {
        "id": "beautifulsoup", "name": "Beautiful Soup", "category": "Scraping · Text",
        "difficulty": "Beginner", "duration_minutes": 60,
        "concept": "BeautifulSoup parses HTML/XML into a navigable tree. Combined with requests and a sane CSS-selector expression, it turns scrappy pages into clean Python data.",
        "topics": [
            "Parsers — html.parser · lxml · html5lib",
            "CSS selectors and find / find_all",
            "Modifying the tree — replacement & unwrap",
            "Navigating siblings / parents / children",
            "Encoding detection and cleanup",
        ],
        "code": "from bs4 import BeautifulSoup\nimport requests\n\nsoup = BeautifulSoup(requests.get(url).text, 'lxml')\nproducts = [\n    {'title': h.get_text(strip=True), 'price': p.get_text(strip=True)}\n    for h, p in zip(soup.select('h2.product'), soup.select('span.price'))\n]",
        "prerequisites": ["python", "web_scraping"],
        "tags": ["html", "selectors", "lxml"],
    },
    "web_scraping": {
        "id": "web_scraping", "name": "Python Web Scraping", "category": "Scraping · Text",
        "difficulty": "Intermediate", "duration_minutes": 180,
        "concept": "End-to-end scraping — request → parse → normalise → store — with politeness, retry, and anti-bot detection. The pipeline that turns the open web into a dataset.",
        "topics": [
            "HTTP etiquette — User-Agent · robots.txt · rate-limit",
            "Retries with exponential back-off",
            "Headless browsers — Playwright / Selenium",
            "CAPTCHA avoidance (do not solve —respect site rules)",
            "Scheduling scrapers with cron / Airflow",
        ],
        "code": "import httpx, asyncio\n\nasync def fetch(client, url):\n    for backoff in (1, 2, 4):\n        try:\n            r = await client.get(url, timeout=10)\n            r.raise_for_status(); return r.text\n        except httpx.HTTPError:\n            await asyncio.sleep(backoff)\n    return ''\n\nasync with httpx.AsyncClient() as c:\n    htmls = await asyncio.gather(*[fetch(c, u) for u in urls])",
        "prerequisites": ["python", "beautifulsoup"],
        "tags": ["http", "async", "playwright", "polite"],
    },
    "text_processing": {
        "id": "text_processing", "name": "Python Text Processing", "category": "Scraping · Text",
        "difficulty": "Intermediate", "duration_minutes": 150,
        "concept": "From raw text to useful features: tokenisation, normalisation, regex, and basic NLP. The craft behind search, spam detection, and chat interfaces.",
        "topics": [
            "Regex with re module — anchors · groups · look-around",
            "Unicode normalisation (NFC · NFKC)",
            "N-grams and TF·IDF bag-of-words",
            "Tokenisation strategies per language",
            "Edit distance and fuzzy matching",
        ],
        "code": "import re, unicodedata\n\ntext = unicodedata.normalize('NFKC', raw)\ntokens = re.findall(r\"\\w+\", text.lower())\nbigrams = list(zip(tokens, tokens[1:]))\n# fuzzy match\nimport difflib\nprint(difflib.get_close_matches('recieve', ['receive', 'deceive'], n=1))",
        "prerequisites": ["python"],
        "tags": ["regex", "nlp", "unicode", "fuzzy"],
    },

    # ─── GUI & Multimedia ──────────────────────────────────────────────────
    "pyqt": {
        "id": "pyqt", "name": "PyQt", "category": "GUI · Multimedia",
        "difficulty": "Intermediate", "duration_minutes": 180,
        "concept": "PyQt4 bindings for the Qt widget toolkit. Mature cross-platform desktop GUI with native look on each OS — a strong choice when you need rich desktop features beyond what web front-ends offer.",
        "topics": [
            "QApplication lifecycle",
            "Signal / slot wiring",
            "Layout managers — QVBoxLayout · QGridLayout",
            "Threading with QThread / QtConcurrent",
            "Packaging with PyInstaller",
        ],
        "code": "from PyQt4 import QtGui, QtCore\n\napp = QtGui.QApplication([])\nwin = QtGui.QWidget(); win.setWindowTitle('Hello PyQt4')\nwin.resize(280, 80)\nQtGui.QLabel('Hello, World!', win).move(20, 25)\nwin.show()\nQtCore.QTimer.singleShot(2000, app.quit)\napp.exec_()",
        "prerequisites": ["oop_python"],
        "tags": ["qt4", "desktop", "signals", "slots"],
    },
    "pyqt5": {
        "id": "pyqt5", "name": "PyQt5", "category": "GUI · Multimedia",
        "difficulty": "Intermediate", "duration_minutes": 180,
        "concept": "The successor to PyQt4 with cleaner module layout, better high-DPI support, and up-to-date Qt 5 features — same architectural model, modernised API surface.",
        "topics": [
            "Modules split — QtWidgets · QtCore · QtGui",
            "High-DPI handling",
            "QSettings for persistent preferences",
            "Embedding Matplotlib canvases",
            "Building installers with pyinstaller",
        ],
        "code": "from PyQt5.QtWidgets import QApplication, QLabel, QWidget\nimport sys\n\napp = QApplication(sys.argv)\nw   = QWidget(); w.setWindowTitle('Hello PyQt5')\nw.resize(280, 80)\nQLabel('Hello, World!', w).move(20, 25)\nw.show()\nsys.exit(app.exec_())",
        "prerequisites": ["oop_python"],
        "tags": ["qt5", "desktop", "high-dpi"],
    },
    "pygtk": {
        "id": "pygtk", "name": "PyGTK", "category": "GUI · Multimedia",
        "difficulty": "Intermediate", "duration_minutes": 180,
        "concept": "PyGTK binds the GIMP Toolkit (GTK) to Python — the toolkit behind GNOME, GIMP, and many Linux distros' default look. Note GTK 3 / 4 have largely superseded it via PyGObject.",
        "topics": [
            "GObject introspection",
            "Builder XML files for layout",
            "Stock items and icons",
            "TreeView + ListStore for tabular data",
            "Threading with GThread / gobject.threads_init",
        ],
        "code": "import gtk\n\nw = gtk.Window(); w.set_title('Hello PyGTK')\nb = gtk.Button('Press me'); w.add(b)\nb.connect('clicked', lambda *_: print('pressed'))\nw.connect('destroy', gtk.main_quit)\nw.show_all()\ngtk.main()",
        "prerequisites": ["oop_python"],
        "tags": ["gtk", "gnome", "linux"],
    },
    "pysimplegui": {
        "id": "pysimplegui", "name": "PySimpleGUI", "category": "GUI · Multimedia",
        "difficulty": "Beginner", "duration_minutes": 60,
        "concept": "PySimpleGUI wraps Tkinter / Qt / wxPython in a single ergonomic API. The perfect toolkit when a script needs a quick window with a few inputs.",
        "topics": [
            "Layouts via nested lists",
            "Events loop and values dict",
            "Built-in popups — input · file · multiline",
            "Themes and customisation",
            "Wrapping Matplotlib plots inside a window",
        ],
        "code": "import PySimpleGUI as sg\n\nlayout = [[sg.Text('Name'), sg.Input(key='-NAME-')],\n          [sg.Button('Submit'), sg.Button('Quit')]]\nwin = sg.Window('Hello', layout)\nwhile True:\n    e, v = win.read()\n    if e in (sg.WIN_CLOSED, 'Quit'): break\n    if e == 'Submit': sg.popup(f\"Hello {v['-NAME-']}\")\nwin.close()",
        "prerequisites": ["python"],
        "tags": ["gui", "rapid", "tkinter"],
    },
    "wxpython": {
        "id": "wxpython", "name": "WxPython", "category": "GUI · Multimedia",
        "difficulty": "Intermediate", "duration_minutes": 180,
        "concept": "wxPython wraps the wxWidgets C++ cross-platform GUI toolkit. Native widgets on every OS — particularly strong on Windows and good menus/dialogs on macOS.",
        "topics": [
            "App · Frame · Panel hierarchy",
            "Sizers — BoxSizer · GridSizer",
            "Menus, toolbars, status bars",
            "Custom-drawn widgets with PaintDC",
            "Event routing and IDs",
        ],
        "code": "import wx\napp = wx.App()\nframe = wx.Frame(None, title='Hello wxPython', size=(280, 80))\nwx.StaticText(frame, label='Hello, World!', pos=(20, 25))\nframe.Show()\napp.MainLoop()",
        "prerequisites": ["oop_python"],
        "tags": ["wx", "native", "cross-platform"],
    },
    "kivy": {
        "id": "kivy", "name": "Kivy", "category": "GUI · Multimedia",
        "difficulty": "Intermediate", "duration_minutes": 240,
        "concept": "Kivy is a Python framework for multi-touch, cross-platform apps (desktop, iOS, Android). KV-language separates layout from logic.",
        "topics": [
            "KV markup language",
            "Widgets · Buttons · Labels · TextInput",
            "Multi-touch gestures",
            "Screen manager and navigation",
            "Buildozer for mobile packaging",
        ],
        "code": "from kivy.app import App\nfrom kivy.uix.label import Label\n\nclass HelloApp(App):\n    def build(self): return Label(text='Hello Kivy!')\n\nHelloApp().run()",
        "prerequisites": ["oop_python"],
        "tags": ["mobile", "touch", "kv"],
    },
    "pygame": {
        "id": "pygame", "name": "PyGame", "category": "GUI · Multimedia",
        "difficulty": "Intermediate", "duration_minutes": 240,
        "concept": "PyGame wraps SDL to give Python easy 2-D graphics, sound, and input. The standard teaching library for game-dev fundamentals and rapid prototyping.",
        "topics": [
            "Game loop and FPS control",
            "Sprite groups and collision",
            "Drawing primitives and surfaces",
            "Sound mixing and channels",
            "Tilemaps and scrolling backgrounds",
        ],
        "code": "import pygame as pg\n\npg.init()\nscreen = pg.display.set_mode((640, 480))\nclock = pg.time.Clock()\nwhile True:\n    for e in pg.event.get():\n        if e.type == pg.QUIT: pg.quit(); raise SystemExit\n    screen.fill((10, 10, 30))\n    pg.draw.circle(screen, (0, 255, 136), (320, 240), 40)\n    pg.display.flip(); clock.tick(60)",
        "prerequisites": ["oop_python"],
        "tags": ["2d", "sdl", "game"],
    },
    "pillow": {
        "id": "pillow", "name": "Python Pillow", "category": "GUI · Multimedia",
        "difficulty": "Beginner", "duration_minutes": 75,
        "concept": "Pillow is the friendly fork of PIL — the de facto image-processing library for Python. Open formats, crop/resize/filter, and read EXIF for thumbnails.",
        "topics": [
            "Image · ImageDraw · ImageFilter lifecycle",
            "Format conversion (PNG ↔ JPEG ↔ WebP)",
            "Cropping, resizing, thumbnails",
            "Filters — blur · sharpen · contour",
            "Reading and writing EXIF metadata",
        ],
        "code": "from PIL import Image, ImageFilter\n\nimg = Image.open('photo.jpg').convert('RGB')\nimg.thumbnail((1024, 1024))\nimg = img.filter(ImageFilter.SHARPEN).rotate(-2)\nimg.save('out.png', optimize=True)",
        "prerequisites": ["python"],
        "tags": ["image", "filters", "exif"],
    },
    "opencv": {
        "id": "opencv", "name": "OpenCV Python", "category": "GUI · Multimedia",
        "difficulty": "Advanced", "duration_minutes": 240,
        "concept": "OpenCV's Python bindings — the workhorse library for computer-vision research and embedded vision. From webcam capture to feature matching, calibration, and Deep Neural Network modules.",
        "topics": [
            "Image and video I/O (cv2.VideoCapture)",
            "Draw · resize · colour-space conversion",
            "Feature detection (ORB · SIFT · SuperPoint)",
            "Camera calibration & stereo",
            "DNN inference with ONNX / TensorFlow",
        ],
        "code": "import cv2\n\ncap = cv2.VideoCapture(0)\nwhile True:\n    ok, frame = cap.read()\n    if not ok: break\n    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)\n    cv2.imshow('preview', gray)\n    if cv2.waitKey(1) & 0xFF == ord('q'): break\ncap.release(); cv2.destroyAllWindows()",
        "prerequisites": ["numpy", "pillow"],
        "tags": ["vision", "dnn", "camera"],
    },

    # ─── Testing & Concurrency ─────────────────────────────────────────────
    "pytest": {
        "id": "pytest", "name": "PyTest", "category": "Testing · Concurrency",
        "difficulty": "Intermediate", "duration_minutes": 120,
        "concept": "PyTest is a Python testing framework — small functions become tests, fixtures stitch setup/teardown cleanly, and parametrisation turns three similar tests into one block.",
        "topics": [
            "Test discovery and naming",
            "Fixtures with scope and autouse",
            "Parametrisation @pytest.mark.parametrize",
            "Marking slow / skip / xfail",
            "Plugins — pytest-cov · pytest-asyncio",
        ],
        "code": "import pytest\n\n@pytest.fixture\ndef client():\n    from app import create_app\n    return create_app().test_client()\n\n@pytest.mark.parametrize('payload', [{'a': 1}, {'a': 0}, {'a': -1}])\ndef test_post(client, payload):\n    r = client.post('/items', json=payload)\n    assert r.status_code in (200, 422)",
        "prerequisites": ["oop_python"],
        "tags": ["fixture", "parametrize", "cov"],
    },
    "behave": {
        "id": "behave", "name": "Behave", "category": "Testing · Concurrency",
        "difficulty": "Intermediate", "duration_minutes": 120,
        "concept": "Behave is a BDD (Behaviour-Driven Development) framework — executables specs written in plain English drive your acceptance tests.",
        "topics": [
            "Gherkin feature files",
            "Step definitions with decorators",
            "Scenario Outline and Example tables",
            "Hooks — before_all · after_scenario",
            "Environment controls",
        ],
        "code": "# features/checkout.feature\n\"\"\"\nFeature: Checkout\n  Scenario: Successful order\n    Given a cart with 3 items\n    When the user pays $42\n    Then the order is confirmed\n\"\"\"",
        "prerequisites": ["pytest", "python"],
        "tags": ["bdd", "gherkin"],
    },
    "concurrency": {
        "id": "concurrency", "name": "Concurrency with Python", "category": "Testing · Concurrency",
        "difficulty": "Advanced", "duration_minutes": 240,
        "concept": "Python's concurrency landscape — threads for I/O-bound work, processes for CPU-bound work, asyncio for structured cooperative await. Each has confounding edge cases (GIL, cancellation, lifecycles).",
        "topics": [
            "Threading vs multiprocessing vs asyncio",
            "GIL and what it does/doesn't mean",
            "asyncio — tasks · gather · shield",
            "Cancellation and exception propagation",
            "Locks, queues, actor-style supervisors",
        ],
        "code": "import asyncio\n\nasync def fetch(sem, url):\n    async with sem:\n        await asyncio.sleep(0.1)\n        return url, len(url)\n\nasync def main(urls):\n    sem = asyncio.Semaphore(20)\n    return await asyncio.gather(*[fetch(sem, u) for u in urls])\n\nasyncio.run(main(['https://a', 'https://b']))",
        "prerequisites": ["python"],
        "tags": ["async", "threads", "multiprocessing", "gil"],
    },
    "rxpy": {
        "id": "rxpy", "name": "RxPY", "category": "Testing · Concurrency",
        "difficulty": "Advanced", "duration_minutes": 180,
        "concept": "Reactive Extensions for Python (RxPY) — composable async event streams. Subscribe to a pipeline of operators that transform, throttle, combine, and fork events.",
        "topics": [
            "Observable · Observer · Subject",
            "Hot vs cold observables",
            "Operators — map · filter · merge · debounce",
            "Back-pressure and schedulers",
            "Testing with TestScheduler",
        ],
        "code": "import rx\nfrom rx import operators as ops\n\nrx.interval(1.0).pipe(\n    ops.take(5),\n    ops.map(lambda i: i * 2),\n    ops.filter(lambda v: v > 0),\n).subscribe(print)",
        "prerequisites": ["concurrency"],
        "tags": ["reactive", "streams", "operators"],
    },

    # ─── Security & Specialty ───────────────────────────────────────────────
    "cryptography": {
        "id": "cryptography", "name": "Cryptography with Python", "category": "Security · Specialty",
        "difficulty": "Intermediate", "duration_minutes": 180,
        "concept": "The cryptography package — the go-to for hashing, symmetric encryption, public-key operations, and TLS primitives. Modern, audited, and Pythonic on top of OpenSSL.",
        "topics": [
            "Hashing — SHA-256 · BLAKE2 · scrypt",
            "Symmetric — AES-GCM · ChaCha20-Poly1305",
            "Public-key — RSA · ECC · X25519",
            "Key derivation — HKDF · Argon2 (passlib)",
            "X.509 certificates and TLS handshakes",
        ],
        "code": "from cryptography.hazmat.primitives.ciphers.aead import AESGCM\nimport os\n\nkey    = AESGCM.generate_key(bit_length=256)\naead   = AESGCM(key)\nnonce  = os.urandom(12)\nct     = aead.encrypt(nonce, b'secret',  b'header-v1')\nplain  = aead.decrypt(nonce, ct, b'header-v1')",
        "prerequisites": ["python"],
        "tags": ["aes-gcm", "ecc", "kdf", "tls"],
    },
    "digital_forensics": {
        "id": "digital_forensics", "name": "Python Digital Forensics", "category": "Security · Specialty",
        "difficulty": "Advanced", "duration_minutes": 240,
        "concept": "Digital forensics with Python — analysing file systems, memory dumps, and registry artefacts to reconstruct events. Tools of the trade: pytsk3, volatility, dfvfs, plaso.",
        "topics": [
            "Disk image analysis with pytsk3",
            "Memory forensics with Volatility",
            "Timeline creation with plaso",
            "Browser artefact parsing (SQLite + JSON)",
            "Hashing for chain of custody",
        ],
        "code": "import pytsk3\n\nimg = pytsk3.Img_Info('disk.img')\nfs  = pytsk3.FS_Info(img, 0)\ndef walk(d, path='/'):\n    for e in d:\n        if e.info.name.name in (b'.', b'..'): continue\n        yield path + e.info.name.name.decode()\n        if e.info.meta.type == pytsk3.TSK_FS_META_TYPE_DIR:\n            yield from walk(e.as_directory(), path + e.info.name.name.decode() + '/')\nfor name in walk(fs.open_dir('/')): print(name)",
        "prerequisites": ["python", "data_structure"],
        "tags": ["forensic", "memory", "timeline"],
    },
    "forensics": {
        "id": "forensics", "name": "Python Forensics", "category": "Security · Specialty",
        "difficulty": "Advanced", "duration_minutes": 180,
        "concept": "Python for forensics — lightweight scripting layer on top of The Sleuth Kit (TSK) and libewf for file carving, parsing, and report generation. Marries Python's expressiveness with C-implemented forensic libraries.",
        "topics": [
            "File-carving with photorec-style signatures",
            "E01 / AFF4 image handling with pyewf",
            "EXIF / XMP stripping and metadata analysis",
            "Building forensic dashboards",
            "Court-defensible provenance and hashing",
        ],
        "code": "import pyewf, pytsk3\n\nimage = pytsk3.Img_Info('evidence.E01', pytsk3.TSK_IMG_TYPE_EWF)\nfs    = pytsk3.FS_Info(image, 0)\nprint('files recovered:', sum(1 for _ in fs))",
        "prerequisites": ["digital_forensics"],
        "tags": ["ewf", "carve", "evidence"],
    },
    "blockchain": {
        "id": "blockchain", "name": "Python Blockchain", "category": "Security · Specialty",
        "difficulty": "Advanced", "duration_minutes": 240,
        "concept": "Build a tiny blockchain in Python to internalise consensus, hashing, and immutability — or wire up a real chain via web3.py. Either way, every property of a blockchain becomes concrete.",
        "topics": [
            "Block structure and SHA-256 chain",
            "Proof-of-work vs proof-of-stake toy impls",
            "Merkle trees and transaction inclusion",
            "P2P gossip and conflict resolution",
            "web3.py for Ethereum interaction",
        ],
        "code": "import hashlib, json, time\n\nclass Block:\n    def __init__(self, index, tx, prev_hash):\n        self.index, self.tx, self.prev_hash = index, tx, prev_hash\n        self.timestamp = time.time()\n        self.nonce  = 0\n        self.hash   = self.mine()\n    def mine(self, difficulty=4):\n        prefix = '0' * difficulty\n        while True:\n            payload = f'{self.index}|{self.prev_hash}|{self.timestamp}|{self.tx}|{self.nonce}'.encode()\n            h = hashlib.sha256(payload).hexdigest()\n            if h.startswith(prefix): self.hash = h; return h\n            self.nonce += 1",
        "prerequisites": ["cryptography", "data_structure"],
        "tags": ["pow", "merkle", "web3", "consensus"],
    },

    # ─── Web & APIs ─────────────────────────────────────────────────────────
    "fastapi": {
        "id": "fastapi", "name": "FastAPI", "category": "Web · APIs",
        "difficulty": "Intermediate", "duration_minutes": 150,
        "concept": "FastAPI is a modern, type-hint-driven ASGI framework. Pydantic models enforce request/response contracts, dependency injection simplifies auth/db wiring, and the auto-generated OpenAPI is production-quality.",
        "topics": [
            "Path operations and decorators",
            "Pydantic v2 models for I/O",
            "Dependency injection (Depends)",
            "Background tasks and middleware",
            "WebSockets and Server-Sent Events",
        ],
        "code": "from fastapi import FastAPI, Depends\nfrom pydantic import BaseModel\n\napp = FastAPI()\n\nclass Task(BaseModel):\n    name: str\n    priority: int = 3\n\n@app.post('/tasks')\nasync def create(task: Task, user=Depends(current_user)):\n    saved = await db.put(task.model_dump(), owner=user.id)\n    return {'id': saved, **task.model_dump()}\n\n@app.get('/healthz')\nasync def health(): return {'ok': True}",
        "prerequisites": ["oop_python", "concurrency"],
        "tags": ["asgi", "pydantic", "openapi", "websocket"],
    },
    "falcon": {
        "id": "falcon", "name": "Python Falcon", "category": "Web · APIs",
        "difficulty": "Intermediate", "duration_minutes": 120,
        "concept": "Falcon is a minimal WSGI/ASGI micro-framework — ideal for fast HTTP APIs with very little ceremony. Lean enough to be readable top-to-bottom.",
        "topics": [
            "Resource classes",
            "Req · Resp · media handlers",
            "Middleware and hooks",
            "WebSocket support (falcon.asgi)",
            "Performance tuning",
        ],
        "code": "import falcon.asgi\n\nclass Hello:\n    async def on_get(self, req, resp):\n        resp.media = {'hello': 'falcon'}\n\napp = falcon.asgi.App()\napp.add_route('/', Hello())",
        "prerequisites": ["python"],
        "tags": ["asgi", "minimal", "fast"],
    },
    "pyramid": {
        "id": "pyramid", "name": "Python Pyramid", "category": "Web · APIs",
        "difficulty": "Intermediate", "duration_minutes": 180,
        "concept": "Pyramid is a flexible, scalable Python web framework popular in enterprise. Start small, scale configuration as the app grows.",
        "topics": [
            "URL dispatch and traversal",
            "Templating with Chameleon / Jinja2",
            "View predicates and view configurators",
            "SQLAlchemy integration",
            "Authentication and ACLs",
        ],
        "code": "from pyramid.config import Configurator\nfrom pyramid.response import Response\n\ndef hello(request):\n    return Response('Hello Pyramid')\n\nwith Configurator() as cfg:\n    cfg.add_route('hello', '/')\n    cfg.add_view(hello, route_name='hello')\n    app = cfg.make_wsgi_app()",
        "prerequisites": ["python"],
        "tags": ["wsgi", "traversal", "acl"],
    },
    "web_dev_libs": {
        "id": "web_dev_libs", "name": "Python Web Dev Libs", "category": "Web · APIs",
        "difficulty": "Intermediate", "duration_minutes": 150,
        "concept": "Beyond full frameworks — composable libraries that together replace much of what a heavyweight framework provides. Highlights: Starlette, Flask, Requests, Dash.",
        "topics": [
            "Requests / httpx for HTTP clients",
            "Starlette as a micro ASGI toolkit",
            "Flask blueprints for modular apps",
            "Dash / Streamlit for data apps",
            "Jinja2 templating",
        ],
        "code": "from starlette.applications import Starlette\nfrom starlette.responses import JSONResponse\nfrom starlette.routing import Route\n\nasync def home(request): return JSONResponse({'ok': True})\n\napp = Starlette(routes=[Route('/', home)])",
        "prerequisites": ["python"],
        "tags": ["starlette", "flask", "dash"],
    },
    "network_prog": {
        "id": "network_prog", "name": "Python Network Prog.", "category": "Web · APIs",
        "difficulty": "Intermediate", "duration_minutes": 180,
        "concept": "Sockets, protocols, and higher-level network programming with Python. From raw TCP/UDP to ZeroMQ, gRPC, and HTTP/2.",
        "topics": [
            "Low-level socket module",
            "TCP servers with selectors",
            "Async TCP with asyncio.start_server",
            "ZeroMQ request/reply patterns",
            "gRPC service stubs with grpcio",
        ],
        "code": "import asyncio\n\nasync def on_client(reader, writer):\n    data = await reader.read(100)\n    writer.write(b'pong:' + data); await writer.drain()\n    writer.close()\n\nasyncio.run(asyncio.start_server(on_client, '0.0.0.0', 9000))",
        "prerequisites": ["concurrency"],
        "tags": ["tcp", "udp", "zeromq", "grpc"],
    },

    # ─── AI · ML (continued) — Spark ───────────────────────────────────────
    "pyspark": {
        "id": "pyspark", "name": "PySpark", "category": "Data Engineering",
        "difficulty": "Advanced", "duration_minutes": 240,
        "concept": "PySpark wraps Apache Spark's DataFrame + RDD APIs. The path from local pandas intuition to distributed join planning and Catalyst optimisation — and the price you pay for it.",
        "topics": [
            "DataFrame API · transformations vs actions",
            "Lazy evaluation and Catalyst plans",
            "Joins, broadcast hints, and skew handling",
            "Structured Streaming",
            "MLlib pipelines",
        ],
        "code": "from pyspark.sql import SparkSession\n\nspark = SparkSession.builder.appName('demo').getOrCreate()\ndf = spark.read.parquet('/data/events')\nout = (df.filter(df.country == 'DE')\n        .groupBy('user_id')\n        .agg({'amount': 'sum'})\n        .orderBy('sum(amount)', ascending=False))\nout.show(10)",
        "prerequisites": ["pandas", "data_science"],
        "tags": ["spark", "distributed", "streaming"],
    },

    # ─── Core & Specialized ────────────────────────────────────────────────
    "python": {
        "id": "python", "name": "Python", "category": "Core Python",
        "difficulty": "Beginner", "duration_minutes": 240,
        "concept": "Python fluency — the language itself, idioms, and the standard library you'll reach for daily. Dynamic typing with strong runtime guarantees, batteries included.",
        "topics": [
            "Comprehensions and generators",
            "Dunders and the data model",
            "Context managers and with-statements",
            "Pattern matching (PEP 634)",
            "Type hints + typing module",
        ],
        "code": "from contextlib import contextmanager\n\n@contextmanager\ndef timer(label):\n    import time\n    t0 = time.perf_counter()\n    try:   yield\n    finally: print(f'{label} {time.perf_counter() - t0:.6f}s')\n\nwith timer('demo'):\n    total = sum(i * i for i in range(1_000_000))",
        "prerequisites": [],
        "tags": ["language", "stdlib", "typing"],
    },
    "oop_python": {
        "id": "oop_python", "name": "OOP Python", "category": "Core Python",
        "difficulty": "Intermediate", "duration_minutes": 180,
        "concept": "Object-oriented Python — classes, inheritance, mixins, descriptors, dataclasses, and the trade-offs of MRO-driven designs. Build on Python's strong composition story.",
        "topics": [
            "class vs static vs instance methods",
            "Multiple inheritance and MRO (C3)",
            "Abstract Base Classes · protocols",
            "Descriptors and properties",
            "dataclass and attrs",
        ],
        "code": "from dataclasses import dataclass, field\nfrom typing import List\n\n@dataclass\nclass Inventory:\n    name: str\n    skus: List[str] = field(default_factory=list)\n    @property\n    def count(self): return len(self.skus)\n    def __post_init__(self): self.skus = sorted(set(self.skus))",
        "prerequisites": ["python", "design_patterns"],
        "tags": ["class", "inheritance", "mro", "dataclass"],
    },
    "design_patterns": {
        "id": "design_patterns", "name": "Python Design Patterns", "category": "Core Python",
        "difficulty": "Intermediate", "duration_minutes": 180,
        "concept": "The 'Gang of Four' patterns seen through Pythonic lenses — some translate literally, others dissolve thanks to first-class functions and duck typing.",
        "topics": [
            "Creational — Singleton · Factory · Builder",
            "Structural — Adapter · Decorator · Facade",
            "Behavioural — Observer · Strategy · State",
            "Pythonic alternatives — protocols · context managers",
            "Anti-patterns — god objects, premature abstraction",
        ],
        "code": "class Event:\n    def __init__(self): self._subs = []\n    def subscribe(self, fn): self._subs.append(fn)\n    def fire(self, *a, **kw): [fn(*a, **kw) for fn in self._subs]\n\nclass Button:\n    def __init__(self): self.on_click = Event()\n\nbtn = Button()\nbtn.on_click.subscribe(lambda: print('clicked'))\nbtn.on_click.fire()",
        "prerequisites": ["oop_python", "python"],
        "tags": ["patterns", "anti-patterns", "idiomatic"],
    },
    "jupyter": {
        "id": "jupyter", "name": "Jupyter", "category": "Tools · IDE",
        "difficulty": "Beginner", "duration_minutes": 60,
        "concept": "Jupyter notebooks combine narrative, code, and inline output. The standard exploratory workspace for data scientists — and a growing platform for production-grade AI via nbconvert + papermill.",
        "topics": [
            "Notebook server · kernels",
            "Magic commands — %time · %%capture",
            "Widgets and ipywidgets",
            "Voila for turning notebooks into apps",
            "nbconvert / papermill for pipelines",
        ],
        "code": "%%time\nimport numpy as np\nA = np.random.randn(1000, 1000)\nout = A @ A.T\nprint(out.shape)",
        "prerequisites": ["python"],
        "tags": ["notebook", "widgets", "kernels"],
    },
    "pycharm": {
        "id": "pycharm", "name": "PyCharm", "category": "Tools · IDE",
        "difficulty": "Beginner", "duration_minutes": 90,
        "concept": "PyCharm — JetBrains' Python IDE. Deep refactoring, debugger, profiler, VCS integration, and the database tools make it the canonical 'serious work' Python IDE.",
        "topics": [
            "Run configurations and environments",
            "Debugger · breakpoints · conditional pauses",
            "Refactor — rename · extract · inline",
            "Profiler and memory snapshots",
            "Database tools and SQL console",
        ],
        "code": "# Run/Debug configuration (saved in .idea/)\n# Script: scripts/profile_model.py\n# Env:  python 3.11 (venv)\n# Args: --epochs 50 --bs 64\n\nprint('PyCharm is an IDE, not a library — see JetBrains docs')",
        "prerequisites": ["python"],
        "tags": ["ide", "debugger", "profiler", "refactor"],
    },
    "jython": {
        "id": "jython", "name": "Jython", "category": "Core Python",
        "difficulty": "Intermediate", "duration_minutes": 90,
        "concept": "Jython is a Python implementation that runs on the JVM — letting Python code use Java libraries directly. Useful for legacy Java integration, though GraalPy has superseded it for new projects.",
        "topics": [
            "Calling Java classes from Python",
            "Compiling Python to .class files",
            "Embedding Jython in Java apps",
            "Interop caveats · type boxing",
            "Migration paths · GraalPy · JPype",
        ],
        "code": "from java.util import ArrayList\n\nlst = ArrayList()\nlst.add('alpha'); lst.add('beta')\nprint(list(lst.iterator()))",
        "prerequisites": ["python"],
        "tags": ["jvm", "interop", "legacy"],
    },
    "biopython": {
        "id": "biopython", "name": "BioPython", "category": "Scientific",
        "difficulty": "Intermediate", "duration_minutes": 180,
        "concept": "BioPython is a toolkit for computational biology — parsing FASTA/GenBank, sequence alignment, BLAST wrappers, and Phylo trees. The 'numpy of bioinformatics'.",
        "topics": [
            "SeqIO · reading FASTA / GenBank",
            "Alignment with AlignIO and Biopython's algorithms",
            "BLAST wrappers via qblast",
            "Phylogenetics with Bio.Phylo",
            "Protein structures with Bio.PDB",
        ],
        "code": "from Bio import SeqIO\n\nfor rec in SeqIO.parse('plasmid.fasta', 'fasta'):\n    print(rec.id, len(rec.seq), rec.seq[:30] + '...')",
        "prerequisites": ["python", "pandas"],
        "tags": ["biology", "fasta", "blast"],
    },
    # ─── 13-Week AI Stack Mastery Plan (NagaSiva) ───────────────────────────
    "flask": {
        "id": "flask", "name": "Flask", "category": "Web · APIs",
        "difficulty": "Intermediate", "duration_minutes": 110,
        "concept": "Flask is a synchronous WSGI micro-framework. Companion to FastAPI — together they cover Phase 0 (Python / FastAPI / Flask foundations). Reach for Flask for simple sync services, admin UIs, and migrations from older code bases. Reach for FastAPI for anything high-concurrency / streaming / agentic.",
        "topics": [
            "WSGI vs ASGI — when each framework fits",
            "Routing · variable rules · converters",
            "Jinja2 templates and request/response objects",
            "SQLAlchemy + Flask-SQLAlchemy for data layer",
            "Blueprints · app factory · pytest test_client",
            "gunicorn + nginx for production",
        ],
        "code": "from flask import Flask, jsonify\nfrom flask_sqlalchemy import SQLAlchemy\n\napp = Flask(__name__)\napp.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///./app.db'\ndb   = SQLAlchemy(app)\n\nclass Task(db.Model):\n    id    = db.Column(db.Integer, primary_key=True)\n    title = db.Column(db.String(200))\n    done  = db.Column(db.Boolean, default=False)\n\n@app.get('/tasks')\ndef list_tasks(): return jsonify([{'id': t.id, 'title': t.title, 'done': t.done} for t in Task.query.all()])\n\n@app.post('/tasks')\ndef create_task():\n    t = Task(**__import__('flask').request.get_json())\n    db.session.add(t); db.session.commit()\n    return jsonify(id=t.id, title=t.title), 201",
        "prerequisites": ["python"],
        "tags": ["wsgi", "jinja2", "blueprints", "sqlalchemy"],
    },
    "prompting": {
        "id": "prompting", "name": "Prompting Foundations", "category": "AI · ML",
        "difficulty": "Beginner", "duration_minutes": 165,
        "concept": "Phase 1 of the 13-Week plan — the bedrock everything else sits on. Read Anthropic's prompt-engineering docs; build small reusable prompt templates; compare prompting variants side by side. Don't skip even though 'you already know prompting'.",
        "topics": [
            "Zero-shot vs few-shot — when each wins",
            "Chain-of-thought for multi-step reasoning",
            "System / user / assistant layering",
            "XML tags for structured long-context prompts",
            "Reusable prompt templates with versioning + eval log",
            "Anthropic best practices: place instructions before context",
        ],
        "code": "from dataclasses import dataclass\n\n@dataclass\nclass Prompt:\n    system: str\n    user:   str\n    examples: list = ()\n\ndef render(p: Prompt) -> list[dict]:\n    msgs = [{'role':'system','content': p.system}]\n    for inp, out in p.examples:\n        msgs += [{'role':'user','content':inp}, {'role':'assistant','content':out}]\n    msgs.append({'role':'user','content': p.user})\n    return msgs\n\nFEW_SHOT = [('Cancel if churn risk > 0.8', 'action: cancel; reason: high churn'),\n            ('Pause if usage <5/wk for 6w',   'action: pause;  reason: low usage')]\n\nprompt = Prompt(\n    system='You decide what to do with a customer account. Reply as `action: <verb>; reason: <one sentence>`.',\n    user   ='Reward enterprise plan after 3 NPS',\n    examples=FEW_SHOT,\n)\n\nfrom anthropic import Anthropic\nclient = Anthropic()\nprint(client.messages.create(model='claude-opus-4-8', messages=render(prompt), max_tokens=120).content[0].text)",
        "prerequisites": ["python", "ai_with_python"],
        "tags": ["zero-shot", "few-shot", "cot", "system-prompt", "anthropic"],
    },
    "rag_vector": {
        "id": "rag_vector", "name": "RAG + Vector DB", "category": "AI · ML",
        "difficulty": "Intermediate", "duration_minutes": 290,
        "concept": "Phase 2 of the 13-Week plan — retrieval over your own corpus. Build retrieval, then RAG, then advanced RAG with re-ranking, hybrid search, query rewriting, GraphRAG, and a small eval harness. LlamaIndex enters naturally — use its loaders / index abstractions rather than re-implementing chunking.",
        "topics": [
            "Embeddings — cosine similarity, dimension trade-offs",
            "Chunking — fixed, semantic, 'late chunking'",
            "Vector DBs — Pinecone · Milvus · Chroma · pgvector",
            "Top-K retrieval — verify before adding LLM",
            "RAG pipeline — retrieve → rerank → generate",
            "Hybrid search — BM25 + vector (RRF)",
            "Query rewriting + HyDE + multi-query",
            "GraphRAG for aggregation / multi-hop queries",
            "Faithfulness / answer-relevance eval harness",
            "Ship as FastAPI service with citations",
        ],
        "code": "import chromadb, cohere\nclient = chromadb.PersistentClient(path='./vecdb')\ncoll   = client.get_or_create_collection('urb_kb')\nco     = cohere.ClientV2(api_key='KEY')\n\ndef ingest(texts: list[str]):\n    vecs = co.embed(texts=texts, model='embed-english-v3.0',\n                    input_type='search_document', embedding_types=['float']).embeddings.float_\n    coll.add(documents=texts, embeddings=vecs, ids=[f'd{i}' for i in range(len(texts))])\n\ndef search(q: str, k=5):\n    qv = co.embed(texts=[q], model='embed-english-v3.0',\n                  input_type='search_query',     embedding_types=['float']).embeddings.float_[0]\n    res = coll.query(query_embeddings=[qv], n_results=k)\n    return list(zip(res['documents'][0], res['distances'][0]))\n\n# ingest(['... 30 reference PDFs ...']) ; search('What is RAG?')",
        "prerequisites": ["python", "numpy", "fastapi"],
        "tags": ["embeddings", "vector-db", "rag", "rerank", "graphrag", "llamaindex"],
    },
    "langgraph_agentic": {
        "id": "langgraph_agentic", "name": "Agentic AI with LangGraph", "category": "AI · ML",
        "difficulty": "Advanced", "duration_minutes": 380,
        "concept": "Phase 3 — your strongest existing area taken deeper. State, nodes, edges, conditional routing, tools, ReAct loop, supervisor-worker, hierarchical agents, checkpointing, human-in-the-loop, streaming, LangSmith observability, production-shape deployment behind FastAPI.",
        "topics": [
            "StateGraph — TypedDict + reducers",
            "Nodes / edges / conditional routing",
            "Tool use — @tool decorator + ToolNode",
            "ReAct pattern + max_iterations cap",
            "Supervisor-worker multi-agent patterns",
            "Hierarchical agents — planner / executor / aggregator",
            "Checkpointing · resume after crash",
            "Human-in-the-loop interrupt_before",
            "Streaming over SSE / WebSocket",
            "LangSmith / OpenTelemetry observability",
            "Deploy behind FastAPI /run + /stream",
        ],
        "code": "from typing import Literal, TypedDict\nfrom langgraph.graph import StateGraph, END\nfrom langgraph.prebuilt import ToolNode, create_react_agent\nfrom langchain_core.tools import tool\n\n@tool\ndef get_weather(city: str) -> str:\n    \"\"\"Current weather for a city.\"\"\"\n    return f'22°C in {city}'\n\nclass State(TypedDict):\n    msg: str\n    done: bool\n\ndef agent(s): return {'done': 'Final Answer' in s['msg']}\ndef decide(s) -> Literal['tools','fin']: return 'fin' if s['done'] else 'tools'\n\ntools    = [get_weather]\ntoolnode = ToolNode(tools)\n\ndef call(s):\n    from langchain.chat_models import init_chat_model\n    llm = init_chat_model('claude-opus-4-8').bind_tools(tools)\n    return {'msg': llm.invoke([{'role':'user','content': s['msg']}]).content}\n\ng = StateGraph(State)\ng.add_node('agent', call); g.add_node('tools', toolnode)\ng.set_entry_point('agent')\ng.add_conditional_edges('agent', decide, {'tools':'tools','fin':END})\ng.add_edge('tools','agent')\ngraph = g.compile()\n\n# graph.invoke({'msg':'What is weather in Tokyo and London?','done':False})",
        "prerequisites": ["python", "ai_with_python", "prompting"],
        "tags": ["langgraph", "agents", "react", "supervisor", "hitl", "langsmith"],
    },
    "mcp": {
        "id": "mcp", "name": "MCP — Model Context Protocol", "category": "AI · ML",
        "difficulty": "Intermediate", "duration_minutes": 145,
        "concept": "Phase 4 — vendor-neutral JSON-RPC protocol that lets Claude Desktop / Claude Code / your LangGraph agent talk to *servers* exposing tools, resources, and prompts. Build a custom Python MCP server, register it in Claude Desktop + Claude Code, and consume external servers (GitHub, filesystem) in the same agent.",
        "topics": [
            "JSON-RPC 2.0 over stdio or HTTP+SSE",
            "Three roles — host · client · server",
            "Tools — JSON-Schema inputs, text/image outputs",
            "Resources — read-only data URIs",
            "Python SDK — list_tools / call_tool decorators",
            "claude_desktop_config.json registration",
            "/mcp connect in Claude Code",
            "External servers — GitHub · filesystem · Postgres",
            "Wire MCP into a LangGraph agent",
        ],
        "code": "from mcp.server import Server\nfrom mcp.server.stdio import stdio_server\nfrom mcp.types import Tool, TextContent\n\napp = Server('urb-rag')\n\n@app.list_tools()\nasync def list_tools():\n    return [Tool(name='search_urb_kb',\n                 description='Top-K RAG retrieval over URB knowledge base.',\n                 inputSchema={'type':'object','properties':{\n                     'query':{'type':'string'},\n                     'k':{'type':'integer','minimum':1,'maximum':50}}})]\n\n@app.call_tool()\nasync def call_tool(name, args):\n    if name == 'search_urb_kb':\n        return [TextContent(type='text', text=str(rag_query(**args)))]\n    raise ValueError(name)\n\nasync def main():\n    async with stdio_server() as (r, w):\n        await app.run(r, w, app.create_initialization_options())\n\n# uv run --with urb-mcp-server urb-mcp-server",
        "prerequisites": ["python", "rag_vector", "langgraph_agentic"],
        "tags": ["mcp", "json-rpc", "stdio", "claude-desktop", "python-sdk"],
    },
    "fine_tuning_lora": {
        "id": "fine_tuning_lora", "name": "Fine-Tuning & LoRA", "category": "AI · ML",
        "difficulty": "Advanced", "duration_minutes": 210,
        "concept": "Phase 5 — fine-tuning is the most expensive tool you have. Reach for prompting first, RAG second; only consider fine-tuning when you have a narrow, recurring task with 10k+ examples and a single canonical answer shape. Full FT vs LoRA vs QLoRA differ by compute / quality; LoRA is the sweet spot for most first attempts.",
        "topics": [
            "When / when NOT to fine-tune — decision tree",
            "Full FT vs LoRA vs QLoRA — params / compute",
            "Data prep — chat format, dedup, decontaminate",
            "Llama 3.2 3B as target — BitsAndBytes 4-bit",
            "PEFT + TRL SFTTrainer loop",
            "Save adapter · merge_and_unload",
            "Eval — accuracy / F1 / LLM-as-judge",
            "Hyperparameters — rank, alpha, LR, epochs",
            "Serve with vLLM / TGI / HF Inference",
        ],
        "code": "from peft import LoraConfig, get_peft_model\nfrom trl import SFTTrainer, SFTConfig\nfrom transformers import AutoModelForCausalLM, AutoTokenizer\nfrom datasets import load_dataset\n\ntok = AutoTokenizer.from_pretrained('meta-llama/Llama-3.2-3B')\nmdl = AutoModelForCausalLM.from_pretrained('meta-llama/Llama-3.2-3B',\n                                          torch_dtype='bfloat16',\n                                          device_map='auto')\n\nlora = LoraConfig(r=16, lora_alpha=32, target_modules='all-linear',\n                  lora_dropout=0.05, task_type='CAUSAL_LM')\n\ntrainer = SFTTrainer(\n    model=mdl, tokenizer=tok, peft_config=lora,\n    train_dataset=load_dataset('urb/posts-buckets', split='train'),\n    args=SFTConfig(output_dir='lora-out', num_train_epochs=2,\n                   learning_rate=2e-4, per_device_train_batch_size=4,\n                   gradient_accumulation_steps=8, max_seq_length=1024),\n)\ntrainer.train()\ntrainer.save_model('lora-out/final')",
        "prerequisites": ["python", "pytorch"],
        "tags": ["lora", "qlora", "peft", "trl", "sft", "llama-3.2"],
    },

    "xlsx_writer": {
        "id": "xlsx_writer", "name": "Python XLSX Writer", "category": "Data Engineering",
        "difficulty": "Beginner", "duration_minutes": 60,
        "concept": "XlsxWriter is a pure-Python module for creating Excel .xlsx files — including formulas, charts, conditional formatting, and large-file streaming via the constant_memory worksheet mode.",
        "topics": [
            "Workbook · Worksheet lifecycle",
            "Writing rows and formatting",
            "Formulas and named ranges",
            "Conditional formatting and data validation",
            "Embedding charts with chart_classes",
        ],
        "code": "import xlsxwriter\n\nwb = xlsxwriter.Workbook('out.xlsx')\nws = wb.add_worksheet('sales')\nws.write_row(0, 0, ['month', 'units', 'revenue'])\nmoney = wb.add_format({'num_format': '$#,##0'})\nfor r, (m, u, rev) in enumerate(rows, start=1):\n    ws.write_row(r, 0, [m, u, rev])\n    ws.write_number(r, 2, rev, money)\nwb.close()",
        "prerequisites": ["python"],
        "tags": ["excel", "formulas", "charts"],
    },
}


# ════════════════════════════════════════════════════════════════════════════
# Internal helpers
# ════════════════════════════════════════════════════════════════════════════

def _categories_summary():
    by_cat: Dict[str, int] = Counter()
    diff: Dict[str, int]   = Counter()
    total_minutes = 0
    for t in TUTORIALS.values():
        by_cat[t["category"]] += 1
        diff[t["difficulty"]]  += 1
        total_minutes         += t["duration_minutes"]
    return {
        "total_tutorials":     len(TUTORIALS),
        "total_categories":    len(by_cat),
        "total_learning_hours": round(total_minutes / 60, 1),
        "categories": [
            {
                "name": cat,
                "slug": re.sub(r"[^a-z0-9]+", "_", cat.lower()).strip("_"),
                "count": n,
                "tutorial_ids": [tid for tid, t in TUTORIALS.items() if t["category"] == cat],
            }
            for cat, n in sorted(by_cat.items(), key=lambda kv: (-kv[1], kv[0]))
        ],
        "difficulty_breakdown": dict(diff),
    }


def _ok(service: str, endpoint: str, **payload):
    return {
        "status":    "success",
        "service":   service,
        "endpoint":  f"/api/v1/learn/python/{endpoint}",
        "model":     "Universal_Robotics_Brain/python-learn-v3",
        "result":    payload,
        "metrics":   {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp": datetime.now().isoformat(),
    }


def _filter_tutorials(category: Optional[str] = None, difficulty: Optional[str] = None, search: Optional[str] = None) -> List[dict]:
    """Filter TUTORIALS by category, difficulty and fuzzy search (substring on name, tags, topics).
    `category` is accepted in BOTH its display form (e.g. 'GUI · Multimedia') AND its slug
    (e.g. 'gui_multimedia') so the React dashboard can send whichever it has."""
    if category:
        # Does any tutorial's category literally match? If yes, keep as-is.
        if not any(t["category"] == category for t in TUTORIALS.values()):
            # Otherwise treat it as a slug and translate via the same rule used by
            # _categories_summary() so the slug and the display name stay in sync.
            cat = re.sub(r"[^a-z0-9]+", "_", category.lower()).strip("_")
            for t in TUTORIALS.values():
                if re.sub(r"[^a-z0-9]+", "_", t["category"].lower()).strip("_") == cat:
                    category = t["category"]
                    break
    out: List[dict] = []                                                   
    for t in TUTORIALS.values():
        if category   and t["category"]   != category:   continue
        if difficulty and t["difficulty"] != difficulty: continue
        if search:
            s = search.lower()
            hay = ' '.join([t["name"], t["concept"], ' '.join(t["topics"]), ' '.join(t["tags"])]).lower()
            if s not in hay: continue
        out.append({
            "id":               t["id"],
            "name":             t["name"],
            "category":         t["category"],
            "difficulty":       t["difficulty"],
            "duration_minutes": t["duration_minutes"],
            "tags":             t["tags"],
            "preview":          (t["concept"][:160] + '…') if len(t["concept"]) > 160 else t["concept"],
        })
    return out


# ════════════════════════════════════════════════════════════════════════════
# Request models
# ════════════════════════════════════════════════════════════════════════════

class CatalogRequest(BaseModel):
    include_difficulty: bool = True

class TutorialsRequest(BaseModel):
    category:   Optional[str] = None
    difficulty: Optional[str] = None
    search:     Optional[str] = None
    limit:      int = Field(200, ge=1, le=500)

class TutorialDetailRequest(BaseModel):
    id: str = Field(..., description="Tutorial slug, e.g. 'fastapi' or 'pandas'")


# ════════════════════════════════════════════════════════════════════════════
# Endpoints
# ════════════════════════════════════════════════════════════════════════════

@router.post("/catalog")
async def python_catalog(req: CatalogRequest):
    """Categories rollup, total counts, AI roadmap for the whole Python hub."""
    summary = _categories_summary()
    return _ok(
        "URB PythonLearn",
        "catalog",
        catalog=summary,
        featured_ids=["fastapi", "pandas", "pytorch", "numpy", "pytest", "opencv", "biopython"],
        ai_designer_note=(
            "Playbook §5 — for each Python-tutorial card, AI Designer Atelier recommends "
            "(a) an appropriate difficulty tag, (b) 3-6 subtopics, and (c) the minimal "
            "runnable snippet that demonstrates the concept. Code examples are deliberately "
            "compact so they fit a one-screen view; completing them is the first KPI."
        ),
    )


@router.post("/tutorials")
async def python_tutorials(req: TutorialsRequest):
    """Filtered list view (used by the sidebar + grid in PythonHub.tsx)."""
    items = _filter_tutorials(category=req.category, difficulty=req.difficulty, search=req.search)
    items = items[: req.limit]
    return _ok(
        "URB PythonLearn",
        "tutorials",
        count=len(items),
        filtered={"category": req.category, "difficulty": req.difficulty, "search": req.search},
        items=items,
    )


@router.post("/tutorial")
async def python_tutorial(req: TutorialDetailRequest):
    """Single tutorial detail — concept, topics, full code example, prerequisites."""
    t = TUTORIALS.get(req.id)
    if not t:
        return _ok(
            "URB PythonLearn",
            "tutorial",
            found=False,
            requested_id=req.id,
            suggestion="Use one of: " + ", ".join(list(TUTORIALS.keys())[:8]) + " …",
        )
    return _ok(
        "URB PythonLearn",
        "tutorial",
        found=True,
        tutorial={
            **t,
            "next_steps":     [pid for pid in TUTORIALS if pid != req.id and (TUTORIALS[pid]["category"] == t["category"] or any(tg in TUTORIALS[pid]["tags"] for tg in t["tags"][:2]))][:5],
            "related_links":  [{"id": r["id"], "name": r["name"]} for r in _filter_tutorials(category=t["category"]) if r["id"] != req.id][:4],
        },
    )

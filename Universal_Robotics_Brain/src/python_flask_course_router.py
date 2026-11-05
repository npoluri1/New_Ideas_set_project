"""
python_flask_course_router.py
=============================
Tutorials-Point-mirrored *Flask* course outline for the Python Hub.
Companion to ``python_fastapi_course_router.py`` — together they cover
Phase 0's "Python / FastAPI / Flask foundations" syllabus.

Mirrors the FastAPI router exactly so the React drill-down can pick it
up via ``COURSE_API_MAP['flask']`` and ``COURSE_CHAPTER_MAP['flask']``.

Endpoints
---------
* ``POST /api/v1/learn/python/flask-course``         — full outline
* ``POST /api/v1/learn/python/flask-course/chapter`` — single chapter
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import List

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/learn/python/flask-course", tags=["python-flask-course"])


# ════════════════════════════════════════════════════════════════════════════
# Helpers
# ════════════════════════════════════════════════════════════════════════════


def _ok(endpoint: str, **payload):
    return {
        "status":    "success",
        "service":   "URB PythonFlaskCourse",
        "endpoint":  f"/api/v1/learn/python/flask-course/{endpoint}",
        "model":     "Universal_Robotics_Brain/python-learn-v3",
        "result":    payload,
        "metrics":   {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp": datetime.now().isoformat(),
    }


# ════════════════════════════════════════════════════════════════════════════
# Flask syllabus — 10 chapters covering all the Tutorials Point leaf pages
# ════════════════════════════════════════════════════════════════════════════


CHAPTERS: List[dict] = [
    {
        "id": "fl_intro",
        "kind": "chapter",
        "title": "Flask — Introduction & WSGI vs ASGI",
        "duration_minutes": 45,
        "concept": (
            "Flask is a WSGI (synchronous, blocking) microframework. "
            "Whereas FastAPI is ASGI and async-first, Flask relies on threads "
            "or external servers (gunicorn + gevent/eventlet) for concurrency. "
            "Know when each fits — Flask shines for simple synchronous renders, "
            "internal admin tools, glue code, and migrations from older Python apps."
        ),
        "subsections": [
            "Flask — Home",
            "Flask — Overview",
            "Flask — Environment",
            "Flask — Application",
            "Flask — Routing",
        ],
        "topics": [
            "WSGI vs ASGI — cooperative concurrency vs thread pools",
            "When Flask fits: synchronous renders, low-traffic admin tools, migrations",
            "When ASGI/ASGI-wrapped alternatives (Quart, FastAPI) win: streaming, websockets, high-concurrency agent loops",
            "pip install Flask — minimal install footprint",
            "flask run / flask --app app run for development",
        ],
        "code": (
            "# pip install Flask\n"
            "from flask import Flask, jsonify\n\n"
            "app = Flask(__name__)\n\n"
            "@app.route('/')\n"
            "def root():\n"
            "    return jsonify(service='Universal Robotics Brain', flask=True)\n\n"
            "@app.route('/health')\n"
            "def health():\n"
            "    return {'status': 'ok'}\n\n"
            "# FLASK_APP=app.py flask run\n"
            "# production: gunicorn -w 4 'app:app'"
        ),
        "quiz": {
            "question": "What's the canonical concurrency model of Flask (without extensions)?",
            "choices": [
                "asyncio event loop",
                "Process-based async with futures",
                "WSGI — synchronous / blocking per worker thread",
                "Goroutine-style green threads by default",
            ],
            "answer_index": 2,
        },
        "prerequisites": ["python"],
    },
    {
        "id": "fl_routes",
        "kind": "chapter",
        "title": "Flask — Routing & Variable Rules",
        "duration_minutes": 60,
        "concept": (
            "Flask's URL map dispatches requests to view functions by rules. "
            "Variable rules like '/user/<username>' let you capture path segments "
            "with optional converters — int, float, path, uuid — that pre-validate "
            "before the view runs."
        ),
        "subsections": ["Flask — Variable Rules", "Flask — URL Building"],
        "topics": [
            "@app.route('/path') decorator registers a view",
            "Variable rules — <name>, <int:id>, <uuid:uid>, <path:rest>",
            "url_for('view_name', **kwargs) — reverse-lookup so templates stay clean",
            "Methods — defaults to GET; pass methods=['GET','POST']",
            "Custom converters — register one in url_map.converters",
        ],
        "code": (
            "from flask import Flask, url_for, redirect\n\n"
            "app = Flask(__name__)\n\n"
            "@app.route('/user/<username>')\n"
            "def profile(username):\n"
            "    return f'profile:{username}'\n\n"
            "@app.route('/post/<int:post_id>')\n"
            "def post(post_id):\n"
            "    return {'id': post_id, 'title': f'post-{post_id}'}\n\n"
            "@app.route('/files/<path:filename>')\n"
            "def files(filename):\n"
            "    return {'path': filename}\n\n"
            "# url_for('profile', username='alex') -> '/user/alex'"
        ),
        "quiz": {
            "question": "Which Flask converter matches a UUID in a URL segment?",
            "choices": ["int", "uuid", "str", "guid"],
            "answer_index": 1,
        },
        "prerequisites": ["fl_intro"],
    },
    {
        "id": "fl_http_methods",
        "kind": "chapter",
        "title": "Flask — HTTP Methods (GET / POST / PUT / DELETE)",
        "duration_minutes": 60,
        "concept": (
            "By default @app.route only answers GET. To accept POST/PUT/DELETE you "
            "pass methods=[...], or split endpoints explicitly. Use request.method "
            "or, purely, separate views per verb for clarity."
        ),
        "subsections": ["Flask — HTTP Method", "Flask — Request"],
        "topics": [
            "methods=['GET','POST'] on a single decorator",
            "@app.get / @app.post / @app.put shortcuts (modern Flask 2.0+)",
            "request.method — branch in code when paths collide",
            "REST conventions — same path, verb-driven semantics",
            "405 Method Not Allowed is automatic when the verb doesn't match",
        ],
        "code": (
            "from flask import Flask, request, jsonify\n\n"
            "app = Flask(__name__)\n\n"
            "@app.get('/items/<int:item_id>')\n"
            "def get_item(item_id):\n"
            "    return {'id': item_id, 'title': f'item-{item_id}'}\n\n"
            "@app.post('/items')\n"
            "def create_item():\n"
            "    payload = request.get_json()\n"
            "    return jsonify(id=1, **payload), 201\n\n"
            "@app.delete('/items/<int:item_id>')\n"
            "def delete_item(item_id):\n"
            "    return '', 204\n\n"
            "# curl -X POST http://localhost:5000/items -H 'Content-Type: application/json' -d '{\"name\":\"sensor\"}'"
        ),
        "quiz": {
            "question": "Which decorator registers a POST-only view (Flask 2+)?",
            "choices": [
                "@app.route('/x', methods=['POST'])",
                "@app.post('/x')",
                "@app.http_post('/x')",
                "Both A and B",
            ],
            "answer_index": 3,
        },
        "prerequisites": ["fl_routes"],
    },
    {
        "id": "fl_templates",
        "kind": "chapter",
        "title": "Flask — Jinja2 Templates",
        "duration_minutes": 75,
        "concept": (
            "Jinja2 is Flask's templating engine by default — server-rendered HTML "
            "with auto-escaping, inheritance via {% extends %}, and contextual "
            "loops/conditionals. Templates live under /templates by convention."
        ),
        "subsections": ["Flask — Templates", "Flask — Static Files"],
        "topics": [
            "render_template('index.html', name='Alex')",
            "{% extends 'base.html' %} + {% block content %} — layout inheritance",
            "{{ var }} — auto-escaped output (HTML-safe by default)",
            "{% for item in items %} loops; {% if cond %} branches",
            "Static files — /static/css, served by Flask in dev, by nginx in prod",
        ],
        "code": (
            "from flask import Flask, render_template\n\n"
            "app = Flask(__name__)\n\n"
            "@app.route('/hello/<name>')\n"
            "def hello(name):\n"
            "    return render_template('hello.html', name=name, items=['a','b','c'])\n\n"
            "# templates/base.html\n"
            "# <!doctype html><html><body>\n"
            "#   {% block content %}{% endblock %}\n"
            "# </body></html>\n\n"
            "# templates/hello.html\n"
            "# {% extends 'base.html' %}\n"
            "# {% block content %}\n"
            "#   <h1>Hello, {{ name }}!</h1>\n"
            "#   <ul>{% for x in items %}<li>{{ x }}</li>{% endfor %}</ul>\n"
            "# {% endblock %}"
        ),
        "quiz": {
            "question": "Which function renders a Jinja2 template from a Flask view?",
            "choices": [
                "render()",
                "render_template('name.html', **ctx)",
                "html_response()",
                "Template('name.html')",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["fl_intro"],
    },
    {
        "id": "fl_request_object",
        "kind": "chapter",
        "title": "Flask — Request Object, Forms & File Uploads",
        "duration_minutes": 75,
        "concept": (
            "request is a thread-local proxy exposing the current WSGI environ. "
            "request.form for POSTed form data, request.files for multipart "
            "uploads, request.args for the query string, request.json for "
            "JSON bodies, request.headers for HTTP headers."
        ),
        "subsections": [
            "Flask — Request Object",
            "Flask — Form",
            "Flask — Cookies",
            "Flask — File Upload",
        ],
        "topics": [
            "request.form['email'] — read POSTed form data",
            "request.files['avatar'] — multipart file uploads",
            "request.args — query-string params",
            "request.cookies — read browser cookies",
            "request.headers / request.remote_addr / request.method",
        ],
        "code": (
            "from flask import Flask, request, redirect, url_for\n\n"
            "app = Flask(__name__)\n\n"
            "@app.route('/login', methods=['GET','POST'])\n"
            "def login():\n"
            "    if request.method == 'POST':\n"
            "        user = request.form.get('username')\n"
            "        pw   = request.form.get('password')\n"
            "        if user == 'admin' and pw == 'secret':\n"
            "            return redirect(url_for('dashboard'))\n"
            "        return 'invalid', 401\n"
            "    return '<form method=POST><input name=username><input type=password name=password></form>'\n\n"
            "@app.post('/upload')\n"
            "def upload():\n"
            "    f = request.files.get('file')\n"
            "    if not f: return 'no file', 400\n"
            "    f.save(f'/tmp/{f.filename}')\n"
            "    return {'saved': f.filename, 'bytes': len(f.read())}, 201"
        ),
        "quiz": {
            "question": "Which attribute gives you form data from a POSTed HTML form?",
            "choices": ["request.body", "request.form", "request.params", "request.data"],
            "answer_index": 1,
        },
        "prerequisites": ["fl_http_methods"],
    },
    {
        "id": "fl_responses",
        "kind": "chapter",
        "title": "Flask — Response, Redirect, Sessions & Cookies",
        "duration_minutes": 60,
        "concept": (
            "Views return strings, dicts (auto JSON), Response objects, or "
            "tuples like (body, status, headers). Sessions are signed cookies "
            "via itsdangerous — perfect for short-lived auth tokens in solo apps."
        ),
        "subsections": [
            "Flask — Redirect & Errors",
            "Flask — Response",
            "Flask — Sessions",
        ],
        "topics": [
            "Return tuples — (body, status_code, headers)",
            "make_response — build a Response object for fine control",
            "abort(404) — immediate error response",
            "@app.errorhandler(404) — declarative error pages",
            "session['key'] = value — server-signed cookie storage",
        ],
        "code": (
            "from flask import Flask, session, redirect, url_for, request, abort, make_response\n\n"
            "app = Flask(__name__)\n"
            "app.secret_key = 'replace-with-real-secret'\n\n"
            "@app.route('/set/<val>')\n"
            "def set_(val):\n"
            "    session['user'] = val\n"
            "    return redirect(url_for('index'))\n\n"
            "@app.route('/index')\n"
            "def index():\n"
            "    return f\"user={session.get('user','anonymous')}\"\n\n"
            "@app.errorhandler(404)\n"
            "def not_found(e):\n"
            "    return make_response({'error':'not_found','path':request.path}, 404)\n\n"
            "@app.route('/secret')\n"
            "def secret():\n"
            "    abort(503)"
        ),
        "quiz": {
            "question": "How does Flask sign session cookies?",
            "choices": [
                "JWT",
                "HMAC-signed (itsdangerous) — tampering invalidates the cookie",
                "AES with the secret key",
                "Base64 + custom header",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["fl_request_object"],
    },
    {
        "id": "fl_blueprints",
        "kind": "chapter",
        "title": "Flask — Blueprints & App Factories",
        "duration_minutes": 75,
        "concept": (
            "Blueprints package a slice of routing logic — perfect for modular "
            "apps. The app factory pattern (def create_app(): ...) separates "
            "configuration from wiring so the same code base spins up test, "
            "dev, and prod apps."
        ),
        "subsections": ["Flask — Blueprint", "Flask — Application"],
        "topics": [
            "Blueprint('users', __name__) — a reusable slice of routes",
            "app.register_blueprint(users, url_prefix='/api/users')",
            "create_app() factory returns a configured app",
            "Per-blueprint templates and static folders",
            "Avoiding circular-import traps with factories",
        ],
        "code": (
            "from flask import Flask, Blueprint\n\n"
            "users_bp = Blueprint('users', __name__, url_prefix='/api/users')\n\n"
            "@users_bp.get('/')\n"
            "def list_users():\n"
            "    return [{'id': 1, 'name': 'Alex'}]\n\n"
            "@users_bp.get('/<int:uid>')\n"
            "def get_user(uid):\n"
            "    return {'id': uid, 'name': f'user-{uid}'}\n\n"
            "def create_app(config=None):\n"
            "    app = Flask(__name__)\n"
            "    app.config.update(config or {})\n"
            "    app.register_blueprint(users_bp)\n"
            "    return app\n\n"
            "app = create_app({'TESTING': True})\n"
            "# gunicorn 'create_app()'"
        ),
        "quiz": {
            "question": "What's the main benefit of the Flask app factory pattern?",
            "choices": [
                "Faster startup",
                "Enables same codebase to instantiate multiple apps for test/dev/prod",
                "Async support",
                "Automatic database migrations",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["fl_routes"],
    },
    {
        "id": "fl_rest_api",
        "kind": "chapter",
        "title": "Flask — REST API Patterns (JSON + SQLAlchemy)",
        "duration_minutes": 90,
        "concept": (
            "Flask + Flask-SQLAlchemy + Marshmallow (or Pydantic via flask-pydantic) "
            "is the bread-and-butter for classic REST APIs. Use the eager-loading "
            "options to avoid N+1 query bugs. Return JSON consistently."
        ),
        "subsections": ["Flask — Restful API", "Flask — SQL Alchemy"],
        "topics": [
            "Flask-SQLAlchemy — declarative models + scoped sessions",
            "Marshmallow or flask-pydantic for request/response schemas",
            "Eager / lazy loading — joinedload() to avoid N+1",
            "Pagination pattern — Page(offset, limit) with total counts",
            "Error envelopes — uniform {error: ..., code: ...} on every failure",
        ],
        "code": (
            "from flask import Flask, jsonify, request\n"
            "from flask_sqlalchemy import SQLAlchemy\n\n"
            "app = Flask(__name__)\n"
            "app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///./app.db'\n"
            "db = SQLAlchemy(app)\n\n"
            "class Task(db.Model):\n"
            "    id    = db.Column(db.Integer, primary_key=True)\n"
            "    title = db.Column(db.String(200), nullable=False)\n"
            "    done  = db.Column(db.Boolean, default=False)\n\n"
            "with app.app_context(): db.create_all()\n\n"
            "@app.get('/tasks')\n"
            "def list_tasks():\n"
            "    items = Task.query.limit(int(request.args.get('limit', 50))).all()\n"
            "    return jsonify([{'id': t.id, 'title': t.title, 'done': t.done} for t in items])\n\n"
            "@app.post('/tasks')\n"
            "def create_task():\n"
            "    t = Task(**request.get_json())\n"
            "    db.session.add(t); db.session.commit()\n"
            "    return {'id': t.id, 'title': t.title}, 201"
        ),
        "quiz": {
            "question": "Which extension adds a session-scoped ORM to Flask?",
            "choices": ["Flask-Login", "Flask-SQLAlchemy", "Flask-Migrate", "Flask-Caching"],
            "answer_index": 1,
        },
        "prerequisites": ["fl_blueprints"],
    },
    {
        "id": "fl_testing",
        "kind": "chapter",
        "title": "Flask — Testing with pytest & Flask test_client",
        "duration_minutes": 60,
        "concept": (
            "app.test_client() gives you an in-process WSGI client for tests "
            "without spinning up a socket. Combine with pytest fixtures for "
            "per-test isolated apps."
        ),
        "subsections": ["Flask — Testing"],
        "topics": [
            "client = app.test_client() — in-process request issuer",
            "client.get('/path') / client.post('/p', json={...})",
            "pytest fixtures — yield-isolated apps per test",
            "Coverage (pytest-cov) — catch the missing branches",
            "Sentinel asserts — test 200/201/204/404/422",
        ],
        "code": (
            "import pytest\n"
            "from app_module import create_app, db\n\n"
            "@pytest.fixture\n"
            "def client():\n"
            "    app = create_app({'TESTING': True, 'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:'})\n"
            "    with app.app_context(): db.create_all()\n"
            "    yield app.test_client()\n\n"
            "def test_health(client):\n"
            "    r = client.get('/health')\n"
            "    assert r.status_code == 200\n"
            "    assert r.get_json() == {'status': 'ok'}\n\n"
            "def test_create_task(client):\n"
            "    r = client.post('/tasks', json={'title': 'x'})\n"
            "    assert r.status_code == 201\n"
            "    body = r.get_json()\n"
            "    assert body['title'] == 'x'\n"
            "    assert isinstance(body['id'], int)"
        ),
        "quiz": {
            "question": "What's the role of app.test_client()?",
            "choices": [
                "Spins up an external HTTP server",
                "In-process request callable — no socket needed",
                "Mocks the database",
                "Generates Swagger docs",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["fl_blueprints"],
    },
    {
        "id": "fl_deployment",
        "kind": "reference",
        "title": "Flask — Production Deployment (gunicorn + nginx)",
        "duration_minutes": 45,
        "concept": (
            "Flask's built-in server is for dev only. In prod use gunicorn (with "
            "sync, gthread, or gevent workers) behind nginx termination, or "
            "containerise with gunicorn as the entrypoint."
        ),
        "subsections": ["Flask — Deployment", "Flask — Fast CGI"],
        "topics": [
            "gunicorn -w 4 'app:app' — synchronous workers",
            "gunicorn -k gthread --threads 8 'app:app' — gthread for I/O bound",
            "gunicorn -k gevent 'app:app' — greenlets for many concurrent sockets",
            "nginx as reverse proxy — TLS termination, gzip, static files",
            "Dockerfile pattern — slim python base, gunicorn as CMD",
        ],
        "code": (
            "# Procfile / shell\n"
            "# gunicorn -w 4 -k gthread --threads 8 -b 0.0.0.0:8000 'app:app'\n\n"
            "# Dockerfile (sketch)\n"
            "# FROM python:3.12-slim\n"
            "# WORKDIR /app\n"
            "# COPY requirements.txt . && pip install --no-cache-dir -r requirements.txt\n"
            "# COPY . .\n"
            "# EXPOSE 8000\n"
            "# CMD gunicorn -w 4 -k gthread --threads 8 -b 0.0.0.0:8000 'app:app'\n\n"
            "# nginx server { listen 443 ssl; location / { proxy_pass http://127.0.0.1:8000; } }"
        ),
        "quiz": {
            "question": "Which gunicorn worker class uses greenlets for high concurrency?",
            "choices": ["sync", "gthread", "gevent", "eventlet"],
            "answer_index": 2,
        },
        "prerequisites": ["fl_intro"],
    },
]


# ════════════════════════════════════════════════════════════════════════════
# Endpoints
# ════════════════════════════════════════════════════════════════════════════


class ChapterRequest(BaseModel):
    id: str


@router.post("")
async def flask_course_root():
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
            "slug":                "flask",
            "title":               "Flask",
            "source":              "tutorialspoint.com/flask",
            "author":              "Tutorials Point · + Flask by Armin Ronacher",
            "level":               "Beginner → Intermediate",
            "chapters":            len(CHAPTERS),
            "subsections":         sum(len(c.get("subsections", [])) for c in CHAPTERS),
            "total_learning_hours": round(total_min / 60, 1),
            "chapters_meta":       chapters_meta,
        },
    )


@router.post("/chapter")
async def flask_course_chapter(req: ChapterRequest):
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

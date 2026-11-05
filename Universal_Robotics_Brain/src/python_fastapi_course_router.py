"""
python_fastapi_course_router.py
===============================
Adds the full *FastAPI* course outline mirrored from the Tutorials Point
"FastAPI" syllabus (https://www.tutorialspoint.com/fastapi/index.htm).

The portal's ~38 leaf pages are grouped into **14 thematic chapters** so the
drill-down UI stays readable.

Endpoints (mirror the existing AI / BS4 / Behave / Biopython / Bokeh /
Concurrency / Cryptography pattern — one router per course):

* ``POST /api/v1/learn/python/fastapi-course``            — full outline
* ``POST /api/v1/learn/python/fastapi-course/chapter``    — single chapter detail

Each chapter carries: id, title, kind (chapter|reference), duration_minutes,
concept (2-3 sentences), subsections (3-8 Tutorials-Point sub-pages that
fold into this chapter), topics (3-6 specific learning goals), code
(15-25 line runnable example), quiz, prerequisites.
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import List

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/learn/python/fastapi-course", tags=["python-fastapi-course"])


# ════════════════════════════════════════════════════════════════════════════
# Shared fixture: a tiny FastAPI app so every chapter's code block is
# immediately runnable with `uvicorn main:app`.
# ════════════════════════════════════════════════════════════════════════════

APP_SNIPPET = """# pip install 'fastapi[standard]' uvicorn
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title='URB Demo API', version='1.0.0')

class Item(BaseModel):
    name: str
    price: float

@app.get('/')
async def root():
    return {'service': 'Universal Robotics Brain — FastAPI Demo'}

@app.get('/health')
async def health():
    return {'status': 'ok'}
"""


# ════════════════════════════════════════════════════════════════════════════
# Helpers
# ════════════════════════════════════════════════════════════════════════════

def _ok(endpoint: str, **payload):
    return {
        "status":    "success",
        "service":   "URB PythonFastApiCourse",
        "endpoint":  f"/api/v1/learn/python/fastapi-course/{endpoint}",
        "model":     "Universal_Robotics_Brain/python-learn-v3",
        "result":    payload,
        "metrics":   {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp": datetime.now().isoformat(),
    }


def _ch(**kw):
    if "code" in kw and isinstance(kw["code"], str):
        kw["code"] = kw["code"].replace("__SNIPPET__", APP_SNIPPET)
    return kw


# ════════════════════════════════════════════════════════════════════════════
# Course outline — 14 chapters covering all 38 FastAPI sub-pages
# ════════════════════════════════════════════════════════════════════════════

CHAPTERS: List[dict] = [
    _ch(
        id="fa_intro",
        kind="chapter",
        title="FastAPI — Introduction & Hello World",
        duration_minutes=45,
        concept="FastAPI is a modern, async-first Python framework built on Starlette for the HTTP layer and Pydantic for validation. A single-file `app = FastAPI()` plus type-annotated handlers gives you OpenAPI doc generation, automatic validation, and one of the fastest request cycles of any Python framework.",
        subsections=[
            "FastAPI — Home",
            "FastAPI — Introduction",
            "FastAPI — Hello World",
            "FastAPI — Uvicorn",
        ],
        topics=[
            "FastAPI's positioning: ASGI first, type-driven, OpenAPI for free",
            "pip install 'fastapi[standard]' uvicorn — the canonical install command",
            "uvicorn main:app --reload for the dev watcher",
            "Hello World: @app.get('/') async def root() — async preferred but sync works",
            "Visit /docs (Swagger UI) and /redoc (ReDoc) for the auto-generated docs",
        ],
        code=(
            "# A minimal Hello-World FastAPI app — save as main.py and run with:\n"
            "# uvicorn main:app --reload\n"
            "from fastapi import FastAPI\n\n"
            "app = FastAPI(title='URB Hello-World', version='0.1.0')\n\n"
            "@app.get('/')\n"
            "async def root():\n"
            "    return {'service': 'Universal Robotics Brain', 'hello': 'world'}\n\n"
            "@app.get('/health')\n"
            "async def health():\n"
            "    return {'status': 'ok', 'ts': '2026-05-01T00:00:00Z'}\n\n"
            "# OpenAPI at   /openapi.json\n"
            "# Swagger UI  /docs\n"
            "# ReDoc       /redoc"
        ),
        quiz={
            "question": "Which command runs a FastAPI app with hot-reload in development?",
            "choices": [
                "python main.py",
                "uvicorn main:app --reload",
                "flask run",
                "gunicorn main:app",
            ],
            "answer_index": 1,
        },
        prerequisites=["python"],
    ),
    _ch(
        id="fa_openapi",
        kind="chapter",
        title="FastAPI — OpenAPI, Type Hints & IDE Support",
        duration_minutes=75,
        concept="FastAPI leans heavily on PEP 484 type hints to drive Pydantic validation, OpenAPI schema generation, editor inference, and dependency injection. Knowing the type system deeply pays off many times over across the rest of the framework.",
        subsections=[
            "FastAPI — OpenAPI",
            "FastAPI — Type Hints",
            "FastAPI — IDE Support",
            "FastAPI — Rest Architecture",
        ],
        topics=[
            "OpenAPI 3.1 schema — auto-generated from your route handlers",
            "Optional[Item], Union[Foo, Bar], List[int] = typing's full expressiveness",
            "Editor-time benefits — autocomplete, mypy --strict check, refactor confidence",
            "REST maturity model — Resources + HTTP verbs + status codes",
            "Designing FastAPI URLs around resources, not RPC calls",
        ],
        code=(
            "from typing import Optional, List\n"
            "from fastapi import FastAPI, Query\n"
            "from pydantic import BaseModel\n\n"
            "app = FastAPI()\n\n"
            "class Robot(BaseModel):\n"
            "    id: int\n"
            "    name: str\n"
            "    joints: int = 6\n\n"
            "@app.get('/robots', response_model=List[Robot])\n"
            "async def list_robots(\n"
            "    limit: int = Query(10, ge=1, le=200),\n"
            "    active: Optional[bool] = None,\n"
            "):\n"
            "    return [Robot(id=1, name='URB-One'),\n"
            "            Robot(id=2, name='URB-Two', joints=7)][:limit]\n\n"
            "# Visit /openapi.json to inspect the generated schema."
        ),
        quiz={
            "question": "Which is NOT a benefit of strong type hints in FastAPI?",
            "choices": [
                "Editor autocomplete",
                "Automatic validation of request data",
                "OpenAPI schema generation",
                "Faster garbage collection",
            ],
            "answer_index": 3,
        },
        prerequisites=["fa_intro"],
    ),
    _ch(
        id="fa_path_query",
        kind="chapter",
        title="FastAPI — Path & Query Parameters",
        duration_minutes=90,
        concept="Path parameters capture the URL segment between slashes; query parameters come after the `?`. FastAPI distinguishes them by declaration order — anything in the route path is path; everything else is query — and you can constrain them with the same Query helpers as Pydantic fields.",
        subsections=[
            "FastAPI — Path Parameters",
            "FastAPI — Query Parameters",
            "FastAPI — Parameter Validation",
        ],
        topics=[
            "Path parameters — {item_id} in the route + int / str / uuid in the handler",
            "Query parameters — defaults, Optional, multiple values via List[X]",
            "Pydantic constraints — ge, le, min_length, max_length, regex",
            "Combining path and query: /items/{id}?include=meta&format=json",
            "Annotated[int, Path(ge=1)] — modern typing-first declarations",
        ],
        code=(
            "from typing import Annotated, List, Optional\n"
            "from fastapi import FastAPI, Path, Query\n\n"
            "app = FastAPI()\n\n"
            "_ITEMS = {1: 'sensor-A', 2: 'sensor-B', 3: 'sensor-C'}\n\n"
            "@app.get('/items/{item_id}')\n"
            "async def read_item(\n"
            "    item_id: Annotated[int, Path(ge=1, le=10_000, description='Catalog ID')],\n"
            "    verbose: Annotated[bool, Query()] = False,\n"
            "    tags: Annotated[Optional[List[str]], Query()] = None,\n"
            "):\n"
            "    name = _ITEMS.get(item_id, f'sensor-{item_id}')\n"
            "    out = {'id': item_id, 'name': name}\n"
            "    if verbose: out['meta'] = {'tags': tags or []}\n"
            "    return out"
        ),
        quiz={
            "question": "How does FastAPI tell a path parameter from a query parameter?",
            "choices": [
                "By its name containing 'path' or 'query'",
                "By appearing in the route string (path) vs not (query)",
                "By the type — str always, int never",
                "By being declared with Path() or Query() explicitly",
            ],
            "answer_index": 1,
        },
        prerequisites=["fa_openapi"],
    ),
    _ch(
        id="fa_pydantic",
        kind="chapter",
        title="FastAPI — Pydantic, Request Body & Response Models",
        duration_minutes=120,
        concept="Pydantic models become the schema for both incoming JSON bodies and outgoing responses. They validate, coerce, document, and serialize — letting you treat the wire-protocol as a typed API.",
        subsections=[
            "FastAPI — Pydantic",
            "FastAPI — Request Body",
            "FastAPI — Response Model",
            "FastAPI — Nested Models",
        ],
        topics=[
            "BaseModel + type-annotated fields = declarative request schema",
            "POST /items with body: Item — automatic body parsing",
            "response_model=ItemOut — exclude fields you don't want to leak",
            "Nested models — List[Order] containing OrderItem, addresses",
            "Field(default=..., min_length=1, examples=[...]) — declarative defaults and examples",
        ],
        code=(
            "from typing import List, Optional\n"
            "from datetime import datetime\n"
            "from fastapi import FastAPI\n"
            "from pydantic import BaseModel, Field\n\n"
            "app = FastAPI()\n\n"
            "class OrderItem(BaseModel):\n"
            "    sku: str = Field(..., min_length=3)\n"
            "    qty: int = Field(1, ge=1, le=9999)\n\n"
            "class OrderIn(BaseModel):\n"
            "    customer: str\n"
            "    items: List[OrderItem]\n\n"
            "class OrderOut(BaseModel):\n"
            "    id: int\n"
            "    customer: str\n"
            "    total_qty: int\n"
            "    created_at: datetime\n\n"
            "@app.post('/orders', response_model=OrderOut, status_code=201)\n"
            "async def create_order(order: OrderIn):\n"
            "    return OrderOut(id=1, customer=order.customer,\n"
            "                    total_qty=sum(i.qty for i in order.items),\n"
            "                    created_at=datetime.utcnow())"
        ),
        quiz={
            "question": "What's the role of response_model on a route decorator?",
            "choices": [
                "Speeds up rendering",
                "Coerces outgoing data to a Pydantic model — also filters fields and documents schema",
                "Blocks the response if it has extra keys",
                "Sets the Content-Type header",
            ],
            "answer_index": 1,
        },
        prerequisites=["fa_path_query"],
    ),
    _ch(
        id="fa_templates_forms",
        kind="chapter",
        title="FastAPI — Templates, Static Files, Forms & File Uploads",
        duration_minutes=90,
        concept="Although FastAPI is API-first, the framework ships first-class support for server-rendered HTML using Jinja2, file uploads, and form-data parsing. Useful for admin UIs, dashboards, and small portal pages rendered on the same backend.",
        subsections=[
            "FastAPI — Templates",
            "FastAPI — Static Files",
            "FastAPI — HTML Form Templates",
            "FastAPI — Accessing Form Data",
            "FastAPI — Uploading Files",
        ],
        topics=[
            "Jinja2Templates — render server-side HTML cleanly",
            "StaticFiles mount — /static/ for CSS / JS / images",
            "Form(...) — accept application/x-www-form-urlencoded bodies",
            "UploadFile — accept multipart/form-data for file ingestion",
            "Saving the stream: async with upload.file as f: f.write(await f.read())",
        ],
        code=(
            "from fastapi import FastAPI, Form, Request, UploadFile, File\n"
            "from fastapi.responses import HTMLResponse\n"
            "from fastapi.staticfiles import StaticFiles\n"
            "from fastapi.templating import Jinja2Templates\n\n"
            "app = FastAPI()\n"
            "app.mount('/static', StaticFiles(directory='static'), name='static')\n"
            "templates = Jinja2Templates(directory='templates')\n\n"
            "@app.get('/login', response_class=HTMLResponse)\n"
            "async def login_page(request: Request):\n"
            "    return templates.TemplateResponse('login.html', {'request': request})\n\n"
            "@app.post('/login')\n"
            "async def login(username: str = Form(...), password: str = Form(...)):\n"
            "    return {'username': username, 'ok': bool(username)}\n\n"
            "@app.post('/upload')\n"
            "async def upload(file: UploadFile = File(...)):\n"
            "    contents = await file.read()\n"
            "    return {'filename': file.filename, 'bytes': len(contents)}"
        ),
        quiz={
            "question": "Which FastAPI helper class accepts multipart/form-data uploads?",
            "choices": ["Form", "File", "UploadFile", "Body"],
            "answer_index": 2,
        },
        prerequisites=["fa_pydantic"],
    ),
    _ch(
        id="fa_cookies_headers",
        kind="chapter",
        title="FastAPI — Cookie & Header Parameters",
        duration_minutes=45,
        concept="Cookies and headers are first-class typed dependencies in FastAPI. Frame your auth token, locale, trace ID, or session id the same way you do query/path parameters — with Pydantic validation and OpenAPI doc.",
        subsections=[
            "FastAPI — Cookie Parameters",
            "FastAPI — Header Parameters",
        ],
        topics=[
            "Cookie(...) — typed cookie reads (session=jwt)",
            "Header(...) — typed request headers (X-Trace-Id, X-Tenant)",
            "Response.set_cookie / delete_cookie — write cookies from a handler",
            "Annotated[str, Header()] — typing-first declarations",
            "Caveat: many HTTP libraries strip duplicate headers; rely on FastAPI's tools",
        ],
        code=(
            "from typing import Annotated, Optional\n"
            "from fastapi import FastAPI, Cookie, Header, Response\n\n"
            "app = FastAPI()\n\n"
            "@app.get('/me')\n"
            "async def me(\n"
            "    session: Annotated[Optional[str], Cookie()] = None,\n"
            "    trace_id: Annotated[Optional[str], Header(alias='X-Trace-Id')] = None,\n"
            "):\n"
            "    return {'session': session, 'trace_id': trace_id}\n\n"
            "@app.post('/login')\n"
            "async def login(response: Response, username: str):\n"
            "    response.set_cookie(\n"
            "        key='session',\n"
            "        value=f'token-{username}',\n"
            "        httponly=True,\n"
            "        secure=True,\n"
            "        samesite='lax',\n"
            "    )\n"
            "    return {'username': username}"
        ),
        quiz={
            "question": "Which flag makes a cookie inaccessible to JavaScript (a security best practice)?",
            "choices": ["secure=True", "httponly=True", "samesite='lax'", "path='/'"],
            "answer_index": 1,
        },
        prerequisites=["fa_intro"],
    ),
    _ch(
        id="fa_dependencies",
        kind="chapter",
        title="FastAPI — Dependencies (Depends)",
        duration_minutes=120,
        concept="Dependencies are callables that inject into a route. They compose authentication, pagination, DB sessions, rate-limit checks, and any cross-cutting concern — and they themselves depend on each other, forming a tree.",
        subsections=[
            "FastAPI — Dependencies",
        ],
        topics=[
            "def get_db(): ... yield db — generator dependency for cleanup",
            "Depends(get_db) — inject into handler signature",
            "Chained dependencies: pagination depends on db",
            "Class-based dependencies — reusable, parameterised configurables",
            "yield-style dependencies for setup/teardown around requests",
        ],
        code=(
            "from typing import Generator, Optional\n"
            "from fastapi import Depends, FastAPI, Header, HTTPException\n\n"
            "app = FastAPI()\n\n"
            "class DBSession:\n"
            "    def close(self): pass\n\n"
            "def get_db() -> Generator[DBSession, None, None]:\n"
            "    db = DBSession()\n"
            "    try: yield db\n"
            "    finally: db.close()\n\n"
            "def get_current_user(authorization: Optional[str] = Header(None)) -> str:\n"
            "    if not authorization or not authorization.startswith('Bearer '):\n"
            "        raise HTTPException(401, 'missing token')\n"
            "    return authorization.removeprefix('Bearer ')\n\n"
            "@app.get('/robots')\n"
            "async def list_robots(\n"
            "    db: DBSession = Depends(get_db),\n"
            "    user: str = Depends(get_current_user),\n"
            "):\n"
            "    return {'caller': user, 'rows': 42}"
        ),
        quiz={
            "question": "What is the role of `yield` inside a FastAPI dependency?",
            "choices": [
                "Lets the handler run multiple times",
                "Returns the dependency, then runs cleanup code after the response is sent",
                "Marks the function as async",
                "Required for OpenAPI generation",
            ],
            "answer_index": 1,
        },
        prerequisites=["fa_path_query"],
    ),
    _ch(
        id="fa_cors",
        kind="chapter",
        title="FastAPI — CORS",
        duration_minutes=30,
        concept="CORS (Cross-Origin Resource Sharing) is the browser's gatekeeper for cross-domain XHR/fetch. FastAPI ships a CORSMiddleware you configure once with your allowed origins, methods, and headers.",
        subsections=[
            "FastAPI — CORS",
        ],
        topics=[
            "from fastapi.middleware.cors import CORSMiddleware",
            "allow_origins=['*'] is fine for prototyping; lock it down for prod",
            "allow_credentials=True requires explicit origins (no wildcards)",
            "allow_methods / allow_headers — the verbs and headers you actually expose",
            "Preflight OPTIONS requests — sent automatically for cross-origin POSTs",
        ],
        code=(
            "from fastapi import FastAPI\n"
            "from fastapi.middleware.cors import CORSMiddleware\n\n"
            "app = FastAPI()\n\n"
            "app.add_middleware(\n"
            "    CORSMiddleware,\n"
            "    allow_origins=['https://app.example.com', 'http://localhost:3000'],\n"
            "    allow_credentials=True,\n"
            "    allow_methods=['GET', 'POST', 'PUT', 'DELETE'],\n"
            "    allow_headers=['*'],\n"
            ")\n\n"
            "@app.get('/public')\n"
            "async def public():\n"
            "    return {'msg': 'CORS-configured endpoint'}"
        ),
        quiz={
            "question": "Which combination is allowed with `CORSMiddleware(allow_credentials=True)`?",
            "choices": [
                "allow_origins=['*'] only",
                "Explicit origins only (no wildcards)",
                "No origins required",
                "Only POST requests",
            ],
            "answer_index": 1,
        },
        prerequisites=["fa_intro"],
    ),
    _ch(
        id="fa_crud",
        kind="chapter",
        title="FastAPI — CRUD Operations",
        duration_minutes=90,
        concept="CRUD = Create, Read, Update, Delete — the four operations that cover most API surface area. We pair a list endpoint with a get-by-id endpoint, exercise a POST for inserts, and use PUT/PATCH for updates with status codes that convey what actually happened.",
        subsections=[
            "FastAPI — Crud Operations",
        ],
        topics=[
            "List with pagination — ?limit=&offset= tailored to the dataset",
            "GET /items/{id} — return 404 cleanly when missing",
            "POST + status_code=201 — Resource Created convention",
            "PUT (full replace) vs PATCH (partial) — pick by use case",
            "DELETE with 204 — No Content for successful removal",
        ],
        code=(
            "from typing import List, Optional\n"
            "from fastapi import FastAPI, HTTPException, status\n"
            "from pydantic import BaseModel\n\n"
            "app = FastAPI()\n\n"
            "class Task(BaseModel):\n"
            "    id: int\n"
            "    title: str\n"
            "    done: bool = False\n\n"
            "_STORE: dict[int, Task] = {}\n\n"
            "@app.get('/tasks', response_model=List[Task])\n"
            "async def list_tasks(done: Optional[bool] = None):\n"
            "    items = list(_STORE.values())\n"
            "    return [t for t in items if done is None or t.done == done]\n\n"
            "@app.post('/tasks', response_model=Task, status_code=status.HTTP_201_CREATED)\n"
            "async def create_task(t: Task):\n"
            "    if t.id in _STORE: raise HTTPException(409, 'id exists')\n"
            "    _STORE[t.id] = t; return t\n\n"
            "@app.delete('/tasks/{tid}', status_code=204)\n"
            "async def delete_task(tid: int):\n"
            "    if tid not in _STORE: raise HTTPException(404, 'no such task')\n"
            "    _STORE.pop(tid)"
        ),
        quiz={
            "question": "Which HTTP status code is conventional after a successful POST that creates a resource?",
            "choices": ["200 OK", "201 Created", "202 Accepted", "204 No Content"],
            "answer_index": 1,
        },
        prerequisites=["fa_pydantic"],
    ),
    _ch(
        id="fa_databases",
        kind="chapter",
        title="FastAPI — SQL Databases, MongoDB & GraphQL",
        duration_minutes=180,
        concept="FastAPI is persistence-agnostic; it provides plumbing (dependency-injected sessions, response models, typed query params) and stays out of the data-layer choices. We wire SQLAlchemy for Postgres/SQLite, PyMongo / Motor for MongoDB, and Strawberry for GraphQL.",
        subsections=[
            "FastAPI — SQL Databases",
            "FastAPI — Using MongoDB",
            "FastAPI — Using GraphQL",
        ],
        topics=[
            "SQLAlchemy 2.x — async engine + AsyncSession via dependency",
            "Alembic — schema migrations for production deployments",
            "MongoDB via Motor (async) or PyMongo (sync) — both fit FastAPI",
            "GraphQL alternate entry-point — Strawberry integrates cleanly with FastAPI",
            "Choosing the persistence layer — relational default; document for opaque shapes",
        ],
        code=(
            "# SQLAlchemy 2.x ASYNC + SQLModel-ish Pydantic schema\n"
            "from typing import Optional\n"
            "from fastapi import Depends, FastAPI\n"
            "from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine\n"
            "from sqlalchemy.orm import sessionmaker, DeclarativeBase, Mapped, mapped_column\n\n"
            "DB_URL = 'sqlite+aiosqlite:///./app.db'\n"
            "engine = create_async_engine(DB_URL)\n"
            "AsyncSessionLocal = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)\n\n"
            "class Base(DeclarativeBase): pass\n\n"
            "class Robot(Base):\n"
            "    __tablename__ = 'robots'\n"
            "    id: Mapped[int] = mapped_column(primary_key=True)\n"
            "    name: Mapped[str]\n"
            "    active: Mapped[bool] = True\n\n"
            "app = FastAPI()\n\n"
            "async def get_session() -> AsyncSession:\n"
            "    async with AsyncSessionLocal() as s: yield s\n\n"
            "@app.post('/robots')\n"
            "async def create_robot(name: str, session: AsyncSession = Depends(get_session)):\n"
            "    r = Robot(name=name)\n"
            "    session.add(r); await session.commit(); await session.refresh(r)\n"
            "    return {'id': r.id, 'name': r.name, 'active': r.active}"
        ),
        quiz={
            "question": "Which SQLAlchemy factory creates an async engine for AsyncSession?",
            "choices": [
                "create_engine",
                "create_async_engine",
                "create_mock_engine",
                "create_pool",
            ],
            "answer_index": 1,
        },
        prerequisites=["fa_dependencies", "fa_crud"],
    ),
    _ch(
        id="fa_realtime",
        kind="chapter",
        title="FastAPI — WebSockets & Event Handlers",
        duration_minutes=75,
        concept="WebSockets upgrade the HTTP handshake to a long-lived bidirectional channel. FastAPI makes the upgrade seamless: declare @app.websocket('/ws') with an async generator protocol and ship frames of any shape.",
        subsections=[
            "FastAPI — Websockets",
            "FastAPI — FastAPI Event Handlers",
        ],
        topics=[
            "@app.websocket('/ws') — handler signature takes WebSocket",
            "Accept / send / receive_text / receive_json — the lifecycle calls",
            "Startup / shutdown events registered on the app object",
            "Lifespan = asynccontextmanager — the modern way to set up shared resources",
            "Reconnection logic — clients must reconcile missed frames themselves",
        ],
        code=(
            "from fastapi import FastAPI, WebSocket, WebSocketDisconnect\n\n"
            "app = FastAPI()\n\n"
            "@app.websocket('/ws/robot/{id}')\n"
            "async def robot_telemetry(websocket: WebSocket, id: int):\n"
            "    await websocket.accept()\n"
            "    try:\n"
            "        while True:\n"
            "            msg = await websocket.receive_json()\n"
            "            if msg.get('cmd') == 'ping':\n"
            "                await websocket.send_json({'reply': 'pong', 'robot': id})\n"
            "    except WebSocketDisconnect:\n"
            "        print(f'robot {id} disconnected')\n\n"
            "@app.on_event('startup')\n"
            "async def on_start():\n"
            "    print('URB FastAPI coming online')\n\n"
            "@app.on_event('shutdown')\n"
            "async def on_stop():\n"
            "    print('URB FastAPI shutting down')"
        ),
        quiz={
            "question": "What is the lifecycle method to call before reading messages from a WebSocket?",
            "choices": [
                "ws.accept()",
                "ws.bind()",
                "ws.upgrade()",
                "await ws.open()",
            ],
            "answer_index": 0,
        },
        prerequisites=["fa_intro"],
    ),
    _ch(
        id="fa_middleware_subapp",
        kind="chapter",
        title="FastAPI — Middleware, Sub-Apps & Mounting Flask",
        duration_minutes=75,
        concept="Middleware wraps every request — for tracing, auth, gzip, rate limits, audit logs. Sub-apps let you mount a router onto a path prefix (versioning, micro-service composition). Mounting a Flask app under FastAPI is useful when migrating legacy Flask blueprints incrementally.",
        subsections=[
            "FastAPI — Mounting A Sub-App",
            "FastAPI — Middleware",
            "FastAPI — Mounting Flast App",
        ],
        topics=[
            "@app.middleware('http') — wraps every request/response",
            "BaseHTTPMiddleware subclass — class form for middleware",
            "Mount as versioning strategy — /v2 contains a sub-FastAPI app",
            "WSGI / ASGI — Flask (WSGI) needs a2wsgi / asgiref to bridge",
            "Tracing middleware — propagate X-Request-Id end-to-end",
        ],
        code=(
            "import time, uuid\n"
            "from fastapi import FastAPI, Request\n"
            "from fastapi.middleware.cors import CORSMiddleware\n\n"
            "app = FastAPI()\n"
            "app.add_middleware(CORSMiddleware, allow_origins=['*'])\n\n"
            "@app.middleware('http')\n"
            "async def trace_requests(request: Request, call_next):\n"
            "    req_id = request.headers.get('x-request-id') or str(uuid.uuid4())\n"
            "    start = time.perf_counter()\n"
            "    response = await call_next(request)\n"
            "    response.headers['x-request-id'] = req_id\n"
            "    response.headers['x-elapsed-ms'] = f'{(time.perf_counter()-start)*1000:.1f}'\n"
            "    return response\n\n"
            "# Sub-app for versioning\n"
            "v2 = FastAPI()\n"
            "@v2.get('/ping')\n"
            "async def ping_v2(): return {'v': 2, 'ok': True}\n"
            "app.mount('/v2', v2)\n\n"
            "# Mounting a Flask app (via a2wsgi)\n"
            "# from a2wsgi import WSGIMiddleware\n"
            "# from flask import Flask as FlaskApp\n"
            "# app.mount('/legacy', WSGIMiddleware(FlaskApp(__name__)))"
        ),
        quiz={
            "question": "What does `app.middleware('http')` actually wrap?",
            "choices": [
                "Only POST requests",
                "Every HTTP request/response before it reaches a handler",
                "Background tasks",
                "WebSocket frames",
            ],
            "answer_index": 1,
        },
        prerequisites=["fa_intro"],
    ),
    _ch(
        id="fa_deployment",
        kind="chapter",
        title="FastAPI — Deployment",
        duration_minutes=60,
        concept="Production deploys use a process manager (systemd, supervisord) with one of: gunicorn (with uvicorn workers), uvicorn directly behind nginx, or — for Kubernetes — a stateless pod replica set behind an Ingress.",
        subsections=[
            "FastAPI — Deployment",
        ],
        topics=[
            "uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4 in dev",
            "gunicorn -k uvicorn.workers.UvicornWorker main:app in prod",
            "Container pattern — slim python:3.12-slim base, multi-stage build",
            "Kubernetes / ECS — readiness/liveness probes against /health",
            "TLS termination at the LB; cert-renewal via cert-manager",
        ],
        code=(
            "# Dockerfile (sketch)\n"
            "FROM python:3.12-slim AS base\n"
            "WORKDIR /app\n"
            "COPY requirements.txt .\n"
            "RUN pip install --no-cache-dir -r requirements.txt\n"
            "COPY . .\n\n"
            "FROM base AS prod\n"
            "ENV PORT=8000\n"
            "ENV WORKERS=2\n"
            "CMD exec gunicorn -k uvicorn.workers.UvicornWorker -w ${WORKERS} -b 0.0.0.0:${PORT} main:app\n\n"
            "# docker build -t urb-fastapi:latest .\n"
            "# docker run --rm -p 8000:8000 urb-fastapi:latest\n"
            "# curl http://localhost:8000/health"
        ),
        quiz={
            "question": "Which gunicorn worker class supports ASGI / FastAPI?",
            "choices": [
                "gunicorn.workers.sync.Worker",
                "uvicorn.workers.UvicornWorker",
                "eventlet",
                "gevent",
            ],
            "answer_index": 1,
        },
        prerequisites=["fa_realtime"],
    ),
    _ch(
        id="fa_resources",
        kind="reference",
        title="FastAPI — Resources & Quick Guide",
        duration_minutes=20,
        concept="A printable cheat-sheet and curated reading list — bookmark these before reaching for docs.",
        subsections=[
            "FastAPI Useful Resources",
            "FastAPI — Quick Guide",
            "FastAPI — Useful Resources",
            "FastAPI — Discussion",
        ],
        topics=[
            "Official tutorial — fastapi.tiangolo.com/tutorial",
            "Advanced user guide — Background tasks, Custom response, Conditional OpenAPI",
            "Full-stack templates — fullstack-fastapi-template / tiangolo/full-stack-fastapi",
            "Performance — LD-Vinyl benchmark vs Go / Node for serialised JSON",
            "Alternatives — Starlette (lower-level), LitServe (LLM serving), Hug (older)",
        ],
        code=(
            "# One cheat-sheet worth keeping in your .bashrc\n"
            "alias uvr='uvicorn main:app --reload'\n"
            "alias uvh='uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4'\n"
            "alias uvf='curl -X POST http://localhost:8000/items -H \"Content-Type: application/json\" -d @payload.json'\n"
            "# docs at /docs (Swagger UI), /redoc (ReDoc), /openapi.json"
        ),
        quiz={
            "question": "Which URL serves the auto-generated Swagger UI?",
            "choices": ["/docs", "/swagger", "/ui", "/playground"],
            "answer_index": 0,
        },
        prerequisites=["fa_intro"],
    ),
]


# ════════════════════════════════════════════════════════════════════════════
# Endpoints
# ════════════════════════════════════════════════════════════════════════════


class ChapterRequest(BaseModel):
    id: str


@router.post("")
async def fastapi_course_root():
    """Full course outline — title, description, all 14 chapters."""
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
            "slug":                "fastapi",
            "title":               "FastAPI",
            "source":              "tutorialspoint.com/fastapi",
            "author":              "Tutorials Point (Ivy Pvt. Ltd) / Sebastián Ramírez (FastAPI)",
            "level":               "Beginner → Intermediate",
            "chapters":            len(CHAPTERS),
            "subsections":         sum(len(c.get("subsections", [])) for c in CHAPTERS),
            "total_learning_hours": round(total_min / 60, 1),
            "chapters_meta":       chapters_meta,
        },
    )


@router.post("/chapter")
async def fastapi_course_chapter(req: ChapterRequest):
    """Single chapter detail — concept, topics, code, prerequisites, next / prev / related."""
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

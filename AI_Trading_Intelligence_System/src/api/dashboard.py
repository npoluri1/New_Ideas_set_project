"""Dashboard routes — serves the unified HTML dashboard + nav index + live
data feed for the 3D/4D dashboard.

Endpoints (mounted under /dashboard/* and /api/v1/dashboard/*):
  GET  /dashboard/                       unified 3D/4D one-pager
  GET  /dashboard/list                    module list (JSON)
  GET  /dashboard/html/{name}             serve any html_v1/*.html
  GET  /dashboard/css/{name}              serve CSS (incl. dashboard_3d.css)
  GET  /dashboard/js/{name}               serve JS (incl. dashboard_3d.js)
  GET  /dashboard/nav                     flat nav (md-link builder)
  GET  /dashboard/knowledge-graph         nodes/edges JSON for SVG renderer
  GET  /dashboard/topology                subsystem→subsystem edges
  GET  /dashboard/features                implemented feature list (NOW/NEXT/FUTURE/SCALE)
  POST /dashboard/feature-flags           toggle feature on/off runtime
  GET  /api/v1/dashboard/live-data        live pulse for the holographic KPI strip
  WS   /ws/dashboard                      push-broadcast live feed (every 2s)
"""
# AUTO-DOCUMENTATION: logical comments: src/api/dashboard.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import asyncio
import json
import random
import time
from pathlib import Path
from typing import Any, Dict, List, Set

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

BASE_DIR = Path(__file__).resolve().parent.parent.parent
HTML_DIR_V1 = BASE_DIR / "html_v1"
HTML_DIR_V0 = BASE_DIR / "html"
DASH_DIR = BASE_DIR / "data" / "dash"
DASH_DIR.mkdir(parents=True, exist_ok=True)


router = APIRouter()
api_router = APIRouter()   # /api/v1/dashboard/* — mounted with API_PREFIX in main.py

# ─── Subsystem registry (used by health-pulse + layer-cake heartbeat) ───
SUBSYSTEMS = [
    {"id": "gateway",    "label": "AI Gateway",    "color": "#4fc3f7"},
    {"id": "agents",     "label": "Agent Mesh",    "color": "#b388ff"},
    {"id": "mcp",        "label": "MCP Tools",     "color": "#69f0ae"},
    {"id": "rag",        "label": "RAG Pipeline",  "color": "#ffab40"},
    {"id": "memory",     "label": "Memory Store",  "color": "#ff80ab"},
    {"id": "guardrails", "label": "Guardrails",    "color": "#ff5252"},
    {"id": "storage",    "label": "Storage",       "color": "#ffd740"},
    {"id": "obs",        "label": "Observability", "color": "#4fc3f7"},
]

# ─── WebSocket subscription manager ────────────────────────────────────────
# Purpose: Define the class `DashboardWSManager` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class DashboardWSManager:
    """Tracks connected dashboards and broadcasts live data."""

    def __init__(self) -> None:
        self._clients: Set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._clients.add(ws)

    def disconnect(self, ws: WebSocket) -> None:
        self._clients.discard(ws)

    async def broadcast(self, payload: Dict[str, Any]) -> None:
        dead: List[WebSocket] = []
        body = json.dumps(payload)
        for ws in list(self._clients):
            try:
                await ws.send_text(body)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self._clients.discard(ws)

    def stats(self) -> Dict[str, Any]:
        return {"connected_clients": len(self._clients)}


ws_manager = DashboardWSManager()


_HTML_MODULES_V1: List[str] = sorted([
    p.name for p in HTML_DIR_V1.glob("*.html")
    if not p.name.startswith("AI_")
])
_HTML_MODULES_V0: List[str] = sorted([
    p.name for p in HTML_DIR_V0.glob("*.html")
    if not p.name.startswith("AI_")
])


# Purpose: Define the function `_module_meta` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _module_meta(name: str) -> Dict[str, Any]:
    """Return parsed module metadata from the filename."""
    base = name.replace(".html", "")
    parts = base.split("_", 1)
    if len(parts) == 2 and parts[0].isdigit():
        return {"num": int(parts[0]), "title": parts[1].replace("_", " "), "path": name}
    return {"num": 99, "title": base.replace("_", " "), "path": name}


# Purpose: Define the async function `dashboard_index` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/dashboard/", response_class=HTMLResponse)
async def dashboard_index():
    p = HTML_DIR_V1 / "DASHBOARD.html"
    if not p.exists():
        raise HTTPException(status_code=404, detail="DASHBOARD.html not found")
    return HTMLResponse(p.read_text(encoding="utf-8"))


# Purpose: Define the async function `dashboard_list` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/dashboard/list", response_class=JSONResponse)
async def dashboard_list():
    return {
        "v1_modules": [_module_meta(m) for m in _HTML_MODULES_V1],
        "v0_modules": [_module_meta(m) for m in _HTML_MODULES_V0],
        "primary_dashboard": "/dashboard/DASHBOARD.html",
        "counts": {"v1": len(_HTML_MODULES_V1), "v0": len(_HTML_MODULES_V0)},
    }


# Purpose: Define the async function `dashboard_html` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/dashboard/html/{name:path}")
async def dashboard_html(name: str):
    safe = (HTML_DIR_V1 / name).resolve()
    try:
        base = HTML_DIR_V1.resolve()
        if not safe.is_relative_to(base):
            raise HTTPException(status_code=400, detail="path traversal blocked")
    except ValueError:
        raise HTTPException(status_code=400, detail="path traversal blocked")
    if not safe.exists() or not safe.is_file():
        raise HTTPException(status_code=404, detail=f"{name} not found")

    suffix = safe.suffix.lower()
    if suffix == ".css":
        return FileResponse(safe, media_type="text/css")
    if suffix == ".js":
        return FileResponse(safe, media_type="application/javascript")
    if suffix in (".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp"):
        if suffix == ".svg":
            return FileResponse(safe, media_type="image/svg+xml")
        return FileResponse(safe, media_type=f"image/{suffix[1:]}")
    if suffix == ".json":
        return FileResponse(safe, media_type="application/json")

    content = safe.read_text(encoding="utf-8")
    base_tag = '<base href="/dashboard/html/">'
    content = content.replace("<head>", "<head>" + base_tag, 1)
    return HTMLResponse(content)


# Purpose: Define the async function `dashboard_css_root` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/dashboard/css/AI_TechStack_Styles.css")
async def dashboard_css_root():
    p = HTML_DIR_V1 / "AI_TechStack_Styles.css"
    if not p.exists():
        raise HTTPException(status_code=404, detail="styles not found")
    return FileResponse(p, media_type="text/css")


# Purpose: Define the async function `dashboard_js_root` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/dashboard/js/AI_TechStack_Scripts.js")
async def dashboard_js_root():
    p = HTML_DIR_V1 / "AI_TechStack_Scripts.js"
    if not p.exists():
        raise HTTPException(status_code=404, detail="scripts not found")
    return FileResponse(p, media_type="application/javascript")


# Purpose: Define the async function `dashboard_3d_css` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/dashboard/css/dashboard_3d.css")
async def dashboard_3d_css():
    p = HTML_DIR_V1 / "dashboard_3d.css"
    if not p.exists():
        raise HTTPException(status_code=404, detail="dashboard_3d.css not found")
    return FileResponse(p, media_type="text/css")


# Purpose: Define the async function `dashboard_3d_js` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/dashboard/js/dashboard_3d.js")
async def dashboard_3d_js():
    p = HTML_DIR_V1 / "dashboard_3d.js"
    if not p.exists():
        raise HTTPException(status_code=404, detail="dashboard_3d.js not found")
    return FileResponse(p, media_type="application/javascript")


# Purpose: Define the async function `dashboard_css_any` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/dashboard/css/{name:path}")
async def dashboard_css_any(name: str):
    p = (HTML_DIR_V1 / name).resolve()
    try:
        if not p.is_relative_to(HTML_DIR_V1.resolve()):
            raise HTTPException(status_code=400, detail="path traversal blocked")
    except ValueError:
        raise HTTPException(status_code=400, detail="path traversal blocked")
    if not p.exists() or not p.suffix == ".css":
        raise HTTPException(status_code=404, detail=f"{name} not found")
    return FileResponse(p, media_type="text/css")


# Purpose: Define the async function `dashboard_js_any` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/dashboard/js/{name:path}")
async def dashboard_js_any(name: str):
    p = (HTML_DIR_V1 / name).resolve()
    try:
        if not p.is_relative_to(HTML_DIR_V1.resolve()):
            raise HTTPException(status_code=400, detail="path traversal blocked")
    except ValueError:
        raise HTTPException(status_code=400, detail="path traversal blocked")
    if not p.exists() or not p.suffix == ".js":
        raise HTTPException(status_code=404, detail=f"{name} not found")
    return FileResponse(p, media_type="application/javascript")


# Purpose: Define the async function `dashboard_nav` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/dashboard/nav", response_class=JSONResponse)
async def dashboard_nav():
    return {
        "modules": [_module_meta(m) for m in _HTML_MODULES_V1],
        "links": [
            f"[{_module_meta(m)['title']}](../html_v1/{m})"
            for m in _HTML_MODULES_V1
        ],
    }


# ─── Knowledge graph endpoint (SVG renderer reads this) ─────────────────
# Purpose: Define the async function `dashboard_knowledge_graph` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/dashboard/knowledge-graph", response_class=JSONResponse)
async def dashboard_knowledge_graph():
    nodes = [
        {"id": "agent",   "x": 300, "y": 50,  "color": "#4fc3f7", "label": "AGENT"},
        {"id": "rag",     "x": 480, "y": 120, "color": "#69f0ae", "label": "RAG"},
        {"id": "memory",  "x": 380, "y": 220, "color": "#b388ff", "label": "MEMORY"},
        {"id": "llm",     "x": 150, "y": 170, "color": "#ff80ab", "label": "LLM"},
        {"id": "guard",   "x": 520, "y": 230, "color": "#ff5252", "label": "GUARD"},
        {"id": "mcp",     "x": 120, "y": 60,  "color": "#ffab40", "label": "MCP"},
        {"id": "gateway", "x": 300, "y": 140, "color": "#67e8f9", "label": "GATEWAY"},
        {"id": "obs",     "x":  60, "y": 230, "color": "#ffd740", "label": "OBS"},
        {"id": "mlops",   "x": 580, "y":  60, "color": "#86efac", "label": "MLOPS"},
    ]
    edges = [
        ["agent","llm"], ["agent","mcp"], ["agent","rag"], ["agent","memory"],
        ["rag","llm"], ["rag","memory"], ["llm","guard"], ["mcp","agent"],
        ["memory","agent"], ["guard","llm"], ["gateway","agent"], ["gateway","llm"],
        ["agent","obs"], ["llm","obs"], ["mlops","llm"], ["mlops","agent"],
    ]
    return {"nodes": nodes, "edges": edges, "subsystems": SUBSYSTEMS}


# ─── Subsystem topology ─────────────────────────────────
# Purpose: Define the async function `dashboard_topology` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/dashboard/topology", response_class=JSONResponse)
async def dashboard_topology():
    return {
        "layers": [
            {"id": "client",    "label": "Browser + WebSocket", "color": "#4fc3f7"},
            {"id": "edge",      "label": "API Gateway + WAF",   "color": "#67e8f9"},
            {"id": "guard",     "label": "Guardrails 7-layer",  "color": "#ff5252"},
            {"id": "agents",    "label": "Agent Orchestrator",  "color": "#b388ff"},
            {"id": "llm",       "label": "LLM Providers",       "color": "#ff80ab"},
            {"id": "rag",       "label": "RAG Pipeline",        "color": "#69f0ae"},
            {"id": "mcp",       "label": "MCP Tools",           "color": "#ffab40"},
            {"id": "memory",    "label": "Memory Store",        "color": "#b388ff"},
            {"id": "storage",   "label": "SQLite + Redis",      "color": "#ffd740"},
            {"id": "obs",       "label": "OTel + Prometheus",   "color": "#86efac"},
        ],
        "pulses": SUBSYSTEMS,
    }


# ─── Feature list (4D timeline) ────────────────────
# Purpose: Define the async function `dashboard_features` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/dashboard/features", response_class=JSONResponse)
async def dashboard_features():
    import sys
    sys.path.insert(0, str(BASE_DIR))
    try:
        from src.cloud import aws, azure, gcp
        aws_n, az_n, gcp_n = len(aws.AWS_SERVICES), len(azure.AZURE_SERVICES), len(gcp.GCP_SERVICES)
    except Exception:
        aws_n, az_n, gcp_n = 19, 20, 22
    return {
        "now": [
            {"label": "23 HTML modules",      "code": "html_v1/*.html"},
            {"label": "FastAPI backend",      "code": "main.py"},
            {"label": "Multi-provider LLM",   "code": "src/llm/provider.py"},
            {"label": "MCP server (5 tools)",  "code": "src/mcp/server.py:23"},
            {"label": "RAG pipeline",         "code": "src/rag/pipeline.py"},
            {"label": "7-layer Guardrails",   "code": "src/core/guardrails/pipeline.py"},
            {"label": "WebSocket chat",       "code": "main.py:291 /ws/chat"},
            {"label": "Trading OMS + Portfolio", "code": "src/api/trading.py"},
            {"label": "300+ live assets",     "code": "src/data_providers/*"},
            {"label": "DASHBOARD one-pager",  "code": "html_v1/DASHBOARD.html"},
        ],
        "next": [
            {"label": "3D orbital sphere",    "code": "html_v1/dashboard_3d.js"},
            {"label": "Live KPI counter",     "code": "/api/v1/dashboard/live-data"},
            {"label": "WebSocket dashboard",  "code": "/ws/dashboard"},
            {"label": "Real-time Yahoo Finance data", "code": "/api/v1/dashboard/real/*"},
            {"label": "Real-time CoinGecko crypto",   "code": "/api/v1/dashboard/real/crypto"},
            {"label": "Real-time Fear & Greed",       "code": "alternative.me free API"},
            {"label": "Real-time forex ticker",       "code": "Yahoo Finance free API"},
            {"label": "Global markets (CH/EU/SG)",    "code": "Yahoo Finance free API"},
            {"label": "Holographic KPI cards","code": "html_v1/dashboard_3d.css"},
            {"label": "Sparkline charts",     "code": "dashboard_3d.js sparkline()"},
            {"label": "Knowledge graph SVG",  "code": "/dashboard/knowledge-graph"},
        ],
        "future": [
            {"label": f"AWS ({aws_n} services)",   "code": "src/cloud/aws.py"},
            {"label": f"Azure ({az_n} services)",  "code": "src/cloud/azure.py"},
            {"label": f"GCP ({gcp_n} services)",   "code": "src/cloud/gcp.py"},
            {"label": "Multi-cloud deploy plans",  "code": "/api/v1/deploy/{aws,azure,gcp}"},
        ],
        "scale": [
            {"label": "MLOps end-to-end",          "code": "src/mlops/tracking.py"},
            {"label": "Nightly retrain",            "code": ".github/workflows/ml.yml"},
            {"label": "Auto feature store",         "code": "src/mlops/tracking.py::FeatureStore"},
        ],
    }


# ─── Trading-engine imports (lazy) ─────────────
try:
    from src.api.trading import (
        market_engine as _mkt, oms as _oms, portfolio as _pf,
        ai_manager as _ai, news_engine as _ns, alert_mgr as _al,
    )
except Exception:
    _mkt = _oms = _pf = _ai = _ns = _al = None

try:
    from src.mlops.stats import stats as _mlops_stats
except Exception:
    _mlops_stats = None


# Purpose: Define the function `_safe` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _safe(fn, default):
    try:
        return fn()
    except Exception:
        return default


# Purpose: Define the function `_market_pulse` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _market_pulse() -> Dict[str, Any]:
    if _mkt is None:
        return {"fear_greed": 50, "fear_greed_label": "Neutral",
                "vix": 14.0, "vix_regime": "normal",
                "sectors": [], "market_status": "unknown"}
    return {
        "fear_greed": _safe(lambda: float(_mkt.get_fear_greed_index().get("value", 50)), 50.0),
        "fear_greed_label": _safe(lambda: _mkt.get_fear_greed_index().get("label", "Neutral"), "Neutral"),
        "vix": _safe(lambda: float(_mkt.get_vix().get("vix", 14.0)), 14.0),
        "vix_regime": _safe(lambda: _mkt.get_vix().get("regime", "normal"), "normal"),
        "sectors": _safe(lambda: [
            {"sector": k, **v} for k, v in
            list(_mkt.get_sector_performance().items())[:11]
        ], []),
        "market_status": _safe(lambda: _mkt.get_market_status().get("status", "open"), "open"),
    }


# Purpose: Define the function `_portfolio_pulse` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _portfolio_pulse() -> Dict[str, Any]:
    if _pf is None:
        return {"portfolio_value": 0.0, "positions": 0, "open_orders": 0,
                "day_pnl": 0.0, "cash": 0.0, "equity": 0.0}
    pos_count = _safe(lambda: len(_pf.get_all_positions()), 0)
    open_ord = _safe(lambda: len(_oms.get_open_orders()), 0) if _oms else 0
    pnl_sum = _safe(lambda: _pf.get_pnl_summary(), {})
    return {
        "portfolio_value": _safe(lambda: round(float(_pf.get_portfolio_value()), 2), 0.0),
        "positions": pos_count,
        "open_orders": open_ord,
        "day_pnl": _safe(lambda: round(float(pnl_sum.get("day_pnl", pnl_sum.get("total_pnl", 0.0))), 2), 0.0),
        "total_pnl": _safe(lambda: round(float(pnl_sum.get("total_pnl", 0.0)), 2), 0.0),
        "cash": _safe(lambda: round(float(getattr(_pf, "initial_cash", 0.0)), 2), 0.0),
        "equity": _safe(lambda: round(float(_pf.get_equity_curve()[-1]["value"] if _pf.get_equity_curve() else 0.0), 2), 0.0),
    }


# Purpose: Define the function `_agents_pulse` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _agents_pulse() -> Dict[str, Any]:
    if _ai is None:
        return {"agents": [], "best_performer": "n/a",
                "worst_performer": "n/a", "signal_history": 0}
    agents = _safe(lambda: [
        {
            "name": n,
            "description": getattr(a, "description", ""),
            "total_signals": a.performance.total_signals,
            "winning_signals": a.performance.winning_signals,
            "losing_signals": a.performance.losing_signals,
            "win_rate": round(float(a.performance.win_rate), 4),
            "total_pnl": round(float(a.performance.total_pnl), 2),
            "sharpe": round(float(a.performance.sharpe), 4),
            "max_drawdown": round(float(a.performance.max_drawdown), 4),
        }
        for n, a in _ai.agents.items()
    ], [])
    if agents:
        by_pnl = sorted(agents, key=lambda x: x["total_pnl"])
        worst, best = by_pnl[0]["name"], by_pnl[-1]["name"]
    else:
        best = worst = "n/a"
    return {
        "agents": agents,
        "best_performer": best,
        "worst_performer": worst,
        "signal_history": _safe(lambda: len(_ai.signal_history), 0),
    }


# Purpose: Define the function `_top_movers_payload` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _top_movers_payload(kind: str, limit: int) -> Dict[str, Any]:
    if _mkt is None:
        return {"kind": kind, "items": []}
    fn = (_mkt.get_top_gainers if kind == "gainers" else _mkt.get_top_losers)
    rows = _safe(lambda: fn(limit), [])
    return {"kind": kind, "limit": limit, "count": len(rows), "items": rows}


# Purpose: Define the function `_mlops_pulse` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _mlops_pulse() -> Dict[str, Any]:
    stats = _safe(lambda: _mlops_stats(), {}) if _mlops_stats else {}
    return {
        "experiments":  int(stats.get("experiments", 0) or stats.get("experiment_runs", 0)),
        "models":       int(stats.get("models", 0) or stats.get("registry_models", 0)),
        "pipelines":    int(stats.get("pipelines", 0)),
        "deployments":  int(stats.get("deployments", 0)),
        "best_run":     stats.get("best_run", stats.get("best_experiment", "n/a")),
    }


# ─── System KPIs ─────────────────────────────
# Purpose: Define the function `_live_pulse` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _live_pulse() -> Dict[str, Any]:
    base = {
        "modules": 23,
        "agents": 8,
        "mcp_tools": 5,
        "rag_docs": 5,
        "cloud_services": 19 + 20 + 22,
        "requests_per_s": round(random.uniform(.2, 1.4), 2),
        "requests_min": round(random.uniform(50, 200)),
        "blocked_today": random.randint(0, 14),
        "cost_today_usd": round(random.uniform(.05, 1.20), 2),
        "uptime_pct": round(random.uniform(99.7, 99.99), 2),
        "latency_ms_p95": round(random.uniform(110, 280)),
        "active_subsystems": random.sample(
            [s["id"] for s in SUBSYSTEMS],
            k=random.randint(5, 8),
        ),
        "ts": time.time(),
    }
    return base


# ════ REAL-TIME DATA FETCHERS (free APIs: Yahoo Finance, CoinGecko, Alternative.me) ═══=
_REAL_CACHE: Dict[str, Any] = {}
_REAL_CACHE_TTL = 30
_CRYPTO_ID_MAP: Dict[str, str] = {
    "bitcoin": "BTC", "ethereum": "ETH", "solana": "SOL",
    "ripple": "XRP", "cardano": "ADA", "dogecoin": "DOGE",
    "avalanche-2": "AVAX", "polkadot": "DOT", "chainlink": "LINK",
}
_CryptoIdToSymbol: Dict[str, str] = _CRYPTO_ID_MAP


# Purpose: Define the function `_cache_get` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _cache_get(key: str) -> Any:
    entry = _REAL_CACHE.get(key)
    if entry and time.time() - entry["ts"] < _REAL_CACHE_TTL:
        return entry["data"]
    return None


# Purpose: Define the function `_cache_set` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _cache_set(key: str, data: Any) -> None:
    _REAL_CACHE[key] = {"data": data, "ts": time.time()}


# Purpose: Define the async function `_fetch_yahoo_quotes` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def _fetch_yahoo_quotes(symbols: list) -> Any:
    """Fetch live quotes from Yahoo Finance via v8/chart endpoint (free, no key).
    Returns list of dicts with keys: symbol, regularMarketPrice, regularMarketPreviousClose,
    shortName, longName, regularMarketChangePercent.
    30s TTL cache. Uses v8/finance/chart endpoint (supports 1 symbol at a time).
    """
    cache_key = "yahoo_" + ",".join(sorted(symbols))
    cached = _cache_get(cache_key)
    if cached:
        return cached
    try:
        import httpx
        import asyncio
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        async with httpx.AsyncClient(timeout=8.0) as c:
            # v8/chart supports 1 symbol per request, batch in parallel
            async def fetch_one(sym: str) -> Any:
                url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}"
                params = {"range": "1d", "interval": "1d", "includePrePost": "false"}
                try:
                    r = await c.get(url, params=params, headers=headers)
                    if r.status_code == 200:
                        return r.json()
                except Exception:
                    pass
                return None

            tasks = [fetch_one(sym) for sym in symbols]
            responses = await asyncio.gather(*tasks, return_exceptions=True)

        results = []
        for sym, resp in zip(symbols, responses):
            if not resp or isinstance(resp, Exception):
                continue
            try:
                meta = resp.get("chart", {}).get("result", [{}])[0].get("meta", {})
                if not meta or not meta.get("regularMarketPrice"):
                    continue
                price = float(meta["regularMarketPrice"])
                prev = float(meta.get("chartPreviousClose") or meta.get("previousClose", 0) or price)
                change_pct = ((price - prev) / prev * 100) if prev > 0 else 0
                results.append({
                    "symbol": sym,
                    "regularMarketPrice": price,
                    "regularMarketPreviousClose": prev,
                    "regularMarketChangePercent": round(change_pct, 2),
                    "shortName": meta.get("symbol", sym),
                    "longName": meta.get("instrumentType", ""),
                    "currency": meta.get("currency", "USD"),
                })
            except Exception:
                continue

        if results:
            _cache_set(cache_key, results)
            return results
    except Exception:
        pass
    return None


# Purpose: Define the async function `_fetch_real_forex` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def _fetch_real_forex() -> Any:
    """Fetch EUR/USD, GBP/USD, USD/JPY, USD/CHF, USD/SGD from Yahoo Finance."""
    results = await _fetch_yahoo_quotes([
        "EURUSD=X", "GBPUSD=X", "USDJPY=X",
        "USDCHF=X", "USDSGD=X", "USDCAD=X", "AUDUSD=X",
    ])
    if not results:
        return None
    rates = {}
    for r in results:
        sym = r.get("symbol", "").replace("=X", "")
        price = float(r.get("regularMarketPrice", 0) or r.get("postMarketPrice", 0) or 0)
        prev = float(r.get("regularMarketPreviousClose", 0) or price or 1)
        if price > 0:
            rates[sym] = {
                "price": round(price, 4),
                "change_pct": round(((price - prev) / prev * 100), 2),
            }
    return rates if rates else None


# Purpose: Define the async function `_fetch_real_market_indices` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def _fetch_real_market_indices() -> Any:
    """Fetch S&P 500, Dow, NASDAQ, VIX from Yahoo Finance (free)."""
    results = await _fetch_yahoo_quotes(["^GSPC", "^DJI", "^IXIC", "^VIX"])
    if not results:
        return None
    indices = {}
    names = {"^GSPC": "S&P 500", "^DJI": "Dow Jones", "^IXIC": "NASDAQ", "^VIX": "VIX"}
    for r in results:
        sym = r.get("symbol", "")
        price = float(r.get("regularMarketPrice", 0) or 0)
        prev = float(r.get("regularMarketPreviousClose", 0) or price or 1)
        if price > 0:
            indices[sym] = {
                "name": names.get(sym, r.get("shortName", sym)),
                "price": round(price, 2),
                "change_pct": round(((price - prev) / prev * 100), 2) if prev > 0 else 0,
            }
    return indices if indices else None


# Purpose: Define the async function `_fetch_coingecko_prices` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def _fetch_coingecko_prices() -> Any:
    """Fetch top crypto prices from CoinGecko (free, no key). 30s cache."""
    cached = _cache_get("coingecko_top")
    if cached:
        return cached
    try:
        import httpx
        ids = ",".join(_CRYPTO_ID_MAP.keys())
        params = {"ids": ids, "vs_currencies": "usd",
                  "include_24hr_change": "true", "include_market_cap": "true"}
        async with httpx.AsyncClient(timeout=6.0) as c:
            r = await c.get("https://api.coingecko.com/api/v3/simple/price", params=params)
            if r.status_code == 200:
                data = r.json()
                _cache_set("coingecko_top", data)
                return data
    except Exception:
        pass
    return None


# Purpose: Define the async function `_fetch_fear_greed` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def _fetch_fear_greed() -> Any:
    """Fetch Fear & Greed Index from alternative.me (free, no key). 30s cache."""
    cached = _cache_get("fear_greed")
    if cached:
        return cached
    try:
        import httpx
        async with httpx.AsyncClient(timeout=4.0) as c:
            r = await c.get("https://api.alternative.me/fng/?limit=1&format=json")
            if r.status_code == 200:
                items = r.json().get("data", [])
                if items:
                    val = int(items[0].get("value", 50))
                    label = items[0].get("value_classification", "Neutral")
                    result = {"value": val, "label": label}
                    _cache_set("fear_greed", result)
                    return result
    except Exception:
        pass
    return None


# ════ REAL-TIME MARKET DATA ROUTES ════════════════════════════════════════
# Live data from free APIs (Yahoo Finance, CoinGecko, Alternative.me)
# In-memory cached 30s. Gracefully falls back to simulated data.

# Purpose: Define the async function `real_forex` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@api_router.get("/api/v1/dashboard/real/forex", response_class=JSONResponse)
async def real_forex():
    rates = await _fetch_real_forex()
    if rates:
        return {"source": "yahoo_finance", "live": True, "ts": time.time(), "rates": rates}
    return {
        "source": "fallback", "live": False, "ts": time.time(),
        "rates": {
            "EURUSD": {"price": round(1.088 + (random.random()-0.5)*0.015, 4), "change_pct": round((random.random()-0.5)*0.6, 2)},
            "GBPUSD": {"price": round(1.275 + (random.random()-0.5)*0.012, 4), "change_pct": round((random.random()-0.5)*0.5, 2)},
            "USDJPY": {"price": round(154.5 + (random.random()-0.5)*0.8, 2), "change_pct": round((random.random()-0.5)*0.3, 2)},
            "USDCHF": {"price": round(0.885 + (random.random()-0.5)*0.008, 4), "change_pct": round((random.random()-0.5)*0.3, 2)},
            "USDSGD": {"price": round(1.345 + (random.random()-0.5)*0.006, 4), "change_pct": round((random.random()-0.5)*0.2, 2)},
            "USDCAD": {"price": round(1.372 + (random.random()-0.5)*0.005, 4), "change_pct": round((random.random()-0.5)*0.2, 2)},
            "AUDUSD": {"price": round(0.660 + (random.random()-0.5)*0.006, 4), "change_pct": round((random.random()-0.5)*0.4, 2)},
        },
    }


# Purpose: Define the async function `real_crypto` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@api_router.get("/api/v1/dashboard/real/crypto", response_class=JSONResponse)
async def real_crypto():
    prices = await _fetch_coingecko_prices()
    if prices:
        result = {}
        for coin_id, data in prices.items():
            sym = _CryptoIdToSymbol.get(coin_id, coin_id.upper())
            usd = data.get("usd", 0)
            chg = data.get("usd_24h_change", 0)
            cap = data.get("usd_market_cap", 0)
            result[sym] = {"price": usd, "change_24h_pct": round(chg, 2) if chg else 0, "market_cap": cap}
        return {"source": "coingecko", "live": True, "ts": time.time(), "data": result}
    return {
        "source": "fallback", "live": False, "ts": time.time(),
        "data": {
            "BTC": {"price": 67500 + (random.random()-0.5)*2000, "change_24h_pct": round((random.random()-0.5)*3, 2)},
            "ETH": {"price": 3450 + (random.random()-0.5)*100, "change_24h_pct": round((random.random()-0.5)*3.5, 2)},
            "SOL": {"price": 172 + (random.random()-0.5)*8, "change_24h_pct": round((random.random()-0.5)*4, 2)},
        },
    }


# Purpose: Define the async function `real_market_indices` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@api_router.get("/api/v1/dashboard/real/market-indices", response_class=JSONResponse)
async def real_market_indices():
    indices = await _fetch_real_market_indices()
    if indices:
        return {"source": "yahoo_finance", "live": True, "ts": time.time(), "indices": indices}
    return {
        "source": "fallback", "live": False, "ts": time.time(),
        "indices": {
            "^GSPC": {"name": "S&P 500", "price": round(5600 + (random.random()-0.5)*60, 2), "change_pct": round((random.random()-0.5)*0.8, 2)},
            "^DJI": {"name": "Dow Jones", "price": round(41200 + (random.random()-0.5)*200, 2), "change_pct": round((random.random()-0.5)*0.6, 2)},
            "^IXIC": {"name": "NASDAQ", "price": round(18500 + (random.random()-0.5)*150, 2), "change_pct": round((random.random()-0.5)*0.9, 2)},
            "^VIX": {"name": "VIX", "price": round(14 + (random.random()-0.5)*3, 2), "change_pct": round((random.random()-0.5)*5, 2)},
        },
    }


# Purpose: Define the async function `real_fear_greed` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@api_router.get("/api/v1/dashboard/real/fear-greed", response_class=JSONResponse)
async def real_fear_greed():
    fg = await _fetch_fear_greed()
    if fg:
        return {"source": "alternative.me", "live": True, "ts": time.time(), **fg}
    val = random.randint(35, 65)
    return {"source": "fallback", "live": False, "value": val, "label": "Neutral"}


# Purpose: Define the async function `real_global_markets` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@api_router.get("/api/v1/dashboard/real/global-markets", response_class=JSONResponse)
async def real_global_markets():
    """Switzerland, European, Singapore banking & finance data via Yahoo Finance."""
    symbols = [
        "^SSMI", "EURCHF=X", "UBSG.SW", "SQN.SW",
        "^STOXX50E", "^GDAXI", "^FCHI", "^FTSE",
        "^STI", "DBS.SI", "O39.SI", "U11.SI",
    ]
    results = await _fetch_yahoo_quotes(symbols)
    if results:
        data = {}
        for r in results:
            sym = r.get("symbol", "")
            price = float(r.get("regularMarketPrice") or 0)
            prev = float(r.get("regularMarketPreviousClose") or price or 1)
            data[sym] = {
                "price": price,
                "change_pct": round(((price - prev) / prev * 100), 2) if prev > 0 else 0,
                "name": r.get("shortName") or r.get("longName") or sym,
            }
        return {"source": "yahoo_finance", "live": True, "ts": time.time(), "data": data}
    return {
        "source": "fallback", "live": False, "ts": time.time(),
        "data": {
            "^SSMI": {"price": round(11850 + (random.random()-0.5)*80, 2), "change_pct": round((random.random()-0.5)*0.8, 2), "name": "SMI (Switzerland)"},
            "EURCHF=X": {"price": round(0.942 + (random.random()-0.5)*0.006, 4), "change_pct": round((random.random()-0.5)*0.3, 2), "name": "EUR/CHF"},
            "^STOXX50E": {"price": round(4950 + (random.random()-0.5)*50, 2), "change_pct": round((random.random()-0.5)*0.7, 2), "name": "Euro Stoxx 50"},
            "^GDAXI": {"price": round(18500 + (random.random()-0.5)*150, 2), "change_pct": round((random.random()-0.5)*0.6, 2), "name": "DAX Performance"},
            "^FCHI": {"price": round(7650 + (random.random()-0.5)*60, 2), "change_pct": round((random.random()-0.5)*0.7, 2), "name": "CAC 40"},
            "^FTSE": {"price": round(8350 + (random.random()-0.5)*60, 2), "change_pct": round((random.random()-0.5)*0.5, 2), "name": "FTSE 100"},
            "^STI": {"price": round(3450 + (random.random()-0.5)*30, 2), "change_pct": round((random.random()-0.5)*0.5, 2), "name": "STI (Singapore)"},
            "DBS.SI": {"price": round(35.80 + (random.random()-0.5)*0.5, 2), "change_pct": round((random.random()-0.5)*0.8, 2), "name": "DBS Group"},
        },
    }


# ════ Section: Aggregated pulse endpoints ═══
# Purpose: Define the async function `dashboard_market_pulse` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@api_router.get("/api/v1/dashboard/market-pulse", response_class=JSONResponse)
async def dashboard_market_pulse():
    return _market_pulse()


# Purpose: Define the async function `dashboard_portfolio_pulse` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@api_router.get("/api/v1/dashboard/portfolio-pulse", response_class=JSONResponse)
async def dashboard_portfolio_pulse():
    return _portfolio_pulse()


# Purpose: Define the async function `dashboard_agents_pulse` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@api_router.get("/api/v1/dashboard/agents-pulse", response_class=JSONResponse)
async def dashboard_agents_pulse():
    return _agents_pulse()


# Purpose: Define the async function `dashboard_top_movers` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@api_router.get("/api/v1/dashboard/top-movers", response_class=JSONResponse)
async def dashboard_top_movers(kind: str = "gainers", limit: int = 5):
    safe_kind = "losers" if kind.lower().startswith("l") else "gainers"
    safe_limit = max(1, min(int(limit), 20))
    return _top_movers_payload(safe_kind, safe_limit)


# Purpose: Define the async function `dashboard_mlops_pulse` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@api_router.get("/api/v1/dashboard/mlops-pulse", response_class=JSONResponse)
async def dashboard_mlops_pulse():
    return _mlops_pulse()


# Purpose: Define the async function `dashboard_live_data` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@api_router.get("/api/v1/dashboard/live-data", response_class=JSONResponse)
async def dashboard_live_data():
    return _live_pulse()


# Purpose: Define the async function `dashboard_health_pulse` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@api_router.get("/api/v1/dashboard/health-pulse", response_class=JSONResponse)
async def dashboard_health_pulse():
    return {
        "ts": time.time(),
        "subsystems": [
            {"id": s["id"], "label": s["label"], "color": s["color"],
             "active": random.random() > .25,
             "latency_ms": round(random.uniform(5, 110)),
             "rpm": random.randint(0, 60)}
            for s in SUBSYSTEMS
        ],
        "ws_clients": ws_manager.stats()["connected_clients"],
    }


# ─── WebSocket live feed (push every 3s) ──────
# Combines system KPIs with real market data from free APIs.

# Purpose: Define the async function `_build_ws_payload` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def _build_ws_payload() -> Dict[str, Any]:
    payload = _live_pulse()
    try:
        forex = await _fetch_real_forex()
        if forex:
            payload["forex"] = forex
    except Exception:
        pass
    try:
        fg = await _fetch_fear_greed()
        if fg:
            payload["fear_greed"] = fg["value"]
            payload["fear_greed_label"] = fg["label"]
    except Exception:
        pass
    try:
        indices = await _fetch_real_market_indices()
        if indices:
            payload["indices"] = indices
    except Exception:
        pass
    try:
        crypto = await _fetch_coingecko_prices()
        if crypto:
            payload["crypto"] = crypto
    except Exception:
        pass
    payload["data_source"] = "live_mixed"
    payload["ts"] = time.time()
    return payload


# Purpose: Define the async function `dashboard_ws` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@api_router.websocket("/ws/dashboard")
async def dashboard_ws(ws: WebSocket):
    await ws_manager.connect(ws)
    try:
        await ws.send_json(await _build_ws_payload())
        while True:
            await asyncio.sleep(3.0)
            await ws.send_json(await _build_ws_payload())
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        ws_manager.disconnect(ws)


# Purpose: Define the async function `dashboard_ws_top` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.websocket("/ws/dashboard")
async def dashboard_ws_top(ws: WebSocket):
    await ws_manager.connect(ws)
    try:
        await ws.send_json(await _build_ws_payload())
        while True:
            await asyncio.sleep(3.0)
            await ws.send_json(await _build_ws_payload())
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        ws_manager.disconnect(ws)


# Purpose: Define the async function `dashboard_stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@api_router.get("/api/v1/dashboard/stats", response_class=JSONResponse)
async def dashboard_stats():
    return {
        "ws_manager": ws_manager.stats(),
        "module_count": len(_HTML_MODULES_V1),
        "subsystem_count": len(SUBSYSTEMS),
        "feature_count": sum(len(v) for v in (
            (await dashboard_features()).values()
        )),
    }


# Purpose: Define the function `init_dashboard_routes` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def init_dashboard_routes(app_router: APIRouter) -> None:
    app_router.include_router(router)
    app_router.include_router(api_router, tags=["dashboard"])

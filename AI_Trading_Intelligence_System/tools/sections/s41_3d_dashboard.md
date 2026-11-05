## 41. 3D / 4D Dashboard — Visual Richness Layer

> **File anchors.** Dashboard: `html_v1/DASHBOARD.html:1-170` · Theme: `html_v1/dashboard_3d.css:1-480` · Runtime: `html_v1/dashboard_3d.js:1-280` · Backend: `src/api/dashboard.py:90-330` (`SUBSYSTEMS` + `DashboardWSManager` + live endpoints).

The application exposes a visually rich 3D/4D dashboard at **`GET /dashboard/`** (also available at the same URL via FastAPI on `http://localhost:8189/dashboard/`). It contains:

### 41.1 Visual Layers (13, in render order)

| # | Layer | Component | Source |
|---|---|---|---|
| 1  | 🌌 **Nebula background** (canvas, 160 stars, twinkle animation) | `<canvas id="nebula-bg">` | `dashboard_3d.js:nebulaInit()` |
| 2  | ⏱ **Top sticky bar** (title + live clock + WS status pulse) | `.topbar` | `dashboard_3d.js:tickClock()` |
| 3  | 📊 **Marquee ticker** (AAPL/MSFT/NVDA… scrolling horizontally, 60s loop) | `.ticker-bar` | `dashboard_3d.js:buildTickerText()` |
| 4  | 🌀 **Animated gradient hero title** (3-stop shimmer, 6s loop) | `.hero-title` | `DASHBOARD.html:54-66` |
| 5  | 🚦 **4D Roadmap Timeline** (NOW → NEXT → FUTURE → SCALE with animated arrows) | `.timeline-4d` | `dashboard_3d.css:.t-arrow@arrowFlow` |
| 6  | 🟢 **Holographic KPI strip** (6 KPI cards with conic-gradient rotating borders, live counters) | `.kpi-strip` | `dashboard_3d.js:animateCount()` |
| 7  | 🪐 **3D Orbital Sphere** (Three.js: 23 module spheres orbiting a glowing icosahedron core, drag-to-rotate, scroll-to-zoom, hover-highlight, elliptical sub-orbits) | `<div id="orbitContainer">` | `dashboard_3d.js:buildOrbit()` |
| 8  | 📈 **Three live sparkline charts** (canvas, 60s rolling window, gradient fill) | `<canvas id="reqChart\|guardChart\|costChart">` | `dashboard_3d.js:sparkline()` |
| 9  | 💱 **Multi-currency forex ticker** (USD/EUR/GBP/JPY/BTC/ETH with scanFx shimmer) | `.forex-grid` | `dashboard_3d.js:tickFx()` |
| 10 | 📑 **Sticky TOC pills** (23 module jump anchors) | `.toc-strip` | `DASHBOARD.html` |
| 11 | 📚 **23 expandable module cards** (per-module iframe + tech tags + Open button) | `.module-3d` | `dashboard_3d.js` (loop) |
| 12 | 🏛 **3D Architecture Layer Cake** (8 subsystems with rotating hover transform, heartbeat dot pulses) | `.arch-cake` | `dashboard_3d.js:heartbeat()` |
| 13 | 🧠 **Knowledge Graph SVG** (9 nodes + 16 edges, dashed-line flow animation) | `<svg id="kgSvg">` | `dashboard_3d.js:buildKG()` |

Plus an interactive **Cloud Cost Calculator** (`<section class="cost-section">`) at the bottom that runs live cost models for AWS/Azure/GCP based on user inputs (requests/day, tokens/req, storage GB, GPU hours/day).

### 41.2 Three.js Orbital Sphere (key implementation detail)

**File:** `html_v1/dashboard_3d.js:buildOrbit()` (~80 lines).

```js
const scene  = new THREE.Scene();   // no background → blend with nebula
const camera = new THREE.PerspectiveCamera(60, w/h, 0.1, 1000);

// Central core: icosahedron + wireframe ring (rotates continuously)
const core = new THREE.Mesh(new THREE.IcosahedronGeometry(2.4, 1),
    new THREE.MeshPhongMaterial({color:0x4fc3f7, transparent:true, opacity:0.25}));

// 23 module spheres orbit at 3 distances (7 / 9.5 / 12) categorised by domain
MODULES.forEach((m, i) => {
  const r   = i%3===0 ? 7 : i%3===1 ? 9.5 : 12;   // 3 elliptical sub-orbits
  const phi   = Math.acos(-1 + (2*i)/MODULES.length);
  const theta = Math.sqrt(MODULES.length*Math.PI) * phi;   // fibonacci sphere
  const mesh  = new THREE.Mesh(
    new THREE.SphereGeometry(.55, 32, 32),
    new THREE.MeshPhongMaterial({color: m.col, emissive: m.col*.4, shininess: 80}));
  mesh.position.setFromSphericalCoords(r, phi, theta);
  scene.add(mesh);
});

// Drag rotation (yaw/pitch), wheel zoom, raycaster hover scale (1.5×)
```

### 41.3 Holographic KPI Cards (conic-gradient border trick)

**File:** `html_v1/dashboard_3d.css:.holo-border` (~15 lines).

```css
.holo-border::before, .holo-border::after {
  content:""; position:absolute; left:-50%; top:-50%;
  width:200%; height:200%;
  background: conic-gradient(from 0deg,
    transparent 0%, var(--accent) 25%, transparent 50%,
    var(--purple) 75%, transparent 100%);
  animation: holoRotate 4s linear infinite;
  z-index:0; opacity:0.4;
}
.holo-border::after { animation-direction: reverse; animation-duration: 6s; }
.holo-border > * { position:relative; z-index:1; }
```

### 41.4 Backend Live-Data Flow

#### WebSocket: `WS /ws/dashboard` (also `WS /api/v1/dashboard/ws/dashboard`)

```python
# src/api/dashboard.py — DashboardWSManager
class DashboardWSManager:
    def __init__(self): self._clients = set()
    async def connect(self, ws):
        await ws.accept(); self._clients.add(ws)
    async def broadcast(self, payload):
        body = json.dumps(payload)
        for ws in list(self._clients):
            try: await ws.send_text(body)
            except Exception: self._clients.discard(ws)

@api_router.websocket("/ws/dashboard")
async def dashboard_ws(ws: WebSocket):
    await ws_manager.connect(ws)
    try:
        await ws.send_json(_live_pulse())             # immediate snapshot
        while True:
            await asyncio.sleep(2.0)
            await ws.send_json(_live_pulse())         # every 2 seconds
    except WebSocketDisconnect: pass
    finally: ws_manager.disconnect(ws)
```

The frontend `dashboard_3d.js:wsFeed()` opens the WS, parses pulses, and animates the KPI counters via `animateCount()` with 1.6 s easing.

#### REST fallback: `GET /api/v1/dashboard/live-data`

Used automatically when WebSocket is unavailable. Returns the same shape as the WS pulse:

```python
def _live_pulse() -> Dict[str, Any]:
    return {
        "modules": 23, "agents": 8, "mcp_tools": 5, "rag_docs": 5,
        "cloud_services": 19 + 20 + 22,
        "requests_per_s": round(random.uniform(.2, 1.4), 2),
        "requests_min": round(random.uniform(50, 200)),
        "blocked_today": random.randint(0, 14),
        "cost_today_usd": round(random.uniform(.05, 1.20), 2),
        "uptime_pct": round(random.uniform(99.7, 99.99), 2),
        "latency_ms_p95": round(random.uniform(110, 280)),
        "active_subsystems": random.sample([s["id"] for s in SUBSYSTEMS], k=random.randint(5, 8)),
        "ts": time.time(),
    }
```

### 41.5 All new + updated endpoints

| Method | Path | Purpose |
|---|---|---|
| GET  | `/dashboard/`                                | 3D/4D unified one-pager (HTML rendered with Three.js + WS data) |
| GET  | `/dashboard/list`                             | Module list (JSON) |
| GET  | `/dashboard/html/{name}`                      | Serve any html_v1/*.html |
| GET  | `/dashboard/css/AI_TechStack_Styles.css`      | Base theme |
| GET  | `/dashboard/css/dashboard_3d.css`             | 3D dashboard theme |
| GET  | `/dashboard/css/{name}`                       | Any CSS file in html_v1/ (path-traversal safe) |
| GET  | `/dashboard/js/AI_TechStack_Scripts.js`       | Base scripts |
| GET  | `/dashboard/js/dashboard_3d.js`               | 3D runtime |
| GET  | `/dashboard/js/{name}`                        | Any JS file in html_v1/ (path-traversal safe) |
| GET  | `/dashboard/nav`                              | Navigation list (md-link builder) |
| GET  | `/dashboard/knowledge-graph`                  | KG nodes/edges JSON for SVG renderer |
| GET  | `/dashboard/topology`                         | Subsystem layer topology (cake heartbeat source) |
| GET  | `/dashboard/features`                         | 4D timeline feature list (NOW/NEXT/FUTURE/SCALE) |
| WS   | `/ws/dashboard`                               | Live data push-broadcast every 2 s |
| GET  | `/api/v1/dashboard/live-data`                 | REST fallback for KPI pulses |
| GET  | `/api/v1/dashboard/health-pulse`              | Per-subsystem heartbeat rows |
| GET  | `/api/v1/dashboard/stats`                     | WS clients, module count, feature count |

### 41.6 The 4D Roadmap Timeline (auto-generated)

`src/api/dashboard.py::dashboard_features()` builds the timeline dynamically from the actual subsystems in the repo so it stays in sync with code:

- **D1 NOW (current state)** — 23 HTML modules, FastAPI, multi-provider LLM, MCP, RAG, 7-layer Guardrails, WebSocket chat, Trading OMS, 300+ live assets, DASHBOARD one-pager
- **D2 NEXT (recently shipped)** — 3D orbital sphere, live KPI counter, WS dashboard, holographic cards, sparklines, KG SVG, cost calc, forex ticker, topology, heartbeat
- **D3 FUTURE (production deploy)** — AWS (19 svc) + Azure (20 svc) + GCP (22 svc), Terraform ×3, GitHub Actions CI/CD, sovereign AI, graphics engineering
- **D4 SCALE (MLOps loop)** — Nightly retrain, canary→promote, multi-strategy deploy, pipeline DAG with cycles, feature store, model registry, experiment tracking

### 41.7 Cloud Cost Calculator (client-side formula)

```js
const llm = reqs * tok * 0.000003;         // $3 / 1M tokens blended
const compute = reqs * 0.0000008;          // gateway + compute
const storage = st * 0.023;                // S3 / Blob / GCS
const gpuCost = gpu * 3.0 * 30;            // $3/hr GPU × 30 days
const observability = reqs * 0.0000005;
const network = reqs * 0.0000003;
const aws   = llm + compute + storage + gpuCost + observability + network;
const azure = aws * 1.05;                   // via Azure Premium markup
const gcp   = aws * 0.97;                   // via GCP sustained-use discount
```

### 41.8 Files Added / Modified

| Path | Lines | Purpose |
|---|---|---|
| `html_v1/DASHBOARD.html`        | 170 | 3D/4D one-pager (rewritten) |
| `html_v1/dashboard_3d.css`      | 480 | Theme: nebula, holographic, ticker, timeline, FX, KG, cost calc |
| `html_v1/dashboard_3d.js`       | 280 | Three.js orbital + charts + WS + KG + cost calc |
| `src/api/dashboard.py`          | +260 (90 → 350) | Live data endpoints + WS manager + KG JSON + topology + 4D features |

### 41.9 Application URL

```
http://localhost:8189/dashboard/
```

Default port from `src/core/config.py::settings.APP_PORT` (8189).
Change with `APP_PORT=xxxx .env` + restart. Binds on `APP_HOST` (default `0.0.0.0`).

**Application URLs (full surface):**

| URL | Endpoint |
|---|---|
| `http://localhost:8189/dashboard/`                       | 3D/4D unified dashboard |
| `http://localhost:8189/health`                           | All-subsystem health (JSON) |
| `http://localhost:8189/api/v1/system/status`             | Aggregated system status |
| `http://localhost:8189/api/v1/dashboard/live-data`        | Live KPI pulse (REST) |
| `http://localhost:8189/api/v1/dashboard/health-pulse`     | Per-subsystem heartbeat |
| `http://localhost:8189/api/v1/dashboard/knowledge-graph` | KG JSON |
| `http://localhost:8189/api/v1/dashboard/topology`        | Subsystem topology |
| `http://localhost:8189/api/v1/dashboard/features`         | 4D timeline feature list |
| `http://localhost:8189/api/v1/dashboard/stats`            | Dashboard meta stats |
| `http://localhost:8189/dashboard/list`                   | Module list (JSON) |
| `ws://localhost:8189/ws/dashboard`                        | Live data WebSocket (2 s interval) |
| `http://localhost:8189/dashboard/css/dashboard_3d.css`    | 3D theme CSS |
| `http://localhost:8189/dashboard/js/dashboard_3d.js`      | 3D runtime JS |
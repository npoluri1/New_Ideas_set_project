# 42. Testing, Security, Observability & Operational Docs (v2.0 followups)

## 42.1 Test Suite Additions

Four new test modules were added to ensure the v2.0 cloud + MLOps + dashboard surface
behaves correctly and stays regression-safe as the codebase evolves:

| File                       | Coverage                                              | Tests |
|----------------------------|--------------------------------------------------------|------:|
| `tests/test_cloud.py`      | AWS / Azure / GCP catalogue completeness · IAM least-privilege · ARM templates · least-privilege RBAC | 18 |
| `tests/test_mlops.py`      | `ExperimentTracker` lifecycle · `best_run` min/max · `PipelineOrchestrator` cycle detection · `DeploymentOrchestrator` canary/rollback · `FeatureStore` online/offline | 28 |
| `tests/test_dashboard.py`  | `/dashboard/` HTML · path-traversal blocks · knowledge-graph/topology · 4D feature timeline `cloud_services` count sync · live-data shape · WebSocket 1st+2nd frame | 19 |
| `tests/test_security.py`   | Security headers · per-IP rate limiting (429 + `Retry-After`) · request-id uniqueness · CORS preflight · blocked user-agents (sqlmap) | 8 |

Run them with:

```bash
pytest tests/ -v                              # all
pytest tests/test_cloud.py -v                 # only cloud
pytest tests/test_dashboard.py -k ws -v       # only WebSocket cases
```

Reference doc mappings — every test asserts behaviour tied to a code location:

| Behaviour                                | Test                                                                | Code anchor                                 |
|------------------------------------------|---------------------------------------------------------------------|---------------------------------------------|
| IAM least-privilege (no `service:*`)     | `tests/test_cloud.py::TestAWSDeploymentPlan::test_iam_policy_least_privilege` | `src/cloud/aws.py` AWSDeploymentPlan._iam_policy |
| Cycle detection in DAG                   | `tests/test_mlops.py::TestPipelineOrchestrator::test_cycle_detected` | `src/mlops/tracking.py::PipelineOrchestrator.create_pipeline` |
| Path-traversal in dashboard              | `tests/test_dashboard.py::TestDashboardHTML::test_path_traversal_blocked_for_html` | `src/api/dashboard.py::dashboard_html` |
| Path-traversal in CSS / JS route         | `tests/test_dashboard.py::TestDashboardAssets` (via the broader caller block in `src/api/dashboard.py`) | `src/api/dashboard.py::dashboard_css_any/_js_any` |
| Guards reconcile with live-data          | `tests/test_dashboard.py::TestFeatureTimeline::test_features_reflect_cloud_counts` | `src/api/dashboard.py::dashboard_features` |

## 42.2 Security Middleware (`src/api/security.py`)

Five composable ASGI middleware classes, framework-agnostic, no third-party
security library required:

1. **`SecurityHeadersMiddleware`** — adds HSTS (`max-age=31536000`), `X-Frame-Options`,
   `Strict-Transport-Security`, `Referrer-Policy`, `Content-Security-Policy`
   (allow-listing `cdn.jsdelivr.net` so the Three.js CDN script keeps working),
   `Permissions-Policy`, `Cross-Origin-Opener-Policy`. Tested in
   `tests/test_security.py::TestSecurityHeaders`.
2. **`SimpleRateLimiter`** — per-`(ip, route)` token-bucket sliding-window limiter.
   Adds `X-RateLimit-Limit` / `X-RateLimit-Remaining` headers and returns HTTP 429
   with `Retry-After`. RAM-only; for multi-worker deploys swap for Redis.
3. **`RequestIDMiddleware`** — echoes the inbound `x-request-id` header or
   synthesises a UUID-prefix. Guarantees every response carries a correlation id
   for log-tracing. Stored on `request.state.request_id` for route handlers.
4. **`CORSPreflightMiddleware`** — answers `OPTIONS` preflight in 204, only for
   whitelisted origins; otherwise blocks 403.
5. **`BlockedUserAgentMiddleware`** — 403s obvious pen-test tools
   (`sqlmap`, `nikto`, `masscan`, `nessus`, `metasploit`, `acunetix`).

A convenience installer `install_security(app, …)` orders the layers so that the
cheapest (UA filter) runs first, latently bound headers apply last, and preflights
short-circuit before reaching the inner app.

The full security baseline — OWASP Top-10 mapping, secret hygiene, auth boundaries,
network postures, threat model, hardening checklist, incident response, audit
cadence — lives in `docs/SECURITY.md`.

## 42.3 Observability — Grafana + Prometheus + Alerts

- `observability/grafana_dashboard.json` — 11-panel production dashboard:
  request rate, latency P50/P95/P99, 5xx ratio + guardrail rejection,
  LLM spend $/hour, active subsystems (heatmap), active agents, MCP tool
  invocations, RAG cache hit ratio, guardrail outcome pie, experiment runs,
  deployment status table.
- `observability/alerts.yml` — Prometheus rule group `ai-trading-slo`
  + `ai-trading-subsystems` + `ai-trading-mlops`. Includes alerts for
  p95 > 800 ms, 5xx > 5 %, LLM budget > $200/hr, guardrail spike,
  RAG cache miss ratio > 80 %, nightly retrain failures, production model
  staleness > 7 days, hallucination rate > 4 %.
- `dashboard.py::dashboard_health_pulse()` already provides the per-subsystem
  heartbeat datapoint; it is now wired up to Grafana panel 5.

## 42.4 Operational Docs

Three runbooks / cookbooks in `docs/`:

| File                            | Audience           | Lines | Purpose                                   |
|---------------------------------|--------------------|------:|-------------------------------------------|
| `docs/RUNBOOK.md`               | on-call engineers  | ~110  | Severity bands, fast triage steps, command cheat-sheet, contact matrix |
| `docs/DEPLOYMENT_PLAYBOOK.md`   | release engineers | ~120  | Local dev → Docker → K8s → AWS/Azure/GCP recipe, canary flow, LKG tag |
| `docs/SECURITY.md`              | SecOps             | ~140  | OWASP map, secret hygiene, auth boundaries, threat model, hardening gates, audit cadence |
| `docs/MLOPS_COOKBOOK.md`        | MLOps              | ~150  | Recipes for tracker / registry / feature-store / pipeline / deployment |

## 42.5 Dashboard UX Enhancements

Two new files loaded after `dashboard_3d.css` / `dashboard_3d.js`:

- `html_v1/dashboard_3d_enhance.css` (~140 lines)
  - Theme tokens (`[data-theme="light"]` overrides) — persistent `localStorage` toggle.
  - Universal `:focus-visible` ring, `.sr-only` helper for screen readers.
  - Command-palette styling with shortcut chips (`<kbd>` styled).
  - **Skip-link** positioned for keyboard users.
  - `prefers-reduced-motion` media query pauses all CSS animations.

- `html_v1/dashboard_3d_enhance.js` (~190 lines)
  - **Theme toggle (T)** — instant light / dark theme switch.
  - **Command palette (Ctrl+K / ⌘K)** — fuzzy-search across all 23 module iframes,
    API endpoints (`/api/v1/dashboard/live-data`, `/knowledge-graph`, etc.),
    theme toggle, and section jumpers.
  - **ARIA live region** — `aria-live="polite"` element that announces
    route changes, theme switches, and ws feed state changes for screen readers.
  - **Keyboard shortcuts** — `/` to focus search, `g g` to scroll top, `T` to
    toggle theme, `Esc` to close palette.
  - **WS health probe** — periodic 30 s ping that flips the `●` status pill
    between live / down.
  - **Keyboard-mode indicator** — small crosshair appears after first Tab key,
    auto-hides on mouse-click. Helps keyboard-only users navigate.

## 42.6 Files Added in this Pass

```text
tests/test_cloud.py                ~290 lines
tests/test_mlops.py                ~190 lines
tests/test_dashboard.py            ~210 lines
tests/test_security.py             ~110 lines

src/api/security.py                ~190 lines   (NEW module — 5 middleware classes)

observability/grafana_dashboard.json  ~210 lines  (11 Grafana panels)
observability/alerts.yml           ~110 lines   (3 alert groups × rules)

docs/RUNBOOK.md                    ~110 lines
docs/DEPLOYMENT_PLAYBOOK.md        ~125 lines
docs/SECURITY.md                   ~140 lines
docs/MLOPS_COOKBOOK.md             ~155 lines

html_v1/dashboard_3d_enhance.css   ~140 lines
html_v1/dashboard_3d_enhance.js    ~190 lines
```

Total: **~1,860 lines of new code + tests + docs.**

# 42. v2.0 Follow-ups — Testing, Security, Observability & Ops Docs

> Architecture mirror of the §42 section in `COMPLETE_SYSTEM_DOCUMENTATION.md`.
> High-level layout of the new modules and where each one plugs in.

## 42.1 Added Test Modules

```
tests/test_cloud.py            ──► src/cloud/{aws,azure,gcp}.py
tests/test_mlops.py            ──► src/mlops/tracking.py
tests/test_dashboard.py        ──► src/api/dashboard.py + html_v1/DASHBOARD.html
tests/test_security.py         ──► src/api/security.py
```

All four follow the same pattern as the existing `tests/test_system.py` —
**fixture-driven, FastAPI `TestClient` in-process**, no mocks where unnecessary.

## 42.2 Security Middleware Stack (in `src/api/security.py`)

```
  [ASGI request]
        │
        ▼
  ┌───────────────────────────┐  ◄──  BlockedUserAgentMiddleware
  │   UA filter               │      (sqlmap / nikto / masscan…)
  └────────────┬──────────────┘
                ▼
  ┌───────────────────────────┐  ◄──  SimpleRateLimiter
  │   per-IP+route token-     │      (429 + Retry-After)
  │   bucket sliding window   │
  └────────────┬──────────────┘
                ▼
  ┌───────────────────────────┐  ◄──  RequestIDMiddleware
  │   ensure x-request-id     │      (echo or synthesise)
  └────────────┬──────────────┘
                ▼
  ┌───────────────────────────┐  ◄──  SecurityHeadersMiddleware
  │   HSTS · X-Frame · CSP ·  │      (CSP allows cdn.jsdelivr.net)
  │   Referrer-Policy · COOP  │
  └────────────┬──────────────┘
                ▼
  ┌───────────────────────────┐  ◄──  CORSPreflightMiddleware
  │   OPTIONS short-circuit   │      (204 if origin whitelisted)
  └────────────┬──────────────┘
                ▼
       [FastAPI app / route]
```

The middleware ordering is enforced by `install_security()`. Adding / re-ordering
layers is a one-line change.

## 42.3 Observability Landscape

```
┌──────────────────────────────── Prometheus ─────────────────────────────────┐
│   scrape → /metrics             (ServiceMonitor / PodMonitor)                │
│                                                                            │
│      alert rules (observability/alerts.yml) ──► Alertmanager                 │
│       │  5xx > 5 %                ├──> warn   (#ai-trading-alerts)         │
│       │  p95 > 800 ms             ├──> page   (PagerDuty)                  │
│       │  guardrail spike          └──> log    (CloudWatch + Loki)          │
└─────────────────────────────────────────────────────────────────────────────┘

┌────────────────────────────── Grafana ──────────────────────────────────────┐
│   observability/grafana_dashboard.json                                       │
│   panels (11) — request rate · latency · errors · cost · subsystems ·       │
│                agents · MCP invocations · RAG hit-rate · guardrails ·       │
│                experiment runs · deployment status                          │
└──────────────────────────────────────────────────────────────────────────┘
```

## 42.4 Operational Docs Map

```
docs/
├── RUNBOOK.md              ◄── on-call engineers          (triage & run-time)
├── DEPLOYMENT_PLAYBOOK.md  ◄── release engineers          (build & ship)
├── SECURITY.md             ◄── SecOps & dev               (review & audit)
└── MLOPS_COOKBOOK.md       ◄── MLOps engineers            (recipes & recipes)
```

## 42.5 Dashboard UX Enhancement Map

```
html_v1/
├── DASHBOARD.html        (root) ───┐
├── dashboard_3d.css      (Three.js) │
├── dashboard_3d.js       (orbital)  ├──► unchanged
├── AI_TechStack_Styles.css           │
├── AI_TechStack_Scripts.js ──────────┘
├── dashboard_3d_enhance.css  ◄─── NEW (theme + a11y)
└── dashboard_3d_enhance.js   ◄─── NEW (Ctrl+K + ARIA + kbd nav)
```

## 42.6 Files Added — Single Grep-Friendly Index

| Path                                      | Lines | Purpose                                         |
|-------------------------------------------|-------:|-------------------------------------------------|
| `tests/test_cloud.py`                     | ~290  | AWS/Azure/GCP catalogue + IAM + cost logic      |
| `tests/test_mlops.py`                     | ~190  | Tracker + Registry + FeatureStore + DAG + Deploy|
| `tests/test_dashboard.py`                 | ~210  | Dashboard HTML / API / WS / 4D timeline          |
| `tests/test_security.py`                  | ~110  | Security middleware behaviour                   |
| `src/api/security.py`                     | ~190  | 5 ASGI middleware classes (`install_security`) |
| `observability/grafana_dashboard.json`    | ~210  | 11-panel production dashboard                   |
| `observability/alerts.yml`                | ~110  | 3 alert groups: SLO / subsystems / MLOps        |
| `docs/RUNBOOK.md`                         | ~110  | On-call triage matrix + cheat-sheet             |
| `docs/DEPLOYMENT_PLAYBOOK.md`             | ~125  | Local → Docker → K8s → AWS/Azure/GCP            |
| `docs/SECURITY.md`                        | ~140  | OWASP, secrets, auth, threats, audit            |
| `docs/MLOPS_COOKBOOK.md`                  | ~155  | Tracker / Registry / Feature / DAG / Deploy     |
| `html_v1/dashboard_3d_enhance.css`        | ~140  | Theme tokens + a11y + command-palette styles    |
| `html_v1/dashboard_3d_enhance.js`         | ~190  | Ctrl+K palette + ARIA + kbd shortcuts           |

**Application URL still:** **`http://localhost:8189/dashboard/`**

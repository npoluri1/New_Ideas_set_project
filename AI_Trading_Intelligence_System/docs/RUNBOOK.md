# Operational Runbook — AI Trading Intelligence System

> **One-glance severity tiers.** Triage by the colour band, follow the
> linked runbook section. All commands assume the project root and
> that `.env` is in place.

| Severity | Colour    | Response time | Escalation     | Example                       |
|----------|-----------|---------------|----------------|-------------------------------|
| S1 Critical | 🔴 red  | < 5 min      | Page on-call   | Hard 5xx, data corruption, secret leak |
| S2 Degraded | 🟠 orange | < 30 min    | Notify team    | Latency / partial outage      |
| S3 Minor    | 🟡 yellow | < 4 hours    | Open ticket    | Single-route regression       |
| S4 Info     | 🟢 green  | Best effort  | Log only       | Cosmetic, docs, OTC           |

---

## ⚡ On-Call Quick Reference

### 1. App went down / 5xx storm
1. Confirm via **GET** http://localhost:8189/health → `status: healthy` expected.
2. If 5xx:
   - Logs: `kubectl logs -n ai-trading -l app=trading-api --tail=200`
   - Recent deploys: `kubectl rollout history deployment/trading-api -n ai-trading`
   - Last-known-good tag known via `docs/DEPLOYMENT_PLAYBOOK.md`.
3. Rollback: `make rollback-canary` (uses DeploymentOrchestrator).
4. Notify: post in `#ai-trading-incidents`.

### 2. Latency SLO breach (>800 ms p95)
1. Inspect **Grafana panel 2** in `observability/grafana_dashboard.json`.
2. Drill by route — usually one of:
   - `/api/v1/chat` → LLM provider slow / Anthropic outage
   - `/api/v1/rag/query` → cold cache, or new KB deployed
   - `/api/v1/dashboard/live-data` → subsystem degraded
3. Mitigate: bump LLM effort=low, disable non-essential routes, scale up.

### 3. Guardrail spike
1. Cross-check **Prometheus rule GuardrailSpike** (alerts/alerts.yml).
2. Inspect blocked request sample: `GET /api/v1/observability/guardrail-events`
3. Action: increase detection strictness, add new pattern, alert SOC.

### 4. LLM cost overrun
1. Cost spike in Grafana **panel 4** (LLM spend $/hour).
2. Check guardrail bypass: are blocked requests going through?
3. Cap: `make set-budget BUDGET=200` (updates AWS Budget + Azure budget).

### 5. Subsystem down
1. `curl /health` → see which subsystem reports `down`.
2. Restart that pod: `kubectl rollout restart deployment/<name> -n ai-trading`.
3. If persistent: snapshot DB → redeploy via Helm.

### 6. Nightly retrain fail
1. Open GitHub Actions tab `ml.yml` run for today.
2. Cause is usually:
   - Drift in feature schema → reconcile with `FeatureStore.list_features()`.
   - Empty pull window → widen lookback in `src/mlops/tracking.py`.
3. Manual trigger: `make mlops-retrain MODEL=risk-pulse-v4`.

### 7. Hallucination rate > 4% sustained
1. Run `/api/v1/eval/run-suite` (golden set w/ ragas); capture report id.
2. Compare against last good baseline (`reports/baselines/last_good.json`).
3. Rollback model in registry: `POST /api/v1/mlops/registry/{model}/rollback`.

---

## 🛠 Useful Commands Cheat-Sheet

```bash
make help               # list every target
make run                # local dev server
make test               # pytest
make lint               # ruff + black
make docker-up          # full dev compose
make k8s-deploy         # rolling deploy
make k8s-rollback       # undo last rollout
make mlops-retrain      # manual retrain trigger
make mlops-promote      # canary 10% -> 100%
make terraform-plan     # tfplan for the chosen cloud
make terraform-apply    # apply last plan
make grafana-up         # start grafana + prometheus
make grafana-down       # tear down observability stack
```

---

## 📞 Escalation Matrix

| Severity | First touch           | Escalation                 |
|----------|-----------------------|----------------------------|
| S1       | On-call engineer      | Engineering manager → VP   |
| S2       | On-call engineer      | Team lead                  |
| S3       | Backlog owner         | Team stand-up              |
| S4       | Bot                   | Weekly review              |

Incident commander is the on-call engineer; if they don't ack within
5 min (S1) or 30 min (S2) the chain above kicks in.

---

## 📚 Further Reading

- Architecture → `SYSTEM_ARCHITECTURE.md`
- Full endpoint reference → `COMPLETE_SYSTEM_DOCUMENTATION.md`
- Deployment playbook → `docs/DEPLOYMENT_PLAYBOOK.md`
- Security baseline → `docs/SECURITY.md` *(if not present, ask SecOps)*
- MLOps cookbook → `docs/MLOPS_COOKBOOK.md` *(if not present, ask MLOps)*

# Deployment Playbook — AI Trading Intelligence System

End-to-end "how do I ship this" reference for AWS / Azure / GCP / on-prem.
Mirror of `RUNBOOK.md` but write-time, not run-time.

---

## 1. Local development

```bash
git clone <repo>
cd AI_Trading_Intelligence_System
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -r requirements-cloud.txt               # optional
pip install -r requirements-mlops.txt               # optional
cp .env.example .env && edit values
make run                                            # → http://localhost:8189/dashboard/
make test                                           # pytest -v
```

---

## 2. Docker compose

```bash
make docker-up      # brings up app + prometheus + grafana + nginx
make docker-down
make docker-logs    # tail logs
```

`docker-compose.prod.yml` uses **Dockerfile.prod** which is
multi-stage, distroless-style, non-root, with tini and a healthcheck.

---

## 3. Kubernetes

```bash
make k8s-deploy           # rolling deploy
make k8s-rollback         # undo
make k8s-port-forward     # access dashboard locally
make k8s-exec             # interactive shell in running pod
make k8s-top              # resource utilisation
```

`k8s/deployment.yaml` ships:
- 3 replicas + HPA (3 → 10 pods at 70% CPU)
- Liveness / readiness probes
- ServiceAccount, ConfigMap, Secret, Ingress, NetworkPolicy

---

## 4. Cloud recipes

### AWS

```bash
make terraform-aws-plan
make terraform-aws-apply
make aws-bootstrap        # run init scripts in EC2 user-data
make aws-cost-report      # current spend breakdown
```

Key services: Bedrock (Claude/GPT), Lambda+MCP, S3, EKS.

### Azure

```bash
make terraform-azure-plan
make terraform-azure-apply
make azure-acr-push IMAGE=aitrade-api:v2.0.0
make azure-aks-logs
```

Key services: AKS, Functions, Cosmos DB, OpenAI, Front Door.

### GCP

```bash
make terraform-gcp-plan
make terraform-gcp-apply
make gcp-cloudbuild-trigger
make gcp-cloudrun-deploy
```

Key services: GKE, Vertex AI, Cloud Run, BigQuery, Firestore, Pub/Sub.

---

## 5. CI / CD matrix

| Trigger                | Pipeline                                         |
|------------------------|--------------------------------------------------|
| Pull request           | `.github/workflows/ci.yml` ➜ lint, test, build   |
| Merge to master        | `.github/workflows/cd.yml` ➜ staging deploy      |
| Tag v*                 | `.github/workflows/cd.yml` ➜ production canary   |
| Weekday 02:00 UTC      | `.github/workflows/ml.yml` ➜ nightly retrain     |
| GitLab mirror          | `.gitlab-ci.yml` ➜ lint / test / build           |
| Jenkins                | `Jenkinsfile` ➜ multi-stage                     |

---

## 6. Canary rollout

```bash
# 1. Push image
docker push registry/aitrade-api:v2.0.1

# 2. Deploy to 10%
curl -X POST http://localhost:8189/api/v1/mlops/deploy \
     -d '{"name":"aitrade-api","model_uri":"…","strategy":"canary","traffic_pct":10}'

# 3. Watch for 30 min
make grafana-up    # open canary dashboard

# 4. Promote or rollback
curl -X POST http://localhost:8189/api/v1/mlops/deploy/{id}/promote    # to 100%
curl -X POST http://localhost:8189/api/v1/mlops/deploy/{id}/rollback   # revert
```

---

## 7. Last-Known-Good (LKG) tag pattern

The CI pipeline tags every successful production deploy as
`lkg-YYYYMMDDHHMM`. Rollback uses:

```bash
make k8s-rollback        # uses latest lkg- tag
make k8s-rollback-to TAG=lkg-202607281200
```

---

## 8. Smoke tests post-deploy

```bash
curl -fsS http://<host>/health                      | jq '.status'        # healthy
curl -fsS http://<host>/api/v1/dashboard/live-data  | jq '.modules'       # 23
curl -fsS http://<host>/api/v1/dashboard/features   | jq 'keys'           # now,next,future,scale
wscat -c ws://<host>/ws/dashboard                   # receive ≥ 1 frame
```

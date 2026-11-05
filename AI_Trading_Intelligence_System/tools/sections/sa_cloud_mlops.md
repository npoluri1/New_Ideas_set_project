## 8. Cloud Deployment Architecture — 47 Services across 3 Clouds

> **File anchors.** `src/cloud/aws.py:1-475` (19 AWS services + CFN templates), `src/cloud/azure.py:1-310` (20 Azure services + ARM templates), `src/cloud/gcp.py:1-235` (22 GCP services + gcloud instructions). IaC: `terraform/{aws,azure,gcp}/main.tf`. Containers: `docker/Dockerfile.prod` (multi-stage, non-root, healthcheck). K8s: `k8s/deployment.yaml` (Deployment + probes + anti-affinity) + `k8s/service.yaml` (Service + SA + ConfigMap + Secret + HPA + Ingress + NetworkPolicy).

### 8.1 Per-Cloud Component Mapping

This system already implements every layer of the AWS AgentCore-style reference architecture in a vendor-neutral way. Mapping:

| Cloud concept | This Repo |
|---|---|
| AWS Bedrock                       | `src/llm/provider.py::MultiProvider:192` |
| AWS Bedrock AgentCore Runtime     | `src/agents/base_agent.py::BaseAgent.execute:235` |
| AWS Bedrock AgentCore Gateway     | `src/core/gateway.py::AIGateway.process:214` + `src/mcp/server.py:23` |
| AWS Bedrock AgentCore Memory      | `src/core/memory/store.py::MemoryManager:235` |
| AWS Bedrock AgentCore Identity    | `src/core/config.py::Settings` (env vars) |
| AWS Bedrock AgentCore Observability| `src/observability/tracing.py:33` + `src/observability/metrics.py:15` |
| AWS Lambda                        | MCP tool handlers in `src/mcp/protocol.py` |
| AWS API Gateway / WAF             | FastAPI + `src/core/gateway.py::RateLimiter:104` + CORSMiddleware |
| AWS Cognito                       | `src/core/config.py::Settings` env-typed |
| AWS CloudWatch                    | `src/observability/metrics.py:15::MetricsCollector.summary()` |
| AWS S3                            | `src/core/config.py::Settings.DATA_DIR` |
| AWS OpenSearch (hybrid retrieval) | `src/rag/retriever.py::Retriever` (swap backend) |
| AWS SageMaker                     | `src/fine_tuning/trainer.py::FineTuningTrainer:13` |
| AWS EKS / ECS Fargate             | `k8s/deployment.yaml` + `docker/Dockerfile.prod` |

The Azure / GCP mapping is identical — every managed-service concept has a vendor-neutral counterpart in `src/cloud/{aws,azure,gcp}.py`.

### 8.2 Three-Cloud Deployment (Code)

```python
from src.cloud import aws, azure, gcp

aws_plan = aws.deploy_to_aws(aws.AWSDeploymentPlan(
    name="prod", region="us-east-1", services=["bedrock", "s3", "eks"]))
# → {"iam_policy_document": ..., "templates": {bedrock: ..., eks: ...},
#     "instructions": [...], "estimated_monthly_cost_usd": {"total_usd": 1725}}

az_plan = azure.deploy_to_azure(azure.AzureDeploymentPlan(
    name="prod", location="eastus", services=["azure_openai", "aks", "cosmos_db"]))
# → {"rbac_assignments": [...], "templates": {...}, "instructions": [...], ...}

gcp_plan = gcp.deploy_to_gcp(gcp.GCPDeploymentPlan(
    name="prod", project="ai-trading-prod", region="us-central1",
    services=["vertex_ai_model_garden", "cloud_run", "firestore"]))
# → {"iam_bindings": [...], "instructions": [...], ...}
```

### 8.3 Build → Container → Deploy Pipeline

```
   Source (git push)
        │
        ▼
   .github/workflows/ci.yml
        │
        ├─► ruff + mypy + pytest
        ├─► docker build (Dockerfile.prod, multi-stage)
        │
        ▼
   Push to 4 registries in parallel:
        │
        ├─► ghcr.io (GitHub Container Registry)
        ├─► AWS ECR     (aws-actions/amazon-ecr-login)
        ├─► GCP Artifact Registry (gcloud auth configure-docker)
        └─► Azure ACR   (az acr build)
        │
        ▼
   .github/workflows/cd.yml
        │
        ├─► AWS ECS Fargate       (aws-actions/amazon-ecs-deploy-task-definition)
        ├─► GCP Cloud Run          (gcloud run deploy --min-instances=3)
        ├─► Azure AKS              (kubectl set image + rollout)
        └─► Terraform apply all 3  (terraform init + apply -auto-approve)
```

### 8.4 Kubernetes Topology (from `k8s/deployment.yaml` + `k8s/service.yaml`)

```yaml
Namespace: ai-trading
├─ Deployment ai-trading-api (3 replicas, g5.xlarge-equivalent)
│  ├─ container api (ai-trading:2.0.0, port 8189)
│  ├─ startup + readiness + liveness probes (all /health)
│  ├─ resources: req 500m/1Gi, lim 2/4Gi
│  ├─ securityContext: runAsNonRoot: 1001, seccompProfile: RuntimeDefault
│  ├─ envFrom: ConfigMap ai-trading-config + Secret ai-trading-secrets
│  └─ podAntiAffinity: preferred, weight 100
├─ Service ai-trading-api (ClusterIP, port 80 → 8189)
├─ ServiceAccount ai-trading-sa (IRSA annotation)
├─ ConfigMap ai-trading-config (20+ env vars)
├─ Secret ai-trading-secrets (Anthropic / OpenAI / Groq / DB / Redis)
├─ HorizontalPodAutoscaler (min 3, max 20, CPU 70% / Mem 80%)
├─ Ingress ai-trading-ingress (TLS via cert-manager, rate-limit, security headers)
└─ NetworkPolicy ai-trading-netpol (egress to PG/Redis/443/DNS only)
```

---

## 9. MLOps Architecture — End-to-End

> **File anchors.** `src/mlops/tracking.py:1-350+`, `src/api/deploy.py:120-270` (`/api/v1/mlops/*`), `.github/workflows/ml.yml` (nightly retrain + canary + promote/rollback).

### 9.1 Component Map

| MLOps Component | Code Path | Managed Service Equivalent |
|---|---|---|
| ExperimentTracker       | `src/mlops/tracking.py::ExperimentTracker`        | MLflow / W&B / Vertex AI Experiments |
| ModelRegistry           | `src/mlops/tracking.py::ModelRegistry`            | MLflow Registry / Vertex Model Registry |
| FeatureStore            | `src/mlops/tracking.py::FeatureStore`             | Feast / Vertex Feature Store |
| PipelineOrchestrator    | `src/mlops/tracking.py::PipelineOrchestrator`     | KFP / Airflow / Vertex Pipelines |
| DeploymentOrchestrator  | `src/mlops/tracking.py::DeploymentOrchestrator`   | Argo Rollouts / Flagger |

### 9.2 End-to-End Pipeline DAG

```
┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐
│  extract    │─▶│  transform  │─▶│    train    │─▶│  evaluate   │─▶│   deploy    │
│  (S3/BQ)    │  │  (pandas)   │  │  (LoRA/QLoRA)│  │ (RAGAS+LLM- │  │ (canary→    │
└─────────────┘  └─────────────┘  └─────────────┘  │ as-Judge)   │  │  promote)   │
                                                  └─────────────┘  └─────────────┘
        │               │                │                │                │
        └───────────────┴────────────────┴────────────────┴────────────────┘
                                          │
                                          ▼
                            ┌──────────────────────────┐
                            │   ExperimentTracker      │  metrics + artifacts
                            │   ModelRegistry          │  versioned registration
                            │   FeatureStore           │  online + offline
                            └──────────────────────────┘
```

### 9.3 Auto-Resolved DAG Execution

```python
from src.mlops import PipelineOrchestrator, PipelineStep
pipelines = PipelineOrchestrator()
steps = [
    PipelineStep(name="extract",   kind="extract",   depends_on=[]),
    PipelineStep(name="transform", kind="transform", depends_on=["extract"]),
    PipelineStep(name="train",     kind="train",     depends_on=["transform"]),
    PipelineStep(name="evaluate",  kind="evaluate",  depends_on=["train"]),
    PipelineStep(name="deploy",    kind="deploy",    depends_on=["evaluate"]),
]
pid = pipelines.create_pipeline("nightly-retrain-pipeline", steps)
result = pipelines.run_pipeline(pid)
# → auto-resolves dependencies, marks each step completed/failed, returns timing
```

### 9.4 Deployment Strategies

| Strategy   | Use Case |
|---|---|
| `canary`     | 10% traffic to new version, monitor, promote to 100% |
| `blue_green` | Two parallel envs, switch traffic atomically |
| `shadow`     | New version receives traffic but responses are discarded |
| `rolling`    | Replace pods one-by-one (default K8s behavior) |

```python
from src.mlops import DeploymentOrchestrator
deploys = DeploymentOrchestrator()
dep = deploys.deploy("ai-trading", "s3://bucket/model.bin",
                      strategy="canary", traffic_pct=10)
deploys.promote(dep["id"], traffic_pct=100)
deploys.rollback(dep["id"])
```

### 9.5 End-to-End ML Workflow (`.github/workflows/ml.yml`)

Schedule: `0 2 * * *` (nightly at 02:00).

```
GPU runner
   ↓
1. Fine-tune (LoRA, rank=16, 3 epochs) → MLflow logs metrics + artefact
   ↓
2. Evaluate against safety + reasoning + RAGAS benchmarks
   ↓
3. If pass, register model version + transition to "Staging"
   ↓
4. Canary deploy 10% via POST /api/v1/mlops/deployment/deploy
   ↓
5. Sleep 600s soak
   ↓
6. Query Prometheus error_rate (rate(http_requests_total{status=~"5.."}[5m]))
   ↓
   ├── error_rate > 0.05  →  POST /api/v1/mlops/deployment/rollback  → fail
   └── error_rate ≤ 0.05  →  POST /api/v1/mlops/deployment/promote (100%)
```

---

## 10. Unified HTML Dashboard

> **File anchors.** `html_v1/DASHBOARD.html:1-470`, `src/api/dashboard.py:1-110`.

`html_v1/DASHBOARD.html` is a single page that aggregates all 23 html_v1 modules into one scrollable view:
- Sticky top bar with title + search filter
- Sticky left sidebar with TOC (jump to any module)
- Hero card with animated stats (23 modules, 260+ tables, 60+ technologies, 650+ rows, 40+ cloud services, 234 tech mapped)
- Per-module expandable card with iframe (loads the module inline), tech tags, description, and an "Open" button for fullscreen
- Footer card "End of Dashboard"

Served at **`GET /dashboard/`** from `src/api/dashboard.py::dashboard_index()`. JSON metadata at **`GET /dashboard/list`** and **`GET /dashboard/nav`**.

### 10.1 Module Aggregation Pipeline

```
html_v1/*.html  ─►  DASHBOARD.html  ─►  /dashboard/ endpoint  ─►  browser
   (23 modules)       (single page)        (FastAPI serve)
```

---

## 11. Files Added in v2.0

| Path | Lines | Purpose |
|---|---|---|
| `src/cloud/__init__.py`              | 22  | Aggregates aws / azure / gcp |
| `src/cloud/aws.py`                   | 475 | 19 AWS services + CFN templates |
| `src/cloud/azure.py`                 | 310 | 20 Azure services + ARM templates |
| `src/cloud/gcp.py`                   | 235 | 22 GCP services + gcloud |
| `src/mlops/__init__.py`              | 25  | Exports MLOps components |
| `src/mlops/tracking.py`              | 350+| 5 MLOps components |
| `src/api/deploy.py`                  | 270 | 19 MLOps + 4 deploy endpoints |
| `src/api/dashboard.py`               | 110 | HTML dashboard serving |
| `html_v1/DASHBOARD.html`             | 470 | Unified one-pager (23 modules) |
| `docker/Dockerfile.dev`              | 25  | Dev image (hot reload) |
| `docker/Dockerfile.prod`             | 45  | Prod image (2-stage, non-root, healthcheck) |
| `docker/docker-compose.dev.yml`      | 75  | Dev stack |
| `docker/docker-compose.prod.yml`     | 95  | Prod stack (+nginx) |
| `k8s/deployment.yaml`                | 100 | Deployment + probes + anti-affinity |
| `k8s/service.yaml`                   | 160 | Service + SA + CM + Secret + HPA + Ingress + NetPol |
| `terraform/aws/main.tf`              | 470 | VPC + ECS + ALB + S3 + DynamoDB + IAM + CW + SSM |
| `terraform/azure/main.tf`            | 310 | AKS + ACR + PG + Redis + KV + App Insights |
| `terraform/gcp/main.tf`              | 290 | GKE + Cloud SQL + Memorystore + BQ + Cloud Run |
| `.github/workflows/ci.yml`           | 130 | Lint + test + build + push to 4 registries |
| `.github/workflows/cd.yml`           | 120 | Deploy to AWS + GCP + Azure + TF apply |
| `.github/workflows/ml.yml`           | 90  | Nightly retrain + canary + promote/rollback |
| `.gitlab-ci.yml`                     | 80  | 5-stage GitLab pipeline |
| `Jenkinsfile`                        | 110 | Multi-stage Jenkins pipeline |
| `helm/Chart.yaml`                    | 45  | Helm 3 chart |
| `helm/values.yaml`                   | 160 | Configurable Helm values |
| `Makefile`                           | 140 | 35+ targets |

Each block on the diagram maps to **a concrete file:line** in this repo — see `COMPLETE_SYSTEM_DOCUMENTATION.md §36-§40` for the full line-anchored walkthrough.
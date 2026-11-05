## 36. Cloud Deployment — AWS · Azure · GCP (47 Services)

> **File anchors.** `src/cloud/aws.py` (475 lines), `src/cloud/azure.py` (310 lines), `src/cloud/gcp.py` (235 lines), `src/cloud/__init__.py`. IaC: `terraform/aws/main.tf`, `terraform/azure/main.tf`, `terraform/gcp/main.tf`. Containers: `docker/Dockerfile.prod` (multi-stage, distroless, non-root, healthcheck), `docker/Dockerfile.dev` (hot-reload), `docker/docker-compose.dev.yml`, `docker/docker-compose.prod.yml`. K8s: `k8s/deployment.yaml`, `k8s/service.yaml` (Service + ServiceAccount + ConfigMap + Secret + HPA + Ingress + NetworkPolicy).

### 36.1 Service Catalogue (47 total)

| # | Cloud | Service | Code Anchor | Purpose |
|---|---|---|---|---|
| 1  | AWS | Bedrock                       | `src/cloud/aws.py::AWS_SERVICES["bedrock"]`                       | Vendor-neutral LLM (Claude / Llama / Mistral / Titan) |
| 2  | AWS | Bedrock AgentCore Runtime     | `src/cloud/aws.py::AWS_SERVICES["bedrock_agentcore_runtime"]`     | Serverless agent execution |
| 3  | AWS | Bedrock AgentCore Gateway     | `src/cloud/aws.py::AWS_SERVICES["bedrock_agentcore_gateway"]`     | MCP-compatible tool routing |
| 4  | AWS | Bedrock AgentCore Memory      | `src/cloud/aws.py::AWS_SERVICES["bedrock_agentcore_memory"]`      | Short + long-term agent memory |
| 5  | AWS | Bedrock AgentCore Identity    | `src/cloud/aws.py::AWS_SERVICES["bedrock_agentcore_identity"]`    | Pluggable IAM / Cognito / Okta |
| 6  | AWS | Bedrock AgentCore Observability| `src/cloud/aws.py::AWS_SERVICES["bedrock_agentcore_observability"]`| Traces + metrics |
| 7  | AWS | Lambda                        | `src/cloud/aws.py::AWS_SERVICES["lambda"]`                        | MCP tool handlers, async jobs |
| 8  | AWS | API Gateway                   | `src/cloud/aws.py::AWS_SERVICES["api_gateway"]`                   | REST/HTTP front-door |
| 9  | AWS | WAF                           | `src/cloud/aws.py::AWS_SERVICES["waf"]`                           | Edge protection, IP rules |
| 10 | AWS | Cognito                       | `src/cloud/aws.py::AWS_SERVICES["cognito"]`                       | User / identity pools |
| 11 | AWS | CloudWatch                    | `src/cloud/aws.py::AWS_SERVICES["cloudwatch"]`                    | Metrics / logs / dashboards |
| 12 | AWS | S3                            | `src/cloud/aws.py::AWS_SERVICES["s3"]`                            | Knowledge repo, model artefacts |
| 13 | AWS | OpenSearch                    | `src/cloud/aws.py::AWS_SERVICES["opensearch"]`                    | Hybrid vector + BM25 retrieval |
| 14 | AWS | SageMaker                     | `src/cloud/aws.py::AWS_SERVICES["sagemaker"]`                     | Training / fine-tuning / endpoints |
| 15 | AWS | EKS                           | `src/cloud/aws.py::AWS_SERVICES["eks"]`                           | Managed Kubernetes |
| 16 | AWS | ECS Fargate                   | `src/cloud/aws.py::AWS_SERVICES["ecs_fargate"]`                   | Serverless containers |
| 17 | AWS | Step Functions                | `src/cloud/aws.py::AWS_SERVICES["step_functions"]`                | Visual workflow orchestration |
| 18 | AWS | EventBridge                   | `src/cloud/aws.py::AWS_SERVICES["eventbridge"]`                   | Event-driven agent triggers |
| 19 | AWS | SQS / SNS                     | `src/cloud/aws.py::AWS_SERVICES["sqs_sns"]`                       | Async queues + pub/sub |
| 20 | Azure | Azure OpenAI Service        | `src/cloud/azure.py::AZURE_SERVICES["azure_openai"]`              | OpenAI / Anthropic / Mistral hosted |
| 21 | Azure | AI Foundry Agent Service    | `src/cloud/azure.py::AZURE_SERVICES["ai_foundry_agent_service"]`  | Managed multi-agent runtime |
| 22 | Azure | AI Foundry Evaluations      | `src/cloud/azure.py::AZURE_SERVICES["ai_foundry_evaluations"]`    | Built-in AI quality + safety eval |
| 23 | Azure | Azure ML Workspace          | `src/cloud/azure.py::AZURE_SERVICES["azure_ml_workspace"]`        | Training, fine-tuning, registries |
| 24 | Azure | AKS                         | `src/cloud/azure.py::AZURE_SERVICES["aks"]`                        | Managed Kubernetes |
| 25 | Azure | Container Apps              | `src/cloud/azure.py::AZURE_SERVICES["container_apps"]`             | Serverless containers (KEDA + DAPR) |
| 26 | Azure | Azure Functions             | `src/cloud/azure.py::AZURE_SERVICES["azure_functions"]`            | Event-driven MCP tools |
| 27 | Azure | API Management              | `src/cloud/azure.py::AZURE_SERVICES["api_management"]`             | API gateway, OAuth, policies |
| 28 | Azure | Front Door + WAF            | `src/cloud/azure.py::AZURE_SERVICES["front_door_waf"]`             | Global edge + WAF rules |
| 29 | Azure | Cosmos DB                   | `src/cloud/azure.py::AZURE_SERVICES["cosmos_db"]`                  | Globally-distributed NoSQL (memory) |
| 30 | Azure | Azure SQL                   | `src/cloud/azure.py::AZURE_SERVICES["azure_sql"]`                  | Relational metadata + audit |
| 31 | Azure | Redis Cache                 | `src/cloud/azure.py::AZURE_SERVICES["redis_cache"]`                | Sessions + rate-limit + cache |
| 32 | Azure | Blob Storage                | `src/cloud/azure.py::AZURE_SERVICES["blob_storage"]`               | Knowledge repo, model artefacts |
| 33 | Azure | AI Search                   | `src/cloud/azure.py::AZURE_SERVICES["ai_search"]`                  | Hybrid vector + BM25 retrieval |
| 34 | Azure | Monitor / App Insights      | `src/cloud/azure.py::AZURE_SERVICES["monitor_application_insights"]`| Distributed tracing + APM |
| 35 | Azure | Log Analytics               | `src/cloud/azure.py::AZURE_SERVICES["log_analytics"]`              | Log queries, dashboards, alerts |
| 36 | Azure | Entra ID                    | `src/cloud/azure.py::AZURE_SERVICES["entra_id"]`                   | Workload identity, OAuth, RBAC |
| 37 | Azure | Key Vault                   | `src/cloud/azure.py::AZURE_SERVICES["key_vault"]`                  | Secrets + keys + certs |
| 38 | Azure | Event Grid                  | `src/cloud/azure.py::AZURE_SERVICES["event_grid"]`                 | Event-driven agent triggers |
| 39 | Azure | Service Bus                 | `src/cloud/azure.py::AZURE_SERVICES["service_bus"]`                | Queues + topics async fan-out |
| 40 | GCP   | Vertex AI Model Garden      | `src/cloud/gcp.py::GCP_SERVICES["vertex_ai_model_garden"]`         | Hosted Claude / Gemini / Llama |
| 41 | GCP   | Vertex AI Agents            | `src/cloud/gcp.py::GCP_SERVICES["vertex_ai_agents"]`               | Managed agent runtime + tool routing |
| 42 | GCP   | Vertex AI Pipelines         | `src/cloud/gcp.py::GCP_SERVICES["vertex_ai_pipelines"]`            | ML pipelines (KFP) |
| 43 | GCP   | Vertex AI Model Registry    | `src/cloud/gcp.py::GCP_SERVICES["vertex_ai_model_registry"]`       | Versioned model artefacts |
| 44 | GCP   | Vertex AI Feature Store     | `src/cloud/gcp.py::GCP_SERVICES["vertex_ai_feature_store"]`        | Online + offline feature serving |
| 45 | GCP   | Gemini API                  | `src/cloud/gcp.py::GCP_SERVICES["gemini_api"]`                     | Direct Gemini 2.5 Pro / Flash |
| 46 | GCP   | Cloud Run                   | `src/cloud/gcp.py::GCP_SERVICES["cloud_run"]`                      | Serverless containers |
| 47 | GCP   | GKE                         | `src/cloud/gcp.py::GCP_SERVICES["gke"]`                            | Managed Kubernetes |

Plus the remaining GCP services in `src/cloud/gcp.py::GCP_SERVICES`: cloud_functions, api_gateway, cloud_armor, cloud_sql, firestore, memorystore_redis, cloud_storage, cloud_monitoring, cloud_logging, cloud_trace, iam, secret_manager, workflows, pubsub, eventarc — totalling **22 GCP services**.

### 36.2 Three-Cloud Deployment Plan Helper

```python
from src.cloud import aws, azure, gcp

# AWS
plan = aws.AWSDeploymentPlan(name="prod", region="us-east-1",
                              services=["bedrock", "s3", "eks"])
render = aws.deploy_to_aws(plan)
# → render["iam_policy_document"] (least-privilege IAM)
# → render["templates"]["bedrock"] / ["lambda"] / ["s3"] / ["eks"] (CFN JSON)
# → render["instructions"] (aws cli commands)
# → render["estimated_monthly_cost_usd"]["total_usd"]

# Azure
plan = azure.AzureDeploymentPlan(name="prod", location="eastus",
                                  services=["azure_openai", "aks", "cosmos_db"])
render = azure.deploy_to_azure(plan)
# → render["rbac_assignments"] (Cognitive Services User, Storage Blob Data Contributor, AcrPull)
# → render["templates"]["azure_openai"] / ["aks"] / ["cosmos"] (ARM JSON)
# → render["instructions"] (az cli commands)

# GCP
plan = gcp.GCPDeploymentPlan(name="prod", project="ai-trading-prod",
                              region="us-central1",
                              services=["vertex_ai_model_garden", "cloud_run"])
render = gcp.deploy_to_gcp(plan)
# → render["iam_bindings"] (aiplatform.user, storage.objectAdmin, cloudsql.client)
# → render["instructions"] (gcloud commands)
```

### 36.3 Docker (4 configs)

| File | Purpose |
|---|---|
| `docker/Dockerfile`        | Original, single-stage, FastAPI boot |
| `docker/Dockerfile.dev`    | Dev: hot reload, dev tools (jupyter, mypy, ruff) |
| `docker/Dockerfile.prod`   | Prod: 2-stage multi-arch, distroless-like python:3.11-slim, non-root user (uid 1001), tini init, healthcheck, 4 workers |
| `docker/docker-compose.dev.yml`  | Dev stack: api + frontend + redis + postgres + prometheus + grafana |
| `docker/docker-compose.prod.yml` | Prod stack: api (2 replicas with resource limits + healthcheck) + frontend + redis + postgres + nginx reverse proxy + prometheus + grafana |

### 36.4 Kubernetes (full manifests)

`k8s/deployment.yaml` (Deployment: 3 replicas, RollingUpdate, probes, security context, pod anti-affinity, Prometheus scrape annotations) and `k8s/service.yaml` (Service + ServiceAccount + ConfigMap + Secret + HPA min=3 max=20 + Ingress with TLS + NetworkPolicy). Apply with `kubectl apply -f k8s/` or via the Helm chart `helm/`.

### 36.5 Helm

`helm/Chart.yaml` + `helm/values.yaml`. Subcharts: postgresql, redis, ingress-nginx. ServiceMonitor for Prometheus integration.

### 36.6 Endpoints exposed in FastAPI

| Method | Path | Description |
|---|---|---|
| GET  | `/api/v1/deploy/catalog`                                | All 47+ cloud services across 3 clouds |
| POST | `/api/v1/deploy/aws`                                    | Render AWS deployment plan + CFN templates |
| POST | `/api/v1/deploy/azure`                                  | Render Azure deployment plan + ARM templates |
| POST | `/api/v1/deploy/gcp`                                    | Render GCP deployment plan + instructions |
| GET  | `/api/v1/deploy/stats`                                  | Cloud service counts + regions |
| GET  | `/dashboard/`                                           | Unified HTML one-pager (23 modules) |
| GET  | `/dashboard/list`                                       | JSON list of all HTML modules |
| GET  | `/dashboard/html/{name:path}`                           | Serve any html_v1/*.html |
| GET  | `/dashboard/nav`                                        | Flat list for `.md` navigation |

---

## 37. MLOps — End-to-End (CI/CD · Tracking · Registry · Pipelines · Deploy)

> **File anchors.** `src/mlops/tracking.py` (350+ lines, 5 components), `src/mlops/__init__.py`. API: `src/api/deploy.py` (mounted at `/api/v1/mlops/*`). Workflow: `.github/workflows/ml.yml` (nightly retrain + canary + promote).

### 37.1 The 5 Components

| Component | Code Path | Maps To (managed service) |
|---|---|---|
| **ExperimentTracker**        | `src/mlops/tracking.py::ExperimentTracker`       | MLflow / Weights & Biases / Vertex AI Experiments |
| **ModelRegistry**            | `src/mlops/tracking.py::ModelRegistry`           | MLflow Registry / Vertex Model Registry / SageMaker Registry |
| **FeatureStore**             | `src/mlops/tracking.py::FeatureStore`            | Feast / Vertex Feature Store / Tecton |
| **PipelineOrchestrator**     | `src/mlops/tracking.py::PipelineOrchestrator`    | Kubeflow Pipelines / Airflow / Vertex Pipelines / SageMaker Pipelines |
| **DeploymentOrchestrator**   | `src/mlops/tracking.py::DeploymentOrchestrator`  | Argo Rollouts / Flagger / Spinnaker (canary / blue-green / shadow / rolling) |

### 37.2 End-to-End MLOps Pipeline

```
   ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
   │ Data Extract │───▶│ Transform    │───▶│ Train (LoRA) │
   └──────────────┘    └──────────────┘    └──────────────┘
                                                   │
   ┌──────────────┐    ┌──────────────┐    ┌──────▼───────┐
   │ Promote 100% │◀───│ Canary 10%   │◀───│ Evaluate     │
   └──────────────┘    └──────────────┘    └──────────────┘
```

### 37.3 Code Snippet — Full Pipeline Run

```python
from src.mlops import (
    ExperimentTracker, ModelRegistry, FeatureStore,
    PipelineOrchestrator, DeploymentOrchestrator,
    PipelineStep,
)

tracker = ExperimentTracker()
registry = ModelRegistry()
features = FeatureStore()
pipelines = PipelineOrchestrator()
deploys = DeploymentOrchestrator()

# 1. Start experiment
run_id = tracker.start_run("nightly-retrain", params={"lr": 0.001, "epochs": 3})
tracker.log_metrics(run_id, {"loss": 0.12, "f1": 0.93})
tracker.log_artifact(run_id, "s3://bucket/nightly/model.bin")
tracker.end_run(run_id, status="finished")

# 2. Register model
version = registry.register("ai-trading", run_id, {"loss": 0.12, "f1": 0.93},
                              description="nightly lora", framework="pytorch")

# 3. Promote to staging
registry.transition_stage("ai-trading", version, "Staging")

# 4. Define + run pipeline
steps = [
    PipelineStep(name="extract", kind="extract", depends_on=[]),
    PipelineStep(name="transform", kind="transform", depends_on=["extract"]),
    PipelineStep(name="train", kind="train", depends_on=["transform"]),
    PipelineStep(name="evaluate", kind="evaluate", depends_on=["train"]),
    PipelineStep(name="deploy", kind="deploy", depends_on=["evaluate"]),
]
pid = pipelines.create_pipeline("nightly-retrain-pipeline", steps)
result = pipelines.run_pipeline(pid)   # auto-resolves dependencies

# 5. Canary deploy → promote if metrics OK
dep = deploys.deploy("ai-trading", "s3://bucket/nightly/model.bin",
                      strategy="canary", traffic_pct=10)
# ... wait, monitor, then:
deploys.promote(dep["id"], traffic_pct=100)
```

### 37.4 MLOps Endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/api/v1/mlops/experiment/start`           | Start a run |
| POST | `/api/v1/mlops/experiment/log-metrics`     | Log metrics mid-run |
| POST | `/api/v1/mlops/experiment/end`             | End run with status |
| GET  | `/api/v1/mlops/experiment/runs?experiment=`| List runs |
| GET  | `/api/v1/mlops/experiment/best`            | Best run by metric |
| POST | `/api/v1/mlops/registry/register`          | Register a model version |
| POST | `/api/v1/mlops/registry/transition`        | Transition stage (None → Staging → Production) |
| GET  | `/api/v1/mlops/registry/models`            | List registered models |
| GET  | `/api/v1/mlops/registry/get?name=…&version=`| Get a model version |
| POST | `/api/v1/mlops/features/apply`             | Apply a feature definition |
| POST | `/api/v1/mlops/features/write-online`      | Write online features |
| GET  | `/api/v1/mlops/features/read-online`       | Read online features |
| POST | `/api/v1/mlops/pipelines/create`           | Create a multi-step pipeline (DAG) |
| POST | `/api/v1/mlops/pipelines/run`              | Run the DAG (auto-resolves deps) |
| GET  | `/api/v1/mlops/pipelines/get`              | Get pipeline state |
| POST | `/api/v1/mlops/deployment/deploy`          | Deploy (canary / blue_green / shadow / rolling) |
| POST | `/api/v1/mlops/deployment/promote`         | Promote to 100% traffic |
| POST | `/api/v1/mlops/deployment/rollback`        | Rollback to previous stable |
| GET  | `/api/v1/mlops/stats`                      | Aggregated MLOps stats |

### 37.5 CI/CD Pipeline (`.github/workflows/ml.yml`)

Nightly cron `0 2 * * *` → train on GPU runner → evaluate → register model → canary 10% via MLOps API → wait 10 min soak → query Prometheus error rate → if > 5%, rollback automatically → else promote to 100%.

Plus standard CI (`.github/workflows/ci.yml`: lint + test + build + push to GHCR / ECR / GCR / ACR) and CD (`.github/workflows/cd.yml`: deploy to AWS ECS, GCP Cloud Run, Azure AKS + Terraform apply).

Also covered: `.gitlab-ci.yml` (5-stage GitLab pipeline), `Jenkinsfile` (multi-stage Jenkins pipeline with parallel lint + test), `Makefile` (every operation in one file — `make help` to list targets).

---

## 38. Unified HTML Dashboard

> **File anchors.** `html_v1/DASHBOARD.html` (470 lines, single page aggregating all 23 modules via iframes + TOC sidebar + search). Served at `/dashboard/` from `src/api/dashboard.py`.

A single page that loads every `html_v1/*.html` as an iframe, with a sticky sidebar TOC (search + jump), an animated stat row, and an "Open" button on every module to view it standalone. Search filter (`<input id="search">`) filters modules by content in real time.

### 38.1 Modules Included (23)

01 Backend Python · 02 Frontend TypeScript · 03 AI/LLM Agent · 04 Memory · 05 VectorDB RAG · 06 MCP Tools · 07 LangGraph · 08 Guardrails · 09 AI Gateway · 10 Evaluation · 11 Fine-Tuning · 12 Infrastructure · 13 Spring AI · 14 Multi-Agent · 15 Prompting · 16 Design Patterns · 17 MLOps · 18 Governance · 19 Sovereign AI · 20 Graphics Engineering · 21 LangChain · 22 LlamaIndex · ⭐ AI Observability.

### 38.2 Served From FastAPI

- `GET /dashboard/` → the unified one-pager HTML
- `GET /dashboard/list` → JSON list of all modules
- `GET /dashboard/html/{name}` → serve any individual module
- `GET /dashboard/nav` → flat list (used by `.md` nav sections)

### 38.3 HTML Navigation Links in the .md files

Add this to any `.md` file to embed a navigation block linking every module:

```markdown
## HTML Modules Quick Links
- [00 MASTER INDEX](../html_v1/00_MASTER_INDEX.html)
- [01 Backend Python](../html_v1/01_Backend_Python.html)
- [02 Frontend TypeScript](../html_v1/02_Frontend_TypeScript.html)
- [03 AI/LLM Agent Layer](../html_v1/03_AI_LLM_Agent_Layer.html)
- [04 Memory](../html_v1/04_Memory_Stateful_Store.html)
- [05 VectorDB / RAG](../html_v1/05_VectorDB_RAG_Embeddings.html)
- [06 MCP Tool Layer](../html_v1/06_MCP_Tool_Layer.html)
- [07 LangGraph](../html_v1/07_LangGraph_Workflow_Graphs.html)
- [08 Guardrails](../html_v1/08_Guardrails_Safety.html)
- [09 AI Gateway](../html_v1/09_AI_Gateway.html)
- [10 Evaluation](../html_v1/10_Evaluation_Benchmarking.html)
- [11 Fine-Tuning LoRA/QLoRA](../html_v1/11_FineTuning_LoRA_QLoRA.html)
- [12 Infrastructure / IaC / Docker](../html_v1/12_Infrastructure_IaC_Docker.html)
- [13 Spring AI](../html_v1/13_Spring_AI_Compatibility.html)
- [14 Agents / Multi-Agent / REAct](../html_v1/14_Agents_MultiAgents_React_Loops_Awareness.html)
- [15 Prompting (All Types)](../html_v1/15_Prompting_All_Types.html)
- [16 AI Design Patterns](../html_v1/16_AI_Design_Patterns.html)
- [17 MLOps](../html_v1/17_MLOps.html)
- [18 Governance](../html_v1/18_Governance.html)
- [19 Sovereign AI](../html_v1/19_Sovereign_AI.html)
- [20 Graphics Engineering](../html_v1/20_Graphics_Engineering.html)
- [21 LangChain](../html_v1/21_LangChain.html)
- [22 LlamaIndex](../html_v1/22_LlamaIndex.html)
- [⭐ AI Observability](../html_v1/AI_Observability_Monitoring_Platform.html)
- [🚀 UNIFIED ONE-PAGER DASHBOARD](../html_v1/DASHBOARD.html) ← all 23 in one page
```

Or in the running app: **`http://localhost:8189/dashboard/`** serves the same single page.

---

## 39. Build & Deploy Automation

> **File anchors.** `Makefile` (35+ targets), `docker/Dockerfile.prod`, `k8s/deployment.yaml`, `helm/`, `terraform/{aws,azure,gcp}/main.tf`, `.github/workflows/{ci,cd,ml}.yml`, `.gitlab-ci.yml`, `Jenkinsfile`.

### 39.1 One-Command Operations

```bash
make dev              # uvicorn --reload
make test             # pytest + coverage
make lint             # ruff check
make typecheck        # mypy
make docker-build     # production image
make compose-up       # dev stack (api+frontend+redis+postgres+prom+grafana)
make compose-prod-up  # prod stack (+nginx)
make k8s-apply        # kubectl apply -f k8s/
make terraform-plan   # plan all 3 clouds
make terraform-apply  # apply all 3 clouds
make deploy-aws       # render AWS plan via src.cloud.aws
make deploy-azure     # render Azure plan via src.cloud.azure
make deploy-gcp       # render GCP plan via src.cloud.gcp
make mlops-train      # POST /api/v1/mlops/experiment/start
make mlops-eval       # POST /api/v1/evaluations/run
make dashboard        # echo URL for /dashboard/
```

### 39.2 Multi-Cloud Pipeline

The CI workflow (`.github/workflows/ci.yml`) builds the Docker image once and pushes to all 4 registries (GHCR, AWS ECR, GCP Artifact Registry, Azure ACR) in parallel. The CD workflow (`.github/workflows/cd.yml`) deploys to all 3 clouds + runs Terraform in parallel.

The MLOps workflow (`.github/workflows/ml.yml`) runs **nightly at 02:00** to: train on GPU runner → evaluate → register → canary 10% → soak 10 min → promote or rollback based on Prometheus error rate.

---

## 40. Files Added in v2.0 (Index)

```
src/cloud/__init__.py
src/cloud/aws.py            (475 lines — 19 AWS services + CFN templates)
src/cloud/azure.py          (310 lines — 20 Azure services + ARM templates)
src/cloud/gcp.py            (235 lines — 22 GCP services + deployment instructions)
src/mlops/__init__.py
src/mlops/tracking.py       (350+ lines — 5 MLOps components)
src/api/deploy.py           (270 lines — 19 MLOps + 4 deploy endpoints)
src/api/dashboard.py        (110 lines — unified HTML dashboard serving)
html_v1/DASHBOARD.html      (470 lines — unified one-pager with all 23 modules)
docker/Dockerfile.dev       (dev: hot reload, jupyter, mypy, ruff)
docker/Dockerfile.prod      (prod: 2-stage, distroless-like, non-root, tini, healthcheck)
docker/docker-compose.dev.yml
docker/docker-compose.prod.yml
k8s/deployment.yaml
k8s/service.yaml            (Service + SA + ConfigMap + Secret + HPA + Ingress + NetworkPolicy)
terraform/aws/main.tf       (470 lines — VPC, ECS, ALB, S3, DynamoDB, IAM, CW, SSM)
terraform/azure/main.tf     (310 lines — AKS, ACR, PostgreSQL, Redis, KV, App Insights)
terraform/gcp/main.tf       (290 lines — GKE, Cloud SQL, Memorystore, CS, BQ, Cloud Run)
.github/workflows/ci.yml    (lint, test, build, push to 4 registries)
.github/workflows/cd.yml    (deploy to AWS ECS + GCP Cloud Run + Azure AKS + TF apply)
.github/workflows/ml.yml    (nightly retrain + canary + promote/rollback)
.gitlab-ci.yml              (5 stages: lint → test → build → staging → prod)
Jenkinsfile                 (multi-stage pipeline with parallel lint + test)
helm/Chart.yaml             (Helm 3 chart with subcharts)
helm/values.yaml            (configurable replicas, image, resources, secrets, ingress)
Makefile                    (35+ targets — every operation in one file)
```

**Total tech count update:** 196 prior → **234+** (47 cloud services + 5 MLOps components + 4 container configs + 7 K8s primitives + 60+ Terraform resources + 3 CI/CD systems + Helm chart + Makefile + Unified dashboard).
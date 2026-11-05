"""GCP deployment orchestration module.

Covers 13+ GCP services for full-stack AI deployment:
- Vertex AI (Model Garden, Agents, Pipelines, Model Registry, Feature Store)
- Gemini API + Anthropic on Vertex
- Cloud Run + GKE + Cloud Functions
- API Gateway + Cloud Armor (WAF)
- Cloud SQL + Firestore + Memorystore (Redis) + Cloud Storage
- Cloud Monitoring + Cloud Logging + Cloud Trace
- IAM + Secret Manager + Workflows + Pub/Sub + Eventarc
"""
# AUTO-DOCUMENTATION: logical comments: src/cloud/gcp.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List


GCP_SERVICES: Dict[str, Dict[str, Any]] = {
    "vertex_ai_model_garden": {
        "purpose": "Hosted Claude / Gemini / Llama / Mistral inference",
        "code_path": "src/llm/provider.py::MultiProvider:192",
        "iam_action": "aiplatform.endpoints.predict",
        "pricing": "Per-1K tokens (model-specific)",
        "regions": ["us-central1", "europe-west4", "asia-southeast1"],
    },
    "vertex_ai_agents": {
        "purpose": "Managed agent runtime + tool routing",
        "code_path": "src/agents/orchestrator.py::AgentOrchestrator",
        "iam_action": "aiplatform.agents.*",
        "pricing": "Per-agent-hour",
        "regions": ["us-central1"],
    },
    "vertex_ai_pipelines": {
        "purpose": "ML pipelines (KFP) — train / eval / deploy",
        "code_path": "src/fine_tuning/trainer.py::FineTuningTrainer:13",
        "iam_action": "aiplatform.pipelines.*",
        "pricing": "Per-pipeline-run",
        "regions": ["us-central1"],
    },
    "vertex_ai_model_registry": {
        "purpose": "Versioned model artefacts + lineage",
        "code_path": "src/fine_tuning/trainer.py",
        "iam_action": "aiplatform.models.*",
        "pricing": "Free (storage billed separately)",
        "regions": ["us-central1"],
    },
    "vertex_ai_feature_store": {
        "purpose": "Online + offline feature serving",
        "code_path": "src/mlops/feature_store.py",
        "iam_action": "aiplatform.featurestores.*",
        "pricing": "Per-node-hour + storage",
        "regions": ["us-central1"],
    },
    "gemini_api": {
        "purpose": "Direct Gemini 2.5 Pro / Flash inference",
        "code_path": "src/llm/provider.py::AnthropicProvider:41 (alt)",
        "iam_action": "generativelanguage.models.generateContent",
        "pricing": "Per-1K tokens",
        "regions": ["global"],
    },
    "cloud_run": {
        "purpose": "Serverless containers, scale-to-zero",
        "code_path": "docker/Dockerfile.prod",
        "iam_action": "run.services.invoke",
        "pricing": "Per-vCPU-second",
        "regions": ["All"],
    },
    "gke": {
        "purpose": "Managed Kubernetes for agent workloads",
        "code_path": "k8s/deployment.yaml",
        "iam_action": "container.clusters.get",
        "pricing": "Per-cluster-hour",
        "regions": ["All"],
    },
    "cloud_functions": {
        "purpose": "Event-driven MCP tool execution",
        "code_path": "src/mcp/server.py:23",
        "iam_action": "cloudfunctions.functions.invoke",
        "pricing": "Per-invocation + duration",
        "regions": ["All"],
    },
    "api_gateway": {
        "purpose": "Managed API gateway with quota / auth",
        "code_path": "main.py:115 + src/core/gateway.py::RateLimiter:104",
        "iam_action": "apigateway.*",
        "pricing": "Per-million calls",
        "regions": ["All"],
    },
    "cloud_armor": {
        "purpose": "Edge WAF + DDoS + rate limiting",
        "code_path": "FastAPI CORSMiddleware",
        "iam_action": "compute.securityPolicies.*",
        "pricing": "Per-rule + per-request",
        "regions": ["All"],
    },
    "cloud_sql": {
        "purpose": "Postgres / MySQL for metadata + audit",
        "code_path": "_storage (orders / positions / alerts)",
        "iam_action": "cloudsql.*",
        "pricing": "Per-tier",
        "regions": ["All"],
    },
    "firestore": {
        "purpose": "Real-time document DB (memory + sessions)",
        "code_path": "src/core/memory/store.py::MemoryManager:235",
        "iam_action": "datastore.*",
        "pricing": "Per-read/write",
        "regions": ["All"],
    },
    "memorystore_redis": {
        "purpose": "Sub-ms cache + rate-limit + sessions",
        "code_path": "src/core/gateway.py::ResponseCache:135",
        "iam_action": "redis.*",
        "pricing": "Per-GB + tier",
        "regions": ["All"],
    },
    "cloud_storage": {
        "purpose": "Knowledge repo, model artefacts",
        "code_path": "src/core/config.py::Settings.DATA_DIR",
        "iam_action": "storage.objects.*",
        "pricing": "Per-GB stored + per-GB egress",
        "regions": ["All"],
    },
    "cloud_monitoring": {
        "purpose": "Metrics, dashboards, SLOs",
        "code_path": "src/observability/metrics.py:15",
        "iam_action": "monitoring.*",
        "pricing": "Per-metric + per-GB logs",
        "regions": ["All"],
    },
    "cloud_logging": {
        "purpose": "Structured logs + log-based metrics",
        "code_path": "src/observability/logging_config.py::setup_logging:25",
        "iam_action": "logging.*",
        "pricing": "Per-GB ingested",
        "regions": ["All"],
    },
    "cloud_trace": {
        "purpose": "Distributed tracing (OTel-compatible)",
        "code_path": "src/observability/tracing.py::Tracer:33",
        "iam_action": "trace.*",
        "pricing": "Per-million spans",
        "regions": ["All"],
    },
    "iam": {
        "purpose": "Workload identity, RBAC, OAuth",
        "code_path": "src/core/config.py::Settings (env vars)",
        "iam_action": "iam.serviceAccounts.*",
        "pricing": "Free",
        "regions": ["Global"],
    },
    "secret_manager": {
        "purpose": "API keys + DB creds",
        "code_path": "src/core/config.py::Settings (env injection)",
        "iam_action": "secretmanager.*",
        "pricing": "Per-secret + per-access",
        "regions": ["All"],
    },
    "workflows": {
        "purpose": "Orchestrate multi-step agent flows",
        "code_path": "src/workflows/graphs/{research,trading,analysis}_graph.py:12",
        "iam_action": "workflows.*",
        "pricing": "Per-step",
        "regions": ["All"],
    },
    "pubsub": {
        "purpose": "Async queues + fan-out",
        "code_path": "src/api/ws.py::publish_agent_event:35",
        "iam_action": "pubsub.*",
        "pricing": "Per-message",
        "regions": ["All"],
    },
    "eventarc": {
        "purpose": "Event-driven agent triggers",
        "code_path": "main.py:392 _scheduled_agent_loop",
        "iam_action": "eventarc.*",
        "pricing": "Per-event",
        "regions": ["All"],
    },
}


# Purpose: Define the class `GCPDeploymentPlan` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class GCPDeploymentPlan:
    name: str
    project: str = "ai-trading-prod"
    region: str = "us-central1"
    services: List[str] = field(default_factory=list)
    environment: str = "production"
    labels: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            "deploy_id": f"gcp-{uuid.uuid4().hex[:8]}",
            "created_at": time.time(),
            "services_detail": {s: GCP_SERVICES[s] for s in self.services if s in GCP_SERVICES},
            "iam_bindings": self._iam(),
            "estimated_monthly_cost_usd": self._estimate_cost(),
        }

    def _iam(self) -> List[Dict[str, str]]:
        sa = f"ai-trading-sa@{self.project}.iam.gserviceaccount.com"
        return [
            {"member": f"serviceAccount:{sa}", "role": "roles/aiplatform.user"},
            {"member": f"serviceAccount:{sa}", "role": "roles/storage.objectAdmin"},
            {"member": f"serviceAccount:{sa}", "role": "roles/cloudsql.client"},
            {"member": f"serviceAccount:{sa}", "role": "roles/secretmanager.secretAccessor"},
        ]

    def _estimate_cost(self) -> Dict[str, float]:
        base = {"development": 55, "staging": 280, "production": 1700}[self.environment]
        per_service = len(self.services) * 70
        return {"base": base, "per_service": per_service, "total_usd": base + per_service}


# Purpose: Define the function `deploy_to_gcp` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def deploy_to_gcp(plan: GCPDeploymentPlan) -> Dict[str, Any]:
    out = plan.to_dict()
    out["instructions"] = [
        f"gcloud config set project {plan.project}",
        f"gcloud config set compute/region {plan.region}",
        f"gcloud services enable aiplatform.googleapis.com run.googleapis.com container.googleapis.com",
        f"gcloud run deploy ai-trading --source . --region {plan.region} --allow-unauthenticated",
        "kubectl apply -f k8s/",
    ]
    return out


# Purpose: Define the function `get_service_catalog` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def get_service_catalog() -> Dict[str, Any]:
    return {
        "provider": "gcp",
        "service_count": len(GCP_SERVICES),
        "services": GCP_SERVICES,
        "regions_supported": ["us-central1", "us-east1", "europe-west4", "asia-southeast1",
                              "asia-northeast1", "australia-southeast1"],
    }


# Purpose: Define the function `stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def stats() -> Dict[str, Any]:
    return {"provider": "gcp", "services_supported": len(GCP_SERVICES), "regions": 6}
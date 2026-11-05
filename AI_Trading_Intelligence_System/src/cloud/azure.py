"""Azure deployment orchestration module.

Covers 14+ Azure services for full-stack AI deployment:
- Azure OpenAI Service (LLM inference)
- Azure AI Foundry (Agent Service, model catalog, evaluations)
- Azure Machine Learning (training / endpoints / registries)
- Azure Kubernetes Service (AKS) + Container Apps
- Azure Functions + API Management + Front Door + WAF
- Cosmos DB + Azure SQL + Redis Cache + Blob Storage
- Azure Monitor + Application Insights + Log Analytics
- Entra ID (identity), Key Vault (secrets), Event Grid / Service Bus

Each `deploy_*` helper emits an ARM / Bicep-equivalent JSON template
ready for `az deployment group create`.
"""
# AUTO-DOCUMENTATION: logical comments: src/cloud/azure.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional


AZURE_SERVICES: Dict[str, Dict[str, Any]] = {
    "azure_openai": {
        "purpose": "OpenAI / Anthropic / Mistral hosted inference",
        "code_path": "src/llm/provider.py::OpenAIProvider:87",
        "iam_action": "Microsoft.CognitiveServices/accounts/OpenAI/*",
        "pricing": "Per-1K tokens (model-specific)",
        "regions": ["eastus", "westeurope", "southeastasia"],
    },
    "ai_foundry_agent_service": {
        "purpose": "Managed multi-agent runtime",
        "code_path": "src/agents/orchestrator.py::AgentOrchestrator",
        "iam_action": "Microsoft.AI/agents/*",
        "pricing": "Per-agent-hour",
        "regions": ["eastus", "swedencentral"],
    },
    "ai_foundry_evaluations": {
        "purpose": "Built-in AI quality + safety evaluations",
        "code_path": "src/evaluation/evaluator.py::Evaluator",
        "iam_action": "Microsoft.AI/evaluations/*",
        "pricing": "Per-evaluation-run",
        "regions": ["eastus"],
    },
    "azure_ml_workspace": {
        "purpose": "ML training, fine-tuning, endpoints, registries",
        "code_path": "src/fine_tuning/trainer.py::FineTuningTrainer:13",
        "iam_action": "Microsoft.MachineLearningServices/*",
        "pricing": "Per-instance-hour",
        "regions": ["All"],
    },
    "aks": {
        "purpose": "Managed Kubernetes for agent workloads",
        "code_path": "k8s/deployment.yaml",
        "iam_action": "Microsoft.ContainerService/managedClusters/*",
        "pricing": "Per-cluster-hour + node cost",
        "regions": ["All"],
    },
    "container_apps": {
        "purpose": "Serverless containers with KEDA + DAPR",
        "code_path": "docker/Dockerfile.prod",
        "iam_action": "Microsoft.App/containerApps/*",
        "pricing": "Per-vCPU-second",
        "regions": ["All"],
    },
    "azure_functions": {
        "purpose": "Event-driven MCP tool execution",
        "code_path": "src/mcp/server.py:23",
        "iam_action": "Microsoft.Web/sites/functions/*",
        "pricing": "Per-execution",
        "regions": ["All"],
    },
    "api_management": {
        "purpose": "API gateway, policies, rate limiting, OAuth",
        "code_path": "main.py:115 + src/core/gateway.py::RateLimiter:104",
        "iam_action": "Microsoft.ApiManagement/service/*",
        "pricing": "Per-tier (Consumption / Standard / Premium)",
        "regions": ["All"],
    },
    "front_door_waf": {
        "purpose": "Global edge + WAF rules",
        "code_path": "FastAPI CORSMiddleware",
        "iam_action": "Microsoft.Network/frontDoorWebApplicationFirewallPolicies/*",
        "pricing": "Per-rule + per-request",
        "regions": ["Global"],
    },
    "cosmos_db": {
        "purpose": "Globally-distributed NoSQL (state + memory)",
        "code_path": "src/core/memory/store.py::MemoryManager:235",
        "iam_action": "Microsoft.DocumentDB/databaseAccounts/*",
        "pricing": "Per-RU + per-GB",
        "regions": ["All"],
    },
    "azure_sql": {
        "purpose": "Relational metadata + audit logs",
        "code_path": "_storage (orders / positions / alerts)",
        "iam_action": "Microsoft.Sql/servers/databases/*",
        "pricing": "Per-DTU / vCore",
        "regions": ["All"],
    },
    "redis_cache": {
        "purpose": "Session + rate-limit + response cache",
        "code_path": "src/core/gateway.py::ResponseCache:135",
        "iam_action": "Microsoft.Cache/Redis/*",
        "pricing": "Per-tier",
        "regions": ["All"],
    },
    "blob_storage": {
        "purpose": "Knowledge repo, model artefacts",
        "code_path": "src/core/config.py::Settings.DATA_DIR",
        "iam_action": "Microsoft.Storage/storageAccounts/blobServices/*",
        "pricing": "Per-GB stored",
        "regions": ["All"],
    },
    "ai_search": {
        "purpose": "Hybrid vector + BM25 retrieval",
        "code_path": "src/rag/retriever.py::Retriever (swap backend)",
        "iam_action": "Microsoft.Search/searchServices/*",
        "pricing": "Per-replica-hour",
        "regions": ["All"],
    },
    "monitor_application_insights": {
        "purpose": "Distributed tracing + APM",
        "code_path": "src/observability/tracing.py::Tracer:33",
        "iam_action": "Microsoft.Insights/components/*",
        "pricing": "Per-GB ingested",
        "regions": ["All"],
    },
    "log_analytics": {
        "purpose": "Log queries, dashboards, alerts",
        "code_path": "src/observability/logging_config.py::setup_logging:25",
        "iam_action": "Microsoft.OperationalInsights/workspaces/*",
        "pricing": "Per-GB ingested",
        "regions": ["All"],
    },
    "entra_id": {
        "purpose": "Workload identity, OAuth, RBAC",
        "code_path": "src/core/config.py::Settings (env vars)",
        "iam_action": "Microsoft.Authorization/roleAssignments/*",
        "pricing": "Free / Premium tiers",
        "regions": ["Global"],
    },
    "key_vault": {
        "purpose": "Secrets + keys + certificates",
        "code_path": "src/core/config.py::Settings (env var injection)",
        "iam_action": "Microsoft.KeyVault/vaults/*",
        "pricing": "Per-operation",
        "regions": ["All"],
    },
    "event_grid": {
        "purpose": "Event-driven agent triggers",
        "code_path": "main.py:392 _scheduled_agent_loop",
        "iam_action": "Microsoft.EventGrid/*",
        "pricing": "Per-operation",
        "regions": ["All"],
    },
    "service_bus": {
        "purpose": "Queues + topics for async fan-out",
        "code_path": "src/api/ws.py::publish_agent_event:35",
        "iam_action": "Microsoft.ServiceBus/*",
        "pricing": "Per-operation",
        "regions": ["All"],
    },
}


# Purpose: Define the class `AzureDeploymentPlan` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class AzureDeploymentPlan:
    """A concrete plan to deploy this AI Trading system onto Azure."""

    name: str
    location: str = "eastus"
    resource_group: str = "ai-trading-rg"
    services: List[str] = field(default_factory=list)
    environment: str = "production"
    tags: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            "deploy_id": f"az-{uuid.uuid4().hex[:8]}",
            "created_at": time.time(),
            "services_detail": {s: AZURE_SERVICES[s] for s in self.services if s in AZURE_SERVICES},
            "rbac_assignments": self._rbac(),
            "estimated_monthly_cost_usd": self._estimate_cost(),
        }

    def _rbac(self) -> List[Dict[str, str]]:
        return [
            {"role": "Cognitive Services User", "scope": f"/subscriptions/*/resourceGroups/{self.resource_group}/providers/Microsoft.CognitiveServices/accounts/*"},
            {"role": "Storage Blob Data Contributor", "scope": f"/subscriptions/*/resourceGroups/{self.resource_group}/providers/Microsoft.Storage/storageAccounts/*"},
            {"role": "AcrPull", "scope": f"/subscriptions/*/resourceGroups/{self.resource_group}/providers/Microsoft.ContainerRegistry/registries/*"},
        ]

    def _estimate_cost(self) -> Dict[str, float]:
        base = {"development": 60, "staging": 300, "production": 1800}[self.environment]
        per_service = len(self.services) * 80
        return {"base": base, "per_service": per_service, "total_usd": base + per_service}


# ─── ARM template builders ──────────────────────────────────────────────────


# Purpose: Define the function `build_azure_openai_template` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_azure_openai_template(account: str = "ai-trading-openai") -> Dict[str, Any]:
    return {
        "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#",
        "contentVersion": "1.0.0.0",
        "resources": [{
            "type": "Microsoft.CognitiveServices/accounts",
            "apiVersion": "2024-10-01",
            "name": account,
            "location": "[resourceGroup().location]",
            "kind": "OpenAI",
            "sku": {"name": "S0"},
            "properties": {
                "customSubDomainName": account,
                "networkAcls": {"defaultAction": "Deny", "bypass": "AzureServices"},
                "publicNetworkAccess": "Enabled",
            },
        }],
    }


# Purpose: Define the function `build_aks_template` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_aks_template(cluster: str = "ai-trading-aks") -> Dict[str, Any]:
    return {
        "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#",
        "contentVersion": "1.0.0.0",
        "resources": [{
            "type": "Microsoft.ContainerService/managedClusters",
            "apiVersion": "2024-05-01",
            "name": cluster,
            "location": "[resourceGroup().location]",
            "identity": {"type": "SystemAssigned"},
            "properties": {
                "kubernetesVersion": "1.29.7",
                "dnsPrefix": cluster,
                "agentPoolProfiles": [{
                    "name": "agentpool",
                    "count": 3, "vmSize": "Standard_NC6s_v3",
                    "osType": "Linux", "mode": "System",
                }],
                "servicePrincipalProfile": {"clientId": "msi"},
                "networkProfile": {"networkPlugin": "azure"},
            },
        }],
    }


# Purpose: Define the function `build_cosmos_template` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_cosmos_template(account: str = "ai-trading-cosmos") -> Dict[str, Any]:
    return {
        "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#",
        "contentVersion": "1.0.0.0",
        "resources": [
            {"type": "Microsoft.DocumentDB/databaseAccounts",
             "apiVersion": "2024-05-01", "name": account, "location": "[resourceGroup().location]",
             "kind": "GlobalDocumentDB",
             "properties": {"databaseAccountOfferType": "Standard",
                           "consistencyPolicy": {"defaultConsistencyLevel": "Session"},
                           "locations": [{"locationName": "eastus", "failoverPriority": 0,
                                          "isZoneRedundant": True}]}},
            {"type": "Microsoft.DocumentDB/databaseAccounts/sqlDatabases",
             "apiVersion": "2024-05-01",
             "name": f"{account}/trading",
             "dependsOn": [f"[resourceId('Microsoft.DocumentDB/databaseAccounts', '{account}')]"],
             "properties": {"resource": {"id": "trading"}}},
        ],
    }


# Purpose: Define the function `deploy_to_azure` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def deploy_to_azure(plan: AzureDeploymentPlan) -> Dict[str, Any]:
    out = plan.to_dict()
    templates: Dict[str, Any] = {}
    if "azure_openai" in plan.services:
        templates["azure_openai"] = build_azure_openai_template()
    if "aks" in plan.services:
        templates["aks"] = build_aks_template()
    if "cosmos_db" in plan.services:
        templates["cosmos"] = build_cosmos_template()
    out["templates"] = templates
    out["instructions"] = [
        f"az group create -n {plan.resource_group} -l {plan.location}",
        f"az deployment group create -g {plan.resource_group} --template-file <service>.json",
        "az aks get-credentials -g ai-trading-rg -n ai-trading-aks",
        "kubectl apply -f k8s/",
    ]
    return out


# Purpose: Define the function `get_service_catalog` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def get_service_catalog() -> Dict[str, Any]:
    return {
        "provider": "azure",
        "service_count": len(AZURE_SERVICES),
        "services": AZURE_SERVICES,
        "regions_supported": ["eastus", "westus2", "westeurope", "southeastasia",
                              "japaneast", "australiaeast"],
    }


# Purpose: Define the function `stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def stats() -> Dict[str, Any]:
    return {
        "provider": "azure",
        "services_supported": len(AZURE_SERVICES),
        "regions": 6,
    }
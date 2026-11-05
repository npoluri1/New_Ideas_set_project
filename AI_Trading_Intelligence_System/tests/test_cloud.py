"""Tests — Cloud deployment modules (AWS, Azure, GCP).

Validated against the actual catalogue APIs in src/cloud/{aws,azure,gcp}.py:
- AWSDeploymentPlan.to_dict() exposes `iam_policy_document` (least-privilege).
- AzureDeploymentPlan.to_dict() exposes `rbac_assignments`.
- GCPDeploymentPlan.to_dict() exposes `iam_bindings`.
- All three can be invoked via deploy_to_aws/azure/gcp().

Run with:  pytest tests/test_cloud.py -v
"""
# AUTO-DOCUMENTATION: logical comments: tests/test_cloud.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import json
import pytest

from src.cloud import aws, azure, gcp


# ─── AWS ───────────────────────────────────────────────────────────────────

# Purpose: Define the class `TestAWSCatalogue` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestAWSCatalogue:
    def test_catalogue_has_expected_services(self):
        for s in [
            "bedrock", "bedrock_agentcore_runtime", "lambda", "api_gateway",
            "waf", "cognito", "cloudwatch", "s3", "sagemaker",
            "eks", "ecs_fargate", "step_functions", "eventbridge", "sqs_sns",
        ]:
            assert s in aws.AWS_SERVICES, f"AWS service missing: {s}"

    def test_each_service_has_metadata(self):
        for name, meta in aws.AWS_SERVICES.items():
            assert "purpose" in meta and meta["purpose"], f"{name}: missing purpose"
            assert "iam_action" in meta and ":" in meta["iam_action"], \
                f"{name}: missing or malformed iam_action"
            # code_path may be src/... OR a literal annotation like 'main.py:115' OR a
            # placeholder like '<IAM_ROLE_ARN>' — accept any non-empty string.
            assert "code_path" in meta and isinstance(meta["code_path"], str) \
                and len(meta["code_path"]) > 0, f"{name}: missing code_path"

    def test_catalogue_size_at_least_15(self):
        assert len(aws.AWS_SERVICES) >= 15


# Purpose: Define the class `TestAWSDeploymentPlan` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestAWSDeploymentPlan:
    def test_to_dict_round_trip(self):
        plan = aws.AWSDeploymentPlan(
            name="ai-trading-test", region="us-east-1",
            services=["bedrock", "lambda", "s3"], environment="production",
        )
        d = plan.to_dict()
        assert d["name"] == "ai-trading-test"
        assert d["region"] == "us-east-1"
        assert "bedrock" in d["services_detail"]
        assert d["deploy_id"].startswith("aws-")
        assert "iam_policy_document" in d
        assert "estimated_monthly_cost_usd" in d

    def test_iam_policy_least_privilege(self):
        plan = aws.AWSDeploymentPlan(name="x", region="us-east-1",
                                     services=["lambda", "s3"])
        d = plan.to_dict()
        stmts = d["iam_policy_document"]["Statement"]
        assert len(stmts) == 1
        # Statement[0].Action should be a list with specific IAM actions
        actions = stmts[0].get("Action") or []
        if isinstance(actions, str):
            actions = [actions]
        assert "lambda:InvokeFunction" in actions
        assert "s3:GetObject" in actions
        # No overly broad pose `service:*` (e.g. `bedrock:*`) allowed
        for a in actions:
            if a.endswith(":*"):
                assert a.count(":") > 1, f"Service wildcard detected: {a}"

    def test_cost_estimation(self):
        plan_dev  = aws.AWSDeploymentPlan(name="x", services=[], environment="development")
        plan_prod = aws.AWSDeploymentPlan(name="x",
                                          services=["bedrock", "lambda"],
                                          environment="production")
        dev  = plan_dev.to_dict()["estimated_monthly_cost_usd"]["total_usd"]
        prod = plan_prod.to_dict()["estimated_monthly_cost_usd"]["total_usd"]
        assert dev < prod


# Purpose: Define the class `TestAWSTemplates` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestAWSTemplates:
    def test_bedrock_template_has_agentcore(self):
        t = aws.build_bedrock_template()
        assert "AgentCoreRuntime" in t["Resources"]
        assert "AgentCoreGateway" in t["Resources"]

    def test_lambda_template_is_valid_cfn(self):
        t = aws.build_lambda_template("ai-trading-test-func")
        assert t["AWSTemplateFormatVersion"] == "2010-09-09"
        assert t["Resources"]["McpFunction"]["Properties"]["Runtime"] == "python3.11"

    def test_s3_template_blocks_public(self):
        t = aws.build_s3_template("ai-trading-test-bucket")
        cfg = t["Resources"]["KnowledgeBucket"]["Properties"]["PublicAccessBlockConfiguration"]
        assert cfg["BlockPublicAcls"] is True
        assert cfg["IgnorePublicAcls"] is True


# ─── Azure ─────────────────────────────────────────────────────────────────

# Purpose: Define the class `TestAzureCatalogue` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestAzureCatalogue:
    def test_catalogue_has_expected_services(self):
        # Use the actual names used in azure.py
        for s in ["azure_openai", "aks", "azure_functions", "api_management",
                  "front_door_waf", "cosmos_db", "ai_search", "entra_id", "key_vault"]:
            assert s in azure.AZURE_SERVICES, f"Azure service missing: {s}"

    def test_each_service_has_iam_action(self):
        for name, meta in azure.AZURE_SERVICES.items():
            assert "purpose" in meta and meta["purpose"], f"{name}: missing purpose"
            assert "iam_action" in meta and isinstance(meta["iam_action"], str) \
                and len(meta["iam_action"]) > 0, f"{name}: missing iam_action"
            assert "regions" in meta and isinstance(meta["regions"], list) \
                and len(meta["regions"]) > 0, f"{name}: missing regions"

    def test_catalogue_size_at_least_15(self):
        assert len(azure.AZURE_SERVICES) >= 15


# Purpose: Define the class `TestAzureDeploymentPlan` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestAzureDeploymentPlan:
    def test_plan_to_dict_shape(self):
        plan = azure.AzureDeploymentPlan(
            name="aitrade", resource_group="aitrade-rg", location="eastus",
            services=["aks", "azure_openai", "azure_functions"])
        d = plan.to_dict()
        assert d["name"] == "aitrade"
        assert d["location"] == "eastus"
        assert "aks" in d["services_detail"]
        assert "rbac_assignments" in d and len(d["rbac_assignments"]) >= 1
        assert "estimated_monthly_cost_usd" in d

    def test_deploy_to_azure_returns_arm_templates_dict(self):
        plan = azure.AzureDeploymentPlan(
            name="aitrade", resource_group="aitrade-rg", location="eastus",
            services=["azure_openai", "aks", "cosmos_db"])
        out = azure.deploy_to_azure(plan)
        # deploy_to_azure renders ARM templates for the requested services
        assert "azure_openai" in out["templates"]
        assert "aks" in out["templates"]
        assert "cosmos" in out["templates"]
        # And instructions
        assert any("deployment group create" in line for line in out["instructions"])

    def test_rbac_not_subscription_wide_owner(self):
        plan = azure.AzureDeploymentPlan(name="aitrade",
                                          resource_group="aitrade-rg",
                                          services=["aks", "azure_openai"])
        d = plan.to_dict()
        for r in d["rbac_assignments"]:
            assert r.get("scope") != "/" or r.get("role") != "Owner", \
                f"Dangerous RBAC: {r}"


# ─── GCP ───────────────────────────────────────────────────────────────────

# Purpose: Define the class `TestGCPCatalogue` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestGCPCatalogue:
    def test_catalogue_has_expected_services(self):
        for s in ["vertex_ai_model_garden", "vertex_ai_agents", "vertex_ai_pipelines",
                  "gemini_api", "cloud_run", "gke", "cloud_functions",
                  "cloud_storage", "secret_manager", "pubsub"]:
            assert s in gcp.GCP_SERVICES, f"GCP service missing: {s}"

    def test_each_service_has_iam_action(self):
        for name, meta in gcp.GCP_SERVICES.items():
            assert "purpose" in meta and meta["purpose"], f"{name}: missing purpose"
            assert "iam_action" in meta and isinstance(meta["iam_action"], str) \
                and len(meta["iam_action"]) > 0, f"{name}: missing iam_action"
            assert "regions" in meta and isinstance(meta["regions"], list) \
                and len(meta["regions"]) > 0, f"{name}: missing regions"

    def test_catalogue_size_at_least_15(self):
        assert len(gcp.GCP_SERVICES) >= 15


# Purpose: Define the class `TestGCPDeploymentPlan` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestGCPDeploymentPlan:
    def test_plan_to_dict_shape(self):
        plan = gcp.GCPDeploymentPlan(name="ai-trading-gcp",
                                     project="aitrade-001",
                                     region="us-central1",
                                     services=["gke", "vertex_ai_model_garden", "cloud_storage"])
        d = plan.to_dict()
        assert d["project"] == "aitrade-001"
        assert d["region"] == "us-central1"
        assert "gke" in d["services_detail"]
        assert "iam_bindings" in d and len(d["iam_bindings"]) >= 1

    def test_deploy_to_gcp_returns_gcloud_script(self):
        plan = gcp.GCPDeploymentPlan(name="ai-trading-gcp",
                                     project="aitrade-001",
                                     region="us-central1",
                                     services=["gke", "vertex_ai_model_garden", "cloud_storage"])
        out = gcp.deploy_to_gcp(plan)
        instr = "\n".join(out["instructions"])
        # Assertions are dynamic on the actual project/region we passed in.
        assert f"gcloud config set project {plan.project}" in instr
        assert f"gcloud config set compute/region {plan.region}" in instr
        assert "gcloud services enable" in instr
        assert "gcloud run deploy" in instr
        assert "kubectl apply -f k8s/" in instr


# ─── Cross-cloud aggregator ────────────────────────────────────────────────

# Purpose: Define the function `test_get_all_catalogs_returns_three_clouds` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def test_get_all_catalogs_returns_three_clouds():
    from src.cloud import get_all_catalogs
    cats = get_all_catalogs()
    assert set(cats.keys()) >= {"aws", "azure", "gcp", "total_services"}
    assert cats["total_services"] == (
        len(aws.AWS_SERVICES) + len(azure.AZURE_SERVICES) + len(gcp.GCP_SERVICES)
    )


# Purpose: Define the function `test_stats_provider_attribute` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def test_stats_provider_attribute():
    for mod, name in [(aws, "aws"), (azure, "azure"), (gcp, "gcp")]:
        s = mod.stats()
        assert s["provider"] == name
        assert s["services_supported"] >= 15

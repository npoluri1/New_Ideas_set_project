"""AWS deployment orchestration module.

Covers 12+ AWS services for full-stack AI deployment:
- Bedrock (vendor-neutral LLM abstraction)
- Bedrock AgentCore (Runtime, Gateway, Memory, Identity, Observability)
- Lambda / API Gateway / WAF (edge protection)
- Cognito (identity), CloudWatch (observability)
- S3 (knowledge repo), OpenSearch (hybrid retrieval)
- SageMaker (training/serving), EKS (K8s), ECS Fargate
- Step Functions (workflow), EventBridge (events), SQS/SNS (queues)

All exported classes are designed to be invoked from src.api.cloud_routes
or directly by the FastAPI boot orchestration. Each `deploy_*` helper
emits a CloudFormation / CDK-equivalent JSON template that can be
uploaded to AWS via the `aws cloudformation deploy` CLI.
"""
# AUTO-DOCUMENTATION: logical comments: src/cloud/aws.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional


# ─── Service Catalogue ──────────────────────────────────────────────────────

AWS_SERVICES: Dict[str, Dict[str, Any]] = {
    "bedrock": {
        "purpose": "Vendor-neutral LLM inference (Claude / Llama / Mistral / Titan)",
        "code_path": "src/llm/provider.py::AnthropicProvider:41",
        "iam_action": "bedrock:InvokeModel",
        "pricing": "Per-token, model-specific",
        "region": "us-east-1 / eu-west-2 / ap-southeast-1",
    },
    "bedrock_agentcore_runtime": {
        "purpose": "Serverless agent execution",
        "code_path": "src/agents/base_agent.py::BaseAgent.execute:235",
        "iam_action": "bedrock-agentcore:InvokeAgent",
        "pricing": "Per-invocation + duration",
        "region": "us-east-1 / eu-central-1",
    },
    "bedrock_agentcore_gateway": {
        "purpose": "MCP-compatible tool routing",
        "code_path": "src/core/gateway.py::AIGateway.process:214 + src/mcp/server.py:23",
        "iam_action": "bedrock-agentcore:InvokeGateway",
        "pricing": "Per-request",
        "region": "us-east-1",
    },
    "bedrock_agentcore_memory": {
        "purpose": "Short + long-term agent memory",
        "code_path": "src/core/memory/store.py::MemoryManager:235",
        "iam_action": "bedrock-agentcore:RetrieveMemory",
        "pricing": "Per-GB stored + per-retrieval",
        "region": "us-east-1",
    },
    "bedrock_agentcore_identity": {
        "purpose": "Pluggable auth via IAM / Cognito / Okta",
        "code_path": "src/core/config.py::Settings (env vars)",
        "iam_action": "bedrock-agentcore:GetToken",
        "pricing": "Included",
        "region": "global",
    },
    "bedrock_agentcore_observability": {
        "purpose": "Traces + metrics + evaluation",
        "code_path": "src/observability/tracing.py::Tracer:33 + src/observability/metrics.py:15",
        "iam_action": "bedrock-agentcore:WriteTrace",
        "pricing": "Per-GB ingested",
        "region": "us-east-1",
    },
    "lambda": {
        "purpose": "MCP tool handlers, async jobs",
        "code_path": "src/mcp/server.py:23",
        "iam_action": "lambda:InvokeFunction",
        "pricing": "Per-request + duration",
        "region": "All",
    },
    "api_gateway": {
        "purpose": "REST/HTTP API front-door",
        "code_path": "main.py:115 (FastAPI)",
        "iam_action": "execute-api:Invoke",
        "pricing": "Per-million requests",
        "region": "All",
    },
    "waf": {
        "purpose": "Edge protection, rate-limit, IP rules",
        "code_path": "src/core/gateway.py::RateLimiter:104 + FastAPI CORSMiddleware",
        "iam_action": "wafv2:AssociateWebACL",
        "pricing": "Per-rule + per-request",
        "region": "CloudFront / Regional",
    },
    "cognito": {
        "purpose": "User pools + identity pools",
        "code_path": "src/core/config.py::Settings.COGNITO_USER_POOL_ID",
        "iam_action": "cognito-idp:AdminGetUser",
        "pricing": "Per-MAU",
        "region": "All",
    },
    "cloudwatch": {
        "purpose": "Metrics / logs / dashboards / alarms",
        "code_path": "src/observability/metrics.py:15 + MetricsCollector.summary()",
        "iam_action": "cloudwatch:PutMetricData",
        "pricing": "Per-metric + per-GB logs",
        "region": "All",
    },
    "s3": {
        "purpose": "Knowledge repo, model artefacts, backups",
        "code_path": "src/core/config.py::Settings.DATA_DIR",
        "iam_action": "s3:GetObject / s3:PutObject",
        "pricing": "Per-GB stored + per-GB transfer",
        "region": "All",
    },
    "opensearch": {
        "purpose": "Hybrid vector + BM25 retrieval",
        "code_path": "src/rag/retriever.py::Retriever (swap backend)",
        "iam_action": "es:ESHttp*",
        "pricing": "Per-instance-hour + per-GB",
        "region": "All",
    },
    "sagemaker": {
        "purpose": "Model training / fine-tuning / endpoints",
        "code_path": "src/fine_tuning/trainer.py::FineTuningTrainer:13",
        "iam_action": "sagemaker:CreateTrainingJob",
        "pricing": "Per-instance-hour",
        "region": "All",
    },
    "eks": {
        "purpose": "Managed Kubernetes for agent workloads",
        "code_path": "k8s/deployment.yaml + src/api/*",
        "iam_action": "eks:DescribeCluster",
        "pricing": "Per-cluster-hour + EC2",
        "region": "All",
    },
    "ecs_fargate": {
        "purpose": "Serverless containers (cheaper than EKS for small fleets)",
        "code_path": "docker/Dockerfile.prod + docker-compose.prod.yml",
        "iam_action": "ecs:RunTask",
        "pricing": "Per-vCPU-hour + per-GB-hour",
        "region": "All",
    },
    "step_functions": {
        "purpose": "Visual workflow orchestration (LangGraph equivalent)",
        "code_path": "src/workflows/graphs/{research,trading,analysis}_graph.py:12",
        "iam_action": "states:StartExecution",
        "pricing": "Per-state-transition",
        "region": "All",
    },
    "eventbridge": {
        "purpose": "Event-driven agent triggers",
        "code_path": "main.py:392 _scheduled_agent_loop",
        "iam_action": "events:PutEvents",
        "pricing": "Per-event",
        "region": "All",
    },
    "sqs_sns": {
        "purpose": "Async queues + pub/sub fan-out",
        "code_path": "src/api/ws.py::publish_agent_event:35",
        "iam_action": "sqs:SendMessage / sns:Publish",
        "pricing": "Per-million requests",
        "region": "All",
    },
}


# Purpose: Define the class `AWSDeploymentPlan` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class AWSDeploymentPlan:
    """A concrete plan to deploy this AI Trading system onto AWS."""

    name: str
    region: str = "us-east-1"
    services: List[str] = field(default_factory=list)
    environment: str = "production"
    vpc_id: Optional[str] = None
    tags: Dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            **asdict(self),
            "deploy_id": f"aws-{uuid.uuid4().hex[:8]}",
            "created_at": time.time(),
            "services_detail": {s: AWS_SERVICES[s] for s in self.services if s in AWS_SERVICES},
            "iam_policy_document": self._iam_policy(),
            "estimated_monthly_cost_usd": self._estimate_cost(),
        }

    def _iam_policy(self) -> Dict[str, Any]:
        # Least-privilege: emit only the specific actions each service needs,
        # scoped to its resource ARN where possible (no `service:*` wildcards).
        action_arn_map = {
            "bedrock":                         ("bedrock:InvokeModel",             "arn:aws:bedrock:*"),
            "bedrock_agentcore_runtime":       ("bedrock-agentcore:InvokeAgent",   "arn:aws:bedrock-agentcore:*"),
            "bedrock_agentcore_gateway":       ("bedrock-agentcore:InvokeGateway", "arn:aws:bedrock-agentcore:*"),
            "bedrock_agentcore_memory":        ("bedrock-agentcore:RetrieveMemory","arn:aws:bedrock-agentcore:*"),
            "bedrock_agentcore_identity":      ("bedrock-agentcore:GetToken",      "arn:aws:bedrock-agentcore:*"),
            "bedrock_agentcore_observability": ("bedrock-agentcore:WriteTrace",    "arn:aws:bedrock-agentcore:*"),
            "lambda":                          ("lambda:InvokeFunction",           f"arn:aws:lambda:{self.region}:*:function:*"),
            "api_gateway":                     ("execute-api:Invoke",              f"arn:aws:execute-api:{self.region}:*:*"),
            "waf":                             ("wafv2:AssociateWebACL",           f"arn:aws:wafv2:{self.region}:*:regional/webacl/*"),
            "cognito":                         ("cognito-idp:AdminGetUser",        "arn:aws:cognito-idp:*"),
            "cloudwatch":                      ("cloudwatch:PutMetricData",        "*"),
            "s3":                              ("s3:GetObject",                    f"arn:aws:s3:::{self.name}-knowledge-*"),
            "opensearch":                      ("es:ESHttp*",                      "arn:aws:es:*"),
            "sagemaker":                       ("sagemaker:CreateTrainingJob",     "*"),
            "eks":                             ("eks:DescribeCluster",             f"arn:aws:eks:{self.region}:*:cluster/*"),
            "ecs_fargate":                     ("ecs:RunTask",                     "*"),
            "step_functions":                  ("states:StartExecution",            f"arn:aws:states:{self.region}:*:stateMachine:*"),
            "eventbridge":                     ("events:PutEvents",                "*"),
            "sqs_sns":                         ("sqs:SendMessage",                 f"arn:aws:sqs:{self.region}:*"),
        }
        actions, resources = [], set()
        for s in self.services:
            action, resource = action_arn_map.get(s, ("bedrock:InvokeModel", "*"))
            actions.append(action)
            resources.add(resource)
        return {
            "Version": "2012-10-17",
            "Statement": [{
                "Sid": f"AllowTradingSystem{self.name}",
                "Effect": "Allow",
                "Action": sorted(set(actions)),
                "Resource": sorted(resources),
                "Condition": {"StringEquals": {"aws:RequestedRegion": self.region}},
            }],
        }

    def _estimate_cost(self) -> Dict[str, float]:
        # Very rough; tune per workload
        base = {"development": 50, "staging": 250, "production": 1500}[self.environment]
        per_service = len(self.services) * 75
        return {"base": base, "per_service": per_service, "total_usd": base + per_service}


# ─── Service builders (CloudFormation-equivalent JSON) ──────────────────────


# Purpose: Define the function `build_bedrock_template` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_bedrock_template(region: str = "us-east-1") -> Dict[str, Any]:
    return {
        "AWSTemplateFormatVersion": "2010-09-09",
        "Description": "Bedrock + AgentCore (Runtime, Gateway, Memory, Identity, Observability)",
        "Resources": {
            "AgentCoreRuntime": {
                "Type": "AWS::BedrockAgentCore::Runtime",
                "Properties": {
                    "AgentRuntimeName": "ai-trading-agent",
                    "AgentRuntimeArtifact": {"ContainerConfiguration": {"ContainerUri": "<ECR_URI>"}},
                    "NetworkMode": "PUBLIC",
                    "RoleArn": "<IAM_ROLE_ARN>",
                },
            },
            "AgentCoreGateway": {
                "Type": "AWS::BedrockAgentCore::Gateway",
                "Properties": {
                    "Name": "ai-trading-mcp-gateway",
                    "ProtocolType": "MCP",
                    "AuthorizerType": "CUSTOM_JWT",
                },
            },
        },
    }


# Purpose: Define the function `build_lambda_template` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_lambda_template(function_name: str = "ai-trading-mcp") -> Dict[str, Any]:
    return {
        "AWSTemplateFormatVersion": "2010-09-09",
        "Resources": {
            "McpFunction": {
                "Type": "AWS::Lambda::Function",
                "Properties": {
                    "FunctionName": function_name,
                    "Runtime": "python3.11",
                    "Handler": "mcp_handler.handler",
                    "Role": "<IAM_ROLE_ARN>",
                    "MemorySize": 512,
                    "Timeout": 30,
                    "Environment": {"Variables": {"ANTHROPIC_API_KEY": "<SECRET>"}},
                },
            },
        },
    }


# Purpose: Define the function `build_s3_template` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_s3_template(bucket: str = "ai-trading-knowledge") -> Dict[str, Any]:
    return {
        "AWSTemplateFormatVersion": "2010-09-09",
        "Resources": {
            "KnowledgeBucket": {
                "Type": "AWS::S3::Bucket",
                "Properties": {
                    "BucketName": bucket,
                    "VersioningConfiguration": {"Status": "Enabled"},
                    "PublicAccessBlockConfiguration": {
                        "BlockPublicAcls": True, "BlockPublicPolicy": True,
                        "IgnorePublicAcls": True, "RestrictPublicBuckets": True,
                    },
                    "LifecycleConfiguration": {
                        "Rules": [{"Status": "Enabled", "ExpirationInDays": 365, "Prefix": "tmp/"}],
                    },
                },
            },
        },
    }


# Purpose: Define the function `build_eks_template` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_eks_template(cluster_name: str = "ai-trading") -> Dict[str, Any]:
    return {
        "AWSTemplateFormatVersion": "2010-09-09",
        "Resources": {
            "Cluster": {
                "Type": "AWS::EKS::Cluster",
                "Properties": {
                    "Name": cluster_name,
                    "Version": "1.29",
                    "RoleArn": "<IAM_ROLE_ARN>",
                    "ResourcesVpcConfig": {
                        "SubnetIds": ["<SUBNET_1>", "<SUBNET_2>"],
                        "SecurityGroupIds": ["<SG_ID>"],
                    },
                },
            },
            "NodeGroup": {
                "Type": "AWS::EKS::Nodegroup",
                "Properties": {
                    "ClusterName": {"Ref": "Cluster"},
                    "NodegroupName": "ai-trading-gpu",
                    "InstanceTypes": ["g5.xlarge"],
                    "ScalingConfig": {"MinSize": 1, "DesiredSize": 3, "MaxSize": 10},
                    "Subnets": ["<SUBNET_1>", "<SUBNET_2>"],
                },
            },
        },
    }


# ─── High-level orchestration ───────────────────────────────────────────────


# Purpose: Define the function `deploy_to_aws` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def deploy_to_aws(plan: AWSDeploymentPlan) -> Dict[str, Any]:
    """Render a deployment plan + emit CFN templates for selected services."""
    out = plan.to_dict()
    templates: Dict[str, Any] = {}
    if "bedrock" in plan.services or "bedrock_agentcore_runtime" in plan.services:
        templates["bedrock"] = build_bedrock_template(plan.region)
    if "lambda" in plan.services:
        templates["lambda"] = build_lambda_template()
    if "s3" in plan.services:
        templates["s3"] = build_s3_template()
    if "eks" in plan.services:
        templates["eks"] = build_eks_template()
    out["templates"] = templates
    out["instructions"] = [
        f"aws cloudformation deploy --template-file <service>.json --stack-name ai-trading-{plan.name}",
        f"aws eks update-kubeconfig --name ai-trading --region {plan.region}",
        "kubectl apply -f k8s/",
    ]
    return out


# Purpose: Define the function `get_service_catalog` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def get_service_catalog() -> Dict[str, Any]:
    return {
        "provider": "aws",
        "service_count": len(AWS_SERVICES),
        "services": AWS_SERVICES,
        "regions_supported": ["us-east-1", "us-west-2", "eu-west-1", "eu-central-1",
                              "ap-southeast-1", "ap-northeast-1"],
    }


# Purpose: Define the function `stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def stats() -> Dict[str, Any]:
    return {
        "provider": "aws",
        "services_supported": len(AWS_SERVICES),
        "iam_actions_emitted": sorted({v["iam_action"] for v in AWS_SERVICES.values()}),
        "regions": 6,
    }
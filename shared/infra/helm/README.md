# AI Stack Helm Chart

## Overview

This Helm chart deploys the complete AI Stack infrastructure on Kubernetes, including:

- **Backend API** (FastAPI-based Python application)
- **Frontend** (React application)
- **Vector Stores**: Chroma, Qdrant
- **Database**: PostgreSQL with pgvector extension
- **Messaging**: Apache Kafka (KRaft mode, no ZooKeeper)
- **MLOps**: MLflow Tracking Server
- **LLM Serving**: Ollama
- **Caching**: Redis
- **Observability**: Arize Phoenix

## Prerequisites

- Kubernetes 1.19+
- Helm 3.2+
- Ingress controller (nginx-ingress recommended)
- cert-manager (for TLS certificates)
- PV provisioner for persistent storage

## Installation

### Add repository (if applicable)

```bash
helm repo add ai-stack https://charts.ai-stack.example.com
helm repo update
```

### Install the chart

```bash
# Basic installation
helm install ai-stack ./helm --namespace ai-stack --create-namespace

# With custom values
helm install ai-stack ./helm \
  --namespace ai-stack \
  --create-namespace \
  --set secrets.postgresPassword=mysecurepassword \
  --set secrets.openaiApiKey=sk-xxxx \
  --set ingress.rules.api.host=api.my-domain.com
```

### Upgrade

```bash
helm upgrade ai-stack ./helm --namespace ai-stack
```

### Uninstall

```bash
helm uninstall ai-stack --namespace ai-stack
```

## Configuration

### Global Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `global.namespace` | Target namespace | `ai-stack` |
| `global.environment` | Environment name | `production` |

### API Backend

| Parameter | Description | Default |
|-----------|-------------|---------|
| `api.replicaCount` | Number of replicas | `3` |
| `api.image.repository` | API image repository | `ai-stack-api` |
| `api.image.tag` | API image tag | `latest` |
| `api.resources.requests.cpu` | CPU request | `1` |
| `api.resources.requests.memory` | Memory request | `2Gi` |
| `api.resources.limits.cpu` | CPU limit | `4` |
| `api.resources.limits.memory` | Memory limit | `8Gi` |
| `api.autoscaling.enabled` | Enable HPA | `true` |
| `api.autoscaling.minReplicas` | Minimum replicas | `3` |
| `api.autoscaling.maxReplicas` | Maximum replicas | `20` |
| `api.autoscaling.targetCPUUtilization` | CPU target utilization | `70` |
| `api.podDisruptionBudget.enabled` | Enable PDB | `true` |
| `api.podDisruptionBudget.minAvailable` | Min available pods | `2` |

### Frontend

| Parameter | Description | Default |
|-----------|-------------|---------|
| `frontend.replicaCount` | Number of replicas | `2` |
| `frontend.image.repository` | Frontend image repository | `ai-stack-frontend` |
| `frontend.image.tag` | Frontend image tag | `latest` |
| `frontend.resources.requests.cpu` | CPU request | `250m` |
| `frontend.resources.requests.memory` | Memory request | `256Mi` |
| `frontend.autoscaling.enabled` | Enable HPA | `true` |
| `frontend.autoscaling.minReplicas` | Minimum replicas | `2` |
| `frontend.autoscaling.maxReplicas` | Maximum replicas | `10` |

### Ingress

| Parameter | Description | Default |
|-----------|-------------|---------|
| `ingress.enabled` | Enable ingress | `true` |
| `ingress.className` | Ingress class name | `nginx` |
| `ingress.rules.api.host` | API hostname | `api.ai-stack.example.com` |
| `ingress.rules.frontend.host` | Frontend hostname | `app.ai-stack.example.com` |
| `ingress.tls[0].secretName` | TLS secret name | `ai-stack-tls` |

### Secrets

| Parameter | Description | Default |
|-----------|-------------|---------|
| `secrets.postgresPassword` | PostgreSQL password | `CHANGEME_POSTGRES_PASSWORD` |
| `secrets.qdrantApiKey` | Qdrant API key | `CHANGEME_QDRANT_API_KEY` |
| `secrets.openaiApiKey` | OpenAI API key | `CHANGEME_OPENAI_API_KEY` |
| `secrets.anthropicApiKey` | Anthropic API key | `CHANGEME_ANTHROPIC_API_KEY` |

### Vector Stores

| Parameter | Description | Default |
|-----------|-------------|---------|
| `vectorstore.chroma.enabled` | Enable Chroma | `true` |
| `vectorstore.chroma.persistence.size` | Chroma storage size | `50Gi` |
| `vectorstore.qdrant.enabled` | Enable Qdrant | `true` |
| `vectorstore.qdrant.persistence.size` | Qdrant storage size | `50Gi` |

### Stateful Infrastructure

| Parameter | Description | Default |
|-----------|-------------|---------|
| `postgres.enabled` | Enable PostgreSQL | `true` |
| `postgres.persistence.size` | PostgreSQL storage size | `100Gi` |
| `kafka.enabled` | Enable Kafka | `true` |
| `kafka.persistence.size` | Kafka storage size | `50Gi` |
| `mlflow.enabled` | Enable MLflow | `true` |
| `mlflow.persistence.size` | MLflow storage size | `20Gi` |
| `ollama.enabled` | Enable Ollama | `true` |
| `ollama.persistence.size` | Ollama storage size | `100Gi` |
| `ollama.gpu.enabled` | Enable GPU support | `false` |
| `ollama.gpu.nvidiaGpuCount` | Number of GPUs | `0` |
| `redis.enabled` | Enable Redis | `true` |

### Network Policies

| Parameter | Description | Default |
|-----------|-------------|---------|
| `networkPolicies.enabled` | Enable network policies | `true` |
| `networkPolicies.defaultDeny` | Default deny-all policy | `true` |

## Usage Examples

### Install with GPU support for Ollama

```bash
helm install ai-stack ./helm \
  --set ollama.gpu.enabled=true \
  --set ollama.gpu.nvidiaGpuCount=1
```

### Disable unused components

```bash
helm install ai-stack ./helm \
  --set vectorstore.chroma.enabled=false \
  --set kafka.enabled=false
```

### Override resource limits

```bash
helm install ai-stack ./helm \
  --set api.resources.limits.cpu=8 \
  --set api.resources.limits.memory=16Gi
```

## Architecture

```
                  ┌─────────────┐
                  │   Ingress   │
                  └──────┬──────┘
                         │
              ┌──────────┴──────────┐
              │                     │
     ┌────────┴────────┐  ┌────────┴────────┐
     │   Frontend      │  │   API Backend   │
     │  (React :80)    │  │ (FastAPI :8000) │
     └────────┬────────┘  └────────┬────────┘
              │                     │
              │     ┌───────────────┼─────────────────┐
              │     │               │                  │
         ┌────┴─────┴────┐  ┌──────┴──────┐  ┌───────┴───────┐
         │  PostgreSQL   │  │    Kafka    │  │   MLflow      │
         │  (pgvector)   │  │  (:9092)    │  │   (:5000)     │
         └──────┬────────┘  └─────────────┘  └───────────────┘
                │
    ┌───────────┼─────────────┬──────────────┐
    │           │             │              │
┌───┴────┐ ┌───┴────┐ ┌──────┴─────┐ ┌──────┴─────┐
│ Chroma │ │ Qdrant │ │  Ollama    │ │   Redis    │
│ (:8000)│ │(:6333) │ │ (:11434)   │ │  (:6379)   │
└────────┘ └────────┘ └────────────┘ └────────────┘
```

## Storage

The chart creates PersistentVolumeClaims (PVCs) for all stateful components:

| Component | Storage Size | Access Mode |
|-----------|-------------|-------------|
| Chroma | 50Gi | ReadWriteOnce |
| Qdrant | 50Gi | ReadWriteOnce |
| PostgreSQL | 100Gi | ReadWriteOnce |
| Kafka | 50Gi | ReadWriteOnce |
| MLflow | 20Gi | ReadWriteOnce |
| Ollama | 100Gi | ReadWriteOnce |
| Redis | 10Gi | ReadWriteOnce |

## Security

- All pods run as non-root users
- Read-only root filesystems enabled for application containers
- Network policies enforce micro-segmentation
- Secrets managed via Kubernetes Secrets with placeholder defaults
- TLS termination at ingress level
- All capabilities dropped except those required

## Troubleshooting

### Check pod status

```bash
kubectl get pods -n ai-stack
```

### View logs

```bash
kubectl logs -n ai-stack deployment/ai-stack-api
```

### Describe pod

```bash
kubectl describe pod -n ai-stack <pod-name>
```

### Check PVC status

```bash
kubectl get pvc -n ai-stack
```

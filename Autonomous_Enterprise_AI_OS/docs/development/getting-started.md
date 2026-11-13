# Getting Started with AI OS

## Prerequisites
- Docker & Docker Compose
- Python 3.12+
- JDK 21
- Maven 3.9+
- Node.js 20+ (for local dev tools)

## Quick Start

```bash
# 1. Start infrastructure
docker-compose up -d postgres redis kafka qdrant

# 2. Create Kafka topics
kafka-topics --bootstrap-server localhost:9092 --create --topic agent.commands --partitions 3 --replication-factor 1
kafka-topics --bootstrap-server localhost:9092 --create --topic agent.responses --partitions 3 --replication-factor 1
kafka-topics --bootstrap-server localhost:9092 --create --topic task.events --partitions 3 --replication-factor 1
kafka-topics --bootstrap-server localhost:9092 --create --topic audit.log --partitions 3 --replication-factor 1
kafka-topics --bootstrap-server localhost:9092 --create --topic agent.lifecycle --partitions 3 --replication-factor 1
kafka-topics --bootstrap-server localhost:9092 --create --topic dlq.events --partitions 1 --replication-factor 1

# 3. Start AI OS Core
cd ai-os-core
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# 4. Start enterprise services (in separate terminals)
cd enterprise-services/identity-service
mvn spring-boot:run

cd enterprise-services/workflow-service
mvn spring-boot:run

# 5. Start all with Docker Compose
docker-compose up -d
```

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `POST /api/v1/os/objectives` | Submit an enterprise objective |
| `GET /api/v1/os/objectives/{id}` | Get objective status |
| `GET /api/v1/os/agents` | List active agents |
| `POST /api/v1/os/agents/spawn` | Spawn a new agent |
| `DELETE /api/v1/os/agents/{id}` | Terminate an agent |
| `POST /api/v1/os/workflows/execute` | Execute a workflow definition |
| `GET /api/v1/os/workflows/{id}` | Get workflow status |
| `POST /api/v1/os/mcp/call` | Call an MCP tool |
| `GET /api/v1/os/mcp/tools` | List available MCP tools |
| `GET /health` | Health check |

## Example: Submit an Objective

```bash
curl -X POST http://localhost:8000/api/v1/os/objectives \
  -H "Content-Type: application/json" \
  -d '{
    "description": "Analyze Q4 marketing performance and generate optimization recommendations",
    "priority": 2,
    "context": {
      "campaign_id": "camp-123",
      "timeframe": "Q4_2025",
      "metrics": ["impressions", "clicks", "conversions", "roi"]
    }
  }'
```

## Monitoring

- **Grafana**: http://localhost:3000 (admin/admin)
- **Prometheus**: http://localhost:9090
- **Tempo**: http://localhost:3200
- **Qdrant Dashboard**: http://localhost:6333/dashboard

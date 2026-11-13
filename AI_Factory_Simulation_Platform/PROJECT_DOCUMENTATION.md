# AI_Factory_Simulation_Platform - Technical Documentation

## 1. Project Overview & Business Goal

**AI Factory Simulation Platform**

**Business Goal:** AI-powered platform providing intelligent automation and processing using 19 integrated AI/ML technologies.

---

## 2. Architecture Diagram

```
+-------------------------------------------------------------------+
|                    API Gateway / Load Balancer                      |
|              Auth - Rate Limit - Routing                            |
+----------------------------------+--------------------------------+
                                   |
                   +---------------+---------------+
                   v                               v
+---------------------+                   +---------------------+
|  Microservices      |                   |  Infrastructure      |
|  API Endpoints      |                   |  Databases - Cache   |
|  Business Logic     |                   |  Message Queue       |
+---------------------+                   +---------------------+
```

---

## 3. Technology Stack & Tool Functionality

| Technology | Functionality |
|-----------|---------------|
| ChromaDB | Lightweight vector database |
| MCP | Model Context Protocol for tool execution |
| FastAPI | High-performance Python API framework |
| Redis | In-memory caching and pub/sub |
| MQTT | IoT device telemetry |
| React | UI component library |
| LangChain | LLM orchestration and chain composition |
| LangGraph | Stateful multi-step agent workflows |
| Qdrant | Vector similarity search |
| Python | Core application logic and API development |
| PostgreSQL | Relational data persistence |
| Neo4j | Graph database for relationships |
| PyTorch | Deep learning framework |


---

## 4. Main Components

### Application Components
- **FastAPI Application** - Main API server
- **AI Processing Engine** - Core intelligence layer
- **Data Storage Layer** - Database and cache services

### Core Application Entry Point
```python
"""AI_Factory_Simulation_Platform - FastAPI application powered by AI Stack Core."""

import sys
from pathlib import Path

_shared_dir = Path(__file__).resolve().parent.parent / "shared"
if str(_shared_dir) not in sys.path:
    sys.path.insert(0, str(_shared_dir.parent))

from shared.ai_stack_core.api.main_router import create_base_app, register_common_health, run_app
from domain_routes import router as domain_router

project_name = "AI_Factory_Simulation_Platform"
api_prefix = "/api/v1/ai-factory-simulation-platform"

app = create_base_app(project_name, version="1.0.0")
register_common_health(app, project_name)
app.include_router(domain_router, prefix=api_prefix, tags=["domain"])


if __name__ == "__main__":
    run_app(app, host="0.0.0.0", port=8072)
```

---

### Key Functions

**src/main.py**: health, create_model, run_simulation, get_sim_status, get_sim_results, optimize_simulation, design_experiment, list_scenarios, validate_model

**domain_routes.py**: optimize_production, inspect_quality, predict_maintenance, plan_inventory, simulate_process, list_features

**src/core_tech.py**: j, __aenter__, __aexit__, get, get_claude_status, claude_complete, get_premium_available, get_active_model, llm_complete, _local_llm, search_web, _fallback, get_embedding, execute_agent, multi_agent_orchestrate, mcp_execute, langgraph_run, vector_query, rag_query, mem_store, mem_recall, kg_query, agi_reason, llm_endpoint, claude_endpoint, dynamic_workflow_run, robotics_command, quantum_compute, dt_simulate, edge_infer

**shared_link.py**: _setup


---


---

## 5. API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/v1/ai-factory-simulation-platform/optimize/production | Production line optimization and scheduling |
| POST | /api/v1/ai-factory-simulation-platform/inspect/quality | AI-powered quality inspection |
| POST | /api/v1/ai-factory-simulation-platform/predict/maintenance | Predictive maintenance for industrial equipment |
| POST | /api/v1/ai-factory-simulation-platform/plan/inventory | Inventory optimization and demand planning |
| POST | /api/v1/ai-factory-simulation-platform/simulate/process | Manufacturing process simulation |
| GET | /api/v1/ai-factory-simulation-platform/features | Return all available endpoints and capabilities for this service. |


---

## 6. Build & Deploy Process

### Prerequisites
- Python 3.11+
- Docker Desktop (for containerized deployment)

### Local Development
```powershell
# Setup
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Run
uvicorn main:app --reload --port 8000
```

### Docker Deployment
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```bash
# Build and run
docker build -t ai_factory_simulation_platform .
docker run -p 8000:8000 ai_factory_simulation_platform
```

### Production Checklist
- [ ] Configure environment variables
- [ ] Enable SSL/TLS
- [ ] Set up monitoring (Prometheus/Grafana)
- [ ] Configure health checks
- [ ] Enable structured logging
- [ ] Deploy behind reverse proxy

---

## 7. Testing Steps

### Unit Tests
```python
import pytest
from httpx import AsyncClient, ASGITransport
from main import app

@pytest.mark.asyncio
async def test_health():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "healthy"
```

### Integration Tests
```bash
# Run all tests
pytest tests/ -v --cov=src --cov-report=term-missing

# Performance test
locust -f tests/locustfile.py --headless -u 100 -r 10
```

### Test Categories
| Test Type | Tool | Frequency |
|-----------|------|-----------|
| Unit | pytest | Every commit |
| Integration | pytest + docker | Every PR |
| API | httpx | Every PR |
| Performance | locust | Nightly |
| Security | bandit | Weekly |

---

## 8. Business Goals to Test

| Business Goal | Test Scenario | Success Criteria |
|---------------|---------------|------------------|
| Service Availability | Health endpoint check | 99.9% uptime |
| API Reliability | 1000 concurrent requests | < 1% error rate |
| Data Accuracy | Validate response quality | Output matches schema |
| Scalability | Ramp traffic 10x | < 5% error rate |
| Security | Unauthorized access attempt | All rejected with 401/403 |

---

## 9. Monitoring & Observability

- **Metrics:** Prometheus /metrics endpoint
- **Health:** GET /health - Service status and dependencies
- **Logs:** Structured JSON logging with correlation IDs
- **Tracing:** OpenTelemetry distributed tracing

---

*Documentation generated for AI_Factory_Simulation_Platform*

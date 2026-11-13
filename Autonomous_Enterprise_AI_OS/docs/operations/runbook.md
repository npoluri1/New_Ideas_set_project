# AI OS Operations Runbook

## Startup Sequence

1. **Infrastructure first**: PostgreSQL → Redis → Kafka → Qdrant
2. **AI OS Core**: Starts kernel; waits for infra dependencies
3. **Enterprise Services**: Identity → Workflow → Billing → Tenant → Integration
4. **API Gateway**: Last to start; configures routes
5. **Observability**: Prometheus → Grafana → Tempo → OTEL Collector
6. **Verification**: Check `/health` on all services

## Health Checks

```bash
# Core kernel health
curl http://localhost:8000/health

# Kernel deep status
curl http://localhost:8000/kernel/status

# Spring Boot health
curl http://localhost:8081/actuator/health
curl http://localhost:8082/actuator/health
```

## Common Operations

### Scale Agent Pool
```bash
# Docker Compose
docker-compose up -d --scale ai-os-core=5

# Kubernetes
kubectl scale deployment ai-os-core --replicas=5 -n aios-core
```

### Drain and Restart an Agent
```bash
# Terminate via API
curl -X DELETE http://localhost:8000/api/v1/os/agents/agent-id

# New agent auto-spawns if tasks are queued
```

### View DLQ
```bash
docker-compose exec kafka kafka-console-consumer \
  --bootstrap-server localhost:9092 \
  --topic dlq.events \
  --from-beginning
```

### Replay Events
```bash
docker-compose exec kafka kafka-console-consumer \
  --bootstrap-server localhost:9092 \
  --topic event.store \
  --group replay-group \
  --from-beginning
```

## Troubleshooting

| Symptom | Check | Resolution |
|---------|-------|------------|
| Agents not spawning | Kafka connectivity | `docker-compose logs ai-os-core` |
| Tasks queued but not executing | Redis connectivity | `redis-cli ping` |
| Slow agent responses | Resource constraints | `kubectl top pods -n aios-core` |
| Governance blocks everything | Policy misconfig | Check governance audit logs |
| High DLQ count | Downstream API failures | Check integration service logs |
| Memory leak | Agent memory growth | Restart agent via API |
| Kafka consumer lag | Consumer group offset | `kafka-consumer-groups --describe` |

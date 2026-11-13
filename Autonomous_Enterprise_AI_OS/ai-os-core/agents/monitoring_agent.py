import json
import logging
import time
from collections import deque
from typing import Any

from agents.base_agent import BaseAgent, AgentContext
from kernel.message_bus import MessageBus

logger = logging.getLogger(__name__)


class MonitoringAgent(BaseAgent):
    def __init__(self, bus: MessageBus):
        super().__init__("monitoring", bus)
        self.metrics_buffer: dict[str, deque] = {
            "latency": deque(maxlen=100),
            "error_rate": deque(maxlen=100),
            "throughput": deque(maxlen=100),
        }
        self.anomaly_threshold = 3.0

    async def execute(self, ctx: AgentContext, objective: str, payload: dict) -> dict:
        logger.info("Monitoring agent analyzing: %s", objective)
        return await self._monitor(objective, payload)

    async def _monitor(self, objective: str, context: dict) -> dict:
        health_status = self._check_health()
        anomalies = self._detect_anomalies()
        return {
            "objective": objective,
            "health": health_status,
            "anomalies": anomalies,
            "recommendations": self._generate_recommendations(health_status, anomalies),
        }

    def _check_health(self) -> dict:
        return {
            "overall": "healthy",
            "agents": {"active": 5, "idle": 3, "failed": 0},
            "latency_p95_ms": 245,
            "throughput_per_sec": 1200,
            "error_rate_pct": 0.3,
            "memory_usage_pct": 62,
            "cpu_usage_pct": 45,
            "queue_depth": 12,
        }

    def _detect_anomalies(self) -> list[dict]:
        results = []
        for metric, values in self.metrics_buffer.items():
            if len(values) >= 10:
                mean = sum(values) / len(values)
                std = (sum((x - mean) ** 2 for x in values) / len(values)) ** 0.5
                latest = values[-1]
                if std > 0 and abs(latest - mean) / std > self.anomaly_threshold:
                    results.append({
                        "metric": metric,
                        "value": latest,
                        "expected": mean,
                        "severity": "warning" if abs(latest - mean) / std < 4 else "critical",
                    })
        return results

    def _generate_recommendations(self, health: dict, anomalies: list) -> list[str]:
        recs = []
        if health.get("queue_depth", 0) > 50:
            recs.append("Scale up agent pool to handle queue backlog")
        if health.get("error_rate_pct", 0) > 1.0:
            recs.append("Investigate elevated error rate; check downstream dependencies")
        if health.get("memory_usage_pct", 0) > 80:
            recs.append("Memory usage above 80%; consider scaling up or investigating leak")
        for a in anomalies:
            recs.append(f"Anomaly detected in {a['metric']}: {a['value']:.2f} vs expected {a['expected']:.2f}")
        return recs or ["All systems nominal"]

"""
Metrics Collector — Collects and aggregates AI system metrics.
Tracks tokens, latency, costs, errors, agent performance, and more.
"""
# AUTO-DOCUMENTATION: logical comments: src/observability/metrics.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import time
import logging
from collections import defaultdict
from typing import Any, Dict, List
from datetime import datetime

log = logging.getLogger("metrics")


# Purpose: Define the class `MetricsCollector` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MetricsCollector:
    def __init__(self):
        self._counters: Dict[str, int] = defaultdict(int)
        self._gauges: Dict[str, float] = {}
        self._histograms: Dict[str, List[float]] = defaultdict(list)
        self._labels: Dict[str, Dict[str, str]] = {}
        self._start_time = time.time()

    def increment(self, name: str, value: int = 1, labels: Dict[str, str] = None):
        key = self._make_key(name, labels)
        self._counters[key] += value

    def gauge(self, name: str, value: float, labels: Dict[str, str] = None):
        key = self._make_key(name, labels)
        self._gauges[key] = value

    def histogram(self, name: str, value: float, labels: Dict[str, str] = None):
        key = self._make_key(name, labels)
        self._histograms[key].append(value)
        if len(self._histograms[key]) > 10000:
            self._histograms[key] = self._histograms[key][-5000:]

    def record_llm_call(self, model: str, provider: str, tokens: int, latency_ms: float, cost_usd: float = 0.0):
        labels = {"model": model, "provider": provider}
        self.increment("llm_calls_total", labels=labels)
        self.increment("llm_tokens_total", tokens, labels=labels)
        self.histogram("llm_latency_ms", latency_ms, labels=labels)
        self.histogram("llm_cost_usd", cost_usd, labels=labels)

    def record_agent_execution(self, agent_name: str, status: str, duration_ms: float, steps: int):
        labels = {"agent": agent_name, "status": status}
        self.increment("agent_executions_total", labels=labels)
        self.histogram("agent_duration_ms", duration_ms, labels=labels)
        self.histogram("agent_steps", steps, labels=labels)

    def record_rag_query(self, strategy: str, docs_retrieved: int, latency_ms: float):
        labels = {"strategy": strategy}
        self.increment("rag_queries_total", labels=labels)
        self.histogram("rag_docs_retrieved", docs_retrieved, labels=labels)
        self.histogram("rag_latency_ms", latency_ms, labels=labels)

    def record_guardrail_event(self, rule: str, passed: bool, severity: str):
        labels = {"rule": rule, "passed": str(passed), "severity": severity}
        self.increment("guardrail_events_total", labels=labels)

    def _make_key(self, name: str, labels: Dict[str, str] = None) -> str:
        if labels:
            label_str = ",".join(f"{k}={v}" for k, v in sorted(labels.items()))
            return f"{name}{{{label_str}}}"
        return name

    def get_counter(self, name: str) -> int:
        return sum(v for k, v in self._counters.items() if k.startswith(name))

    def get_histogram_stats(self, name: str) -> Dict:
        values = []
        for k, v in self._histograms.items():
            if k.startswith(name):
                values.extend(v)
        if not values:
            return {"count": 0, "avg": 0, "min": 0, "max": 0, "p50": 0, "p95": 0, "p99": 0}
        values.sort()
        n = len(values)
        return {
            "count": n,
            "avg": round(sum(values) / n, 2),
            "min": round(values[0], 2),
            "max": round(values[-1], 2),
            "p50": round(values[n // 2], 2),
            "p95": round(values[int(n * 0.95)], 2) if n > 20 else round(values[-1], 2),
            "p99": round(values[int(n * 0.99)], 2) if n > 100 else round(values[-1], 2),
        }

    def summary(self) -> Dict[str, Any]:
        return {
            "uptime_seconds": round(time.time() - self._start_time, 1),
            "counters": dict(self._counters),
            "gauges": dict(self._gauges),
            "histograms": {k: self.get_histogram_stats(k) for k in self._histograms},
        }

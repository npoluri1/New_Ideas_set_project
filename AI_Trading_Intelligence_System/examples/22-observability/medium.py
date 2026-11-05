# AUTO-DOCUMENTATION: logical comments: examples/22-observability/medium.py
# Purpose: A realistic observability slice: file-backed JSON logging with size
#          rotation, a labeled metrics registry (counters/gauges/histograms with
#          quantiles), a tracer that auto-correlates spans to latency histograms,
#          and a rule engine that turns metric snapshots into alerts.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import contextvars
import json
import logging
import os
import re
import time
import uuid
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

# Context propagation: the current trace_id follows the request across calls
# without being passed as an argument (contextvars, stdlib analogue of OpenTelemetry Context).
_current_trace: contextvars.ContextVar[str] = contextvars.ContextVar("current_trace", default="")


# Purpose: File-backed structured JSON logger with size-based rotation.
# Important: Rotation keeps a single log file from consuming unbounded disk;
#            banking retention rules then apply to the rotated archives.
class JsonFileLogger:
    def __init__(self, path: str, max_bytes: int = 65536):
        self.path = path
        self.max_bytes = max_bytes

    def write(self, level: str, message: str, extra: Optional[Dict[str, object]] = None) -> None:
        record = {"ts": time.time(), "level": level, "message": message, "trace_id": _current_trace.get()}
        if extra:
            record.update(extra)
        line = json.dumps(record, default=str)
        self._rotate_if_needed()
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    def _rotate_if_needed(self) -> None:
        if os.path.exists(self.path) and os.path.getsize(self.path) >= self.max_bytes:
            os.replace(self.path, self.path + f".{int(time.time())}.rotated")


# Purpose: Labeled metrics registry. Labels are key-value dimensions rendered
#          into the metric name, mirroring Prometheus-style label vectors.
class MetricsRegistry:
    def __init__(self) -> None:
        self._counters: Dict[str, int] = {}
        self._gauges: Dict[str, float] = {}
        self._histograms: Dict[str, List[float]] = {}

    @staticmethod
    def _key(name: str, labels: Optional[Dict[str, str]] = None) -> str:
        if not labels:
            return name
        flat = ",".join(f"{k}={v}" for k, v in sorted(labels.items()))
        return f"{name}{{{flat}}}"

    def increment(self, name: str, value: int = 1, labels: Optional[Dict[str, str]] = None) -> None:
        key = self._key(name, labels)
        self._counters[key] = self._counters.get(key, 0) + value

    def gauge(self, name: str, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        self._gauges[self._key(name, labels)] = value

    def histogram(self, name: str, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        key = self._key(name, labels)
        bucket = self._histograms.setdefault(key, [])
        bucket.append(value)
        if len(bucket) > 10000:
            del bucket[:-5000]  # bound memory like src/observability/metrics.py

    def quantiles(self, values: List[float]) -> Dict[str, float]:
        if not values:
            return {"count": 0, "p50": 0.0, "p95": 0.0, "p99": 0.0, "avg": 0.0}
        values = sorted(values)
        n = len(values)
        return {
            "count": n,
            "p50": values[n // 2],
            "p95": values[min(int(n * 0.95), n - 1)],
            "p99": values[min(int(n * 0.99), n - 1)],
            "avg": round(sum(values) / n, 2),
        }

    def snapshot(self) -> Dict[str, object]:
        return {
            "counters": dict(self._counters),
            "gauges": dict(self._gauges),
            "histograms": {k: self.quantiles(v) for k, v in self._histograms.items()},
        }


# Purpose: Span lifecycle with automatic span->metric correlation on close.
# Important: Correlation is what lets an SRE pivot from a slow p95 into the
#            exact span that caused it (the alerts.yml HighRequestLatency_p95 rule).
class Tracer:
    def __init__(self, registry: MetricsRegistry):
        self.registry = registry
        self._spans: Dict[str, Dict[str, object]] = {}
        self._children: Dict[str, List[str]] = {}

    def start_span(self, name: str, service: str = "ai_system",
                   parent: Optional[str] = None, attributes: Optional[Dict[str, object]] = None) -> str:
        span_id = f"span_{uuid.uuid4().hex[:10]}"
        self._spans[span_id] = {"id": span_id, "name": name, "service": service,
                                "parent": parent, "start": time.perf_counter(),
                                "end": None, "status": "ok", "attributes": attributes or {}}
        self._children.setdefault(parent or "", []).append(span_id)
        return span_id

    def end_span(self, span_id: str, status: str = "ok") -> None:
        span = self._spans.get(span_id)
        if not span:
            return
        span["end"] = time.perf_counter()
        span["status"] = status
        duration_ms = (span["end"] - span["start"]) * 1000
        # Correlation: every closed span feeds a duration histogram keyed by name.
        self.registry.histogram("span_duration_ms", duration_ms, labels={"span": span["name"]})
        if status != "ok":
            self.registry.increment("span_failures_total", labels={"span": span["name"]})

    def tree(self, root: Optional[str] = None) -> List[Dict[str, object]]:
        return [self._spans[sid] for sid in self._children.get(root or "", [])]


# Purpose: Declarative alert rules evaluated against a metric snapshot.
# Important: Mirrors observability/alerts.yml semantics -- severity, expr-style
#            threshold, and a message a human can act on.
class AlertEngine:
    def __init__(self, rules: List[Dict[str, object]]):
        self.rules = rules

    def evaluate(self, snapshot: Dict[str, object]) -> List[Dict[str, object]]:
        fired: List[Dict[str, object]] = []
        for rule in self.rules:
            metric = str(rule["metric"])
            op = str(rule["op"])
            threshold = float(rule["threshold"])
            values = self._extract(snapshot, metric)
            for key, value in values.items():
                if self._compare(value, op, threshold):
                    fired.append({"rule": rule["name"], "severity": rule["severity"],
                                  "series": key, "value": value, "threshold": threshold})
        return fired

    @staticmethod
    def _extract(snapshot: Dict[str, object], metric: str) -> Dict[str, float]:
        hist = snapshot.get("histograms", {})
        out: Dict[str, float] = {}
        for key, q in hist.items():
            if key.startswith(metric):
                out[key] = float(q["p95"])
        return out

    @staticmethod
    def _compare(value: float, op: str, threshold: float) -> bool:
        return value > threshold if op == ">" else value < threshold


# Purpose: A simulated request pipeline -- RAG retrieval then LLM generation.
def handle_request(logger: JsonFileLogger, registry: MetricsRegistry, tracer: Tracer, question: str) -> str:
    token = _current_trace.set(f"trace_{uuid.uuid4().hex[:12]}")
    root = tracer.start_span("handle_request")
    start = time.perf_counter()
    try:
        retrieve = tracer.start_span("rag_retrieve", parent=root)
        time.sleep(0.004)
        tracer.end_span(retrieve)
        registry.increment("rag_queries_total")
        registry.histogram("rag_latency_ms", 4.2)

        generate = tracer.start_span("call_llm", parent=root)
        time.sleep(0.012)
        tracer.end_span(generate)
        registry.increment("llm_calls_total")
        registry.histogram("llm_latency_ms", 12.4)

        registry.increment("http_requests_total", labels={"route": "/chat"})
        registry.histogram("http_request_duration_ms", (time.perf_counter() - start) * 1000)
        logger.write("INFO", "request handled")
        return f"answer to: {question}"
    finally:
        tracer.end_span(root)
        _current_trace.reset(token)


def main() -> None:
    workdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".run_data")
    os.makedirs(workdir, exist_ok=True)
    log_path = os.path.join(workdir, "obs.log")
    snap_path = os.path.join(workdir, "metrics_snapshot.json")

    logger = JsonFileLogger(log_path)
    registry = MetricsRegistry()
    tracer = Tracer(registry)
    engine = AlertEngine([
        {"name": "llm_p95_high", "metric": "llm_latency_ms", "op": ">", "threshold": 10.0, "severity": "warning"},
        {"name": "http_p95_high", "metric": "http_request_duration_ms", "op": ">", "threshold": 800.0, "severity": "critical"},
    ])

    for _ in range(5):
        handle_request(logger, registry, tracer, "what is liquidity?")

    snapshot = registry.snapshot()
    with open(snap_path, "w", encoding="utf-8") as fh:
        json.dump(snapshot, fh, indent=2)

    alerts = engine.evaluate(snapshot)
    print("Metrics snapshot:", json.dumps(snapshot, indent=2))
    print("Alerts fired:", json.dumps(alerts, indent=2))
    print("JSON log file lines:", sum(1 for _ in open(log_path, encoding="utf-8")))
    print("Trace trees:", json.dumps(tracer.tree(), default=str, indent=2))


if __name__ == "__main__":
    main()

# AUTO-DOCUMENTATION: logical comments: examples/22-observability/simple.py
# Purpose: Minimal distributed tracing + metrics + structured JSON logging.
#          A Tracer builds a span tree (trace -> child spans), a MetricsRegistry
#          accumulates counters and histograms, and logs are emitted as JSON.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import json
import logging
import sys
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional


# Purpose: Structured JSON formatter so every log line is machine-parseable.
# Important: Downstream tooling (ELK, Loki, CloudWatch Logs Insights) requires
#            a stable schema; changing keys breaks dashboards and alerts.
class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return json.dumps({
            "ts": time.time(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "trace_id": getattr(record, "trace_id", ""),
            "span_id": getattr(record, "span_id", ""),
        })


@dataclass
class Span:
    """One unit of work inside a trace with a parent-child relationship."""
    span_id: str
    trace_id: str
    name: str
    parent_span_id: Optional[str] = None
    start_ns: float = field(default_factory=time.perf_counter_ns)
    end_ns: Optional[float] = None
    status: str = "ok"
    attributes: Dict[str, object] = field(default_factory=dict)

    @property
    def duration_ms(self) -> float:
        return (self.end_ns - self.start_ns) / 1e6 if self.end_ns else 0.0


# Purpose: Build and close the span hierarchy for a request.
# Important: Mirrors src/observability/tracing.py Tracer -- a span that is never
#            closed leaks and never contributes to latency histograms.
class Tracer:
    def __init__(self) -> None:
        self._spans: Dict[str, Span] = {}
        self._traces: Dict[str, List[str]] = {}

    def start_trace(self, name: str, attributes: Optional[Dict[str, object]] = None) -> str:
        trace_id = f"trace_{uuid.uuid4().hex[:12]}"
        self.start_span(trace_id, name, parent_span_id=None, attributes=attributes)
        return trace_id

    def start_span(self, trace_id: str, name: str, parent_span_id: Optional[str] = None,
                   attributes: Optional[Dict[str, object]] = None) -> str:
        span_id = f"span_{uuid.uuid4().hex[:10]}"
        self._spans[span_id] = Span(span_id, trace_id, name, parent_span_id,
                                    attributes=attributes or {})
        self._traces.setdefault(trace_id, []).append(span_id)
        return span_id

    def end_span(self, span_id: str, status: str = "ok") -> None:
        span = self._spans.get(span_id)
        if span:
            span.end_ns = time.perf_counter_ns()
            span.status = status

    def get_trace(self, trace_id: str) -> List[Span]:
        return [self._spans[sid] for sid in self._traces.get(trace_id, [])]


# Purpose: Plain-accumulator metrics: counters only ever increase; histograms
#          keep raw samples so quantiles are computed on snapshot.
class MetricsRegistry:
    def __init__(self) -> None:
        self._counters: Dict[str, int] = {}
        self._histograms: Dict[str, List[float]] = {}

    def increment(self, name: str, value: int = 1) -> None:
        self._counters[name] = self._counters.get(name, 0) + value

    def histogram(self, name: str, value: float) -> None:
        self._histograms.setdefault(name, []).append(value)

    def snapshot(self) -> Dict[str, object]:
        out: Dict[str, object] = {"counters": dict(self._counters)}
        hist: Dict[str, object] = {}
        for name, values in self._histograms.items():
            values.sort()
            hist[name] = {
                "count": len(values),
                "p50": values[len(values) // 2],
                "p95": values[min(int(len(values) * 0.95), len(values) - 1)],
                "avg": round(sum(values) / len(values), 2),
            }
        out["histograms"] = hist
        return out


# Purpose: Simulated LLM call that both produces spans and feeds metrics.
def call_llm(tracer: Tracer, registry: MetricsRegistry, trace_id: str, tokens: int) -> str:
    span_id = tracer.start_span(trace_id, "call_llm", attributes={"model": "claude"})
    start = time.perf_counter()
    time.sleep(0.005)
    latency_ms = (time.perf_counter() - start) * 1000
    tracer.end_span(span_id)
    registry.increment("llm_calls_total")
    registry.increment("llm_tokens_total", tokens)
    registry.histogram("llm_latency_ms", latency_ms)
    return "Paris is the capital of France."


def main() -> None:
    logger = logging.getLogger("obs")
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    tracer = Tracer()
    registry = MetricsRegistry()
    trace_id = tracer.start_trace("handle_question", attributes={"user_id": "user_1"})
    logger.info("request started", extra={"trace_id": trace_id})
    answer = call_llm(tracer, registry, trace_id, tokens=120)
    logger.info("response ready", extra={"trace_id": trace_id})
    tracer.end_span(trace_id)

    for span in tracer.get_trace(trace_id):
        logger.info("span closed", extra={"trace_id": trace_id, "span_id": span.span_id})
        print(f"  span {span.name}: {span.duration_ms:.2f}ms status={span.status}")
    print("Answer:", answer)
    print("Metrics snapshot:", json.dumps(registry.snapshot(), indent=2))


if __name__ == "__main__":
    main()

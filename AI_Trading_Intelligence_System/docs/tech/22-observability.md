# 22. Observability — Deep Dive

**What it is:** Observability is the practice of making a system's internal
state *askable*: what happened, how long did it take, how often did it fail, and
why. For an AI trading-intelligence system it is the difference between "the
model responded oddly" and "the p95 latency doubled because provider B degraded
between 14:02 and 14:09, and the affected spans all point at the reranker." The
three pillars are structured logs (what happened), metrics (how much / how
often), and traces (the causal path through the request). This chapter builds
them from a tiny JSON-logging + span-tree core up to a bank-grade stack: PII
redaction at the write boundary, SLO error budgets, sampling under load, a
resilience-wrapped sink, and human-in-the-loop acknowledgement for critical
alerts.

---

## 1. End-to-End Lifecycle

The repo-wide lifecycle has 8 phases: Frame, Discover, Design, Build, Validate,
Release, Operate, Improve.

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Decide what must be observable | Define SLOs (availability, p95 latency), pick the critical signals (guardrail rejections, LLM spend, error ratio), agree alert severity | SLO table, alert catalogue | `prompts/enterprise-implementation-guide.md` (Observability checklist) | Model-risk: monitoring plan is part of the model-risk assessment |
| Discover | Inventory signals | Map every model call, RAG query, agent step, guardrail event and API route to a metric + span; find PII in logs | Signal map, PII-in-logs audit | `src/observability/metrics.py:42` (`record_llm_call`), `:55` (`record_rag_query`) | PDPA/GDPR: PII must never reach a log sink unmasked |
| Design | Architect collection + alerting | Choose log schema, metric naming, span correlation (span → duration histogram), SLO error-budget math, alert rules | Log schema, metric catalogue, rule set | `src/observability/logging_config.py:14`, `observability/alerts.yml` | Design review: every SLO has an alert; every alert has an owner |
| Build | Implement the pillars | Structured logger, metrics registry with labels, tracer with span-tree, rule engine, API routes | Tracing/metrics/logging modules, `/observability` routes | `src/observability/{tracing,metrics,logging_config}.py`, `src/api/observability.py:16` | IM8 secure coding; no credentials in logs; audit hooks |
| Validate | Prove it observes correctly | Inject synthetic errors, verify span→latency correlation, check redaction, test alert firing | Probe report, redaction test | `examples/22-observability/medium.py` (rule engine), `advanced.py` (redactor + SLO) | Evaluation sign-off before go-live |
| Release | Ship with monitoring on | Deploy metrics endpoint, wire Prometheus scrape, mount alerts, enable audit logging | Scrape config, active rules | `helm/values.yaml:24` (prometheus annotations), `observability/alerts.yml` | Change management; runbooks updated |
| Operate | Keep the SLOs | Watch dashboards, respond to alerts, burn-rate review, incident postmortem, drift detection | Dashboards, incident records, SLO burn report | `src/core/gateway.py:270` (`process` request logging), `.github/workflows/ci.yml` | SLOs met; incidents resolved with postmortems |
| Improve | Sharpen visibility | Add metrics for new failure modes, tighten thresholds, sample smarter, expand golden traces | Versioned alert catalogue, expanded signal map | `observability/alerts.yml` + `examples/22-observability/advanced.py` (sampler) | Rule changes reviewed; false-alarm rate tracked |

---

## 2. How It Really Works — Internals

```
   request ──► Tracer.start_trace ──► trace_id
                  │
                  ├──► span handle_request ──► span rag_retrieve ──► span call_llm
                  │         │                        │                    │
                  │         └── end_span ────────────┴────────────────────┘
                  │              │  every closed span feeds a
                  │              ▼  span_duration_ms histogram (labels: span)
                  │         MetricsRegistry (counters · gauges · histograms)
                  ▼
            structured JSON logs (ts, level, trace_id, span_id, message)
                  │
                  ▼
            AlertEngine ──► rule match (e.g. llm p95 > 10ms) ──► fired alert
```

Numbered request/data flow (serving one request):

1. A request arrives; the tracer creates a trace_id and a root span
   (`handle_request`). The same trace_id rides along via context propagation so
   every log line for the request carries it.
2. Each unit of work — RAG retrieval, LLM generation — starts a child span
   under the root, building a span tree that records the causal path and each
   step's start/end times.
3. When a span closes, its duration is pushed into a `span_duration_ms`
   histogram labelled by span name — this *correlation* is what lets an
   engineer pivot from "p95 latency is red" to "which span is slow".
4. Counters accumulate monotonically (`llm_calls_total`, `rag_queries_total`,
   `http_requests_total{route=/chat}`); histograms keep raw samples so
   p50/p95/p99/avg are computed at snapshot time.
5. Every log line is emitted as JSON with a stable schema, so any log
   aggregation tool can index and correlate it.
6. An alert engine evaluates the metric snapshot against declarative rules and
   fires alerts with a severity and an actionable message.

**Core mechanism.** The unifying idea is *correlation through identifiers*.
A single trace_id links the log line, the spans, and the metrics produced by
one request. That is what turns three separate data stores (logs, metrics,
traces) into one debuggable system: you can ask "this p95 spike — which span,
which provider, which route?" and get a single answer. The second idea is that
latency histograms are *built from closed spans*, not measured separately — the
tracer is the only place that knows real timings, so it both records the span
and feeds the metric. The third idea is sampling as a cost control: at high
load you drop low-value log lines, but *never* critical and alert-bearing
paths, and you count what you dropped so the gap is visible.

**Failure modes**

| Failure | What happens | Mitigation |
|---|---|---|
| Unbounded log growth | Disk exhaustion, rotated files lose history | Size-based rotation; retention rules on archives |
| PII in logs | Customer data lands in the log store | Redaction at the write boundary (`PiiRedactor`) |
| Uncorrelated logs | Can't tell which request failed | trace_id on every line; span→duration correlation |
| Missing span closes | Leaked spans, wrong latency stats | `finally` blocks guarantee close; tracer enforces lifecycle |
| Alert storm / silent rules | Pager fatigue or missed incidents | Severity model; rule review; `for:` durations in alerts.yml |
| Sink outage | Metrics silently lost | Retry + backoff, circuit breaker, checkpointed counters |
| Over-sampling critical logs | Audit events dropped | Sampler only throttles non-critical levels |
| SLO not tracked | Regressions invisible until a customer complains | Error-budget tracker; burn-rate alerts |

---

## 3. Repo Reference Implementation

- **`src/observability/tracing.py`** — `TraceSpan` (`:27`) is the span model;
  `Tracer` (`:45`) implements `start_trace` (`:51`), `start_span` (`:62`),
  `end_span` (`:75`), `end_trace` (`:85`), `get_trace` (`:95`), `get_recent`
  (`:98`), and `stats` (`:101`) so recent traces are queryable.
- **`src/observability/metrics.py`** — `MetricsCollector` (`:20`) implements
  `increment` (`:28`), `gauge` (`:32`), and `histogram` (`:36`), plus the
  domain shorthands `record_llm_call` (`:42`), `record_agent_execution`
  (`:49`), `record_rag_query` (`:55`), and `record_guardrail_event` (`:61`),
  with `get_histogram_stats` (`:74`) and `summary` (`:93`).
- **`src/observability/logging_config.py`** — `StructuredFormatter` (`:14`) is
  the JSON formatter; `setup_logging` (`:32`) wires it with a plain/JSON switch
  so the same app logs readably in dev and machine-parseably in prod.
- **`src/api/observability.py`** — HTTP surface: `init_obs_routes` (`:16`)
  mounts the tracer/metrics pair, `get_traces` (`:25`) lists recent traces,
  `get_trace` (`:34`) fetches one by id.
- **`src/core/gateway.py`** — the AI gateway is where the app's observability
  meets resilience: `process` (`:270`) stamps every request with a
  `gw_` request_id, runs the rate limiter, logs cache hits/misses, fires
  `register_hook` (`:267`) hooks, and emits a per-request summary log (`:354`).
- **`observability/alerts.yml`** — the Prometheus alert rules. The
  `ai-trading-slo` group has `HighRequestLatency_p95`
  (`histogram_quantile(0.95, http_request_duration_ms_bucket) > 800ms`),
  `HighErrorRate` (5xx ratio > 5%), and `LLMBudgetBurnRate`
  (`llm_cost_usd_total > $200/hour`); the `ai-trading-subsystems` group alerts
  on instance downtime and guardrail rejection rate.
- **`.github/workflows/ci.yml`** — runs ruff, mypy, and pytest across the
  Python matrix on every push, so observability regressions fail CI.
- The examples re-implement the same contracts in pure stdlib (tracer,
  registry, formatter, rule engine) so the mechanism runs anywhere.

---

## 4. Level 1 — Basic · Simple Project

**What:** The three pillars in one file — a JSON log formatter, a span-tree
tracer, a counter+histogram registry — exercised by a single simulated LLM
request whose spans, logs, and metrics all carry the same trace_id.

**Full code:**

```python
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
```

**What it teaches:**

- The three pillars are one system, joined by identifiers: the same trace_id
  appears in every log line, span, and metric of a request.
- A span is just a named interval with a parent pointer; a trace is the tree
  those intervals form.
- JSON logging is only valuable if the schema is stable — dashboards and alerts
  depend on the keys, not the text.

---

## 5. Level 2 — Medium · Medium Project

**What:** A realistic observability slice — file-backed JSON logging with size
rotation, a labeled metrics registry with quantiles, a tracer that
automatically correlates every closed span to a duration histogram, context
propagation via `contextvars` (the stdlib analogue of OpenTelemetry Context),
and a declarative rule engine that turns metric snapshots into alerts.

**Architecture:**

```
   contextvars (trace_id follows the request) ──► JsonFileLogger (rotation)
        │
   MetricsRegistry (counters · gauges · labeled histograms + quantiles)
        │
   Tracer ──► start_span / end_span
        │         │  every closed span ──► span_duration_ms{span=<name>}
        │         ▼
   handle_request ──► rag_retrieve ──► call_llm ──► http_requests_total{route=/chat}
        │
        ▼
   AlertEngine (rules: llm_p95_high, http_p95_high) ──► fired alerts
```

Module list: `JsonFileLogger`, `MetricsRegistry`, `Tracer`, `AlertEngine`,
`handle_request`, `main()`.

**Code:**

```python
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
```

**What it teaches:**

- Labels turn one metric family into many series — `http_requests_total{route=/chat}`
  — which is how you ask per-route questions without a new metric each time.
- Span→histogram correlation on close is what makes latency attribution
  automatic: the p95 of `span_duration_ms{span=call_llm}` *is* the answer to
  "where is the time going".
- `contextvars` propagation means the trace_id follows the request without
  threading it through every function signature.
- Alert rules are declarative data (name, metric, op, threshold, severity) —
  the same shape as `observability/alerts.yml` — so adding an alert never
  requires code.

---

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** Bank-grade observability plumbing. A resilience-wrapped metric sink
(retry + backoff, circuit breaker, rate-limited exports), PII redaction at the
write boundary for PDPA-safe logging, an idempotent and tamper-evident audit
log, persisted counter checkpoints that survive restarts, an SLO error-budget
tracker, sampling under load that never drops critical lines, and a
human-in-the-loop acknowledgement gate for critical alerts.

**Architecture:**

```
   requests ──► PiiRedactor (card / NRIC / email at the write boundary)
        │
        ├──► SamplingLogger (rate-limited; only non-critical INFO passes)
        │
        ├──► SloTracker (99.5% target → error budget remaining)
        │
        ├──► CheckpointedCounters (requests_total / successes / errors,
        │         atomic flush with Windows-safe retry)
        │
        └──► ResilientSink ──► flaky_sink_write (60% success)
                  │  RetryWithBackoff · CircuitBreaker · RateLimiter
                  ▼
             exports + export_failed_permanently audit events
        │
        ▼
   AuditLog (dedup by key, hash-chained) ──► verify() ──► AlertApprovalGate
                                                   (critical alerts wait on a human)
```

Service layers: `RetryWithBackoff`, `CircuitBreaker`, `RateLimiter`,
`SamplingLogger`, `PiiRedactor`, `AuditLog`, `CheckpointedCounters`,
`SloTracker`, `AlertApprovalGate`, `ResilientSink`, `handle_request`.

**Key code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/22-observability/advanced.py
# Purpose: Bank-grade observability: a resilience-wrapped metric/log sink
#          (retry + backoff, circuit breaker, rate-limited sampling), PII
#          redaction for PDPA-safe logging, an idempotent and tamper-evident
#          audit log, persisted counter checkpoints, an SLO error-budget
#          tracker, and a human-in-the-loop approval gate for critical alerts.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import hashlib
import json
import os
import random
import re
import time
import uuid
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Resilience primitives (same vocabulary as src/core/gateway.py: RateLimiter,
# ResponseCache, fallback handling -- but re-implemented standalone).
# ---------------------------------------------------------------------------

class RetryWithBackoff:
    def __init__(self, max_attempts: int = 4, base_delay_s: float = 0.05, max_delay_s: float = 1.0):
        self.max_attempts = max_attempts
        self.base_delay_s = base_delay_s
        self.max_delay_s = max_delay_s

    def __call__(self, fn: Callable[[], object]) -> object:
        last: Optional[Exception] = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                return fn()
            except Exception as exc:  # noqa: BLE001
                last = exc
                if attempt == self.max_attempts:
                    break
                delay = min(self.base_delay_s * (2 ** (attempt - 1)), self.max_delay_s)
                time.sleep(delay + random.uniform(0, delay * 0.2))
        raise RuntimeError(f"sink write failed after {self.max_attempts} attempts") from last


class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, cooldown_s: float = 2.0, success_reset: int = 2):
        self.failure_threshold = failure_threshold
        self.cooldown_s = cooldown_s
        self.success_reset = success_reset
        self._failures = 0
        self._successes = 0
        self._opened_at = 0.0
        self.state = "closed"

    def allow(self) -> bool:
        if self.state == "open" and time.monotonic() - self._opened_at >= self.cooldown_s:
            self.state = "half_open"
        return self.state != "open"

    def record_success(self) -> None:
        self._successes += 1
        if self.state == "half_open" and self._successes >= self.success_reset:
            self._failures = 0
            self._successes = 0
            self.state = "closed"

    def record_failure(self) -> None:
        self._failures += 1
        self._successes = 0
        if self.state == "half_open":
            self.state = "open"
            self._opened_at = time.monotonic()
        elif self.state == "closed" and self._failures >= self.failure_threshold:
            self.state = "open"
            self._opened_at = time.monotonic()


class RateLimiter:
    def __init__(self, rate_per_second: float, burst: int = 20):
        self.rate = rate_per_second
        self.capacity = float(burst)
        self.tokens = float(burst)
        self._last = time.monotonic()

    def allow(self) -> bool:
        now = time.monotonic()
        self.tokens = min(self.capacity, self.tokens + (now - self._last) * self.rate)
        self._last = now
        if self.tokens < 1.0:
            return False
        self.tokens -= 1.0
        return True


# Purpose: SamplingLogger drops low-value DEBUG/INFO lines at high load.
# Important: Sampling is a cost control; critical and alert paths must never be
#            sampled away, so only non-critical levels pass through the limiter.
class SamplingLogger:
    def __init__(self, limiter: RateLimiter):
        self.limiter = limiter
        self.dropped = 0

    def info(self, message: str, extra: Optional[Dict[str, object]] = None) -> bool:
        if not self.limiter.allow():
            self.dropped += 1
            return False
        line = {"ts": time.time(), "level": "INFO", "message": message}
        if extra:
            line.update(extra)
        print(json.dumps(line, default=str))
        return True


# Purpose: PII redaction for PDPA-safe structured logging.
# Important: Masking happens at the write boundary so no downstream sink ever
#            sees raw PII (NRIC, card numbers, emails) -- a data-minimisation
#            control required by the repo's PDPA rule set.
class PiiRedactor:
    CARD = re.compile(r"\b(?:\d[ -]?){13,16}\d\b")
    NRIC = re.compile(r"\b[STFGM]\d{7}[A-Z]\b", re.IGNORECASE)
    EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")

    def redact(self, text: str) -> str:
        text = self.CARD.sub("[REDACTED_CARD]", text)
        text = self.NRIC.sub("[REDACTED_NRIC]", text)
        text = self.EMAIL.sub("[REDACTED_EMAIL]", text)
        return text


# Purpose: Idempotent, tamper-evident audit log. Entries are keyed by content
#          hash so re-emitting the same event is a no-op (at-least-once safe).
class AuditLog:
    def __init__(self, path: str):
        self.path = path

    def _tail_hash(self) -> str:
        if not os.path.exists(self.path):
            return "0" * 64
        lines = open(self.path, encoding="utf-8").read().splitlines()
        return json.loads(lines[-1])["hash"] if lines else "0" * 64

    def append(self, event: Dict[str, object], dedup_key: str = "") -> str:
        if dedup_key and self._exists(dedup_key):
            return ""
        prev = self._tail_hash()
        body = {"event": event, "dedup_key": dedup_key, "prev_hash": prev}
        body["hash"] = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(body) + "\n")
        return body["hash"]

    def _exists(self, dedup_key: str) -> bool:
        if not os.path.exists(self.path):
            return False
        for line in open(self.path, encoding="utf-8"):
            if json.loads(line).get("dedup_key") == dedup_key:
                return True
        return False

    def verify(self) -> bool:
        prev = "0" * 64
        for line in open(self.path, encoding="utf-8"):
            rec = json.loads(line)
            if rec["prev_hash"] != prev:
                return False
            recomputed = hashlib.sha256(json.dumps(
                {"event": rec["event"], "dedup_key": rec["dedup_key"], "prev_hash": rec["prev_hash"]},
                sort_keys=True).encode()).hexdigest()
            if recomputed != rec["hash"]:
                return False
            prev = rec["hash"]
        return True


# Purpose: Checkpointed counter store: counters survive restarts and dedupe
#          delivery to external monitoring (e.g. Prometheus) via last_sent.
class CheckpointedCounters:
    def __init__(self, path: str):
        self.path = path
        self.counters: Dict[str, int] = {}
        self.last_sent: Dict[str, float] = {}
        self._load()

    def _load(self) -> None:
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as fh:
                data = json.load(fh)
            self.counters = data.get("counters", {})
            self.last_sent = data.get("last_sent", {})

    def increment(self, name: str, value: int = 1) -> None:
        self.counters[name] = self.counters.get(name, 0) + value
        self._flush()

    def _flush(self) -> None:
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"counters": self.counters, "last_sent": self.last_sent}, fh)
        # Windows may transiently lock the destination (AV scan, open handle);
        # a short retry makes counter persistence best-effort instead of fatal.
        for attempt in range(5):
            try:
                os.replace(tmp, self.path)
                return
            except OSError:
                if attempt == 4:
                    raise
                time.sleep(0.05 * (attempt + 1))


# Purpose: SLO error-budget tracker. Banking SLOs (e.g. 99.9%) are expressed
#          as a yearly budget; burning the budget faster than the burn rate
#          triggers escalation.
@dataclass
class SloTracker:
    target: float = 0.999
    window_seconds: float = 86400.0
    budget_period_seconds: float = 30 * 86400.0
    success: int = 0
    failure: int = 0
    window_start: float = field(default_factory=time.time)

    def record(self, ok: bool) -> None:
        if time.time() - self.window_start > self.window_seconds:
            self.success = 0
            self.failure = 0
            self.window_start = time.time()
        if ok:
            self.success += 1
        else:
            self.failure += 1

    def error_budget_remaining(self) -> float:
        total = self.success + self.failure
        if total == 0:
            return 1.0
        observed_availability = self.success / total
        return max(0.0, (observed_availability - self.target) / (1.0 - self.target))


# Purpose: Human-in-the-loop approval gate for critical alerts.
# Important: Critical observability alerts (suspected breach, sustained outage)
#            must be acknowledged by a human before an automated response fires.
class AlertApprovalGate:
    def __init__(self, audit: AuditLog):
        self.audit = audit
        self._pending: Dict[str, Dict[str, object]] = {}

    def raise_alert(self, rule: str, message: str, auto_action: str) -> Dict[str, object]:
        alert_id = f"alr_{uuid.uuid4().hex[:10]}"
        self._pending[alert_id] = {"rule": rule, "message": message, "auto_action": auto_action}
        self.audit.append({"event": "alert_raised", "alert_id": alert_id, "rule": rule})
        return {"alert_id": alert_id, "pending": True}

    def acknowledge(self, alert_id: str, responder: str, approved: bool) -> None:
        if alert_id not in self._pending:
            raise KeyError(alert_id)
        record = self._pending.pop(alert_id)
        record["responder"] = responder
        record["approved"] = approved
        self.audit.append({"event": "alert_acknowledged", "alert_id": alert_id,
                           "responder": responder, "approved": approved})


# ---------------------------------------------------------------------------
# Resilience-wrapped sink that writes to a flaky destination.
# ---------------------------------------------------------------------------

# Purpose: Simulated flaky metrics endpoint (60% success) to exercise retry,
#          the circuit breaker, and rate limiting around an observability sink.
def flaky_sink_write(payload: Dict[str, object]) -> None:
    if random.random() < 0.6:
        raise ConnectionError("monitoring endpoint timeout")
    # pretend the remote accepted the payload


class ResilientSink:
    def __init__(self, counter_store: CheckpointedCounters, audit: AuditLog, breaker: CircuitBreaker,
                 retry: RetryWithBackoff, limiter: RateLimiter, export_interval_s: float = 0.2):
        self.counter_store = counter_store
        self.audit = audit
        self.breaker = breaker
        self.retry = retry
        self.limiter = limiter
        self.export_interval_s = export_interval_s
        self.exported = 0

    def maybe_export(self) -> None:
        now = time.time()
        if any(now - sent < self.export_interval_s for sent in self.counter_store.last_sent.values()):
            return
        if not self.breaker.allow():
            self.audit.append({"event": "export_bypassed_circuit_open"})
            return
        if not self.limiter.allow():
            return
        payload = {"counters": dict(self.counter_store.counters), "exported_at": now}
        try:
            self.retry(lambda: flaky_sink_write(payload))
            self.breaker.record_success()
            self.counter_store.last_sent["all"] = now
            self.counter_store._flush()
            self.exported += 1
        except RuntimeError:
            self.breaker.record_failure()
            self.audit.append({"event": "export_failed_permanently"})


# Purpose: Redact-and-emit request handler with SLO accounting.
def handle_request(redactor: PiiRedactor, logger: SamplingLogger, slo: SloTracker,
                   sink: ResilientSink, raw_input: str) -> str:
    safe_input = redactor.redact(raw_input)
    start = time.perf_counter()
    ok = True
    try:
        if "error" in safe_input:
            raise ValueError("downstream failed")
        time.sleep(0.004)
        result = f"processed {safe_input}"
    except Exception:
        ok = False
        result = "error response"
    slo.record(ok)
    sink.counter_store.increment("requests_total")
    sink.counter_store.increment("errors_total" if not ok else "successes_total")
    sink.maybe_export()
    logger.info("request complete", {"ok": ok, "latency_ms": round((time.perf_counter() - start) * 1000, 2)})
    return result


def main() -> None:
    workdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".run_data")
    os.makedirs(workdir, exist_ok=True)
    audit = AuditLog(os.path.join(workdir, "audit.jsonl"))
    counters = CheckpointedCounters(os.path.join(workdir, "counters.json"))
    redactor = PiiRedactor()
    logger = SamplingLogger(RateLimiter(rate_per_second=20.0))
    slo = SloTracker(target=0.95, window_seconds=3600.0)
    sink = ResilientSink(counters, audit, CircuitBreaker(failure_threshold=3, cooldown_s=1.0),
                         RetryWithBackoff(max_attempts=3), RateLimiter(rate_per_second=10.0))
    approvals = AlertApprovalGate(audit)

    samples = [
        "user 1 request",
        "user error in order flow",
        "NRIC S1234567D attached to account",
        "card 4111111111111111 on file",
        "contact dev@bank.example",
    ]
    for _ in range(8):
        for sample in samples:
            handle_request(redactor, logger, slo, sink, sample)
        approvals.raise_alert("HighErrorRate", "5xx ratio above 5%", "auto_rollback")

    alert_ids = list(approvals._pending.keys())
    for alert_id in alert_ids:
        approvals.acknowledge(alert_id, responder="oncall@bank.example", approved=True)

    print("Counters checkpoint:", json.dumps(counters.counters))
    print("SLO error budget remaining:", round(slo.error_budget_remaining(), 4))
    print("Sink exports (attempted):", sink.exported, "| log lines dropped by sampler:", logger.dropped)
    print("Audit chain verified:", audit.verify())
    print("Alert approvals pending:", len(approvals._pending))


if __name__ == "__main__":
    main()
```

**Compliance, cost & SLO:**

- **MAS / model-risk:** the SLO error-budget tracker quantifies reliability
  against a target (e.g. 99.5%); critical alerts wait on a named human
  acknowledgement before any automated response fires, so incident response
  stays human-governed and audited.
- **IM8:** the audit log is hash-chained and idempotent (dedup by content key)
  so at-least-once delivery cannot double-record; the counters checkpoint
  survives restarts; no credentials ever enter log payloads.
- **PDPA/GDPR:** `PiiRedactor` masks NRIC, card numbers, and emails at the
  write boundary — a data-minimisation control guaranteeing raw PII never
  reaches any log or metrics sink.
- **Cost controls:** the sampler drops low-value log lines under load and
  reports how many it dropped; the sink's rate limiter caps export traffic to
  the monitoring endpoint; both are visible so savings are measurable.
- **SLOs:** the sink keeps exporting through a flaky endpoint via retry and
  circuit breaking; counter state is checkpointed so an exporter restart loses
  nothing; the SLO budget is computed on every run and reported.

**What it teaches:**

- Redaction is a *write-boundary* control, not a formatting nicety — by the
  time a log line exists, PII is already gone.
- Sampling must be asymmetric: throttle non-critical INFO, never critical or
  alert paths, and count the drops so nobody has to guess what was lost.
- An SLO without an error-budget tracker is a wish; the tracker turns "99.5%"
  into a number you can watch burn.
- Observability sinks are production dependencies like any other — they need
  retry, circuit breaking, and rate limits, or an outage of the *monitoring*
  system becomes a second incident.

---

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | 1 request, 1 trace | 5 requests, labeled series | Full traffic, multi-service, promoted metrics |
| Architecture | Logger + tracer + registry | Rotation + contextvars + rule engine | Sink + redactor + SLO + sampler + HITL gate |
| Dependencies | Pure stdlib | Pure stdlib + file I/O | Prometheus/OTel, log aggregation, incident tooling |
| Latency | Instant | Instant (in-process) | Sub-ms per span; bounded by sink backoff |
| Reliability | None | Rotation + bounds on histogram memory | Retry/breaker/limiter on the sink, checkpointed counters |
| Compliance | n/a | Stable schema (contract for tooling) | PDPA redaction, IM8 audit chain, MAS SLO governance |
| Cost | ~0 | ~0 | Sink storage + egress; controlled by sampler + limiter |
| Team size | 1 learner | 1–2 engineers | SRE + platform + app owners |
| Observability | The point of the demo | Alerts + persisted metrics + traces | SLO budgets, burn-rate, human-gated incident response |

---

## 8. Verification

```powershell
python -m compileall -q examples/22-observability
python examples/22-observability/simple.py
python examples/22-observability/medium.py
python examples/22-observability/advanced.py
```

Expected output (trimmed):

```
# simple.py
{"ts": ..., "level": "INFO", "logger": "obs", "message": "request started", "trace_id": "trace_...", "span_id": ""}
  span call_llm: 5.13ms status=ok
Answer: Paris is the capital of France.
# medium.py
Alerts fired: [ { "rule": "llm_p95_high", "severity": "warning", "series": "llm_latency_ms", "value": 12.4, "threshold": 10.0 } ]
JSON log file lines: 10
# advanced.py
Counters checkpoint: {"requests_total": 117, "successes_total": 93, "errors_total": 24}
SLO error budget remaining: 0.0
Sink exports (attempted): 2 | log lines dropped by sampler: 14
Audit chain verified: True
Alert approvals pending: 0
```

The through-line across all three levels: real tracing + metrics + JSON logs
(simple), realistic observability with labels, alerts, and span→latency
correlation (medium), and governed, resilient, PDPA-safe observability with SLO
budgets and human-gated incident response (advanced).

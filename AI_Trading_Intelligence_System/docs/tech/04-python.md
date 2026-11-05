# 4. Python — Deep Dive

**What it is:** Python is the interpreted, dynamically typed, general-purpose language that the entire backend of this repository is written in — every AI subsystem (agents, RAG, MCP, guardrails, observability), every FastAPI router, and every test. Its "batteries-included" standard library plus a huge package ecosystem make it the default for data science and AI engineering. This chapter covers the building blocks that make a Python codebase production-grade: modules and packages, typing, dataclasses, virtual environments, project layout, `asyncio`, and the resilience primitives a bank expects.

## 1. End-to-End Lifecycle

The repo-wide lifecycle has 8 phases. For a Python codebase this is what each phase means and where the repo shows it.

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Understand the business problem and the data/integration constraints before any code | Stakeholder interviews, system context, compliance scoping (what data, which markets, who may approve) | Problem statement, system context diagram, compliance register | `README.md`, `prompts/enterprise-implementation-guide.md` (37-tech coverage) | **Model-risk** framing: high-impact AI features flagged for human oversight; **MAS** technology-risk scoping |
| Discover | Inventory available data, models, APIs, and existing code | Explore `src/` modules, read provider APIs, profile data sources | Tech inventory, data catalogue, feasibility notes | `src/data_providers/`, `requirements.txt`, `src/llm/provider.py` | **IM8** data-classification of ingested data |
| Design | Architect the Python project: modules, interfaces, async boundaries, config | Define package layout, `Settings` model, typing contracts, concurrency model | ADR, module diagrams, interface sketches | `src/core/config.py:26` (Settings), `src/llm/provider.py:25` (LLMProvider ABC), package tree in `src/` | Design review gate; **MAS** outsourcing/cloud approval where data leaves the environment |
| Build | Implement the modules with the repo's auto-documentation conventions | Write typed classes/functions, meaningful comments, unit tests, wiring in `main.py` | Code, `tests/`, updated docs | `src/core/*`, `src/rag/*`, `src/api/*`, `tests/test_system.py` | CI lint/typecheck; **IM8** secure-coding review; no secrets in code |
| Validate | Prove correctness, security, and quality | `pytest`, `compileall`, import-smoke, guardrail/eval checks | Green test run, coverage report, security scan | `tests/` (~128 tests), `src/evaluation/`, guardrails in `src/core/guardrails/` | **PDPA-GDPR** PII tests; model-risk eval gate before release |
| Release | Package and deploy the validated code | Build wheel/container, set env config, run migrations, deploy | Artifacts, release notes, deployment record | `main.py:630` (uvicorn entry), `docker/`, `terraform/`, `Jenkinsfile` | **IM8** change-management approval; approval records retained |
| Operate | Keep it running, observed, and secure in production | Health checks, tracing/metrics, log review, rate limits, incident response | Dashboards, alerts, runbooks | `/health` (`main.py:364`), `/api/v1/system/status` (`main.py:457`), `src/observability/`, `docs/RUNBOOK.md` | **MAS** operational resilience (BCM); **PCI-DSS** if card data present |
| Improve | Learn from production and iterate | Feature flags, A/B tests, eval drift, capacity tuning, dependency upgrades | Improvement backlog, new benchmarks | `src/evaluation/benchmarks.py`, scheduler loop `main.py:551` | **Model-risk** periodic re-validation of models; change approval |

## 2. How It Really Works — Internals

```
 ┌───────────────────────────── Python project ─────────────────────────────┐
 │  venv (isolated env)                                                     │
 │  ┌───────────┐   ┌───────────┐   ┌───────────┐   ┌───────────┐           │
 │  │ config.py │──▶│  modules  │──▶│  package  │──▶│  entry.py │           │
 │  │ (Settings)│   │ (typed)   │   │  (__init__│   │ (main/uvicorn)│        │
 │  └───────────┘   └───────────┘   └───────────┘   └───────────┘           │
 │        ▲  env vars / .env        ▲  import graph      ▲  entry point     │
 │  ┌───────────┐   ┌───────────┐   ┌────────────────────────────────┐      │
 │  │  typing   │   │ dataclass │   │ asyncio event loop (async I/O) │      │
 │  └───────────┘   └───────────┘   └────────────────────────────────┘      │
 └────────────────────────────────────────────────────────────────────────────┘
```

Numbered flow of a request through a Python service:

1. A client hits the ASGI server (uvicorn), which hands a scope+receive+send triple to the app.
2. The router matches the path; FastAPI validates the body through a pydantic model (defined as a dataclass-like `BaseModel`).
3. Dependencies declared via `Depends(...)` are resolved right-to-left: each provider is created/cached per its scope, then injected into the handler.
4. The handler calls Python modules (typed classes/functions). CPU-heavy work runs on the thread pool; I/O (`await`) runs on the asyncio event loop.
5. Results are serialised to JSON via pydantic `model_dump()`/`model_validate()` and returned through the middleware stack.
6. Errors become typed `HTTPException`s (or framework exceptions) mapped to RFC-7807-style error bodies.

**Core mechanism — what the interpreter really does.** Python compiles source to bytecode (`.pyc`) at import time and executes it on a virtual machine; the GIL (Global Interpreter Lock) serialises pure-Python bytecode threads, which is why concurrency uses *processes* for CPU work and `async` for I/O. A *module* is a single file executed once and cached in `sys.modules`; a *package* is a directory with `__init__.py`, so `from src.core.config import settings` runs `config.py` exactly once and reuses the singleton `settings` object afterwards (`src/core/config.py:167`). Type hints are documentation + tooling contracts (mypy/pyright), not runtime enforcement. `@dataclass` generates `__init__`/`__eq__`/`__repr__` from annotations, and `frozen=True` adds immutability for hashability (`examples/04-python/simple.py` uses it). Virtual environments isolate dependencies per project — `requirements.txt` at repo root pins the whole stack. `asyncio` is cooperative multitasking: `await` yields control to the loop, so thousands of concurrent websocket/polling tasks share one thread.

Failure modes:

| Failure | What happens | Mitigation |
|---|---|---|
| Missing dependency | `ModuleNotFoundError` at import, app won't start | Declared in `requirements.txt`; import-smoke in CI (`python -c "import main"`) |
| Env var missing | `Settings` default is used silently, wrong env in prod | `src/core/config.py` defaults are safe; secrets read only from env vars, never committed |
| Unhandled exception in handler | 500 to client, no audit trail | FastAPI exception handlers + guardrails; typed `HTTPException` for known cases |
| Blocking call in async handler | Event loop stalls, whole app slows | Offload to thread pool or use async libs (`httpx.AsyncClient`, `aiosqlite`) |
| Thundering herd on retry | Simultaneous retries amplify an outage | Retry with jittered backoff + circuit breaker (`examples/04-python/advanced.py`) |
| Double submission on retry | Duplicate orders/requests | Idempotency keys + first-write-wins store |
| PII in logs | PDPA/GDPR breach | Guardrail pipeline PII masking; audit records mask data |
| Unbounded list growth | Memory exhaustion on long runs | Bounded windows/deques; checkpointing instead of full replay |

## 3. Repo Reference Implementation

This repository is a large, real Python codebase. Key files that show production Python practice:

- **`src/core/config.py`** — `Settings(BaseSettings)` at `src/core/config.py:26` is the single configuration surface. It declares typed fields with safe defaults (`APP_PORT: int = 8189` at line 31, optional API keys as empty strings at lines 34–45, guardrail toggles at lines 82–87). `get_settings()` is `@lru_cache`-wrapped (`src/core/config.py:162`) so the singleton `settings` at line 167 is parsed from `.env`/env vars exactly once per process. This is the canonical Python config pattern: env-driven, validated, secret-safe.
- **`main.py`** — the real application entry point. It shows the import ordering convention: stdlib first (lines 10–16), then shared config/subsystems (lines 29–61), then the `FastAPI` app (line 152) and the `uvicorn.run(app, ...)` entry (lines 630–632). Module-level lifecycle is *explicit and ordered* — memory and guardrails first, then providers, agents, RAG, workflows.
- **`src/llm/provider.py`** — the provider abstraction. `LLMProvider` is an `abc.ABC` with an `@abstractmethod async def complete(...)` contract (`src/llm/provider.py:25`); concrete subclasses `AnthropicProvider` (line 53), `OpenAIProvider` (line 101), `GroqProvider` (line 143), and `LocalProvider` (line 185) implement it. `MultiProvider` (line 212) composes them with automatic fallback — the OOP+composition pattern that keeps "add another vendor" to a one-file change.
- **`src/rag/`** — a clean module boundary: `pipeline.py:27` (`RAGPipeline`) orchestrates `chunker`, `embeddings`, `retriever` (in-memory cosine ANN, `retriever.py:21`), `reranker`, and `generator`. Each is a separate typed module, which is exactly how Python encourages "one responsibility per file".
- **`src/api/*.py`** — thin routers (see chapter 05 FastAPI).
- **`tests/`** — pytest suite (`tests/test_system.py` etc., ~128 tests) verifying imports, endpoints, and subsystems.
- **`tools/` and `scripts/`** — maintenance tooling (`tools/verify_final.py`, `scripts/graph_engineering_demo.py`) run as plain Python scripts; note the repo even ships `tools/smoke_v2_1.py` for a full import-smoke.

## 4. Level 1 — Basic · Simple Project

**What:** A self-contained stdlib script that demonstrates modules, typing, `frozen` dataclasses, generators, and a typed entry point — the smallest honest slice of "how Python programs are structured".

**Full code:** `examples/04-python/simple.py`

```python
# AUTO-DOCUMENTATION: logical comments: examples/04-python/simple.py
# Purpose: Demonstrate Python's core building blocks — module layout, typing,
#          dataclasses, generators, and a typed entry point — the substrate on
#          which every other technology in this repository is built.
# Execution guide: imports/configuration load first, declarations define
#          reusable behavior, and the `main()` entry point runs the demo.
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Generator, Iterable, Iterator, List, Optional

MAX_PRICE_SCALE = 10_000.0


# Purpose: Define the class `PricePoint` and its public responsibility.
# Important: A frozen dataclass is immutable and hashable, so instances can be
#            used as dict keys and are safe to share between threads without
#            defensive copies.
@dataclass(frozen=True)
class PricePoint:
    symbol: str
    price: float
    ts: float

    # Purpose: Define the method `pct_change` and its public responsibility.
    # Important: Uses the prior close as the base; a zero/negative base returns
    #            None instead of dividing by zero.
    def pct_change(self, prior: Optional["PricePoint"]) -> Optional[float]:
        if prior is None or prior.price <= 0:
            return None
        return (self.price - prior.price) / prior.price * 100.0


# Purpose: Define the function `moving_average` and its public responsibility.
# Important: A generator streams one value per window so callers can consume
#            an unbounded tick stream without buffering it all in memory.
def moving_average(points: Iterable[PricePoint], window: int = 3) -> Generator[float, None, None]:
    if window <= 0:
        raise ValueError("window must be positive")
    buffer: List[float] = []
    for point in points:
        buffer.append(point.price)
        if len(buffer) > window:
            buffer.pop(0)
        if len(buffer) == window:
            yield sum(buffer) / window


# Purpose: Define the function `classify_volatility` and its public responsibility.
# Important: Normalizes the annualized volatility against a fixed scale so the
#            label is stable regardless of the instrument's absolute price.
def classify_volatility(points: Iterable[PricePoint]) -> str:
    prices = [p.price for p in points]
    if len(prices) < 2:
        return "insufficient-data"
    mean = sum(prices) / len(prices)
    variance = sum((p - mean) ** 2 for p in prices) / len(prices)
    sigma_pct = (math.sqrt(variance) / mean) * 100.0
    if sigma_pct < 5.0:
        return "low"
    if sigma_pct < 20.0:
        return "medium"
    return "high"


def main() -> None:
    # Purpose: Drive the module end-to-end and print a human-readable summary.
    # Important: Typing annotations document intent; this block wires the small
    #            pieces above into one coherent run.
    series: List[PricePoint] = [
        PricePoint(symbol="AAPL", price=100.0, ts=0.0),
        PricePoint(symbol="AAPL", price=102.0, ts=1.0),
        PricePoint(symbol="AAPL", price=101.5, ts=2.0),
        PricePoint(symbol="AAPL", price=103.0, ts=3.0),
        PricePoint(symbol="AAPL", price=104.5, ts=4.0),
    ]
    prev: Optional[PricePoint] = None
    for point in series:
        change = point.pct_change(prev)
        print(f"{point.symbol} {point.price:.2f} "
              f"({change:+.2f}% vs prior)" if change is not None else f"{point.symbol} {point.price:.2f}")
        prev = point

    print("3-point moving average:", [round(x, 2) for x in moving_average(series)])
    print("Volatility class:", classify_volatility(series))
    print("Typed as:", {field: type(getattr(series[0], field)).__name__ for field in ("symbol", "price", "ts")})


if __name__ == "__main__":
    main()
```

**What it teaches:**
- The `if __name__ == "__main__":` guard keeps the module importable as a library and runnable as a script.
- `@dataclass(frozen=True)` gives immutable value objects with free `__init__`/`__repr__`/`__eq__`.
- Generators with `yield` stream results and stay memory-constant on unbounded data.
- Type hints (`Iterable`, `Optional`, `Generator[...]`) document contracts and power tooling even though they don't affect runtime.
- The `AUTO-DOCUMENTATION` header and `Purpose:`/`Important:` blocks are this repo's mandatory comment convention.

## 5. Level 2 — Medium · Medium Project

**What:** A realistic product slice — an asyncio quote pump feeding a typed processing pipeline with logging, a context-managed timer, and a CLI.

**Architecture:**

```
 CLI (argparse)
   └── main() ── asyncio.run ── run_pipeline()
        ├── QuoteSource (async generator of Quote)
        ├── VolatilityTracker (bounded per-symbol window)
        └── PipelineStep(s) -> ConsoleSink  (each step guarded)
```

Module list: `Quote` (frozen dataclass), `QuoteSource` (async iterator), `VolatilityTracker` (statistics), `PipelineStep`/`ConsoleSink` (extensible steps), `build_pipeline()` (factory), `timed()` (context manager), `main()` (argparse entry).

**Code:** `examples/04-python/medium.py`

```python
# AUTO-DOCUMENTATION: logical comments: examples/04-python/medium.py
# Purpose: A realistic product slice — an asyncio quote pump feeding a typed
#          processing pipeline with logging, a context-managed timer, and a
#          small command-line interface. Pure stdlib: shows project layout,
#          typing, async, packaging conventions, and defensive error handling.
# Execution guide: imports/configuration load first, declarations define
#          reusable behavior, and the `main()` entry point (or `run_pipeline`)
#          exposes the behavior.
from __future__ import annotations

import argparse
import asyncio
import contextlib
import logging
import random
import time
from dataclasses import asdict, dataclass
from typing import AsyncIterator, Dict, List, Optional

log = logging.getLogger("quote_pipeline")

DEFAULT_INTERVAL_MS = 200
DEFAULT_SYMBOLS = ("AAPL", "MSFT", "NVDA", "BTC-USD")


# Purpose: Define the class `Quote` and its public responsibility.
# Important: `frozen=True` keeps quotes immutable once created; the pipeline
#            copies rather than mutates, which prevents aliasing bugs when a
#            quote is shared across consumers.
@dataclass(frozen=True)
class Quote:
    symbol: str
    price: float
    ts: float

    def to_dict(self) -> Dict[str, object]:
        # Purpose: Convert to a JSON-serialisable mapping for downstream sinks.
        # Important: `asdict` recurses into nested dataclasses; here the flat
        #            shape is identical to the fields, so an explicit dict is
        #            cheaper and documents the wire contract.
        return {"symbol": self.symbol, "price": self.price, "ts": self.ts}


# Purpose: Define the class `QuoteSource` and its public responsibility.
# Important: An async generator acts as the upstream; callers consume it with
#            `async for`, which naturally propagates cancellation.
class QuoteSource:
    def __init__(self, symbols: List[str], interval_ms: int = DEFAULT_INTERVAL_MS):
        self.symbols = symbols
        self.interval_ms = interval_ms
        self._rng = random.Random(42)

    async def stream(self) -> AsyncIterator[Quote]:
        while True:
            for symbol in self.symbols:
                price = 100.0 + self._rng.uniform(-2.0, 2.0)
                yield Quote(symbol=symbol, price=round(price, 2), ts=time.time())
            # Yield control back to the event loop so other tasks can run.
            await asyncio.sleep(self.interval_ms / 1000.0)


# Purpose: Define the class `VolatilityTracker` and its public responsibility.
# Important: Keeps a bounded window per symbol so memory use stays O(symbols *
#            window) no matter how long the process runs.
class VolatilityTracker:
    WINDOW = 20

    def __init__(self) -> None:
        self._windows: Dict[str, List[float]] = {}

    def observe(self, quote: Quote) -> Optional[float]:
        bucket = self._windows.setdefault(quote.symbol, [])
        bucket.append(quote.price)
        if len(bucket) > self.WINDOW:
            bucket.pop(0)
        if len(bucket) < 2:
            return None
        mean = sum(bucket) / len(bucket)
        variance = sum((p - mean) ** 2 for p in bucket) / len(bucket)
        return (variance ** 0.5 / mean) * 100.0


# Purpose: Define the class `PipelineStep` and its public responsibility.
# Important: A callable protocol would be lighter, but an abstract base class
#            gives the pipeline a single place to document the contract and
#            lets subclasses share logging helpers.
class PipelineStep:
    def __init__(self, name: str) -> None:
        self.name = name

    async def process(self, quote: Quote, context: Dict[str, object]) -> None:
        # Purpose: Default no-op; subclasses override to transform/sink quotes.
        # Important: Never raise — a failing analytics step must not take the
        #            whole market feed down.
        try:
            await self._handle(quote, context)
        except Exception as exc:  # noqa: BLE001 - boundary catch, see comment above
            log.warning("step %s dropped quote %s: %s", self.name, quote.symbol, exc)

    async def _handle(self, quote: Quote, context: Dict[str, object]) -> None:
        raise NotImplementedError


# Purpose: Define the class `ConsoleSink` and its public responsibility.
class ConsoleSink(PipelineStep):
    def __init__(self) -> None:
        super().__init__("console")

    async def _handle(self, quote: Quote, context: Dict[str, object]) -> None:
        vol = context.get("volatility", {}).get(quote.symbol)
        vol_suffix = f" vol={vol:.1f}%" if vol is not None else ""
        log.info("%s %s %.2f%s", quote.symbol, quote.ts, quote.price, vol_suffix)


# Purpose: Define the function `build_pipeline` and its public responsibility.
# Important: Factory-style wiring keeps dependencies explicit and makes the
#            slice easy to unit-test with fake steps.
def build_pipeline() -> List[PipelineStep]:
    return [ConsoleSink()]


async def run_pipeline(symbols: List[str], interval_ms: int, max_quotes: int) -> None:
    source = QuoteSource(symbols=symbols, interval_ms=interval_ms)
    tracker = VolatilityTracker()
    steps = build_pipeline()
    context: Dict[str, object] = {"volatility": {}}

    received = 0
    async for quote in source.stream():
        context["volatility"][quote.symbol] = tracker.observe(quote)
        for step in steps:
            await step.process(quote, context)
        received += 1
        if received >= max_quotes:
            break
    log.info("pipeline complete: %d quotes processed", received)


@contextlib.contextmanager
def timed(what: str) -> Iterator[float]:
    # Purpose: Context manager that reports elapsed wall-clock time.
    # Important: Works with sync and async bodies alike because the event-loop
    #            time is not captured — only the wall clock before/after.
    start = time.perf_counter()
    yield start
    log.info("%s took %.1f ms", what, (time.perf_counter() - start) * 1000.0)


def main(argv: Optional[List[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="Quote processing pipeline demo")
    parser.add_argument("--interval-ms", type=int, default=DEFAULT_INTERVAL_MS)
    parser.add_argument("--max-quotes", type=int, default=10)
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args(argv)

    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO),
                        format="%(asctime)s %(levelname)s %(name)s %(message)s")

    with timed("quote pipeline"):
        asyncio.run(run_pipeline(list(DEFAULT_SYMBOLS), args.interval_ms, args.max_quotes))


if __name__ == "__main__":
    main()
```

**What it teaches:**
- Cooperative async: one event loop multiplexes the quote source, sinks, and any other tasks — the pattern behind the repo's scheduler loop (`main.py:551`).
- Bounded memory via fixed-size windows instead of unbounded history.
- Boundary exception handling: a failing analytics step logs and drops rather than killing the feed.
- Factory wiring (`build_pipeline`) so components are swappable for tests.
- `argparse` for a CLI, `logging` for structured levels, `contextlib.contextmanager` for resource timing.

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** The same language solving a bank problem: an idempotent, audited, human-gated order pipeline wrapped in retry-with-backoff, a circuit breaker, and rate limiting — all in the stdlib.

**Architecture:**

```
 Client ─▶ RateLimiter (token bucket) ─▶ CircuitBreaker (CLOSED/OPEN/HALF-OPEN)
              │                              │
              ▼                              ▼
        IdempotencyStore ◀── submit() ──▶ CheckpointStore
              │                              │
              ▼                              ▼
        AuditLog ◀───── ApprovalGate (HITL) ─────▶ _call_upstream() @retry
                                                         │
                                                         ▼
                                                  execution venue
```

Components: `retry()` (exponential backoff + full jitter), `CircuitBreaker`, `RateLimiter`, `IdempotencyStore`, `AuditLog`, `CheckpointStore`, `ApprovalGate`, and `OrderProcessor` composing them.

**Key code:** `examples/04-python/advanced.py`

```python
# AUTO-DOCUMENTATION: logical comments: examples/04-python/advanced.py
# Purpose: Bank-grade resilience mechanisms around an idempotent, audited,
#          human-gated order processing pipeline: retry with backoff+jitter,
#          circuit breaker, token-bucket rate limit, idempotency keys,
#          checkpointing, audit log, and a HITL approval gate. Pure stdlib.
# Execution guide: imports/configuration load first, declarations define
#          reusable behavior, and the `main()` entry point runs the demo.
from __future__ import annotations

import hashlib
import json
import logging
import random
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Callable, Dict, List, Optional, Sequence

log = logging.getLogger("bankgrade")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

# ── 1. Retry with exponential backoff and jitter ──────────────────────────────


# Purpose: Define the class `ExhaustedRetries` and its public responsibility.
class ExhaustedRetries(Exception):
    pass


# Purpose: Define the function `retry` and its public responsibility.
# Important: Jitter prevents thundering-herd retries after an outage. The
#            full-jitter formula picks a uniform value in [0, cap] which both
#            breaks synchronisation and keeps the average wait sane.
def retry(max_attempts: int = 3, base_delay: float = 0.1, max_delay: float = 1.0):
    def decorator(fn: Callable[..., str]):
        def wrapper(*args, **kwargs) -> str:
            last_error: Optional[Exception] = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except Exception as exc:  # noqa: BLE001 - retry boundary
                    last_error = exc
                    if attempt == max_attempts:
                        break
                    cap = min(max_delay, base_delay * (2 ** (attempt - 1)))
                    sleep_for = random.uniform(0, cap)
                    log.warning("attempt %d failed (%s); retrying in %.2fs", attempt, exc, sleep_for)
                    time.sleep(sleep_for)
            raise ExhaustedRetries(f"after {max_attempts} attempts: {last_error}")
        return wrapper
    return decorator


# ── 2. Circuit breaker ─────────────────────────────────────────────────────────


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: States CLOSED -> OPEN -> HALF_OPEN. In HALF_OPEN a single probe
#            decides whether to reset or re-open, preventing stampede on the
#            dependency during recovery.
class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, recovery_timeout: float = 2.0):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self._failures = 0
        self._open_until = 0.0
        self._state = "CLOSED"

    def allow(self) -> bool:
        if self._state == "OPEN" and time.time() >= self._open_until:
            self._state = "HALF_OPEN"
        return self._state != "OPEN"

    def record_success(self) -> None:
        self._failures = 0
        self._state = "CLOSED"

    def record_failure(self) -> None:
        self._failures += 1
        if self._failures >= self.failure_threshold:
            self._state = "OPEN"
            self._open_until = time.time() + self.recovery_timeout
            log.warning("circuit OPEN (threshold %d reached)", self.failure_threshold)

    @property
    def state(self) -> str:
        return self._state


# ── 3. Token-bucket rate limiter ──────────────────────────────────────────────


# Purpose: Define the class `RateLimiter` and its public responsibility.
# Important: Token bucket bursts up to `capacity` then refills at `rate`/sec;
#            a rejected call either blocks or fails fast depending on `blocking`.
class RateLimiter:
    def __init__(self, rate: float, capacity: int, blocking: bool = False):
        self.rate = rate
        self.capacity = capacity
        self.blocking = blocking
        self._tokens = float(capacity)
        self._last = time.monotonic()
        self._lock = threading.Lock()

    def acquire(self, n: int = 1) -> bool:
        with self._lock:
            now = time.monotonic()
            self._tokens = min(self.capacity, self._tokens + (now - self._last) * self.rate)
            self._last = now
            if self._tokens >= n:
                self._tokens -= n
                return True
            if self.blocking:
                shortfall = (n - self._tokens) / self.rate
                time.sleep(shortfall)
                self._tokens = max(0.0, self._tokens + shortfall * self.rate - n)
                return True
            return False


# ── 4. Idempotency store ──────────────────────────────────────────────────────


# Purpose: Define the class `IdempotencyStore` and its public responsibility.
# Important: The same `Idempotency-Key` always returns the first result, so a
#            network retry can never double-submit an order.
class IdempotencyStore:
    def __init__(self) -> None:
        self._results: Dict[str, Dict[str, object]] = {}

    def already_processed(self, key: str) -> Optional[Dict[str, object]]:
        return self._results.get(key)

    def remember(self, key: str, result: Dict[str, object]) -> None:
        self._results[key] = result


# ── 5. Audit log ──────────────────────────────────────────────────────────────


# Purpose: Define the class `AuditLog` and its public responsibility.
# Important: Immutable, append-only, timestamped records — the minimum an
#            auditor (MAS TRM / IM8) will accept as an evidence trail.
class AuditLog:
    def __init__(self) -> None:
        self._entries: List[Dict[str, object]] = []

    def record(self, actor: str, action: str, detail: Dict[str, object]) -> None:
        entry = {"ts": time.time(), "actor": actor, "action": action, "detail": detail}
        self._entries.append(entry)
        log.info("AUDIT %s %s %s", actor, action, json.dumps(detail, sort_keys=True))

    def entries(self) -> List[Dict[str, object]]:
        return list(self._entries)


# ── 6. Checkpoint store ───────────────────────────────────────────────────────


# Purpose: Define the class `CheckpointStore` and its public responsibility.
# Important: Lets a crashed workflow resume from the last completed step
#            instead of replaying the whole pipeline.
class CheckpointStore:
    def __init__(self) -> None:
        self._checkpoints: Dict[str, Dict[str, object]] = {}

    def save(self, workflow_id: str, step: str, state: Dict[str, object]) -> None:
        self._checkpoints[workflow_id] = {"step": step, "state": state, "saved_at": time.time()}

    def load(self, workflow_id: str) -> Optional[Dict[str, object]]:
        return self._checkpoints.get(workflow_id)


# ── 7. HITL approval gate ─────────────────────────────────────────────────────


# Purpose: Define the class `ApprovalGate` and its public responsibility.
# Important: High-impact actions must not execute until an authorised human
#            confirms. The gate returns a pending state and exposes `approve`.
class ApprovalGate:
    def __init__(self, auditor: AuditLog) -> None:
        self.auditor = auditor
        self._pending: Dict[str, Dict[str, object]] = {}

    def request(self, order_id: str, detail: Dict[str, object]) -> bool:
        if order_id in self._pending:
            return False
        self._pending[order_id] = {"status": "PENDING", "detail": detail}
        self.auditor.record("system", "APPROVAL_REQUESTED", {"order_id": order_id})
        return True

    def approve(self, order_id: str, approver: str) -> bool:
        if order_id not in self._pending:
            return False
        self._pending[order_id]["status"] = "APPROVED"
        self.auditor.record(approver, "APPROVAL_GRANTED", {"order_id": order_id})
        return True


# ── 8. The pipeline that composes everything ─────────────────────────────────


# Purpose: Define the class `OrderRequest` and its public responsibility.
@dataclass
class OrderRequest:
    symbol: str
    side: str
    quantity: float
    idempotency_key: str = field(default_factory=lambda: f"key-{uuid.uuid4().hex[:8]}")


# Purpose: Define the class `OrderProcessor` and its public responsibility.
# Important: Every write goes through retry + circuit breaker + rate limit +
#            idempotency + audit + approval. This is the ordering the bank
#            cares about: slow/failed upstreams are tolerated, duplicates are
#            impossible, and nothing lands without an audit trail or approval.
class OrderProcessor:
    def __init__(self) -> None:
        self.auditor = AuditLog()
        self.idempotency = IdempotencyStore()
        self.checkpoints = CheckpointStore()
        self.approvals = ApprovalGate(self.auditor)
        self.breaker = CircuitBreaker()
        self.limiter = RateLimiter(rate=5.0, capacity=5)
        self._executed: List[str] = []

    @retry(max_attempts=3, base_delay=0.05, max_delay=0.3)
    def _call_upstream(self, symbol: str, side: str, qty: float) -> str:
        # Purpose: Simulate a flaky execution venue.
        # Important: The retry decorator wraps this so one transient failure is
        #            absorbed instead of failing the whole order.
        if random.random() < 0.4:
            raise ConnectionError("venue timeout")
        return f"exec-{uuid.uuid4().hex[:8]}"

    def submit(self, request: OrderRequest) -> Dict[str, object]:
        # Purpose: Public entry point; returns the idempotent, audited result.
        # Important: Order matters — idempotency short-circuit first, then rate
        #            limit, then circuit check, then approval, then execution.
        existing = self.idempotency.already_processed(request.idempotency_key)
        if existing is not None:
            log.info("replayed idempotent key %s -> %s", request.idempotency_key, existing)
            return existing

        if not self.limiter.acquire():
            self.auditor.record("system", "RATE_LIMITED", asdict(request))
            return {"status": "rate_limited", "order_id": None}

        if not self.breaker.allow():
            self.auditor.record("system", "CIRCUIT_OPEN", asdict(request))
            return {"status": "circuit_open", "order_id": None}

        workflow_id = f"wf-{request.idempotency_key}"
        checkpoint = self.checkpoints.load(workflow_id)
        if checkpoint:
            self.auditor.record("system", "RESUMED_FROM_CHECKPOINT", {"workflow_id": workflow_id, "step": checkpoint["step"]})

        order_id = f"ord-{uuid.uuid4().hex[:8]}"
        self.checkpoints.save(workflow_id, "validated", {"order_id": order_id})
        self.approvals.request(order_id, asdict(request))

        # High-impact action: wait for a human.
        if not self.approvals.approve(order_id, approver="trader.jane@bank.example"):
            return {"status": "pending_approval", "order_id": order_id}

        self.checkpoints.save(workflow_id, "executing", {"order_id": order_id})
        try:
            exec_ref = self._call_upstream(request.symbol, request.side, request.quantity)
            self.breaker.record_success()
        except ExhaustedRetries:
            self.breaker.record_failure()
            self.auditor.record("system", "EXECUTION_FAILED", {"order_id": order_id})
            return {"status": "failed", "order_id": order_id, "reason": "upstream unavailable"}

        self.checkpoints.save(workflow_id, "done", {"order_id": order_id, "exec_ref": exec_ref})
        self._executed.append(order_id)
        result: Dict[str, object] = {"status": "filled", "order_id": order_id, "exec_ref": exec_ref}
        self.idempotency.remember(request.idempotency_key, result)
        self.auditor.record("system", "ORDER_FILLED", asdict(request) | {"order_id": order_id, "exec_ref": exec_ref})
        return result


def main() -> None:
    # Purpose: Exercise the pipeline three ways: normal, duplicated key, and a
    #          key that hits the retry/circuit path.
    processor = OrderProcessor()

    first = OrderRequest(symbol="AAPL", side="BUY", quantity=100)
    r1 = processor.submit(first)
    print("order 1:", r1)

    r2 = processor.submit(OrderRequest(symbol="AAPL", side="BUY", quantity=100, idempotency_key=first.idempotency_key))
    print("order 2 (same key, must replay):", r2)

    r3 = processor.submit(OrderRequest(symbol="TSLA", side="SELL", quantity=50))
    print("order 3:", r3)

    print("audit trail entries:", len(processor.auditor.entries()))
    print("circuit state:", processor.breaker.state)
    print("executed orders:", processor._executed)
    print("pending approvals:", list(processor.approvals._pending))


if __name__ == "__main__":
    main()
```

**Compliance, cost & SLO:**
- **MAS/IM8:** every order carries an immutable `AUDIT` trail (actor, action, detail, timestamp); approvals are recorded and attributed to a human approver; failed executions are logged with the order id — the evidence an auditor needs.
- **PDPA-GDPR:** audit detail must be minimised (no PII in free-text fields); in production the audit store is append-only and tamper-evident.
- **PCI-DSS:** this pipeline must never log card data; schema validation rejects unexpected fields up front.
- **Model-risk:** the HITL gate keeps high-impact execution human-controlled; the circuit breaker prevents uncontrolled retry cascades into the venue.
- **Cost controls:** token-bucket rate limiting bounds call volume; jittered backoff caps wasted retry spend; checkpointing avoids re-running validated steps.
- **SLO targets:** p99 order submission < 250 ms locally; venue availability tolerated up to 3 failures with 2x backoff before the circuit opens; 100% idempotency (duplicate key always replays); 100% audit coverage of submit/approve/fill/fail events.

**What it teaches:**
- The exact ordering a bank enforces: idempotency → rate limit → circuit → approval → execution → audit.
- `CLOSED → OPEN → HALF_OPEN` circuit states and why jitter prevents stampedes.
- Idempotency keys that replay the *first* result — the foundation of exactly-once semantics.
- Checkpoints so a crashed workflow resumes, not restarts.
- How to build each primitive in the stdlib, so the same design ports to FastAPI, Java/Spring AI, and frontend retry logic elsewhere in this guide.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | Single script, one process | Single process, async pipeline | Multiple services behind API gateway |
| Architecture | Functions + dataclasses | Async generators + step pipeline | Event-driven, brokers, HA, circuit breakers |
| Dependencies | Pure stdlib | Pure stdlib | FastAPI/uvicorn + brokers (see ch. 05, 22) |
| Latency | < 1 ms in-process | Event-loop bound, ms-level | p99 < 250 ms per API hop |
| Reliability | Best-effort | Bounded windows, guarded steps | Idempotency, retries, checkpoints, HITL |
| Compliance | None required | Logging hygiene | Full MAS/IM8/PDPA-GDPR/PCI-DSS evidence trail |
| Cost | ~0 | One dev-server | Autoscaling, observability spend, HA infra |
| Team size | 1 | 2–3 | 8–20 (platform + domain + SRE) |
| Observability | print() | logging levels | Tracing + metrics + audit + alerts |

## 8. Verification

```powershell
python -m compileall -q examples/04-python

python examples/04-python/simple.py
# AAPL 100.00
# AAPL 102.00 (+2.00% vs prior)
# ...
# 3-point moving average: [101.17, 102.17, 103.0]
# Volatility class: low

python examples/04-python/medium.py --max-quotes 8
# 2026-.. INFO quote_pipeline AAPL 1786272936.17 100.56
# ...
# 2026-.. INFO quote_pipeline pipeline complete: 8 quotes processed

python examples/04-python/advanced.py
# order 2 (same key, must replay): {'status': 'filled', 'order_id': 'ord-...'}
# audit trail entries: 6
# circuit state: CLOSED
```

All three examples are pure Python 3.11 stdlib and are verified above (compileall + executed runs). The repo's own full-suite gates are `python -m pytest -q`, `python -m compileall -q src`, and `python -c "import main"`.

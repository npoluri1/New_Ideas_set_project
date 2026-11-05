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

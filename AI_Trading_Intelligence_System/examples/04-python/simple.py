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

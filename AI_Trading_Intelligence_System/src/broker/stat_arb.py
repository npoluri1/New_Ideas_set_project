"""
Statistical arbitrage pairs scanner.

Implements the "pairs trading" prompt family:
  • Finds candidate pairs from the universe (same sector/asset type, both liquid)
  • Computes rolling correlation over the last 30 synthetic sessions
  • Models the spread as X - beta*Y (beta via simple OLS), z-scores it
  • Estimates mean-reversion half-life from an AR(1) fit
  • Ranks pairs by |z| * correlation quality and outputs entry/exit thresholds

Deterministic: series are hash-seeded like the rest of the broker simulation, so
tests and the UI see a stable tape within a day.
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/stat_arb.py
# Purpose: Cointegration-style pairs scanner used by /broker/statarb/pairs and the
# Live Signals page: correlation, z-score, half-life, entry/exit thresholds.
# Execution guide: series generation first, then OLS/half-life math, then scan_pairs().
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Tuple

from src.broker import universe
from src.broker.hashutil import hash32


# Purpose: Deterministic 30-session synthetic price series for one symbol, anchored to the
# live quote so the pair math lines up with everything else in the app.
def _series(symbol: str, n: int = 30) -> List[float]:
    inst = universe.instrument(symbol)
    base = inst["base"]
    h = hash32(symbol)
    day = datetime.now(timezone.utc).date()
    out = []
    price = base
    for i in range(n):
        h_i = hash32(f"{symbol}:{day.isoformat()}:{i}")
        drift = ((h % 17) - 8) / 5000.0
        noise = ((h_i % 2000) - 1000) / 10000.0
        price = max(base * 0.5, price * (1.0 + drift + noise))
        out.append(round(price, 4))
    return out


# Purpose: Pearson correlation of two equal-length series.
def _corr(a: List[float], b: List[float]) -> float:
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    va = math.sqrt(sum((x - ma) ** 2 for x in a))
    vb = math.sqrt(sum((y - mb) ** 2 for y in b))
    return cov / (va * vb) if va and vb else 0.0


# Purpose: OLS hedge ratio beta from spread = X - beta*Y.
def _beta(a: List[float], b: List[float]) -> float:
    n = len(a)
    mb = sum(b) / n
    ma = sum(a) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    var = sum((y - mb) ** 2 for y in b)
    return cov / var if var else 1.0


# Purpose: AR(1) half-life of mean reversion: hl = -ln(2)/ln(phi). Short half-life = faster reversion.
def _half_life(spread: List[float]) -> float:
    lag, curr = spread[:-1], spread[1:]
    phi = _beta(curr, lag)
    if phi <= 0 or phi >= 1:
        return 999.0
    return -math.log(2) / math.log(phi)


# Purpose: One pair's full stat-arb profile.
def _pair_profile(symA: str, symB: str) -> Dict[str, Any]:
    a, b = _series(symA), _series(symB)
    corr = _corr(a, b)
    beta = _beta(a, b)
    spread = [x - beta * y for x, y in zip(a, b)]
    mean = sum(spread) / len(spread)
    sd = math.sqrt(sum((s - mean) ** 2 for s in spread) / len(spread)) or 1e-9
    z = (spread[-1] - mean) / sd
    hl = _half_life(spread)

    entry_z, exit_z = 2.0, 0.5
    if z >= entry_z:
        signal = "SHORT A / LONG B"   # spread rich — fade it
    elif z <= -entry_z:
        signal = "LONG A / SHORT B"   # spread cheap — buy it
    else:
        signal = "NONE"

    return {
        "pair": f"{symA}/{symB}",
        "symbolA": symA, "symbolB": symB,
        "correlation": round(corr, 3),
        "beta": round(beta, 3),
        "zScore": round(z, 2),
        "halfLifeDays": round(hl, 1),
        "entryZ": entry_z, "exitZ": exit_z,
        "signal": signal,
        "quality": round(abs(corr) * min(1.0, abs(z) / 3.0), 3),
        "tradable": bool(abs(corr) >= 0.6 and 1.0 <= hl <= 30.0),
    }


# Purpose: Scan the universe for liquid same-sector pairs and rank by tradeability.
def scan_pairs(maxPairs: int = 12, minCorrelation: float = 0.6) -> Dict[str, Any]:
    started = datetime.now(timezone.utc)
    insts = universe.all_instruments()

    by_sector: Dict[str, List[Dict[str, Any]]] = {}
    for i in insts:
        if i.get("type") not in ("stock", "etf"):
            continue
        by_sector.setdefault(i.get("sector", "Other"), []).append(i)

    pairs: List[Dict[str, Any]] = []
    for sector, rows in by_sector.items():
        if len(rows) < 2:
            continue
        for x in range(len(rows)):
            for y in range(x + 1, len(rows)):
                symA, symB = rows[x]["symbol"], rows[y]["symbol"]
                prof = _pair_profile(symA, symB)
                prof["sector"] = sector
                if prof["correlation"] >= minCorrelation:
                    pairs.append(prof)

    pairs.sort(key=lambda p: (-p["quality"], p["halfLifeDays"]))
    tradable = [p for p in pairs if p["tradable"] and p["signal"] != "NONE"]

    return {
        "generatedAt": started.isoformat(),
        "scannedPairs": len(pairs),
        "tradableCount": len(tradable),
        "entryZ": 2.0, "exitZ": 0.5,
        "minCorrelation": minCorrelation,
        "pairs": (tradable if tradable else pairs)[:maxPairs],
        "note": "Spread = A - beta*B, z-scored over 30 sessions; half-life from AR(1). Simulated data — paper only.",
    }

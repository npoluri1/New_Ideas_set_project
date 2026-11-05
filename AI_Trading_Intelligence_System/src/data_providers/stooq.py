"""Stooq.com historical & intraday data provider (no API key).

Provides OHLCV for international equities (Polish, German, UK, Japanese, etc.)
plus an alternative US-equity source when Yahoo is rate-limited.
Uses the public CSV endpoint `https://stooq.com/q/d/l/`.

Note: Stooq rate-limits aggressively (≈1 req/sec). Always throttle and cache.
"""
# AUTO-DOCUMENTATION: logical comments: src/data_providers/stooq.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import asyncio
import time
import logging
from dataclasses import dataclass, asdict, field
from typing import Any, Dict, List, Optional

import httpx

from src.core.config import settings

log = logging.getLogger("data_providers.stooq")

STOOQ_BASE = "https://stooq.com/q/d/l/"


# Purpose: Define the class `StooqBar` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class StooqBar:
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: float


# Purpose: Define the class `StooqSeries` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class StooqSeries:
    symbol: str
    name: str = ""
    asset_type: str = "stock"
    bars: List[StooqBar] = field(default_factory=list)
    source: str = "stooq"
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["bars"] = [
            {
                "date": b.date,
                "open": round(b.open, 6),
                "high": round(b.high, 6),
                "low": round(b.low, 6),
                "close": round(b.close, 6),
                "volume": round(b.volume, 2),
            }
            for b in self.bars
        ]
        return d


# Purpose: Define the class `StooqCache` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class StooqCache:
    def __init__(self, ttl_seconds: int = 300):
        self.ttl = ttl_seconds
        self._store: Dict[str, Dict[str, Any]] = {}

    def get(self, sym: str) -> Optional[StooqSeries]:
        e = self._store.get(sym.lower())
        if not e:
            return None
        if time.time() - e["ts"] > self.ttl:
            self._store.pop(sym.lower(), None)
            return None
        return e["series"]

    def put(self, sym: str, series: StooqSeries):
        self._store[sym.lower()] = {"series": series, "ts": time.time()}

    def stats(self) -> Dict[str, Any]:
        return {"entries": len(self._store), "ttl_seconds": self.ttl}


# Stooq rate-limiter: polite spacing between requests (~1/sec).
# Purpose: Define the class `_TokenBucket` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class _TokenBucket:
    def __init__(self, rate_per_sec: float = 0.9):
        self._interval = 1.0 / max(rate_per_sec, 0.05)
        self._last = 0.0
        self._lock = asyncio.Lock()

    async def acquire(self):
        async with self._lock:
            now = time.time()
            wait = self._interval - (now - self._last)
            if wait > 0:
                await asyncio.sleep(wait)
            self._last = time.time()


# Purpose: Define the class `StooqProvider` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class StooqProvider:
    """Stooq.com OHLCV provider — no key required."""

    name = "stooq"

    def __init__(self, timeout: float = 10.0, cache_ttl: int = 300, rate_per_sec: float = 0.9):
        self.timeout = timeout
        self.cache = StooqCache(ttl_seconds=cache_ttl)
        self._bucket = _TokenBucket(rate_per_sec=rate_per_sec)
        self._request_count = 0
        self._error_count = 0

    @staticmethod
    def stooq_symbol(symbol: str) -> str:
        # Stooq uses lowercase + ".us" suffix for US equities, ".pl" for Polish, etc.
        s = symbol.lower().strip()
        if "." in s:
            return s
        return f"{s}.us"

    def supports(self, symbol: str, asset_type: str = "") -> bool:
        # Universal — accept any non-crypto symbol; we'll let the request decide.
        return asset_type not in ("crypto",)

    async def _fetch(self, symbol: str, interval: str = "d", limit: int = 120) -> Optional[StooqSeries]:
        await self._bucket.acquire()
        sym = self.stooq_symbol(symbol)
        url = STOOQ_BASE
        params = {"s": sym, "i": interval}
        # Stooq serves a CSV with header: Date,Open,High,Low,Close,Volume
        async with httpx.AsyncClient(timeout=self.timeout) as c:
            r = await c.get(url, params=params)
            if r.status_code != 200:
                self._error_count += 1
                return None
            text = r.text
        if "no data" in text.lower() or "404" in text:
            return None
        bars: List[StooqBar] = []
        for line in text.splitlines()[1:]:  # skip header
            parts = line.strip().split(",")
            if len(parts) < 6:
                continue
            try:
                bars.append(
                    StooqBar(
                        date=parts[0],
                        open=float(parts[1]),
                        high=float(parts[2]),
                        low=float(parts[3]),
                        close=float(parts[4]),
                        volume=float(parts[5]),
                    )
                )
            except (ValueError, IndexError):
                continue
        if not bars:
            self._error_count += 1
            return None
        bars = bars[-limit:]
        self._request_count += 1
        return StooqSeries(
            symbol=sym,
            asset_type="stock",
            bars=bars,
        )

    async def get_history(
        self, symbol: str, interval: str = "d", limit: int = 120, force: bool = False
    ) -> Optional[StooqSeries]:
        if not self.supports(symbol):
            return None
        key = f"{self.stooq_symbol(symbol)}:{interval}:{limit}"
        if not force:
            cached = self.cache.get(key)
            if cached:
                return cached
        series = await self._fetch(symbol, interval=interval, limit=limit)
        if series:
            self.cache.put(key, series)
        return series

    def stats(self) -> Dict[str, Any]:
        return {
            "provider": self.name,
            "requests": self._request_count,
            "errors": self._error_count,
            "cache": self.cache.stats(),
        }


_singleton: Optional[StooqProvider] = None


# Purpose: Define the function `get_stooq_provider` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def get_stooq_provider() -> StooqProvider:
    global _singleton
    if _singleton is None:
        _singleton = StooqProvider(
            timeout=settings.PROVIDER_REQUEST_TIMEOUT,
            cache_ttl=settings.PROVIDER_CACHE_TTL_SECONDS,
        )
    return _singleton


# Purpose: Define the function `reset_singleton` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def reset_singleton() -> None:
    global _singleton
    _singleton = None

"""Live data providers — concrete implementations + facade with TTL cache.

Free, key-less sources first:
- Yahoo Finance via `query1.finance.yahoo.com` (no key, ~unlimited)
- CoinGecko for crypto (no key, ~10-30 req/min)

Key-gated source:
- AlphaVantage for FX/equity technicals (25 req/day free)

All requests use httpx (already in requirements.txt). No extra runtime deps
required, so the system still boots cleanly when keys aren't set.
"""
# AUTO-DOCUMENTATION: logical comments: src/data_providers/manager.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import time
import asyncio
import hashlib
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional

import httpx

from src.core.config import settings

log = logging.getLogger("data_providers")


# ── Snapshot model (compatible with MarketDataEngine.MarketSnapshot.to_dict shape) ──

# Purpose: Define the class `AssetSnapshot` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class AssetSnapshot:
    symbol: str
    name: str = ""
    asset_type: str = "stock"
    price: float = 0.0
    open: float = 0.0
    high: float = 0.0
    low: float = 0.0
    close: float = 0.0
    prev_close: float = 0.0
    volume: float = 0.0
    avg_volume: float = 0.0
    market_cap: float = 0.0
    pe_ratio: float = 0.0
    change: float = 0.0
    change_pct: float = 0.0
    bid: float = 0.0
    ask: float = 0.0
    spread: float = 0.0
    vwap: float = 0.0
    week52_high: float = 0.0
    week52_low: float = 0.0
    sector: str = ""
    industry: str = ""
    dividend_yield: float = 0.0
    beta: float = 1.0
    timestamp: float = field(default_factory=time.time)
    source: str = ""

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        # match MarketSnapshot's rounding
        for k, v in list(d.items()):
            if isinstance(v, float):
                if k in ("timestamp", "volume", "market_cap"):
                    d[k] = round(v, 2)
                else:
                    d[k] = round(v, 4)
        return d


# ── Cache ────────────────────────────────────────────────────────────────────

# Purpose: Define the class `SnapshotCache` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class SnapshotCache:
    def __init__(self, ttl_seconds: int = 60):
        self.ttl = ttl_seconds
        self._store: Dict[str, Dict[str, Any]] = {}

    def _key(self, provider: str, symbol: str) -> str:
        return f"{provider}:{symbol.upper()}"

    def get(self, provider: str, symbol: str) -> Optional[AssetSnapshot]:
        entry = self._store.get(self._key(provider, symbol))
        if not entry:
            return None
        if time.time() - entry["ts"] > self.ttl:
            self._store.pop(self._key(provider, symbol), None)
            return None
        return entry["snapshot"]

    def put(self, provider: str, symbol: str, snap: AssetSnapshot):
        self._store[self._key(provider, symbol)] = {"snapshot": snap, "ts": time.time()}

    def invalidate(self, provider: Optional[str] = None, symbol: Optional[str] = None):
        if provider is None and symbol is None:
            self._store.clear()
            return
        if symbol is None:
            self._store = {k: v for k, v in self._store.items() if not k.startswith(f"{provider}:")}
            return
        if provider is None:
            self._store = {k: v for k, v in self._store.items() if not k.endswith(f":{symbol.upper()}")}
            return
        self._store.pop(self._key(provider, symbol.upper()), None)

    def stats(self) -> Dict[str, Any]:
        now = time.time()
        fresh = sum(1 for v in self._store.values() if now - v["ts"] <= self.ttl)
        return {"entries": len(self._store), "fresh": fresh, "stale": len(self._store) - fresh, "ttl_seconds": self.ttl}


# ── Base provider ────────────────────────────────────────────────────────────

# Purpose: Define the class `DataProvider` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class DataProvider(ABC):
    name = "base"

    def __init__(self, cache: SnapshotCache, timeout: float = 8.0):
        self.cache = cache
        self.timeout = timeout
        self._request_count = 0
        self._error_count = 0

    @abstractmethod
    def supports(self, symbol: str, asset_type: str = "") -> bool:
        ...

    @abstractmethod
    async def _fetch(self, symbol: str) -> Optional[AssetSnapshot]:
        ...

    async def get_snapshot(self, symbol: str, asset_type: str = "") -> Optional[AssetSnapshot]:
        if not self.supports(symbol, asset_type):
            return None
        cached = self.cache.get(self.name, symbol)
        if cached:
            return cached
        try:
            snap = await self._fetch(symbol)
        except Exception as e:
            self._error_count += 1
            log.warning(f"[{self.name}] fetch failed for {symbol}: {e}")
            return None
        if snap:
            self._request_count += 1
            snap.source = self.name
            self.cache.put(self.name, symbol, snap)
            return snap
        return None

    def stats(self) -> Dict[str, Any]:
        return {"provider": self.name, "requests": self._request_count, "errors": self._error_count}


# ── Yahoo Finance (no API key) ──────────────────────────────────────────────

# Purpose: Define the class `YFinanceProvider` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class YFinanceProvider(DataProvider):
    name = "yahoo"

    def supports(self, symbol: str, asset_type: str = "") -> bool:
        # Yahoo covers most equities, ETFs, indices, and many crypto via "-USD" suffix.
        s = symbol.upper()
        if asset_type == "crypto":
            return False  # fall through to coingecko
        return True

    async def _fetch(self, symbol: str) -> Optional[AssetSnapshot]:
        url = "https://query1.finance.yahoo.com/v7/finance/quote"
        params = {"symbols": symbol.upper()}
        headers = {"User-Agent": "Mozilla/5.0 (compatible; AITradingApp/2.0)"}
        async with httpx.AsyncClient(timeout=self.timeout, headers=headers) as c:
            r = await c.get(url, params=params)
            if r.status_code != 200:
                self._error_count += 1
                return None
            data = r.json()
        result = (data.get("quoteResponse") or {}).get("result") or []
        if not result:
            return None
        q = result[0]
        price = float(q.get("regularMarketPrice") or q.get("postMarketPrice") or 0.0)
        prev = float(q.get("regularMarketPreviousClose") or price)
        return AssetSnapshot(
            symbol=symbol.upper(),
            name=q.get("longName") or q.get("shortName") or symbol,
            asset_type=q.get("quoteType", "stock").lower() or "stock",
            price=price,
            open=float(q.get("regularMarketOpen") or price),
            high=float(q.get("regularMarketDayHigh") or price),
            low=float(q.get("regularMarketDayLow") or price),
            close=price,
            prev_close=prev,
            change=price - prev,
            change_pct=float(q.get("regularMarketChangePercent") or 0.0),
            volume=float(q.get("regularMarketVolume") or 0),
            avg_volume=float(q.get("averageDailyVolume10Day") or q.get("averageVolume") or 0),
            market_cap=float(q.get("marketCap") or 0),
            pe_ratio=float(q.get("trailingPE") or 0),
            bid=float(q.get("bid") or price - 0.01),
            ask=float(q.get("ask") or price + 0.01),
            spread=float(q.get("ask") or 0) - float(q.get("bid") or 0),
            week52_high=float(q.get("fiftyTwoWeekHigh") or price),
            week52_low=float(q.get("fiftyTwoWeekLow") or price),
            sector=q.get("sector", "") or "",
            industry=q.get("industry", "") or "",
            dividend_yield=float(q.get("trailingAnnualDividendYield") or 0),
            beta=float(q.get("beta") or 1.0),
            timestamp=q.get("regularMarketTime", int(time.time())),
        )


# ── CoinGecko (no API key, crypto only) ─────────────────────────────────────

_CRYPTO_ID_MAP = {
    "BTC": "bitcoin", "ETH": "ethereum", "SOL": "solana", "XRP": "ripple",
    "ADA": "cardano", "DOGE": "dogecoin", "AVAX": "avalanche-2", "DOT": "polkadot",
    "LINK": "chainlink", "MATIC": "matic-network", "UNI": "uniswap",
    "ATOM": "cosmos", "LTC": "litecoin", "BCH": "bitcoin-cash",
}

# Purpose: Define the class `CoinGeckoProvider` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class CoinGeckoProvider(DataProvider):
    name = "coingecko"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._id_cache: Dict[str, str] = {}

    def supports(self, symbol: str, asset_type: str = "") -> bool:
        s = symbol.upper().replace("-USD", "").replace("USD", "").strip()
        return s in _CRYPTO_ID_MAP or asset_type == "crypto"

    async def _resolve_id(self, symbol: str) -> Optional[str]:
        s = symbol.upper().replace("-USD", "").replace("USD", "").strip()
        if s in _CRYPTO_ID_MAP:
            return _CRYPTO_ID_MAP[s]
        if s in self._id_cache:
            return self._id_cache[s]
        url = "https://api.coingecko.com/api/v3/search"
        async with httpx.AsyncClient(timeout=self.timeout) as c:
            r = await c.get(url, params={"query": s})
            if r.status_code != 200:
                return None
            coins = r.json().get("coins") or []
        for coin in coins:
            if coin.get("symbol", "").upper() == s:
                self._id_cache[s] = coin["id"]
                return coin["id"]
        return None

    async def _fetch(self, symbol: str) -> Optional[AssetSnapshot]:
        coin_id = await self._resolve_id(symbol)
        if not coin_id:
            return None
        url = f"https://api.coingecko.com/api/v3/coins/{coin_id}"
        params = {
            "localization": "false", "tickers": "false", "community_data": "false",
            "developer_data": "false", "sparkline": "false",
        }
        async with httpx.AsyncClient(timeout=self.timeout) as c:
            r = await c.get(url, params=params)
            if r.status_code != 200:
                return None
            data = r.json()
        md = data.get("market_data") or {}
        price = float(md.get("current_price", {}).get("usd") or 0)
        prev = float(md.get("previous_price", {}).get("usd") or md.get("current_price", {}).get("usd") or price)
        ch = price - prev
        return AssetSnapshot(
            symbol=symbol.upper(),
            name=data.get("name", symbol),
            asset_type="crypto",
            price=price,
            high=float((md.get("high_24h") or {}).get("usd") or price),
            low=float((md.get("low_24h") or {}).get("usd") or price),
            prev_close=prev,
            change=ch,
            change_pct=(ch / prev * 100) if prev else 0,
            volume=float((md.get("total_volume") or {}).get("usd") or 0),
            market_cap=float((md.get("market_cap") or {}).get("usd") or 0),
            week52_high=float(md.get("high_24h", {}).get("usd", price)),
            week52_low=float(md.get("low_24h", {}).get("usd", price)),
            sector="Cryptocurrency",
            timestamp=int(time.time()),
        )


# ── AlphaVantage (key-gated, 25 req/day) ────────────────────────────────────

# Purpose: Define the class `AlphaVantageProvider` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AlphaVantageProvider(DataProvider):
    name = "alphavantage"

    def __init__(self, api_key: str, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.api_key = api_key

    def supports(self, symbol: str, asset_type: str = "") -> bool:
        # Used for FX and as last-resort equity technicals.
        return bool(self.api_key)

    async def _fetch(self, symbol: str) -> Optional[AssetSnapshot]:
        url = "https://www.alphavantage.co/query"
        params = {"function": "GLOBAL_QUOTE", "symbol": symbol.upper(), "apikey": self.api_key}
        async with httpx.AsyncClient(timeout=self.timeout) as c:
            r = await c.get(url, params=params)
            if r.status_code != 200:
                return None
            data = r.json()
        q = data.get("Global Quote") or {}
        if not q:
            # Could be a rate-limit Note instead of data
            return None
        price = float(q.get("05. price", 0) or 0)
        prev = float(q.get("08. previous close", price) or price)
        ch_pct_str = q.get("10. change percent", "0%").rstrip("%")
        try:
            ch_pct = float(ch_pct_str)
        except ValueError:
            ch_pct = 0.0
        return AssetSnapshot(
            symbol=symbol.upper(),
            name=symbol.upper(),
            asset_type="stock",
            price=price,
            prev_close=prev,
            change=price - prev,
            change_pct=ch_pct,
            high=float(q.get("03. high", price) or price),
            low=float(q.get("04. low", price) or price),
            open=float(q.get("02. open", price) or price),
            volume=float(q.get("06. volume", 0) or 0),
            close=price,
            timestamp=int(time.time()),
        )


# ── Facade: MultiMarketProvider ─────────────────────────────────────────────

# Purpose: Define the class `MultiMarketProvider` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MultiMarketProvider:
    """Routes symbol → provider, with TTL cache and graceful degradation."""

    def __init__(self, cache_ttl: Optional[int] = None, alpha_vantage_key: str = ""):
        self.cache = SnapshotCache(ttl_seconds=cache_ttl or settings.PROVIDER_CACHE_TTL_SECONDS)
        self.providers: List[DataProvider] = []
        self.providers.append(YFinanceProvider(self.cache, settings.PROVIDER_REQUEST_TIMEOUT))
        self.providers.append(CoinGeckoProvider(self.cache, settings.PROVIDER_REQUEST_TIMEOUT))
        if alpha_vantage_key or settings.ALPHA_VANTAGE_KEY:
            self.providers.append(
                AlphaVantageProvider(
                    alpha_vantage_key or settings.ALPHA_VANTAGE_KEY,
                    self.cache,
                    settings.PROVIDER_REQUEST_TIMEOUT,
                )
            )

    def register_provider(self, provider: DataProvider):
        self.providers.append(provider)

    async def get_snapshot(self, symbol: str, asset_type: str = "") -> Optional[AssetSnapshot]:
        for p in self.providers:
            if not p.supports(symbol, asset_type):
                continue
            try:
                snap = await p.get_snapshot(symbol, asset_type)
                if snap and snap.price > 0:
                    return snap
            except Exception as e:
                log.debug(f"Provider {p.name} failed for {symbol}: {e}")
        return None

    async def snapshots_bulk(self, symbols: List[str], asset_types: Dict[str, str] = None) -> Dict[str, AssetSnapshot]:
        asset_types = asset_types or {}
        out: Dict[str, AssetSnapshot] = {}
        # Sequential to respect rate limits across providers (esp. AlphaVantage 25/day)
        for sym in symbols:
            snap = await self.get_snapshot(sym, asset_types.get(sym, ""))
            if snap:
                out[sym] = snap
        return out

    def stats(self) -> Dict[str, Any]:
        return {
            "providers": [p.stats() for p in self.providers],
            "cache": self.cache.stats(),
        }


# ── Module-level singleton (lazy) ──────────────────────────────────────────

_singleton: Optional[MultiMarketProvider] = None

# Purpose: Define the function `get_data_provider_manager` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def get_data_provider_manager() -> MultiMarketProvider:
    global _singleton
    if _singleton is None:
        _singleton = MultiMarketProvider()
    return _singleton

# Purpose: Define the function `reset_singleton` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def reset_singleton():
    global _singleton
    _singleton = None

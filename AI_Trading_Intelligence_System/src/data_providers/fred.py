"""FRED macro/economic data provider (St. Louis Fed).

Free with optional API key. Hits api.stlouisfed.org for series observations.
Asset type `macro` — used for econ calendar, regime detection, market context,
and yield-curve / Fed-funds / CPI / NFP displays.

No new runtime deps — u-uses httpx already in requirements.txt.
"""
# AUTO-DOCUMENTATION: logical comments: src/data_providers/fred.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import asyncio
import time
import logging
from dataclasses import dataclass, asdict, field
from typing import Any, Dict, List, Optional

import httpx

from src.core.config import settings

log = logging.getLogger("data_providers.fred")

FRED_BASE = "https://api.stlouisfed.org"

# Curated series catalog — the ones most relevant to a trader's macro context.
# Adding a series here automatically exposes it in /api/v1/data/fred/{id}.
FRED_SERIES_CATALOG: Dict[str, Dict[str, str]] = {
    "FEDFUNDS":   {"name": "Effective Federal Funds Rate",       "unit": "%",      "freq": "monthly"},
    "CPIAUCSL":   {"name": "Consumer Price Index (All Urban)",   "unit": "index",  "freq": "monthly"},
    "CPILFESL":   {"name": "Core CPI (less food/energy)",        "unit": "index",  "freq": "monthly"},
    "UNRATE":     {"name": "Unemployment Rate",                   "unit": "%",      "freq": "monthly"},
    "PAYEMS":     {"name": "Total Nonfarm Payrolls",             "unit": "k",      "freq": "monthly"},
    "GDP":        {"name": "Real Gross Domestic Product",        "unit": "B USD",  "freq": "quarterly"},
    "GDPC1":      {"name": "Real GDP per capita",                "unit": "USD",    "freq": "quarterly"},
    "PCE":        {"name": "Personal Consumption Expenditures", "unit": "B USD",  "freq": "monthly"},
    "PCEPILFE":   {"name": "Core PCE Price Index",               "unit": "index",  "freq": "monthly"},
    "DGS10":      {"name": "10-Year Treasury Constant Maturity", "unit": "%",      "freq": "daily"},
    "DGS2":       {"name": "2-Year Treasury Constant Maturity",  "unit": "%",      "freq": "daily"},
    "DGS30":      {"name": "30-Year Treasury Constant Maturity", "unit": "%",      "freq": "daily"},
    "T10Y2Y":     {"name": "10Y minus 2Y Treasury Spread",       "unit": "%",      "freq": "daily"},
    "T10Y3M":     {"name": "10Y minus 3M Treasury Spread",       "unit": "%",      "freq": "daily"},
    "VIXCLS":     {"name": "CBOE Volatility Index (VIX)",        "unit": "index",  "freq": "daily"},
    "DXY":        {"name": "Trade Weighted USD Index (Broad)",   "unit": "index",  "freq": "daily"},
    "GOLDAMGBD228NLBM": {"name": "Gold Price (London PM Fix)",  "unit": "USD/oz", "freq": "daily"},
    "DCOILWTICO": {"name": "WTI Crude Oil Spot Price",           "unit": "USD/bbl","freq": "daily"},
    "DEXUSEU":    {"name": "USD/EUR Exchange Rate",              "unit": "USD",    "freq": "daily"},
    "DEXJPUS":    {"name": "JPY/USD Exchange Rate",              "unit": "JPY",    "freq": "daily"},
    "M2SL":       {"name": "M2 Money Supply",                    "unit": "B USD",  "freq": "monthly"},
    "HOUST":      {"name": "Housing Starts",                     "unit": "k",      "freq": "monthly"},
    "INDPRO":     {"name": "Industrial Production Index",       "unit": "index",  "freq": "monthly"},
    "UMCSENT":    {"name": "U. of Michigan Consumer Sentiment", "unit": "index",  "freq": "monthly"},
}


# Purpose: Define the class `FreObservation` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class FreObservation:
    date: str
    value: float


# Purpose: Define the class `FreSeries` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class FreSeries:
    series_id: str
    name: str
    unit: str
    freq: str
    observations: List[FreObservation] = field(default_factory=list)
    source: str = "FRED"
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["observations"] = [
            {"date": o.date, "value": round(o.value, 6)} for o in self.observations
        ]
        return d


# Purpose: Define the class `FreDtCache` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class FreDtCache:
    def __init__(self, ttl_seconds: int = 300):
        self.ttl = ttl_seconds
        self._store: Dict[str, Dict[str, Any]] = {}

    def get(self, sid: str) -> Optional[FreSeries]:
        e = self._store.get(sid.upper())
        if not e:
            return None
        if time.time() - e["ts"] > self.ttl:
            self._store.pop(sid.upper(), None)
            return None
        return e["series"]

    def put(self, sid: str, series: FreSeries):
        self._store[sid.upper()] = {"series": series, "ts": time.time()}

    def stats(self) -> Dict[str, Any]:
        now = time.time()
        return {
            "entries": len(self._store),
            "fresh": sum(1 for v in self._store.values() if now - v["ts"] <= self.ttl),
        }


# Purpose: Define the class `FreDProvider` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class FreDProvider:
    """FRED data provider. Free without API key (limit ~120 req/min)."""

    name = "fred"

    def __init__(self, api_key: str = "", timeout: float = 8.0, cache_ttl: int = 300):
        self.api_key = api_key
        self.timeout = timeout
        self.cache = FreDtCache(ttl_seconds=cache_ttl)
        self._request_count = 0
        self._error_count = 0

    def supports(self, symbol: str, asset_type: str = "") -> bool:
        return asset_type == "macro" or symbol.upper() in FRED_SERIES_CATALOG

    async def _fetch(self, series_id: str, limit: int = 120) -> Optional[FreSeries]:
        sid = series_id.upper()
        meta = FRED_SERIES_CATALOG.get(sid, {"name": sid, "unit": "", "freq": ""})
        url = f"{FRED_BASE}/graph/fredgraph.csv"
        params = {"id": sid}
        # CSV endpoint — no API key needed.
        async with httpx.AsyncClient(timeout=self.timeout) as c:
            r = await c.get(url, params=params)
            if r.status_code != 200:
                self._error_count += 1
                return None
            text = r.text
        observations: List[FreObservation] = []
        # CSV format: DATE,VALUE  (skip header, parse last `limit` rows)
        lines = [l.strip() for l in text.splitlines() if l.strip() and not l.startswith("DATE")]
        for line in lines[-limit:]:
            parts = line.split(",")
            if len(parts) < 2:
                continue
            try:
                v = float(parts[1])
            except (ValueError, IndexError):
                continue
            observations.append(FreObservation(date=parts[0], value=v))
        self._request_count += 1
        return FreSeries(
            series_id=sid,
            name=meta["name"],
            unit=meta["unit"],
            freq=meta["freq"],
            observations=observations,
        )

    async def get_series(
        self, series_id: str, limit: int = 120, force: bool = False
    ) -> Optional[FreSeries]:
        if not self.supports(series_id, "macro"):
            return None
        if not force:
            cached = self.cache.get(series_id)
            if cached:
                return cached
        series = await self._fetch(series_id, limit=limit)
        if series:
            self.cache.put(series_id, series)
        return series

    async def get_many(self, series_ids: List[str], limit: int = 60) -> Dict[str, FreSeries]:
        out: Dict[str, FreSeries] = {}
        # Sequential to respect FRED ~120 req/min budget.
        for sid in series_ids:
            try:
                s = await self.get_series(sid, limit=limit)
                if s:
                    out[sid.upper()] = s
            except Exception as e:
                log.debug(f"FRED fetch failed for {sid}: {e}")
        return out

    def stats(self) -> Dict[str, Any]:
        return {
            "provider": self.name,
            "requests": self._request_count,
            "errors": self._error_count,
            "cache": self.cache.stats(),
            "catalog_size": len(FRED_SERIES_CATALOG),
        }


_singleton: Optional[FreDProvider] = None


# Purpose: Define the function `get_fred_provider` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def get_fred_provider() -> FreDProvider:
    global _singleton
    if _singleton is None:
        # FRED doesn't require a key for the public CSV endpoint; pass-through if set.
        _singleton = FreDProvider(
            api_key="",
            timeout=settings.PROVIDER_REQUEST_TIMEOUT,
            cache_ttl=settings.PROVIDER_CACHE_TTL_SECONDS,
        )
    return _singleton


# Purpose: Define the function `reset_singleton` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def reset_singleton() -> None:
    global _singleton
    _singleton = None

"""SEC EDGAR fundamentals provider (no API key, 10 req/sec limit).

Exposes the public `data.sec.gov/api/xbrl/companyfacts/{cik}.json` endpoint
for company-facts fundamentals (revenue, net income, EPS, ROE, debt/equity, ...).

Rate-limit polite: max 10 req/sec. We sleep between requests and cache forever
until midnight (data doesn't update more than once per day per CIK).
"""
# AUTO-DOCUMENTATION: logical comments: src/data_providers/edgar.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import asyncio
import time
import re
import logging
from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List, Optional

import httpx

from src.core.config import settings

log = logging.getLogger("data_providers.edgar")

EDGAR_BASE = "https://data.sec.gov"


# Purpose: Define the class `EdgarMetric` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class EdgarMetric:
    concept: str  # e.g. "Revenues", "NetIncomeLoss"
    unit: str     # "USD", "USD/shares", "pure"
    value: float
    period_end: str
    form: str     # 10-K, 10-Q, etc.
    filed: str


# Purpose: Define the class `EdgarFacts` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class EdgarFacts:
    cik: str
    ticker: str
    name: str
    metrics: List[EdgarMetric] = field(default_factory=list)
    source: str = "SEC EDGAR"
    timestamp: float = field(default_factory=time.time)

    # Convenience accessors — typical ratio pack
    def latest(self, *concepts: str) -> Dict[str, Optional[float]]:
        out: Dict[str, Optional[float]] = {c: None for c in concepts}
        for c in concepts:
            for m in self.metrics:
                if m.concept == c and out[c] is None:
                    out[c] = m.value
                    break
        return out

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        return d


# Purpose: Define the class `EdgarCache` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class EdgarCache:
    def __init__(self, ttl_seconds: int = 86400):
        # Refresh nightly — fundamentals barely change intraday.
        self.ttl = ttl_seconds
        self._store: Dict[str, Dict[str, Any]] = {}

    def get(self, ticker: str) -> Optional[EdgarFacts]:
        e = self._store.get(ticker.upper())
        if not e:
            return None
        if time.time() - e["ts"] > self.ttl:
            self._store.pop(ticker.upper(), None)
            return None
        return e["facts"]

    def put(self, ticker: str, facts: EdgarFacts):
        self._store[ticker.upper()] = {"facts": facts, "ts": time.time()}

    def stats(self) -> Dict[str, Any]:
        return {"entries": len(self._store), "ttl_seconds": self.ttl}


# Purpose: Define the class `EdgarRateLimit` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class EdgarRateLimit:
    def __init__(self, rate_per_sec: float = 9.0):
        self._interval = 1.0 / max(rate_per_sec, 0.1)
        self._last = 0.0
        self._lock = asyncio.Lock()

    async def acquire(self):
        async with self._lock:
            wait = self._interval - (time.time() - self._last)
            if wait > 0:
                await asyncio.sleep(wait)
            self._last = time.time()


# Common GAAP concepts we materialize on first call.
DEFAULT_CONCEPTS = (
    "Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
    "CostOfRevenue", "GrossProfit",
    "OperatingIncomeLoss", "NetIncomeLoss",
    "EarningsPerShareBasic", "EarningsPerShareDiluted",
    "Assets", "Liabilities", "StockholdersEquity",
    "CashAndCashEquivalentsAtCarryingValue",
    "LongTermDebtNoncurrent", "LongTermDebt",
    "CommonStockSharesOutstanding", "WeightedAverageNumberOfSharesOutstandingBasic",
    "DividendsPaid", "PaymentsOfDividends",
    "ResearchAndDevelopmentExpense",
)


# Purpose: Define the class `EdgarProvider` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class EdgarProvider:
    """SEC EDGAR `companyfacts` provider — fundamentals, no key."""

    name = "edgar"

    def __init__(self, timeout: float = 10.0, cache_ttl: int = 86400, rate_per_sec: float = 9.0):
        self.timeout = timeout
        self.cache = EdgarCache(ttl_seconds=cache_ttl)
        self._rate = EdgarRateLimit(rate_per_sec=rate_per_sec)
        self._ticker_to_cik: Dict[str, str] = {}
        self._request_count = 0
        self._error_count = 0
        self._headers = {"User-Agent": "AI-Trading-Intelligence admin@example.com"}

    def supports(self, symbol: str, asset_type: str = "") -> bool:
        # EDGAR only covers US-listed equities.
        return asset_type in ("", "stock", "equity")

    async def _resolve_cik(self, ticker: str) -> Optional[str]:
        ticker = ticker.upper()
        if ticker in self._ticker_to_cik:
            return self._ticker_to_cik[ticker]
        url = f"{EDGAR_BASE}/submissions/CIK{ticker}.json"
        await self._rate.acquire()
        try:
            async with httpx.AsyncClient(timeout=self.timeout, headers=self._headers) as c:
                r = await c.get(url)
                if r.status_code != 200:
                    return None
                data = r.json()
            cik = str(data.get("cik", "")).zfill(10)
            self._ticker_to_cik[ticker] = cik
            return cik
        except Exception as e:
            log.debug(f"edgar cik_resolution_failed ticker={ticker} err={e}")
            return None

    async def _fetch_facts(self, ticker: str) -> Optional[EdgarFacts]:
        await self._rate.acquire()
        # Fast-path: try direct CIK file with a normalized uppercase ticker first
        cik = await self._resolve_cik(ticker)
        if not cik:
            return None
        url = f"{EDGAR_BASE}/api/xbrl/companyfacts/CIK{cik}.json"
        try:
            async with httpx.AsyncClient(timeout=self.timeout, headers=self._headers) as c:
                r = await c.get(url)
                if r.status_code != 200:
                    self._error_count += 1
                    return None
                data = r.json()
        except Exception as e:
            log.debug(f"edgar companyfacts_failed cik={cik} err={e}")
            self._error_count += 1
            return None
        self._request_count += 1
        facts = EdgarFacts(cik=cik, ticker=ticker.upper(), name=data.get("entityName", ticker))
        facts_section = (data.get("facts") or {}).get("us-gaap") or {}
        seen = set()
        # Pick the most recent 1 filing (10-K or 10-Q) per concept.
        for concept in DEFAULT_CONCEPTS:
            node = facts_section.get(concept)
            if not node:
                continue
            units = node.get("units") or {}
            for unit, entries in units.items():
                # Filter to filed 10-K or 10-Q only
                filtered = [e for e in entries if e.get("form") in ("10-K", "10-Q")]
                if not filtered:
                    continue
                filtered.sort(key=lambda e: (e.get("end", ""), e.get("filed", "")), reverse=True)
                e = filtered[0]
                key = (concept, e.get("end"))
                if key in seen:
                    continue
                seen.add(key)
                try:
                    facts.metrics.append(EdgarMetric(
                        concept=concept,
                        unit=unit,
                        value=float(e.get("val", 0)),
                        period_end=e.get("end", ""),
                        form=e.get("form", ""),
                        filed=e.get("filed", ""),
                    ))
                except (ValueError, TypeError):
                    continue
        return facts

    async def get_facts(self, ticker: str, force: bool = False) -> Optional[EdgarFacts]:
        if not self.supports(ticker):
            return None
        if not force:
            cached = self.cache.get(ticker)
            if cached:
                return cached
        facts = await self._fetch_facts(ticker)
        if facts:
            self.cache.put(ticker, facts)
        return facts

    async def get_many(self, tickers: List[str]) -> Dict[str, EdgarFacts]:
        out: Dict[str, EdgarFacts] = {}
        for t in tickers:
            f = await self.get_facts(t)
            if f:
                out[t.upper()] = f
        return out

    def stats(self) -> Dict[str, Any]:
        return {
            "provider": self.name,
            "requests": self._request_count,
            "errors": self._error_count,
            "cache": self.cache.stats(),
            "mapped_tickers": len(self._ticker_to_cik),
        }


_singleton: Optional[EdgarProvider] = None


# Purpose: Define the function `get_edgar_provider` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def get_edgar_provider() -> EdgarProvider:
    global _singleton
    if _singleton is None:
        _singleton = EdgarProvider(
            timeout=settings.PROVIDER_REQUEST_TIMEOUT,
        )
    return _singleton


# Purpose: Define the function `reset_singleton` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def reset_singleton() -> None:
    global _singleton
    _singleton = None

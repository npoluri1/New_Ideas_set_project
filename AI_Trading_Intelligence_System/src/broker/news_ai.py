"""
AI news sentiment engine: deterministic simulated financial newswire + sentiment scoring.
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/news_ai.py
# Purpose: Generate a deterministic synthetic newswire (headline, source, timestamp, sentiment,
# affected symbols, category) seeded by symbol + day, and roll the items into per-symbol and
# overall market sentiment for the news-reading and sentiment-tracking surfaces.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from src.broker import universe
from src.broker.engine import BROKER, depth, quote
from src.broker.hashutil import hash32

_SOURCES = ["Reuters", "Bloomberg", "CNBC", "MarketWatch", "Barron's", "Financial Times", "WSJ", "The Edge", "ET Now", "Mint", "Business Standard", "CNBC TV18"]
_CATEGORIES = ["earnings", "macro", "market", "sector"]
_DEFAULT_SYMBOLS = ["AAPL", "NVDA", "MSFT", "TSLA", "DBS", "RELIANCE", "TCS", "0700.HK", "BTC-USD", "XAU"]

# Headline templates with an intended tone so the picker can keep headline and score aligned.
_TEMPLATES: Dict[str, List[Tuple[str, str]]] = {
    "earnings": [
        ("{name} beats quarterly estimates, revenue up {x}% YoY", "positive"),
        ("{name}'s margins squeeze full-year guidance lower", "negative"),
        ("{name} lifts full-year outlook on record order intake", "positive"),
        ("{name} misses the profit view as input costs bite", "negative"),
    ],
    "macro": [
        ("Fed officials signal rates could stay higher for longer", "negative"),
        ("Global inflation cools faster than expected, rate-cut bets rise", "positive"),
        ("Treasury yields spike after stronger-than-expected jobs data", "negative"),
        ("Central banks flag soft-landing optimism for the coming year", "positive"),
    ],
    "market": [
        ("{symbol} leads its sector higher as dip buyers step in", "positive"),
        ("{symbol} slides as profit-taking hits momentum leaders", "negative"),
        ("{symbol} consolidates after a volatile session", "neutral"),
        ("Block trades lift {symbol} off the intraday lows", "positive"),
    ],
    "sector": [
        ("Chipmakers rally on fresh AI capex optimism", "positive"),
        ("Banks come under pressure on margin fears", "negative"),
        ("Energy stocks jump as crude climbs out of its recent range", "positive"),
        ("Healthcare trades mixed as policy headlines swirl", "neutral"),
    ],
}


def _default_symbols() -> List[str]:
    """Watchlist symbols (universe-listed) plus a few liquid cross-asset names."""
    seen: List[str] = []
    for watchlist in BROKER.watchlists.values():
        for sym in watchlist:
            if universe.has(sym) and sym not in seen:
                seen.append(sym)
    for extra in ["0700.HK", "BTC-USD", "XAU", "EURUSD"]:
        if universe.has(extra) and extra not in seen:
            seen.append(extra)
    return seen or _DEFAULT_SYMBOLS


def _day_seed() -> str:
    """Calendar-day key so all news scores are stable for the current day."""
    return datetime.now(timezone.utc).date().isoformat()


def _sentiment(symbol: str, category: str, idx: int, day: str) -> float:
    """Deterministic sentiment for an item: symbol baseline + category bias + item noise."""
    tone = ((hash32(f"news:{symbol}:{category}:{idx}:{day}") % 2001) - 1000) / 1000.0
    base = ((hash32(f"sentbase:{symbol}") % 701) - 350) / 1000.0
    bias = {"earnings": 0.10, "macro": 0.0, "market": 0.0, "sector": 0.05}[category]
    return max(-1.0, min(1.0, round(base + 0.55 * tone + bias, 2)))


# Purpose: Pick a headline template whose tone matches the computed sentiment bucket, then
# fill in the symbol context so headline and sentiment do not contradict the market mood.
def _headline(category: str, symbol: str, name: str, score: float, rnd: int) -> str:
    options = _TEMPLATES[category]
    if score >= 0.05:
        pool = [i for i, (_, tone) in enumerate(options) if tone == "positive"]
    elif score <= -0.05:
        pool = [i for i, (_, tone) in enumerate(options) if tone == "negative"]
    else:
        pool = [i for i, (_, tone) in enumerate(options) if tone == "neutral"] or [1]
    template, _ = options[pool[rnd % len(pool)]]
    return template.format(name=name, symbol=symbol, x=5 + (hash32(f"x:{category}:{rnd}") % 35))


def _peers(symbol: str) -> List[str]:
    """One same-sector peer from the universe, deterministically rotated by symbol hash."""
    try:
        sector = universe.instrument(symbol)["sector"]
        candidates = [i["symbol"] for i in universe.all_instruments() if i["sector"] == sector and i["symbol"] != symbol]
        if not candidates:
            return []
        return [candidates[hash32(f"peer:{symbol}") % len(candidates)]]
    except KeyError:
        return []


def generate_news(symbols: Optional[List[str]] = None, count: int = 20) -> Dict[str, Any]:
    """
    Purpose: Generate a deterministic simulated financial newswire with sentiment scores.
    Important: sentiment is seeded by symbol + day (+ category index) so the feed is stable
    within a day and reproducible across restarts; timestamps are the only non-deterministic part.
    """
    if isinstance(symbols, str):
        symbols = [symbols]
    universe_symbols = [s for s in (symbols or _default_symbols()) if universe.has(s)] or _DEFAULT_SYMBOLS
    count = max(1, min(int(count), 200))
    day = _day_seed()
    items = _paper_for_day(day, universe_symbols, count)
    return {"generatedAt": datetime.now(timezone.utc).isoformat(), "daySeed": day, "count": len(items), "items": items}


# ---------------------------------------------------------------------------
# Historical archive + filters (date range / country / per-company)
# ---------------------------------------------------------------------------

# Purpose: Define the function `_paper_for_day` and its public responsibility:
# rebuild the newswire exactly as it appeared on a given calendar day. Seeded by
# (symbol, category, idx, day), so "old news" is reproducible forever — asking
# twice for the same day returns the identical paper.
def _paper_for_day(day: str, symbols: List[str], count: int) -> List[Dict[str, Any]]:
    interval = timedelta(minutes=int(2880 / max(count, 1)))
    # Anchor prints across that day (evening back toward morning), so historical
    # items land inside their own date, not today.
    anchor = datetime.fromisoformat(f"{day}T20:00:00+00:00")
    items: List[Dict[str, Any]] = []
    for i in range(count):
        symbol = symbols[i % len(symbols)]
        category = _CATEGORIES[i % len(_CATEGORIES)]
        score = _sentiment(symbol, category, i, day)
        header_rnd = hash32(f"hdr:{symbol}:{category}:{i}:{day}")
        try:
            inst = universe.instrument(symbol)
            name = inst["name"]
            country = inst.get("country", "US")
        except KeyError:
            name, country = symbol, "US"
        headline = _headline(category, symbol, name, score, header_rnd)
        summary = headline + f". Sentiment {score:+.2f}."
        if category == "market":
            try:
                q = quote(symbol)
                spread = depth(symbol)["spread"]
                summary += f" {name} last {q['last']:.2f} {q['currency']}, bid-ask spread {spread:.2f}."
            except KeyError:
                summary += f" {name} still inside its recent trading range."
        affected = [symbol] + _peers(symbol)
        items.append({
            "id": "news_" + hashlib.sha256(f"{symbol}:{category}:{i}:{day}".encode()).hexdigest()[:10],
            "headline": headline,
            "source": _SOURCES[(hash32(f"src:{i}:{day}") + i) % len(_SOURCES)],
            "timestamp": (anchor - i * interval).isoformat(),
            "sentiment": score,
            "symbols": affected,
            "category": category,
            "summary": summary,
            "impact": "HIGH" if abs(score) > 0.6 else ("MEDIUM" if abs(score) > 0.3 else "LOW"),
            "day": day,
            "country": country,
        })
    return items


# Purpose: Define the function `generate_archive` and its public responsibility:
# date-range + country + company filtered newswire, including OLD news — every past
# day in the range is deterministically rebuilt, so users can fetch history.
def generate_archive(
    symbols: Optional[List[str]] = None,
    count: int = 30,
    days: int = 1,
    country: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    category: Optional[str] = None,
) -> Dict[str, Any]:
    if isinstance(symbols, str):
        symbols = [symbols]
    universe_symbols = [s for s in (symbols or _default_symbols()) if universe.has(s)] or _DEFAULT_SYMBOLS
    count = max(1, min(int(count), 200))

    today = datetime.now(timezone.utc).date()
    if from_date:
        try:
            start = datetime.fromisoformat(str(from_date)).date()
        except ValueError:
            raise ValueError(f"invalid fromDate: {from_date}")
    else:
        start = today - timedelta(days=max(0, int(days) - 1))
    if to_date:
        try:
            end = datetime.fromisoformat(str(to_date)).date()
        except ValueError:
            raise ValueError(f"invalid toDate: {to_date}")
    else:
        end = today
    if start > end:
        start, end = end, start
    if (end - start).days > 92:
        start = end - timedelta(days=92)  # cap the archive span
    date_list = [start + timedelta(days=i) for i in range((end - start).days + 1)]

    # Generate enough per day so country/category filters still leave material:
    # each day must produce enough items to cover the symbol rotation × all
    # categories before dedupe, otherwise multi-day fetches return thin history.
    per_day = max(count, min(120, len(universe_symbols) * len(_CATEGORIES) * 10))
    items: List[Dict[str, Any]] = []
    for d in date_list:
        day_key = d.isoformat()
        items.extend(_paper_for_day(day_key, universe_symbols, per_day))

    country_filter = country.strip().upper() if isinstance(country, str) and country.strip() else None
    if country_filter and country_filter != "ALL":
        items = [i for i in items if i["country"] == country_filter]
    if category and category != "all":
        items = [i for i in items if i["category"] == category]

    # Spread the selection ACROSS the requested range (round-robin one item per
    # day, newest first within each day) so a 30-day fetch returns news from all
    # 30 days instead of collapsing onto the most recent ones. Old news stays visible.
    by_day: Dict[str, List[Dict[str, Any]]] = {}
    for i in items:
        by_day.setdefault(i["day"], []).append(i)
    for lst in by_day.values():
        lst.sort(key=lambda x: x["timestamp"], reverse=True)
    picked: List[Dict[str, Any]] = []
    day_order = sorted(by_day.keys(), reverse=True)  # newest day first
    idx = 0
    while len(picked) < count:
        progressed = False
        for d in day_order:
            lst = by_day[d]
            if idx < len(lst):
                picked.append(lst[idx])
                progressed = True
                if len(picked) >= count:
                    break
        if not progressed:
            break
        idx += 1
    picked.sort(key=lambda i: i["timestamp"], reverse=True)
    items = picked

    per_country: Dict[str, int] = {}
    for i in items:
        per_country[i["country"]] = per_country.get(i["country"], 0) + 1

    return {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "range": {"from": start.isoformat(), "to": end.isoformat(), "days": len(date_list)},
        "country": country_filter or "ALL",
        "symbols": universe_symbols,
        "category": category or "all",
        "count": len(items),
        "items": items,
        "perCountry": per_country,
    }


def archive_filters() -> Dict[str, Any]:
    """Selectable countries + companies for the news filter bar (universe-driven)."""
    companies = [
        {"symbol": i["symbol"], "name": i["name"], "country": i.get("country", "US")}
        for i in universe.all_instruments()
    ]
    countries = sorted({c["country"] for c in companies})
    return {
        "countries": countries,
        "companies": companies,
        "categories": list(_CATEGORIES),
        "maxRangeDays": 92,
    }


# Purpose: Aggregate item sentiment into per-symbol stats plus an overall market read.
def sentiment_summary(symbols: Optional[List[str]] = None) -> Dict[str, Any]:
    syms = [s for s in (symbols if isinstance(symbols, list) else [symbols] if symbols else _default_symbols()) if universe.has(s)] or _DEFAULT_SYMBOLS
    items = generate_news(symbols=syms, count=max(24, len(syms) * 3))["items"]

    per: Dict[str, Dict[str, Any]] = {}
    for item in items:
        sym = item["symbols"][0]
        bucket = per.setdefault(sym, {"sentiments": [], "categories": {}})
        bucket["sentiments"].append(item["sentiment"])
        bucket["categories"][item["category"]] = bucket["categories"].get(item["category"], 0) + 1

    by_symbol: Dict[str, Dict[str, Any]] = {}
    for sym, bucket in per.items():
        s = sum(bucket["sentiments"]) / len(bucket["sentiments"])
        dominant = max(bucket["categories"].items(), key=lambda kv: kv[1])[0] if bucket["categories"] else None
        by_symbol[sym] = {
            "symbol": sym,
            "name": universe.instrument(sym)["name"] if universe.has(sym) else sym,
            "sentiment": round(s, 3),
            "bias": "BULLISH" if s > 0.15 else ("BEARISH" if s < -0.15 else "NEUTRAL"),
            "count": len(bucket["sentiments"]),
            "dominantCategory": dominant,
        }

    scores = [i["sentiment"] for i in items]
    overall = sum(scores) / len(scores) if scores else 0.0
    bullish = sum(1 for s in scores if s > 0.15)
    bearish = sum(1 for s in scores if s < -0.15)
    return {
        "marketSentiment": round(overall, 3),
        "bias": "BULLISH" if overall > 0.1 else ("BEARISH" if overall < -0.1 else "NEUTRAL"),
        "bullishCount": bullish,
        "bearishCount": bearish,
        "neutralCount": len(scores) - bullish - bearish,
        "positivePct": round(bullish / len(scores) * 100.0, 1) if scores else 0.0,
        "symbols": by_symbol,
        "count": len(items),
    }


def symbol_sentiment(symbol: str) -> Dict[str, Any]:
    """
    Purpose: Individual symbol sentiment with the curated news feed that drove the score.
    Important: reads the same deterministic generator used by sentiment_summary so scores are
    consistent, sampling 12 items for that symbol only.
    """
    if isinstance(symbol, str) and not universe.has(symbol):
        raise ValueError(f"Unknown symbol {symbol}")
    items = generate_news(symbols=[symbol], count=12)["items"]
    score = sum(i["sentiment"] for i in items) / len(items) if items else 0.0
    positive_news = [i for i in items if i["sentiment"] > 0.15]
    negative_news = [i for i in items if i["sentiment"] < -0.15]
    best = max(items, key=lambda i: i["sentiment"]) if items else None
    worst = min(items, key=lambda i: i["sentiment"]) if items else None
    bias = "BULLISH" if score > 0.15 else ("BEARISH" if score < -0.15 else "NEUTRAL")
    outlook = {
        "BULLISH": "Positive momentum — buyers remain in control.",
        "BEARISH": "Weak tape — sellers dominate; watch for support or a catalyst.",
        "NEUTRAL": "Balanced sentiment — expect range-bound action near current levels.",
    }[bias]
    return {
        "symbol": symbol,
        "name": universe.instrument(symbol)["name"],
        "sentiment": round(score, 3),
        "bias": bias,
        "count": len(items),
        "positiveCount": len(positive_news),
        "negativeCount": len(negative_news),
        "topHeadline": best["headline"] if best else None,
        "worstHeadline": worst["headline"] if worst else None,
        "outlook": outlook,
        "summary": f"{len(positive_news)} bullish vs {len(negative_news)} bearish headlines in the last {len(items)} items.",
        "items": items,
    }
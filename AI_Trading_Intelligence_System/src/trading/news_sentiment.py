"""
News & Sentiment Engine — Simulated news feed with NLP sentiment scoring.
"""
# AUTO-DOCUMENTATION: logical comments: src/trading/news_sentiment.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import uuid
import math
import random
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from collections import defaultdict


# Purpose: Define the class `NewsArticle` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class NewsArticle:
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    title: str = ""
    summary: str = ""
    source: str = ""
    url: str = ""
    published_at: datetime = field(default_factory=datetime.now)
    symbols: List[str] = field(default_factory=list)
    sentiment_score: float = 0.0
    categories: List[str] = field(default_factory=list)
    importance: int = 3
    is_breaking: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "summary": self.summary,
            "source": self.source,
            "url": self.url,
            "published_at": self.published_at.isoformat(),
            "symbols": self.symbols,
            "sentiment_score": round(self.sentiment_score, 3),
            "categories": self.categories,
            "importance": self.importance,
            "is_breaking": self.is_breaking,
        }


# Purpose: Define the class `SentimentResult` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class SentimentResult:
    symbol: str = ""
    overall_score: float = 0.0
    positive_score: float = 0.0
    negative_score: float = 0.0
    neutral_score: float = 0.0
    key_phrases: List[str] = field(default_factory=list)
    sentiment_history: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "symbol": self.symbol,
            "overall_score": round(self.overall_score, 3),
            "positive_score": round(self.positive_score, 3),
            "negative_score": round(self.negative_score, 3),
            "neutral_score": round(self.neutral_score, 3),
            "key_phrases": self.key_phrases,
            "sentiment_history": self.sentiment_history,
        }


# Purpose: Define the class `NewsEngine` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class NewsEngine:
    POSITIVE_WORDS = {
        "surge", "soar", "rally", "gain", "profit", "bullish", "upgrade",
        "beat", "exceed", "record", "growth", "outperform", "strong",
        "positive", "optimistic", "breakout", "momentum", "recovery",
        "boom", "upbeat", "accelerate", "innovative", "partnership",
        "expansion", "dividend", "buyback", "milestone", "approval",
        "launch", "success", "impressive", "robust", "resilient",
        "upside", "undervalued", "opportunity", "thrive", "flourish",
        "surpass", "exceed", "advantage", "leadership", "promising",
    }
    NEGATIVE_WORDS = {
        "crash", "plunge", "drop", "loss", "bearish", "downgrade",
        "miss", "deficit", "decline", "underperform", "weak", "negative",
        "pessimistic", "breakdown", "selloff", "recession", "fear",
        "downturn", "slowdown", "warning", "risk", "lawsuit", "fraud",
        "bankruptcy", "default", "restructure", "layoff", "closure",
        "investigation", "penalty", "fine", "recall", "scandal",
        "downside", "overvalued", "threat", "struggle", "collapse",
        "plummet", "tumble", "sink", "erode", "deteriorate", "crisis",
    }
    CATEGORY_KEYWORDS = {
        "earnings": ["earnings", "revenue", "profit", "eps", "quarterly", "annual", "fiscal", "guidance"],
        "macro": ["fed", "interest rate", "inflation", "gdp", "unemployment", "treasury", "yield", "cpi", "ppi"],
        "sector": ["sector", "industry", "tech", "healthcare", "energy", "finance", "consumer", "industrial"],
        "ipo": ["ipo", "initial public offering", "listing", "debut", "spac", "going public"],
        "merger": ["merger", "acquisition", "acquire", "buyout", "takeover", "deal", "consolidation"],
        "regulation": ["regulation", "sec", "compliance", "antitrust", "policy", "legislation", "ban"],
        "crypto": ["bitcoin", "crypto", "ethereum", "blockchain", "defi", "nft", "token"],
        "commodity": ["oil", "gold", "silver", "copper", "wheat", "corn", "commodity", "crude"],
        "forex": ["dollar", "euro", "yen", "forex", "currency", "exchange rate", "fx"],
        "geopolitical": ["war", "sanction", "tariff", "trade war", "geopolitical", "conflict", "diplomacy"],
        "technical": ["support", "resistance", "breakout", "chart", "moving average", "rsi", "pattern"],
        "company": ["ceo", "cfo", "board", "shareholder", "dividend", "stock split", "restructuring"],
    }

    NEWS_TEMPLATES = {
        "positive_earnings": [
            "{symbol} Beats Q{quarter} Estimates, Shares Surge {pct}%",
            "{symbol} Reports Record Revenue of ${rev}B, Stock Soars",
            "{symbol} Earnings Beat Expectations; Raises Full-Year Guidance",
            "{symbol} Delivers Impressive Q{quarter} Results, Analysts Upgrade",
            "{symbol} Posts Strongest Quarter in History, Profits Jump {pct}%",
        ],
        "negative_earnings": [
            "{symbol} Misses Estimates, Shares Plunge {pct}%",
            "{symbol} Reports Disappointing Earnings, Stock Drops",
            "{symbol} Cuts Guidance After Weak Q{quarter} Results",
            "{symbol} Earnings Fall Short; Announces Cost-Cutting Measures",
            "{symbol} Posts Largest Quarterly Loss in {period} Years",
        ],
        "positive_news": [
            "{symbol} Announces Major Partnership with {partner}",
            "{symbol} Receives FDA Approval for New Product",
            "{symbol} Expands into {region} Market, Stock Rises",
            "{symbol} Launches Revolutionary New Product Line",
            "{symbol} Named to {list_name}, Shares Gain Momentum",
            "{symbol} Announces ${amount}B Share Buyback Program",
            "{symbol} Secures Major Government Contract Worth ${amount}B",
        ],
        "negative_news": [
            "{symbol} Faces Regulatory Scrutiny Over {issue}",
            "{symbol} Announces {count},000 Layoffs Amid Restructuring",
            "{symbol} Recalls Products Due to {issue}",
            "{symbol} Under Investigation for {issue}",
            "{symbol} Loses Key Customer, Stock Declines",
            "{symbol} Warns of Supply Chain Disruptions",
        ],
        "macro_positive": [
            "Fed Signals Potential Rate Cut, Markets Rally",
            "Inflation Cools to {pct}-Month Low, Treasury Yields Drop",
            "Job Market Remains Strong; Unemployment Falls to {pct}%",
            "GDP Growth Exceeds Expectations at {pct}% Annualized",
            "Trade Deal Progress Boosts Market Optimism",
        ],
        "macro_negative": [
            "Fed Hints at Rate Hike, Markets Sell Off",
            "Inflation Surges to {pct}-Month High, Recession Fears Grow",
            "Jobless Claims Rise; Labor Market Shows Weakness",
            "GDP Growth Slows to {pct}%, Below Expectations",
            "Trade Tensions Escalate, Investors Flee to Safety",
        ],
        "sector_news": [
            "{sector} Sector Leads Market Rally on Strong Earnings",
            "{sector} Stocks Slump as {reason} Concerns Mount",
            "{sector} Industry Sees Record {metric} in Q{quarter}",
            "Analysts Upgrade {sector} Sector Outlook to Overweight",
        ],
    }

    SOURCES = [
        "MarketWatch", "Bloomberg", "Reuters", "CNBC", "Financial Times",
        "WSJ", "Seeking Alpha", "Barron's", "Investor's Business Daily",
        "Yahoo Finance", "The Street", "Motley Fool", "Benzinga",
    ]

    PARTNERS = [
        "Microsoft", "Apple", "Google", "Amazon", "NVIDIA", "Tesla",
        "Meta", "Samsung", "Intel", "IBM", "Oracle", "Salesforce",
    ]

    REGIONS = ["Asia-Pacific", "Europe", "Latin America", "Middle East", "Africa"]
    ISSUES = ["data privacy", "antitrust", "environmental", "product safety", "accounting"]
    SECTORS = ["Technology", "Healthcare", "Energy", "Financial", "Consumer", "Industrial", "Utilities", "Real Estate"]
    LISTS = ["S&P 500", "Fortune 500", "Nasdaq-100", "Dow Jones", "Russell 1000"]

    def __init__(self):
        self._articles: Dict[str, NewsArticle] = {}
        self._sentiment_cache: Dict[str, SentimentResult] = {}
        self._historical_sentiment: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self._trend_topics: Dict[str, int] = defaultdict(int)
        self._seed = 42

    def _hash_seed(self, text: str) -> int:
        return int(hashlib.md5(text.encode()).hexdigest()[:8], 16)

    def generate_news(self, market_data: Dict[str, Any]) -> List[NewsArticle]:
        generated = []
        for symbol, data in market_data.items():
            price = data.get("price", 100.0)
            prev_price = data.get("prev_price", price * 0.99)
            change_pct = ((price - prev_price) / prev_price * 100) if prev_price else 0
            volume = data.get("volume", 1000000)
            rsi = data.get("rsi", 50.0)
            sector = data.get("sector", "Technology")

            is_earnings = data.get("is_earnings", False)
            articles_to_gen = 1
            if is_earnings:
                articles_to_gen = 2
            if abs(change_pct) > 5:
                articles_to_gen += 1
            if volume > data.get("avg_volume", volume) * 2 if data.get("avg_volume") else False:
                articles_to_gen += 1
            articles_to_gen = min(articles_to_gen, 4)

            for i in range(articles_to_gen):
                article = self._generate_article(
                    symbol, price, change_pct, volume, rsi, sector, is_earnings, i
                )
                if article:
                    self._articles[article.id] = article
                    generated.append(article)
                    for cat in article.categories:
                        self._trend_topics[cat] += 1
                    self._trend_topics[symbol] += 1

        return generated

    def _generate_article(
        self, symbol: str, price: float, change_pct: float,
        volume: int, rsi: float, sector: str,
        is_earnings: bool, variant: int
    ) -> Optional[NewsArticle]:
        seed_val = self._hash_seed(f"{symbol}_{datetime.now().strftime('%Y%m%d')}_{variant}")
        rng = random.Random(seed_val)
        quarter = rng.randint(1, 4)
        year = datetime.now().year

        if is_earnings:
            if change_pct >= 0:
                template_key = "positive_earnings"
            else:
                template_key = "negative_earnings"
        elif change_pct >= 2:
            template_key = "positive_news"
        elif change_pct <= -2:
            template_key = "negative_news"
        elif abs(change_pct) < 0.5:
            template_key = "macro_positive" if rng.random() > 0.5 else "macro_negative"
        else:
            template_key = f"{sector.lower()}_news" if rng.random() > 0.5 else "sector_news"

        templates = self.NEWS_TEMPLATES.get(template_key, self.NEWS_TEMPLATES["positive_news"])
        template = rng.choice(templates)

        replacements = {
            "{symbol}": symbol,
            "{quarter}": str(quarter),
            "{pct}": f"{abs(change_pct):.1f}",
            "{rev}": f"{rng.uniform(5, 100):.1f}",
            "{period}": str(rng.randint(2, 5)),
            "{partner}": rng.choice(self.PARTNERS),
            "{region}": rng.choice(self.REGIONS),
            "{issue}": rng.choice(self.ISSUES),
            "{count}": str(rng.randint(1, 10)),
            "{list_name}": rng.choice(self.LISTS),
            "{amount}": f"{rng.uniform(1, 50):.0f}",
            "{sector}": sector,
            "{reason}": rng.choice(["regulation", "supply chain", "demand", "competition"]),
            "{metric}": rng.choice(["revenue", "profit", "growth", "production"]),
            "{year}": str(year),
        }
        title = template
        for k, v in replacements.items():
            title = title.replace(k, v)

        sentiment = self._calculate_text_sentiment(title)
        base_sentiment = change_pct / 10.0
        final_sentiment = max(-1.0, min(1.0, (sentiment + base_sentiment) / 2.0))

        categories = self.categorize_article(title, title)
        importance = 3
        if is_earnings:
            importance = 5
        elif abs(change_pct) > 5:
            importance = 4
        elif abs(change_pct) > 2:
            importance = 3
        else:
            importance = 2

        is_breaking = abs(change_pct) > 4 or importance >= 4

        source = rng.choice(self.SOURCES)
        slug = title.lower().replace(" ", "-").replace(",", "").replace("'", "")[:50]
        url = f"https://www.{source.lower().replace(' ', '')}.com/news/{slug}"

        now = datetime.now()
        published_offset = rng.randint(0, 3600)
        published_at = now - timedelta(seconds=published_offset)

        summary_templates = [
            f"{symbol} saw significant movement as {title.lower()}",
            f"Investors reacted to news that {title.lower().lower()}. Analysts are closely monitoring the situation.",
            f"Market participants responded to {symbol}'s latest development: {title.lower()}",
            f"The market saw notable activity around {symbol} following reports that {title.lower()}",
        ]
        summary = rng.choice(summary_templates)

        article = NewsArticle(
            title=title,
            summary=summary,
            source=source,
            url=url,
            published_at=published_at,
            symbols=[symbol],
            sentiment_score=round(final_sentiment, 3),
            categories=categories,
            importance=importance,
            is_breaking=is_breaking,
        )

        self._update_historical_sentiment(symbol, final_sentiment)
        return article

    def _calculate_text_sentiment(self, text: str) -> float:
        words = text.lower().split()
        pos_count = sum(1 for w in words if w.strip(".,!?;:") in self.POSITIVE_WORDS)
        neg_count = sum(1 for w in words if w.strip(".,!?;:") in self.NEGATIVE_WORDS)
        total = pos_count + neg_count
        if total == 0:
            return 0.0
        return (pos_count - neg_count) / total

    def _update_historical_sentiment(self, symbol: str, score: float):
        now = datetime.now()
        self._historical_sentiment[symbol].append({
            "timestamp": now.isoformat(),
            "score": round(score, 3),
        })
        cutoff = now - timedelta(days=90)
        self._historical_sentiment[symbol] = [
            entry for entry in self._historical_sentiment[symbol]
            if datetime.fromisoformat(entry["timestamp"]) >= cutoff
        ]

    def get_news(
        self,
        symbols: Optional[List[str]] = None,
        categories: Optional[List[str]] = None,
        limit: int = 50,
    ) -> List[NewsArticle]:
        articles = list(self._articles.values())
        if symbols:
            sym_set = {s.upper() for s in symbols}
            articles = [a for a in articles if any(s in sym_set for s in a.symbols)]
        if categories:
            cat_set = {c.lower() for c in categories}
            articles = [a for a in articles if any(c.lower() in cat_set for c in a.categories)]
        articles.sort(key=lambda a: a.published_at, reverse=True)
        return articles[:limit]

    def get_breaking_news(self, limit: int = 10) -> List[NewsArticle]:
        breaking = [a for a in self._articles.values() if a.is_breaking]
        breaking.sort(key=lambda a: a.published_at, reverse=True)
        return breaking[:limit]

    def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        words = text.lower().split()
        clean_words = [w.strip(".,!?;:\"'()") for w in words]

        positive_found = [w for w in clean_words if w in self.POSITIVE_WORDS]
        negative_found = [w for w in clean_words if w in self.NEGATIVE_WORDS]

        pos_score = len(positive_found) / max(len(clean_words), 1)
        neg_score = len(negative_found) / max(len(clean_words), 1)
        neutral_score = 1.0 - min(pos_score + neg_score, 1.0)

        total = pos_score + neg_score
        if total > 0:
            overall = (pos_score - neg_score) / total
        else:
            overall = 0.0

        key_phrases = []
        for phrase in [
            "surge", "plunge", "record", "crash", "rally", "breakout",
            "selloff", "upgrade", "downgrade", "beat", "miss",
        ]:
            if phrase in text.lower():
                key_phrases.append(phrase)

        bigrams = []
        for i in range(len(clean_words) - 1):
            bigram = f"{clean_words[i]} {clean_words[i+1]}"
            if any(w in bigram for w in self.POSITIVE_WORDS | self.NEGATIVE_WORDS):
                bigrams.append(bigram)
        key_phrases.extend(bigrams[:3])

        return {
            "overall_score": round(overall, 3),
            "positive_score": round(min(pos_score * 5, 1.0), 3),
            "negative_score": round(min(neg_score * 5, 1.0), 3),
            "neutral_score": round(neutral_score, 3),
            "positive_words_found": positive_found,
            "negative_words_found": negative_found,
            "key_phrases": key_phrases,
            "text_length": len(text),
            "word_count": len(clean_words),
        }

    def get_sentiment(self, symbol: str) -> SentimentResult:
        symbol = symbol.upper()
        articles = [
            a for a in self._articles.values() if symbol in a.symbols
        ]
        if not articles:
            return SentimentResult(symbol=symbol)

        scores = [a.sentiment_score for a in articles]
        overall = sum(scores) / len(scores)
        positive = [s for s in scores if s > 0]
        negative = [s for s in scores if s < 0]
        neutral = [s for s in scores if s == 0]

        pos_avg = sum(positive) / len(positive) if positive else 0.0
        neg_avg = sum(negative) / len(negative) if negative else 0.0
        neu_avg = len(neutral) / max(len(scores), 1)

        all_key_phrases = []
        for article in articles:
            result = self.analyze_sentiment(article.title + " " + article.summary)
            all_key_phrases.extend(result.get("key_phrases", []))
        phrase_freq: Dict[str, int] = defaultdict(int)
        for p in all_key_phrases:
            phrase_freq[p] += 1
        top_phrases = [p for p, _ in sorted(phrase_freq.items(), key=lambda x: x[1], reverse=True)[:10]]

        history = self._historical_sentiment.get(symbol, [])
        recent_history = history[-30:]

        return SentimentResult(
            symbol=symbol,
            overall_score=round(overall, 3),
            positive_score=round(pos_avg, 3),
            negative_score=round(neg_avg, 3),
            neutral_score=round(neu_avg, 3),
            key_phrases=top_phrases,
            sentiment_history=recent_history,
        )

    def get_sentiment_trend(self, symbol: str, period: str = "7d") -> Dict[str, Any]:
        symbol = symbol.upper()
        period_days = {"1d": 1, "3d": 3, "7d": 7, "14d": 14, "30d": 30, "90d": 90}
        days = period_days.get(period, 7)
        cutoff = datetime.now() - timedelta(days=days)

        history = self._historical_sentiment.get(symbol, [])
        recent = [
            h for h in history
            if datetime.fromisoformat(h["timestamp"]) >= cutoff
        ]

        if not recent:
            return {
                "symbol": symbol,
                "period": period,
                "data_points": 0,
                "trend": "neutral",
                "avg_sentiment": 0.0,
                "min_sentiment": 0.0,
                "max_sentiment": 0.0,
                "current_sentiment": 0.0,
                "momentum": 0.0,
                "volatility": 0.0,
            }

        scores = [h["score"] for h in recent]
        avg = sum(scores) / len(scores)
        min_s = min(scores)
        max_s = max(scores)

        if len(scores) >= 2:
            first_half = scores[: len(scores) // 2]
            second_half = scores[len(scores) // 2 :]
            first_avg = sum(first_half) / len(first_half)
            second_avg = sum(second_half) / len(second_half)
            momentum = second_avg - first_avg
        else:
            momentum = 0.0

        if len(scores) >= 2:
            variance = sum((s - avg) ** 2 for s in scores) / len(scores)
            volatility = math.sqrt(variance)
        else:
            volatility = 0.0

        if momentum > 0.1:
            trend = "bullish"
        elif momentum < -0.1:
            trend = "bearish"
        elif abs(momentum) <= 0.05:
            trend = "neutral"
        else:
            trend = "slightly_bullish" if momentum > 0 else "slightly_bearish"

        return {
            "symbol": symbol,
            "period": period,
            "data_points": len(recent),
            "trend": trend,
            "avg_sentiment": round(avg, 3),
            "min_sentiment": round(min_s, 3),
            "max_sentiment": round(max_s, 3),
            "current_sentiment": round(scores[-1], 3),
            "momentum": round(momentum, 3),
            "volatility": round(volatility, 3),
        }

    def get_sector_sentiment(self, sector: str) -> Dict[str, Any]:
        sector_lower = sector.lower()
        sector_articles = []
        for article in self._articles.values():
            is_sector = any(
                sector_lower in cat.lower() for cat in article.categories
            )
            if not is_sector:
                for sym in article.symbols:
                    if sector_lower in sym.lower():
                        is_sector = True
                        break
            if is_sector:
                sector_articles.append(article)

        if not sector_articles:
            return {
                "sector": sector,
                "article_count": 0,
                "avg_sentiment": 0.0,
                "sentiment_label": "neutral",
                "top_stories": [],
                "sentiment_distribution": {"positive": 0, "negative": 0, "neutral": 0},
            }

        scores = [a.sentiment_score for a in sector_articles]
        avg = sum(scores) / len(scores)

        if avg > 0.2:
            label = "bullish"
        elif avg < -0.2:
            label = "bearish"
        else:
            label = "neutral"

        pos_count = sum(1 for s in scores if s > 0.1)
        neg_count = sum(1 for s in scores if s < -0.1)
        neu_count = len(scores) - pos_count - neg_count

        top_stories = sorted(sector_articles, key=lambda a: a.importance, reverse=True)[:5]

        return {
            "sector": sector,
            "article_count": len(sector_articles),
            "avg_sentiment": round(avg, 3),
            "sentiment_label": label,
            "min_sentiment": round(min(scores), 3),
            "max_sentiment": round(max(scores), 3),
            "top_stories": [a.to_dict() for a in top_stories],
            "sentiment_distribution": {
                "positive": pos_count,
                "negative": neg_count,
                "neutral": neu_count,
            },
        }

    def get_market_sentiment(self) -> Dict[str, Any]:
        if not self._articles:
            return {
                "overall_score": 0.0,
                "label": "neutral",
                "article_count": 0,
                "bullish_pct": 0.0,
                "bearish_pct": 0.0,
                "neutral_pct": 100.0,
                "top_movers": [],
                "sector_breakdown": {},
            }

        all_scores = [a.sentiment_score for a in self._articles.values()]
        avg = sum(all_scores) / len(all_scores)

        if avg > 0.2:
            label = "bullish"
        elif avg > 0.05:
            label = "slightly_bullish"
        elif avg < -0.2:
            label = "bearish"
        elif avg < -0.05:
            label = "slightly_bearish"
        else:
            label = "neutral"

        bullish = sum(1 for s in all_scores if s > 0.1)
        bearish = sum(1 for s in all_scores if s < -0.1)
        neutral = len(all_scores) - bullish - bearish
        total = len(all_scores)

        symbol_sentiment: Dict[str, List[float]] = defaultdict(list)
        for article in self._articles.values():
            for sym in article.symbols:
                symbol_sentiment[sym].append(article.sentiment_score)

        top_movers = []
        for sym, scores_list in symbol_sentiment.items():
            sym_avg = sum(scores_list) / len(scores_list)
            top_movers.append({
                "symbol": sym,
                "sentiment": round(sym_avg, 3),
                "articles": len(scores_list),
            })
        top_movers.sort(key=lambda x: abs(x["sentiment"]), reverse=True)

        sector_data: Dict[str, List[float]] = defaultdict(list)
        for article in self._articles.values():
            for cat in article.categories:
                if cat in self.CATEGORY_KEYWORDS or cat in [s.lower() for s in self.SECTORS]:
                    sector_data[cat].append(article.sentiment_score)

        sector_breakdown = {}
        for sector, scores_list in sector_data.items():
            sector_breakdown[sector] = round(sum(scores_list) / len(scores_list), 3)

        return {
            "overall_score": round(avg, 3),
            "label": label,
            "article_count": total,
            "bullish_pct": round(bullish / total * 100, 1),
            "bearish_pct": round(bearish / total * 100, 1),
            "neutral_pct": round(neutral / total * 100, 1),
            "top_movers": top_movers[:10],
            "sector_breakdown": sector_breakdown,
        }

    def categorize_article(self, title: str, summary: str) -> List[str]:
        text = f"{title} {summary}".lower()
        categories = []
        for category, keywords in self.CATEGORY_KEYWORDS.items():
            for kw in keywords:
                if kw in text:
                    categories.append(category)
                    break
        if not categories:
            categories.append("general")
        return categories

    def extract_symbols(self, text: str) -> List[str]:
        import re
        ticker_pattern = re.compile(r'\b([A-Z]{1,5})\b')
        potential_tickers = ticker_pattern.findall(text)

        known_tickers = set()
        for article in self._articles.values():
            for sym in article.symbols:
                known_tickers.add(sym.upper())

        found = []
        seen = set()
        for ticker in potential_tickers:
            if ticker in seen:
                continue
            seen.add(ticker)
            if ticker in known_tickers:
                found.append(ticker)
            elif ticker.isalpha() and len(ticker) <= 5:
                if not any(
                    word in ticker.lower()
                    for word in ["the", "and", "for", "are", "but", "not", "was", "has", "its", "this", "that"]
                ):
                    found.append(ticker)
        return found[:10]

    def get_trending_topics(self, limit: int = 10) -> List[Dict[str, Any]]:
        sorted_topics = sorted(
            self._trend_topics.items(), key=lambda x: x[1], reverse=True
        )[:limit]
        return [
            {"topic": topic, "mention_count": count}
            for topic, count in sorted_topics
        ]

    def get_sentiment_alerts(self, threshold: float = 0.8) -> List[Dict[str, Any]]:
        alerts = []
        symbol_sentiment: Dict[str, List[float]] = defaultdict(list)
        for article in self._articles.values():
            for sym in article.symbols:
                symbol_sentiment[sym].append(article.sentiment_score)

        for sym, scores in symbol_sentiment.items():
            if not scores:
                continue
            avg = sum(scores) / len(scores)
            if abs(avg) >= threshold:
                direction = "extremely_positive" if avg > 0 else "extremely_negative"
                recent_articles = [
                    a for a in self._articles.values() if sym in a.symbols
                ]
                recent_articles.sort(key=lambda a: a.published_at, reverse=True)
                alerts.append({
                    "symbol": sym,
                    "sentiment_score": round(avg, 3),
                    "direction": direction,
                    "threshold": threshold,
                    "article_count": len(scores),
                    "latest_headline": recent_articles[0].title if recent_articles else "",
                    "alert_time": datetime.now().isoformat(),
                })
        return alerts

    def get_historical_sentiment(self, symbol: str, days: int = 30) -> Dict[str, Any]:
        symbol = symbol.upper()
        cutoff = datetime.now() - timedelta(days=days)
        history = self._historical_sentiment.get(symbol, [])

        filtered = [
            h for h in history
            if datetime.fromisoformat(h["timestamp"]) >= cutoff
        ]

        if not filtered:
            return {
                "symbol": symbol,
                "days": days,
                "data_points": 0,
                "avg_sentiment": 0.0,
                "data": [],
            }

        scores = [h["score"] for h in filtered]
        avg = sum(scores) / len(scores)

        daily: Dict[str, List[float]] = defaultdict(list)
        for h in filtered:
            day = h["timestamp"][:10]
            daily[day].append(h["score"])

        daily_avg = {}
        for day, day_scores in sorted(daily.items()):
            daily_avg[day] = round(sum(day_scores) / len(day_scores), 3)

        return {
            "symbol": symbol,
            "days": days,
            "data_points": len(filtered),
            "avg_sentiment": round(avg, 3),
            "min_sentiment": round(min(scores), 3),
            "max_sentiment": round(max(scores), 3),
            "daily_average": daily_avg,
            "data": filtered[-100:],
        }

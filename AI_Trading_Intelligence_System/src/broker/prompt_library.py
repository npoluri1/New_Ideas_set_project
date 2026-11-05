"""
AI Prompt Library — 25 professional trading prompts organized by category.

Each prompt maps to a runnable in-app capability so the AI agent can execute it
against live (simulated) data instead of just echoing text. Categories follow the
professional desk structure: market analysis, risk, strategy, sentiment, execution.
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/prompt_library.py
# Purpose: Clickable prompt catalog for the AI assistant and /broker/ai/prompts endpoint;
# each entry declares which chat tool handles it and its template.
# Execution guide: constants first, then accessor functions.
from __future__ import annotations

from typing import Any, Dict, List, Optional

PROMPTS: List[Dict[str, Any]] = [
    # ── Market analysis & prediction ────────────────────────────────────────
    {"id": "regime", "category": "Market Analysis", "icon": "🌊",
     "title": "Market regime analysis",
     "template": "Analyze the current market regime for {SYMBOL} using multi-timeframe analysis. Identify trend direction, volatility regime, and key support/resistance levels with confidence scores.",
     "tool": "research", "defaults": {"SYMBOL": "NVDA"}},
    {"id": "forecast", "category": "Market Analysis", "icon": "🔮",
     "title": "Ensemble price forecast",
     "template": "Generate a short-term price forecast for {SYMBOL} combining technical indicators (RSI, MACD, Bollinger Bands), sentiment analysis, and order book depth. Output probability distributions for next 4h, 24h, 7d.",
     "tool": "research", "defaults": {"SYMBOL": "AAPL"}},
    {"id": "correlation", "category": "Market Analysis", "icon": "🔗",
     "title": "Correlation matrix & regime breaks",
     "template": "Compare the correlation matrix of {WATCHLIST} over rolling 30d, 90d and 365d windows. Flag any structural breaks or regime changes that could impact portfolio risk.",
     "tool": "pairs", "defaults": {"WATCHLIST": "US tech basket"}},
    {"id": "earnings_scan", "category": "Market Analysis", "icon": "📊",
     "title": "Earnings reaction scan",
     "template": "Scan all earnings reports from the last 24 hours. Extract beat/miss on revenue and EPS, guidance changes, management tone sentiment score, and immediate price reaction. Rank by signal strength.",
     "tool": "screener", "defaults": {}},
    {"id": "options_flow", "category": "Market Analysis", "icon": "🎯",
     "title": "Unusual options activity",
     "template": "Identify unusual options activity for {SYMBOL}: large block trades, unusual volume vs open interest, max pain zones, and implied volatility skew changes. Flag potential institutional positioning.",
     "tool": "options_chain", "defaults": {"SYMBOL": "SPY"}},

    # ── Risk management & portfolio optimization ────────────────────────────
    {"id": "montecarlo", "category": "Risk Management", "icon": "🎲",
     "title": "Monte Carlo portfolio simulation",
     "template": "Run Monte Carlo simulation (10,000 paths) for my current portfolio. Output: VaR (95%, 99%), CVaR, max drawdown distribution, and probability of hitting margin call under 3 volatility scenarios.",
     "tool": "risk_brief", "defaults": {}},
    {"id": "kelly", "category": "Risk Management", "icon": "📐",
     "title": "Kelly position sizing",
     "template": "Calculate the optimal Kelly fraction and fractional Kelly (0.25x, 0.5x) position sizes for my strategy given historical win rate, average win/loss ratio, and current account equity. Include drawdown-adjusted sizing.",
     "tool": "kelly", "defaults": {"WINRATE": 0.55, "AVGWIN": 1.8, "AVGLOSS": 1.0}},
    {"id": "stress", "category": "Risk Management", "icon": "🧨",
     "title": "Crisis stress test",
     "template": "Perform stress testing on my portfolio under historical crisis scenarios: 2008 GFC, 2020 COVID crash, 2022 rate hikes, and a custom scenario. Show P&L impact per asset and total.",
     "tool": "risk_brief", "defaults": {}},
    {"id": "bl_optimizer", "category": "Risk Management", "icon": "⚖️",
     "title": "Black-Litterman allocation",
     "template": "Given current market conditions, optimize my portfolio allocation using the Black-Litterman model with my views as constraints. Output recommended weights, expected returns, and diversification ratio improvement.",
     "tool": "portfolio", "defaults": {}},
    {"id": "tail_risk", "category": "Risk Management", "icon": "🐉",
     "title": "Tail risk decomposition",
     "template": "Analyze the tail risk of my portfolio: compute skew, kurtosis, conditional VaR, and expected shortfall. Identify which positions contribute most to tail risk and suggest hedging strategies.",
     "tool": "risk_brief", "defaults": {}},

    # ── Trading strategy development ────────────────────────────────────────
    {"id": "pairs", "category": "Strategy", "icon": "👯",
     "title": "Stat-arb pairs trading",
     "template": "Develop a statistical arbitrage pairs trading strategy for {PAIR}. Calculate cointegration test results, half-life of mean reversion, optimal entry/exit thresholds (z-score based), and backtest performance.",
     "tool": "pairs", "defaults": {"PAIR": "top-ranked pairs"}},
    {"id": "mean_reversion", "category": "Strategy", "icon": "🔄",
     "title": "Mean-reversion strategy design",
     "template": "Design a mean-reversion strategy for {ASSET_CLASS} with entry/exit rules based on RSI and Bollinger Bands, stop-loss/take-profit logic, position sizing, expected Sharpe ratio from backtest, and maximum drawdown.",
     "tool": "screener", "defaults": {"ASSET_CLASS": "US large-cap equities"}},
    {"id": "momentum_backtest", "category": "Strategy", "icon": "🏎️",
     "title": "Momentum breakout backtest",
     "template": "Backtest a momentum breakout strategy on {MARKET} using 52-week-high criteria. Account for slippage (0.5 bps), commission (0.1%), and market impact. Output equity curve, monthly returns, win rate by month, and parameter sensitivity.",
     "tool": "screener", "defaults": {"MARKET": "US equities"}},
    {"id": "factor_model", "category": "Strategy", "icon": "🧮",
     "title": "Multi-factor alpha model",
     "template": "Create a multi-factor model for the equity universe using factors: value (P/E, P/B), momentum (12-1M), quality (ROE, debt/equity), and sentiment. Output factor loadings, information coefficient, and combined alpha signal.",
     "tool": "live_signals", "defaults": {}},
    {"id": "exec_algo", "category": "Strategy", "icon": "🛠️",
     "title": "Execution algorithm (TWAP/VWAP)",
     "template": "Write a complete execution algorithm that handles order slicing (TWAP/VWAP), smart order routing across venues, latency optimization, and anti-gaming logic to minimize market impact.",
     "tool": "help", "defaults": {}},

    # ── Sentiment & news analysis ───────────────────────────────────────────
    {"id": "sentiment", "category": "Sentiment", "icon": "📰",
     "title": "Real-time news sentiment",
     "template": "Perform real-time sentiment analysis on all news articles and social posts mentioning {SYMBOL} in the last hour. Output sentiment score (-1 to +1), topic clusters, influential sources, and unusual narrative shifts.",
     "tool": "research", "defaults": {"SYMBOL": "AAPL"}},
    {"id": "fed_language", "category": "Sentiment", "icon": "🏛️",
     "title": "Fed language decoder",
     "template": "Extract and quantify dovish/hawkish language from the latest FOMC statement and speeches. Compare to historical language patterns and map to expected rate path probabilities using fed funds futures.",
     "tool": "market_overview", "defaults": {}},
    {"id": "insider", "category": "Sentiment", "icon": "🕵️",
     "title": "Insider trading monitor",
     "template": "Monitor insider trading filings (Form 4) for {SYMBOL}. Analyze insider buying vs selling patterns, cluster buying signals, executive vs director activity, and correlation with subsequent 30d/90d returns.",
     "tool": "research", "defaults": {"SYMBOL": "TSLA"}},
    {"id": "social_momentum", "category": "Sentiment", "icon": "📱",
     "title": "Social sentiment momentum",
     "template": "Track social media sentiment momentum for {ASSET}: posting volume, sentiment trajectory, key influencers' positions, and divergence between retail and institutional sentiment signals.",
     "tool": "research", "defaults": {"ASSET": "BTC-USD"}},
    {"id": "narratives", "category": "Sentiment", "icon": "🧠",
     "title": "Emerging narrative themes",
     "template": "Identify emerging narrative themes in financial media that could drive sector rotation. Track narrative adoption rate, capital flow signals, and historical precedent for similar narratives.",
     "tool": "market_overview", "defaults": {}},

    # ── Execution & real-time monitoring ────────────────────────────────────
    {"id": "orderbook_tox", "category": "Execution", "icon": "🌊",
     "title": "Order flow toxicity (VPIN)",
     "template": "Monitor order book imbalance for {SYMBOL} across venues. Detect large wall orders, spoofing patterns, iceberg orders, and sudden liquidity changes. Generate trade signals based on order flow toxicity (VPIN).",
     "tool": "depth", "defaults": {"SYMBOL": "AAPL"}},
    {"id": "vol_surface", "category": "Execution", "icon": "🏔️",
     "title": "Volatility surface monitor",
     "template": "Track real-time volatility surface changes for the option series of {SYMBOL}. Monitor IV rank changes, term structure shifts, skew changes, and unusual option flow. Alert on regime changes in implied vs realized volatility.",
     "tool": "options_chain", "defaults": {"SYMBOL": "SPY"}},
    {"id": "arb_scanner", "category": "Execution", "icon": "⚡",
     "title": "Cross-venue arbitrage scan",
     "template": "Build a real-time arbitrage scanner: detect price discrepancies across venues, calculate net arbitrage after fees/slippage, assess execution risk, and generate trade signals with confidence scores.",
     "tool": "pairs", "defaults": {}},
    {"id": "risk_dashboard", "category": "Execution", "icon": "🛡️",
     "title": "Real-time risk dashboard",
     "template": "Create a real-time risk dashboard tracking: portfolio Greeks, VaR breaches, concentration limits, correlation breakdowns, and liquidity coverage ratios. Alert on any limit violations.",
     "tool": "risk_brief", "defaults": {}},
    {"id": "conditional", "category": "Execution", "icon": "🗣️",
     "title": "Natural-language conditional order",
     "template": "Arm a rule like: buy 10 {SYMBOL} if RSI drops below 30 — or — sell 50 {SYMBOL} when price rises above 250. I will monitor it live and execute when the condition hits.",
     "tool": "conditional_order", "defaults": {"SYMBOL": "AAPL"}},
]


# Purpose: Full catalog grouped by category for the UI and quick-prompt strip.
def library() -> Dict[str, Any]:
    cats: Dict[str, List[Dict[str, Any]]] = {}
    for p in PROMPTS:
        cats.setdefault(p["category"], []).append(p)
    return {
        "count": len(PROMPTS),
        "categories": [
            {"name": name, "prompts": items}
            for name, items in cats.items()
        ],
    }


# Purpose: One prompt by id (404-safe lookup for the endpoint).
def by_id(prompt_id: str) -> Optional[Dict[str, Any]]:
    return next((p for p in PROMPTS if p["id"] == prompt_id), None)


# Purpose: Render a prompt template with defaults → a ready-to-send chat message.
def render(prompt_id: str, overrides: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    p = by_id(prompt_id)
    if not p:
        raise KeyError(prompt_id)
    vals = {**p.get("defaults", {}), **(overrides or {})}
    text = p["template"]
    for k, v in vals.items():
        text = text.replace("{" + k + "}", str(v))
    return {"id": p["id"], "title": p["title"], "tool": p["tool"], "message": text}

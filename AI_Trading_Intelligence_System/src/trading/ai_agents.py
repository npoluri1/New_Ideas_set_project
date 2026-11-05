"""
AI Trading Agents — Intelligent agents that analyze markets, manage portfolios,
execute strategies, and learn from outcomes. Uses the existing LLM + Agent framework.
"""
# AUTO-DOCUMENTATION: logical comments: src/trading/ai_agents.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import logging
import math
import statistics
from abc import ABC, abstractmethod
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Enums & Data Classes
# ---------------------------------------------------------------------------

# Purpose: Define the class `Action` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class Action(Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


# Purpose: Define the class `Trend` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class Trend(Enum):
    BULLISH = "BULLISH"
    BEARISH = "BEARISH"
    NEUTRAL = "NEUTRAL"


# Purpose: Define the class `TradingSignal` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class TradingSignal:
    symbol: str
    action: Action
    confidence: float
    reasoning: str
    strategy: str
    stop_loss: float = 0.0
    take_profit: float = 0.0
    position_size: float = 0.0
    urgency: float = 0.5
    timestamp: datetime = field(default_factory=datetime.utcnow)

    def __post_init__(self):
        self.confidence = max(0.0, min(1.0, self.confidence))
        self.urgency = max(0.0, min(1.0, self.urgency))


# Purpose: Define the class `AgentPerformance` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class AgentPerformance:
    agent_name: str
    total_signals: int = 0
    winning_signals: int = 0
    losing_signals: int = 0
    total_pnl: float = 0.0
    returns: List[float] = field(default_factory=list)

    @property
    def win_rate(self) -> float:
        return self.winning_signals / self.total_signals if self.total_signals else 0.0

    @property
    def avg_return(self) -> float:
        return statistics.mean(self.returns) if self.returns else 0.0

    @property
    def sharpe(self) -> float:
        if len(self.returns) < 2:
            return 0.0
        mean_r = statistics.mean(self.returns)
        std_r = statistics.stdev(self.returns)
        return mean_r / std_r if std_r else 0.0

    @property
    def max_drawdown(self) -> float:
        if not self.returns:
            return 0.0
        cumulative = 0.0
        peak = 0.0
        max_dd = 0.0
        for r in self.returns:
            cumulative += r
            peak = max(peak, cumulative)
            dd = peak - cumulative
            max_dd = max(max_dd, dd)
        return max_dd


# Purpose: Define the class `MarketAnalysis` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class MarketAnalysis:
    symbol: str
    trend: Trend
    strength: float
    support_levels: List[float]
    resistance_levels: List[float]
    key_factors: List[str]
    technical_score: float = 0.0
    fundamental_score: float = 0.0
    sentiment_score: float = 0.0

    @property
    def composite_score(self) -> float:
        return self.technical_score * 0.4 + self.fundamental_score * 0.3 + self.sentiment_score * 0.3


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

# Purpose: Define the function `_sma` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _sma(values: List[float], period: int) -> List[float]:
    if len(values) < period:
        return []
    result = []
    for i in range(period - 1, len(values)):
        result.append(sum(values[i - period + 1: i + 1]) / period)
    return result


# Purpose: Define the function `_ema` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _ema(values: List[float], period: int) -> List[float]:
    if not values:
        return []
    k = 2 / (period + 1)
    ema_vals = [values[0]]
    for v in values[1:]:
        ema_vals.append(v * k + ema_vals[-1] * (1 - k))
    return ema_vals


# Purpose: Define the function `_rsi` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _rsi(closes: List[float], period: int = 14) -> float:
    if len(closes) < period + 1:
        return 50.0
    deltas = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    gains = [d if d > 0 else 0.0 for d in deltas]
    losses = [-d if d < 0 else 0.0 for d in deltas]
    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


# Purpose: Define the function `_macd` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _macd(closes: List[float], fast: int = 12, slow: int = 26, signal: int = 9) -> Tuple[float, float, float]:
    if len(closes) < slow:
        return 0.0, 0.0, 0.0
    ema_fast = _ema(closes, fast)
    ema_slow = _ema(closes, slow)
    macd_line = [ema_fast[i] - ema_slow[i] for i in range(len(closes))]
    signal_line = _ema(macd_line, signal)
    histogram = macd_line[-1] - signal_line[-1]
    return macd_line[-1], signal_line[-1], histogram


# Purpose: Define the function `_bollinger_bands` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _bollinger_bands(closes: List[float], period: int = 20, num_std: float = 2.0) -> Tuple[float, float, float]:
    if len(closes) < period:
        mid = closes[-1] if closes else 0.0
        return mid, mid, mid
    recent = closes[-period:]
    mid = sum(recent) / period
    std = statistics.stdev(recent) if len(recent) > 1 else 0.0
    return mid - num_std * std, mid, mid + num_std * std


# Purpose: Define the function `_adx` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _adx(highs: List[float], lows: List[float], closes: List[float], period: int = 14) -> float:
    if len(closes) < period + 1:
        return 0.0
    tr_list, plus_dm, minus_dm = [], [], []
    for i in range(1, len(closes)):
        h, l, pc = highs[i], lows[i], closes[i - 1]
        tr_list.append(max(h - l, abs(h - pc), abs(l - pc)))
        up = highs[i] - highs[i - 1]
        down = lows[i - 1] - lows[i]
        plus_dm.append(up if up > down and up > 0 else 0.0)
        minus_dm.append(down if down > up and down > 0 else 0.0)
    atr = sum(tr_list[-period:]) / period
    if atr == 0:
        return 0.0
    plus_di = (sum(plus_dm[-period:]) / period) / atr * 100
    minus_di = (sum(minus_dm[-period:]) / period) / atr * 100
    denom = plus_di + minus_di
    if denom == 0:
        return 0.0
    dx = abs(plus_di - minus_di) / denom * 100
    return dx


# Purpose: Define the function `_atr` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _atr(highs: List[float], lows: List[float], closes: List[float], period: int = 14) -> float:
    if len(closes) < 2:
        return 0.0
    tr_list = []
    for i in range(1, len(closes)):
        h, l, pc = highs[i], lows[i], closes[i - 1]
        tr_list.append(max(h - l, abs(h - pc), abs(l - pc)))
    if len(tr_list) < period:
        return sum(tr_list) / len(tr_list) if tr_list else 0.0
    return sum(tr_list[-period:]) / period


# Purpose: Define the function `_stochastic` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _stochastic(highs: List[float], lows: List[float], closes: List[float], k_period: int = 14) -> float:
    if len(closes) < k_period:
        return 50.0
    recent_high = max(highs[-k_period:])
    recent_low = min(lows[-k_period:])
    denom = recent_high - recent_low
    if denom == 0:
        return 50.0
    return (closes[-1] - recent_low) / denom * 100


# ---------------------------------------------------------------------------
# Abstract base
# ---------------------------------------------------------------------------

# Purpose: Define the class `BaseTradingAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class BaseTradingAgent(ABC):
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
        self.performance = AgentPerformance(agent_name=name)

    @abstractmethod
    def analyze(self, market_data: Dict[str, Any]) -> MarketAnalysis:
        ...

    @abstractmethod
    def generate_signal(self, market_data: Dict[str, Any]) -> TradingSignal:
        ...

    def on_trade_result(self, result: Dict[str, Any]) -> None:
        self.performance.total_signals += 1
        pnl = result.get("pnl", 0.0)
        self.performance.total_pnl += pnl
        self.performance.returns.append(result.get("return_pct", 0.0))
        if pnl > 0:
            self.performance.winning_signals += 1
        elif pnl < 0:
            self.performance.losing_signals += 1


# ---------------------------------------------------------------------------
# Trend Following Agent
# ---------------------------------------------------------------------------

# Purpose: Define the class `TrendFollowingAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TrendFollowingAgent(BaseTradingAgent):
    def __init__(self):
        super().__init__(
            name="TrendFollowing",
            description="Follows trends using MA crossovers, ADX strength, and Ichimoku cloud logic.",
        )

    def analyze(self, market_data: Dict[str, Any]) -> MarketAnalysis:
        closes = market_data.get("close", [])
        highs = market_data.get("high", [])
        lows = market_data.get("low", [])
        symbol = market_data.get("symbol", "UNKNOWN")

        sma_short = _sma(closes, 20)
        sma_long = _sma(closes, 50)
        ema_9 = _ema(closes, 9)
        ema_21 = _ema(closes, 21)
        adx = _adx(highs, lows, closes)
        atr_val = _atr(highs, lows, closes)

        bullish_signals = 0
        bearish_signals = 0
        key_factors: List[str] = []

        if sma_short and sma_long:
            if sma_short[-1] > sma_long[-1]:
                bullish_signals += 1
                key_factors.append("SMA20 > SMA50 (Golden Cross)")
            else:
                bearish_signals += 1
                key_factors.append("SMA20 < SMA50 (Death Cross)")

        if ema_9 and ema_21:
            if ema_9[-1] > ema_21[-1]:
                bullish_signals += 1
                key_factors.append("EMA9 > EMA21")
            else:
                bearish_signals += 1
                key_factors.append("EMA9 < EMA21")

        if adx > 25:
            key_factors.append(f"Strong trend (ADX={adx:.1f})")
        else:
            key_factors.append(f"Weak trend (ADX={adx:.1f})")

        price = closes[-1] if closes else 0.0
        if sma_short and sma_long:
            above_cloud = price > max(sma_short[-1], sma_long[-1])
            below_cloud = price < min(sma_short[-1], sma_long[-1])
            if above_cloud:
                bullish_signals += 1
                key_factors.append("Price above Ichimoku cloud")
            elif below_cloud:
                bearish_signals += 1
                key_factors.append("Price below Ichimoku cloud")

        trend_strength = min(adx / 100.0, 1.0) if adx > 0 else 0.3
        if bullish_signals > bearish_signals:
            trend = Trend.BULLISH
            tech_score = 0.5 + 0.5 * (bullish_signals / max(bullish_signals + bearish_signals, 1))
        elif bearish_signals > bullish_signals:
            trend = Trend.BEARISH
            tech_score = 0.5 - 0.5 * (bearish_signals / max(bullish_signals + bearish_signals, 1))
        else:
            trend = Trend.NEUTRAL
            tech_score = 0.5

        support = [round(sma_long[-1] - 2 * atr_val, 2)] if sma_long and atr_val else [round(price * 0.95, 2)]
        resistance = [round(sma_short[-1] + 2 * atr_val, 2)] if sma_short and atr_val else [round(price * 1.05, 2)]

        return MarketAnalysis(
            symbol=symbol,
            trend=trend,
            strength=trend_strength,
            support_levels=support,
            resistance_levels=resistance,
            key_factors=key_factors,
            technical_score=max(0, min(1, tech_score)),
        )

    def generate_signal(self, market_data: Dict[str, Any]) -> TradingSignal:
        analysis = self.analyze(market_data)
        closes = market_data.get("close", [])
        symbol = market_data.get("symbol", "UNKNOWN")
        price = closes[-1] if closes else 0.0

        if analysis.trend == Trend.BULLISH and analysis.strength > 0.3:
            action = Action.BUY
            confidence = min(analysis.strength * analysis.technical_score + 0.2, 1.0)
        elif analysis.trend == Trend.BEARISH and analysis.strength > 0.3:
            action = Action.SELL
            confidence = min(analysis.strength * (1 - analysis.technical_score) + 0.2, 1.0)
        else:
            action = Action.HOLD
            confidence = 0.3

        atr_val = _atr(market_data.get("high", []), market_data.get("low", []), closes)
        sl = round(price - 2 * atr_val, 2) if atr_val else round(price * 0.95, 2)
        tp = round(price + 3 * atr_val, 2) if atr_val else round(price * 1.08, 2)

        return TradingSignal(
            symbol=symbol,
            action=action,
            confidence=confidence,
            reasoning=f"Trend: {analysis.trend.value}, ADX={analysis.strength:.2f}. " + "; ".join(analysis.key_factors[:3]),
            strategy=self.name,
            stop_loss=sl,
            take_profit=tp,
            position_size=round(confidence * 0.25, 4),
            urgency=min(analysis.strength, 1.0),
        )


# ---------------------------------------------------------------------------
# Mean Reversion Agent
# ---------------------------------------------------------------------------

# Purpose: Define the class `MeanReversionAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MeanReversionAgent(BaseTradingAgent):
    def __init__(self):
        super().__init__(
            name="MeanReversion",
            description="Identifies overextended prices via Bollinger Bands, RSI extremes, and Z-score.",
        )

    def analyze(self, market_data: Dict[str, Any]) -> MarketAnalysis:
        closes = market_data.get("close", [])
        symbol = market_data.get("symbol", "UNKNOWN")
        rsi = _rsi(closes)
        lower, mid, upper = _bollinger_bands(closes)
        price = closes[-1] if closes else 0.0

        if len(closes) >= 20:
            mean_20 = sum(closes[-20:]) / 20
            std_20 = statistics.stdev(closes[-20:]) if len(closes) >= 20 else 1.0
            z_score = (price - mean_20) / std_20 if std_20 > 0 else 0.0
        else:
            z_score = 0.0

        key_factors: List[str] = []
        bullish_signals = 0
        bearish_signals = 0

        if price <= lower:
            bullish_signals += 2
            key_factors.append(f"Price at lower Bollinger Band ({lower:.2f})")
        elif price >= upper:
            bearish_signals += 2
            key_factors.append(f"Price at upper Bollinger Band ({upper:.2f})")

        if rsi < 30:
            bullish_signals += 1
            key_factors.append(f"RSI oversold ({rsi:.1f})")
        elif rsi > 70:
            bearish_signals += 1
            key_factors.append(f"RSI overbought ({rsi:.1f})")

        if z_score < -2:
            bullish_signals += 1
            key_factors.append(f"Z-score extreme low ({z_score:.2f})")
        elif z_score > 2:
            bearish_signals += 1
            key_factors.append(f"Z-score extreme high ({z_score:.2f})")

        bb_width = (upper - lower) / mid if mid else 0.0
        key_factors.append(f"BB width: {bb_width:.4f}")

        if bullish_signals > bearish_signals:
            trend = Trend.BULLISH
            strength = min(bullish_signals / 4, 1.0)
            tech_score = 0.5 + strength * 0.4
        elif bearish_signals > bullish_signals:
            trend = Trend.BEARISH
            strength = min(bearish_signals / 4, 1.0)
            tech_score = 0.5 - strength * 0.4
        else:
            trend = Trend.NEUTRAL
            strength = 0.2
            tech_score = 0.5

        return MarketAnalysis(
            symbol=symbol,
            trend=trend,
            strength=strength,
            support_levels=[round(lower, 2)],
            resistance_levels=[round(upper, 2)],
            key_factors=key_factors,
            technical_score=max(0, min(1, tech_score)),
        )

    def generate_signal(self, market_data: Dict[str, Any]) -> TradingSignal:
        analysis = self.analyze(market_data)
        closes = market_data.get("close", [])
        symbol = market_data.get("symbol", "UNKNOWN")
        price = closes[-1] if closes else 0.0

        if analysis.trend == Trend.BULLISH:
            action = Action.BUY
            confidence = min(analysis.strength + 0.15, 1.0)
        elif analysis.trend == Trend.BEARISH:
            action = Action.SELL
            confidence = min(analysis.strength + 0.15, 1.0)
        else:
            action = Action.HOLD
            confidence = 0.25

        lower, mid, upper = _bollinger_bands(closes)
        sl = round(price - 1.5 * (upper - lower), 2) if upper != lower else round(price * 0.95, 2)
        tp = round(mid, 2)

        return TradingSignal(
            symbol=symbol,
            action=action,
            confidence=confidence,
            reasoning=f"Mean reversion: {analysis.trend.value}. " + "; ".join(analysis.key_factors[:3]),
            strategy=self.name,
            stop_loss=sl,
            take_profit=tp,
            position_size=round(confidence * 0.20, 4),
            urgency=0.6 if abs(analysis.composite_score - 0.5) > 0.3 else 0.4,
        )


# ---------------------------------------------------------------------------
# Momentum Agent
# ---------------------------------------------------------------------------

# Purpose: Define the class `MomentumAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MomentumAgent(BaseTradingAgent):
    def __init__(self):
        super().__init__(
            name="Momentum",
            description="Rides momentum via RSI, MACD, volume surges, and relative strength.",
        )

    def analyze(self, market_data: Dict[str, Any]) -> MarketAnalysis:
        closes = market_data.get("close", [])
        highs = market_data.get("high", [])
        lows = market_data.get("low", [])
        volumes = market_data.get("volume", [])
        symbol = market_data.get("symbol", "UNKNOWN")

        rsi = _rsi(closes)
        macd_val, signal_val, histogram = _macd(closes)
        stoch = _stochastic(highs, lows, closes)

        key_factors: List[str] = []
        score = 0.5

        if macd_val > signal_val and histogram > 0:
            score += 0.15
            key_factors.append("MACD bullish crossover")
        elif macd_val < signal_val and histogram < 0:
            score -= 0.15
            key_factors.append("MACD bearish crossover")

        if rsi > 50:
            score += 0.1
            key_factors.append(f"Bullish RSI ({rsi:.1f})")
        else:
            score -= 0.1
            key_factors.append(f"Bearish RSI ({rsi:.1f})")

        if stoch > 80:
            score -= 0.1
            key_factors.append(f"Stochastic overbought ({stoch:.1f})")
        elif stoch < 20:
            score += 0.1
            key_factors.append(f"Stochastic oversold ({stoch:.1f})")

        if len(volumes) >= 20 and volumes[-1] > 0:
            avg_vol = sum(volumes[-20:]) / 20
            vol_ratio = volumes[-1] / avg_vol if avg_vol > 0 else 1.0
            if vol_ratio > 1.5:
                key_factors.append(f"Volume surge ({vol_ratio:.2f}x avg)")
                score += 0.1 * (1 if score > 0.5 else -1)
            elif vol_ratio < 0.5:
                key_factors.append(f"Low volume ({vol_ratio:.2f}x avg)")

        if len(closes) >= 20:
            mom_20 = (closes[-1] / closes[-20] - 1) * 100
            key_factors.append(f"20-period momentum: {mom_20:+.2f}%")
            if mom_20 > 5:
                score += 0.1
            elif mom_20 < -5:
                score -= 0.1

        if score > 0.55:
            trend = Trend.BULLISH
        elif score < 0.45:
            trend = Trend.BEARISH
        else:
            trend = Trend.NEUTRAL

        strength = abs(score - 0.5) * 2

        price = closes[-1] if closes else 0.0
        atr_val = _atr(highs, lows, closes)

        return MarketAnalysis(
            symbol=symbol,
            trend=trend,
            strength=strength,
            support_levels=[round(price - 2 * atr_val, 2)] if atr_val else [round(price * 0.95, 2)],
            resistance_levels=[round(price + 2 * atr_val, 2)] if atr_val else [round(price * 1.05, 2)],
            key_factors=key_factors,
            technical_score=max(0, min(1, score)),
        )

    def generate_signal(self, market_data: Dict[str, Any]) -> TradingSignal:
        analysis = self.analyze(market_data)
        closes = market_data.get("close", [])
        symbol = market_data.get("symbol", "UNKNOWN")
        price = closes[-1] if closes else 0.0

        if analysis.trend == Trend.BULLISH:
            action = Action.BUY
            confidence = min(analysis.composite_score + 0.1, 1.0)
        elif analysis.trend == Trend.BEARISH:
            action = Action.SELL
            confidence = min((1 - analysis.composite_score) + 0.1, 1.0)
        else:
            action = Action.HOLD
            confidence = 0.35

        atr_val = _atr(market_data.get("high", []), market_data.get("low", []), closes)

        return TradingSignal(
            symbol=symbol,
            action=action,
            confidence=confidence,
            reasoning=f"Momentum: {analysis.trend.value}. " + "; ".join(analysis.key_factors[:3]),
            strategy=self.name,
            stop_loss=round(price - 1.5 * atr_val, 2) if atr_val else round(price * 0.95, 2),
            take_profit=round(price + 2.5 * atr_val, 2) if atr_val else round(price * 1.08, 2),
            position_size=round(confidence * 0.22, 4),
            urgency=analysis.strength,
        )


# ---------------------------------------------------------------------------
# Sentiment Agent
# ---------------------------------------------------------------------------

# Purpose: Define the class `SentimentAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class SentimentAgent(BaseTradingAgent):
    def __init__(self):
        super().__init__(
            name="Sentiment",
            description="Reads market mood via news sentiment, fear/greed, put/call, and VIX.",
        )

    def analyze(self, market_data: Dict[str, Any]) -> MarketAnalysis:
        symbol = market_data.get("symbol", "UNKNOWN")
        closes = market_data.get("close", [])

        news_sentiment = market_data.get("news_sentiment", 0.0)
        fear_greed = market_data.get("fear_greed_index", 50.0)
        put_call_ratio = market_data.get("put_call_ratio", 1.0)
        vix = market_data.get("vix", 20.0)

        key_factors: List[str] = []
        score = 0.5

        if news_sentiment > 0.3:
            score += 0.2
            key_factors.append(f"Positive news sentiment ({news_sentiment:.2f})")
        elif news_sentiment < -0.3:
            score -= 0.2
            key_factors.append(f"Negative news sentiment ({news_sentiment:.2f})")
        else:
            key_factors.append(f"Neutral news sentiment ({news_sentiment:.2f})")

        if fear_greed < 25:
            score += 0.15
            key_factors.append(f"Extreme fear ({fear_greed:.0f}) — contrarian bullish")
        elif fear_greed > 75:
            score -= 0.15
            key_factors.append(f"Extreme greed ({fear_greed:.0f}) — contrarian bearish")
        else:
            key_factors.append(f"Fear/Greed index: {fear_greed:.0f}")

        if put_call_ratio > 1.2:
            score += 0.1
            key_factors.append(f"High put/call ratio ({put_call_ratio:.2f}) — bearish sentiment, contrarian buy")
        elif put_call_ratio < 0.7:
            score -= 0.1
            key_factors.append(f"Low put/call ratio ({put_call_ratio:.2f}) — complacency")

        if vix > 30:
            score += 0.05
            key_factors.append(f"High VIX ({vix:.1f}) — volatility spike")
        elif vix < 15:
            score -= 0.05
            key_factors.append(f"Low VIX ({vix:.1f}) — complacency")
        else:
            key_factors.append(f"VIX: {vix:.1f}")

        if score > 0.55:
            trend = Trend.BULLISH
        elif score < 0.45:
            trend = Trend.BEARISH
        else:
            trend = Trend.NEUTRAL

        strength = abs(score - 0.5) * 2
        price = closes[-1] if closes else 100.0

        return MarketAnalysis(
            symbol=symbol,
            trend=trend,
            strength=strength,
            support_levels=[round(price * 0.92, 2)],
            resistance_levels=[round(price * 1.08, 2)],
            key_factors=key_factors,
            sentiment_score=max(0, min(1, score)),
        )

    def generate_signal(self, market_data: Dict[str, Any]) -> TradingSignal:
        analysis = self.analyze(market_data)
        closes = market_data.get("close", [])
        symbol = market_data.get("symbol", "UNKNOWN")
        price = closes[-1] if closes else 100.0

        if analysis.trend == Trend.BULLISH:
            action = Action.BUY
            confidence = min(analysis.strength * 0.8 + 0.15, 1.0)
        elif analysis.trend == Trend.BEARISH:
            action = Action.SELL
            confidence = min(analysis.strength * 0.8 + 0.15, 1.0)
        else:
            action = Action.HOLD
            confidence = 0.3

        vix = market_data.get("vix", 20.0)
        vol_mult = max(vix / 20, 0.5)

        return TradingSignal(
            symbol=symbol,
            action=action,
            confidence=confidence,
            reasoning=f"Sentiment: {analysis.trend.value}. " + "; ".join(analysis.key_factors[:3]),
            strategy=self.name,
            stop_loss=round(price * (1 - 0.03 * vol_mult), 2),
            take_profit=round(price * (1 + 0.05 * vol_mult), 2),
            position_size=round(confidence * 0.15, 4),
            urgency=0.7 if analysis.strength > 0.6 else 0.4,
        )


# ---------------------------------------------------------------------------
# Value Agent
# ---------------------------------------------------------------------------

# Purpose: Define the class `ValueAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ValueAgent(BaseTradingAgent):
    def __init__(self):
        super().__init__(
            name="Value",
            description="Finds undervalued assets via P/E, P/B, DCF, and dividend yield.",
        )

    def analyze(self, market_data: Dict[str, Any]) -> MarketAnalysis:
        symbol = market_data.get("symbol", "UNKNOWN")
        closes = market_data.get("close", [])

        pe_ratio = market_data.get("pe_ratio", 15.0)
        pb_ratio = market_data.get("pb_ratio", 1.5)
        dividend_yield = market_data.get("dividend_yield", 0.02)
        earnings_growth = market_data.get("earnings_growth", 0.05)
        fair_value = market_data.get("fair_value")
        debt_to_equity = market_data.get("debt_to_equity", 0.5)
        roe = market_data.get("roe", 0.12)
        price = closes[-1] if closes else 100.0

        key_factors: List[str] = []
        score = 0.5

        if fair_value and fair_value > 0:
            upside = (fair_value - price) / fair_value
            if upside > 0.2:
                score += 0.25
                key_factors.append(f"DCF upside {upside * 100:.1f}% (fair value ${fair_value:.2f})")
            elif upside < -0.1:
                score -= 0.2
                key_factors.append(f"Overvalued by {abs(upside) * 100:.1f}%")
            else:
                key_factors.append(f"Fairly valued (DCF gap: {upside * 100:.1f}%)")
        else:
            if pe_ratio < 12:
                score += 0.15
                key_factors.append(f"Low P/E ({pe_ratio:.1f})")
            elif pe_ratio > 25:
                score -= 0.1
                key_factors.append(f"High P/E ({pe_ratio:.1f})")
            else:
                key_factors.append(f"P/E: {pe_ratio:.1f}")

        if pb_ratio < 1.0:
            score += 0.1
            key_factors.append(f"Trading below book value (P/B={pb_ratio:.2f})")
        elif pb_ratio > 3.0:
            score -= 0.1
            key_factors.append(f"High P/B ({pb_ratio:.2f})")

        if dividend_yield > 0.04:
            score += 0.1
            key_factors.append(f"High dividend yield ({dividend_yield * 100:.1f}%)")

        if debt_to_equity > 1.5:
            score -= 0.1
            key_factors.append(f"High debt (D/E={debt_to_equity:.2f})")
        elif debt_to_equity < 0.3:
            score += 0.05
            key_factors.append(f"Low debt (D/E={debt_to_equity:.2f})")

        if roe > 0.15:
            score += 0.1
            key_factors.append(f"Strong ROE ({roe * 100:.1f}%)")

        if earnings_growth > 0.15:
            score += 0.1
            key_factors.append(f"Strong earnings growth ({earnings_growth * 100:.1f}%)")
        elif earnings_growth < 0:
            score -= 0.1
            key_factors.append(f"Negative earnings growth ({earnings_growth * 100:.1f}%)")

        if score > 0.55:
            trend = Trend.BULLISH
        elif score < 0.45:
            trend = Trend.BEARISH
        else:
            trend = Trend.NEUTRAL

        strength = abs(score - 0.5) * 2

        return MarketAnalysis(
            symbol=symbol,
            trend=trend,
            strength=strength,
            support_levels=[round(price * 0.88, 2)],
            resistance_levels=[fair_value if fair_value else round(price * 1.15, 2)],
            key_factors=key_factors,
            fundamental_score=max(0, min(1, score)),
        )

    def generate_signal(self, market_data: Dict[str, Any]) -> TradingSignal:
        analysis = self.analyze(market_data)
        closes = market_data.get("close", [])
        symbol = market_data.get("symbol", "UNKNOWN")
        price = closes[-1] if closes else 100.0

        if analysis.trend == Trend.BULLISH:
            action = Action.BUY
            confidence = min(analysis.fundamental_score + 0.1, 1.0)
        elif analysis.trend == Trend.BEARISH:
            action = Action.SELL
            confidence = min((1 - analysis.fundamental_score) + 0.1, 1.0)
        else:
            action = Action.HOLD
            confidence = 0.35

        fair_value = market_data.get("fair_value", price * 1.1)
        return TradingSignal(
            symbol=symbol,
            action=action,
            confidence=confidence,
            reasoning=f"Value: {analysis.trend.value}. " + "; ".join(analysis.key_factors[:3]),
            strategy=self.name,
            stop_loss=round(price * 0.88, 2),
            take_profit=round(fair_value, 2) if fair_value else round(price * 1.15, 2),
            position_size=round(confidence * 0.25, 4),
            urgency=0.3,
        )


# ---------------------------------------------------------------------------
# Arbitrage Agent
# ---------------------------------------------------------------------------

# Purpose: Define the class `ArbitrageAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ArbitrageAgent(BaseTradingAgent):
    def __init__(self):
        super().__init__(
            name="Arbitrage",
            description="Exploits cross-exchange price gaps and correlation breakdowns.",
        )

    def analyze(self, market_data: Dict[str, Any]) -> MarketAnalysis:
        symbol = market_data.get("symbol", "UNKNOWN")

        exchange_a_price = market_data.get("exchange_a_price", 0.0)
        exchange_b_price = market_data.get("exchange_b_price", 0.0)
        correlation = market_data.get("correlation_with_benchmark", 0.5)
        historical_spread_mean = market_data.get("historical_spread_mean", 0.0)
        historical_spread_std = market_data.get("historical_spread_std", 1.0)

        key_factors: List[str] = []
        score = 0.5
        strength = 0.0

        if exchange_a_price and exchange_b_price:
            spread = abs(exchange_a_price - exchange_b_price)
            mid_price = (exchange_a_price + exchange_b_price) / 2
            spread_pct = spread / mid_price if mid_price > 0 else 0

            if historical_spread_std > 0:
                z = (spread - historical_spread_mean) / historical_spread_std
            else:
                z = 0.0

            if z > 2:
                key_factors.append(f"Spread z-score={z:.2f} — strong arbitrage opportunity")
                strength = min(z / 4, 1.0)
                score = 0.65
            elif z < -2:
                key_factors.append(f"Spread z-score={z:.2f} — inverse arbitrage")
                strength = min(abs(z) / 4, 1.0)
                score = 0.35
            else:
                key_factors.append(f"Spread z-score={z:.2f} — within normal range")

            key_factors.append(f"Cross-exchange spread: ${spread:.2f} ({spread_pct * 100:.3f}%)")
        else:
            key_factors.append("Insufficient cross-exchange data")

        if correlation < 0.3:
            key_factors.append(f"Low correlation ({correlation:.2f}) — possible decorrelation trade")
            strength = max(strength, 0.4)
        elif correlation > 0.85:
            key_factors.append(f"High correlation ({correlation:.2f}) — pairs trade candidate")
            strength = max(strength, 0.5)

        if strength == 0:
            strength = 0.1
            key_factors.append("No significant arbitrage signals")

        trend = Trend.NEUTRAL

        return MarketAnalysis(
            symbol=symbol,
            trend=trend,
            strength=strength,
            support_levels=[],
            resistance_levels=[],
            key_factors=key_factors,
            technical_score=max(0, min(1, score)),
        )

    def generate_signal(self, market_data: Dict[str, Any]) -> TradingSignal:
        analysis = self.analyze(market_data)
        symbol = market_data.get("symbol", "UNKNOWN")
        closes = market_data.get("close", [])
        price = closes[-1] if closes else 100.0

        if analysis.strength > 0.5:
            action = Action.BUY
            confidence = min(analysis.strength * 0.9, 1.0)
        elif analysis.strength > 0.3:
            action = Action.HOLD
            confidence = 0.4
        else:
            action = Action.HOLD
            confidence = 0.2

        return TradingSignal(
            symbol=symbol,
            action=action,
            confidence=confidence,
            reasoning=f"Arbitrage: strength={analysis.strength:.2f}. " + "; ".join(analysis.key_factors[:3]),
            strategy=self.name,
            stop_loss=round(price * 0.995, 2),
            take_profit=round(price * 1.005, 2),
            position_size=round(confidence * 0.30, 4),
            urgency=analysis.strength,
        )


# ---------------------------------------------------------------------------
# Risk Parity Agent
# ---------------------------------------------------------------------------

# Purpose: Define the class `RiskParityAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RiskParityAgent(BaseTradingAgent):
    def __init__(self):
        super().__init__(
            name="RiskParity",
            description="Targets equal risk contribution across assets with volatility targeting.",
        )

    def analyze(self, market_data: Dict[str, Any]) -> MarketAnalysis:
        symbol = market_data.get("symbol", "UNKNOWN")
        closes = market_data.get("close", [])
        highs = market_data.get("high", [])
        lows = market_data.get("low", [])

        target_volatility = market_data.get("target_volatility", 0.15)
        portfolio_vol = market_data.get("portfolio_volatility", 0.18)
        risk_contribution = market_data.get("risk_contribution", 0.25)
        correlation = market_data.get("correlation_with_portfolio", 0.5)

        key_factors: List[str] = []
        score = 0.5

        current_vol = portfolio_vol if portfolio_vol else 0.0
        if len(closes) >= 60:
            returns = [(closes[i] / closes[i - 1] - 1) for i in range(max(1, len(closes) - 60), len(closes))]
            current_vol = statistics.stdev(returns) * math.sqrt(252) if len(returns) > 1 else 0.0

        vol_ratio = current_vol / target_volatility if target_volatility > 0 else 1.0

        if vol_ratio > 1.2:
            score -= 0.15
            key_factors.append(f"Volatility above target ({current_vol:.1%} vs {target_volatility:.1%}) — reduce exposure")
        elif vol_ratio < 0.8:
            score += 0.1
            key_factors.append(f"Volatility below target ({current_vol:.1%} vs {target_volatility:.1%}) — can add exposure")
        else:
            key_factors.append(f"Volatility on target ({current_vol:.1%})")

        target_risk = 1.0 / max(len(closes), 1)
        if risk_contribution > target_risk * 1.5:
            score -= 0.1
            key_factors.append(f"Excess risk contribution ({risk_contribution:.2%})")
        elif risk_contribution < target_risk * 0.5:
            score += 0.05
            key_factors.append(f"Low risk contribution ({risk_contribution:.2%})")

        if abs(correlation) > 0.8:
            key_factors.append(f"High correlation with portfolio ({correlation:.2f}) — diversification risk")
            score -= 0.05

        atr_val = _atr(highs, lows, closes)
        price = closes[-1] if closes else 100.0
        if atr_val > 0 and price > 0:
            vol_atr = atr_val / price * math.sqrt(252)
            if vol_atr > target_volatility * 1.5:
                key_factors.append(f"ATR-implied vol ({vol_atr:.1%}) exceeds target")
                score -= 0.1

        trend = Trend.BULLISH if score > 0.55 else (Trend.BEARISH if score < 0.45 else Trend.NEUTRAL)
        strength = abs(score - 0.5) * 2

        return MarketAnalysis(
            symbol=symbol,
            trend=trend,
            strength=strength,
            support_levels=[round(price * 0.90, 2)],
            resistance_levels=[round(price * 1.10, 2)],
            key_factors=key_factors,
            technical_score=max(0, min(1, score)),
        )

    def generate_signal(self, market_data: Dict[str, Any]) -> TradingSignal:
        analysis = self.analyze(market_data)
        closes = market_data.get("close", [])
        symbol = market_data.get("symbol", "UNKNOWN")
        price = closes[-1] if closes else 100.0

        target_vol = market_data.get("target_volatility", 0.15)
        portfolio_vol = market_data.get("portfolio_volatility", 0.18)
        vol_scalar = target_vol / portfolio_vol if portfolio_vol > 0 else 1.0
        vol_scalar = max(0.25, min(1.5, vol_scalar))

        if analysis.trend == Trend.BULLISH:
            action = Action.BUY
            confidence = min(analysis.composite_score, 1.0)
        elif analysis.trend == Trend.BEARISH:
            action = Action.SELL
            confidence = min(1 - analysis.composite_score, 1.0)
        else:
            action = Action.HOLD
            confidence = 0.3

        atr_val = _atr(market_data.get("high", []), market_data.get("low", []), closes)

        return TradingSignal(
            symbol=symbol,
            action=action,
            confidence=confidence,
            reasoning=f"RiskParity: vol_scalar={vol_scalar:.2f}. " + "; ".join(analysis.key_factors[:3]),
            strategy=self.name,
            stop_loss=round(price - 2 * atr_val, 2) if atr_val else round(price * 0.92, 2),
            take_profit=round(price + 2 * atr_val, 2) if atr_val else round(price * 1.08, 2),
            position_size=round(confidence * 0.20 * vol_scalar, 4),
            urgency=0.4,
        )


# ---------------------------------------------------------------------------
# Market Making Agent
# ---------------------------------------------------------------------------

# Purpose: Define the class `MarketMakingAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MarketMakingAgent(BaseTradingAgent):
    def __init__(self):
        super().__init__(
            name="MarketMaking",
            description="Provides liquidity via bid-ask spread capture and inventory management.",
        )

    def analyze(self, market_data: Dict[str, Any]) -> MarketAnalysis:
        symbol = market_data.get("symbol", "UNKNOWN")
        closes = market_data.get("close", [])
        highs = market_data.get("high", [])
        lows = market_data.get("low", [])
        bids = market_data.get("bid_depth", 0.0)
        asks = market_data.get("ask_depth", 0.0)
        current_inventory = market_data.get("inventory", 0.0)
        max_inventory = market_data.get("max_inventory", 1000.0)

        key_factors: List[str] = []
        score = 0.5
        strength = 0.0

        price = closes[-1] if closes else 100.0
        bid_price = market_data.get("bid_price", price * 0.999)
        ask_price = market_data.get("ask_price", price * 1.001)
        spread = ask_price - bid_price
        spread_bps = spread / price * 10000 if price > 0 else 0

        key_factors.append(f"Bid-ask spread: {spread_bps:.1f} bps")

        if spread_bps > 10:
            score += 0.15
            strength = min(spread_bps / 30, 1.0)
            key_factors.append("Wide spread — good market making opportunity")
        elif spread_bps < 3:
            score -= 0.1
            key_factors.append("Tight spread — limited profit potential")
            strength = 0.2
        else:
            strength = 0.5

        inv_ratio = abs(current_inventory) / max_inventory if max_inventory > 0 else 0
        if inv_ratio > 0.8:
            score -= 0.15
            key_factors.append(f"High inventory ({inv_ratio:.0%}) — risk of adverse selection")
        elif inv_ratio < 0.2:
            score += 0.05
            key_factors.append(f"Low inventory ({inv_ratio:.0%}) — room to add")

        if bids > 0 and asks > 0:
            imbalance = (bids - asks) / (bids + asks)
            if imbalance > 0.2:
                score += 0.1
                key_factors.append(f"Bid-side pressure (imbalance={imbalance:.2f})")
            elif imbalance < -0.2:
                score -= 0.1
                key_factors.append(f"Ask-side pressure (imbalance={imbalance:.2f})")

        atr_val = _atr(highs, lows, closes)
        if atr_val > 0 and atr_val / price < 0.005:
            key_factors.append("Low volatility — ideal for market making")
            score += 0.05

        trend = Trend.BULLISH if score > 0.55 else (Trend.BEARISH if score < 0.45 else Trend.NEUTRAL)

        return MarketAnalysis(
            symbol=symbol,
            trend=trend,
            strength=strength,
            support_levels=[round(bid_price, 2)],
            resistance_levels=[round(ask_price, 2)],
            key_factors=key_factors,
            technical_score=max(0, min(1, score)),
        )

    def generate_signal(self, market_data: Dict[str, Any]) -> TradingSignal:
        analysis = self.analyze(market_data)
        closes = market_data.get("close", [])
        symbol = market_data.get("symbol", "UNKNOWN")
        price = closes[-1] if closes else 100.0

        bid_price = market_data.get("bid_price", price * 0.999)
        ask_price = market_data.get("ask_price", price * 1.001)
        current_inventory = market_data.get("inventory", 0.0)
        max_inventory = market_data.get("max_inventory", 1000.0)

        if current_inventory > max_inventory * 0.5:
            action = Action.SELL
            confidence = 0.6
        elif current_inventory < -max_inventory * 0.5:
            action = Action.BUY
            confidence = 0.6
        elif analysis.strength > 0.4:
            action = Action.BUY
            confidence = min(analysis.strength * 0.7, 1.0)
        else:
            action = Action.HOLD
            confidence = 0.3

        mid = (bid_price + ask_price) / 2

        return TradingSignal(
            symbol=symbol,
            action=action,
            confidence=confidence,
            reasoning=f"MarketMaking: spread analysis. " + "; ".join(analysis.key_factors[:3]),
            strategy=self.name,
            stop_loss=round(mid - (ask_price - bid_price) * 5, 2),
            take_profit=round(mid + (ask_price - bid_price) * 2, 2),
            position_size=round(confidence * 0.15, 4),
            urgency=0.8 if analysis.strength > 0.6 else 0.5,
        )


# ---------------------------------------------------------------------------
# AIPortfolioManager
# ---------------------------------------------------------------------------

# Purpose: Define the class `AIPortfolioManager` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AIPortfolioManager:
    def __init__(self):
        self.agents: Dict[str, BaseTradingAgent] = {}
        self.agent_weights: Dict[str, float] = {}
        self.performance_history: List[Dict[str, Any]] = []
        self.signal_history: List[TradingSignal] = []
        self._sector_mapping: Dict[str, str] = {
            "AAPL": "Technology", "MSFT": "Technology", "GOOGL": "Technology", "NVDA": "Technology",
            "JPM": "Financials", "BAC": "Financials", "GS": "Financials",
            "JNJ": "Healthcare", "UNH": "Healthcare", "PFE": "Healthcare",
            "XOM": "Energy", "CVX": "Energy",
            "AMZN": "Consumer", "TSLA": "Consumer", "WMT": "Consumer",
            "CAT": "Industrials", "BA": "Industrials",
            "NEE": "Utilities", "DUK": "Utilities",
        }

    def register_agent(self, name: str, agent: BaseTradingAgent) -> None:
        self.agents[name] = agent
        if name not in self.agent_weights:
            self.agent_weights[name] = 1.0
        logger.info("Registered agent: %s (%s)", name, agent.description)

    def analyze_market(self, symbol: str, market_data: Dict[str, Any]) -> Dict[str, Any]:
        analyses: List[MarketAnalysis] = []
        for name, agent in self.agents.items():
            try:
                data = dict(market_data)
                data["symbol"] = symbol
                analyses.append(agent.analyze(data))
            except Exception as exc:
                logger.warning("Agent %s failed to analyze %s: %s", name, symbol, exc)

        if not analyses:
            return {"symbol": symbol, "trend": "UNKNOWN", "strength": 0, "analyses": []}

        avg_strength = statistics.mean([a.strength for a in analyses])
        avg_tech = statistics.mean([a.technical_score for a in analyses])
        avg_fund = statistics.mean([a.fundamental_score for a in analyses])
        avg_sent = statistics.mean([a.sentiment_score for a in analyses])

        bullish_count = sum(1 for a in analyses if a.trend == Trend.BULLISH)
        bearish_count = sum(1 for a in analyses if a.trend == Trend.BEARISH)

        if bullish_count > bearish_count:
            consensus_trend = "BULLISH"
        elif bearish_count > bullish_count:
            consensus_trend = "BEARISH"
        else:
            consensus_trend = "NEUTRAL"

        all_factors = []
        for a in analyses:
            all_factors.extend(a.key_factors)
        top_factors = list(dict.fromkeys(all_factors))[:6]

        return {
            "symbol": symbol,
            "trend": consensus_trend,
            "strength": round(avg_strength, 4),
            "technical_score": round(avg_tech, 4),
            "fundamental_score": round(avg_fund, 4),
            "sentiment_score": round(avg_sent, 4),
            "key_factors": top_factors,
            "analyses": [{"agent": a.symbol if hasattr(a, 'symbol') else str(i), "trend": a.trend.value, "score": a.composite_score} for i, a in enumerate(analyses)],
        }

    def generate_consensus(self, symbol: str, market_data: Dict[str, Any]) -> TradingSignal:
        signals: List[TradingSignal] = []
        total_weight = 0.0
        weighted_confidence = 0.0
        weighted_position = 0.0

        buy_weighted = 0.0
        sell_weighted = 0.0

        best_signal: Optional[TradingSignal] = None
        best_weighted_conf = 0.0

        reasoning_parts: List[str] = []

        for name, agent in self.agents.items():
            weight = self.agent_weights.get(name, 1.0)
            try:
                data = dict(market_data)
                data["symbol"] = symbol
                sig = agent.generate_signal(data)
                signals.append(sig)
                total_weight += weight

                weighted_confidence += sig.confidence * weight
                weighted_position += sig.position_size * weight

                if sig.action == Action.BUY:
                    buy_weighted += sig.confidence * weight
                elif sig.action == Action.SELL:
                    sell_weighted += sig.confidence * weight

                reasoning_parts.append(f"{name}: {sig.action.value} ({sig.confidence:.2f})")

                wc = sig.confidence * weight
                if wc > best_weighted_conf:
                    best_weighted_conf = wc
                    best_signal = sig

            except Exception as exc:
                logger.warning("Agent %s failed for %s: %s", name, symbol, exc)

        if total_weight == 0:
            return TradingSignal(
                symbol=symbol, action=Action.HOLD, confidence=0.0,
                reasoning="No agents available", strategy="Consensus",
            )

        avg_confidence = weighted_confidence / total_weight
        avg_position = weighted_position / total_weight

        if buy_weighted > sell_weighted and buy_weighted / total_weight > 0.3:
            consensus_action = Action.BUY
        elif sell_weighted > buy_weighted and sell_weighted / total_weight > 0.3:
            consensus_action = Action.SELL
        else:
            consensus_action = Action.HOLD

        consensus_confidence = avg_confidence
        if len(signals) > 1:
            agreements = sum(1 for s in signals if s.action == consensus_action)
            agreement_ratio = agreements / len(signals)
            consensus_confidence = avg_confidence * (0.5 + 0.5 * agreement_ratio)

        reasoning = f"Consensus ({len(signals)} agents): " + " | ".join(reasoning_parts)

        stop_loss = best_signal.stop_loss if best_signal else 0.0
        take_profit = best_signal.take_profit if best_signal else 0.0

        return TradingSignal(
            symbol=symbol,
            action=consensus_action,
            confidence=round(min(consensus_confidence, 1.0), 4),
            reasoning=reasoning,
            strategy="AIPortfolioManager_Consensus",
            stop_loss=stop_loss,
            take_profit=take_profit,
            position_size=round(min(avg_position, 0.30), 4),
            urgency=round(avg_confidence, 4),
        )

    def allocate_portfolio(self, market_data: Dict[str, Any]) -> Dict[str, float]:
        symbols = market_data.get("symbols", [])
        if not symbols:
            return {}

        allocations: Dict[str, float] = {}
        total_score = 0.0
        symbol_scores: Dict[str, float] = {}

        for symbol in symbols:
            data = dict(market_data)
            data["symbol"] = symbol
            consensus = self.generate_consensus(symbol, data)
            score = consensus.confidence
            if consensus.action == Action.SELL:
                score = -score
            symbol_scores[symbol] = score
            total_score += abs(score)

        if total_score == 0:
            equal_weight = 1.0 / len(symbols) if symbols else 0
            return {s: round(equal_weight, 4) for s in symbols}

        positive_total = sum(max(0, v) for v in symbol_scores.values())
        for symbol, score in symbol_scores.items():
            if score > 0 and positive_total > 0:
                allocations[symbol] = round(score / positive_total, 4)
            else:
                allocations[symbol] = 0.0

        total_alloc = sum(allocations.values())
        if total_alloc > 0:
            for s in allocations:
                allocations[s] = round(allocations[s] / total_alloc, 4)

        return allocations

    def execute_strategy(self, strategy_name: str, symbols: List[str], market_data: Dict[str, Any]) -> List[TradingSignal]:
        signals: List[TradingSignal] = []

        strategy_agents: Dict[str, List[str]] = {
            "trend": ["TrendFollowing"],
            "reversion": ["MeanReversion"],
            "momentum": ["Momentum"],
            "sentiment": ["Sentiment"],
            "value": ["Value"],
            "arbitrage": ["Arbitrage"],
            "risk_parity": ["RiskParity"],
            "market_making": ["MarketMaking"],
            "consensus": list(self.agents.keys()),
        }

        target_names = strategy_agents.get(strategy_name, list(self.agents.keys()))

        for symbol in symbols:
            data = dict(market_data)
            data["symbol"] = symbol

            if strategy_name == "consensus" or len(target_names) > 1:
                signal = self.generate_consensus(symbol, data)
                signals.append(signal)
            else:
                for agent_name in target_names:
                    agent = self.agents.get(agent_name)
                    if agent:
                        try:
                            sig = agent.generate_signal(data)
                            signals.append(sig)
                        except Exception as exc:
                            logger.warning("Strategy %s agent %s failed: %s", strategy_name, agent_name, exc)

        return signals

    def get_performance(self, agent_name: Optional[str] = None) -> Dict[str, Any]:
        if agent_name:
            agent = self.agents.get(agent_name)
            if agent:
                p = agent.performance
                return {
                    "agent": agent_name,
                    "total_signals": p.total_signals,
                    "win_rate": round(p.win_rate, 4),
                    "avg_return": round(p.avg_return, 6),
                    "sharpe": round(p.sharpe, 4),
                    "max_drawdown": round(p.max_drawdown, 6),
                    "total_pnl": round(p.total_pnl, 4),
                }
            return {"error": f"Agent '{agent_name}' not found"}

        results: Dict[str, Any] = {}
        for name, agent in self.agents.items():
            p = agent.performance
            results[name] = {
                "total_signals": p.total_signals,
                "win_rate": round(p.win_rate, 4),
                "avg_return": round(p.avg_return, 6),
                "sharpe": round(p.sharpe, 4),
                "max_drawdown": round(p.max_drawdown, 6),
                "total_pnl": round(p.total_pnl, 4),
            }
        return results

    def rebalance(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        symbols = market_data.get("symbols", [])
        current_weights = market_data.get("current_weights", {})
        target_weights = self.allocate_portfolio(market_data)

        trades: List[Dict[str, Any]] = []
        for symbol in symbols:
            current = current_weights.get(symbol, 0.0)
            target = target_weights.get(symbol, 0.0)
            delta = target - current
            if abs(delta) > 0.01:
                trades.append({
                    "symbol": symbol,
                    "current_weight": round(current, 4),
                    "target_weight": round(target, 4),
                    "delta": round(delta, 4),
                    "action": "BUY" if delta > 0 else "SELL",
                })

        total_turnover = sum(abs(t["delta"]) for t in trades)

        return {
            "trades": trades,
            "total_turnover": round(total_turnover, 4),
            "target_weights": target_weights,
            "num_trades": len(trades),
        }

    def get_market_outlook(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        symbols = market_data.get("symbols", list(self._sector_mapping.keys())[:10])
        sector_scores: Dict[str, List[float]] = defaultdict(list)
        overall_scores: List[float] = []

        for symbol in symbols:
            data = dict(market_data)
            data["symbol"] = symbol
            consensus = self.generate_consensus(symbol, data)
            score = consensus.confidence if consensus.action == Action.BUY else (-consensus.confidence if consensus.action == Action.SELL else 0.0)
            overall_scores.append(score)

            sector = self._sector_mapping.get(symbol, "Other")
            sector_scores[sector].append(score)

        avg_market = statistics.mean(overall_scores) if overall_scores else 0.0
        if avg_market > 0.15:
            outlook = "BULLISH"
        elif avg_market < -0.15:
            outlook = "BEARISH"
        else:
            outlook = "NEUTRAL"

        sector_views: Dict[str, Dict[str, Any]] = {}
        for sector, scores in sector_scores.items():
            avg = statistics.mean(scores)
            sector_views[sector] = {
                "score": round(avg, 4),
                "outlook": "BULLISH" if avg > 0.1 else ("BEARISH" if avg < -0.1 else "NEUTRAL"),
                "num_symbols": len(scores),
            }

        return {
            "market_outlook": outlook,
            "overall_score": round(avg_market, 4),
            "num_agents": len(self.agents),
            "num_symbols": len(symbols),
            "sector_views": sector_views,
        }

    def get_sector_rotation_signal(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        symbols = market_data.get("symbols", list(self._sector_mapping.keys())[:12])
        sector_signals: Dict[str, Dict[str, Any]] = {}

        for symbol in symbols:
            data = dict(market_data)
            data["symbol"] = symbol
            consensus = self.generate_consensus(symbol, data)
            sector = self._sector_mapping.get(symbol, "Other")

            if sector not in sector_signals:
                sector_signals[sector] = {"scores": [], "actions": []}

            score = consensus.confidence if consensus.action == Action.BUY else (-consensus.confidence if consensus.action == Action.SELL else 0.0)
            sector_signals[sector]["scores"].append(score)
            sector_signals[sector]["actions"].append(consensus.action.value)

        ranked_sectors = []
        for sector, data in sector_signals.items():
            avg_score = statistics.mean(data["scores"])
            buy_count = data["actions"].count("BUY")
            sell_count = data["actions"].count("SELL")
            ranked_sectors.append({
                "sector": sector,
                "avg_score": round(avg_score, 4),
                "buy_signals": buy_count,
                "sell_signals": sell_count,
                "recommendation": "OVERWEIGHT" if avg_score > 0.15 else ("UNDERWEIGHT" if avg_score < -0.15 else "NEUTRAL"),
            })

        ranked_sectors.sort(key=lambda x: x["avg_score"], reverse=True)

        rotate_into = [s["sector"] for s in ranked_sectors if s["recommendation"] == "OVERWEIGHT"]
        rotate_out = [s["sector"] for s in ranked_sectors if s["recommendation"] == "UNDERWEIGHT"]

        return {
            "sector_rankings": ranked_sectors,
            "rotate_into": rotate_into,
            "rotate_out_of": rotate_out,
        }

    def get_risk_adjusted_signals(self, signals: List[TradingSignal], max_total_exposure: float = 0.80, max_single: float = 0.25, max_correlation: float = 0.7) -> List[TradingSignal]:
        buy_signals = sorted(
            [s for s in signals if s.action == Action.BUY],
            key=lambda s: s.confidence,
            reverse=True,
        )
        sell_signals = [s for s in signals if s.action == Action.SELL]

        adjusted: List[TradingSignal] = []
        cumulative = 0.0

        for sig in buy_signals:
            capped_size = min(sig.position_size, max_single)
            if cumulative + capped_size > max_total_exposure:
                capped_size = max(0, max_total_exposure - cumulative)
            if capped_size <= 0:
                adjusted.append(TradingSignal(
                    symbol=sig.symbol, action=Action.HOLD, confidence=0.0,
                    reasoning=f"Risk-capped from {sig.action.value}. " + sig.reasoning,
                    strategy=sig.strategy,
                ))
                continue

            cumulative += capped_size
            adjusted.append(TradingSignal(
                symbol=sig.symbol,
                action=sig.action,
                confidence=sig.confidence,
                reasoning=f"Risk-adjusted. " + sig.reasoning,
                strategy=sig.strategy,
                stop_loss=sig.stop_loss,
                take_profit=sig.take_profit,
                position_size=round(capped_size, 4),
                urgency=sig.urgency,
            ))

        adjusted.extend(sell_signals)
        return adjusted

    def get_historical_accuracy(self, agent_name: str) -> Dict[str, Any]:
        agent = self.agents.get(agent_name)
        if not agent:
            return {"error": f"Agent '{agent_name}' not found"}

        p = agent.performance
        returns = p.returns

        if not returns:
            return {
                "agent": agent_name,
                "accuracy": 0.0,
                "total_trades": 0,
                "message": "No historical data available",
            }

        win_rate = p.win_rate
        avg_ret = p.avg_return
        sharpe = p.sharpe
        max_dd = p.max_drawdown
        profit_factor = 0.0
        wins = [r for r in returns if r > 0]
        losses = [r for r in returns if r < 0]
        if losses:
            gross_profit = sum(wins) if wins else 0
            gross_loss = abs(sum(losses))
            profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')

        consistency = 1.0
        if len(returns) >= 5:
            positive_periods = sum(1 for r in returns if r > 0)
            consistency = positive_periods / len(returns)

        score = (
            win_rate * 0.3
            + min(avg_ret * 100, 1.0) * 0.2
            + min(sharpe / 3, 1.0) * 0.25
            + (1 - max_dd) * 0.15
            + consistency * 0.1
        )

        return {
            "agent": agent_name,
            "accuracy": round(min(max(score, 0), 1), 4),
            "win_rate": round(win_rate, 4),
            "avg_return": round(avg_ret, 6),
            "sharpe_ratio": round(sharpe, 4),
            "max_drawdown": round(max_dd, 6),
            "profit_factor": round(profit_factor, 4) if profit_factor != float('inf') else "∞",
            "consistency": round(consistency, 4),
            "total_trades": p.total_signals,
            "winning_trades": p.winning_signals,
            "losing_trades": p.losing_signals,
        }

    def adapt_weights(self, performance_history: Optional[Dict[str, Dict[str, Any]]] = None) -> Dict[str, float]:
        if performance_history is None:
            performance_history = self.get_performance()

        new_weights: Dict[str, float] = {}
        scores: Dict[str, float] = {}

        for name in self.agents:
            perf = performance_history.get(name, {})
            if not perf or isinstance(perf, dict) and "error" in perf:
                new_weights[name] = self.agent_weights.get(name, 1.0)
                continue

            win_rate = perf.get("win_rate", 0.5)
            sharpe = perf.get("sharpe", 0.0)
            avg_return = perf.get("avg_return", 0.0)
            max_dd = perf.get("max_drawdown", 0.0)
            total_signals = perf.get("total_signals", 0)

            if total_signals < 3:
                new_weights[name] = self.agent_weights.get(name, 1.0)
                continue

            composite = (
                win_rate * 0.30
                + min(max(sharpe, -1), 3) / 3 * 0.30
                + min(max(avg_return * 100, -5), 5) / 5 * 0.20
                + max(1 - max_dd * 10, 0) * 0.20
            )

            scores[name] = max(composite, 0.01)

        if scores:
            total = sum(scores.values())
            for name, score in scores.items():
                new_weights[name] = round(score / total * len(self.agents), 4)

        old_weights = dict(self.agent_weights)
        self.agent_weights.update(new_weights)

        changes: Dict[str, Dict[str, float]] = {}
        for name in new_weights:
            old = old_weights.get(name, 1.0)
            new = new_weights[name]
            changes[name] = {"old": round(old, 4), "new": round(new, 4), "delta": round(new - old, 4)}

        logger.info("Adapted agent weights: %s", changes)
        return new_weights


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

# Purpose: Define the function `create_default_portfolio_manager` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def create_default_portfolio_manager() -> AIPortfolioManager:
    manager = AIPortfolioManager()
    manager.register_agent("TrendFollowing", TrendFollowingAgent())
    manager.register_agent("MeanReversion", MeanReversionAgent())
    manager.register_agent("Momentum", MomentumAgent())
    manager.register_agent("Sentiment", SentimentAgent())
    manager.register_agent("Value", ValueAgent())
    manager.register_agent("Arbitrage", ArbitrageAgent())
    manager.register_agent("RiskParity", RiskParityAgent())
    manager.register_agent("MarketMaking", MarketMakingAgent())
    return manager

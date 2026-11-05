"""
Core broker simulation engine: quotes, market depth, position/account state.
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/engine.py
# Purpose: Own the deterministic quote stream per symbol, the Level-2 order book, and the
# account-global trading state (cash, margin, positions, holdings, watchlists, alerts,
# order ledger) that the router exposes. No external dependencies so tests run offline.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from src.broker.hashutil import hash32
from src.broker import universe

CURRENCY_BASE = "USD"


# Purpose: Seed pseudo-random noise per symbol so intraday moves stay stable in a session.
def _noise(stamp: int, seed: int) -> float:
    h = hash32(f"{stamp}:{seed}")
    return ((h % 2000) - 1000) / 10000.0  # -0.10 .. +0.10


def quote(symbol: str, advance: bool = True) -> Dict[str, Any]:
    """
    Return a live-style quote for a symbol. With advance=True the last price wanders,
    which lets alerts/backtests simulate a trading session.
    """
    inst = universe.instrument(symbol)
    base = inst["base"]
    h = hash32(symbol)
    drift = (h % 1300) / 1000.0 - 0.25          # -0.25% .. +1.05% bias
    tick = inst["tick"]
    rounding = max(0, -math.floor(math.log10(tick)))
    last = round(base * (1.0 + drift) * (1.0 + _noise(tick_minute(), h)), rounding)
    last = max(tick, last)
    prev = round(base, rounding)
    open_ = round(base * (1.0 + _noise(tick_minute() + 1, h) * 0.5), rounding)
    day_high = round(max(open_, last) * 1.012, rounding)
    day_low = round(min(open_, last) * 0.988, rounding)
    change = round(last - prev, rounding)
    pct = round(change / prev * 100.0, 2) if prev else 0.0
    return {
        "symbol": symbol,
        "name": inst["name"],
        "exchange": inst["exchange"],
        "country": inst["country"],
        "currency": inst["currency"],
        "last": last,
        "prev": prev,
        "open": open_,
        "high": day_high,
        "low": day_low,
        "change": change,
        "changePct": pct,
        "volume": inst["volume"],
        "bid": round(last - tick, rounding),
        "ask": round(last + tick, rounding),
        "time": datetime.now(timezone.utc).isoformat(),
    }


def tick_minute() -> int:
    """Stable minute-of-epoch used as the random seed so quotes change only once a minute."""
    dt = datetime.now(timezone.utc)
    return int(dt.timestamp() // 60)


# Purpose: Build a synthetic 10-level order book (bid/ask ladder) so the depth surface
# (moomoo / Kite market depth) has the rows a user expects.
def depth(symbol: str, levels: int = 10) -> Dict[str, Any]:
    q = quote(symbol)
    tick = universe.instrument(symbol)["tick"]
    rows = []
    total_bid = total_ask = 0
    for i in range(levels):
        bid_px = round(q["bid"] - (i * tick), 4)
        ask_px = round(q["ask"] + (i * tick), 4)
        bid_qty = int((hash32(f"{symbol}:bid:{i}") % 9000) + 1000)
        ask_qty = int((hash32(f"{symbol}:ask:{i}") % 9000) + 1000)
        total_bid += bid_qty
        total_ask += ask_qty
        rows.append({"level": i + 1, "bid": bid_px, "bidQty": bid_qty, "ask": ask_px, "askQty": ask_qty})
    return {
        "symbol": symbol,
        "bidTotal": total_bid,
        "askTotal": total_ask,
        "spread": round(q["ask"] - q["bid"], 4),
        "levels": rows,
    }


# ---------------------------------------------------------------------------
# Account state singleton — paper trading book kept in-process (consistent with the
# rest of the repo's in-memory engines).
# ---------------------------------------------------------------------------

class BrokerState:
    """Paper account + ledger for the broker suite."""

    def __init__(self) -> None:
        self.account_id = "DEMO-ACC-0001"
        self.cash: Dict[str, float] = {CURRENCY_BASE: 100_000.0, "SGD": 50_000.0, "INR": 2_000_000.0, "HKD": 500_000.0, "EUR": 20_000.0}
        self.margin_used: float = 0.0
        self.positions: Dict[str, Dict[str, Any]] = {}   # symbol -> live position
        self.holdings: Dict[str, Dict[str, Any]] = {}    # symbol -> long-term holding
        self.watchlists: Dict[str, List[str]] = {"US": ["AAPL", "NVDA", "TSLA", "MSFT"], "SINGAPORE": ["DBS", "O39"], "INDIA": ["RELIANCE", "TCS", "INFY"]}
        self.alerts: List[Dict[str, Any]] = []
        self.orders: List[Dict[str, Any]] = []
        self.order_seq = 0
        self._seed_holdings()

    def reset(self) -> None:
        """Restore the seed book in place so all module-level BROKER references stay valid."""
        self.__init__()

    def _seed_holdings(self) -> None:
        """Give the paper account a few starting holdings so analytics/rebalance has data."""
        for sym, qty, cost in [("AAPL", 20, 210.0), ("MSFT", 10, 380.0), ("DBS", 500, 32.5), ("RELIANCE", 12, 2800.0)]:
            q = quote(sym)
            self.holdings[sym] = {"symbol": sym, "name": q["name"], "qty": qty, "avgCost": cost, "last": q["last"], "currency": q["currency"]}

    def symbol_currency(self, symbol: str) -> str:
        return universe.instrument(symbol)["currency"]

    def cash_for(self, symbol: str) -> float:
        """Cash bucket used to fund a trade in the symbol's currency, defaulting to USD."""
        cur = self.symbol_currency(symbol)
        if cur in self.cash:
            return self.cash[cur]
        # Fall back to USD cash (engine sells USD to cover).
        return self.cash.get(CURRENCY_BASE, 0.0)


BROKER = BrokerState()


def reset_state() -> None:
    """Used by tests to get a fresh book without restarting the process."""
    BROKER.reset()
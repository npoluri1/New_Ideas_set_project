"""
Universal Real-Time Engine
===========================
For all 256+ projects: real-time event bus, streaming, pub/sub,
ticker, order book, and WebSocket/SSE broadcast.
"""

import asyncio
import json
import logging
import time
import uuid
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class EventBus:
    """High-performance real-time event bus for all projects."""

    def __init__(self):
        self._subscribers: dict[str, list[asyncio.Queue]] = defaultdict(list)
        self._project_events: dict[str, list[dict]] = defaultdict(lambda: deque(maxlen=500))
        self._total_events = 0
        self._start_time = time.time()

    def publish(self, topic: str, data: Any):
        self._total_events += 1
        project = topic.split(".")[0] if "." in topic else topic
        self._project_events[project].append({
            "topic": topic, "data": data,
            "timestamp": datetime.utcnow().isoformat(),
            "event_id": f"evt_{self._total_events}",
        })

    def get_project_events(self, project: str, limit: int = 50) -> list[dict]:
        return list(self._project_events.get(project, deque()))[-limit:]

    def get_all_project_events(self, limit: int = 10) -> dict[str, list[dict]]:
        return {p: list(evts)[-limit:] for p, evts in self._project_events.items()}

    def get_throughput(self) -> dict:
        elapsed = time.time() - self._start_time
        return {
            "total_events": self._total_events,
            "active_projects": len(self._project_events),
            "events_per_second": round(self._total_events / elapsed, 2) if elapsed > 0 else 0,
            "uptime_seconds": round(elapsed),
        }


event_bus = EventBus()


class Ticker:
    """Real-time stock-style ticker for project events."""

    def __init__(self):
        self._ticks: deque = deque(maxlen=1000)
        self._tick_count = 0

    def tick(self, data: dict):
        self._tick_count += 1
        self._ticks.append({
            "tick_id": self._tick_count,
            "timestamp": datetime.utcnow().isoformat(),
            "data": data,
        })

    def last_n_ticks(self, n: int = 20) -> list[dict]:
        return list(self._ticks)[-n:]

    @property
    def total_ticks(self) -> int:
        return self._tick_count


ticker = Ticker()


class OrderBook:
    """Order-book style tracking for project operations."""

    def __init__(self):
        self._bids: dict[str, float] = {}
        self._asks: dict[str, float] = {}
        self._trades: list[dict] = []

    def update(self, project: str, bid: float, ask: float):
        self._bids[project] = bid
        self._asks[project] = ask

    def trade(self, project: str, volume: float, price: str) -> dict:
        trade = {
            "project": project, "volume": volume, "price": price,
            "timestamp": datetime.utcnow().isoformat(),
            "trade_id": f"trd_{len(self._trades)}",
        }
        self._trades.append(trade)
        return trade

    def get_depth(self) -> dict:
        return {
            project: {"bid": self._bids.get(project, 0), "ask": self._asks.get(project, 0),
                       "spread": abs(self._bids.get(project, 0) - self._asks.get(project, 0))}
            for project in set(list(self._bids.keys()) + list(self._asks.keys()))
        }

    def get_recent_trades(self, limit: int = 20) -> list[dict]:
        return self._trades[-limit:]


order_book = OrderBook()

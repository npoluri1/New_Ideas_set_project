"""WebSocket API — live price streams and agent activity feed.

Endpoints:
- /ws/prices/{symbol}     single-symbol price stream (5s refresh)
- /ws/prices              multi-symbol watchlist stream
- /ws/agent-feed          broadcast recent agent steps / orchestrator events

Pulls snapshots through `MultiMarketProvider` so live data fans out to subscribers.
Uses FastAPI's WebSocketDisconnect to clean up on client drop.
"""
# AUTO-DOCUMENTATION: logical comments: src/api/ws.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import asyncio
import json
import logging
import time
from datetime import datetime
from typing import Any, Dict, List, Set

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from src.core.guardrails.pipeline import GuardrailPipeline  # not used here, but kept for parity
from src.data_providers.manager import get_data_provider_manager

log = logging.getLogger("ws_api")

router = APIRouter(prefix="/ws", tags=["websocket"])

# ── Simple pub/sub for agent feed ──────────────────────────────────────────

_agent_subscribers: Set[WebSocket] = set()
_agent_feed_buffer: List[Dict[str, Any]] = []  # last 50 events

MAX_BUFFER = 50


# Purpose: Define the async function `publish_agent_event` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def publish_agent_event(event: Dict[str, Any]) -> None:
    event.setdefault("ts", datetime.now().isoformat())
    _agent_feed_buffer.append(event)
    if len(_agent_feed_buffer) > MAX_BUFFER:
        _agent_feed_buffer.pop(0)
    # Fan out concurrently so a single slow subscriber can't stall the publisher
    # scheduler. Disconnects / send errors remove the subscriber from the set
    # AND close the socket so the FD doesn't linger in CLOSE_WAIT.
    subs = list(_agent_subscribers)
    if not subs:
        return
    results = await asyncio.gather(
        *[ws.send_json(event) for ws in subs], return_exceptions=True
    )
    dead = [ws for ws, res in zip(subs, results) if isinstance(res, BaseException)]
    for ws in dead:
        _agent_subscribers.discard(ws)
        try:
            await ws.close()
        except Exception:
            pass


# Purpose: Define the function `recent_agent_events` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def recent_agent_events(limit: int = 20) -> List[Dict[str, Any]]:
    return _agent_feed_buffer[-limit:]


# ── Price streaming ────────────────────────────────────────────────────────

# Purpose: Define the async function `stream_symbol` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.websocket("/prices/{symbol}")
async def stream_symbol(ws: WebSocket, symbol: str):
    await ws.accept()
    mgr = get_data_provider_manager()
    refresh_sec = 5
    try:
        while True:
            snap = await mgr.get_snapshot(symbol)
            payload = snap.to_dict() if snap else {
                "symbol": symbol.upper(),
                "price": None,
                "ts": datetime.now().isoformat(),
                "source": "no_provider",
            }
            if "ts" not in payload or not isinstance(payload.get("ts"), (int, float)):
                payload["ts"] = time.time()
            payload["stream_ts"] = datetime.now().isoformat()
            await ws.send_json(payload)
            await asyncio.sleep(refresh_sec)
    except WebSocketDisconnect:
        log.info(f"WS price stream closed for {symbol}")
    except Exception as e:
        log.warning(f"WS price stream error for {symbol}: {e}")


# Purpose: Define the async function `stream_watchlist` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.websocket("/prices")
async def stream_watchlist(ws: WebSocket):
    await ws.accept()
    mgr = get_data_provider_manager()
    symbols: List[str] = []
    try:
        # First message is a JSON list of symbols; then push snapshots
        first = await ws.receive_text()
        try:
            parsed = json.loads(first)
            symbols = [str(s).upper() for s in parsed if isinstance(s, str)] if isinstance(parsed, list) else []
        except Exception:
            symbols = [s.strip().upper() for s in first.split(",") if s.strip()]
        if not symbols:
            symbols = ["AAPL", "MSFT", "NVDA", "BTC", "ETH"]
        await ws.send_json({"type": "ack", "symbols": symbols})
        while True:
            ticks: List[Dict[str, Any]] = []
            for sym in symbols:
                snap = await mgr.get_snapshot(sym)
                if snap:
                    d = snap.to_dict()
                    d["stream_ts"] = datetime.now().isoformat()
                    ticks.append(d)
            await ws.send_json({"type": "tick", "symbols": symbols, "data": ticks})
            await asyncio.sleep(5)
    except WebSocketDisconnect:
        log.info("WS watchlist stream closed")
    except Exception as e:
        log.warning(f"WS watchlist stream error: {e}")


# Purpose: Define the async function `stream_agent_feed` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.websocket("/agent-feed")
async def stream_agent_feed(ws: WebSocket):
    await ws.accept()
    _agent_subscribers.add(ws)
    try:
        # Send recent buffer first
        await ws.send_json({"type": "history", "events": recent_agent_events(50)})
        while True:
            # Keep-alive — events are pushed by publish_agent_event
            try:
                await asyncio.wait_for(ws.receive_text(), timeout=30.0)
            except asyncio.TimeoutError:
                await ws.send_json({"type": "ping", "ts": datetime.now().isoformat()})
    except WebSocketDisconnect:
        log.info("WS agent-feed disconnected")
    except Exception as e:
        log.warning(f"WS agent-feed error: {e}")
    finally:
        _agent_subscribers.discard(ws)


# Purpose: Define the function `get_router` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def get_router():
    return router

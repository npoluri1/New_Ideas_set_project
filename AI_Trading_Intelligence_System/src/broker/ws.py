# AUTO-DOCUMENTATION: logical comments: src/broker/ws.py
# Purpose: WebSocket live quotes streaming for the broker universe — push price ticks to connected clients.
# Execution guide: imports first, LiveQuoteManager manages connections and broadcast; ws_routes register
# the FastAPI WebSocket endpoint.
"""
WebSocket Live Quotes — real-time price streaming for the broker suite.

Features:
  • Per-symbol or universe-wide quote streaming
  • Configurable tick interval (default 2s)
  • Connection management with client subscriptions
  • Background broadcast task (single loop for all clients)
  • Heartbeat ping to detect stale connections
"""
from __future__ import annotations

import asyncio
import json
import time
from typing import Any, Dict, List, Optional, Set

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from src.broker.engine import BROKER, quote

# ── Configuration ───────────────────────────────────────────────────────────

DEFAULT_TICK_INTERVAL = 2.0   # seconds between quote broadcasts
HEARTBEAT_INTERVAL = 15.0     # seconds between pings
MAX_UNIVERSE_TICK = 250       # max symbols to stream in "all" mode


# ── Client connection manager ───────────────────────────────────────────────

class ClientConnection:
    """One WebSocket client with its subscription set."""

    def __init__(self, ws: WebSocket, client_id: str):
        self.ws = ws
        self.client_id = client_id
        self.symbols: Set[str] = set()
        self.subscribe_all = False
        self.connected_at = time.time()
        self.last_send = 0.0

    def matches(self, symbol: str) -> bool:
        return self.subscribe_all or symbol in self.symbols


class LiveQuoteManager:
    """
    Manages WebSocket connections and broadcasts live quotes.
    - Clients connect and subscribe to specific symbols or the full universe.
    - A background task pushes quote snapshots at the configured tick interval.
    """

    def __init__(self):
        self._clients: Dict[str, ClientConnection] = {}
        self._task: Optional[asyncio.Task] = None
        self._running = False
        self._tick_interval = DEFAULT_TICK_INTERVAL
        self._seq = 0

    @property
    def active_connections(self) -> int:
        return len(self._clients)

    @property
    def is_running(self) -> bool:
        return self._running

    def get_stats(self) -> Dict[str, Any]:
        return {
            "connections": self.active_connections,
            "running": self._running,
            "tickInterval": self._tick_interval,
            "sequence": self._seq,
        }

    async def connect(self, ws: WebSocket, client_id: str) -> ClientConnection:
        """Accept a new WebSocket connection and register it."""
        await ws.accept()
        client = ClientConnection(ws, client_id)
        self._clients[client_id] = client
        # Send welcome message
        await self._send_to(client, {
            "type": "connected",
            "clientId": client_id,
            "serverTime": time.time(),
            "tickInterval": self._tick_interval,
        })
        return client

    def disconnect(self, client_id: str) -> None:
        self._clients.pop(client_id, None)

    def subscribe(self, client_id: str, symbols: List[str], subscribe_all: bool = False) -> None:
        client = self._clients.get(client_id)
        if not client:
            return
        if subscribe_all:
            client.subscribe_all = True
            client.symbols.clear()
        else:
            client.symbols.update(s.upper() for s in symbols)

    def unsubscribe(self, client_id: str, symbols: List[str]) -> None:
        client = self._clients.get(client_id)
        if not client:
            return
        client.symbols.difference_update(s.upper() for s in symbols)

    def start(self, tick_interval: float = DEFAULT_TICK_INTERVAL) -> None:
        """Start the background broadcast task."""
        if self._running:
            return
        self._tick_interval = tick_interval
        self._running = True
        try:
            loop = asyncio.get_running_loop()
            self._task = loop.create_task(self._broadcast_loop())
        except RuntimeError:
            self._running = False

    def stop(self) -> None:
        """Stop the background broadcast task."""
        self._running = False
        if self._task and not self._task.done():
            self._task.cancel()
        self._task = None

    async def _broadcast_loop(self) -> None:
        """Main loop: fetch quotes and push to all subscribed clients."""
        last_heartbeat = time.time()
        while self._running:
            try:
                # Heartbeat ping
                now = time.time()
                if now - last_heartbeat >= HEARTBEAT_INTERVAL:
                    await self._heartbeat(now)
                    last_heartbeat = now

                # Gather quotes for all subscribed symbols
                if self._clients:
                    await self._broadcast_tick()

                await asyncio.sleep(self._tick_interval)
            except asyncio.CancelledError:
                break
            except Exception:
                # Log but don't crash the loop
                await asyncio.sleep(self._tick_interval)

    async def _broadcast_tick(self) -> None:
        """Collect quotes for all subscribed symbols and push to matching clients."""
        self._seq += 1
        # Build per-symbol quote cache
        all_symbols: Set[str] = set()
        for client in self._clients.values():
            if client.subscribe_all:
                # Use universe stock symbols (limited set)
                from src.broker.universe import INSTRUMENTS
                all_symbols.update(
                    s for s in list(INSTRUMENTS.keys())[:MAX_UNIVERSE_TICK]
                )
            else:
                all_symbols.update(client.symbols)

        if not all_symbols:
            return

        # Fetch all quotes (fast — in-memory simulation)
        quotes: Dict[str, Any] = {}
        for sym in all_symbols:
            try:
                q = quote(sym)
                quotes[sym] = q
            except Exception:
                pass

        tick_data = {
            "type": "tick",
            "seq": self._seq,
            "ts": time.time(),
            "quotes": quotes,
        }

        # Push to each client
        disconnected = []
        for cid, client in self._clients.items():
            filtered = {
                sym: q for sym, q in quotes.items() if client.matches(sym)
            }
            if filtered:
                msg = {"type": "tick", "seq": self._seq, "ts": tick_data["ts"], "quotes": filtered}
                try:
                    await self._send_to(client, msg)
                except Exception:
                    disconnected.append(cid)

        for cid in disconnected:
            self._clients.pop(cid, None)

    async def _heartbeat(self, now: float) -> None:
        """Send heartbeat ping and remove stale clients."""
        disconnected = []
        for cid, client in self._clients.items():
            try:
                await client.ws.send_json({"type": "ping", "ts": now})
            except Exception:
                disconnected.append(cid)
        for cid in disconnected:
            self._clients.pop(cid, None)

    async def _send_to(self, client: ClientConnection, data: Dict[str, Any]) -> None:
        """Send JSON to a single client, tracking last send time."""
        await client.ws.send_json(data)
        client.last_send = time.time()


# ── Module-level singleton ──────────────────────────────────────────────────

live_quotes = LiveQuoteManager()


# ── FastAPI WebSocket routes ────────────────────────────────────────────────

router = APIRouter(tags=["broker-ws"])


@router.websocket("/ws/quotes")
async def ws_quotes(websocket: WebSocket, symbols: Optional[str] = None,
                    all: bool = False):
    """
    WebSocket endpoint for live quotes.
    - Connect: ws://host/api/v1/broker/ws/quotes
    - Optional query: ?symbols=AAPL,TSLA,MSFT or ?all=true
    - After connect, send a JSON message to subscribe/unsubscribe:
      {"action": "subscribe", "symbols": ["GOOG"]}
      {"action": "unsubscribe", "symbols": ["GOOG"]}
      {"action": "subscribe_all"}
    """
    import uuid
    client_id = str(uuid.uuid4())[:8]
    client = await live_quotes.connect(websocket, client_id)

    # Initial subscription from query params
    if all:
        live_quotes.subscribe(client_id, [], subscribe_all=True)
    elif symbols:
        live_quotes.subscribe(client_id, [s.strip() for s in symbols.split(",")])

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({"error": "Invalid JSON"})
                continue

            action = msg.get("action", "")
            if action == "subscribe":
                live_quotes.subscribe(client_id, msg.get("symbols", []))
                await websocket.send_json({
                    "type": "subscribed",
                    "symbols": list(client.symbols),
                    "subscribeAll": client.subscribe_all,
                })
            elif action == "unsubscribe":
                live_quotes.unsubscribe(client_id, msg.get("symbols", []))
                await websocket.send_json({
                    "type": "unsubscribed",
                    "symbols": list(client.symbols),
                })
            elif action == "subscribe_all":
                live_quotes.subscribe(client_id, [], subscribe_all=True)
                await websocket.send_json({"type": "subscribed", "subscribeAll": True})
            elif action == "stats":
                await websocket.send_json(live_quotes.get_stats())
            else:
                await websocket.send_json({"error": f"Unknown action: {action}"})

    except WebSocketDisconnect:
        pass
    finally:
        live_quotes.disconnect(client_id)


@router.get("/ws/stats")
async def ws_stats():
    """Current WebSocket manager stats (for monitoring)."""
    return live_quotes.get_stats()


# ---------------------------------------------------------------------------
# MarketPulse — one 1-second stream carrying everything: order-flow toxicity,
# cross-venue arbitrage, live risk frame, alerts, tape. The dynamic backbone
# the pulse terminal (and any other page) subscribes to.
# ---------------------------------------------------------------------------
# Purpose: Define the async function `ws_market_pulse` and its public responsibility:
# the single dynamic WS that pushes a full MarketPulse frame every second.
# Important: Protocol — optional first client message {"symbols": [...]} selects the
# tracked set (default PULSE_SYMBOLS, max 12); server pushes {"type": "pulse", ...}
# frames and {"type": "pong"} keepalives; closes cleanly on client disconnect.
@router.websocket("/ws/market-pulse")
async def ws_market_pulse(websocket: WebSocket):
    await websocket.accept()
    import asyncio as _asyncio
    from src.broker import market_pulse as _pulse

    symbols = list(_pulse.PULSE_SYMBOLS)
    interval = 1.0

    async def _push_loop() -> None:
        while True:
            t0 = time.time()
            frame = _pulse.build_frame()
            if symbols != _pulse.PULSE_SYMBOLS:
                frame["flows"] = [f for f in frame["flows"] if f.get("symbol") in symbols]
                frame["arbitrage"] = [a for a in frame["arbitrage"] if a.get("symbol") in symbols]
                frame["tape"] = [t for t in frame["tape"] if t.get("symbol") in symbols]
                if frame["headline"].get("mostToxic") and frame["headline"]["mostToxic"]["symbol"] not in symbols:
                    frame["headline"]["mostToxic"] = None
                if frame["headline"].get("bestArb") and frame["headline"]["bestArb"]["symbol"] not in symbols:
                    frame["headline"]["bestArb"] = None
            frame["computeMs"] = round((time.time() - t0) * 1000, 2)
            await websocket.send_json(frame)
            await _asyncio.sleep(interval)

    pusher = _asyncio.create_task(_push_loop())
    try:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "detail": "Invalid JSON"})
                continue
            if msg.get("type") == "ping":
                await websocket.send_json({"type": "pong", "ts": time.time()})
            elif isinstance(msg.get("symbols"), list) and msg["symbols"]:
                symbols = [str(s).upper() for s in msg["symbols"]][:12]
                await websocket.send_json({"type": "subscribed", "symbols": symbols})
    except WebSocketDisconnect:
        pass
    except Exception as e:
        log.warning(f"market-pulse stream error: {e}")
    finally:
        pusher.cancel()


# Purpose: Define the function `pulse_snapshot` and its public responsibility:
# REST one-shot for the same frame the WS pushes (used by tests + fallbacks).
@router.get("/ws/pulse-snapshot")
async def pulse_snapshot():
    from src.broker import market_pulse as _pulse
    return _pulse.snapshot()


# ---------------------------------------------------------------------------
# Real-time AI chat agent over WebSocket — streams token deltas + live tool cards
# ---------------------------------------------------------------------------
# Purpose: Define the async function `ws_broker_chat` and its public responsibility:
# the LIVE AI chat agent endpoint. Protocol (JSON frames both ways):
#   client → {"type": "chat", "message": str, "sessionId": str?, "useLLM": bool?}
#   client → {"type": "ping"}
#   server → {"type": "status",  "phase": "thinking"|"tool", "tool": str?}
#   server → {"type": "delta",   "text": str}                 (streamed reply chunks)
#   server → {"type": "card",    "card": {...}}                (live data card: signals/quote/research...)
#   server → {"type": "done",    "sessionId": str, "latencyMs": float}
#   server → {"type": "error",   "detail": str}
#   server → {"type": "pong",    "ts": ...}
# Uses the same ChatEngine tool-calling pipeline as REST /broker/ai/chat, but pushes
# progress events as they happen so the UI feels like a live agent instead of a form.
@router.websocket("/ws/broker-chat")
async def ws_broker_chat(websocket: WebSocket):
    await websocket.accept()
    try:
        from src.api.broker_ai import _chat_engine_instance
        chat_engine = _chat_engine_instance()
    except Exception as e:
        await websocket.send_json({"type": "error", "detail": f"chat engine unavailable: {e}"})
        await websocket.close()
        return

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                await websocket.send_json({"type": "error", "detail": "Invalid JSON"})
                continue

            if msg.get("type") == "ping":
                await websocket.send_json({"type": "pong", "ts": time.time()})
                continue
            if msg.get("type") != "chat" or not str(msg.get("message", "")).strip():
                await websocket.send_json({"type": "error", "detail": "Expected {type: 'chat', message: ...}"})
                continue

            message = str(msg["message"]).strip()
            session_id = msg.get("sessionId")
            use_llm = bool(msg.get("useLLM", True))
            started = time.time()

            # Phase 1: tell the client the agent is thinking.
            await websocket.send_json({"type": "status", "phase": "thinking"})

            # Phase 2: resolve intent up front so the UI can show which tool is running.
            from src.broker.ai_chat import detect_intent, extract_symbol, compose_response
            tool = detect_intent(message)
            tool_name = tool["name"] if tool else None
            if tool_name:
                await websocket.send_json({"type": "status", "phase": "tool", "tool": tool_name})

            # Phase 3: run the engine (tool execution + optional LLM) and stream the reply.
            session = chat_engine.get_session(session_id)
            result = await chat_engine.chat(message, session_id=session_id, use_llm=use_llm)

            reply = result.get("reply", "")
            card = _card_for_tool(tool_name, result.get("toolResult"))
            # Stream in small chunks so the UI renders progressively.
            step = 140
            for i in range(0, len(reply), step):
                await websocket.send_json({"type": "delta", "text": reply[i:i + step]})
                await asyncio.sleep(0.02)

            if card:
                await websocket.send_json({"type": "card", "card": card})
            await websocket.send_json({
                "type": "done",
                "sessionId": result.get("sessionId", session.session_id),
                "toolUsed": tool_name,
                "latencyMs": round((time.time() - started) * 1000.0, 1),
            })
    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await websocket.send_json({"type": "error", "detail": str(e)})
            await websocket.close()
        except Exception:
            pass


# Purpose: Define the function `_card_for_tool` and its public responsibility: map a tool
# result into the compact live card the UI renders next to the chat bubble (None when the
# result isn't card-worthy).
def _card_for_tool(tool_name, tool_result) -> Optional[Dict[str, Any]]:
    if not tool_name or not isinstance(tool_result, dict):
        return None
    t = tool_result.get("type", tool_name)
    try:
        if tool_name == "quote":
            return {"kind": "quote", "symbol": tool_result.get("symbol"), "last": tool_result.get("last"),
                    "changePct": tool_result.get("changePct"), "currency": tool_result.get("currency")}
        if tool_name == "live_signals":
            return {"kind": "signals", "signals": tool_result.get("signals", [])[:4],
                    "counts": tool_result.get("counts", {})}
        if tool_name == "research":
            return {"kind": "research", **{k: tool_result.get(k) for k in
                    ("symbol", "name", "newsSentiment", "consensus", "fundamentals")}}
        if tool_name == "risk_brief":
            return {"kind": "risk", **tool_result}
        if tool_name == "pairs":
            return {"kind": "pairs", "pairs": tool_result.get("pairs", [])[:4]}
        if tool_name == "kelly":
            return {"kind": "kelly", "kellyFraction": tool_result.get("kellyFraction"),
                    "half": tool_result.get("fractions", {}).get("half"),
                    "sizeUsd": tool_result.get("positionSizesUsd", {}).get("half")}
        if tool_name == "conditional_order":
            return {"kind": "conditional", "armedRule": tool_result.get("armedRule"),
                    "rules": tool_result.get("rules", [])[:5], "armedCount": tool_result.get("armedCount", 0)}
        if tool_name == "portfolio":
            return {"kind": "portfolio", "totalValue": tool_result.get("totalValue"),
                    "totalPnl": tool_result.get("totalPnl"),
                    "positionsCount": tool_result.get("positionsCount", 0)}
        if t == "options_chain":
            return {"kind": "options", "symbol": tool_result.get("symbol")}
        if tool_name == "market_overview":
            return {"kind": "overview"}
    except Exception:
        return None
    return None

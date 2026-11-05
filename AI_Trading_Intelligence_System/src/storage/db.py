"""Persistence layer — async SQLite via aiosqlite (already in requirements).

Tables:
- orders              (every placed order lifecycle)
- positions           (current positions per symbol)
- alerts              (price/technical alerts)
- agent_checkpoints   (resume-capable AgentState JSON snapshots)
- rag_documents       (RAG document catalog for Chroma migration note)

Connections are created per-call (aiosqlite), so the layer is concurrency-safe
without needing a connection pool or asyncpg gymnastics.

The `aiosqlite` import is wrapped in try/except so this module still imports
cleanly on machines where aiosqlite hasn't been pip-installed yet; calls
simply raise StorageUnavailable until pip install aiosqlite is run.
"""
# AUTO-DOCUMENTATION: logical comments: src/storage/db.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import json
import uuid
import time
import logging
import importlib
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import aiosqlite as _aiosqlite
except Exception:  # module still imports so callers can degrade gracefully
    _aiosqlite = None  # type: ignore[assignment]

from src.core.config import settings, DATA_DIR

log = logging.getLogger("storage")

DB_PATH = Path(
    str(getattr(settings, "DATABASE_URL", str(DATA_DIR / "trading.db")))
    .replace("sqlite+aiosqlite:///", "")
    .replace("sqlite:///", "")
)


# ── Schema migration (auto-run on first connect) ────────────────────────────

SCHEMA = [
    """CREATE TABLE IF NOT EXISTS orders (
        order_id TEXT PRIMARY KEY,
        symbol TEXT NOT NULL,
        side TEXT NOT NULL,
        order_type TEXT NOT NULL,
        quantity REAL NOT NULL,
        price REAL,
        stop_price REAL,
        status TEXT NOT NULL,
        time_in_force TEXT,
        notes TEXT,
        source TEXT,
        created_at REAL NOT NULL,
        updated_at REAL NOT NULL,
        payload TEXT
    )""",
    """CREATE INDEX IF NOT EXISTS idx_orders_symbol_status ON orders(symbol, status)""",
    """CREATE TABLE IF NOT EXISTS positions (
        symbol TEXT PRIMARY KEY,
        quantity REAL NOT NULL,
        avg_entry REAL NOT NULL,
        current_price REAL NOT NULL,
        sector TEXT,
        asset_class TEXT,
        updated_at REAL NOT NULL,
        payload TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS alerts (
        id TEXT PRIMARY KEY,
        symbol TEXT NOT NULL,
        alert_type TEXT NOT NULL,
        condition_value REAL,
        message TEXT,
        is_active INTEGER NOT NULL DEFAULT 1,
        created_at REAL NOT NULL,
        payload TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS agent_checkpoints (
        checkpoint_id TEXT PRIMARY KEY,
        agent_name TEXT NOT NULL,
        task TEXT NOT NULL,
        step INTEGER NOT NULL,
        status TEXT NOT NULL,
        created_at REAL NOT NULL,
        payload TEXT NOT NULL
    )""",
    """CREATE INDEX IF NOT EXISTS idx_checkpoints_agent ON agent_checkpoints(agent_name, created_at)""",
    """CREATE TABLE IF NOT EXISTS rag_documents (
        doc_id TEXT PRIMARY KEY,
        source TEXT,
        doc_type TEXT,
        created_at REAL NOT NULL,
        payload TEXT
    )""",
]

_initialized = False


# Purpose: Define the class `StorageUnavailable` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class StorageUnavailable(RuntimeError):
    """Raised when a storage call is attempted without aiosqlite installed."""


# Purpose: Define the function `_ensure_available` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _ensure_available():
    if _aiosqlite is None:
        raise StorageUnavailable(
            "aiosqlite is not installed. Run: pip install aiosqlite"
        )


# Purpose: Define the async function `_ensure_schema` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def _ensure_schema(conn) -> None:
    # Concurrency safety for the scheduler + user request streams:
    #   - WAL journal mode lets readers proceed while a writer is active
    #   - busy_timeout makes the second writer wait instead of raising immediately
    await conn.execute("PRAGMA journal_mode=WAL")
    await conn.execute("PRAGMA synchronous=NORMAL")
    await conn.execute("PRAGMA busy_timeout=5000")
    for stmt in SCHEMA:
        await conn.execute(stmt)
    await conn.commit()


# Purpose: Define the function `_now` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _now() -> float:
    return time.time()


# Purpose: Define the function `_connect` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _connect():
    _ensure_available()
    return _aiosqlite.connect(DB_PATH)  # type: ignore[misc]


# ── Orders ──────────────────────────────────────────────────────────────────

# Purpose: Define the async function `save_order` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def save_order(order: Dict[str, Any]) -> str:
    oid = order.get("order_id") or f"ord_{uuid.uuid4().hex[:10]}"
    row = {**order, "order_id": oid}
    row.setdefault("created_at", _now())
    row["updated_at"] = _now()
    payload_json = json.dumps(row, default=str)
    async with _connect() as conn:
        await _ensure_schema(conn)
        await conn.execute(
            """INSERT INTO orders
               (order_id, symbol, side, order_type, quantity, price, stop_price,
                status, time_in_force, notes, source, created_at, updated_at, payload)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(order_id) DO UPDATE SET
                 status=excluded.status,
                 price=excluded.price,
                 updated_at=excluded.updated_at,
                 payload=excluded.payload
            """,
            (
                row["order_id"], row.get("symbol"), row.get("side"),
                row.get("order_type") or row.get("type") or "MARKET",
                float(row.get("quantity", 0)),
                row.get("price"), row.get("stop_price"),
                row.get("status", "PENDING"),
                row.get("time_in_force", "DAY"),
                row.get("notes", ""),
                row.get("source", "manual"),
                row["created_at"], row["updated_at"], payload_json,
            ),
        )
        await conn.commit()
    log.info(f"[storage] saved order {oid} symbol={row.get('symbol')} status={row.get('status')}")
    return oid


# Purpose: Define the async function `list_orders` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def list_orders(symbol: Optional[str] = None, limit: int = 100) -> List[Dict[str, Any]]:
    async with _connect() as conn:
        await _ensure_schema(conn)
        if symbol:
            cur = await conn.execute(
                "SELECT payload FROM orders WHERE symbol=? ORDER BY created_at DESC LIMIT ?",
                (symbol.upper(), limit),
            )
        else:
            cur = await conn.execute(
                "SELECT payload FROM orders ORDER BY created_at DESC LIMIT ?", (limit,)
            )
        rows = await cur.fetchall()
    return [json.loads(r[0]) for r in rows]


# Purpose: Define the async function `get_order` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def get_order(order_id: str) -> Optional[Dict[str, Any]]:
    async with _connect() as conn:
        await _ensure_schema(conn)
        cur = await conn.execute("SELECT payload FROM orders WHERE order_id=?", (order_id,))
        row = await cur.fetchone()
    return json.loads(row[0]) if row else None


# ── Positions ───────────────────────────────────────────────────────────────

# Purpose: Define the async function `upsert_position` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def upsert_position(position: Dict[str, Any]) -> None:
    row = {**position, "updated_at": _now()}
    payload = json.dumps(row, default=str)
    async with _connect() as conn:
        await _ensure_schema(conn)
        await conn.execute(
            """INSERT INTO positions
               (symbol, quantity, avg_entry, current_price, sector, asset_class, updated_at, payload)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(symbol) DO UPDATE SET
                 quantity=excluded.quantity,
                 avg_entry=excluded.avg_entry,
                 current_price=excluded.current_price,
                 updated_at=excluded.updated_at,
                 payload=excluded.payload
            """,
            (
                position["symbol"],
                float(position.get("quantity", 0)),
                float(position.get("avg_entry", 0)),
                float(position.get("current_price", 0)),
                position.get("sector"),
                position.get("asset_class"),
                row["updated_at"], payload,
            ),
        )
        await conn.commit()


# Purpose: Define the async function `list_positions` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def list_positions(limit: int = 200) -> List[Dict[str, Any]]:
    async with _connect() as conn:
        await _ensure_schema(conn)
        cur = await conn.execute(
            "SELECT payload FROM positions ORDER BY updated_at DESC LIMIT ?", (limit,)
        )
        rows = await cur.fetchall()
    return [json.loads(r[0]) for r in rows]


# ── Alerts ──────────────────────────────────────────────────────────────────

# Purpose: Define the async function `save_alert` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def save_alert(alert: Dict[str, Any]) -> str:
    aid = alert.get("id") or f"alrt_{uuid.uuid4().hex[:10]}"
    payload_blob = json.dumps({**alert, "id": aid, "created_at": alert.get("created_at", _now())}, default=str)
    async with _connect() as conn:
        await _ensure_schema(conn)
        await conn.execute(
            """INSERT INTO alerts (id, symbol, alert_type, condition_value, message, is_active, created_at, payload)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET
                 condition_value=excluded.condition_value,
                 is_active=excluded.is_active,
                 payload=excluded.payload
            """,
            (aid, alert["symbol"], alert.get("alert_type", "price_above"),
             alert.get("condition_value"), alert.get("message", ""),
             1 if alert.get("is_active", True) else 0,
             alert.get("created_at", _now()), payload_blob),
        )
        await conn.commit()
    return aid


# Purpose: Define the async function `list_alerts` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def list_alerts(active_only: bool = True) -> List[Dict[str, Any]]:
    async with _connect() as conn:
        await _ensure_schema(conn)
        q = ("SELECT payload FROM alerts WHERE is_active=1 ORDER BY created_at DESC"
             if active_only else
             "SELECT payload FROM alerts ORDER BY created_at DESC")
        cur = await conn.execute(q)
        rows = await cur.fetchall()
    return [json.loads(r[0]) for r in rows]


# Purpose: Define the async function `delete_alert` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def delete_alert(alert_id: str) -> bool:
    async with _connect() as conn:
        await _ensure_schema(conn)
        cur = await conn.execute("UPDATE alerts SET is_active=0 WHERE id=?", (alert_id,))
        await conn.commit()
    return cur.rowcount > 0


# ── Agent checkpoints ───────────────────────────────────────────────────────

# Purpose: Define the async function `save_checkpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def save_checkpoint(agent_name: str, task: str, step: int, status: str, payload: Dict[str, Any]) -> str:
    cid = f"chk_{uuid.uuid4().hex[:10]}"
    blob = json.dumps(payload, default=str)
    async with _connect() as conn:
        await _ensure_schema(conn)
        await conn.execute(
            """INSERT INTO agent_checkpoints (checkpoint_id, agent_name, task, step, status, created_at, payload)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (cid, agent_name, task[:200], step, status, _now(), blob),
        )
        await conn.commit()
    return cid


# Purpose: Define the async function `latest_checkpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def latest_checkpoint(agent_name: str, task: str) -> Optional[Dict[str, Any]]:
    async with _connect() as conn:
        await _ensure_schema(conn)
        cur = await conn.execute(
            """SELECT checkpoint_id, step, status, payload, created_at FROM agent_checkpoints
               WHERE agent_name=? AND task=? ORDER BY created_at DESC LIMIT 1""",
            (agent_name, (task or "")[:200]),
        )
        row = await cur.fetchone()
    if not row:
        return None
    return {
        "checkpoint_id": row[0], "step": row[1], "status": row[2],
        "payload": json.loads(row[3]), "created_at": row[4],
    }


# Purpose: Define the async function `list_checkpoints` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def list_checkpoints(limit: int = 20) -> List[Dict[str, Any]]:
    async with _connect() as conn:
        await _ensure_schema(conn)
        cur = await conn.execute(
            """SELECT checkpoint_id, agent_name, task, step, status, created_at
               FROM agent_checkpoints ORDER BY created_at DESC LIMIT ?""",
            (limit,),
        )
        rows = await cur.fetchall()
    return [
        {"checkpoint_id": r[0], "agent_name": r[1], "task": r[2],
         "step": r[3], "status": r[4], "created_at": r[5]}
        for r in rows
    ]


# ── Stats ───────────────────────────────────────────────────────────────────

# Purpose: Define the async function `stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def stats() -> Dict[str, Any]:
    out: Dict[str, Any] = {"orders": 0, "positions": 0, "alerts": 0,
                            "agent_checkpoints": 0, "rag_documents": 0,
                            "db_path": str(DB_PATH), "backend": "sqlite/aiosqlite"}
    try:
        async with _connect() as conn:
            await _ensure_schema(conn)
            for table in ("orders", "positions", "alerts", "agent_checkpoints", "rag_documents"):
                cur = await conn.execute(f"SELECT COUNT(*) FROM {table}")
                row = await cur.fetchone()
                out[table] = row[0] if row else 0
    except StorageUnavailable as e:
        out["backend"] = f"unavailable: {e}"
    return out


# Purpose: Define the function `backend_status` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def backend_status() -> Dict[str, Any]:
    return {
        "aiosqlite_installed": _aiosqlite is not None,
        "db_path": str(DB_PATH),
    }

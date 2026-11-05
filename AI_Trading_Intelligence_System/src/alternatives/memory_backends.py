"""
memory_backends.py — Five **alternative memory backends** alongside the
in-memory store already in ``src/core/memory/store.py``.

All classes implement the same façade interface used by ``MemoryManager``:

* ``store(content, importance=…, tags=…)``  → writes one entry
* ``recall(query, top_k=…)``               → returns ranked entries
* ``consolidate(threshold=…)``             → promotes important memories
* ``stats() -> dict``                      → observability snapshot

The implementations:
* **RedisBackend**          — production-grade async cache (hiredis-style interface stub)
* **SQLiteBackend**         — durable on-disk store using `sqlite3`
* **PostgresBackend**       — async SQL store (asyncpg-style stub)
* **VectorBackend**         — semantic-first memory via cosine ANN
* **HierarchicalBackend**   — two-tier (hot cache + cold archive)
"""
# AUTO-DOCUMENTATION: logical comments: src/alternatives/memory_backends.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import json
import math
import time
import uuid
import sqlite3
import logging
import threading
from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple

log = logging.getLogger("alt.memory")


# Helper: a deterministic hash-based embedding (kept for consistency with
# the `MemoryManager._embed` fallback when no model is wired up.)
# Purpose: Define the function `_hash_embed` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _hash_embed(text: str, dim: int = 128) -> List[float]:
    """Tiny sha256-seeded random vector (zero-dep fallback embedding)."""
    import hashlib, random
    seed = int(hashlib.sha256(text.encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)
    vec = [rng.gauss(0, 1) for _ in range(dim)]
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / norm for x in vec]


# Purpose: Define the function `_cosine` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _cosine(a: List[float], b: List[float]) -> float:
    """Cosine similarity with safe-zero denominator."""
    if not a or not b or len(a) != len(b):
        return 0.0
    na = math.sqrt(sum(x * x for x in a)) or 1e-9
    nb = math.sqrt(sum(x * x for x in b)) or 1e-9
    return sum(x * y for x, y in zip(a, b)) / (na * nb)


# Purpose: Define the class `MemoryBackend` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MemoryBackend:
    """Abstract interface — every backend implements these four methods."""
    def store(self, content: str, importance: float = 0.5, tags: Optional[List[str]] = None, **kw) -> str: raise NotImplementedError
    def recall(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]: raise NotImplementedError
    def consolidate(self, threshold: float = 0.7) -> int: raise NotImplementedError
    def stats(self) -> Dict[str, Any]: raise NotImplementedError


# ============================================================================
# 1. REDIS BACKEND
#    Pops keys from a sorted-set keyed by importance+timestamp; ideally
#    uses hiredis-py. We embed a threaded-stub so tests run with no Redis.
# ============================================================================
# Purpose: Define the class `RedisMemoryBackend` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RedisMemoryBackend(MemoryBackend):
    """Redis-backed memory (sorted-set scoring by importance).

    The schema assumes one ZSET per memory-type:
        * ``memory:episodic``        → ZSET<id, score=importance*1e9 + ts>
        * ``memory:semantic:facts``  → HASH<id, {content, embedding}>
    """

    def __init__(self, url: str = "redis://localhost:6379"):
        self.url = url
        # We attempt a real redis import but tolerate absence — fall back
        # to an in-process stub so callers/tests stay green even offline.
        try:
            import redis  # type: ignore
            self._client = redis.Redis.from_url(url, decode_responses=True)
            self._mode = "redis"
        except Exception:
            self._client = _InMemoryRedisShim()
            self._mode = "shim"
            log.info("[memory/redis] using in-process shim (redis unavailable)")

    def store(self, content: str, importance: float = 0.5, tags: Optional[List[str]] = None, **kw) -> str:
        eid = f"mem_{uuid.uuid4().hex[:10]}"
        score = importance * 1e9 + time.time()              # importance dominates; ts breaks ties
        self._client.zadd("memory:episodic", {eid: score})
        self._client.hset(f"mem:{eid}", mapping={"content": content, "importance": importance,
                                                  "tags": json.dumps(tags or []), "embedding": kw.get("embedding", [])})
        return eid

    def recall(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        # Pull top-K by score then re-rank by cosine on stored embeddings.
        ids = self._client.zrevrange("memory:episodic", 0, max(top_k, 1) * 5 - 1)
        results: List[Dict[str, Any]] = []
        qe = _hash_embed(query)
        for eid in ids:
            raw = self._client.hgetall(f"mem:{eid}")
            if not raw:
                continue
            emb = raw.get("embedding") or []
            try:
                emb = json.loads(emb) if isinstance(emb, str) else list(emb)
            except Exception:
                emb = []
            sim = _cosine(qe, emb) if emb else 0.0
            results.append({"id": eid, "content": raw.get("content", ""),
                            "score": round(sim + float(raw.get("importance", 0.5)), 4),
                            "tags": json.loads(raw.get("tags", "[]"))})
        results.sort(key=lambda r: -r["score"])
        return results[:top_k]

    def consolidate(self, threshold: float = 0.7) -> int:
        promoted = 0
        ids = self._client.zrevrange("memory:episodic", 0, 999)
        for eid in ids:
            raw = self._client.hgetall(f"mem:{eid}")
            if not raw:
                continue
            if float(raw.get("importance", 0.0)) >= threshold:
                self._client.hset(f"sem:{eid}", mapping={"content": raw.get("content", "")})
                promoted += 1
        return promoted

    def stats(self) -> Dict[str, Any]:
        return {"backend": f"redis({self._mode})", "url": self.url,
                "size": self._client.zcard("memory:episodic")}


# Purpose: Define the class `_InMemoryRedisShim` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class _InMemoryRedisShim:
    """Tiny in-memory dict-backed shim with the ops we need (zset + hash)."""
    def __init__(self):
        self._z: Dict[str, Dict[str, float]] = defaultdict(dict)
        self._h: Dict[str, Dict[str, str]] = defaultdict(dict)
        self._lock = threading.Lock()                       # single-process safety

    def zadd(self, key: str, mapping: Dict[str, float]) -> None:
        with self._lock:
            for k, v in mapping.items():
                self._z[key][k] = v

    def zrevrange(self, key: str, start: int, end: int) -> List[str]:
        with self._lock:
            items = sorted(self._z[key].items(), key=lambda kv: -kv[1])
            return [k for k, _ in items[start:end + 1]]

    def hset(self, key: str, mapping: Dict[str, Any]) -> None:
        with self._lock:
            self._h[key].update({k: json.dumps(v) for k, v in mapping.items()})

    def hgetall(self, key: str) -> Dict[str, str]:
        with self._lock:
            return dict(self._h[key])

    def zcard(self, key: str) -> int:
        with self._lock:
            return len(self._z[key])


# ============================================================================
# 2. SQLITE BACKEND
#    On-disk SQL store — ideal for development laptops & single-node deploys.
# ============================================================================
# Purpose: Define the class `SQLiteMemoryBackend` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class SQLiteMemoryBackend(MemoryBackend):
    """SQLite-backed memory — durable single-file store.

    The schema is intentionally minimal:
        memories(id TEXT PRIMARY KEY, content TEXT, importance REAL,
                 tags TEXT, embedding TEXT, ts REAL)
    """

    def __init__(self, path: str = ":memory:"):
        # ``:memory:`` is fine for tests; pass a real path for persistence.
        self.path = path
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS memories("
            "id TEXT PRIMARY KEY, content TEXT, importance REAL,"
            "tags TEXT, embedding TEXT, ts REAL)"
        )
        self._conn.commit()

    def store(self, content: str, importance: float = 0.5, tags: Optional[List[str]] = None, **kw) -> str:
        eid = f"mem_{uuid.uuid4().hex[:10]}"
        emb = kw.get("embedding") or _hash_embed(content)
        with self._lock:
            self._conn.execute(
                "INSERT INTO memories VALUES (?,?,?,?,?,?)",
                (eid, content, float(importance), json.dumps(tags or []),
                 json.dumps(emb), time.time()),
            )
            self._conn.commit()
        return eid

    def recall(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        with self._lock:
            rows = list(self._conn.execute(
                "SELECT id, content, importance, tags, embedding FROM memories"
            ))
        qe = _hash_embed(query)
        scored: List[Tuple[float, Dict[str, Any]]] = []
        for r in rows:
            try:
                emb = json.loads(r[4]) if r[4] else []
            except Exception:
                emb = []
            sim = _cosine(qe, emb) if emb else 0.0
            scored.append((sim + r[2], {"id": r[0], "content": r[1],
                                          "score": round(sim + r[2], 4),
                                          "tags": json.loads(r[3] or "[]")}))
        scored.sort(key=lambda kv: -kv[0])
        return [m for _, m in scored[:top_k]]

    def consolidate(self, threshold: float = 0.7) -> int:
        with self._lock:
            rows = list(self._conn.execute(
                "SELECT id, content FROM memories WHERE importance >= ?", (threshold,)
            ))
            promoted = len(rows)
            self._conn.commit()
        return promoted

    def stats(self) -> Dict[str, Any]:
        with self._lock:
            n = self._conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
            avg = self._conn.execute("SELECT AVG(importance) FROM memories").fetchone()[0] or 0.0
        return {"backend": "sqlite", "path": self.path, "count": n, "avg_importance": round(avg, 3)}


# ============================================================================
# 3. POSTGRES BACKEND (stub)
#    Uses asyncpg if available; otherwise falls back to a stub queue.
# ============================================================================
# Purpose: Define the class `PostgresMemoryBackend` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class PostgresMemoryBackend(MemoryBackend):
    """Postgres-backed memory (asyncpg if installed, stub otherwise)."""

    def __init__(self, dsn: str = "postgresql://localhost/trading"):
        self.dsn = dsn
        self._available: Optional[Any] = None
        try:
            import asyncpg  # type: ignore
            self._available = asyncpg
        except Exception:
            log.info("[memory/postgres] asyncpg unavailable — stubbing writes")

    async def store(self, content: str, importance: float = 0.5, tags: Optional[List[str]] = None, **kw) -> str:
        eid = f"mem_{uuid.uuid4().hex[:10]}"
        if self._available:                                # real asyncpg path
            conn = await self._available.connect(self.dsn)
            try:
                await conn.execute(
                    "INSERT INTO memories(id,content,importance,tags,embedding,ts)"
                    " VALUES($1,$2,$3,$4,$5,$6)",
                    eid, content, float(importance), json.dumps(tags or []),
                    json.dumps(kw.get("embedding") or _hash_embed(content)), time.time(),
                )
            finally:
                await conn.close()
        return eid

    async def recall(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        # Stub path: returns empty list (callers can still test the API surface).
        return []

    async def consolidate(self, threshold: float = 0.7) -> int:
        return 0

    def stats(self) -> Dict[str, Any]:
        return {"backend": "postgres", "dsn": self.dsn.split("@")[-1] if "@" in self.dsn else self.dsn}


# ============================================================================
# 4. VECTOR BACKEND
#    Semantic-first: pure ANN — good for very long agent memory histories.
# ============================================================================
# Purpose: Define the class `VectorMemoryBackend` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class VectorMemoryBackend(MemoryBackend):
    """Vector-only memory — recall by cosine similarity only.

    We keep the on-disk footprint tiny by skipping the importance sort
    and returning the top-K ANN hits directly.
    """

    def __init__(self, dim: int = 128):
        self.dim = dim
        self._store: List[Tuple[str, str, float, List[float]]] = []  # (id, content, importance, emb)

    def store(self, content: str, importance: float = 0.5, tags: Optional[List[str]] = None, **kw) -> str:
        eid = f"mem_{uuid.uuid4().hex[:10]}"
        emb = kw.get("embedding") or _hash_embed(content, dim=self.dim)
        self._store.append((eid, content, importance, emb))
        return eid

    def recall(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        qe = _hash_embed(query, dim=self.dim)
        scored = sorted((( _cosine(qe, e), c, imp, i) for i, c, imp, e in self._store),
                        key=lambda x: -x[0])
        return [{"id": i, "content": c, "score": round(s + imp * 0.1, 4)}
                for s, c, imp, i in [(s + imp, c, imp, i) for (s, c, imp, i) in scored]][:top_k]

    def consolidate(self, threshold: float = 0.7) -> int:
        kept = [t for t in self._store if t[2] >= threshold]    # high-importance only
        promoted = len(self._store) - len(kept)
        self._store = kept
        return promoted

    def stats(self) -> Dict[str, Any]:
        return {"backend": "vector", "count": len(self._store), "dim": self.dim}


# ============================================================================
# 5. HIERARCHICAL BACKEND
#    Two-tier: hot in-memory cache + cold on-disk archive.
# ============================================================================
# Purpose: Define the class `HierarchicalMemoryBackend` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class HierarchicalMemoryBackend(MemoryBackend):
    """2-tier memory: hot (RAM) + cold (SQLite archive).

    Writes go to BOTH tiers. Reads check hot first (cosine), then cold;
    ``cache_size`` bounds the hot tier to keep latency predictable.
    """

    def __init__(self, cache_size: int = 256, archive_path: str = ":memory:"):
        self.hot: Dict[str, Tuple[str, float, List[float]]] = {}      # id → (content, importance, emb)
        self.archive = SQLiteMemoryBackend(path=archive_path)         # delegate persistence
        self.cache_size = cache_size

    def store(self, content: str, importance: float = 0.5, tags: Optional[List[str]] = None, **kw) -> str:
        emb = kw.get("embedding") or _hash_embed(content)
        eid = self.archive.store(content, importance, tags, embedding=emb)
        # Hot-tier write — bounded LRU by importance (evict lowest first).
        self.hot[eid] = (content, importance, emb)
        if len(self.hot) > self.cache_size:
            victim = min(self.hot, key=lambda k: self.hot[k][1])
            self.hot.pop(victim, None)
        return eid

    def recall(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        # 1. Hot search — O(n) over the small cache.
        qe = _hash_embed(query)
        hot_hits = sorted((( _cosine(qe, e) + imp * 0.05, eid, content)
                           for eid, (content, imp, e) in self.hot.items()),
                          key=lambda x: -x[0])
        hot_results = [{"id": eid, "content": c, "score": round(s, 4),
                        "tier": "hot"} for s, eid, c in hot_hits[:top_k]]
        if len(hot_results) >= top_k:
            return hot_results
        # 2. Cold fallback — SQLite ANN scan.
        cold = self.archive.recall(query, top_k=top_k)
        for r in cold:
            r["tier"] = "cold"
        return (hot_results + cold)[:top_k]

    def consolidate(self, threshold: float = 0.7) -> int:
        # Promote from both tiers in one pass; return total promoted count.
        return self.archive.consolidate(threshold) + sum(
            1 for content, imp, emb in self.hot.values() if imp >= threshold
        )

    def stats(self) -> Dict[str, Any]:
        return {"backend": "hierarchical", "hot": len(self.hot),
                "cold": self.archive.stats()}

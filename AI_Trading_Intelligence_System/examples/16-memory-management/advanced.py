# AUTO-DOCUMENTATION: logical comments: examples/16-memory-management/advanced.py
# Purpose: Bank-grade memory management: a hierarchical store (hot in-memory
# cache + durable SQLite cold tier) with per-user scoping, TTL + size limits,
# PII masking before any persistence or audit preview, retry on persistence,
# importance-weighted consolidation, and a JSON checkpoint for recovery.
# Execution guide: imports/configuration load first, declarations define reusable
# behavior, and entry points expose it.

import json
import math
import os
import re
import sqlite3
import threading
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIT_PATH = os.path.join(HERE, "audit.jsonl")
COLD_DB_PATH = os.path.join(HERE, "memory.db")
CHECKPOINT_PATH = os.path.join(HERE, "checkpoint.json")

_NRIC_RE = re.compile(r"\b[SFT]\d{7}[A-Z]\b")
_CARD_RE = re.compile(r"\b(?:\d[ -]?){13,16}\b")


# Purpose: Define the function `mask_pii` and its public responsibility.
# Important: NRIC/card-like patterns are redacted BEFORE content is persisted or
# logged, so even the storage layer never holds raw PII (PDPA / IM8).
def mask_pii(text: str) -> str:
    return _CARD_RE.sub("[CARD_REDACTED]", _NRIC_RE.sub("[NRIC_REDACTED]", text))


# Purpose: Define the function `embed` and its public responsibility.
# Important: Deterministic pseudo-embedding shared by hot and cold tiers so the
# same text produces the same vector in both stores.
def embed(text: str, dim: int = 64) -> List[float]:
    import hashlib
    import random
    seed = int(hashlib.md5(text.encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)
    vec = [rng.gauss(0.0, 1.0) for _ in range(dim)]
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / norm for x in vec]


def cosine(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b))


# Purpose: Define the class `AuditLog` and its public responsibility.
# Important: Append-only JSONL; only masked content previews ever reach the log.
class AuditLog:
    def __init__(self, path: str = AUDIT_PATH):
        self.path = path
        self._fh = open(path, "a", encoding="utf-8")

    def record(self, event: Dict[str, Any]) -> None:
        event["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self._fh.write(json.dumps(event, default=str) + "\n")
        self._fh.flush()

    def close(self) -> None:
        self._fh.close()


# Purpose: Define the class `RetryPolicy` and its public responsibility.
# Important: Persistence writes are retried with backoff so a transient SQLite
# lock (common in multi-threaded banks) never silently drops a memory.
class RetryPolicy:
    def __init__(self, max_attempts: int = 3, base_delay_s: float = 0.01):
        self.max_attempts = max_attempts
        self.base_delay_s = base_delay_s

    def run(self, fn: Any) -> Any:
        attempt = 0
        while True:
            attempt += 1
            try:
                return fn()
            except sqlite3.OperationalError:
                if attempt >= self.max_attempts:
                    raise
                time.sleep(self.base_delay_s * attempt)


# Purpose: Define the class `SQLiteColdStore` and its public responsibility.
# Important: Durable cold tier; recall does a cosine scan over the user's rows.
class SQLiteColdStore:
    def __init__(self, path: str = COLD_DB_PATH):
        self.path = path
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS memories("
            "user TEXT, id TEXT PRIMARY KEY, content TEXT, importance REAL,"
            "embedding TEXT, ts REAL)"
        )
        self._conn.commit()
        self._retry = RetryPolicy()

    def store(self, user: str, content: str, importance: float,
              embedding: List[float]) -> str:
        memory_id = f"m_{uuid.uuid4().hex[:10]}"
        with self._lock:
            self._retry.run(lambda: self._conn.execute(
                "INSERT INTO memories VALUES (?,?,?,?,?,?)",
                (user, memory_id, content, importance,
                 json.dumps(embedding), time.time())))
            self._retry.run(self._conn.commit)
        return memory_id

    def recall(self, user: str, query_embedding: List[float], top_k: int) -> List[Dict[str, Any]]:
        with self._lock:
            rows = self._retry.run(lambda: list(self._conn.execute(
                "SELECT id, content, importance, embedding FROM memories WHERE user = ?",
                (user,))))
        scored = []
        for row in rows:
            emb = json.loads(row[3]) if row[3] else []
            sim = cosine(query_embedding, emb) + row[2] * 0.1
            scored.append((sim, {"id": row[0], "content": row[1],
                                 "importance": row[2], "tier": "cold"}))
        scored.sort(key=lambda x: -x[0])
        return [m for _, m in scored[:top_k]]

    def count(self, user: str) -> int:
        with self._lock:
            row = self._retry.run(lambda: self._conn.execute(
                "SELECT COUNT(*) FROM memories WHERE user = ?", (user,)).fetchone())
        return int(row[0])


# Purpose: Define the class `HotCache` and its public responsibility.
# Important: Bounded in-memory tier with TTL expiry and importance-based eviction;
# writes always mirror to cold storage so the hot tier is disposable.
class HotCache:
    def __init__(self, max_items: int = 256, ttl_seconds: float = 60.0):
        self.max_items = max_items
        self.ttl_seconds = ttl_seconds
        self._items: List[Dict[str, Any]] = []

    def push(self, user: str, content: str, importance: float,
             embedding: List[float], memory_id: str) -> None:
        self._items.append({
            "user": user, "id": memory_id, "content": content,
            "importance": importance, "embedding": embedding, "ts": time.time(),
        })
        while len(self._items) > self.max_items:
            victim = min(self._items, key=lambda i: (i["importance"], -i["ts"]))
            self._items.remove(victim)

    def recall(self, user: str, query_embedding: List[float], top_k: int) -> List[Dict[str, Any]]:
        now = time.time()
        alive = [i for i in self._items
                 if i["user"] == user and now - i["ts"] <= self.ttl_seconds]
        scored = sorted(alive,
                        key=lambda i: cosine(query_embedding, i["embedding"])
                        + i["importance"] * 0.1, reverse=True)
        hits = [dict(i, tier="hot") for i in scored[:top_k]]
        for h in hits:
            h["ts"] = now  # recency refresh on access
        return hits

    def size(self) -> int:
        return len(self._items)


# Purpose: Define the class `HierarchicalMemoryStore` and its public responsibility.
# Important: Single façade: write hits both tiers, recall checks hot first then
# falls back to cold, and every write is masked + audited. Per-user scoping is
# enforced in both tiers.
class HierarchicalMemoryStore:
    def __init__(self, cold_path: str = COLD_DB_PATH, checkpoint_path: str = CHECKPOINT_PATH):
        self.hot = HotCache()
        self.cold = SQLiteColdStore(cold_path)
        self.audit = AuditLog()
        self.checkpoint_path = checkpoint_path

    def write(self, user: str, content: str, importance: float = 0.5) -> str:
        safe = mask_pii(content)  # mask before ANY persistence
        embedding = embed(safe)
        memory_id = self.cold.store(user, safe, importance, embedding)
        self.hot.push(user, safe, importance, embedding, memory_id)
        self.audit.record({"event": "memory_write", "user": user,
                           "preview": safe[:80], "importance": importance})
        return memory_id

    def recall(self, user: str, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        qe = embed(mask_pii(query))
        hot_hits = self.hot.recall(user, qe, top_k)
        if len(hot_hits) >= top_k:
            return hot_hits[:top_k]
        cold_hits = self.cold.recall(user, qe, top_k)
        merged = {m["id"]: m for m in hot_hits + cold_hits}
        return sorted(merged.values(), key=lambda m: -m["importance"])[:top_k]

    def consolidate(self, threshold: float = 0.7) -> int:
        """Promote high-importance memories to durable cold storage status."""
        promoted = [i for i in self.hot._items if i["importance"] >= threshold]
        for item in promoted:
            self.cold.store(item["user"], item["content"], item["importance"],
                            item["embedding"])
        self.audit.record({"event": "consolidate", "count": len(promoted)})
        return len(promoted)

    def checkpoint(self) -> int:
        with open(self.checkpoint_path, "w", encoding="utf-8") as fh:
            json.dump(self.hot._items, fh, indent=2, default=str)
        return len(self.hot._items)

    def restore_checkpoint(self) -> int:
        if not os.path.exists(self.checkpoint_path):
            return 0
        with open(self.checkpoint_path, "r", encoding="utf-8") as fh:
            self.hot._items = json.load(fh)
        return len(self.hot._items)

    def stats(self, user: str) -> Dict[str, Any]:
        return {"hot": self.hot.size(), "cold": self.cold.count(user)}


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point demonstrating per-user scoping, PII masking, cold-tier
# durability across a fresh store, TTL eviction, consolidation, and checkpoints.
def main() -> None:
    store = HierarchicalMemoryStore()

    store.write("alice", "Q1 earnings beat estimates by 8%", 0.95)
    store.write("alice", "NRIC S1234567D referenced in onboarding notes", 0.9)
    store.write("alice", "executed bond rebalance of 40k", 0.8)
    store.write("bob", "prefers aggressive growth funds", 0.7)

    print("Recall 'alice' -> 'rebalance':")
    for hit in store.recall("alice", "rebalance", top_k=3):
        print(f"  [{hit['tier']}] {hit['content'][:60]}")

    print("Bob sees only his own memories (scoped recall):")
    for hit in store.recall("bob", "earnings", top_k=3):
        print(f"  [{hit['tier']}] {hit['content'][:60]}")

    # Durability: a fresh store reads back from SQLite (cold tier).
    fresh = HierarchicalMemoryStore()
    print(f"Fresh store cold reads for alice: "
          f"{[h['content'][:30] for h in fresh.recall('alice', 'earnings', 2)]}")

    promoted = store.consolidate(threshold=0.8)
    print(f"Consolidated {promoted} hot memories into cold storage")
    saved = store.checkpoint()
    print(f"Checkpointed {saved} hot entries to {store.checkpoint_path}")

    print(f"alice stats: {store.stats('alice')}")
    store.audit.close()
    print(f"Audit trail: {AUDIT_PATH}")


if __name__ == "__main__":
    main()

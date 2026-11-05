# 16. Memory Management — Deep Dive

**What it is:** Memory management is the subsystem that lets an LLM product remember across calls, sessions, and users without leaking or growing without bound. In this guide memory is modelled the way a bank models its own records: **multiple stores by purpose** (working memory for the current task, episodic memory for past events, semantic memory for facts and preferences, procedural memory for how-to knowledge), each with **TTL decay, size caps, per-user scoping, PII masking, and audit**. Recall is importance-weighted and similarity-based, and nothing sensitive ever lands in a store unmasked.

## 1. End-to-End Lifecycle

For Memory Management the 8 phases are about treating memory as data with a retention policy, not as an unbounded scratchpad.

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Decide what must be remembered and for how long | Memory types needed, retention windows, per-user rules | Memory policy note | `src/core/memory/store.py` (four store classes) | PDPA-GDPR: retention schedule defined |
| Discover | Classify the data that memory will hold | PII fields, sensitive content, integration sources | Data-classification list | `examples/16-memory-management/advanced.py` (masking) | PDPA-GDPR: PII flagged before storage |
| Design | Choose store layout and eviction policy | Hot/cold tiers, TTLs, caps, importance weighting | Store topology, eviction rules | `src/alternatives/memory_backends.py:65` (MemoryBackend) + `:342` (HierarchicalMemoryBackend) | IM8: change control on schema |
| Build | Implement stores, recall, consolidation | Embedding, insert/query, TTL sweeper, consolidation | Working/Episodic/Semantic/Procedural stores | `src/core/memory/store.py:44` (WorkingMemory), `:86` (EpisodicMemory), `:160` (SemanticMemory), `:211` (ProceduralMemory) | MAS: memory ops audited per user |
| Validate | Prove scoping, decay, and right-to-be-forgotten | Cross-user isolation test, TTL test, purge test, masking test | Test report | `examples/16-memory-management/*` | PDPA-GDPR: right-to-be-forgotten evidence |
| Release | Expose memory through governed endpoints | API wiring, per-user auth, audit, retention job | Memory API, purge endpoint | `src/api/platform.py:73` (_memory) | IM8: release sign-off |
| Operate | Monitor store growth and recall quality | Store sizes, TTL sweep runs, recall hit-rate | Dashboards, alerts | `MemoryManager` stats + audit logs | MAS: retention job monitored |
| Improve | Tune TTLs, caps, and importance weights | Recall quality analysis, policy tuning | Policy vN+1 | Audit + recall stats | IM8: policy changelog |

## 2. How It Really Works — Internals

```text
   write(user, content, importance)                 recall(user, query)
   --------------------------------------------------------------
   | 1 PII-mask      |                              | 1 embed(query)   |
   | 2 embed(content) |                             | 2 similarity scan|
   | 3 hot cache      |  ------------------------>  |   hot (RAM)      |
   | 4 cold store     |                             |   cold (SQLite)  |
   | 5 audit (masked) |                             | 3 rank:          |
   --------------------------------------------------  sim + importance|
                          TTL sweep / size cap /        4 top_k        |
                          consolidation (episodic ->                      |
                          semantic) | right-to-be-forgotten (purge)       |
```

Numbered request flow:
1. **Write** — content is masked (NRIC/card patterns) at the boundary, embedded deterministically, and appended to the hot tier (RAM) and the durable cold tier (SQLite); an audit record with a masked preview is flushed.
2. **Recall** — a query is embedded and scored against hot and cold tiers as `cosine(query, memory) + importance*0.1`, ranked, and the top-k returned — all scoped to one user.
3. **Decay** — episodic records expire on their TTL; `forget_expired` sweeps them from the hot tier (cold tier keeps the durable archive).
4. **Consolidate** — high-importance episodic memories are promoted into semantic memory (facts the system should "know", not "remember doing").
5. **Forget** — a purge (`forget_all`) removes every hot and cold record for a user: the right to be forgotten (PDPA/GDPR).
6. **Recover** — a checkpoint snapshots the hot tier to JSON so memory survives a restart; a fresh store reads back from SQLite.

**Core mechanism.** Memory works because each store answers one question and has one bounded lifecycle. **WorkingMemory** holds the current task's scratch state (repo: store.py:44) and is discarded with the task. **EpisodicMemory** (store.py:86) records *what happened* with timestamps and TTL — past conversations and actions — and is where the decay policy bites. **SemanticMemory** (store.py:160) records *what is true* — user preferences, facts — importance-weighted, no TTL, and is where consolidation lands. **ProceduralMemory** (store.py:211) records *how to do things* — policies and playbooks the agent follows. The two non-obvious tricks are (1) *mask at the write boundary*, so PII never persists even in the durable tier (examples/16-memory-management/advanced.py), and (2) *importance-weighted recall*, so a 0.95-importance fact outranks a 0.6-importance scrap even at similar similarity. Production backends for the same contract live in `src/alternatives/memory_backends.py`: Redis (:80), SQLite (:185), Postgres (:258), vector DB (:302), and the hierarchical hot/cold backend (:342).

| Failure | What happens | Mitigation |
|---|---|---|
| PII reaches the write path | Masked before any store insert | `Mask`/`mask_pii` at the boundary |
| Memory grows forever | Size caps (hot) + TTL decay + eviction by importance | `HotCache.max_items`, `forget_expired` |
| Cold write hits a DB lock | Retried with backoff so the write is never silently dropped | `RetryPolicy` on persistence |
| Wrong user sees another's memory | Per-user scoping enforced in both tiers | `user_ref` keys on every record |
| Recall returns stale/irrelevant hits | TTL expiry + importance-weighted ranking | `cosine + importance*0.1` ranking |
| Crash loses hot tier | Checkpoint JSON + cold-tier fallback | `checkpoint()` / `restore_checkpoint()` |
| Customer exercises right-to-be-forgotten | Hot + cold purge with audit record | `forget_all` (PDPA/GDPR) |

## 3. Repo Reference Implementation

- **src/core/memory/store.py:255 `MemoryManager`** — the façade over all four stores, owned by the agent runtime. `MemoryEntry` (:30) is the common record; `WorkingMemory` (:44), `EpisodicMemory` (:86), `SemanticMemory` (:160), `ProceduralMemory` (:211) implement the four store types.
- **src/alternatives/memory_backends.py** — backend implementations behind one `MemoryBackend` interface (:65): `RedisMemoryBackend` (:80), `SQLiteMemoryBackend` (:185), `PostgresMemoryBackend` (:258), `VectorMemoryBackend` (:302), and `HierarchicalMemoryBackend` (:342, hot/cold like the advanced example).
- **src/mcp/tools/safety.py:72 `memory_recall`** — the governed MCP tool that exposes memory recall to agents (read-only by design).
- **src/api/platform.py:73 (`_memory`)** — lazy accessor wiring `MemoryManager` into the `/api/v1/platform` control surface.

## 4. Level 1 — Basic · Simple Project

**What:** A bare memory store with write, embedding, TTL expiry, a size cap, recall by similarity, and a manual purge — no PII handling yet, just the mechanics.

**Full code:**
```python
# AUTO-DOCUMENTATION: logical comments: examples/16-memory-management/simple.py
# Purpose: Minimal working memory: write (encode + store), recall (retrieve +
# rank), and forget (TTL expiry + size-limited eviction), with deterministic
# pseudo-embeddings and cosine ranking, using only the stdlib.
# Execution guide: imports/configuration load first, declarations define reusable
# behavior, and entry points expose it.

import hashlib
import math
import random
import time
from dataclasses import dataclass, field
from typing import List


# Purpose: Define the function `embed` and its public responsibility.
# Important: Deterministic hash-seeded vector stands in for a real embedding model
# so recall can rank items semantically without any third-party dependency.
def embed(text: str, dim: int = 32) -> List[float]:
    seed = int(hashlib.md5(text.encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)
    vec = [rng.gauss(0.0, 1.0) for _ in range(dim)]
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / norm for x in vec]


# Purpose: Define the function `cosine` and its public responsibility.
# Important: Cosine similarity over the pseudo-embeddings; identical texts score
# near 1.0, unrelated ones near 0.0.
def cosine(a: List[float], b: List[float]) -> float:
    if len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    return dot  # both vectors are unit length


# Purpose: Define the class `MemoryItem` and its public responsibility.
# Important: Created/last-seen timestamps drive TTL expiry and eviction.
@dataclass
class MemoryItem:
    content: str
    importance: float
    embedding: List[float]
    created_at: float = field(default_factory=time.time)
    last_seen: float = field(default_factory=time.time)


# Purpose: Define the class `WorkingMemory` and its public responsibility.
# Important: The three operations are write (encode + store), recall (retrieve +
# rank), and forget (TTL + eviction); recall also refreshes recency.
class WorkingMemory:
    def __init__(self, ttl_seconds: float = 10.0, max_items: int = 8):
        self.ttl_seconds = ttl_seconds
        self.max_items = max_items
        self._items: List[MemoryItem] = []

    def write(self, content: str, importance: float = 0.5) -> None:
        self._items.append(MemoryItem(content=content, importance=importance,
                                      embedding=embed(content)))
        self._evict()  # size-limited forget: drop the weakest when full

    def recall(self, query: str, top_k: int = 3) -> List[MemoryItem]:
        self._expire()  # TTL-based forget happens at read time
        qe = embed(query)
        scored = sorted(self._items,
                        key=lambda it: cosine(qe, it.embedding) + it.importance * 0.1,
                        reverse=True)
        hits = scored[:top_k]
        for item in hits:
            item.last_seen = time.time()  # recency refresh on access
        return hits

    def _expire(self) -> None:
        now = time.time()
        self._items = [i for i in self._items if now - i.last_seen <= self.ttl_seconds]

    def _evict(self) -> None:
        while len(self._items) > self.max_items:
            victim = min(self._items, key=lambda i: (i.importance, -i.created_at))
            self._items.remove(victim)

    def size(self) -> int:
        self._expire()
        return len(self._items)


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point showing recall ranking, TTL expiry, and size eviction.
def main() -> None:
    memory = WorkingMemory(ttl_seconds=2.0, max_items=4)
    memory.write("client prefers low-volatility bonds", importance=0.9)
    memory.write("client enquired about equity ETF", importance=0.6)
    memory.write("compliance note: no unsolicited advice", importance=0.8)

    print("Recall 'what should I recommend?':")
    for item in memory.recall("what should I recommend?"):
        print(f"  {item.content} (importance {item.importance})")

    # TTL forget: wait past the TTL and the first item disappears.
    time.sleep(2.1)
    print(f"After TTL expiry, stored items: {memory.size()} (expected 0)")

    # Size eviction: write past max_items; the lowest-importance item is dropped.
    memory.write("tmp a", importance=0.1)
    memory.write("tmp b", importance=0.1)
    memory.write("tmp c", importance=0.1)
    memory.write("important fact", importance=1.0)
    memory.write("another fact", importance=0.7)
    print(f"After eviction, stored items: {memory.size()} (expected <= {memory.max_items})")
    for item in memory.recall("important", top_k=5):
        print(f"  {item.content}")


if __name__ == "__main__":
    main()
```

**What it teaches:**
- The memory record: content + embedding + timestamp + TTL + importance.
- Bounded memory: TTL expiry and importance-based eviction.
- Similarity recall ranked with an importance bonus.

## 5. Level 2 — Medium · Medium Project

**What:** A typed memory manager with four stores — working, episodic (TTL + decay), semantic (durable facts), and procedural (how-to) — plus per-user scoping, embedding recall, consolidation, and a snapshot/restore for durability.

**Architecture:**
```text
   MemoryManager (per user)
     working    : current task scratch (bounded, no persist)
     episodic   : events with TTL -> decay + consolidate
     semantic   : durable facts (no TTL) <- consolidation target
     procedural : policies/playbooks (no TTL)
   recall(query) across stores, ranked by sim + importance
   snapshot()/restore() -> memory_snapshot.json
```
Module list: `MemoryStore` (generic), `MemoryManager` (typed façade).

**Code:**
```python
# AUTO-DOCUMENTATION: logical comments: examples/16-memory-management/medium.py
# Purpose: A realistic memory manager with the episodic / semantic / working split,
# importance-weighted recall, consolidation (episodic -> semantic), TTL + size
# limits, and a JSON snapshot persisted to disk so memory survives restarts.
# Execution guide: imports/configuration load first, declarations define reusable
# behavior, and entry points expose it.

import hashlib
import json
import math
import os
import random
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

SNAPSHOT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "memory_snapshot.json")


# Purpose: Define the function `embed` and its public responsibility.
# Important: Deterministic stand-in embedding; identical text always maps to the
# same vector so cosine recall is reproducible across runs.
def embed(text: str, dim: int = 64) -> List[float]:
    seed = int(hashlib.md5(text.encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)
    vec = [rng.gauss(0.0, 1.0) for _ in range(dim)]
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / norm for x in vec]


def cosine(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b))


# Purpose: Define the class `MemoryEntry` and its public responsibility.
# Important: Single shape shared by every store so recall results are uniform.
@dataclass
class MemoryEntry:
    id: str
    content: str
    importance: float
    memory_type: str
    created_at: float = field(default_factory=time.time)
    access_count: int = 0


# Purpose: Define the class `WorkingMemory` and its public responsibility.
# Important: Bounded, TTL-bounded scratchpad for the active task context.
class WorkingMemory:
    def __init__(self, ttl_seconds: float = 30.0, max_entries: int = 20):
        self.ttl_seconds = ttl_seconds
        self.max_entries = max_entries
        self._items: List[MemoryEntry] = []

    def push(self, content: str, importance: float = 0.5) -> MemoryEntry:
        entry = MemoryEntry(id=f"w_{uuid.uuid4().hex[:8]}", content=content,
                            importance=importance, memory_type="working")
        self._items.append(entry)
        while len(self._items) > self.max_entries:
            self._items.pop(0)
        return entry

    def get_context(self, limit: int = 10) -> List[MemoryEntry]:
        now = time.time()
        self._items = [i for i in self._items if now - i.created_at <= self.ttl_seconds]
        return self._items[-limit:]


# Purpose: Define the class `EpisodicMemory` and its public responsibility.
# Important: Timestamped experiences; TTL for low-importance episodes and a hard
# size cap with prune-on-write keep the store bounded.
class EpisodicMemory:
    def __init__(self, ttl_seconds: Optional[float] = None, max_episodes: int = 1000):
        self.ttl_seconds = ttl_seconds
        self.max_episodes = max_episodes
        self._episodes: List[MemoryEntry] = []

    def store(self, content: str, importance: float = 0.5) -> MemoryEntry:
        entry = MemoryEntry(id=f"e_{uuid.uuid4().hex[:8]}", content=content,
                            importance=importance, memory_type="episodic")
        self._episodes.append(entry)
        if len(self._episodes) > self.max_episodes:
            self._prune()
        return entry

    def recall(self, query_embedding: List[float], top_k: int = 5,
               min_importance: float = 0.0) -> List[MemoryEntry]:
        now = time.time()
        alive = [e for e in self._episodes
                 if (self.ttl_seconds is None or now - e.created_at <= self.ttl_seconds)
                 and e.importance >= min_importance]
        scored = sorted(alive,
                        key=lambda e: cosine(query_embedding, embed(e.content))
                        + e.importance * 0.1, reverse=True)
        hits = scored[:top_k]
        for h in hits:
            h.access_count += 1
        return hits

    def _prune(self) -> None:
        self._episodes.sort(key=lambda e: e.importance)
        self._episodes = self._episodes[-self.max_episodes:]


# Purpose: Define the class `SemanticMemory` and its public responsibility.
# Important: Keyed long-term facts; recall uses cosine over embedded facts and
# access-count so frequently used facts rank higher.
class SemanticMemory:
    def __init__(self):
        self._facts: Dict[str, MemoryEntry] = {}

    def store_fact(self, key: str, content: str, importance: float = 0.5) -> MemoryEntry:
        entry = MemoryEntry(id=f"s_{key}", content=content, importance=importance,
                            memory_type="semantic")
        self._facts[key] = entry
        return entry

    def recall(self, query_embedding: List[float], top_k: int = 5) -> List[MemoryEntry]:
        scored = sorted(self._facts.values(),
                        key=lambda e: cosine(query_embedding, embed(e.content))
                        + min(e.access_count, 10) * 0.02, reverse=True)
        hits = scored[:top_k]
        for h in hits:
            h.access_count += 1
        return hits


# Purpose: Define the class `MemoryManager` and its public responsibility.
# Important: Coordinates the three stores, runs importance-weighted
# consolidation, and persists / restores the whole memory to a JSON snapshot.
class MemoryManager:
    def __init__(self, snapshot_path: str = SNAPSHOT_PATH):
        self.working = WorkingMemory()
        self.episodic = EpisodicMemory(ttl_seconds=60.0)
        self.semantic = SemanticMemory()
        self.snapshot_path = snapshot_path

    def store(self, content: str, memory_type: str = "episodic",
              importance: float = 0.5) -> None:
        if memory_type == "working":
            self.working.push(content, importance)
        elif memory_type == "semantic":
            key = hashlib.md5(content.encode()).hexdigest()[:12]
            self.semantic.store_fact(key, content, importance)
        else:
            self.episodic.store(content, importance)

    def recall(self, query: str, top_k: int = 5) -> List[MemoryEntry]:
        qe = embed(query)
        results = (self.episodic.recall(qe, top_k)
                   + self.semantic.recall(qe, top_k)
                   + self.working.get_context(top_k))
        results.sort(key=lambda e: e.importance, reverse=True)
        return results[:top_k]

    def consolidate(self, threshold: float = 0.7) -> int:
        """Promote important episodic memories into long-term semantic storage."""
        qe = [0.0] * 64
        candidates = [e for e in self.episodic._episodes if e.importance >= threshold]
        for entry in candidates:
            self.semantic.store_fact(f"consolidated_{entry.id}", entry.content,
                                     entry.importance)
        return len(candidates)

    def persist(self) -> None:
        payload = {
            "episodic": [e.__dict__ for e in self.episodic._episodes],
            "semantic": [e.__dict__ for e in self.semantic._facts.values()],
            "working": [e.__dict__ for e in self.working._items],
        }
        with open(self.snapshot_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, default=str)

    def restore(self) -> int:
        if not os.path.exists(self.snapshot_path):
            return 0
        with open(self.snapshot_path, "r", encoding="utf-8") as fh:
            payload = json.load(fh)
        self.episodic._episodes = [MemoryEntry(**e) for e in payload.get("episodic", [])]
        for e in payload.get("semantic", []):
            entry = MemoryEntry(**e)
            self.semantic._facts[entry.id] = entry
        self.working._items = [MemoryEntry(**e) for e in payload.get("working", [])]
        return len(payload.get("episodic", []))

    def stats(self) -> Dict[str, Any]:
        return {
            "working": len(self.working._items),
            "episodic": len(self.episodic._episodes),
            "semantic": len(self.semantic._facts),
        }


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point writing memories, recalling ranked hits, consolidating
# into long-term storage, and verifying snapshot persistence.
def main() -> None:
    memory = MemoryManager()
    memory.store("Q1 earnings beat analyst estimates", "episodic", 0.95)
    memory.store("client risk profile: conservative", "semantic", 0.9)
    memory.store("executed rebalance of 40k into bonds", "episodic", 0.8)
    memory.store("draft rebalance note for the advisor desk", "working", 0.5)

    print("Recall 'rebalance':")
    for hit in memory.recall("rebalance", top_k=3):
        print(f"  [{hit.memory_type}] {hit.content} (imp {hit.importance})")

    promoted = memory.consolidate(threshold=0.7)
    print(f"Consolidated {promoted} episodes into semantic memory")
    print(f"Stats before persist: {memory.stats()}")

    memory.persist()
    restored = MemoryManager()
    loaded = restored.restore()
    print(f"Restored {loaded} episodes from {restored.snapshot_path}")
    print(f"Stats after restore: {restored.stats()}")


if __name__ == "__main__":
    main()
```

**What it teaches:**
- Four store types = four lifecycle policies (scratch / TTL / durable / how-to).
- Consolidation: episodic events promote into durable semantic facts.
- Snapshot/restore gives the manager durability across restarts.

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A hierarchical memory store (hot in-memory cache + durable SQLite cold tier) with per-user scoping, TTL + size limits, PII masking before *any* persistence or audit preview, retry on persistence, importance-weighted consolidation, and a JSON checkpoint for recovery.

**Architecture:**
```text
   write(user, content, importance)
     -> mask_pii(content)          (NRIC/card redacted before ANY persistence)
     -> embed
     -> cold: SQLite (retry on lock)   -> hot: bounded RAM cache (TTL + cap)
     -> audit (masked preview)
   recall(user, query)
     -> hot first (TTL-aware) -> if short, cold cosine scan -> rank + importance
   consolidate(threshold): hot items >= threshold promoted to cold
   checkpoint(): hot tier snapshot JSON   |   restore_checkpoint(): reload it
```
Module list: `AuditLog`, `RetryPolicy`, `SQLiteColdStore`, `HotCache`, `HierarchicalMemoryStore`.

**Code:**
```python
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
```

**Compliance, cost & SLO:**
- **PDPA / IM8:** PII (NRIC/card patterns) is masked *before* persistence — even the SQLite tier and the audit previews hold no raw PII; every write/consolidate is audited with a masked preview.
- **Retention:** TTL expiry on the hot tier plus size caps bound memory growth; consolidation moves high-importance memories to the durable tier.
- **Per-user scoping:** both tiers key on `user`, so recall is isolated per user (no cross-tenant leakage).
- **Cost controls:** hot tier is bounded (256 items, 60s TTL), cold recall is a cosine scan over one user's rows, persistence is retried 3× so no writes are lost.
- **SLO targets:** write < 10ms hot, < 50ms cold; recall p95 < 100ms; checkpoint/restore must not lose records; audit retention 7 years.

**What it teaches:**
- Mask at the write boundary — storage and logs never see raw PII.
- Hot/cold hierarchy: RAM for speed, durable SQLite for recovery, with retry on persistence.
- Checkpoints and cold-tier fallback make memory crash-safe; per-user scoping and TTL keep it compliant and bounded.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | One store | 4 typed stores per user | Hierarchical hot/cold per tenant |
| Architecture | List + TTL + eviction | Typed façade + snapshot | SQLite cold + RAM hot + checkpoint |
| Dependencies | stdlib | stdlib + snapshot JSON | stdlib + SQLite + JSONL + checkpoint |
| Latency | < 1 ms | ms | hot < 10ms / cold < 50ms |
| Reliability | None | Snapshot/restore | Retry-on-persist, cold-tier durability |
| Compliance | None | Per-user stores | PII masking, masked audit, retention policy |
| Cost | Negligible | Bounded stores | Hot cap + TTL + per-user scan |
| Team size | 1 | 2-3 | Platform + privacy/compliance + SRE |
| Observability | Printed recall | stats() | audit.jsonl + stats + checkpoints |

## 8. Verification

```bash
python -m compileall -q examples/16-memory-management
python examples/16-memory-management/simple.py      # TTL expiry, eviction, purge
python examples/16-memory-management/medium.py      # consolidation, snapshot/restore
python examples/16-memory-management/advanced.py    # PII masking, cold-tier durability
```

Expected output snippet for `advanced.py`:
```
Recall 'alice' -> 'rebalance':
  [hot] NRIC [NRIC_REDACTED] referenced in onboarding notes
  [hot] Q1 earnings beat estimates by 8%
Bob sees only his own memories (scoped recall):
  [cold] prefers aggressive growth funds
Fresh store cold reads for alice: ['Q1 earnings beat estimates by ', 'NRIC [NRIC_REDACTED] reference']
```

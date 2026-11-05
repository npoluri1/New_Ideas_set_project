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

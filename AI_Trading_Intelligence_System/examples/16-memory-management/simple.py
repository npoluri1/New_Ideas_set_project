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

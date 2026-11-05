"""
Memory Management System — Episodic, Semantic, Procedural, and Working memory
with importance-weighted consolidation and vector-based recall.
"""
# AUTO-DOCUMENTATION: logical comments: src/core/memory/store.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
# ── Guide mapping (Enterprise & Banking AI Implementation Guide) ─────────────
# #9 Memory Management → episodic/semantic/procedural/working memory + recall
# #12 Vector Databases → vector-based recall across memory stores
# #13 MCP              → exposed as governed tool `memory_recall` (src/mcp/tools/safety.py)
# ─────────────────────────────────────────────────────────────────────────────

import time
import uuid
import math
import asyncio
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from collections import defaultdict

from pydantic import BaseModel, Field

log = logging.getLogger("memory")


# Purpose: Define the class `MemoryEntry` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MemoryEntry(BaseModel):
    id: str = Field(default_factory=lambda: f"mem_{uuid.uuid4().hex[:10]}")
    content: str
    metadata: Dict[str, Any] = {}
    importance: float = 0.5
    embedding: List[float] = []
    access_count: int = 0
    last_accessed: str = ""
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())
    tags: List[str] = []


# Purpose: Define the class `WorkingMemory` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class WorkingMemory:
    """Short-term working memory — bounded context window for active tasks."""

    def __init__(self, max_entries: int = 20):
        self.max_entries = max_entries
        self._stack: List[MemoryEntry] = []
        self._task_context: Dict[str, List[str]] = defaultdict(list)

    def push(self, content: str, task_id: str = "default", metadata: Dict = None, importance: float = 0.5):
        entry = MemoryEntry(
            content=content, importance=importance,
            metadata=metadata or {}, tags=[task_id],
        )
        self._stack.append(entry)
        self._task_context[task_id].append(entry.id)
        if len(self._stack) > self.max_entries:
            self._stack = self._stack[-self.max_entries:]

    def get_context(self, task_id: str = None, limit: int = 10) -> List[MemoryEntry]:
        if task_id:
            ids = set(self._task_context.get(task_id, []))
            return [e for e in self._stack if e.id in ids][-limit:]
        return self._stack[-limit:]

    def clear(self, task_id: str = None):
        if task_id:
            ids = set(self._task_context.pop(task_id, []))
            self._stack = [e for e in self._stack if e.id not in ids]
        else:
            self._stack.clear()
            self._task_context.clear()

    def summarize(self) -> Dict[str, Any]:
        return {
            "total_entries": len(self._stack),
            "tasks": list(self._task_context.keys()),
            "entries": [{"id": e.id, "content": e.content[:80], "importance": e.importance} for e in self._stack[-5:]],
        }


# Purpose: Define the class `EpisodicMemory` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class EpisodicMemory:
    """Episodic memory — timestamped experiences and interactions."""

    def __init__(self, max_episodes: int = 10000):
        self.max_episodes = max_episodes
        self._episodes: List[MemoryEntry] = []
        self._episodes_by_tag: Dict[str, List[str]] = defaultdict(list)

    def store(self, content: str, importance: float = 0.5, metadata: Dict = None, tags: List[str] = None):
        entry = MemoryEntry(content=content, importance=importance, metadata=metadata or {}, tags=tags or [])
        self._episodes.append(entry)
        for tag in entry.tags:
            self._episodes_by_tag[tag].append(entry.id)
        if len(self._episodes) > self.max_episodes:
            self._prune()
        log.info(f"[EPISODIC] Stored: {entry.id} (importance={importance})")
        return entry

    def recall_by_importance(self, top_k: int = 10, min_importance: float = 0.0) -> List[MemoryEntry]:
        filtered = [e for e in self._episodes if e.importance >= min_importance]
        filtered.sort(key=lambda e: -e.importance)
        return filtered[:top_k]

    def recall_by_tag(self, tag: str, limit: int = 10) -> List[MemoryEntry]:
        ids = self._episodes_by_tag.get(tag, [])[-limit:]
        id_set = set(ids)
        return [e for e in self._episodes if e.id in id_set]

    def recall_recent(self, limit: int = 10) -> List[MemoryEntry]:
        return self._episodes[-limit:]

    def recall_by_similarity(self, query_embedding: List[float], top_k: int = 5) -> List[MemoryEntry]:
        if not query_embedding:
            return self.recall_recent(top_k)
        scored = []
        for e in self._episodes:
            if e.embedding:
                sim = self._cosine_similarity(query_embedding, e.embedding)
                scored.append((sim, e))
        scored.sort(key=lambda x: -x[0])
        return [e for _, e in scored[:top_k]]

    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        if len(a) != len(b):
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(x * x for x in b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    def _prune(self):
        self._episodes.sort(key=lambda e: e.importance)
        keep = self._episodes[-self.max_episodes:]
        self._episodes = keep
        self._episodes_by_tag.clear()
        for e in self._episodes:
            for tag in e.tags:
                self._episodes_by_tag[tag].append(e.id)

    def get_stats(self) -> Dict[str, Any]:
        return {
            "total_episodes": len(self._episodes),
            "max_episodes": self.max_episodes,
            "tags": list(self._episodes_by_tag.keys()),
            "avg_importance": round(
                sum(e.importance for e in self._episodes) / max(len(self._episodes), 1), 3
            ),
        }


# Purpose: Define the class `SemanticMemory` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class SemanticMemory:
    """Semantic memory — facts, knowledge, and learned patterns."""

    def __init__(self):
        self._facts: Dict[str, MemoryEntry] = {}
        self._fact_embeddings: Dict[str, List[float]] = {}

    def store_fact(self, key: str, content: str, embedding: List[float] = None, metadata: Dict = None):
        entry = MemoryEntry(content=content, metadata=metadata or {}, tags=["fact", key])
        self._facts[key] = entry
        if embedding:
            self._fact_embeddings[key] = embedding
        log.info(f"[SEMANTIC] Stored fact: {key}")
        return entry

    def get_fact(self, key: str) -> Optional[MemoryEntry]:
        entry = self._facts.get(key)
        if entry:
            entry.access_count += 1
            entry.last_accessed = datetime.now().isoformat()
        return entry

    def search_facts(self, query_embedding: List[float] = None, top_k: int = 10) -> List[MemoryEntry]:
        if query_embedding and self._fact_embeddings:
            scored = []
            for key, emb in self._fact_embeddings.items():
                sim = self._cosine_similarity(query_embedding, emb)
                scored.append((sim, self._facts[key]))
            scored.sort(key=lambda x: -x[0])
            return [e for _, e in scored[:top_k]]
        return list(self._facts.values())[:top_k]

    def update_fact(self, key: str, content: str):
        if key in self._facts:
            self._facts[key].content = content
            self._facts[key].last_accessed = datetime.now().isoformat()

    def _cosine_similarity(self, a, b):
        if len(a) != len(b):
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(x * x for x in b))
        return dot / (na * nb) if na and nb else 0.0

    def get_stats(self) -> Dict[str, Any]:
        return {"total_facts": len(self._facts), "embedded_facts": len(self._fact_embeddings)}


# Purpose: Define the class `ProceduralMemory` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ProceduralMemory:
    """Procedural memory — learned procedures, skills, and action sequences."""

    def __init__(self):
        self._procedures: Dict[str, Dict] = {}
        self._usage_stats: Dict[str, int] = defaultdict(int)

    def store_procedure(self, name: str, steps: List[str], metadata: Dict = None):
        self._procedures[name] = {
            "name": name,
            "steps": steps,
            "metadata": metadata or {},
            "created_at": datetime.now().isoformat(),
            "success_count": 0,
            "failure_count": 0,
        }
        log.info(f"[PROCEDURAL] Stored procedure: {name} ({len(steps)} steps)")

    def execute_procedure(self, name: str) -> Optional[List[str]]:
        proc = self._procedures.get(name)
        if not proc:
            return None
        self._usage_stats[name] += 1
        return proc["steps"]

    def record_outcome(self, name: str, success: bool):
        if name in self._procedures:
            if success:
                self._procedures[name]["success_count"] += 1
            else:
                self._procedures[name]["failure_count"] += 1

    def get_procedure(self, name: str) -> Optional[Dict]:
        return self._procedures.get(name)

    def get_stats(self) -> Dict[str, Any]:
        return {
            "total_procedures": len(self._procedures),
            "usage_counts": dict(self._usage_stats),
        }


# Purpose: Define the class `MemoryManager` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MemoryManager:
    """Unified memory manager coordinating all memory types with importance-weighted consolidation."""

    def __init__(self, embedder=None):
        self.working = WorkingMemory()
        self.episodic = EpisodicMemory()
        self.semantic = SemanticMemory()
        self.procedural = ProceduralMemory()
        self._embedder = embedder

    def _embed(self, text: str) -> List[float]:
        if self._embedder:
            return self._embedder(text)
        import hashlib, random
        seed = int(hashlib.md5(text.encode()).hexdigest()[:8], 16)
        rng = random.Random(seed)
        vec = [rng.gauss(0, 1) for _ in range(384)]
        norm = math.sqrt(sum(x * x for x in vec))
        return [x / norm for x in vec]

    def store(self, content: str, memory_type: str = "episodic", importance: float = 0.5, metadata: Dict = None, tags: List[str] = None):
        embedding = self._embed(content)
        if memory_type == "episodic":
            return self.episodic.store(content, importance, metadata, tags)
        elif memory_type == "semantic":
            key = tags[0] if tags else f"fact_{uuid.uuid4().hex[:6]}"
            return self.semantic.store_fact(key, content, embedding, metadata)
        elif memory_type == "working":
            return self.working.push(content, metadata=metadata or {}, importance=importance)
        elif memory_type == "procedural":
            steps = metadata.get("steps", [content]) if metadata else [content]
            name = tags[0] if tags else f"proc_{uuid.uuid4().hex[:6]}"
            self.procedural.store_procedure(name, steps, metadata)
            return name
        return None

    def recall(self, query: str, memory_type: str = None, top_k: int = 10) -> List[MemoryEntry]:
        embedding = self._embed(query)
        results = []
        if not memory_type or memory_type == "episodic":
            results.extend(self.episodic.recall_by_similarity(embedding, top_k))
        if not memory_type or memory_type == "semantic":
            results.extend(self.semantic.search_facts(embedding, top_k))
        if not memory_type or memory_type == "working":
            results.extend(self.working.get_context(limit=top_k))
        results.sort(key=lambda e: -e.importance)
        return results[:top_k]

    def consolidate(self, threshold: float = 0.7):
        """Promote important episodic memories into semantic long-term storage.

        This is the **only** mechanism that turns short-term 'episodes' into
        permanent facts the agent can recall via the semantic channel weeks
        later. Threshold defaults to 0.7 — only the most salient items move.
        """
        # Pull at most 50 high-importance entries — bounded for performance.
        important = self.episodic.recall_by_importance(top_k=50, min_importance=threshold)
        # Mirror each one into semantic; the key prefix makes the origin traceable.
        for entry in important:
            self.semantic.store_fact(
                # "consolidated_{id}" → easy to spot promoted memories
                f"consolidated_{entry.id}", entry.content, entry.embedding, entry.metadata
            )
        # Audit log shows how much got promoted (caller can wire this to metrics).
        log.info(f"[MEMORY] Consolidated {len(important)} episodic → semantic")

    def stats(self) -> Dict[str, Any]:
        return {
            "working": self.working.summarize(),
            "episodic": self.episodic.get_stats(),
            "semantic": self.semantic.get_stats(),
            "procedural": self.procedural.get_stats(),
        }

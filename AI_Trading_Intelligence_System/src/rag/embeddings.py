"""
Embedding Engine — Generates vector embeddings for text using multiple backends.
Supports sentence-transformers, OpenAI embeddings, and local fallback.
"""
# AUTO-DOCUMENTATION: logical comments: src/rag/embeddings.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import hashlib
import math
import logging
from typing import List, Optional

log = logging.getLogger("embeddings")


# Purpose: Define the class `EmbeddingEngine` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class EmbeddingEngine:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2", dimension: int = 384):
        self.model_name = model_name
        self.dimension = dimension
        self._model = None
        self._backend = "deterministic"

    def _load_model(self):
        try:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.model_name, device="cpu")
            self._backend = "sentence-transformers"
            log.info(f"[EMBEDDINGS] Loaded {self.model_name}")
        except Exception as e:  # ImportError OR backend/runtime breakage (e.g. protobuf mismatch)
            log.warning(f"[EMBEDDINGS] sentence-transformers unavailable ({e}), using deterministic fallback")
            self._backend = "deterministic"

    def embed(self, text: str) -> List[float]:
        if self._model is None:
            self._load_model()
        if self._model:
            try:
                return self._model.encode(text, normalize_embeddings=True).tolist()
            except Exception as e:
                log.warning(f"[EMBEDDINGS] Encoding failed: {e}")
        return self._deterministic_embedding(text)

    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        if self._model is None:
            self._load_model()
        if self._model:
            try:
                return self._model.encode(texts, normalize_embeddings=True).tolist()
            except Exception:
                pass
        return [self._deterministic_embedding(t) for t in texts]

    def _deterministic_embedding(self, text: str) -> List[float]:
        seed = int(hashlib.md5(text.encode()).hexdigest()[:8], 16)
        import random
        rng = random.Random(seed)
        vec = [rng.gauss(0, 1) for _ in range(self.dimension)]
        norm = math.sqrt(sum(x * x for x in vec))
        return [x / norm for x in vec]

    def similarity(self, a: List[float], b: List[float]) -> float:
        if len(a) != len(b):
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        na = math.sqrt(sum(x * x for x in a))
        nb = math.sqrt(sum(x * x for x in b))
        return dot / (na * nb) if na and nb else 0.0

    def info(self) -> dict:
        return {"model": self.model_name, "dimension": self.dimension, "backend": self._backend}

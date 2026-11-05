"""
Reranker — Re-ranks retrieved documents using cross-encoder scoring or weighted combination.
"""
# AUTO-DOCUMENTATION: logical comments: src/rag/reranker.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import logging
from typing import Dict, List

log = logging.getLogger("reranker")


# Purpose: Define the class `Reranker` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class Reranker:
    def __init__(self, strategy: str = "cross_encoder"):
        self.strategy = strategy
        self._cross_encoder = None

    def _load_cross_encoder(self):
        try:
            from sentence_transformers import CrossEncoder
            self._cross_encoder = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
        except Exception as e:  # ImportError OR backend/runtime breakage (e.g. protobuf mismatch)
            log.warning(f"[RERANKER] CrossEncoder unavailable ({e}), using score-based reranking")

    def rerank(self, query: str, documents: List[Dict], top_k: int = 5) -> List[Dict]:
        if self.strategy == "cross_encoder" and self._cross_encoder is None:
            self._load_cross_encoder()
        if self._cross_encoder:
            return self._cross_encoder_rerank(query, documents, top_k)
        return self._score_rerank(documents, top_k)

    def _cross_encoder_rerank(self, query: str, documents: List[Dict], top_k: int) -> List[Dict]:
        try:
            pairs = [(query, d["content"]) for d in documents]
            scores = self._cross_encoder.predict(pairs)
            for i, score in enumerate(scores):
                documents[i]["rerank_score"] = float(score)
            documents.sort(key=lambda d: -d.get("rerank_score", 0))
        except Exception as e:
            log.warning(f"[RERANKER] Cross-encoder failed: {e}")
        return documents[:top_k]

    def _score_rerank(self, documents: List[Dict], top_k: int) -> List[Dict]:
        for d in documents:
            base_score = d.get("score", 0.0)
            content_bonus = min(len(d.get("content", "")) / 1000, 0.1)
            d["rerank_score"] = base_score + content_bonus
        documents.sort(key=lambda d: -d.get("rerank_score", 0))
        return documents[:top_k]

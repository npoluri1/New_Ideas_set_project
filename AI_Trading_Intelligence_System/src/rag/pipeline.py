"""
RAG Pipeline — Complete RAG workflow: Chunk → Embed → Retrieve → Rerank → Generate.
"""
# AUTO-DOCUMENTATION: logical comments: src/rag/pipeline.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
# ── Guide mapping (Enterprise & Banking AI Implementation Guide) ─────────────
# #11 RAG Pipeline    → chunk → embed → retrieve → rerank → generate
# #12 Vector Database → cosine-ANN retriever + reranker stages
# #15 Prompt Engineering → RAG query prompt templates (prompts/rag-instruction-*.md)
# ─────────────────────────────────────────────────────────────────────────────

import logging
from typing import Any, Dict, List, Optional, Callable

from .chunker import DocumentChunker
from .embeddings import EmbeddingEngine
from .retriever import Retriever
from .reranker import Reranker
from .generator import RAGGenerator

log = logging.getLogger("rag_pipeline")


# Purpose: Define the class `RAGPipeline` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RAGPipeline:
    def __init__(self, llm_caller: Callable = None, embedding_model: str = "all-MiniLM-L6-v2"):
        self.embedder = EmbeddingEngine(model_name=embedding_model)
        self.chunker = DocumentChunker()
        self.retriever = Retriever(self.embedder)
        self.reranker = Reranker()
        self.generator = RAGGenerator(llm_caller)
        log.info("[RAG] Pipeline initialized")

    def ingest(self, content: str, doc_id: str = "", metadata: Dict = None):
        chunks = self.chunker.chunk_document(content, doc_id, metadata)
        self.retriever.add_documents(chunks)
        log.info(f"[RAG] Ingested {len(chunks)} chunks from doc '{doc_id}'")
        return len(chunks)

    def ingest_batch(self, documents: List[Dict]) -> int:
        total = 0
        for doc in documents:
            total += self.ingest(
                doc.get("content", ""), doc.get("doc_id", ""), doc.get("metadata"),
            )
        return total

    async def query(self, question: str, top_k: int = 5, rerank: bool = True,
                    generation_strategy: str = "direct", **kwargs) -> Dict[str, Any]:
        retrieved = self.retriever.search(question, top_k=top_k * 2 if rerank else top_k)
        if rerank and len(retrieved) > top_k:
            retrieved = self.reranker.rerank(question, retrieved, top_k)

        result = await self.generator.generate(question, retrieved, strategy=generation_strategy)
        result["retrieved_documents"] = [
            {"id": d["id"], "score": d["score"], "content_preview": d["content"][:200]}
            for d in retrieved
        ]
        result["pipeline"] = "chunk→embed→retrieve→rerank→generate"
        return result

    def stats(self) -> Dict:
        return {
            "documents_indexed": self.retriever.count(),
            "embedder": self.embedder.info(),
            "chunker": {"chunk_size": self.chunker.chunk_size, "overlap": self.chunker.chunk_overlap},
        }

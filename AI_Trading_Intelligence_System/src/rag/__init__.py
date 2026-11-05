"""RAG Pipeline — Retrieval-Augmented Generation."""
# AUTO-DOCUMENTATION: logical comments: src/rag/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from .embeddings import EmbeddingEngine
from .chunker import DocumentChunker
from .retriever import Retriever
from .reranker import Reranker
from .generator import RAGGenerator
from .pipeline import RAGPipeline

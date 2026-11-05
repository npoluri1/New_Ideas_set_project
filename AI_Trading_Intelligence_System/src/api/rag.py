"""RAG API Routes — Endpoints for document ingestion and retrieval-augmented generation."""
# AUTO-DOCUMENTATION: logical comments: src/api/rag.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from typing import Any, Dict, List, Optional
from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/rag", tags=["rag"])

_rag_pipeline = None


# Purpose: Define the function `init_rag_routes` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def init_rag_routes(rag_pipeline):
    global _rag_pipeline
    _rag_pipeline = rag_pipeline


# Purpose: Define the class `IngestRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class IngestRequest(BaseModel):
    content: str
    doc_id: str = ""
    metadata: Dict[str, Any] = {}


# Purpose: Define the class `BatchIngestRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class BatchIngestRequest(BaseModel):
    documents: List[IngestRequest]


# Purpose: Define the class `RAGQueryRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RAGQueryRequest(BaseModel):
    query: str
    top_k: int = 5
    rerank: bool = True
    generation_strategy: str = "direct"


# Purpose: Define the async function `ingest_document` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/ingest")
async def ingest_document(req: IngestRequest):
    if not _rag_pipeline:
        return {"status": "error", "message": "RAG pipeline not initialized"}
    count = _rag_pipeline.ingest(req.content, req.doc_id, req.metadata)
    return {"status": "success", "chunks_created": count, "doc_id": req.doc_id, "timestamp": datetime.now().isoformat()}


# Purpose: Define the async function `batch_ingest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/ingest/batch")
async def batch_ingest(req: BatchIngestRequest):
    if not _rag_pipeline:
        return {"status": "error", "message": "RAG pipeline not initialized"}
    total = _rag_pipeline.ingest_batch([d.model_dump() for d in req.documents])
    return {"status": "success", "total_chunks": total, "documents": len(req.documents), "timestamp": datetime.now().isoformat()}


# Purpose: Define the async function `rag_query` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/query")
async def rag_query(req: RAGQueryRequest):
    if not _rag_pipeline:
        return {"status": "error", "message": "RAG pipeline not initialized"}
    result = await _rag_pipeline.query(req.query, req.top_k, req.rerank, req.generation_strategy)
    return {"status": "success", **result, "timestamp": datetime.now().isoformat()}


# Purpose: Define the async function `rag_stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/stats")
async def rag_stats():
    if not _rag_pipeline:
        return {"stats": {}}
    return _rag_pipeline.stats()

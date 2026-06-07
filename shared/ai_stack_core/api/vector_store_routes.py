from __future__ import annotations

import logging
import time
from typing import Optional

from fastapi import APIRouter, HTTPException, Path, Query

from .models import (
    CollectionsResponse,
    CreateCollectionRequest,
    SearchVectorsRequest,
    UpsertVectorsRequest,
    VectorStoreResponse,
    VectorStoresResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/vector-stores", tags=["vector-stores"])

_STORE_MAP: dict = {}


def _get_store(store_name: str):
    if store_name in _STORE_MAP:
        return _STORE_MAP[store_name]

    from ..vector_stores import (
        ChromaStore, PGVectorStore, QdrantStore,
        MilvusStore, WeaviateStore, PineconeStore,
        VectorStoreConfig,
    )

    mapping = {
        "chroma": ChromaStore,
        "pgvector": PGVectorStore,
        "qdrant": QdrantStore,
        "milvus": MilvusStore,
        "weaviate": WeaviateStore,
        "pinecone": PineconeStore,
    }
    cls = mapping.get(store_name)
    if cls is None:
        raise HTTPException(status_code=400, detail=f"Unknown vector store: {store_name}")
    try:
        config = VectorStoreConfig(embedding_dim=768)
        instance = cls(config=config)
        _STORE_MAP[store_name] = instance
        return instance
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Failed to initialize {store_name}: {e}")


@router.get("", response_model=VectorStoresResponse)
async def list_stores():
    avail = {}
    for name in ("chroma", "pgvector", "qdrant", "milvus", "weaviate", "pinecone"):
        try:
            _get_store(name)
            avail[name] = True
        except Exception:
            avail[name] = False
    return VectorStoresResponse(stores=avail)


@router.post("/{store}/collections", response_model=VectorStoreResponse)
async def create_collection(store: str = Path(...), req: CreateCollectionRequest = None):
    start = time.perf_counter()
    try:
        instance = _get_store(store)
        if req is None:
            req = CreateCollectionRequest(name="default")
        await instance.create_collection(req.name, dimension=req.dimension, metadata=req.metadata)
        elapsed = (time.perf_counter() - start) * 1000
        return VectorStoreResponse(
            store=store, action="create_collection", success=True,
            result={"collection": req.name}, duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return VectorStoreResponse(
            store=store, action="create_collection", success=False,
            duration_ms=round(elapsed, 2), error=str(e),
        )


@router.get("/{store}/collections", response_model=CollectionsResponse)
async def list_collections(store: str = Path(...)):
    start = time.perf_counter()
    try:
        instance = _get_store(store)
        collections = await instance.list_collections()
        return CollectionsResponse(store=store, collections=collections)
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to list collections from %s: %s", store, e)
        return CollectionsResponse(store=store, collections=[])


@router.post("/{store}/upsert", response_model=VectorStoreResponse)
async def upsert_vectors(store: str = Path(...), req: UpsertVectorsRequest = None):
    start = time.perf_counter()
    try:
        instance = _get_store(store)
        if req is None:
            req = UpsertVectorsRequest(collection="default", vectors=[[0.0]])
        ids = await instance.add(req.collection, req.vectors, req.ids, req.payloads)
        elapsed = (time.perf_counter() - start) * 1000
        return VectorStoreResponse(
            store=store, action="upsert", success=True,
            result={"inserted_count": len(ids), "ids": ids},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return VectorStoreResponse(
            store=store, action="upsert", success=False,
            duration_ms=round(elapsed, 2), error=str(e),
        )


@router.post("/{store}/search", response_model=VectorStoreResponse)
async def search_vectors(store: str = Path(...), req: SearchVectorsRequest = None):
    start = time.perf_counter()
    try:
        instance = _get_store(store)
        if req is None:
            req = SearchVectorsRequest(collection="default", query_vector=[0.0])
        results = await instance.search(req.collection, req.query_vector, req.top_k, req.filter)
        elapsed = (time.perf_counter() - start) * 1000
        return VectorStoreResponse(
            store=store, action="search", success=True,
            result=[{"id": r.id, "score": r.score, "payload": r.payload} for r in results],
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return VectorStoreResponse(
            store=store, action="search", success=False,
            duration_ms=round(elapsed, 2), error=str(e),
        )


@router.delete("/{store}/collections/{collection}", response_model=VectorStoreResponse)
async def delete_collection(store: str = Path(...), collection: str = Path(...)):
    start = time.perf_counter()
    try:
        instance = _get_store(store)
        await instance.delete_collection(collection)
        elapsed = (time.perf_counter() - start) * 1000
        return VectorStoreResponse(
            store=store, action="delete_collection", success=True,
            result={"collection": collection}, duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return VectorStoreResponse(
            store=store, action="delete_collection", success=False,
            duration_ms=round(elapsed, 2), error=str(e),
        )

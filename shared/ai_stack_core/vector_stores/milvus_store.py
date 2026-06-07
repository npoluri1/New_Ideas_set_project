import asyncio
import logging
import uuid
from typing import Any, Optional

from .base import VectorStore, VectorStoreConfig, VectorStoreError, SearchResult

logger = logging.getLogger(__name__)

try:
    from pymilvus import (
        connections,
        Collection,
        CollectionSchema,
        FieldSchema,
        DataType,
        Index,
        utility,
        MilvusException,
    )

    HAS_MILVUS = True
except ImportError:
    HAS_MILVUS = False

try:
    from pymilvus import (
        AnnSearchRequest,
        RRFRanker,
        WeightedRanker,
    )

    HAS_HYBRID = True
except ImportError:
    HAS_HYBRID = False

_DATA_TYPE_MAP = {
    "int64": DataType.INT64,
    "int32": DataType.INT32,
    "float": DataType.FLOAT,
    "double": DataType.DOUBLE,
    "varchar": DataType.VARCHAR,
    "bool": DataType.BOOL,
    "json": DataType.JSON,
}

_INDEX_TYPE_MAP: dict[str, dict[str, Any]] = {
    "ivf_flat": {"index_type": "IVF_FLAT", "metric_type": "COSINE", "params": {"nlist": 128}},
    "ivf_sq8": {"index_type": "IVF_SQ8", "metric_type": "COSINE", "params": {"nlist": 128}},
    "ivf_pq": {"index_type": "IVF_PQ", "metric_type": "COSINE", "params": {"nlist": 128, "m": 8, "nbits": 8}},
    "hnsw": {"index_type": "HNSW", "metric_type": "COSINE", "params": {"M": 16, "efConstruction": 200}},
    "flat": {"index_type": "FLAT", "metric_type": "COSINE", "params": {}},
    "diskann": {"index_type": "DISKANN", "metric_type": "COSINE", "params": {}},
}


class MilvusStore(VectorStore):

    def __init__(
        self,
        config: VectorStoreConfig,
        host: str = "localhost",
        port: str = "19530",
        user: str = "",
        password: str = "",
        alias: str = "default",
        uri: Optional[str] = None,
        token: Optional[str] = None,
        pool_size: int = 10,
    ):
        super().__init__(config)
        self._host = host
        self._port = port
        self._user = user
        self._password = password
        self._alias = alias
        self._uri = uri
        self._token = token
        self._pool_size = pool_size
        self._connected = False
        self._collection_cache: dict[str, Any] = {}
        self._lock = asyncio.Lock()

        if not HAS_MILVUS:
            raise VectorStoreError(
                "pymilvus not installed. pip install pymilvus"
            )

    async def _ensure_connected(self) -> None:
        if self._connected:
            return
        async with self._lock:
            if self._connected:
                return
            try:
                if self._uri:
                    connections.connect(
                        alias=self._alias,
                        uri=self._uri,
                        token=self._token,
                        user=self._user,
                        password=self._password,
                        pool_size=self._pool_size,
                    )
                else:
                    connections.connect(
                        alias=self._alias,
                        host=self._host,
                        port=self._port,
                        user=self._user,
                        password=self._password,
                        pool_size=self._pool_size,
                    )
                self._connected = True
                self._log.info(
                    "Connected to Milvus at %s:%s", self._host, self._port
                )
            except Exception as e:
                raise VectorStoreError(
                    f"Failed to connect to Milvus: {e}"
                )

    def _get_collection_schema(
        self,
        dimension: int,
        schema_fields: Optional[list[dict[str, Any]]] = None,
        auto_id: bool = False,
    ) -> CollectionSchema:
        fields: list[FieldSchema] = [
            FieldSchema(
                name="id",
                dtype=DataType.INT64 if auto_id else DataType.VARCHAR,
                is_primary=True,
                max_length=64 if not auto_id else None,
                auto_id=auto_id,
            ),
            FieldSchema(
                name="vector",
                dtype=DataType.FLOAT_VECTOR,
                dim=dimension,
            ),
        ]

        if schema_fields:
            for sf in schema_fields:
                dtype_name = sf.get("type", "varchar")
                dtype = _DATA_TYPE_MAP.get(dtype_name, DataType.VARCHAR)
                field_kwargs: dict[str, Any] = {
                    "name": sf["name"],
                    "dtype": dtype,
                }
                if dtype == DataType.VARCHAR:
                    field_kwargs["max_length"] = sf.get("max_length", 65535)
                if sf.get("is_vector"):
                    field_kwargs["dtype"] = DataType.FLOAT_VECTOR
                    field_kwargs["dim"] = sf.get("dim", dimension)
                fields.append(FieldSchema(**field_kwargs))

        fields.append(
            FieldSchema(
                name="metadata",
                dtype=DataType.JSON,
            )
        )

        return CollectionSchema(
            fields=fields,
            description="Auto-generated schema by AIStackCore",
        )

    async def create_collection(
        self,
        name: str,
        dimension: Optional[int] = None,
        schema_fields: Optional[list[dict[str, Any]]] = None,
        index_type: str = "hnsw",
        index_params: Optional[dict[str, Any]] = None,
        num_partitions: int = 1,
        partition_names: Optional[list[str]] = None,
        auto_id: bool = False,
        consistency_level: str = "Bounded",
        **kwargs: Any,
    ) -> None:
        await self._ensure_connected()
        dim = dimension or self.config.embedding_dim

        if utility.has_collection(name, using=self._alias):
            self._log.info("Collection '%s' already exists", name)
            return

        schema = self._get_collection_schema(dim, schema_fields, auto_id)
        collection = Collection(
            name=name,
            schema=schema,
            using=self._alias,
            consistency_level=consistency_level,
            num_shards=kwargs.get("num_shards", 2),
        )

        if partition_names:
            for pn in partition_names:
                collection.create_partition(pn)

        idx_cfg = _INDEX_TYPE_MAP.get(
            index_type,
            _INDEX_TYPE_MAP["hnsw"],
        )
        if index_params:
            idx_cfg.update(index_params)

        collection.create_index(
            field_name="vector",
            index_params=idx_cfg,
        )

        collection.load()
        self._collection_cache[name] = collection
        self._log.info(
            "Created collection '%s' (dim=%d, index=%s, partitions=%d)",
            name,
            dim,
            index_type,
            num_partitions,
        )

    async def _get_collection(self, name: str) -> Any:
        if name in self._collection_cache:
            col = self._collection_cache[name]
            if not col.is_empty:
                return col

        await self._ensure_connected()
        if not utility.has_collection(name, using=self._alias):
            raise VectorStoreError(f"Collection '{name}' not found")

        col = Collection(name, using=self._alias)
        col.load()
        self._collection_cache[name] = col
        return col

    async def add(
        self,
        collection: str,
        vectors: list[list[float]],
        ids: Optional[list[str]] = None,
        payloads: Optional[list[dict[str, Any]]] = None,
        partition_name: Optional[str] = None,
    ) -> list[str]:
        resolved_ids = [
            ids[i] if ids and i < len(ids) else str(uuid.uuid4())
            for i in range(len(vectors))
        ]
        col = await self._get_collection(collection)

        entities: list[list[Any]] = [
            resolved_ids,
            [v.tolist() if hasattr(v, "tolist") else list(v) for v in vectors],
            [p or {} for p in payloads] if payloads else [{} for _ in vectors],
        ]

        for attempt in range(self.config.max_retries):
            try:
                insert_kwargs: dict[str, Any] = {}
                if partition_name:
                    insert_kwargs["partition_name"] = partition_name
                mr = col.insert(entities, **insert_kwargs)
                col.flush()
                self._log.debug("Added %d vectors to '%s'", len(vectors), collection)
                return resolved_ids
            except MilvusException as e:
                if attempt == self.config.max_retries - 1:
                    raise VectorStoreError(
                        f"Milvus add failed after {self.config.max_retries} "
                        f"attempts: {e}"
                    )
                await asyncio.sleep(self.config.retry_delay * (attempt + 1))
        return resolved_ids

    async def search(
        self,
        collection: str,
        query_vector: list[float],
        top_k: int = 10,
        filter: Optional[dict[str, Any]] = None,
        partition_names: Optional[list[str]] = None,
        search_params: Optional[dict[str, Any]] = None,
    ) -> list[SearchResult]:
        col = await self._get_collection(collection)
        expr = self._build_expr(filter) if filter else None

        params = search_params or {"metric_type": "COSINE", "params": {"ef": 64}}

        search_kwargs: dict[str, Any] = {
            "data": [query_vector],
            "anns_field": "vector",
            "param": params,
            "limit": top_k,
            "output_fields": ["*"],
        }
        if expr:
            search_kwargs["expr"] = expr
        if partition_names:
            search_kwargs["partition_names"] = partition_names

        for attempt in range(self.config.max_retries):
            try:
                results = col.search(**search_kwargs)
                break
            except MilvusException as e:
                if attempt == self.config.max_retries - 1:
                    raise VectorStoreError(
                        f"Milvus search failed: {e}"
                    )
                await asyncio.sleep(self.config.retry_delay * (attempt + 1))
        else:
            return []

        results_list: list[SearchResult] = []
        if results:
            for hit in results[0]:
                payload: dict[str, Any] = {}
                if hasattr(hit, "entity") and hit.entity:
                    for field in hit.entity.fields:
                        val = hit.entity.get(field)
                        if field not in ("id", "vector"):
                            payload[field] = val
                results_list.append(
                    SearchResult(
                        id=str(hit.id),
                        score=hit.score,
                        payload=payload,
                    )
                )
        return results_list

    def _build_expr(self, filter: dict[str, Any]) -> str:
        clauses: list[str] = []
        for key, value in filter.items():
            if key == "$and":
                sub = [self._build_expr(item) if isinstance(item, dict) else "" for item in value]
                clauses.append(f"({' and '.join(sub)})")
            elif key == "$or":
                sub = [self._build_expr(item) if isinstance(item, dict) else "" for item in value]
                clauses.append(f"({' or '.join(sub)})")
            elif isinstance(value, dict):
                for op, val in value.items():
                    if op == "$gt":
                        clauses.append(f"{key} > {self._escape(val)}")
                    elif op == "$gte":
                        clauses.append(f"{key} >= {self._escape(val)}")
                    elif op == "$lt":
                        clauses.append(f"{key} < {self._escape(val)}")
                    elif op == "$lte":
                        clauses.append(f"{key} <= {self._escape(val)}")
                    elif op == "$ne":
                        clauses.append(f"{key} != {self._escape(val)}")
                    elif op == "$in":
                        vals = ", ".join(self._escape(v) for v in val)
                        clauses.append(f"{key} in [{vals}]")
                    elif op == "$nin":
                        vals = ", ".join(self._escape(v) for v in val)
                        clauses.append(f"{key} not in [{vals}]")
                    elif op == "$like":
                        clauses.append(f"{key} like {self._escape(val)}")
            else:
                clauses.append(f"{key} == {self._escape(value)}")
        return " and ".join(clauses)

    def _escape(self, value: Any) -> str:
        if isinstance(value, str):
            return f'"{value}"'
        if isinstance(value, bool):
            return "true" if value else "false"
        return str(value)

    async def hybrid_search(
        self,
        collection: str,
        query_vector: list[float],
        anns_field: str = "vector",
        top_k: int = 10,
        filter: Optional[dict[str, Any]] = None,
        sparse_field: Optional[str] = None,
        sparse_vector: Optional[list[float]] = None,
        reranker: str = "rrf",
        weights: Optional[list[float]] = None,
    ) -> list[SearchResult]:
        if not HAS_HYBRID:
            raise VectorStoreError(
                "Hybrid search requires pymilvus>=2.4.0"
            )

        col = await self._get_collection(collection)
        expr = self._build_expr(filter) if filter else None

        search_requests: list[AnnSearchRequest] = []

        dense_req = AnnSearchRequest(
            data=[query_vector],
            anns_field=anns_field,
            param={"metric_type": "COSINE", "params": {"ef": 64}},
            limit=top_k,
            expr=expr,
        )
        search_requests.append(dense_req)

        if sparse_field and sparse_vector:
            sparse_req = AnnSearchRequest(
                data=[sparse_vector],
                anns_field=sparse_field,
                param={"metric_type": "IP", "params": {}},
                limit=top_k,
                expr=expr,
            )
            search_requests.append(sparse_req)

        ranker: Any
        if reranker == "rrf":
            ranker = RRFRanker()
        elif reranker == "weighted" and weights:
            ranker = WeightedRanker(*weights)
        else:
            ranker = RRFRanker()

        results = col.hybrid_search(
            search_requests,
            rerank=ranker,
            limit=top_k,
            output_fields=["*"],
        )

        results_list: list[SearchResult] = []
        if results:
            for hit in results[0]:
                payload = {}
                if hasattr(hit, "entity") and hit.entity:
                    for field in hit.entity.fields:
                        val = hit.entity.get(field)
                        if field not in ("id", "vector"):
                            payload[field] = val
                results_list.append(
                    SearchResult(
                        id=str(hit.id),
                        score=hit.score,
                        payload=payload,
                    )
                )
        return results_list

    async def delete(
        self,
        collection: str,
        ids: Optional[list[str]] = None,
        filter: Optional[dict[str, Any]] = None,
        partition_name: Optional[str] = None,
    ) -> None:
        col = await self._get_collection(collection)

        if ids:
            expr = f"id in [{', '.join(self._escape(i) for i in ids)}]"
        elif filter:
            expr = self._build_expr(filter)
        else:
            raise VectorStoreError("Must specify ids or filter for delete")

        kwargs: dict[str, Any] = {"expr": expr}
        if partition_name:
            kwargs["partition_name"] = partition_name

        col.delete(**kwargs)
        col.flush()

    async def list_collections(self) -> list[str]:
        await self._ensure_connected()
        return utility.list_collections(using=self._alias)

    async def count(self, collection: str) -> int:
        col = await self._get_collection(collection)
        return col.num_entities

    async def delete_collection(self, name: str) -> None:
        await self._ensure_connected()
        collection = await self._get_collection(name)
        collection.drop()
        self._collection_cache.pop(name, None)
        self._log.info("Deleted collection '%s'", name)

    async def list_partitions(self, collection: str) -> list[str]:
        col = await self._get_collection(collection)
        return col.partitions

    async def drop_partition(self, collection: str, partition_name: str) -> None:
        col = await self._get_collection(collection)
        col.drop_partition(partition_name)

    async def close(self) -> None:
        try:
            connections.disconnect(self._alias)
        except Exception:
            pass
        self._connected = False
        self._collection_cache.clear()
        self._log.debug("Milvus store closed")

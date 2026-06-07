import asyncio
import logging
import uuid
from typing import Any, Optional

from .base import VectorStore, VectorStoreConfig, VectorStoreError, SearchResult

logger = logging.getLogger(__name__)

try:
    import weaviate
    from weaviate.classes.config import Property, DataType, Configure, VectorDistances
    from weaviate.classes.query import MetadataQuery
    from weaviate.exceptions import WeaviateBaseError

    HAS_WEAVIATE = True
except ImportError:
    HAS_WEAVIATE = False

try:
    import weaviate.classes as wvc

    HAS_WEAVIATE_V4 = True
except ImportError:
    HAS_WEAVIATE_V4 = False

try:
    import weaviate as weaviate_async
    from weaviate.client import WeaviateAsyncClient

    HAS_ASYNC_WEAVIATE = True
except ImportError:
    HAS_ASYNC_WEAVIATE = False

_WEAVIATE_TYPE_MAP: dict[str, DataType] = {
    "text": DataType.TEXT,
    "string": DataType.TEXT,
    "int": DataType.INT,
    "number": DataType.NUMBER,
    "bool": DataType.BOOL,
    "date": DataType.DATE,
    "uuid": DataType.UUID,
    "text[]": DataType.TEXT_ARRAY,
    "int[]": DataType.INT_ARRAY,
    "number[]": DataType.NUMBER_ARRAY,
    "bool[]": DataType.BOOL_ARRAY,
}


class WeaviateStore(VectorStore):

    def __init__(
        self,
        config: VectorStoreConfig,
        url: str = "http://localhost:8080",
        api_key: Optional[str] = None,
        auth_client_secret: Optional[Any] = None,
        timeout_config: tuple[int, int] = (30, 90),
        additional_headers: Optional[dict[str, str]] = None,
        skip_init_checks: bool = False,
    ):
        super().__init__(config)
        self._url = url
        self._api_key = api_key
        self._auth_client_secret = auth_client_secret
        self._timeout_config = timeout_config
        self._additional_headers = additional_headers or {}
        self._skip_init_checks = skip_init_checks
        self._client: Optional[Any] = None
        self._async_client: Optional[Any] = None
        self._lock = asyncio.Lock()

        if not HAS_WEAVIATE:
            raise VectorStoreError(
                "weaviate-client not installed. pip install weaviate-client"
            )

    def _get_connection_params(self) -> dict[str, Any]:
        params: dict[str, Any] = {
            "timeout_config": self._timeout_config,
            "skip_init_checks": self._skip_init_checks,
            "additional_headers": self._additional_headers,
        }

        if self._auth_client_secret:
            params["auth_client_secret"] = self._auth_client_secret
        elif self._api_key:
            try:
                from weaviate.auth import AuthApiKey

                params["auth_client_secret"] = AuthApiKey(self._api_key)
            except ImportError:
                params["auth_client_secret"] = None

        return params

    def _client_sync(self) -> Any:
        if self._client is None:
            try:
                conn_params = self._get_connection_params()
                self._client = weaviate.connect_to_local(**conn_params)  # type: ignore
            except TypeError:
                conn_params = self._get_connection_params()
                self._client = weaviate.Client(
                    self._url,
                    **conn_params,
                )
        return self._client

    async def _get_async_client(self) -> Any:
        if self._async_client is not None:
            return self._async_client

        if HAS_ASYNC_WEAVIATE:
            async with self._lock:
                if self._async_client is not None:
                    return self._async_client
                try:
                    conn_params = self._get_connection_params()
                    self._async_client = weaviate.connect_to_local(
                        **conn_params,
                    )
                except TypeError:
                    pass

        return self._async_client

    async def _execute_async(self, method: str, *args: Any, **kwargs: Any):
        last_error: Optional[Exception] = None
        for attempt in range(1, self.config.max_retries + 1):
            try:
                client = await self._get_async_client()
                if client and hasattr(client, method):
                    fn = getattr(client, method)
                    if asyncio.iscoroutinefunction(fn):
                        return await fn(*args, **kwargs)
                    return fn(*args, **kwargs)
                fn = getattr(self._client_sync(), method, None)
                if fn is None:
                    raise VectorStoreError(f"Method '{method}' not found")
                return fn(*args, **kwargs)
            except (WeaviateBaseError, Exception) as e:
                last_error = e
                if attempt < self.config.max_retries:
                    wait = self.config.retry_delay * (2 ** (attempt - 1))
                    self._log.warning(
                        "%s attempt %d/%d failed, retrying in %.1fs: %s",
                        method,
                        attempt,
                        self.config.max_retries,
                        wait,
                        e,
                    )
                    await asyncio.sleep(wait)
        raise VectorStoreError(
            f"{method} failed after {self.config.max_retries} attempts: {last_error}"
        )

    async def create_collection(
        self,
        name: str,
        description: str = "",
        properties: Optional[list[dict[str, Any]]] = None,
        vectorizer: Optional[str] = None,
        vector_index_config: Optional[dict[str, Any]] = None,
        multi_tenancy: bool = False,
        replication_config: Optional[dict[str, Any]] = None,
        **kwargs: Any,
    ) -> None:
        weaviate_properties: list[Property] = []

        if properties:
            for prop in properties:
                dtype = _WEAVIATE_TYPE_MAP.get(
                    prop.get("type", "text"), DataType.TEXT
                )
                weaviate_properties.append(
                    Property(
                        name=prop["name"],
                        data_type=dtype,
                        description=prop.get("description", ""),
                        index_filterable=prop.get("index_filterable", True),
                        index_searchable=prop.get("index_searchable", False),
                        index_range_filters=prop.get(
                            "index_range_filters", False
                        ),
                    )
                )

        try:
            client = self._client_sync()

            if client.collections.exists(name):
                self._log.info("Collection '%s' already exists", name)
                return

            vc = kwargs.get("vectorizer_config")
            if vectorizer:
                if vc is None:
                    vc = Configure.Vectorizer.none()

            collection = client.collections.create(
                name=name,
                description=description or name,
                properties=weaviate_properties,
                vectorizer_config=vc,
                multi_tenancy_config=Configure.multi_tenancy(
                    enabled=multi_tenancy
                ),
                replication_config=(
                    Configure.replication(**replication_config)
                    if replication_config
                    else None
                ),
            )
            self._log.info("Created collection '%s'", name)
        except WeaviateBaseError as e:
            raise VectorStoreError(
                f"Failed to create collection '{name}': {e}"
            )

    async def add(
        self,
        collection: str,
        vectors: list[list[float]],
        ids: Optional[list[str]] = None,
        payloads: Optional[list[dict[str, Any]]] = None,
        tenant: Optional[str] = None,
    ) -> list[str]:
        resolved_ids = [
            ids[i] if ids and i < len(ids) else str(uuid.uuid4())
            for i in range(len(vectors))
        ]

        client = self._client_sync()
        col = client.collections.get(collection)

        with col.batch.fixed_size(
            batch_size=self.config.batch_size,
            timeout=self.config.timeout,
        ) as batch:
            for i, vec in enumerate(vectors):
                data_object: dict[str, Any] = {
                    "uuid": resolved_ids[i],
                    "vector": vec.tolist() if hasattr(vec, "tolist") else list(vec),
                }
                if payloads and i < len(payloads):
                    data_object["properties"] = payloads[i]
                if tenant:
                    data_object["tenant"] = tenant
                batch.add_object(**data_object)

        if client.batch.failed_objects:
            failures = len(client.batch.failed_objects)
            self._log.warning(
                "%d object(s) failed to insert in '%s'",
                failures,
                collection,
            )

        self._log.debug("Added %d vectors to '%s'", len(vectors), collection)
        return resolved_ids

    async def search(
        self,
        collection: str,
        query_vector: list[float],
        top_k: int = 10,
        filter: Optional[dict[str, Any]] = None,
        hybrid: Optional[dict[str, Any]] = None,
        tenant: Optional[str] = None,
    ) -> list[SearchResult]:
        client = self._client_sync()
        col = client.collections.get(collection)

        query_builder = col.query.near_vector(
            near_vector=query_vector,
            limit=top_k,
            return_metadata=MetadataQuery(distance=True, score=True),
        )

        if filter:
            weaviate_filter = self._build_filter(filter)
            query_builder = query_builder.with_where(weaviate_filter)

        result = query_builder.do()

        results_list: list[SearchResult] = []
        if result and result.objects:
            for obj in result.objects:
                score = 1.0
                if obj.metadata and obj.metadata.distance is not None:
                    score = 1.0 - min(obj.metadata.distance, 1.0)
                elif obj.metadata and obj.metadata.score is not None:
                    score = obj.metadata.score

                results_list.append(
                    SearchResult(
                        id=str(obj.uuid),
                        score=score,
                        payload=obj.properties or {},
                    )
                )
        return results_list

    async def hybrid_search(
        self,
        collection: str,
        query_vector: list[float],
        query: str = "",
        top_k: int = 10,
        alpha: float = 0.5,
        filter: Optional[dict[str, Any]] = None,
        tenant: Optional[str] = None,
    ) -> list[SearchResult]:
        client = self._client_sync()
        col = client.collections.get(collection)

        query_kwargs: dict[str, Any] = {
            "limit": top_k,
            "return_metadata": MetadataQuery(distance=True, score=True),
        }

        if query:
            query_kwargs["query"] = query
            query_kwargs["vector"] = query_vector
            query_kwargs["alpha"] = alpha
            query_obj = col.query.hybrid(**query_kwargs)
        else:
            query_obj = col.query.near_vector(
                near_vector=query_vector,
                **query_kwargs,
            )

        if filter:
            weaviate_filter = self._build_filter(filter)
            query_obj = query_obj.with_where(weaviate_filter)

        result = query_obj.do()

        results_list: list[SearchResult] = []
        if result and result.objects:
            for obj in result.objects:
                score = 1.0
                if obj.metadata and obj.metadata.distance is not None:
                    score = 1.0 - min(obj.metadata.distance, 1.0)
                elif obj.metadata and obj.metadata.score is not None:
                    score = obj.metadata.score

                results_list.append(
                    SearchResult(
                        id=str(obj.uuid),
                        score=score,
                        payload=obj.properties or {},
                    )
                )
        return results_list

    def _build_filter(self, filter: dict[str, Any]) -> Any:
        from weaviate.classes.query import Filter as WFilter

        conditions: list[Any] = []
        for key, value in filter.items():
            if isinstance(value, dict):
                for op, val in value.items():
                    if op == "$gt":
                        conditions.append(
                            WFilter.by_property(key).greater_than(val)
                        )
                    elif op == "$gte":
                        conditions.append(
                            WFilter.by_property(key).greater_or_equal(val)
                        )
                    elif op == "$lt":
                        conditions.append(
                            WFilter.by_property(key).less_than(val)
                        )
                    elif op == "$lte":
                        conditions.append(
                            WFilter.by_property(key).less_or_equal(val)
                        )
                    elif op == "$ne":
                        conditions.append(
                            WFilter.by_property(key).not_equal(val)
                        )
                    elif op == "$in":
                        conditions.append(
                            WFilter.by_property(key).contains_any(val)
                        )
                    elif op == "$nin":
                        conditions.append(
                            WFilter.by_property(key).contains_none(val)
                        )
                    elif op == "$like":
                        conditions.append(
                            WFilter.by_property(key).like(val)
                        )
            elif isinstance(value, list):
                conditions.append(
                    WFilter.by_property(key).contains_any(value)
                )
            else:
                conditions.append(
                    WFilter.by_property(key).equal(value)
                )

        if len(conditions) == 1:
            return conditions[0]
        return WFilter.all_of(conditions)

    async def delete(
        self,
        collection: str,
        ids: Optional[list[str]] = None,
        filter: Optional[dict[str, Any]] = None,
        tenant: Optional[str] = None,
    ) -> None:
        client = self._client_sync()
        col = client.collections.get(collection)

        if ids:
            for obj_id in ids:
                col.data.delete_by_id(uuid=str(obj_id))
        elif filter:
            weaviate_filter = self._build_filter(filter)
            col.data.delete_many(where=weaviate_filter)
        else:
            raise VectorStoreError("Must specify ids or filter for delete")

    async def list_collections(self) -> list[str]:
        client = self._client_sync()
        collections = client.collections.list_all()
        return list(collections.keys())

    async def count(self, collection: str) -> int:
        client = self._client_sync()
        try:
            col = client.collections.get(collection)
            result = col.aggregate.over_all(total_count=True)
            return result.total_count if result else 0
        except WeaviateBaseError:
            return 0

    async def delete_collection(self, name: str) -> None:
        client = self._client_sync()
        try:
            client.collections.delete(name)
            self._log.info("Deleted collection '%s'", name)
        except WeaviateBaseError as e:
            raise VectorStoreError(
                f"Failed to delete collection '{name}': {e}"
            )

    async def get_schema(self) -> dict[str, Any]:
        client = self._client_sync()
        return client.collections.list_all()

    async def create_tenant(self, collection: str, tenant: str) -> None:
        from weaviate.classes.tenants import Tenant

        client = self._client_sync()
        col = client.collections.get(collection)
        col.tenants.create(Tenant(name=tenant))

    async def remove_tenant(self, collection: str, tenant: str) -> None:
        client = self._client_sync()
        col = client.collections.get(collection)
        col.tenants.remove(tenant)

    async def close(self) -> None:
        if self._client:
            self._client.close()
            self._client = None
        if self._async_client:
            await self._async_client.close()
            self._async_client = None
        self._log.debug("Weaviate store closed")

from __future__ import annotations

import json
import logging
import os
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Sequence, Union

logger = logging.getLogger(__name__)

try:
    import phoenix as px
    from phoenix.trace import (
        Span as PhoenixSpan,
        Trace as PhoenixTrace,
        SemanticAttributes,
        SpanKind,
    )
    from phoenix.trace.trace_dataset import TraceDataset
    from phoenix.session.session import Session as PhoenixSession
    from phoenix.server.app import create_app
    _PHOENIX_AVAILABLE = True
except ImportError:
    _PHOENIX_AVAILABLE = False
    px = None

try:
    from openinference.semconv.trace import (
        SpanAttributes as OpenInferenceSpanAttributes,
        DocumentAttributes,
        EmbeddingAttributes,
        MessageAttributes,
        ToolCallAttributes,
    )
    from openinference.instrumentation import OITracer
    _OPENINFERENCE_AVAILABLE = True
except ImportError:
    _OPENINFERENCE_AVAILABLE = False

try:
    import pandas as pd
    _PANDAS_AVAILABLE = True
except ImportError:
    _PANDAS_AVAILABLE = False


@dataclass
class PhoenixConfig:
    host: str = "0.0.0.0"
    port: int = 6006
    span_storage: str = "in-memory"
    max_spans: int = 10000
    grpc_port: int = 4317
    primary_emotion_model: Optional[str] = None


class PhoenixMonitor:
    def __init__(self, config: Optional[PhoenixConfig] = None):
        if not _PHOENIX_AVAILABLE:
            raise ImportError("Phoenix SDK is not installed. Install with: pip install arize-phoenix")

        self.config = config or PhoenixConfig()
        self._session: Optional[PhoenixSession] = None
        self._app = None

    # -- Session tracking ------------------------------------------------------

    def launch_session(
        self,
        host: Optional[str] = None,
        port: Optional[int] = None,
        max_spans: Optional[int] = None,
    ) -> PhoenixSession:
        if self._session is not None:
            logger.warning("Session already active — returning existing")
            return self._session

        self._session = px.launch_app(
            host=host or self.config.host,
            port=port or self.config.port,
            max_spans=max_spans or self.config.max_spans,
        )
        logger.info(f"Phoenix session launched on {host or self.config.host}:{port or self.config.port}")
        return self._session

    def connect_session(
        self,
        endpoint: Optional[str] = None,
    ) -> PhoenixSession:
        endpoint = endpoint or f"http://{self.config.host}:{self.config.port}"
        self._session = px.connect_app(endpoint=endpoint)
        logger.info(f"Connected to Phoenix session at {endpoint}")
        return self._session

    def close_session(self) -> None:
        if self._session:
            px.close_app()
            self._session = None
            logger.info("Phoenix session closed")

    @property
    def session(self) -> Optional[PhoenixSession]:
        return self._session

    def session_url(self) -> Optional[str]:
        if self._session:
            return f"http://{self.config.host}:{self.config.port}"
        return None

    # -- Span operations -------------------------------------------------------

    def create_span(
        self,
        name: str,
        span_kind: str = "chain",
        trace_id: Optional[str] = None,
        parent_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        status_code: str = "OK",
        status_message: str = "",
        attributes: Optional[Dict[str, Any]] = None,
        events: Optional[List[Dict[str, Any]]] = None,
    ) -> PhoenixSpan:
        if not _PHOENIX_AVAILABLE:
            raise ImportError("Phoenix not available")

        span = PhoenixSpan(
            name=name,
            span_kind=_get_span_kind(span_kind),
            trace_id=trace_id or str(uuid.uuid4()),
            parent_id=parent_id,
            start_time=start_time or datetime.utcnow(),
            end_time=end_time,
            status_code=status_code,
            status_message=status_message,
            attributes=attributes or {},
            events=events or [],
        )
        return span

    def add_span(self, span: PhoenixSpan) -> None:
        if self._session:
            from phoenix.trace import SpanEvaluations
            self._session.add_spans([span])
        else:
            logger.warning("No active session to add span")

    def add_spans(self, spans: List[PhoenixSpan]) -> None:
        if self._session:
            self._session.add_spans(spans)
        else:
            logger.warning("No active session to add spans")

    def clear_spans(self) -> None:
        if self._session:
            from phoenix.trace import TraceStore
            pass

    # -- Span attributes -------------------------------------------------------

    def add_llm_span_attributes(
        self,
        span: PhoenixSpan,
        model_name: Optional[str] = None,
        provider: Optional[str] = None,
        prompt: Optional[str] = None,
        completion: Optional[str] = None,
        total_tokens: Optional[int] = None,
        prompt_tokens: Optional[int] = None,
        completion_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        invocation_params: Optional[Dict[str, Any]] = None,
    ) -> PhoenixSpan:
        attrs = {}
        if model_name:
            attrs[SemanticAttributes.LLM_MODEL_NAME] = model_name
        if provider:
            attrs[SemanticAttributes.LLM_PROVIDER] = provider
        if prompt:
            attrs[SemanticAttributes.LLM_PROMPT] = prompt
        if completion:
            attrs[SemanticAttributes.LLM_COMPLETION] = completion
        if total_tokens is not None:
            attrs[SemanticAttributes.LLM_TOKEN_COUNT_TOTAL] = total_tokens
        if prompt_tokens is not None:
            attrs[SemanticAttributes.LLM_TOKEN_COUNT_PROMPT] = prompt_tokens
        if completion_tokens is not None:
            attrs[SemanticAttributes.LLM_TOKEN_COUNT_COMPLETION] = completion_tokens
        if temperature is not None:
            attrs[SemanticAttributes.LLM_TEMPERATURE] = temperature
        if top_p is not None:
            attrs[SemanticAttributes.LLM_TOP_P] = top_p
        if invocation_params:
            attrs[SemanticAttributes.LLM_INVOCATION_PARAMETERS] = json.dumps(invocation_params)

        span.attributes.update(attrs)
        return span

    def add_retrieval_span_attributes(
        self,
        span: PhoenixSpan,
        query: Optional[str] = None,
        documents: Optional[List[Dict[str, Any]]] = None,
        embedding_vector: Optional[List[float]] = None,
    ) -> PhoenixSpan:
        attrs = {}
        if query:
            attrs[SemanticAttributes.RETRIEVAL_DOCUMENTS] = query
        if documents:
            attrs[SemanticAttributes.RETRIEVAL_DOCUMENTS] = json.dumps(documents)
        if embedding_vector:
            attrs[SemanticAttributes.EMBEDDING_VECTOR] = embedding_vector

        span.attributes.update(attrs)
        return span

    def add_tool_span_attributes(
        self,
        span: PhoenixSpan,
        tool_name: Optional[str] = None,
        tool_input: Optional[str] = None,
        tool_output: Optional[str] = None,
    ) -> PhoenixSpan:
        attrs = {}
        if tool_name:
            attrs[SemanticAttributes.TOOL_NAME] = tool_name
        if tool_input:
            attrs[SemanticAttributes.TOOL_INPUT] = tool_input
        if tool_output:
            attrs[SemanticAttributes.TOOL_OUTPUT] = tool_output

        span.attributes.update(attrs)
        return span

    # -- Trace visualization ---------------------------------------------------

    def get_trace(self, trace_id: str) -> Optional[Dict[str, Any]]:
        try:
            df = self._get_spans_dataframe()
            if df is None:
                return None

            trace_spans = df[df["trace_id"] == trace_id]
            if trace_spans.empty:
                return None

            spans = []
            for _, row in trace_spans.iterrows():
                spans.append({
                    "span_id": row.get("span_id"),
                    "name": row.get("name"),
                    "parent_id": row.get("parent_id"),
                    "span_kind": row.get("span_kind"),
                    "start_time": str(row.get("start_time")),
                    "end_time": str(row.get("end_time")),
                    "status_code": row.get("status_code"),
                    "attributes": row.get("attributes", {}),
                    "events": row.get("events", []),
                })

            return {"trace_id": trace_id, "spans": spans}
        except Exception as e:
            logger.error(f"Failed to get trace {trace_id}: {e}")
            return None

    def query_spans(
        self,
        filter_dict: Optional[Dict[str, Any]] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        try:
            df = self._get_spans_dataframe()
            if df is None:
                return []

            if filter_dict:
                for key, value in filter_dict.items():
                    if key in df.columns:
                        df = df[df[key] == value]

            return df.head(limit).to_dict(orient="records")
        except Exception as e:
            logger.error(f"Failed to query spans: {e}")
            return []

    def _get_spans_dataframe(self) -> Any:
        if not _PANDAS_AVAILABLE:
            return None
        if self._session and hasattr(self._session, "get_spans_dataframe"):
            return self._session.get_spans_dataframe()
        return None

    # -- Embedding analysis ----------------------------------------------------

    def compute_embeddings(
        self,
        data: List[str],
        model: Optional[str] = None,
    ) -> Optional[List[List[float]]]:
        try:
            from sentence_transformers import SentenceTransformer
            encoder = SentenceTransformer(model or "all-MiniLM-L6-v2")
            embeddings = encoder.encode(data).tolist()
            return embeddings
        except ImportError:
            logger.error("sentence-transformers not installed")
            return None
        except Exception as e:
            logger.error(f"Embedding computation failed: {e}")
            return None

    def add_embeddings_to_session(
        self,
        dataset_name: str,
        texts: List[str],
        embeddings: List[List[float]],
        metadata: Optional[List[Dict[str, Any]]] = None,
    ) -> bool:
        try:
            if not _PANDAS_AVAILABLE:
                return False

            data = {"text": texts}
            for i, emb in enumerate(embeddings):
                data[f"embedding_{i}"] = emb
            if metadata:
                for key in metadata[0].keys():
                    data[key] = [m.get(key) for m in metadata]

            df = pd.DataFrame(data)
            if self._session:
                self._session.add_embeddings(dataset_name, df)
                logger.info(f"Embeddings added to session: {dataset_name}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to add embeddings: {e}")
            return False

    # -- OpenInference integration ---------------------------------------------

    def setup_openinference(
        self,
        service_name: str = "ai-stack",
        collector_endpoint: Optional[str] = None,
    ) -> Any:
        if not _OPENINFERENCE_AVAILABLE:
            logger.error("OpenInference not installed")
            return None

        try:
            from opentelemetry import trace as otel_trace
            from opentelemetry.sdk.trace import TracerProvider
            from opentelemetry.sdk.trace.export import SimpleSpanProcessor
            from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
            from openinference.instrumentation.llama_index import LlamaIndexInstrumentor

            endpoint = collector_endpoint or f"http://{self.config.host}:{self.config.port}/v1/traces"

            provider = TracerProvider()
            processor = SimpleSpanProcessor(
                OTLPSpanExporter(endpoint=endpoint)
            )
            provider.add_span_processor(processor)
            otel_trace.set_tracer_provider(provider)
            tracer = otel_trace.get_tracer(service_name)

            try:
                LlamaIndexInstrumentor().instrument()
                logger.info("LlamaIndex instrumented for OpenInference")
            except Exception:
                logger.debug("LlamaIndex not available for instrumentation")

            logger.info(f"OpenInference configured (endpoint={endpoint})")
            return tracer
        except Exception as e:
            logger.error(f"OpenInference setup failed: {e}")
            return None

    # -- Data import/export ----------------------------------------------------

    def import_from_arize(self, query: Optional[str] = None) -> bool:
        return False

    def export_to_dataframe(self) -> Optional[Any]:
        return self._get_spans_dataframe()

    # -- Utility methods -------------------------------------------------------

    def __repr__(self) -> str:
        return f"PhoenixMonitor(host='{self.config.host}', port={self.config.port})"

    def __enter__(self) -> PhoenixMonitor:
        self.launch_session()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close_session()


class TraceExporter:
    def __init__(self, monitor: PhoenixMonitor):
        self._monitor = monitor

    def export_llm_span(
        self,
        name: str,
        model: str,
        prompt: str,
        response: str,
        token_count: Optional[int] = None,
    ) -> Optional[str]:
        span = self._monitor.create_span(name=name, span_kind="llm")
        self._monitor.add_llm_span_attributes(
            span,
            model_name=model,
            prompt=prompt,
            completion=response,
            total_tokens=token_count,
        )
        self._monitor.add_span(span)
        return span.span_id

    def export_chain_span(
        self,
        name: str,
        inputs: Dict[str, Any],
        outputs: Dict[str, Any],
        parent_id: Optional[str] = None,
    ) -> Optional[str]:
        span = self._monitor.create_span(
            name=name,
            span_kind="chain",
            parent_id=parent_id,
            attributes={"input": str(inputs)[:1000], "output": str(outputs)[:1000]},
        )
        self._monitor.add_span(span)
        return span.span_id

    def export_retrieval_span(
        self,
        name: str,
        query: str,
        documents: List[Dict[str, Any]],
        parent_id: Optional[str] = None,
    ) -> Optional[str]:
        span = self._monitor.create_span(
            name=name,
            span_kind="retriever",
            parent_id=parent_id,
        )
        self._monitor.add_retrieval_span_attributes(span, query=query, documents=documents)
        self._monitor.add_span(span)
        return span.span_id


class SessionTracker:
    def __init__(self, monitor: PhoenixMonitor):
        self._monitor = monitor
        self._session_id = str(uuid.uuid4())
        self._is_active = True

    @property
    def session_id(self) -> str:
        return self._session_id

    def end_session(self) -> None:
        self._is_active = False

    def is_active(self) -> bool:
        return self._is_active


def _get_span_kind(kind: str) -> Any:
    mapping = {
        "chain": SpanKind.CHAIN,
        "llm": SpanKind.LLM,
        "retriever": SpanKind.RETRIEVER,
        "embedding": SpanKind.EMBEDDING,
        "agent": SpanKind.AGENT,
        "tool": SpanKind.TOOL,
        "reranker": SpanKind.RERANKER,
    }
    return mapping.get(kind.lower(), SpanKind.CHAIN)

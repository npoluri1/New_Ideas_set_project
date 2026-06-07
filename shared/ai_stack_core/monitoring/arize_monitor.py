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
    import arize
    from arize.api import Client as ArizeAPIClient
    from arize.pandas.logger import Client as ArizePandasClient
    from arize.utils.types import (
        ModelTypes, Environments, EmbeddingColumnNames,
    )
    _ARIZE_AVAILABLE = True
except ImportError:
    _ARIZE_AVAILABLE = False
    ArizeAPIClient = None

try:
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    _OTEL_AVAILABLE = True
except ImportError:
    _OTEL_AVAILABLE = False
    trace = None

try:
    import phoenix
    from phoenix.trace import SpanEvaluations
    _PHOENIX_AVAILABLE = True
except ImportError:
    _PHOENIX_AVAILABLE = False

try:
    import pandas as pd
    _PANDAS_AVAILABLE = True
except ImportError:
    _PANDAS_AVAILABLE = False


@dataclass
class ArizeConfig:
    space_key: Optional[str] = None
    api_key: Optional[str] = None
    endpoint: str = "https://api.arize.com/v1"
    phoenix_host: str = "http://localhost:6006"
    otel_endpoint: str = "http://localhost:4318/v1/traces"


class ArizeMonitor:
    def __init__(self, config: Optional[ArizeConfig] = None):
        if not _ARIZE_AVAILABLE:
            raise ImportError("Arize SDK is not installed. Install with: pip install arize")

        self.config = config or ArizeConfig()
        self._space_key = self.config.space_key or os.getenv("ARIZE_SPACE_KEY")
        self._api_key = self.config.api_key or os.getenv("ARIZE_API_KEY")
        self._api_client: Optional[ArizeAPIClient] = None
        self._pandas_client: Optional[ArizePandasClient] = None

    @property
    def api_client(self) -> ArizeAPIClient:
        if self._api_client is None:
            self._api_client = ArizeAPIClient(
                space_key=self._space_key,
                api_key=self._api_key,
                endpoint=self.config.endpoint,
            )
        return self._api_client

    @property
    def pandas_client(self) -> ArizePandasClient:
        if self._pandas_client is None:
            self._pandas_client = ArizePandasClient(
                space_key=self._space_key,
                api_key=self._api_key,
                endpoint=self.config.endpoint,
            )
        return self._pandas_client

    # -- Logging predictions ---------------------------------------------------

    def log_prediction(
        self,
        model_id: str,
        prediction_id: str,
        prediction_value: Any,
        actual_value: Optional[Any] = None,
        features: Optional[Dict[str, Any]] = None,
        tags: Optional[Dict[str, str]] = None,
        environment: str = "production",
        model_type: str = "SCORE",
        prediction_label: Optional[str] = None,
        actual_label: Optional[str] = None,
        feature_importances: Optional[Dict[str, float]] = None,
        shap_values: Optional[Dict[str, float]] = None,
        timestamp: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        try:
            env = Environments.PRODUCTION if environment == "production" else Environments.VALIDATION
            mt = ModelTypes.SCORE if model_type == "SCORE" else ModelTypes.BINARY if model_type == "BINARY" else ModelTypes.MULTICLASS if model_type == "MULTICLASS" else ModelTypes.REGRESSION

            response = self.api_client.log_prediction(
                model_id=model_id,
                prediction_id=prediction_id,
                prediction_value=prediction_value,
                actual_value=actual_value,
                features=features or {},
                tags=tags or {},
                environment=env,
                model_type=mt,
                prediction_label=prediction_label,
                actual_label=actual_label,
                feature_importances=feature_importances,
                shap_values=shap_values,
                timestamp=timestamp or datetime.utcnow(),
            )
            return {"success": response.success, "status": response.status_code}
        except Exception as e:
            logger.error(f"Failed to log prediction: {e}")
            return {"success": False, "error": str(e)}

    def log_bulk_predictions(
        self,
        model_id: str,
        dataframe: Any,
        prediction_id_column: str = "prediction_id",
        prediction_value_column: str = "prediction_value",
        actual_value_column: Optional[str] = None,
        environment: str = "production",
        model_type: str = "SCORE",
    ) -> Dict[str, Any]:
        try:
            env = Environments.PRODUCTION if environment == "production" else Environments.VALIDATION
            mt = ModelTypes.SCORE if model_type == "SCORE" else ModelTypes.BINARY if model_type == "BINARY" else ModelTypes.MULTICLASS if model_type == "MULTICLASS" else ModelTypes.REGRESSION

            response = self.pandas_client.log_predictions(
                model_id=model_id,
                model_type=mt,
                environment=env,
                dataframe=dataframe,
                prediction_id_column_name=prediction_id_column,
                prediction_value_column_name=prediction_value_column,
                actual_value_column_name=actual_value_column,
            )
            return {"success": response.success, "status": response.status_code}
        except Exception as e:
            logger.error(f"Failed to log bulk predictions: {e}")
            return {"success": False, "error": str(e)}

    # -- Embedding drift monitoring --------------------------------------------

    def log_embedding(
        self,
        model_id: str,
        prediction_id: str,
        embedding_vector: List[float],
        embedding_name: str = "default_embedding",
        link_to_data: Optional[Dict[str, Any]] = None,
        environment: str = "production",
        raw_data: Optional[str] = None,
        tags: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        try:
            env = Environments.PRODUCTION if environment == "production" else Environments.VALIDATION
            embedding_col = EmbeddingColumnNames(
                vector_column_name="embedding_vector",
                data_column_name="raw_data",
                link_to_data_column_name="link_to_data",
            )

            response = self.api_client.log_embedding(
                model_id=model_id,
                prediction_id=prediction_id,
                embedding=embedding_vector,
                embedding_column_names=embedding_col,
                environment=env,
                raw_data=raw_data,
                link_to_data=link_to_data or {},
                tags=tags or {},
            )
            return {"success": response.success, "status": response.status_code}
        except Exception as e:
            logger.error(f"Failed to log embedding: {e}")
            return {"success": False, "error": str(e)}

    def log_bulk_embeddings(
        self,
        model_id: str,
        dataframe: Any,
        embedding_vector_column: str,
        prediction_id_column: str = "prediction_id",
        raw_data_column: Optional[str] = None,
        environment: str = "production",
    ) -> Dict[str, Any]:
        try:
            env = Environments.PRODUCTION if environment == "production" else Environments.VALIDATION

            embedding_col = EmbeddingColumnNames(
                vector_column_name=embedding_vector_column,
                data_column_name=raw_data_column,
            )

            response = self.pandas_client.log_embeddings(
                model_id=model_id,
                model_type=ModelTypes.SCORE,
                environment=env,
                dataframe=dataframe,
                embedding_column_names=embedding_col,
                prediction_id_column_name=prediction_id_column,
            )
            return {"success": response.success, "status": response.status_code}
        except Exception as e:
            logger.error(f"Failed to log bulk embeddings: {e}")
            return {"success": False, "error": str(e)}

    # -- LLM evaluation metrics ------------------------------------------------

    def log_llm_event(
        self,
        model_id: str,
        prediction_id: str,
        prompt: Optional[str] = None,
        response: Optional[str] = None,
        prompt_template: Optional[str] = None,
        prompt_template_variables: Optional[Dict[str, Any]] = None,
        llm_model_name: Optional[str] = None,
        total_tokens: Optional[int] = None,
        prompt_tokens: Optional[int] = None,
        completion_tokens: Optional[int] = None,
        latency_ms: Optional[float] = None,
        environment: str = "production",
        tags: Optional[Dict[str, str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        try:
            env = Environments.PRODUCTION if environment == "production" else Environments.VALIDATION

            response = self.api_client.log_llm_event(
                model_id=model_id,
                prediction_id=prediction_id,
                prompt=prompt or "",
                response=response or "",
                prompt_template=prompt_template,
                prompt_template_variables=prompt_template_variables or {},
                llm_model_name=llm_model_name,
                total_tokens=total_tokens,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                latency_ms=latency_ms,
                environment=env,
                tags=tags or {},
                metadata=metadata or {},
            )
            return {"success": response.success, "status": response.status_code}
        except Exception as e:
            logger.error(f"Failed to log LLM event: {e}")
            return {"success": False, "error": str(e)}

    def log_llm_retrieval_event(
        self,
        model_id: str,
        prediction_id: str,
        query: str,
        documents: List[Dict[str, Any]],
        response: Optional[str] = None,
        environment: str = "production",
        tags: Optional[Dict[str, str]] = None,
    ) -> Dict[str, Any]:
        try:
            env = Environments.PRODUCTION if environment == "production" else Environments.VALIDATION

            docs = [
                {
                    "id": doc.get("id", ""),
                    "content": doc.get("content", ""),
                    "score": doc.get("score", 0.0),
                }
                for doc in documents
            ]

            response = self.api_client.log_retrieval_event(
                model_id=model_id,
                prediction_id=prediction_id,
                query=query,
                documents=docs,
                response=response or "",
                environment=env,
                tags=tags or {},
            )
            return {"success": response.success, "status": response.status_code}
        except Exception as e:
            logger.error(f"Failed to log retrieval event: {e}")
            return {"success": False, "error": str(e)}

    def log_generative_llm_event(
        self,
        model_id: str,
        prediction_id: str,
        messages: List[Dict[str, str]],
        response: Optional[str] = None,
        environment: str = "production",
        tags: Optional[Dict[str, str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        try:
            env = Environments.PRODUCTION if environment == "production" else Environments.VALIDATION

            response = self.api_client.log_generative_llm_event(
                model_id=model_id,
                prediction_id=prediction_id,
                messages=messages,
                response=response or "",
                environment=env,
                tags=tags or {},
                metadata=metadata or {},
            )
            return {"success": response.success, "status": response.status_code}
        except Exception as e:
            logger.error(f"Failed to log generative LLM event: {e}")
            return {"success": False, "error": str(e)}

    # -- OpenTelemetry integration ---------------------------------------------

    def setup_opentelemetry(
        self,
        service_name: str = "ai-stack-service",
        otel_endpoint: Optional[str] = None,
    ) -> Any:
        if not _OTEL_AVAILABLE:
            logger.error("OpenTelemetry not installed")
            return None

        endpoint = otel_endpoint or self.config.otel_endpoint
        provider = TracerProvider()
        processor = BatchSpanProcessor(
            OTLPSpanExporter(endpoint=endpoint)
        )
        provider.add_span_processor(processor)
        trace.set_tracer_provider(provider)

        logger.info(f"OpenTelemetry initialized (endpoint={endpoint})")
        return trace.get_tracer(service_name)

    def create_span(
        self,
        tracer: Any,
        name: str,
        attributes: Optional[Dict[str, Any]] = None,
        kind: Optional[str] = None,
    ) -> Any:
        return tracer.start_span(
            name=name,
            attributes=attributes or {},
        )

    # -- Model management ------------------------------------------------------

    def create_model(self, model_id: str, model_type: str = "SCORE") -> Dict[str, Any]:
        try:
            mt = ModelTypes.SCORE if model_type == "SCORE" else ModelTypes.BINARY if model_type == "BINARY" else ModelTypes.MULTICLASS if model_type == "MULTICLASS" else ModelTypes.REGRESSION
            response = self.api_client.create_model(model_id=model_id, model_type=mt)
            return {"success": response.success, "model_id": model_id}
        except Exception as e:
            logger.error(f"Failed to create model: {e}")
            return {"success": False, "error": str(e)}

    def __repr__(self) -> str:
        return f"ArizeMonitor(space_key='{self._space_key[:8] if self._space_key else None}...')"


class ArizePhoenixClient:
    def __init__(self, endpoint: Optional[str] = None):
        if not _PHOENIX_AVAILABLE:
            raise ImportError("Phoenix SDK not installed")

        self.endpoint = endpoint or "http://localhost:6006"

    def query_spans(self, filter_condition: Optional[str] = None) -> List[Dict[str, Any]]:
        try:
            from phoenix.session.client import Client as PhoenixSessionClient
            client = PhoenixSessionClient(endpoint=self.endpoint)
            spans = client.query_spans(filter_condition=filter_condition)
            return [
                {
                    "span_id": span.span_id,
                    "trace_id": span.trace_id,
                    "name": span.name,
                    "start_time": span.start_time.isoformat() if span.start_time else None,
                    "end_time": span.end_time.isoformat() if span.end_time else None,
                    "attributes": span.attributes,
                    "status": span.status.status_code.name if span.status else None,
                }
                for span in spans
            ]
        except ImportError:
            logger.error("Phoenix session client not available")
            return []
        except Exception as e:
            logger.error(f"Failed to query spans: {e}")
            return []

    def get_trace(self, trace_id: str) -> Optional[Dict[str, Any]]:
        try:
            from phoenix.session.client import Client as PhoenixSessionClient
            client = PhoenixSessionClient(endpoint=self.endpoint)
            trace = client.get_trace(trace_id=trace_id)
            if trace:
                return {
                    "trace_id": trace.trace_id,
                    "spans": [
                        {
                            "span_id": s.span_id,
                            "name": s.name,
                            "parent_id": s.parent_id,
                            "attributes": s.attributes,
                            "status": s.status.status_code.name if s.status else None,
                        }
                        for s in trace.spans
                    ],
                }
            return None
        except Exception as e:
            logger.error(f"Failed to get trace {trace_id}: {e}")
            return None


def openinference_tracer(
    service_name: str = "ai-stack",
    collector_endpoint: str = "http://localhost:6006/v1/traces",
) -> Any:
    try:
        from opentelemetry import trace as otel_trace
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import SimpleSpanProcessor
        from openinference.instrumentation.llama_index import LlamaIndexInstrumentor

        provider = TracerProvider()
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        processor = SimpleSpanProcessor(
            OTLPSpanExporter(endpoint=collector_endpoint)
        )
        provider.add_span_processor(processor)
        otel_trace.set_tracer_provider(provider)
        tracer = otel_trace.get_tracer(service_name)

        try:
            LlamaIndexInstrumentor().instrument()
            logger.info("LlamaIndex instrumented")
        except Exception:
            logger.debug("LlamaIndex not available for instrumentation")

        logger.info(f"OpenInference tracer ready (endpoint={collector_endpoint})")
        return tracer
    except ImportError as e:
        logger.error(f"OpenInference tracer setup failed: {e}")
        return None

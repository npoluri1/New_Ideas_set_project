import asyncio
import logging
import os
from typing import Any, Callable, Dict, List, Optional, Sequence, Type, Union
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

try:
    from haystack import Pipeline, component, Document, ComponentError
    from haystack.core.component import Component as HaystackComponent
    from haystack.core.pipeline import Pipeline as HaystackPipeline
    from haystack.core.serialization import default_from_dict, default_to_dict
    HAYSTACK_AVAILABLE = True
    logger.debug("Haystack core imports successful")
except ImportError as e:
    HAYSTACK_AVAILABLE = False
    logger.warning(f"Haystack not available: {e}")

try:
    from haystack.components.retrievers import (
        InMemoryBM25Retriever, InMemoryEmbeddingRetriever
    )
    from haystack.components.readers import ExtractiveReader
    from haystack.components.embedders import (
        SentenceTransformersTextEmbedder,
        SentenceTransformersDocumentEmbedder,
        OpenAITextEmbedder,
        OpenAIDocumentEmbedder,
    )
    from haystack.components.builders import PromptBuilder, AnswerBuilder
    from haystack.components.generators import OpenAIGenerator, HuggingFaceAPIGenerator
    from haystack.components.converters import TextFileToDocument, PDFToDocument, MarkdownToDocument
    from haystack.components.preprocessors import DocumentSplitter, DocumentCleaner
    from haystack.components.joiners import DocumentJoiner
    from haystack.components.routers import MetadataRouter, FileTypeRouter
    HAYSTACK_COMPONENTS_AVAILABLE = True
except ImportError:
    HAYSTACK_COMPONENTS_AVAILABLE = False

try:
    from haystack.document_stores.in_memory import InMemoryDocumentStore
    from haystack.document_stores.types import DuplicatePolicy
    HAYSTACK_IN_MEMORY = True
except ImportError:
    HAYSTACK_IN_MEMORY = False

try:
    from haystack_integrations.document_stores.chroma import ChromaDocumentStore
    from haystack_integrations.components.retrievers.chroma import ChromaEmbeddingRetriever
    HAYSTACK_CHROMA_AVAILABLE = True
except ImportError:
    HAYSTACK_CHROMA_AVAILABLE = False

try:
    from haystack_integrations.document_stores.qdrant import QdrantDocumentStore
    HAYSTACK_QDRANT_AVAILABLE = True
except ImportError:
    HAYSTACK_QDRANT_AVAILABLE = False


@dataclass
class PipelineRunResult:
    outputs: Dict[str, Any]
    component_name: str = ""
    duration_ms: float = 0.0
    error: Optional[str] = None


class DocumentStoreFactory:
    @staticmethod
    def create_in_memory(embedding_similarity_function: str = "cosine", **kwargs: Any) -> Any:
        if not HAYSTACK_IN_MEMORY:
            raise ImportError("haystack-ai document stores not available")
        return InMemoryDocumentStore(
            embedding_similarity_function=embedding_similarity_function,
            **kwargs,
        )

    @staticmethod
    def create_chroma(
        collection_name: str = "default",
        persist_path: str = "./data/chroma",
        **kwargs: Any,
    ) -> Any:
        if not HAYSTACK_CHROMA_AVAILABLE:
            raise ImportError("haystack-chroma not available")
        return ChromaDocumentStore(
            collection_name=collection_name,
            persist_path=persist_path,
            **kwargs,
        )

    @staticmethod
    def create_qdrant(
        collection_name: str = "default",
        url: Optional[str] = None,
        **kwargs: Any,
    ) -> Any:
        if not HAYSTACK_QDRANT_AVAILABLE:
            raise ImportError("haystack-qdrant not available")
        return QdrantDocumentStore(
            collection_name=collection_name,
            url=url or os.getenv("QDRANT_URL", "http://localhost:6333"),
            **kwargs,
        )

    @staticmethod
    def write_documents(store: Any, documents: List[Document], policy: Any = None) -> None:
        try:
            store.write_documents(documents, policy=policy or DuplicatePolicy.OVERWRITE)
            logger.info(f"Wrote {len(documents)} documents to store")
        except Exception as e:
            logger.error(f"Failed to write documents: {e}")
            raise


class ComponentFactory:
    @staticmethod
    def create_text_embedder(model: str = "sentence-transformers/all-MiniLM-L6-v2", **kwargs: Any) -> Any:
        if not HAYSTACK_COMPONENTS_AVAILABLE:
            raise ImportError("haystack components not available")
        return SentenceTransformersTextEmbedder(model=model, **kwargs)

    @staticmethod
    def create_openai_embedder(model: str = "text-embedding-3-small", **kwargs: Any) -> Any:
        if not HAYSTACK_COMPONENTS_AVAILABLE:
            raise ImportError("haystack components not available")
        return OpenAITextEmbedder(model=model, **kwargs)

    @staticmethod
    def create_bm25_retriever(document_store: Any, top_k: int = 10, **kwargs: Any) -> Any:
        if not HAYSTACK_COMPONENTS_AVAILABLE:
            raise ImportError("haystack components not available")
        return InMemoryBM25Retriever(document_store=document_store, top_k=top_k, **kwargs)

    @staticmethod
    def create_embedding_retriever(
        document_store: Any,
        top_k: int = 10,
        **kwargs: Any,
    ) -> Any:
        if not HAYSTACK_COMPONENTS_AVAILABLE:
            raise ImportError("haystack components not available")
        if hasattr(document_store, "__class__") and "Chroma" in type(document_store).__name__:
            return ChromaEmbeddingRetriever(document_store=document_store, top_k=top_k, **kwargs)
        return InMemoryEmbeddingRetriever(document_store=document_store, top_k=top_k, **kwargs)

    @staticmethod
    def create_prompt_builder(template: str, **kwargs: Any) -> Any:
        if not HAYSTACK_COMPONENTS_AVAILABLE:
            raise ImportError("haystack components not available")
        return PromptBuilder(template=template, **kwargs)

    @staticmethod
    def create_openai_generator(
        model: str = "gpt-4o",
        api_key: Optional[str] = None,
        **kwargs: Any,
    ) -> Any:
        if not HAYSTACK_COMPONENTS_AVAILABLE:
            raise ImportError("haystack components not available")
        return OpenAIGenerator(
            model=model,
            api_key=api_key or os.getenv("OPENAI_API_KEY"),
            **kwargs,
        )

    @staticmethod
    def create_document_splitter(
        split_by: str = "word",
        split_length: int = 500,
        split_overlap: int = 50,
        **kwargs: Any,
    ) -> Any:
        if not HAYSTACK_COMPONENTS_AVAILABLE:
            raise ImportError("haystack components not available")
        return DocumentSplitter(
            split_by=split_by,
            split_length=split_length,
            split_overlap=split_overlap,
            **kwargs,
        )


class CustomComponent:
    @staticmethod
    def create(inputs: Dict[str, Type], outputs: Dict[str, Type]) -> Callable:
        def decorator(func: Callable) -> Any:
            if not HAYSTACK_AVAILABLE:
                raise ImportError("Haystack not available")
            wrapped = component(inputs=inputs, outputs=outputs)(func)
            return wrapped
        return decorator


class PipelineBuilder:
    def __init__(self):
        if not HAYSTACK_AVAILABLE:
            raise ImportError("Haystack not available")
        self._pipeline = Pipeline()
        self._components: Dict[str, Any] = {}

    def add_component(self, name: str, instance: Any) -> "PipelineBuilder":
        self._pipeline.add_component(name, instance)
        self._components[name] = instance
        logger.debug(f"Added component: {name} ({type(instance).__name__})")
        return self

    def connect(self, source: str, target: str) -> "PipelineBuilder":
        self._pipeline.connect(source, target)
        return self

    def add_rag_pipeline(
        self,
        embedder_name: str = "embedder",
        retriever_name: str = "retriever",
        prompt_builder_name: str = "prompt_builder",
        generator_name: str = "generator",
        embedder: Optional[Any] = None,
        retriever: Optional[Any] = None,
        prompt_builder: Optional[Any] = None,
        generator: Optional[Any] = None,
        prompt_template: Optional[str] = None,
    ) -> "PipelineBuilder":
        self.add_component(embedder_name, embedder or ComponentFactory.create_text_embedder())
        self.add_component(retriever_name, retriever or ComponentFactory.create_bm25_retriever(
            document_store=DocumentStoreFactory.create_in_memory()
        ))
        template = prompt_template or (
            "Answer based on the documents:\n"
            "{% for doc in documents %}\n"
            "  {{ doc.content }}\n"
            "{% endfor %}\n"
            "Question: {{ query }}\nAnswer:"
        )
        self.add_component(prompt_builder_name, ComponentFactory.create_prompt_builder(template=template))
        self.add_component(generator_name, generator or ComponentFactory.create_openai_generator())
        self.connect(f"{embedder_name}.embedding", f"{retriever_name}.query_embedding")
        self.connect(f"{retriever_name}.documents", f"{prompt_builder_name}.documents")
        self.connect(f"{prompt_builder_name}.prompt", f"{generator_name}.prompt")
        return self

    def build(self) -> Pipeline:
        logger.info(f"Pipeline built with {len(self._components)} components")
        return self._pipeline


class RAGPipeline:
    def __init__(self, document_store: Optional[Any] = None):
        self.document_store = document_store or DocumentStoreFactory.create_in_memory()
        self._pipeline: Optional[Pipeline] = None

    def build_retrieval_pipeline(
        self,
        embedder_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        generator_model: str = "gpt-4o",
        top_k: int = 5,
        prompt_template: Optional[str] = None,
    ) -> "RAGPipeline":
        builder = PipelineBuilder()
        template = prompt_template or (
            "Given these documents, answer the question.\n"
            "Documents:\n"
            "{% for doc in documents %}\n"
            "  {{ doc.content }}\n"
            "{% endfor %}\n"
            "Question: {{ query }}\n"
            "Answer:"
        )
        self._pipeline = (
            builder
            .add_component("embedder", ComponentFactory.create_text_embedder(model=embedder_model))
            .add_component("retriever", ComponentFactory.create_embedding_retriever(
                document_store=self.document_store, top_k=top_k
            ))
            .add_component("prompt_builder", ComponentFactory.create_prompt_builder(template=template))
            .add_component("generator", ComponentFactory.create_openai_generator(model=generator_model))
            .connect("embedder.embedding", "retriever.query_embedding")
            .connect("retriever.documents", "prompt_builder.documents")
            .connect("prompt_builder.prompt", "generator.prompt")
            .build()
        )
        return self

    async def arun(self, query: str, **kwargs: Any) -> PipelineRunResult:
        if not self._pipeline:
            raise RuntimeError("Pipeline not built. Call build_retrieval_pipeline first.")
        try:
            import time
            start = time.time()
            result = await self._pipeline.run_async({"embedder": {"text": query}, "prompt_builder": {"query": query}})
            duration = (time.time() - start) * 1000
            return PipelineRunResult(
                outputs=result,
                component_name="rag_pipeline",
                duration_ms=duration,
            )
        except Exception as e:
            logger.error(f"RAG pipeline async run failed: {e}")
            return PipelineRunResult(outputs={}, error=str(e))

    def run(self, query: str, **kwargs: Any) -> PipelineRunResult:
        if not self._pipeline:
            raise RuntimeError("Pipeline not built. Call build_retrieval_pipeline first.")
        try:
            import time
            start = time.time()
            result = self._pipeline.run({"embedder": {"text": query}, "prompt_builder": {"query": query}})
            duration = (time.time() - start) * 1000
            return PipelineRunResult(
                outputs=result,
                component_name="rag_pipeline",
                duration_ms=duration,
            )
        except Exception as e:
            logger.error(f"RAG pipeline run failed: {e}")
            return PipelineRunResult(outputs={}, error=str(e))


class HaystackIntegration:
    def __init__(self):
        self.document_stores = DocumentStoreFactory()
        self.components = ComponentFactory()
        self.custom_component = CustomComponent()
        self.pipeline_builder = PipelineBuilder
        self.rag = RAGPipeline

    def check_availability(self) -> Dict[str, bool]:
        return {
            "core": HAYSTACK_AVAILABLE,
            "components": HAYSTACK_COMPONENTS_AVAILABLE,
            "in_memory": HAYSTACK_IN_MEMORY,
            "chroma": HAYSTACK_CHROMA_AVAILABLE,
            "qdrant": HAYSTACK_QDRANT_AVAILABLE,
        }

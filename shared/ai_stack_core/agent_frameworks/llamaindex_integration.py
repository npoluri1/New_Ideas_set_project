import asyncio
import logging
import os
from pathlib import Path
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional, Sequence, Type, Union

logger = logging.getLogger(__name__)

try:
    from llama_index.core import (
        VectorStoreIndex, SummaryIndex, SimpleDirectoryReader,
        Document as LlamaDocument, Settings, StorageContext,
        load_index_from_storage, load_indices_from_storage,
        ServiceContext, PromptTemplate
    )
    from llama_index.core.schema import NodeWithScore, TextNode, NodeRelationship, RelatedNodeInfo
    from llama_index.core.node_parser import SentenceSplitter, TokenTextSplitter, HierarchicalNodeParser
    from llama_index.core.ingestion import IngestionPipeline, IngestionCache
    from llama_index.core.extractors import (
        TitleExtractor, QuestionsAnsweredExtractor, SummaryExtractor
    )
    from llama_index.core.query_engine import RetrieverQueryEngine, RouterQueryEngine
    from llama_index.core.chat_engine import SimpleChatEngine, CondenseQuestionChatEngine, ContextChatEngine
    from llama_index.core.memory import ChatMemoryBuffer
    from llama_index.core.tools import QueryEngineTool, ToolMetadata, FunctionTool
    from llama_index.core.agent import ReActAgent, AgentRunner, WorkerAgent
    from llama_index.core.agent.types import Task
    from llama_index.core.callbacks import CallbackManager
    from llama_index.core.storage.chat_store import SimpleChatStore
    from llama_index.core.postprocessor import SimilarityPostprocessor, MetadataReplacementPostProcessor
    LLAMAINDEX_AVAILABLE = True
    logger.debug("LlamaIndex core imports successful")
except ImportError as e:
    LLAMAINDEX_AVAILABLE = False
    logger.warning(f"LlamaIndex not available: {e}")

try:
    from llama_index.embeddings.openai import OpenAIEmbedding
    from llama_index.llms.openai import OpenAI as LlamaOpenAI
    LLAMAINDEX_OPENAI_AVAILABLE = True
except ImportError:
    LLAMAINDEX_OPENAI_AVAILABLE = False

try:
    from llama_index.vector_stores.chroma import ChromaVectorStore
    from llama_index.vector_stores.qdrant import QdrantVectorStore
    from llama_index.vector_stores.faiss import FaissVectorStore
    LLAMAINDEX_VECTOR_STORES_AVAILABLE = True
except ImportError:
    LLAMAINDEX_VECTOR_STORES_AVAILABLE = False

try:
    import chromadb
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False


class SettingsConfig:
    @staticmethod
    def configure(
        llm: Optional[Any] = None,
        embed_model: Optional[Any] = None,
        chunk_size: int = 1024,
        chunk_overlap: int = 200,
        num_output: int = 512,
        **kwargs: Any,
    ):
        Settings.chunk_size = chunk_size
        Settings.chunk_overlap = chunk_overlap
        Settings.num_output = num_output
        if llm:
            Settings.llm = llm
        if embed_model:
            Settings.embed_model = embed_model
        for k, v in kwargs.items():
            setattr(Settings, k, v)

    @staticmethod
    def configure_openai(
        model: str = "gpt-4o",
        embedding_model: str = "text-embedding-3-small",
        temperature: float = 0.7,
        api_key: Optional[str] = None,
    ):
        if not LLAMAINDEX_OPENAI_AVAILABLE:
            raise ImportError("llama-index-llms-openai not installed")
        llm = LlamaOpenAI(
            model=model,
            temperature=temperature,
            api_key=api_key or os.getenv("OPENAI_API_KEY"),
        )
        embed = OpenAIEmbedding(
            model=embedding_model,
            api_key=api_key or os.getenv("OPENAI_API_KEY"),
        )
        Settings.llm = llm
        Settings.embed_model = embed


class DocumentManager:
    @staticmethod
    def create_document(text: str, metadata: Optional[Dict[str, Any]] = None, **kwargs: Any) -> LlamaDocument:
        return LlamaDocument(text=text, metadata=metadata or {}, **kwargs)

    @staticmethod
    def create_documents_from_files(directory: Union[str, Path], recursive: bool = True, **kwargs: Any) -> List[LlamaDocument]:
        reader = SimpleDirectoryReader(
            input_dir=str(directory),
            recursive=recursive,
            **kwargs,
        )
        return reader.load_data()

    @staticmethod
    def create_text_nodes(texts: List[str], metadata: Optional[List[Dict]] = None) -> List[TextNode]:
        return [
            TextNode(text=t, metadata=metadata[i] if metadata and i < len(metadata) else {})
            for i, t in enumerate(texts)
        ]


class NodeParserFactory:
    @staticmethod
    def create_sentence_splitter(
        chunk_size: int = 1024,
        chunk_overlap: int = 200,
        **kwargs: Any,
    ) -> SentenceSplitter:
        return SentenceSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap, **kwargs)

    @staticmethod
    def create_token_splitter(
        chunk_size: int = 512,
        chunk_overlap: int = 64,
        **kwargs: Any,
    ) -> TokenTextSplitter:
        return TokenTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap, **kwargs)

    @staticmethod
    def create_hierarchical_parser(
        chunk_sizes: Optional[List[int]] = None,
        **kwargs: Any,
    ) -> HierarchicalNodeParser:
        return HierarchicalNodeParser(
            chunk_sizes=chunk_sizes or [2048, 512, 128],
            **kwargs,
        )


class IndexFactory:
    @staticmethod
    def create_vector_index(
        documents: Optional[List[LlamaDocument]] = None,
        nodes: Optional[List[TextNode]] = None,
        storage_context: Optional[Any] = None,
        **kwargs: Any,
    ) -> VectorStoreIndex:
        if nodes:
            return VectorStoreIndex(nodes=nodes, storage_context=storage_context, **kwargs)
        return VectorStoreIndex.from_documents(documents or [], storage_context=storage_context, **kwargs)

    @staticmethod
    def create_summary_index(
        documents: Optional[List[LlamaDocument]] = None,
        **kwargs: Any,
    ) -> SummaryIndex:
        return SummaryIndex.from_documents(documents or [], **kwargs)

    @staticmethod
    def from_chroma(
        collection_name: str,
        persist_path: str = "./data/chroma",
        **kwargs: Any,
    ) -> VectorStoreIndex:
        if not CHROMADB_AVAILABLE:
            raise ImportError("chromadb not available")
        db = chromadb.PersistentClient(path=persist_path)
        chroma_collection = db.get_or_create_collection(collection_name)
        vector_store = ChromaVectorStore(chroma_collection=chroma_collection)
        storage_context = StorageContext.from_defaults(vector_store=vector_store)
        return VectorStoreIndex.from_vector_store(
            vector_store=vector_store,
            storage_context=storage_context,
            **kwargs,
        )

    @staticmethod
    def from_qdrant(
        collection_name: str,
        url: Optional[str] = None,
        **kwargs: Any,
    ) -> VectorStoreIndex:
        if not LLAMAINDEX_VECTOR_STORES_AVAILABLE:
            raise ImportError("llama-index-vector-stores not available")
        vector_store = QdrantVectorStore(
            collection_name=collection_name,
            url=url or os.getenv("QDRANT_URL", "http://localhost:6333"),
        )
        storage_context = StorageContext.from_defaults(vector_store=vector_store)
        return VectorStoreIndex.from_vector_store(
            vector_store=vector_store,
            storage_context=storage_context,
            **kwargs,
        )


class QueryEngineFactory:
    @staticmethod
    def create_retriever_engine(
        index: VectorStoreIndex,
        similarity_top_k: int = 3,
        **kwargs: Any,
    ) -> RetrieverQueryEngine:
        retriever = index.as_retriever(similarity_top_k=similarity_top_k)
        return RetrieverQueryEngine.from_args(retriever=retriever, **kwargs)

    @staticmethod
    def create_router_engine(
        engines: List[Tuple[str, str, RetrieverQueryEngine]],
        **kwargs: Any,
    ) -> RouterQueryEngine:
        tools = [
            QueryEngineTool(
                query_engine=engine,
                metadata=ToolMetadata(name=name, description=desc),
            )
            for name, desc, engine in engines
        ]
        return RouterQueryEngine.from_defaults(query_engine_tools=tools, **kwargs)


class ChatEngineFactory:
    @staticmethod
    def create_simple_chat_engine(
        llm: Optional[Any] = None,
        memory: Optional[Any] = None,
        **kwargs: Any,
    ) -> SimpleChatEngine:
        return SimpleChatEngine.from_defaults(llm=llm or Settings.llm, memory=memory, **kwargs)

    @staticmethod
    def create_context_chat_engine(
        index: VectorStoreIndex,
        similarity_top_k: int = 3,
        **kwargs: Any,
    ) -> ContextChatEngine:
        retriever = index.as_retriever(similarity_top_k=similarity_top_k)
        return ContextChatEngine.from_defaults(retriever=retriever, llm=Settings.llm, **kwargs)

    @staticmethod
    def create_condense_question_engine(
        index: VectorStoreIndex,
        **kwargs: Any,
    ) -> CondenseQuestionChatEngine:
        return CondenseQuestionChatEngine.from_defaults(
            retriever=index.as_retriever(),
            llm=Settings.llm,
            **kwargs,
        )


class AgentFactory:
    @staticmethod
    def create_react_agent(
        tools: List[Any],
        llm: Optional[Any] = None,
        max_iterations: int = 10,
        verbose: bool = False,
        **kwargs: Any,
    ) -> ReActAgent:
        if not LLAMAINDEX_AVAILABLE:
            raise ImportError("LlamaIndex not available")
        return ReActAgent.from_tools(
            tools=tools,
            llm=llm or Settings.llm,
            max_iterations=max_iterations,
            verbose=verbose,
            **kwargs,
        )

    @staticmethod
    def create_simple_agent(
        tools: List[Any],
        llm: Optional[Any] = None,
        **kwargs: Any,
    ) -> AgentRunner:
        from llama_index.core.agent import AgentRunner
        return AgentRunner.from_tools(
            tools=tools,
            llm=llm or Settings.llm,
            **kwargs,
        )


class ToolFactory:
    @staticmethod
    def create_query_tool(
        query_engine: Any,
        name: str,
        description: str,
    ) -> QueryEngineTool:
        return QueryEngineTool(
            query_engine=query_engine,
            metadata=ToolMetadata(name=name, description=description),
        )

    @staticmethod
    def create_function_tool(
        fn: Callable,
        name: str,
        description: str,
    ) -> FunctionTool:
        return FunctionTool.from_defaults(fn=fn, name=name, description=description)


class IngestionPipelineFactory:
    @staticmethod
    def create_pipeline(
        transformations: Optional[List[Any]] = None,
        cache: Optional[Any] = None,
        **kwargs: Any,
    ) -> IngestionPipeline:
        return IngestionPipeline(
            transformations=transformations or [],
            cache=cache,
            **kwargs,
        )

    @staticmethod
    def create_default_pipeline(
        chunk_size: int = 1024,
        chunk_overlap: int = 200,
        embed_model: Optional[Any] = None,
    ) -> IngestionPipeline:
        transformations = [
            SentenceSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap),
            TitleExtractor(),
            SummaryExtractor(),
        ]
        if embed_model:
            transformations.append(embed_model)
        return IngestionPipeline(transformations=transformations)

    @staticmethod
    async def arun_pipeline(
        pipeline: IngestionPipeline,
        documents: List[LlamaDocument],
        **kwargs: Any,
    ) -> List[TextNode]:
        try:
            nodes = await pipeline.arun(documents=documents, **kwargs)
            logger.info(f"Ingestion pipeline processed {len(documents)} docs into {len(nodes)} nodes")
            return nodes
        except Exception as e:
            logger.error(f"Ingestion pipeline failed: {e}")
            raise


class LlamaIndexIntegration:
    def __init__(self):
        self.settings = SettingsConfig()
        self.documents = DocumentManager()
        self.node_parsers = NodeParserFactory()
        self.indices = IndexFactory()
        self.query_engine = QueryEngineFactory()
        self.chat_engine = ChatEngineFactory()
        self.agent = AgentFactory()
        self.tools = ToolFactory()
        self.ingestion = IngestionPipelineFactory()

    def check_availability(self) -> Dict[str, bool]:
        return {
            "core": LLAMAINDEX_AVAILABLE,
            "openai": LLAMAINDEX_OPENAI_AVAILABLE,
            "vector_stores": LLAMAINDEX_VECTOR_STORES_AVAILABLE,
            "chromadb": CHROMADB_AVAILABLE,
        }

    async def run_query(
        self,
        index: VectorStoreIndex,
        query: str,
        similarity_top_k: int = 3,
    ) -> str:
        engine = self.query_engine.create_retriever_engine(
            index=index, similarity_top_k=similarity_top_k
        )
        try:
            response = await engine.aquery(query)
            return str(response)
        except Exception as e:
            logger.error(f"Query failed: {e}")
            raise

    async def run_chat(
        self,
        index: VectorStoreIndex,
        message: str,
        chat_history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        engine = self.chat_engine.create_context_chat_engine(index=index)
        response = await engine.achat(message)
        return str(response)

    async def run_agent_task(
        self,
        agent: ReActAgent,
        task: str,
    ) -> str:
        try:
            response = await agent.achat(task)
            return str(response)
        except Exception as e:
            logger.error(f"Agent task failed: {e}")
            raise

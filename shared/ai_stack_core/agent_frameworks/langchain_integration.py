import asyncio
import logging
import os
from pathlib import Path
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional, Sequence, Type, Union

logger = logging.getLogger(__name__)

try:
    from langchain.schema import BaseMessage, HumanMessage, SystemMessage, AIMessage, FunctionMessage
    from langchain.schema.output import LLMResult
    from langchain.schema.runnable import Runnable, RunnablePassthrough, RunnableLambda, RunnableSequence
    from langchain.schema.document import Document
    from langchain.prompts import ChatPromptTemplate, PromptTemplate, MessagesPlaceholder
    from langchain.callbacks.base import BaseCallbackHandler
    from langchain.callbacks.manager import CallbackManager
    from langchain.memory import ConversationBufferMemory, ConversationSummaryMemory, VectorStoreRetrieverMemory
    from langchain.memory.chat_message_histories import FileChatMessageHistory
    from langchain.text_splitter import RecursiveCharacterTextSplitter, CharacterTextSplitter, TokenTextSplitter
    from langchain.docstore.document import Document as LangchainDocument
    LANGCHAIN_AVAILABLE = True
    logger.debug("LangChain core imports successful")
except ImportError as e:
    LANGCHAIN_AVAILABLE = False
    logger.warning(f"LangChain core not available: {e}")

try:
    from langchain_openai import ChatOpenAI, OpenAIEmbeddings
    LANGCHAIN_OPENAI_AVAILABLE = True
except ImportError:
    LANGCHAIN_OPENAI_AVAILABLE = False

try:
    from langchain_anthropic import ChatAnthropic
    LANGCHAIN_ANTHROPIC_AVAILABLE = True
except ImportError:
    LANGCHAIN_ANTHROPIC_AVAILABLE = False

try:
    from langchain_community.document_loaders import (
        TextLoader, PDFLoader, CSVLoader, JSONLoader,
        UnstructuredMarkdownLoader, UnstructuredHTMLLoader,
        DirectoryLoader, GitLoader
    )
    from langchain_community.vectorstores import Chroma, FAISS, Qdrant
    from langchain_community.embeddings import HuggingFaceEmbeddings
    LANGCHAIN_COMMUNITY_AVAILABLE = True
except ImportError:
    LANGCHAIN_COMMUNITY_AVAILABLE = False

try:
    from langchain.agents import AgentExecutor, create_react_agent, create_openai_tools_agent
    from langchain.agents.format_scratchpad import format_to_openai_tool_messages
    from langchain.agents.output_parsers import OpenAIFunctionsAgentOutputParser
    from langchain.tools import Tool, StructuredTool, tool
    from langchain.tools.base import BaseTool
    from langchain.chains import RetrievalQA, LLMChain
    from langchain.chains.combine_documents import create_stuff_documents_chain
    from langchain.chains.retrieval import create_retrieval_chain
    from langchain.chains.history_aware_retriever import create_history_aware_retriever
    LANGCHAIN_AGENTS_AVAILABLE = True
except ImportError:
    LANGCHAIN_AGENTS_AVAILABLE = False


class LLMFactory:
    @staticmethod
    def create_chat_openai(
        model: str = "gpt-4o",
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        streaming: bool = False,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        callbacks: Optional[List[BaseCallbackHandler]] = None,
        **kwargs: Any,
    ):
        if not LANGCHAIN_OPENAI_AVAILABLE:
            raise ImportError("langchain-openai is not installed")
        return ChatOpenAI(
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            streaming=streaming,
            api_key=api_key or os.getenv("OPENAI_API_KEY"),
            base_url=base_url or os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
            callbacks=callbacks,
            **kwargs,
        )

    @staticmethod
    def create_chat_anthropic(
        model: str = "claude-sonnet-4-20250514",
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        streaming: bool = False,
        api_key: Optional[str] = None,
        **kwargs: Any,
    ):
        if not LANGCHAIN_ANTHROPIC_AVAILABLE:
            raise ImportError("langchain-anthropic is not installed")
        return ChatAnthropic(
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
            streaming=streaming,
            api_key=api_key or os.getenv("ANTHROPIC_API_KEY"),
            **kwargs,
        )

    @staticmethod
    def create_hf_embeddings(model_name: str = "sentence-transformers/all-MiniLM-L6-v2", **kwargs: Any):
        if not LANGCHAIN_COMMUNITY_AVAILABLE:
            raise ImportError("langchain-community is not installed")
        return HuggingFaceEmbeddings(model_name=model_name, **kwargs)

    @staticmethod
    def create_openai_embeddings(model: str = "text-embedding-3-small", **kwargs: Any):
        if not LANGCHAIN_OPENAI_AVAILABLE:
            raise ImportError("langchain-openai is not installed")
        return OpenAIEmbeddings(model=model, **kwargs)


class DocumentLoaderFactory:
    @staticmethod
    def create_text_loader(file_path: Union[str, Path]) -> Any:
        if not LANGCHAIN_COMMUNITY_AVAILABLE:
            raise ImportError("langchain-community is not installed")
        return TextLoader(str(file_path))

    @staticmethod
    def create_pdf_loader(file_path: Union[str, Path]) -> Any:
        if not LANGCHAIN_COMMUNITY_AVAILABLE:
            raise ImportError("langchain-community is not installed")
        return PDFLoader(str(file_path))

    @staticmethod
    def create_csv_loader(file_path: Union[str, Path], **kwargs: Any) -> Any:
        if not LANGCHAIN_COMMUNITY_AVAILABLE:
            raise ImportError("langchain-community is not installed")
        return CSVLoader(str(file_path), **kwargs)

    @staticmethod
    def create_directory_loader(path: Union[str, Path], glob: str = "**/*.txt", **kwargs: Any) -> Any:
        if not LANGCHAIN_COMMUNITY_AVAILABLE:
            raise ImportError("langchain-community is not installed")
        return DirectoryLoader(str(path), glob=glob, **kwargs)

    @staticmethod
    def load_documents(loader: Any) -> List[Document]:
        try:
            docs = loader.load()
            logger.info(f"Loaded {len(docs)} documents")
            return docs
        except Exception as e:
            logger.error(f"Failed to load documents: {e}")
            raise

    @staticmethod
    def lazy_load_documents(loader: Any) -> Any:
        return loader.lazy_load()


class TextSplitterFactory:
    @staticmethod
    def create_recursive_splitter(
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        separators: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> RecursiveCharacterTextSplitter:
        return RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=separators or ["\n\n", "\n", ". ", " ", ""],
            **kwargs,
        )

    @staticmethod
    def create_token_splitter(
        chunk_size: int = 512,
        chunk_overlap: int = 64,
        **kwargs: Any,
    ) -> TokenTextSplitter:
        return TokenTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap, **kwargs)

    @staticmethod
    def split_documents(splitter: Any, documents: List[Document]) -> List[Document]:
        chunks = splitter.split_documents(documents)
        logger.info(f"Split {len(documents)} docs into {len(chunks)} chunks")
        return chunks


class ToolFactory:
    @staticmethod
    def create_tool(
        name: str,
        func: Callable,
        description: str = "",
        **kwargs: Any,
    ) -> Tool:
        return Tool(name=name, func=func, description=description, **kwargs)

    @staticmethod
    def create_structured_tool(
        name: str,
        func: Callable,
        args_schema: Type,
        description: str = "",
        **kwargs: Any,
    ) -> StructuredTool:
        return StructuredTool.from_function(
            func=func,
            name=name,
            description=description,
            args_schema=args_schema,
            **kwargs,
        )

    @staticmethod
    def tool_decorator(*args: Any, **kwargs: Any):
        return tool(*args, **kwargs)


class VectorStoreFactory:
    @staticmethod
    def create_chroma(
        embedding_function: Any,
        collection_name: str = "default",
        persist_directory: Optional[str] = None,
        **kwargs: Any,
    ) -> Any:
        if not LANGCHAIN_COMMUNITY_AVAILABLE:
            raise ImportError("langchain-community is not installed")
        return Chroma(
            collection_name=collection_name,
            embedding_function=embedding_function,
            persist_directory=persist_directory,
            **kwargs,
        )

    @staticmethod
    def create_faiss(
        embedding_function: Any,
        **kwargs: Any,
    ) -> Any:
        if not LANGCHAIN_COMMUNITY_AVAILABLE:
            raise ImportError("langchain-community is not installed")
        return FAISS(embedding_function=embedding_function, **kwargs)

    @staticmethod
    def from_documents_faiss(documents: List[Document], embedding: Any) -> Any:
        if not LANGCHAIN_COMMUNITY_AVAILABLE:
            raise ImportError("langchain-community is not installed")
        return FAISS.from_documents(documents, embedding)

    @staticmethod
    def create_qdrant(
        embedding_function: Any,
        url: Optional[str] = None,
        collection_name: str = "default",
        **kwargs: Any,
    ) -> Any:
        if not LANGCHAIN_COMMUNITY_AVAILABLE:
            raise ImportError("langchain-community is not installed")
        return Qdrant(
            url=url or os.getenv("QDRANT_URL", "http://localhost:6333"),
            collection_name=collection_name,
            embeddings=embedding_function,
            **kwargs,
        )


class ConversationMemoryFactory:
    @staticmethod
    def create_buffer_memory(
        memory_key: str = "chat_history",
        return_messages: bool = True,
        max_token_limit: Optional[int] = None,
        **kwargs: Any,
    ) -> ConversationBufferMemory:
        return ConversationBufferMemory(
            memory_key=memory_key,
            return_messages=return_messages,
            max_token_limit=max_token_limit,
            **kwargs,
        )

    @staticmethod
    def create_summary_memory(
        llm: Any,
        memory_key: str = "chat_history",
        max_token_limit: int = 2000,
        **kwargs: Any,
    ) -> ConversationSummaryMemory:
        return ConversationSummaryMemory(
            llm=llm,
            memory_key=memory_key,
            return_messages=True,
            max_token_limit=max_token_limit,
            **kwargs,
        )


class ChainFactory:
    @staticmethod
    def create_llm_chain(
        llm: Any,
        prompt: ChatPromptTemplate,
        **kwargs: Any,
    ) -> Any:
        if not LANGCHAIN_AGENTS_AVAILABLE:
            raise ImportError("langchain agents module not available")
        return LLMChain(llm=llm, prompt=prompt, **kwargs)

    @staticmethod
    def create_retrieval_qa(
        llm: Any,
        retriever: Any,
        prompt: Optional[ChatPromptTemplate] = None,
        **kwargs: Any,
    ) -> Any:
        if not LANGCHAIN_AGENTS_AVAILABLE:
            raise ImportError("langchain agents module not available")

        combine_docs_chain = create_stuff_documents_chain(llm, prompt) if prompt else None
        return create_retrieval_chain(
            retriever=retriever,
            combine_docs_chain=combine_docs_chain,
            **kwargs,
        )

    @staticmethod
    def create_retrieval_qa_with_history(
        llm: Any,
        retriever: Any,
        system_prompt: str = "Answer based on context.",
        **kwargs: Any,
    ) -> Any:
        if not LANGCHAIN_AGENTS_AVAILABLE:
            raise ImportError("langchain agents module not available")

        contextualize_q_prompt = ChatPromptTemplate.from_messages([
            ("system", "Given chat history and latest question, rephrase standalone question."),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
        ])
        history_aware_retriever = create_history_aware_retriever(llm, retriever, contextualize_q_prompt)

        qa_prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
        ])
        combine_docs_chain = create_stuff_documents_chain(llm, qa_prompt)
        return create_retrieval_chain(
            retriever=history_aware_retriever,
            combine_docs_chain=combine_docs_chain,
            **kwargs,
        )


class AgentFactory:
    @staticmethod
    def create_react_agent(
        llm: Any,
        tools: List[BaseTool],
        system_prompt: str = "You are a helpful assistant.",
        **kwargs: Any,
    ) -> AgentExecutor:
        if not LANGCHAIN_AGENTS_AVAILABLE:
            raise ImportError("langchain agents module not available")
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder(variable_name="chat_history", optional=True),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ])
        agent = create_react_agent(llm, tools, prompt)
        return AgentExecutor(agent=agent, tools=tools, **kwargs)

    @staticmethod
    def create_openai_tools_agent(
        llm: Any,
        tools: List[BaseTool],
        system_prompt: str = "You are a helpful assistant.",
        **kwargs: Any,
    ) -> AgentExecutor:
        if not LANGCHAIN_AGENTS_AVAILABLE:
            raise ImportError("langchain agents module not available")
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder(variable_name="chat_history", optional=True),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ])
        agent = create_openai_tools_agent(llm, tools, prompt)
        return AgentExecutor(agent=agent, tools=tools, **kwargs)

    @staticmethod
    async def ainvoke_agent(
        agent_executor: AgentExecutor,
        input_text: str,
        config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        try:
            result = await agent_executor.ainvoke(
                {"input": input_text},
                config=config or {},
            )
            return result
        except Exception as e:
            logger.error(f"Agent async invocation failed: {e}")
            raise


class LCELChainBuilder:
    def __init__(self):
        self._steps: List[Any] = []
        self._chain: Optional[Runnable] = None

    def add_step(self, runnable: Runnable) -> "LCELChainBuilder":
        self._steps.append(runnable)
        return self

    def build(self) -> Runnable:
        if not self._steps:
            raise ValueError("No steps added to chain")
        if len(self._steps) == 1:
            self._chain = self._steps[0]
        else:
            self._chain = RunnableSequence(*self._steps)
        return self._chain

    @staticmethod
    def passthrough() -> RunnablePassthrough:
        return RunnablePassthrough()

    @staticmethod
    def lambda_func(func: Callable) -> RunnableLambda:
        return RunnableLambda(func)


class LangChainIntegration:
    def __init__(self):
        self.llm_factory = LLMFactory()
        self.document_loader = DocumentLoaderFactory()
        self.text_splitter = TextSplitterFactory()
        self.tool_factory = ToolFactory()
        self.vector_store = VectorStoreFactory()
        self.memory = ConversationMemoryFactory()
        self.chain = ChainFactory()
        self.agent = AgentFactory()
        self.lcel = LCELChainBuilder()

    def check_availability(self) -> Dict[str, bool]:
        return {
            "core": LANGCHAIN_AVAILABLE,
            "openai": LANGCHAIN_OPENAI_AVAILABLE,
            "anthropic": LANGCHAIN_ANTHROPIC_AVAILABLE,
            "community": LANGCHAIN_COMMUNITY_AVAILABLE,
            "agents": LANGCHAIN_AGENTS_AVAILABLE,
        }

    async def run_qa_pipeline(
        self,
        question: str,
        documents: List[Document],
        llm: Any,
        embedding: Any,
        chunk_size: int = 1000,
    ) -> Dict[str, Any]:
        splitter = self.text_splitter.create_recursive_splitter(chunk_size=chunk_size)
        chunks = splitter.split_documents(documents)
        vectorstore = self.vector_store.from_documents_faiss(chunks, embedding)
        retriever = vectorstore.as_retriever(search_kwargs={"k": 4})
        qa_chain = self.chain.create_retrieval_qa(llm, retriever)
        result = await qa_chain.ainvoke({"input": question})
        return {"result": result, "source_documents": chunks[:4]}

    async def run_agent_pipeline(
        self,
        prompt: str,
        llm: Any,
        tools: List[BaseTool],
        agent_type: str = "react",
        **kwargs: Any,
    ) -> Dict[str, Any]:
        if agent_type == "openai_tools":
            executor = self.agent.create_openai_tools_agent(llm, tools, **kwargs)
        else:
            executor = self.agent.create_react_agent(llm, tools, **kwargs)
        return await self.agent.ainvoke_agent(executor, prompt)

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence
from datetime import datetime
from pydantic import BaseModel, Field


class HealthStatus(BaseModel):
    status: str = "ok"
    version: str = "2.0.0"
    timestamp: str = ""
    technologies: Dict[str, Dict[str, Any]] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    status_code: int = 500


class PyTorchTrainRequest(BaseModel):
    model_architecture: str = "cnn"
    in_channels: int = 3
    num_classes: int = 10
    epochs: int = 10
    batch_size: int = 32
    learning_rate: float = 1e-3
    use_amp: bool = True
    data_path: Optional[str] = None


class PyTorchInferRequest(BaseModel):
    model_path: str
    input_data: List[List[float]]
    use_fp16: bool = False


class PyTorchExportRequest(BaseModel):
    model_path: str
    output_path: str
    input_shape: List[int]
    use_fp16: bool = False


class TensorFlowTrainRequest(BaseModel):
    model_architecture: str = "mlp"
    input_dim: int = 784
    num_classes: int = 10
    epochs: int = 10
    batch_size: int = 32
    learning_rate: float = 1e-3


class TensorFlowInferRequest(BaseModel):
    model_path: str
    input_data: List[List[float]]


class JAXTrainRequest(BaseModel):
    input_dim: int = 784
    hidden_dims: List[int] = Field(default_factory=lambda: [64, 32])
    output_dim: int = 10
    epochs: int = 10
    batch_size: int = 32
    learning_rate: float = 1e-3


class JAXInferRequest(BaseModel):
    params: Dict[str, Any]
    input_data: List[List[float]]


class KerasTrainRequest(BaseModel):
    input_dim: int = 784
    hidden_units: List[int] = Field(default_factory=lambda: [128, 64])
    num_classes: int = 10
    epochs: int = 10
    batch_size: int = 32
    learning_rate: float = 1e-3


class KerasInferRequest(BaseModel):
    model_path: str
    input_data: List[List[float]]


class ONNXInferRequest(BaseModel):
    model_path: str
    inputs: Dict[str, List[List[float]]]


class ONNXOptimizeRequest(BaseModel):
    model_path: str
    output_path: str
    quant_type: str = "fp16"


class DeepLearningResponse(BaseModel):
    framework: str
    action: str
    success: bool
    result: Dict[str, Any]
    duration_ms: float
    error: Optional[str] = None


class FrameworksResponse(BaseModel):
    frameworks: Dict[str, bool]
    device_info: Dict[str, Any]


class ChatMessage(BaseModel):
    role: str
    content: Optional[str] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    tool_call_id: Optional[str] = None
    name: Optional[str] = None


class ChatRequest(BaseModel):
    provider: str = "openai"
    model: Optional[str] = None
    messages: List[ChatMessage]
    system: Optional[str] = None
    temperature: float = 0.7
    max_tokens: Optional[int] = None
    tools: Optional[List[Dict[str, Any]]] = None
    response_format: Optional[Dict[str, Any]] = None
    stream: bool = False


class EmbeddingRequest(BaseModel):
    provider: str = "openai"
    model: Optional[str] = None
    input: List[str]


class AnalyzeRequest(BaseModel):
    provider: str = "openai"
    model: Optional[str] = None
    image_url: str
    prompt: Optional[str] = None


class ToolCallRequest(BaseModel):
    provider: str = "openai"
    model: Optional[str] = None
    messages: List[ChatMessage]
    tools: List[Dict[str, Any]]


class LLMResponse(BaseModel):
    provider: str
    model: str
    content: Optional[str] = None
    finish_reason: Optional[str] = None
    usage: Optional[Dict[str, Any]] = None
    latency_ms: float
    error: Optional[str] = None


class EmbeddingResponse(BaseModel):
    provider: str
    model: str
    embeddings: List[List[float]]
    usage: Optional[Dict[str, Any]] = None
    latency_ms: float


class ProvidersResponse(BaseModel):
    providers: Dict[str, bool]


class ModelsResponse(BaseModel):
    provider: str
    models: List[Dict[str, Any]]


class CreateCollectionRequest(BaseModel):
    name: str
    dimension: int = 768
    metadata: Optional[Dict[str, Any]] = None


class UpsertVectorsRequest(BaseModel):
    collection: str
    vectors: List[List[float]]
    ids: Optional[List[str]] = None
    payloads: Optional[List[Dict[str, Any]]] = None


class SearchVectorsRequest(BaseModel):
    collection: str
    query_vector: List[float]
    top_k: int = 10
    filter: Optional[Dict[str, Any]] = None


class VectorStoreResponse(BaseModel):
    store: str
    action: str
    success: bool
    result: Any = None
    duration_ms: float
    error: Optional[str] = None


class VectorStoresResponse(BaseModel):
    stores: Dict[str, bool]


class CollectionsResponse(BaseModel):
    store: str
    collections: List[str]


class LangChainChainRequest(BaseModel):
    model: str = "gpt-4o"
    prompt: str
    temperature: float = 0.7
    max_tokens: Optional[int] = None


class LangChainAgentRequest(BaseModel):
    model: str = "gpt-4o"
    prompt: str
    tools: List[Dict[str, Any]] = Field(default_factory=list)
    temperature: float = 0.7


class LangGraphRunRequest(BaseModel):
    graph_config: Dict[str, Any]
    input_data: Dict[str, Any]


class LangGraphStreamRequest(BaseModel):
    graph_config: Dict[str, Any]
    input_data: Dict[str, Any]


class LlamaIndexQueryRequest(BaseModel):
    query: str
    index_path: Optional[str] = None
    top_k: int = 5


class LlamaIndexChatRequest(BaseModel):
    message: str
    chat_history: Optional[List[ChatMessage]] = None


class HaystackPipelineRequest(BaseModel):
    pipeline_config: Dict[str, Any]
    query: str


class AutoGenChatRequest(BaseModel):
    message: str
    agent_config: Optional[Dict[str, Any]] = None


class CrewAICrewRequest(BaseModel):
    agents: List[Dict[str, Any]]
    tasks: List[Dict[str, Any]]
    process: str = "sequential"


class PydanticAIAgentRequest(BaseModel):
    system_prompt: str
    user_message: str
    model: str = "gpt-4o"
    result_type: Optional[str] = None


class SemanticKernelInvokeRequest(BaseModel):
    plugin: str
    function: str
    arguments: Dict[str, Any]


class AgentResponse(BaseModel):
    framework: str
    action: str
    success: bool
    result: Any = None
    duration_ms: float
    error: Optional[str] = None


class AgentsResponse(BaseModel):
    frameworks: Dict[str, bool]


class MLflowExperimentRequest(BaseModel):
    experiment_name: str
    artifact_location: Optional[str] = None
    tags: Dict[str, str] = Field(default_factory=dict)


class MLflowRunRequest(BaseModel):
    experiment_name: str
    run_name: Optional[str] = None
    params: Dict[str, Any] = Field(default_factory=dict)
    metrics: Dict[str, float] = Field(default_factory=dict)
    tags: Dict[str, str] = Field(default_factory=dict)


class WandbRunRequest(BaseModel):
    project: str
    run_name: Optional[str] = None
    config: Dict[str, Any] = Field(default_factory=dict)
    metrics: Dict[str, float] = Field(default_factory=dict)


class KubeflowPipelineRequest(BaseModel):
    pipeline_name: str
    pipeline_func: Optional[str] = None
    arguments: Dict[str, Any] = Field(default_factory=dict)


class SageMakerTrainRequest(BaseModel):
    role_arn: Optional[str] = None
    entry_point: str
    source_dir: str
    instance_type: str = "ml.m5.large"
    instance_count: int = 1
    hyperparameters: Dict[str, Any] = Field(default_factory=dict)
    framework: str = "pytorch"


class AzureMLTrainRequest(BaseModel):
    experiment_name: str
    script: str
    compute_target: Optional[str] = None
    arguments: List[str] = Field(default_factory=list)
    environment_name: Optional[str] = None


class VertexAIPipelineRequest(BaseModel):
    pipeline_name: str
    parameters: Dict[str, Any] = Field(default_factory=dict)
    location: Optional[str] = None


class MLOpsResponse(BaseModel):
    tool: str
    action: str
    success: bool
    result: Any = None
    duration_ms: float
    error: Optional[str] = None


class MLOpsToolsResponse(BaseModel):
    tools: Dict[str, bool]


class SparkTransformRequest(BaseModel):
    query: str
    output_path: Optional[str] = None
    output_format: str = "parquet"


class SparkStreamRequest(BaseModel):
    source_path: str
    sink_path: str
    format: str = "parquet"


class KafkaProduceRequest(BaseModel):
    topic: str
    message: Any
    key: Optional[str] = None
    headers: Optional[Dict[str, str]] = None


class KafkaConsumeRequest(BaseModel):
    topic: str
    group_id: str
    max_messages: int = 10
    timeout_ms: int = 5000


class DbtRunRequest(BaseModel):
    command: str = "run"
    models: Optional[List[str]] = None
    vars: Dict[str, Any] = Field(default_factory=dict)
    target: Optional[str] = None


class SnowflakeQueryRequest(BaseModel):
    query: str
    params: Optional[Dict[str, Any]] = None
    warehouse: Optional[str] = None


class DatabricksRunRequest(BaseModel):
    job_name: str
    task_key: Optional[str] = None
    notebook_path: Optional[str] = None
    parameters: Dict[str, Any] = Field(default_factory=dict)


class DataResponse(BaseModel):
    tool: str
    action: str
    success: bool
    result: Any = None
    duration_ms: float
    error: Optional[str] = None


class ArizeTraceRequest(BaseModel):
    model_id: str
    model_type: str = "llm"
    environment: str = "production"
    prediction_id: str
    features: Dict[str, Any] = Field(default_factory=dict)
    prediction: Optional[Any] = None
    actual: Optional[Any] = None
    tags: Dict[str, str] = Field(default_factory=dict)


class WhyLabsProfileRequest(BaseModel):
    dataset_id: Optional[str] = None
    data: List[Dict[str, Any]]
    schema_: Optional[Dict[str, Any]] = Field(default=None, alias="schema")


class EvidentlyReportRequest(BaseModel):
    report_type: str = "data_drift"
    reference_data: List[Dict[str, Any]]
    current_data: List[Dict[str, Any]]
    column_mapping: Optional[Dict[str, Any]] = None


class LangSmithTraceRequest(BaseModel):
    project: Optional[str] = None
    run_name: str
    run_type: str = "llm"
    inputs: Dict[str, Any] = Field(default_factory=dict)
    outputs: Optional[Dict[str, Any]] = None
    tags: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class PhoenixSessionRequest(BaseModel):
    session_name: str
    traces: List[Dict[str, Any]] = Field(default_factory=list)
    model_id: Optional[str] = None


class MonitoringResponse(BaseModel):
    tool: str
    action: str
    success: bool
    result: Any = None
    duration_ms: float
    error: Optional[str] = None


class VLLMCompleteRequest(BaseModel):
    model: str
    prompt: str
    max_tokens: int = 512
    temperature: float = 0.7
    top_p: float = 0.95
    top_k: int = 50
    stop: Optional[List[str]] = None
    stream: bool = False


class OllamaChatRequest(BaseModel):
    model: str
    messages: List[ChatMessage]
    temperature: float = 0.7
    stream: bool = False


class OllamaGenerateRequest(BaseModel):
    model: str
    prompt: str
    system: Optional[str] = None
    temperature: float = 0.7
    stream: bool = False
    options: Dict[str, Any] = Field(default_factory=dict)


class LlamaCppCompleteRequest(BaseModel):
    prompt: str
    max_tokens: int = 512
    temperature: float = 0.7
    top_p: float = 0.95
    stop: Optional[List[str]] = None
    stream: bool = False


class ONNXRuntimeInferRequest(BaseModel):
    model_path: str
    inputs: Dict[str, List[List[float]]]


class TensorRTInferRequest(BaseModel):
    engine_path: str
    inputs: Dict[str, List[List[float]]]
    use_fp16: bool = False


class InferenceResponse(BaseModel):
    engine: str
    action: str
    success: bool
    result: Any = None
    duration_ms: float
    error: Optional[str] = None


class BuildPipelineRequest(BaseModel):
    name: str
    steps: List[Dict[str, Any]]


class ExecutePipelineRequest(BaseModel):
    input_data: Optional[Any] = None


class PipelineStatusResponse(BaseModel):
    name: str
    status: str
    started_at: Optional[float] = None
    duration_ms: Optional[float] = None
    results: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class PipelinesListResponse(BaseModel):
    pipelines: List[Dict[str, Any]]


class TechnologyInfoResponse(BaseModel):
    name: str
    category: str
    version: str
    description: str
    status: str = "inactive"
    latency_ms: float = 0.0
    error: Optional[str] = None


class TechnologyListResponse(BaseModel):
    technologies: List[TechnologyInfoResponse]
    count: int

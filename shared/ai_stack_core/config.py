import os
from dataclasses import dataclass, field
from typing import Optional
from pathlib import Path


@dataclass
class LLMConfig:
    openai_api_key: Optional[str] = field(default_factory=lambda: os.getenv("OPENAI_API_KEY"))
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o"

    anthropic_api_key: Optional[str] = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY"))
    anthropic_base_url: str = "https://api.anthropic.com/v1"
    anthropic_model: str = "claude-opus-4-20250514"

    gemini_api_key: Optional[str] = field(default_factory=lambda: os.getenv("GEMINI_API_KEY"))
    gemini_model: str = "gemini-2.5-pro-exp-03-25"

    llama_endpoint: Optional[str] = field(default_factory=lambda: os.getenv("LLAMA_ENDPOINT", "http://localhost:8080"))
    llama_model: str = "meta-llama/Llama-4-Maverick-17B-128E"

    mistral_api_key: Optional[str] = field(default_factory=lambda: os.getenv("MISTRAL_API_KEY"))
    mistral_model: str = "mistral-large-2411"

    cohere_api_key: Optional[str] = field(default_factory=lambda: os.getenv("COHERE_API_KEY"))
    cohere_model: str = "command-r-plus-08-2024"


@dataclass
class VectorStoreConfig:
    pgvector_connection_string: Optional[str] = field(default_factory=lambda: os.getenv("PGVECTOR_CONNECTION_STRING"))
    chroma_persist_dir: str = "./data/chroma"
    qdrant_url: Optional[str] = field(default_factory=lambda: os.getenv("QDRANT_URL", "http://localhost:6333"))
    milvus_host: str = "localhost"
    milvus_port: str = "19530"
    weaviate_url: Optional[str] = field(default_factory=lambda: os.getenv("WEAVIATE_URL", "http://localhost:8080"))
    pinecone_api_key: Optional[str] = field(default_factory=lambda: os.getenv("PINECONE_API_KEY"))
    pinecone_environment: Optional[str] = field(default_factory=lambda: os.getenv("PINECONE_ENVIRONMENT"))


@dataclass
class MLOpsConfig:
    mlflow_tracking_uri: Optional[str] = field(default_factory=lambda: os.getenv("MLFLOW_TRACKING_URI", "./mlruns"))
    wandb_api_key: Optional[str] = field(default_factory=lambda: os.getenv("WANDB_API_KEY"))
    kubeflow_host: Optional[str] = field(default_factory=lambda: os.getenv("KUBEFLOW_HOST"))
    sagemaker_role_arn: Optional[str] = field(default_factory=lambda: os.getenv("SAGEMAKER_ROLE_ARN"))
    azure_ml_workspace: Optional[str] = field(default_factory=lambda: os.getenv("AZURE_ML_WORKSPACE"))
    vertex_ai_project: Optional[str] = field(default_factory=lambda: os.getenv("VERTEX_AI_PROJECT"))


@dataclass
class MonitoringConfig:
    arize_space_key: Optional[str] = field(default_factory=lambda: os.getenv("ARIZE_SPACE_KEY"))
    arize_api_key: Optional[str] = field(default_factory=lambda: os.getenv("ARIZE_API_KEY"))
    whylabs_org_id: Optional[str] = field(default_factory=lambda: os.getenv("WHYLABS_ORG_ID"))
    whylabs_api_key: Optional[str] = field(default_factory=lambda: os.getenv("WHYLABS_API_KEY"))
    langsmith_api_key: Optional[str] = field(default_factory=lambda: os.getenv("LANGSMITH_API_KEY"))
    langsmith_project: Optional[str] = field(default_factory=lambda: os.getenv("LANGSMITH_PROJECT", "ai-stack"))


@dataclass
class DataPipelineConfig:
    kafka_bootstrap_servers: str = field(default_factory=lambda: os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092"))
    snowflake_user: Optional[str] = field(default_factory=lambda: os.getenv("SNOWFLAKE_USER"))
    snowflake_password: Optional[str] = field(default_factory=lambda: os.getenv("SNOWFLAKE_PASSWORD"))
    snowflake_account: Optional[str] = field(default_factory=lambda: os.getenv("SNOWFLAKE_ACCOUNT"))
    databricks_host: Optional[str] = field(default_factory=lambda: os.getenv("DATABRICKS_HOST"))
    databricks_token: Optional[str] = field(default_factory=lambda: os.getenv("DATABRICKS_TOKEN"))
    spark_master: str = field(default_factory=lambda: os.getenv("SPARK_MASTER", "local[*]"))
    dbt_profiles_dir: str = "./dbt_profiles"


@dataclass
class DeploymentConfig:
    docker_registry: Optional[str] = field(default_factory=lambda: os.getenv("DOCKER_REGISTRY"))
    k8s_namespace: str = field(default_factory=lambda: os.getenv("K8S_NAMESPACE", "ai-stack"))
    helm_release_name: str = "ai-stack"
    ray_head_address: Optional[str] = field(default_factory=lambda: os.getenv("RAY_HEAD_ADDRESS"))


@dataclass
class AIStackConfig:
    llm: LLMConfig = field(default_factory=LLMConfig)
    vector_store: VectorStoreConfig = field(default_factory=VectorStoreConfig)
    mlops: MLOpsConfig = field(default_factory=MLOpsConfig)
    monitoring: MonitoringConfig = field(default_factory=MonitoringConfig)
    data_pipeline: DataPipelineConfig = field(default_factory=DataPipelineConfig)
    deployment: DeploymentConfig = field(default_factory=DeploymentConfig)
    debug: bool = field(default_factory=lambda: os.getenv("DEBUG", "false").lower() == "true")
    project_name: str = "AIStackProject"
    embedding_dim: int = 768
    device: str = "cuda" if os.getenv("CUDA_VISIBLE_DEVICES") else "cpu"
    data_dir: str = "./data"


settings = AIStackConfig()

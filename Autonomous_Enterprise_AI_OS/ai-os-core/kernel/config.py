from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Autonomous Enterprise AI OS"
    debug: bool = False

    kafka_bootstrap_servers: str = "localhost:9092"
    redis_url: str = "redis://localhost:6379"
    qdrant_url: str = "http://localhost:6333"
    database_url: str = "postgresql+asyncpg://aios:aiospass@localhost:5432/aios"

    openai_api_key: str = ""
    openai_model: str = "gpt-4o"
    embedding_model: str = "text-embedding-3-small"

    otel_endpoint: str = "http://localhost:4317"

    agent_heartbeat_interval: int = 15
    task_timeout_seconds: int = 1800
    max_agent_retries: int = 3
    max_concurrent_tasks_per_agent: int = 5

    governance_enabled: bool = True
    audit_log_enabled: bool = True
    pii_detection_enabled: bool = True

    default_token_budget: int = 100000
    max_trace_sample_rate: float = 1.0

    class Config:
        env_file = ".env"


settings = Settings()

FROM python:3.11-slim AS builder

WORKDIR /build

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    g++ \
    gcc \
    cmake \
    ninja-build \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir \
    torch --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir \
    tensorflow \
    jax \
    jaxlib \
    onnx \
    onnxruntime \
    langchain \
    chromadb \
    qdrant-client \
    pymilvus \
    weaviate-client \
    pinecone-client \
    openai \
    anthropic \
    google-genai \
    mistralai \
    cohere \
    mlflow \
    wandb \
    zenml \
    dbt-core \
    pyspark \
    kafka-python \
    snowflake-connector-python \
    evidently \
    whylabs \
    arize-phoenix \
    langsmith \
    ray[default] \
    vllm \
    ollama \
    llama-cpp-python \
    tensorrt \
    axolotl \
    unsloth \
    peft \
    deepspeed \
    dvc \
    kubeflow-pipelines \
    sagemaker \
    azureml-core \
    google-cloud-aiplatform \
    psycopg2-binary \
    redis \
    celery \
    fastapi \
    uvicorn[standard] \
    pydantic \
    pydantic-settings \
    python-dotenv \
    pyyaml \
    httpx

FROM python:3.11-slim AS runtime

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

COPY shared/ ./shared/

ENV PYTHONPATH=/app/shared:$PYTHONPATH
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl --fail http://localhost:8000/health || exit 1

CMD ["uvicorn", "shared.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

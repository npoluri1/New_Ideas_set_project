"""
Configuration Management — Central config with env vars, validation, and secrets handling.
"""
# AUTO-DOCUMENTATION: logical comments: src/core/config.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import os
import json
import secrets
from pathlib import Path
from typing import List, Optional
from functools import lru_cache

from pydantic_settings import BaseSettings
from pydantic import Field


BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)


# Purpose: Define the class `Settings` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class Settings(BaseSettings):
    APP_NAME: str = "AI-Trading-Intelligence-System"
    APP_ENV: str = "development"
    APP_DEBUG: bool = True
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8189
    APP_SECRET_KEY: str = Field(default_factory=lambda: secrets.token_hex(32))

    ANTHROPIC_API_KEY: str = ""
    CLAUDE_MODEL: str = "claude-opus-4-8"
    CLAUDE_EFFORT: str = "high"
    CLAUDE_FAST_MODE: bool = False
    CLAUDE_MAX_TOKENS: int = 4096

    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4-turbo"

    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "mixtral-8x7b-32768"

    TOGETHER_API_KEY: str = ""

    # ── Live data provider keys ────────────────────────────────────────────
    # All optional. If a key is empty the corresponding provider is not used
    # and the simulated MarketDataEngine stays primary.
    ALPHA_VANTAGE_KEY: str = ""
    POLYGON_KEY: str = ""
    FINNHUB_KEY: str = ""

    # ── Provider cache TTL ─────────────────────────────────────────────────
    PROVIDER_CACHE_TTL_SECONDS: int = 60
    PROVIDER_REQUEST_TIMEOUT: float = 8.0
    LIVE_DATA_ENABLED: bool = True

    # ── Scheduled agent loop ──────────────────────────────────────────────
    SCHEDULER_ENABLED: bool = True
    SCHEDULER_INTERVAL_SECONDS: int = 60
    # Autonomous AI agent trading desk (6 desks, real paper fills, 20s cadence)
    AGENT_DESK_ENABLED: bool = True
    AGENT_DESK_INTERVAL_SECONDS: int = 20
    SCHEDULER_TOP_MOVERS_LIMIT: int = 8

    VECTOR_DB: str = "chroma"
    CHROMA_PERSIST_DIR: str = str(DATA_DIR / "chroma")
    QDRANT_URL: str = ""
    QDRANT_API_KEY: str = ""

    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384

    MEMORY_MAX_EPISODES: int = 10000
    MEMORY_CONSOLIDATION_THRESHOLD: float = 0.7
    REDIS_URL: str = "redis://localhost:6379/0"

    OTEL_ENABLED: bool = False
    OTEL_ENDPOINT: str = "http://localhost:4317"
    LOG_LEVEL: str = "INFO"
    METRICS_ENABLED: bool = True

    GUARDRAILS_ENABLED: bool = True
    PII_DETECTION: bool = True
    INJECTION_DETECTION: bool = True
    OUTPUT_MODERATION: bool = True
    MAX_INPUT_TOKENS: int = 8192
    MAX_OUTPUT_TOKENS: int = 4096

    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    CACHE_TTL_SECONDS: int = 300
    CACHE_ENABLED: bool = True

    FT_OUTPUT_DIR: str = str(DATA_DIR / "fine_tuning")
    FT_LORA_RANK: int = 16
    FT_LORA_ALPHA: int = 32
    FT_LEARNING_RATE: float = 2e-4
    FT_EPOCHS: int = 3
    FT_BATCH_SIZE: int = 4

    DATABASE_URL: str = f"sqlite+aiosqlite:///{DATA_DIR / 'trading.db'}"

    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:4567", "http://localhost:8189"]

    # ── Agent Awareness (src/core/awareness.py) ─────────────────────────────
    # Governs what an agent knows about its own identity, scope, entitlements,
    # escalation thresholds, and the compliance context it operates within.
    # Keeping this externalised lets operators tune behaviour without code changes.
    AWARENESS_ENABLED: bool = True
    AWARENESS_DEFAULT_ORG: str = "AI-Trading-Intelligence-System"
    AWARENESS_DEFAULT_REGION: str = "ap-southeast-1"
    AWARENESS_MAX_ESCALATION_DEPTH: int = 3

    # ── Agent Loops (src/core/loops.py) ─────────────────────────────────────
    # Hard limits that stop runaway agent loops: each loop is bounded by
    # iterations, wall-clock time, tokens, and estimated cost. When a budget
    # is exhausted the loop is aborted and control returns to the caller.
    LOOP_MAX_ITERATIONS: int = 10
    LOOP_MAX_TIME_SECONDS: int = 120
    LOOP_MAX_TOKENS: int = 16000
    LOOP_MAX_COST_USD: float = 0.50
    LOOP_DEFAULT_BACKOFF_SECONDS: float = 0.5
    LOOP_OSCILLATION_WINDOW: int = 4

    # ── REAct Pattern Engine (src/core/react_engine.py) ─────────────────────
    # Governs the structured Reason → Action → Observe loop used by agents.
    REACT_MAX_ITERATIONS: int = 8
    REACT_STRICT_ACTION_PARSE: bool = True

    # ── AI Design Patterns (src/core/patterns.py) ───────────────────────────
    # Catalog of approved patterns; unknown patterns are rejected by the engine.
    PATTERN_ALLOWLIST: List[str] = [
        "rag", "react", "chain_of_thought", "tree_of_thought", "self_consistency",
        "reflection", "plan_execute", "tool_use", "human_in_the_loop", "multi_model",
        "gateway_proxy", "guardrails", "retry_circuit_breaker", "memory",
        "checkpointing", "compensation", "graceful_degradation", "output_schema",
    ]

    # ── Graph Engineering (src/core/graph/) ─────────────────────────────────
    # Runtime guards for AI workflow graphs: node budgets, persistence window,
    # human-in-the-loop interrupt nodes, parallel fan-out width, default retries,
    # and streaming event callbacks (docs/GRAPH_ENGINEERING.md).
    GRAPH_MAX_NODES: int = 64
    GRAPH_MAX_CYCLES: int = 5
    GRAPH_MAX_TIME_SECONDS: float = 300.0
    GRAPH_MAX_PARALLEL: int = 8
    GRAPH_CHECKPOINT_ENABLED: bool = True
    GRAPH_KEEP_RECENT_RUNS: int = 50
    GRAPH_DEFAULT_MAX_RETRIES: int = 0
    GRAPH_STREAM_EVENTS: bool = True
    GRAPH_DEFAULT_PRESET: str = "trading_analysis_graph"

    # ── AI Stock Advisor (src/trading/advisor.py + src/api/advisor.py) ───────
    # Broker-desk style recommendation engine: 10-year growth history vs.
    # 10-year forward projection, fundamental/technical/valuation scoring, and
    # per-user watchlists. Narrative prose uses the FREE LLM gateway only when a
    # cloud key is configured; otherwise a deterministic template is emitted so
    # the engine runs fully offline with zero API cost.
    ADVISOR_LLM_ENABLED: bool = True
    ADVISOR_RANK_LIMIT: int = 20
    ADVISOR_CACHE_TTL_SECONDS: int = 900
    ADVISOR_HISTORY_YEARS: int = 10
    ADVISOR_FORECAST_YEARS: int = 10
    ADVISOR_TERMINAL_GROWTH: float = 0.025
    ADVISOR_REQUIRED_RETURN_PCT: float = 9.0
    ADVISOR_SAVE_ANALYSES: bool = True

    # ── Multi-user state (src/trading/user_context.py) ───────────────────────
    # Per-user risk profile, watchlist, and saved advisor analyses. Persisted as
    # isolated JSON files under DATA_DIR/users so many users can run concurrently
    # without any cross-user leakage (one file per user_id).
    USER_STATE_DIR: str = str(DATA_DIR / "users")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


# Purpose: Define the function `get_settings` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

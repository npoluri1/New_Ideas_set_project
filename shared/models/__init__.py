"""
Universal Models — Free & Premium AI Models Registry
=====================================================
For all 256+ projects: every AI, Agent, Quantum, Robotics project
gets dynamic model selection between free (open-source) and premium
(commercial) models.
"""

from enum import Enum
from dataclasses import dataclass, field
from typing import Optional


class ModelTier(str, Enum):
    FREE = "free"
    PREMIUM = "premium"
    ENTERPRISE = "enterprise"


class ModelProvider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    MISTRAL = "mistral"
    COHERE = "cohere"
    META = "meta"
    MICTOSOFT = "microsoft"
    AMAZON = "amazon"
    NVIDIA = "nvidia"
    HUGGINGFACE = "huggingface"
    OLLAMA = "ollama"


@dataclass
class AIModel:
    name: str
    provider: ModelProvider
    tier: ModelTier
    context_window: int
    max_tokens: int
    cost_per_1k_input: float
    cost_per_1k_output: float
    capabilities: list[str] = field(default_factory=list)
    supports_vision: bool = False
    supports_tools: bool = False
    supports_streaming: bool = True


FREE_MODELS = {
    "llama-3.2-3b": AIModel("Llama 3.2 3B", ModelProvider.META, ModelTier.FREE, 8192, 2048, 0.0, 0.0, ["chat", "code", "reasoning"], supports_streaming=True),
    "llama-3.1-8b": AIModel("Llama 3.1 8B", ModelProvider.META, ModelTier.FREE, 131072, 4096, 0.0, 0.0, ["chat", "code", "reasoning", "analysis"], supports_streaming=True),
    "mistral-7b": AIModel("Mistral 7B", ModelProvider.MISTRAL, ModelTier.FREE, 32768, 4096, 0.0, 0.0, ["chat", "code"], supports_streaming=True),
    "gemma-2-9b": AIModel("Gemma 2 9B", ModelProvider.GOOGLE, ModelTier.FREE, 8192, 2048, 0.0, 0.0, ["chat", "reasoning"], supports_streaming=True),
    "phi-3-mini": AIModel("Phi-3 Mini", ModelProvider.MICTOSOFT, ModelTier.FREE, 4096, 2048, 0.0, 0.0, ["chat", "code"], supports_streaming=True),
    "qwen-2.5-7b": AIModel("Qwen 2.5 7B", ModelProvider.HUGGINGFACE, ModelTier.FREE, 32768, 4096, 0.0, 0.0, ["chat", "code", "reasoning"], supports_streaming=True),
    "deepseek-coder": AIModel("DeepSeek Coder", ModelProvider.HUGGINGFACE, ModelTier.FREE, 16384, 4096, 0.0, 0.0, ["code", "debug"], supports_streaming=True),
    "nvidia-nemotron": AIModel("Nvidia Nemotron", ModelProvider.NVIDIA, ModelTier.FREE, 4096, 2048, 0.0, 0.0, ["chat", "analysis"], supports_streaming=True),
}

PREMIUM_MODELS = {
    "gpt-4o": AIModel("GPT-4o", ModelProvider.OPENAI, ModelTier.PREMIUM, 128000, 16384, 0.01, 0.03, ["chat", "code", "vision", "tools", "reasoning", "analysis", "creative"], supports_vision=True, supports_tools=True),
    "gpt-4o-mini": AIModel("GPT-4o Mini", ModelProvider.OPENAI, ModelTier.PREMIUM, 128000, 16384, 0.0015, 0.006, ["chat", "code", "vision", "tools", "reasoning"], supports_vision=True, supports_tools=True),
    "claude-3.5-sonnet": AIModel("Claude 3.5 Sonnet", ModelProvider.ANTHROPIC, ModelTier.PREMIUM, 200000, 8192, 0.008, 0.024, ["chat", "code", "vision", "tools", "reasoning", "analysis"], supports_vision=True, supports_tools=True),
    "claude-3-haiku": AIModel("Claude 3 Haiku", ModelProvider.ANTHROPIC, ModelTier.PREMIUM, 200000, 4096, 0.0025, 0.01, ["chat", "code", "tools", "reasoning"], supports_tools=True),
    "gemini-1.5-pro": AIModel("Gemini 1.5 Pro", ModelProvider.GOOGLE, ModelTier.PREMIUM, 2000000, 8192, 0.007, 0.021, ["chat", "code", "vision", "reasoning", "analysis", "audio"], supports_vision=True),
    "gemini-1.5-flash": AIModel("Gemini 1.5 Flash", ModelProvider.GOOGLE, ModelTier.PREMIUM, 1000000, 8192, 0.00035, 0.00105, ["chat", "code", "vision", "reasoning"], supports_vision=True),
    "mistral-large": AIModel("Mistral Large", ModelProvider.MISTRAL, ModelTier.PREMIUM, 128000, 8192, 0.004, 0.012, ["chat", "code", "reasoning"], supports_tools=True),
    "command-r-plus": AIModel("Command R+", ModelProvider.COHERE, ModelTier.PREMIUM, 128000, 4096, 0.005, 0.015, ["chat", "rag", "reasoning", "tools"], supports_tools=True),
}

ENTERPRISE_MODELS = {
    "gpt-4o-enterprise": AIModel("GPT-4o Enterprise", ModelProvider.OPENAI, ModelTier.ENTERPRISE, 128000, 16384, 0.02, 0.06, ["chat", "code", "vision", "tools", "reasoning", "analysis", "creative", "custom"], supports_vision=True, supports_tools=True),
    "claude-opus": AIModel("Claude Opus", ModelProvider.ANTHROPIC, ModelTier.ENTERPRISE, 200000, 16384, 0.015, 0.075, ["chat", "code", "vision", "tools", "reasoning", "analysis", "research"], supports_vision=True, supports_tools=True),
}

ALL_MODELS = {**FREE_MODELS, **PREMIUM_MODELS, **ENTERPRISE_MODELS}


class ModelRouter:
    """
    Dynamic model router — selects best model for any project:
    - Free tier: uses open-source local models (zero cost)
    - Premium tier: uses commercial models (best quality)
    - Enterprise tier: full power with custom fine-tuning
    """

    def __init__(self, default_tier: ModelTier = ModelTier.PREMIUM):
        self._tier = default_tier

    def get_model(self, capability: str = "chat", preferred: str = "") -> AIModel:
        if preferred and preferred in ALL_MODELS:
            return ALL_MODELS[preferred]
        models_by_tier = {
            ModelTier.FREE: FREE_MODELS,
            ModelTier.PREMIUM: PREMIUM_MODELS,
            ModelTier.ENTERPRISE: ENTERPRISE_MODELS,
        }
        pool = models_by_tier.get(self._tier, PREMIUM_MODELS)
        for name, model in pool.items():
            if capability in model.capabilities:
                return model
        return list(pool.values())[0]

    def set_tier(self, tier: ModelTier):
        self._tier = tier

    def list_available(self, tier: Optional[ModelTier] = None) -> list[dict]:
        pool = {
            ModelTier.FREE: FREE_MODELS,
            ModelTier.PREMIUM: PREMIUM_MODELS,
            ModelTier.ENTERPRISE: ENTERPRISE_MODELS,
        }.get(tier or self._tier, PREMIUM_MODELS)
        return [{"name": m.name, "provider": m.provider.value, "tier": m.tier.value,
                 "context_window": m.context_window, "cost_input": m.cost_per_1k_input,
                 "capabilities": m.capabilities} for m in pool.values()]


model_router = ModelRouter()

"""
Alternatives — A collection of **alternative implementations** of the same AI
primitives the rest of the codebase already provides.

This package is *additive only*. It never modifies or replaces the existing
production classes — that keeps every existing test green while giving the
team a parallel library of advanced patterns to study, benchmark, and
swap-in when the use case demands it.

Submodules
----------
* :mod:`rag_strategies`     → Hybrid / Graph / Self / Corrective / Adaptive RAG
* :mod:`agent_loops`        → Plan-Execute / Reflexion / BabyAGI / AutoGPT-loop / ReWOO
* :mod:`orchestrator_patterns` → Swarm / GroupChat / Mixture-of-Agents / Blackboard
* :mod:`memory_backends`    → Redis / SQLite / Postgres / Vector / Hierarchical
* :mod:`guardrails_extended` → Constitutional AI / LlamaGuard-style / NeMo-style
* :mod:`evals_extended`     → RAGAS-style / DeepEval-style / BLEU / BERTScore
* :mod:`prompting_extended` → Skeleton-of-Thought / Meta / Role / APE / OPRO
"""
# AUTO-DOCUMENTATION: logical comments: src/alternatives/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

# Re-export the most useful public names so callers can do
#   from src.alternatives import HybridRetriever
# without having to know the inner module path.
from .rag_strategies import (
    HybridRetriever, GraphRAGRetriever, SelfRAGGenerator, CorrectiveRAGPipeline,
    AdaptiveRAGOrchestrator, MultiModalRAGPipeline,
)
from .agent_loops import (
    PlanExecuteAgent, ReflexionAgent, BabyAGILoop, AutoGPTLoopAgent, ReWOOAgent,
)
from .orchestrator_patterns import (
    SwarmOrchestrator, GroupChatOrchestrator, MixtureOfAgentsOrchestrator,
    BlackboardOrchestrator, AuctionOrchestrator,
)
from .memory_backends import (
    RedisMemoryBackend, SQLiteMemoryBackend, PostgresMemoryBackend,
    VectorMemoryBackend, HierarchicalMemoryBackend,
)
from .guardrails_extended import (
    ConstitutionalAIGuard, LlamaGuardStyle, NeMoStyleGuard, LightweightSafetyGuard, RateBasedGuard,
)
from .evals_extended import (
    RAGASEvaluator, DeepEvalStyleEvaluator, BLEUEvaluator, BERTScoreEvaluator, HumanInTheLoopEvaluator,
)
from .prompting_extended import (
    SkeletonOfThought, MetaPrompting, RolePrompting, APEPrompt, OPROPrompt,
)

__all__ = [
    # RAG
    "HybridRetriever", "GraphRAGRetriever", "SelfRAGGenerator", "CorrectiveRAGPipeline",
    "AdaptiveRAGOrchestrator", "MultiModalRAGPipeline",
    # Agents
    "PlanExecuteAgent", "ReflexionAgent", "BabyAGILoop", "AutoGPTLoopAgent", "ReWOOAgent",
    # Orchestration
    "SwarmOrchestrator", "GroupChatOrchestrator", "MixtureOfAgentsOrchestrator",
    "BlackboardOrchestrator", "AuctionOrchestrator",
    # Memory
    "RedisMemoryBackend", "SQLiteMemoryBackend", "PostgresMemoryBackend",
    "VectorMemoryBackend", "HierarchicalMemoryBackend",
    # Guardrails
    "ConstitutionalAIGuard", "LlamaGuardStyle", "NeMoStyleGuard", "LightweightSafetyGuard", "RateBasedGuard",
    # Evals
    "RAGASEvaluator", "DeepEvalStyleEvaluator", "BLEUEvaluator", "BERTScoreEvaluator", "HumanInTheLoopEvaluator",
    # Prompting
    "SkeletonOfThought", "MetaPrompting", "RolePrompting", "APEPrompt", "OPROPrompt",
]

"""LLM Provider Layer — Abstraction over multiple LLM providers with prompt templates."""
# AUTO-DOCUMENTATION: logical comments: src/llm/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from .provider import LLMProvider, MultiProvider
from .prompt_templates import (
    ZeroShotTemplate, FewShotTemplate, ChainOfThoughtTemplate,
    TreeOfThoughtTemplate, ReActTemplate, SelfConsistencyTemplate,
    InstructionTemplate, PromptTemplateRegistry,
)

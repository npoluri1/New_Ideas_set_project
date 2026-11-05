"""Prompt Templates — All prompting strategies."""
# AUTO-DOCUMENTATION: logical comments: src/llm/prompt_templates/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from .zero_shot import ZeroShotTemplate
from .few_shot import FewShotTemplate
from .chain_of_thought import ChainOfThoughtTemplate
from .tree_of_thought import TreeOfThoughtTemplate
from .react import ReActTemplate
from .self_consistency import SelfConsistencyTemplate
from .instruction import InstructionTemplate


# Purpose: Define the class `PromptTemplateRegistry` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class PromptTemplateRegistry:
    """Registry of all available prompt templates."""

    def __init__(self):
        self.templates = {
            "zero_shot": ZeroShotTemplate(),
            "few_shot": FewShotTemplate(),
            "chain_of_thought": ChainOfThoughtTemplate(),
            "tree_of_thought": TreeOfThoughtTemplate(),
            "react": ReActTemplate(),
            "self_consistency": SelfConsistencyTemplate(),
            "instruction": InstructionTemplate(),
        }

    def get(self, name: str):
        return self.templates.get(name)

    def list_templates(self):
        return {name: t.description for name, t in self.templates.items()}

    def render(self, name: str, **kwargs) -> str:
        template = self.get(name)
        if not template:
            return f"Unknown template: {name}"
        return template.render(**kwargs)

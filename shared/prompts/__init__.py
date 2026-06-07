"""
Universal Prompt Engine — Multi-Category, Multi-Type Prompt System
==================================================================
Supports all 254+ projects with structured prompt categories and types:
- Categories: system, agent, task, reasoning, tool_use, rag, safety, domain
- Types: identity, instruction, template, chain, expertise, guardrail, prefix, suffix
- Each prompt has: id, category, type, content, variables, tags, version
"""

import json
import os
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class PromptCategory(str, Enum):
    SYSTEM = "system"
    AGENT = "agent"
    TASK = "task"
    REASONING = "reasoning"
    TOOL_USE = "tool_use"
    RAG = "rag"
    SAFETY = "safety"
    DOMAIN = "domain"
    REFINEMENT = "refinement"
    EVALUATION = "evaluation"


class PromptType(str, Enum):
    IDENTITY = "identity"
    INSTRUCTION = "instruction"
    TEMPLATE = "template"
    CHAIN = "chain"
    EXPERTISE = "expertise"
    GUARDRAIL = "guardrail"
    PREFIX = "prefix"
    SUFFIX = "suffix"
    FORMAT = "format"
    CONSTRAINT = "constraint"


@dataclass
class Prompt:
    id: str
    category: PromptCategory
    type: PromptType
    content: str
    description: str = ""
    variables: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    version: str = "1.0"
    priority: int = 0  # higher = applied later (overrides earlier)

    def render(self, **kwargs) -> str:
        rendered = self.content
        for key, val in kwargs.items():
            rendered = rendered.replace(f"{{{key}}}", str(val))
        return rendered


class PromptEngine:
    """Manages all prompt types and categories across 254 projects."""

    def __init__(self, base_dir: str = None):
        self._prompts: dict[str, Prompt] = {}
        self._project_prompts: dict[str, dict[str, list[Prompt]]] = {}
        self._base_dir = base_dir

    # ── Registration ──────────────────────────────────────────────

    def register(self, prompt: Prompt):
        self._prompts[prompt.id] = prompt

    def register_project_prompt(self, project_name: str, prompt: Prompt):
        if project_name not in self._project_prompts:
            self._project_prompts[project_name] = {}
        if prompt.category.value not in self._project_prompts[project_name]:
            self._project_prompts[project_name][prompt.category.value] = []
        self._project_prompts[project_name][prompt.category.value].append(prompt)
        self._prompts[prompt.id] = prompt

    def register_batch(self, project_name: str, prompts: list[Prompt]):
        for p in prompts:
            self.register_project_prompt(project_name, p)

    # ── Retrieval ─────────────────────────────────────────────────

    def get(self, prompt_id: str) -> Optional[Prompt]:
        return self._prompts.get(prompt_id)

    def get_by_category(self, project_name: str, category: PromptCategory) -> list[Prompt]:
        return self._project_prompts.get(project_name, {}).get(category.value, [])

    def get_by_type(self, project_name: str, ptype: PromptType) -> list[Prompt]:
        result = []
        for cat_prompts in self._project_prompts.get(project_name, {}).values():
            result.extend(p for p in cat_prompts if p.type == ptype)
        return sorted(result, key=lambda p: p.priority)

    def get_by_tag(self, tag: str) -> list[Prompt]:
        return [p for p in self._prompts.values() if tag in p.tags]

    def assemble_system_prompt(self, project_key: str, **render_vars) -> str:
        """Assemble full system prompt from all relevant prompts for a project.
        
        Args:
            project_key: Internal project name (directory name) used for lookup.
            render_vars: Variables to substitute into prompt templates
                         (e.g. project_name, domain, capabilities, etc.)
        """
        parts = []
        for priority in range(-10, 11):
            for prompt in self._project_prompts.get(project_key, {}).get("system", []):
                if prompt.priority == priority:
                    parts.append(prompt.render(**render_vars))
            for prompt in self._project_prompts.get(project_key, {}).get("agent", []):
                if prompt.priority == priority:
                    parts.append(prompt.render(**render_vars))
            for prompt in self._project_prompts.get(project_key, {}).get("domain", []):
                if prompt.priority == priority:
                    parts.append(prompt.render(**render_vars))
            for prompt in self._project_prompts.get(project_key, {}).get("reasoning", []):
                if prompt.priority == priority:
                    parts.append(prompt.render(**render_vars))
            for prompt in self._project_prompts.get(project_key, {}).get("safety", []):
                if prompt.priority == priority:
                    parts.append(prompt.render(**render_vars))
        return "\n\n".join(parts)

    def get_task_prompt(self, project_name: str, task_name: str, **kwargs) -> Optional[str]:
        for prompt in self._project_prompts.get(project_name, {}).get("task", []):
            if task_name in prompt.tags:
                return prompt.render(**kwargs)
        return None

    # ── Persistence ───────────────────────────────────────────────

    def save_project_prompts(self, project_dir: str, project_name: str):
        """Save all prompts for a project as JSON and individual files."""
        prompts_dir = os.path.join(project_dir, "prompts")
        os.makedirs(prompts_dir, exist_ok=True)

        # Save catalog JSON
        catalog = {}
        for cat, prompts in self._project_prompts.get(project_name, {}).items():
            catalog[cat] = []
            for p in prompts:
                entry = {
                    "id": p.id, "category": p.category.value, "type": p.type.value,
                    "description": p.description, "variables": p.variables,
                    "tags": p.tags, "version": p.version, "priority": p.priority,
                }
                # Save individual file (use last 2-3 segments of ID for uniqueness)
                id_parts = p.id.split("_")
                suffix = "_".join(id_parts[-min(3, len(id_parts)):]) if len(id_parts) > 2 else id_parts[-1]
                file_name = f"{p.category.value}-{p.type.value}-{suffix}.md"
                file_path = os.path.join(prompts_dir, file_name)
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(f"# {p.description}\n\n{p.content}\n")
                entry["file"] = file_name
                catalog[cat].append(entry)

        # Save catalog
        catalog_path = os.path.join(prompts_dir, "prompt-catalog.json")
        with open(catalog_path, "w", encoding="utf-8") as f:
            json.dump(catalog, f, indent=2, default=str)

    def load_project_prompts(self, project_dir: str, project_name: str) -> int:
        """Load all prompts for a project from its prompts/ folder."""
        catalog_path = os.path.join(project_dir, "prompts", "prompt-catalog.json")
        if not os.path.exists(catalog_path):
            return 0
        count = 0
        with open(catalog_path, "r", encoding="utf-8") as f:
            catalog = json.load(f)
        for cat, entries in catalog.items():
            for entry in entries:
                file_path = os.path.join(project_dir, "prompts", entry["file"])
                if os.path.exists(file_path):
                    with open(file_path, "r", encoding="utf-8") as f:
                        content_lines = f.read().split("\n", 1)
                        content = content_lines[1].strip() if len(content_lines) > 1 else ""
                    prompt = Prompt(
                        id=entry["id"],
                        category=PromptCategory(entry["category"]),
                        type=PromptType(entry["type"]),
                        content=content,
                        description=entry.get("description", ""),
                        variables=entry.get("variables", []),
                        tags=entry.get("tags", []),
                        version=entry.get("version", "1.0"),
                        priority=entry.get("priority", 0),
                    )
                    self.register_project_prompt(project_name, prompt)
                    count += 1
        return count

    # ── Stats ─────────────────────────────────────────────────────

    def stats(self) -> dict:
        total = len(self._prompts)
        by_cat = {}
        for p in self._prompts.values():
            by_cat[p.category.value] = by_cat.get(p.category.value, 0) + 1
        by_type = {}
        for p in self._prompts.values():
            by_type[p.type.value] = by_type.get(p.type.value, 0) + 1
        return {
            "total_prompts": total,
            "projects_with_prompts": len(self._project_prompts),
            "by_category": by_cat,
            "by_type": by_type,
        }


prompt_engine = PromptEngine()

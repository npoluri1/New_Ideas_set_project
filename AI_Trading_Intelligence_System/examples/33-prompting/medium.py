# AUTO-DOCUMENTATION: logical comments: examples/33-prompting/medium.py
# Purpose: A template registry mirroring src/llm/prompt_templates/: each
#          prompting technique (zero-shot, few-shot, instruction, chain-of-
#          thought, tree-of-thought, ReAct, self-consistency) is a first-class,
#          versioned template with variable interpolation and validation, and
#          the registry can persist to JSON like a real prompt library.
# Execution guide: templates dict + PromptTemplate + PromptRegistry first, then
#          main() renders every technique for one question and prints results.
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Any, Dict, List

# Purpose: The template library. `schema` declares required variables so the
#          registry can validate before rendering (fail fast, not mid-prompt).
TEMPLATES: Dict[str, Dict[str, Any]] = {
    "zero_shot": {
        "description": "No examples; the model answers from prior knowledge.",
        "schema": ["task", "input"],
        "template": "## Task\n{task}\n## Input\n{input}\nAnswer directly.",
    },
    "few_shot": {
        "description": "Two worked examples teach the expected format.",
        "schema": ["task", "examples", "input"],
        "template": "## Task\n{task}\n## Examples\n{examples}\n## Input\n{input}\nAnswer in the same format as the examples.",
    },
    "instruction": {
        "description": "Explicit style and audience constraints.",
        "schema": ["role", "instruction", "input"],
        "template": "## Role\n{role}\n## Instruction\n{instruction}\n## Input\n{input}",
    },
    "chain_of_thought": {
        "description": "Asks for step-by-step reasoning before the conclusion.",
        "schema": ["task", "input"],
        "template": "## Task\n{task}\n## Input\n{input}\nThink step by step, then state a final conclusion on a line starting with 'Answer:'.",
    },
    "tree_of_thought": {
        "description": "Branches multiple reasoning paths and evaluates each.",
        "schema": ["task", "input", "branches"],
        "template": "## Task\n{task}\n## Input\n{input}\nExplore {branches} distinct reasoning branches, critique each, and pick the strongest.",
    },
    "react": {
        "description": "Reason -> Act -> Observation loop for tool use.",
        "schema": ["task", "input", "tools"],
        "template": "## Task\n{task}\n## Available tools\n{tools}\n## Input\n{input}\nReason about the next step, then use a tool, then observe and iterate.",
    },
    "self_consistency": {
        "description": "Sample several reasoning paths and majority-vote the answer.",
        "schema": ["task", "input", "samples"],
        "template": "## Task\n{task}\n## Input\n{input}\nProduce {samples} independent chains of thought, then answer with the majority conclusion.",
    },
}


# Purpose: Define the dataclass `PromptTemplate` and its public responsibility.
# Important: Rendering validates that every declared variable is present so a
#            typo surfaces as a clear error instead of a broken prompt.
@dataclass
class PromptTemplate:
    name: str
    description: str
    schema: List[str]
    template: str

    def render(self, **kwargs: Any) -> str:
        missing = [k for k in self.schema if k not in kwargs]
        if missing:
            raise ValueError(f"{self.name}: missing variables {missing}")
        return self.template.format(**kwargs)


# Purpose: Define the class `PromptRegistry` and its public responsibility.
# Important: A shared, queryable library: build from the TEMPLATES table,
#            look up by name or category, and persist so versioning and review
#            can happen outside the code (this is the prompt-governance story).
class PromptRegistry:
    def __init__(self, templates: Dict[str, Dict[str, Any]]):
        self._templates = {name: PromptTemplate(name=name, **spec) for name, spec in templates.items()}

    def get(self, name: str) -> PromptTemplate:
        if name not in self._templates:
            raise KeyError(f"unknown template {name!r}; have {sorted(self._templates)}")
        return self._templates[name]

    def names(self) -> List[str]:
        return sorted(self._templates)

    def save(self, path: str) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = {name: t.__dict__ for name, t in self._templates.items()}
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
        os.replace(tmp, path)

    @classmethod
    def load(cls, path: str) -> "PromptRegistry":
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        templates = {name: {k: v for k, v in spec.items() if k != "name"} for name, spec in data.items()}
        return cls(templates)


def main() -> None:
    registry = PromptRegistry(TEMPLATES)
    registry.save("data/prompting_medium/registry.json")
    loaded = PromptRegistry.load("data/prompting_medium/registry.json")
    print(f"registry: {loaded.names()}\n")

    question = "Did SGX volumes rise this week?"
    for name in loaded.names():
        tpl = loaded.get(name)
        rendered = tpl.render(task="Answer a market data question.",
                              input=question,
                              examples="Q: Did STI rise? A: No.\nQ: Did turnover fall? A: No.",
                              role="Bank research analyst",
                              instruction="Use only supplied data; state uncertainty.",
                              tools="market_data_lookup(symbol, date)",
                              branches="3",
                              samples="5")
        print(f"--- {name}: {tpl.description}")
        print(rendered)
        print()


if __name__ == "__main__":
    main()

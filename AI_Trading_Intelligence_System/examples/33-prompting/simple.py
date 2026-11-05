# AUTO-DOCUMENTATION: logical comments: examples/33-prompting/simple.py
# Purpose: Show what a prompt actually is before any model is involved: a
#          deterministic assembly job. Orders prompt sections (system, context,
#          examples, task, user) by a priority field, exactly like the repo's
#          prompts/prompt-catalog.json, and renders a final instruction block.
# Execution guide: PromptSection/PromptAssembler declarations first, then
#          main() builds a market-analysis prompt and prints the assembled text.
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass
class PromptSection:
    # Purpose: One ordered piece of the final prompt.
    # Important: `priority` is a small number; lower wins. Regulatory context
    #            must dominate model behavior, so it is placed first.
    role: str
    content: str
    priority: int


# Purpose: Define the class `PromptAssembler` and its public responsibility.
# Important: Keeps the assembly policy in one place: context sections are
#            sorted by priority, then the fixed skeleton is applied, so the
#            prompt is reproducible and testable rather than string-concatenated
#            ad hoc at every call site.
class PromptAssembler:
    def __init__(self, system: str):
        self.system = system
        self.sections: List[PromptSection] = []

    def add(self, role: str, content: str, priority: int = 100) -> "PromptAssembler":
        self.sections.append(PromptSection(role, content, priority))
        return self

    def assemble(self, task: str, user_input: str) -> str:
        ordered = sorted(self.sections, key=lambda s: (s.priority, s.role))
        context = "\n".join(f"## {s.role}\n{s.content}" for s in ordered)
        return (
            f"## System\n{self.system}\n\n{context}\n\n"
            f"## Task\n{task}\n\n## User input\n{user_input}\n\n"
            f"## Constraints\nAnswer using only the context above."
        )


def main() -> None:
    assembler = PromptAssembler(
        system="You are a MAS-compliant market analyst for a Singapore bank."
    )
    assembler.add("Regulatory context", "Capital-market recommendations require a basis in published data and a stated risk disclaimer.", priority=1)
    assembler.add("Market context", "SGX reported volume up 3.4% week-on-week.", priority=10)
    assembler.add("Tone guidance", "Be concise, cite figures, and never invent prices.", priority=5)

    prompt = assembler.assemble(
        task="Summarize this week's local equity activity and flag any concentration risk.",
        user_input="What moved in Singapore equities this week?",
    )
    print(prompt)


if __name__ == "__main__":
    main()

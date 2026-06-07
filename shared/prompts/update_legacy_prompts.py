"""
Update legacy system-prompt.md files to reference the new multi-prompt system.
This creates/enhances system-prompt.md to serve as the entry point 
for the full prompt catalog (10 categories, 8+ types).
"""

import os, json, sys

PROJECT_BASE = r"D:\WorkSpace\Claude_Code\New_Ideas_set_project"
PROJECT_BASE2 = r"D:\WorkSpace\Claude_Code\New_Ideas_set_project1"

PROMPT_CATALOG_INTRO = """# PROJECT PROMPT CATALOG — Multi-Category Prompt System

This project uses a comprehensive multi-category, multi-type prompt system.
The following prompt files are available in this `prompts/` directory:

## Prompt Categories (10)
| Category | Files | Purpose |
|----------|-------|---------|
| **system** | system-identity-*, system-instruction-*, etc. | Core identity, operating instructions, constraints, output format |
| **agent** | agent-identity-*, agent-instruction-* | Per-agent profiles and task execution instructions |
| **task** | task-template-* | Template-based prompts for common operations |
| **reasoning** | reasoning-chain-* | Chain-of-thought and step-by-step reasoning frameworks |
| **tool_use** | tool_use-instruction-* | MCP tool usage instructions and protocols |
| **rag** | rag-instruction-* | RAG query formulation and context-augmented generation |
| **safety** | safety-guardrail-* | Mandatory safety guardrails and domain compliance |
| **domain** | domain-expertise-* | Domain-specific expertise and KPI definitions |
| **refinement** | refinement-instruction-* | Output quality refinement and iterative improvement |
| **evaluation** | evaluation-template-* | Response self-evaluation criteria |

## Prompt Types (8)
- **identity**: Who/what the system or agent is
- **instruction**: How to operate or execute tasks
- **template**: Reusable structure for specific task types
- **chain**: Multi-step reasoning or process chain
- **expertise**: Domain-specific knowledge and methodology
- **guardrail**: Mandatory safety constraints
- **format**: Output structure and formatting rules
- **constraint**: Behavioral or operational constraints

## Total Prompts: {total_prompts} across {categories_count} categories

## See Also
- `prompt-catalog.json` — Machine-readable catalog with all prompt metadata
- System prompts are loaded by the ProjectEngine and injected into AIAgent.generate()
- Each prompt category has a priority ordering for assembly
"""


def update_system_prompt_md(project_dir: str, dir_name: str):
    prompts_dir = os.path.join(project_dir, "prompts")
    catalog_path = os.path.join(prompts_dir, "prompt-catalog.json")
    system_prompt_path = os.path.join(prompts_dir, "system-prompt.md")

    if not os.path.exists(catalog_path):
        return

    with open(catalog_path, "r", encoding="utf-8") as f:
        catalog = json.load(f)

    total_prompts = sum(len(v) for v in catalog.values())
    categories_count = len(catalog)

    content = PROMPT_CATALOG_INTRO.format(
        total_prompts=total_prompts,
        categories_count=categories_count,
    )

    with open(system_prompt_path, "w", encoding="utf-8") as f:
        f.write(content)


def process_all(project_base: str):
    count = 0
    for item in os.listdir(project_base):
        item_path = os.path.join(project_base, item)
        if not os.path.isdir(item_path) or item in ("shared", "tests", "__pycache__"):
            continue
        update_system_prompt_md(item_path, item)
        count += 1
    return count


if __name__ == "__main__":
    for base in [PROJECT_BASE, PROJECT_BASE2]:
        if os.path.exists(base):
            c = process_all(base)
            print(f"Updated system-prompt.md for {c} projects in {os.path.basename(base)}")

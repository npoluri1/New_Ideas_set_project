# PROJECT PROMPT CATALOG — Multi-Category Prompt System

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

## Total Prompts: 20 across 10 categories

## See Also
- `prompt-catalog.json` — Machine-readable catalog with all prompt metadata
- System prompts are loaded by the ProjectEngine and injected into AIAgent.generate()
- Each prompt category has a priority ordering for assembly

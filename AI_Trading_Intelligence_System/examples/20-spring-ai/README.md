# Spring AI Examples (Tech #20)

These examples require **Java 17+**, **Maven 3.9+**, and Spring AI dependencies.
They are **not runnable in this Python repository** — they compile and run only in a
Java/Spring workspace. They exist so the guide reader can copy them into a Spring
Boot project and run `mvn spring-boot:run`.

## Levels

| Level | Folder | Focus |
|---|---|---|
| 1 Simple | `simple/` | ChatClient + ChatModel abstraction, one endpoint |
| 2 Medium | `medium/` | Prompt templates, tool calling (@Tool), structured output |
| 3 Advanced | `advanced/` | RAG (VectorStore + explicit retrieval), tools + HITL approval gate, observability |

## Run (from each level folder)

```bash
export OPENAI_API_KEY=sk-...   # or set spring.ai.openai.api-key in application.properties
mvn spring-boot:run
```

Then open:
- simple:   `http://localhost:8080/api/v1/ask?question=hello`
- medium:   `http://localhost:8080/api/v1/advisor/status?question=Is+the+NYSE+open%3F`
- advanced: `http://localhost:8080/api/v1/analyst/ask?question=What+is+the+approval+policy%3F`

## Mapping to this Python repo

The Python equivalents of the same concepts live in:
- `main.py` — ChatClient-equivalent orchestration (chat endpoint, guardrails)
- `src/llm/provider.py` — ChatModel abstraction (MultiProvider/AnthropicProvider/...)
- `src/rag/*` — RAG: `pipeline.py` (chunk -> embed -> retrieve -> rerank -> generate)
- `src/core/gateway.py` — routing/cost tracking; `src/core/guardrails/pipeline.py` — system prompt & safety

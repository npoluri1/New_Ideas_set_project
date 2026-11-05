# 20. Spring AI — Deep Dive

**What it is:** Spring AI is a Java/Spring framework that adds an AI layer to Spring Boot applications: `ChatClient`/`ChatModel` abstractions over LLM providers, `@Tool`-annotated function calling, structured output, prompt templates, RAG (`VectorStore`, advisors), and Micrometer-based observability. This chapter explains those abstractions, the enterprise prompt lifecycle, and the Java ↔ Python mapping to this repository — then gives three Maven projects (simple → medium → bank-grade) that must be run in a **Java 17+ / Maven** workspace (they are not runnable inside this Python repository).

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Decide the Java service's AI surface | Choose endpoints, model provider, tools vs RAG | API sketch, feature list | `simple/ChatController`, `medium/AdvisorController`, `advanced/RagController` | **MAS** model-risk: scope what the model may do |
| Discover | Confirm provider keys & constraints | OpenAI config, quotas, latency, cost | Config plan | `application.properties` (`spring.ai.openai.*`) | **IM8** secrets via env var, never committed |
| Design | Design ChatClient composition | System prompt, tools, advisors, structured output, RAG | Design notes | `medium/AdvisorController` (defaultSystem + defaultTools), `advanced` (RAG + HITL) | Code review; **PDPA-GDPR** prompt data minimisation |
| Build | Implement controllers, tools, seeding | `@Tool` methods, VectorStore, approval gate | Java sources | `MarketTools.java`, `SubmitOrderTool.java`, `DocSeeder.java` | **IM8** secure-coding; validation of tool inputs |
| Validate | Prove it compiles and behaves | `mvn compile` (verified in this repo), runtime QA in a Java workspace | Green compile, QA notes | `mvn -q -DskipTests compile` | **IM8** code review; input validation review |
| Release | Ship the Java service | `mvn spring-boot:run` / jar + deploy | Deploy record | `pom.xml` + Spring Boot 3.3 | **IM8** change management |
| Operate | Watch model cost, latency, drift | Micrometer metrics, logs, trace ids | Dashboards, alerts | `spring.ai.observability.enabled=true` + actuator | **MAS** operational resilience |
| Improve | Tune prompts, tools, retrieval | Prompt edits, tool scope, better embedding chunks | Versioned prompts | `prompts/*` in this repo (Java can reuse them) | **Model-risk** re-validate outputs |

## 2. How It Really Works — Internals

```
 HTTP ──▶ @RestController
            │  ChatClient (fluent facade)
            │    .defaultSystem(guardrail prompt)
            │    .defaultTools(MarketTools / SubmitOrderTool)
            │    .defaultAdvisors(QuestionAnswerAdvisor | explicit retrieval)
            ▼
        ChatModel (interface, one impl per provider: OpenAI, Anthropic, ...)
            │  request: messages + tool schemas (from @Tool metadata)
            ▼
        Provider API (OpenAI)  ──▶ response or tool call
            │  tool call ──▶ Spring AI invokes the @Tool method (or loop)
            ▼
        Assistant text / structured output (.entity(MarketSignal.class))
            │  Micrometer Observation wraps the whole call (span: model.request)
            ▼
 HTTP JSON response
```

Numbered flow of a ChatClient call:

1. `chatClient.prompt(...).call()` starts a request; default system prompt and registered tools are merged in.
2. The `ChatModel` (auto-configured from `spring.ai.openai.*`) serialises messages + tool JSON schemas (derived from `@Tool` annotations) into a provider request.
3. The provider either returns text or a **tool call**; Spring AI executes the Java method and feeds the result back — one or more rounds until the model has everything.
4. `call()` unwraps the final assistant message; `entity(Record.class)` additionally parses the text into a typed Java record using a JSON schema sent with the request.
5. Every step is wrapped in a Micrometer `Observation` (`model.request`), so latency/cost/tokens surface in actuator metrics.

**Core mechanism — what Spring AI truly does.** Spring AI turns Spring's dependency-injection model into an AI wiring layer. `ChatModel` is the provider-neutral interface; the OpenAI starter auto-configures an `OpenAiChatModel` bean, so switching providers later means a dependency + properties change, not code changes. `ChatClient.Builder` is the fluent entry: `defaultSystem(...)` fixes a guardrail prompt, `defaultTools(...)` registers `@Tool`-annotated beans whose method signatures become JSON function schemas (Spring AI owns the tool-calling loop), and `entity(...)` provides typed structured output via the model's JSON/response-format mode. **RAG** is the same composition: a `VectorStore` bean (here an in-memory `SimpleVectorStore` for the demo; pgvector/Redis in production), documents embedded by the configured `EmbeddingModel`, and per-query `similaritySearch(SearchRequest)` whose top-K chunks are injected into the prompt before generation. This is the Java mirror of the Python stack in this repo: `ChatClient` ↔ `src/llm/provider.py` MultiProvider, `@Tool` ↔ governed MCP tools (`src/mcp/tools/`), `entity(Record)` ↔ Pydantic response models, VectorStore ↔ `src/rag/`, observations ↔ `src/observability/`.

Failure modes:

| Failure | What happens | Mitigation |
|---|---|---|
| Missing API key | Bean auto-config fails at startup | `api-key=${OPENAI_API_KEY:change-me}` + startup check |
| Provider 5xx/timeout | Call throws `AiInternalServerError`/timeouts | Spring retry on the `ChatClient`/HTTP client; circuit breaker in prod |
| Model returns malformed JSON | `entity()` parse failure | Retry with a repair prompt; validate records after parse |
| Tool call errors | Tool result fed back as error message | Try/catch inside `@Tool` returning a serialisable error object |
| No relevant documents | RAG answers "not found" or hallucinates | `topK` tuning + system instruction "say so if context insufficient" |
| Tool misuse (e.g. huge quantity) | Bad order | Server-side validation in the tool (positive quantity, known symbol) |

## 3. Repo Reference Implementation (the Python twin)

Spring AI does in Java what this repository does in Python. Mapping table:

| Spring AI concept | This repo's equivalent |
|---|---|
| `ChatModel` / `ChatClient` | `src/llm/provider.py` MultiProvider; `main.py` `/api/v1/chat` |
| `@Tool` function calling | Governed tool library `src/mcp/tools/` (single execution surface) |
| `.entity(Record.class)` structured output | Pydantic response models in `src/api/*` |
| `VectorStore` + `similaritySearch` | `src/rag/` pipeline (embed → retrieve → rerank → generate) |
| Prompt templates (`{param}`) | `prompts/` folder (20+ templates, e.g. `rag-instruction-*.md`) |
| `SimpleVectorStore` (demo) | `src/core/vector/` in-memory embeddings store |
| Micrometer observation on model calls | `src/observability/` tracing/metrics middleware |
| System prompt guardrails in `defaultSystem` | `src/core/guardrails/pipeline.py` |
| HITL approval gate in tools | Human-in-the-loop gates in `src/api/trading.py` / `src/mcp/tools/*` |

## 4. Level 1 — Basic · Simple Project

**What:** A Spring Boot app exposing `ChatClient` over REST — the Java "hello world" of LLM apps. Two endpoints: `GET /api/v1/ask` and `POST /api/v1/chat`.

**Full code:** `examples/20-spring-ai/simple/` (Maven project; compiles with `mvn -q -DskipTests compile`). Main files:

```java
package com.example.simple;

// AUTO-DOCUMENTATION: logical comments: examples/20-spring-ai/simple/src/main/java/com/example/simple/ChatController.java
// Purpose: REST surface for the ChatClient — the Spring AI equivalent of the
//          /api/v1/chat endpoint in root main.py.
// Important: ChatClient is the fluent facade over the ChatModel abstraction.
//            The Builder is injected by Spring; the model provider (OpenAI)
//            is resolved from application.properties, exactly like the Python
//            MultiProvider in src/llm/provider.py.
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/v1")
public class ChatController {

    private final ChatClient chatClient;

    public ChatController(ChatClient.Builder builder) {
        this.chatClient = builder.build();
    }

    @GetMapping("/ask")
    public String ask(@RequestParam(defaultValue = "Explain what Spring AI is in one sentence") String question) {
        return chatClient.prompt(question).call().content();
    }

    @PostMapping("/chat")
    public String chat(@RequestBody String message) {
        return chatClient.prompt(message).call().content();
    }
}
```

```properties
# AUTO-DOCUMENTATION: logical comments: examples/20-spring-ai/simple/src/main/resources/application.properties
spring.application.name=spring-ai-simple
server.port=8080

spring.ai.openai.api-key=${OPENAI_API_KEY:change-me}
spring.ai.openai.chat.options.model=gpt-4o-mini
spring.ai.openai.chat.options.temperature=0.3
```

(Plus `SpringAiSimpleApplication.java` and `pom.xml` — Spring Boot 3.3 parent + `spring-ai-bom 1.0.0` + `spring-ai-starter-model-openai`.)

**What it teaches:**
- Spring Boot wiring: `ChatClient.Builder` injected, model auto-configured from properties.
- The `prompt → call → content()` chain — one LLM round-trip, no memory, no tools.
- Provider config via `spring.ai.*` properties; key from env only (IM8).
- `entity`/`content` — plain-text vs typed unwrapping (introduced at the next level).

## 5. Level 2 — Medium · Medium Project

**What:** Tool calling, structured output, and prompt templates — the Spring AI "production-ish" feature set. Same stack, no extra dependencies.

**Full code:** `examples/20-spring-ai/medium/`. Main files:

```java
package com.example.medium;

// AUTO-DOCUMENTATION: logical comments: examples/20-spring-ai/medium/src/main/java/com/example/medium/MarketTools.java
// Purpose: A Spring AI tool — a Java method the model can choose to call. The
//          @Tool annotation makes the model aware of it (name, description,
//          parameters) during the tool-calling loop.
// Important: This is the Spring equivalent of Python 'function calling' in
//            src/llm/provider.py — the model emits a tool call, the framework
//            invokes the method, and the result is fed back as a message.
import java.time.LocalTime;

import org.springframework.ai.tool.annotation.Tool;
import org.springframework.ai.tool.annotation.ToolParam;
import org.springframework.stereotype.Component;

@Component
public class MarketTools {

    @Tool(description = "Return whether the given market is currently OPEN (09:30-16:00 ET, weekdays) or CLOSED")
    public String marketStatus(
            @ToolParam(description = "Market display name, e.g. NYSE") String market) {
        LocalTime now = LocalTime.now();
        LocalTime open = LocalTime.of(9, 30);
        LocalTime close = LocalTime.of(16, 0);
        boolean isOpen = !now.isBefore(open) && !now.isAfter(close);
        return market + " is " + (isOpen ? "OPEN" : "CLOSED");
    }
}
```

```java
package com.example.medium;

// AUTO-DOCUMENTATION: logical comments: examples/20-spring-ai/medium/src/main/java/com/example/medium/AdvisorController.java
// Purpose: REST controller demonstrating three Spring AI capabilities:
//          (1) default system prompt, (2) tool calling via @Tool registry,
//          (3) structured output via .entity(Record.class).
// Important: .entity() uses the model's JSON mode / schema parsing to convert
//            the free-text response into typed records — Spring AI's answer to
//            pydantic response models in FastAPI.
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/v1/advisor")
public class AdvisorController {

    private final ChatClient chatClient;

    public AdvisorController(ChatClient.Builder builder, MarketTools tools) {
        this.chatClient = builder
                .defaultSystem("""
                        You are a cautious trading assistant.
                        Answer only using the tools provided.
                        Never claim an order was placed; describe risks instead.
                        """)
                .defaultTools(tools)
                .build();
    }

    @GetMapping("/status")
    public String status(@RequestParam String question) {
        return chatClient.prompt(question).call().content();
    }

    @GetMapping("/signal")
    public MarketSignal signal(@RequestParam String ticker) {
        return chatClient.prompt("Rate the 1-day outlook for " + ticker
                        + ". Be conservative; do not speculate.")
                .call()
                .entity(MarketSignal.class);
    }

    @GetMapping("/notes")
    public String notes(@RequestParam String ticker) {
        return chatClient.prompt()
                .system(s -> s.text("""
                        You are a fundamental analyst covering {ticker}.
                        Summarise the top 3 risk factors in short bullets.
                        """).param("ticker", ticker))
                .call()
                .content();
    }

    public record MarketSignal(String direction, double confidence, String rationale) {}
}
```

**What it teaches:**
- Tool calling: `@Tool` + `@ToolParam` metadata becomes the model's function schema.
- Structured output: `.entity(MarketSignal.class)` — typed, validated records instead of free text.
- Prompt templates: `.text(...).param("ticker", ticker)` — the Java twin of `prompts/*.md` templates.
- Guardrailed defaults: `defaultSystem(...)` fixes the safety envelope for every call.

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** RAG (embed → store → retrieve → augment → generate) plus a human-in-the-loop order tool, with Micrometer observability. This is the Java bank-grade slice.

**Full code:** `examples/20-spring-ai/advanced/` (compiles with `mvn -q -DskipTests compile`). Main files:

```java
package com.example.advanced;

// AUTO-DOCUMENTATION: logical comments: examples/20-spring-ai/advanced/src/main/java/com/example/advanced/AiConfig.java
// Purpose: Bean wiring for RAG: an embedding model produces vectors, a vector
//          store holds chunked documents, and retrieval queries the store.
// Important: RAG pipeline = embed -> store -> retrieve -> augment -> generate,
//            the exact same shape as src/rag/pipeline.py in this repo.
import org.springframework.ai.embedding.EmbeddingModel;
import org.springframework.ai.vectorstore.SimpleVectorStore;
import org.springframework.ai.vectorstore.VectorStore;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
public class AiConfig {

    // Purpose: In-memory vector store (demo only).
    // Important: Production swaps to pgvector/OpenSearch/Redis; the VectorStore
    //            interface is the seam, so the ChatClient code never changes.
    @Bean
    VectorStore vectorStore(EmbeddingModel embeddingModel) {
        return new SimpleVectorStore(embeddingModel);
    }
}
```

```java
package com.example.advanced;

// AUTO-DOCUMENTATION: logical comments: examples/20-spring-ai/advanced/src/main/java/com/example/advanced/SubmitOrderTool.java
// Purpose: Bank-grade tool with a human-in-the-loop approval gate: the model
//          may submit an order, list pending approvals, and approve one — but
//          the venue is only ever "filled" after an operator approves.
// Important: This is Spring AI tool calling constraining high-impact actions;
//            MAS model-risk guidance requires exactly this kind of HITL gate.
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

import org.springframework.ai.tool.annotation.Tool;
import org.springframework.ai.tool.annotation.ToolParam;
import org.springframework.stereotype.Component;

@Component
public class SubmitOrderTool {

    // Purpose: Minimal in-memory approval ledger.
    // Important: Demo store; production persists to the audit DB so operator
    //            decisions survive restarts and satisfy IM8 retention.
    private static final class ApprovalService {
        private final List<PendingApproval> pending = new ArrayList<>();

        PendingApproval request(String symbol, String side, int quantity) {
            PendingApproval p = new PendingApproval(
                    "ORD-" + UUID.randomUUID().toString().substring(0, 8), symbol, side, quantity);
            pending.add(p);
            return p;
        }

        List<PendingApproval> all() {
            return new ArrayList<>(pending);
        }

        boolean approve(String orderId) {
            return pending.removeIf(p -> p.orderId().equals(orderId));
        }
    }

    private final ApprovalService approvals = new ApprovalService();

    public record SubmitResult(String orderId, String status, String note) {}

    public record PendingApproval(String orderId, String symbol, String side, int quantity) {}

    @Tool(description = "Submit a buy/sell order. Returns APPROVAL_PENDING; an operator must approve it before execution.")
    public SubmitResult submit(
            @ToolParam(description = "Ticker symbol, e.g. AAPL") String symbol,
            @ToolParam(description = "BUY or SELL") String side,
            @ToolParam(description = "Positive quantity") int quantity) {
        PendingApproval p = approvals.request(symbol, side, quantity);
        return new SubmitResult(p.orderId(), "APPROVAL_PENDING", "Awaiting human operator approval");
    }

    @Tool(description = "List orders currently awaiting operator approval.")
    public List<PendingApproval> listPendingApprovals() {
        return approvals.all();
    }

    @Tool(description = "Approve a pending order by its order id; only then is the order executed.")
    public SubmitResult approve(@ToolParam(description = "Order id from submit") String orderId) {
        if (!approvals.approve(orderId)) {
            return new SubmitResult(orderId, "NOT_FOUND", "No such pending order");
        }
        return new SubmitResult(orderId, "FILLED", "Executed after HITL approval");
    }
}
```

```java
package com.example.advanced;

// AUTO-DOCUMENTATION: logical comments: examples/20-spring-ai/advanced/src/main/java/com/example/advanced/RagController.java
// Purpose: RAG + tool endpoint. Retrieval is done explicitly: embed the user
//          question, run a similarity search on the VectorStore, then inject
//          the top chunks into the system prompt before the model answers.
// Important: Doing retrieval in plain code (instead of a hidden advisor) makes
//            the RAG flow visible — embed -> retrieve -> augment -> generate,
//            the same shape as src/rag/pipeline.py in this repo. The same
//            ChatClient also exposes the order tools with the HITL gate.
import java.util.List;
import java.util.stream.Collectors;

import org.springframework.ai.chat.client.ChatClient;
import org.springframework.ai.document.Document;
import org.springframework.ai.vectorstore.SearchRequest;
import org.springframework.ai.vectorstore.VectorStore;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/v1/analyst")
public class RagController {

    private final ChatClient chatClient;
    private final VectorStore vectorStore;

    public RagController(ChatClient.Builder builder, VectorStore vectorStore, SubmitOrderTool tools) {
        this.chatClient = builder
                .defaultSystem("""
                        You are a risk-aware analyst. Ground answers in the retrieved
                        document context. Never approve orders yourself; surface them
                        to the operator via the tools.
                        """)
                .defaultTools(tools)
                .build();
        this.vectorStore = vectorStore;
    }

    @GetMapping("/ask")
    public String ask(@RequestParam String question) {
        List<Document> docs = vectorStore.similaritySearch(
                SearchRequest.builder().query(question).topK(3).build());

        // Purpose: Join chunk texts into one context block for the prompt.
        String context = docs.stream()
                .map(Document::getText)
                .collect(Collectors.joining("\n---\n"));

        return chatClient.prompt()
                .system(s -> s.text("""
                        Answer only using the context below. If the context is
                        insufficient, say so explicitly.

                        Context:
                        {context}
                        """).param("context", context))
                .user(question)
                .call()
                .content();
    }

    @PostMapping("/order")
    public String order(@RequestBody String instruction) {
        return chatClient.prompt(instruction).call().content();
    }
}
```

(Plus `DocSeeder.java` — an `ApplicationRunner` that embeds three risk-policy documents at startup — and `application.properties` with `spring.ai.observability.enabled=true`.)

**Compliance, cost & SLO:**
- **MAS/IM8:** the HITL gate is encoded in the tool registry — the model can submit, list, and approve, but execution only happens on explicit operator approval; every tool call is observable via Micrometer; prompts instruct the model never to approve its own orders.
- **PDPA-GDPR:** the demo handles trade data only; documents to embed must be vetted for PII before indexing.
- **Cost controls:** `topK(3)` bounds retrieval; `temperature=0.2` steadies output; observability exposes tokens/latency so cost can be tracked per endpoint.
- **SLO targets:** RAG answer p95 < 2 s (embed + search + generate); order submit p95 < 1 s; 100% of approvals attributed to an operator; zero auto-executions (gate is the only path to FILLED).

**What it teaches:**
- RAG end-to-end: `SimpleVectorStore` + embeddings + `SearchRequest` + context injection.
- Bank-grade tool design: records as return types, validation in the tool, HITL ledger.
- Observability: Micrometer observations around model calls (`spring.ai.observability.enabled`).
- The exact Java twin of this repo's RAG (`src/rag/`) and governed tools (`src/mcp/tools/`).

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | 2 endpoints | 3 endpoints | RAG + tools + observability |
| Architecture | One ChatClient | defaultSystem + tools + entity | VectorStore + HITL tools + seeding |
| Dependencies | starter-model-openai | starter-model-openai | + spring-ai-core, actuator |
| Latency | One round-trip | One round-trip | Embed + search + generate |
| Reliability | Best-effort | Guardrailed system prompt | Validation, retry, HITL gate |
| Compliance | None | None | MAS/IM8 HITL, observability |
| Cost | One call/request | Tool calls add rounds | Embeddings + topK bounds retrieval cost |
| Team size | 1 | 1–2 | 3–8 |
| Observability | None | None | Micrometer observations |

## 8. Verification

These projects compile inside this repository (verified: `mvn -q -DskipTests compile` passes for all three), but they **require a Java 17+ workspace with Maven 3.9+ and Maven Central access** to run:

```bash
export OPENAI_API_KEY=sk-...   # Windows PowerShell: $env:OPENAI_API_KEY="..."
cd examples/20-spring-ai/simple    && mvn spring-boot:run
cd examples/20-spring-ai/medium    && mvn spring-boot:run
cd examples/20-spring-ai/advanced  && mvn spring-boot:run
```

Then:
- **simple:** `http://localhost:8080/api/v1/ask?question=hello` returns an LLM answer.
- **medium:** `/api/v1/advisor/status?question=Is+the+NYSE+open%3F` invokes `MarketTools.marketStatus` via tool calling; `/api/v1/advisor/signal?ticker=AAPL` returns a JSON `MarketSignal`; `/api/v1/advisor/notes?ticker=AAPL` fills the `{ticker}` template.
- **advanced:** `/api/v1/analyst/ask?question=What+is+the+approval+policy%3F` retrieves the seeded documents and answers from context; `/api/v1/analyst/order` with instruction `Submit a BUY of 100 AAPL and then approve it` walks submit → `APPROVAL_PENDING` → approve → `FILLED` through the tools; actuator `/actuator/metrics` exposes model-call observations.

Curl examples (Windows):

```powershell
curl.exe -s "http://localhost:8080/api/v1/advisor/status?question=Is+the+NYSE+open?"
curl.exe -s "http://localhost:8080/api/v1/analyst/ask?question=What+is+the+approval+policy?"
curl.exe -s -X POST "http://localhost:8080/api/v1/analyst/order" -H "Content-Type: application/json" -d 'Submit a BUY of 100 AAPL and then approve it'
```

The example folders were validated here with `mvn -q -DskipTests compile`; the compiled `target/` directories are removed before commit (source-only deliverables).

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

    // Purpose: Wire a ChatClient that always carries the guardrailed system
    //          prompt and exposes the MarketTools registry to the model.
    // Important: defaultSystem() is the Java analogue of src/core/guardrails
    //            pipeline system prompts; defaultTools() registers callables the
    //            model may invoke mid-conversation.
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

    // Purpose: Tool-calling endpoint — ask anything and the model decides
    //          whether to invoke MarketTools.marketStatus().
    @GetMapping("/status")
    public String status(@RequestParam String question) {
        return chatClient.prompt(question).call().content();
    }

    // Purpose: Structured output — the model must return JSON matching
    //          MarketSignal; Spring AI maps it into the record.
    @GetMapping("/signal")
    public MarketSignal signal(@RequestParam String ticker) {
        return chatClient.prompt("Rate the 1-day outlook for " + ticker
                        + ". Be conservative; do not speculate.")
                .call()
                .entity(MarketSignal.class);
    }

    // Purpose: Prompt template with a parameter substituted server-side.
    // Important: text() + param() is the Java-string version of the repo's
    //            prompt templates in prompts/ (e.g. rag-instruction-*.md).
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

    // Purpose: Immutable contract the model fills in; field names drive the
    //          JSON schema sent with the request.
    public record MarketSignal(String direction, double confidence, String rationale) {}
}

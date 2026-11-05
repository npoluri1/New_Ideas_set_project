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

    // Purpose: Build one ChatClient from the auto-configured builder.
    // Important: ChatClient.Builder is the entry abstraction; build() creates a
    //            client bound to the configured ChatModel.
    public ChatController(ChatClient.Builder builder) {
        this.chatClient = builder.build();
    }

    // Purpose: Simple prompt-and-return-text flow (LLM call, no memory, no tools).
    // Important: prompt() starts a Prompt, call() executes the model request,
    //            content() unwraps the assistant message text.
    @GetMapping("/ask")
    public String ask(@RequestParam(defaultValue = "Explain what Spring AI is in one sentence") String question) {
        return chatClient.prompt(question).call().content();
    }

    // Purpose: Chat-style endpoint accepting a raw JSON string body.
    @PostMapping("/chat")
    public String chat(@RequestBody String message) {
        return chatClient.prompt(message).call().content();
    }
}

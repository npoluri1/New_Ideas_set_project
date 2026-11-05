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

    // Purpose: Deterministic market-open check the model cannot guess.
    // Important: Return values are converted to JSON and sent back to the model;
    //            keep them serialisable and compact.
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

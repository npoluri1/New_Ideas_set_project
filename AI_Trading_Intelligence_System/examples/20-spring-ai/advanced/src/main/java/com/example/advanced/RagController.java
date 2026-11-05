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

    // Purpose: Wire a guardrailed ChatClient with order tools, plus the vector
    //          store used for explicit retrieval.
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

    // Purpose: RAG ask — retrieve top-3 relevant documents, inject as context,
    //          then let the model answer.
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

    // Purpose: Drive the order workflow through the model (submit/approve via tools).
    @PostMapping("/order")
    public String order(@RequestBody String instruction) {
        return chatClient.prompt(instruction).call().content();
    }
}

package com.example.advanced;

// AUTO-DOCUMENTATION: logical comments: examples/20-spring-ai/advanced/src/main/java/com/example/advanced/DocSeeder.java
// Purpose: Seed demo documents into the VectorStore at startup so the RAG
//          endpoint has context to retrieve (the repo equivalent of
//          main.py seeding RAG docs on startup).
// Important: ApplicationRunner runs once after context refresh; chunks are
//            embedded with the configured OpenAI embedding model.
import org.springframework.ai.document.Document;
import org.springframework.ai.vectorstore.VectorStore;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.stereotype.Component;

import java.util.List;

@Component
public class DocSeeder implements ApplicationRunner {

    private final VectorStore vectorStore;

    public DocSeeder(VectorStore vectorStore) {
        this.vectorStore = vectorStore;
    }

    @Override
    public void run(ApplicationArguments args) {
        List<Document> docs = List.of(
                new Document("Risk policy: discretionary orders above USD 50k always require a second-person approval."),
                new Document("Market hours: US equities trade 09:30-16:00 ET; orders outside hours queue for next open."),
                new Document("Compliance: all orders must carry an audit record with actor, action, and timestamp.")
        );
        vectorStore.add(docs);
        System.out.println("[DocSeeder] indexed " + docs.size() + " documents");
    }
}

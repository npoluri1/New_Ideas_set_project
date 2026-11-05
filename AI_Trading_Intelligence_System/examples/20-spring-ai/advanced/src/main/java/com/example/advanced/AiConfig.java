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

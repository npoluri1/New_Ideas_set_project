package com.example.simple;

// AUTO-DOCUMENTATION: logical comments: examples/20-spring-ai/simple/src/main/java/com/example/simple/SpringAiSimpleApplication.java
// Purpose: Spring Boot entry point; component scan picks up the controller.
// Execution guide: run with `mvn spring-boot:run`; requires OPENAI_API_KEY.
// Important: Equiv to main.py's uvicorn.run(...) — the bootstrapping shell
//            around the app the framework wires for you.
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class SpringAiSimpleApplication {

    public static void main(String[] args) {
        SpringApplication.run(SpringAiSimpleApplication.class, args);
    }
}

# AUTO-DOCUMENTATION: logical comments: examples/11-langchain/simple.py
# Purpose: Minimal runnable chain: PromptTemplate | FakeLLM | StrOutputParser
#          composed with a pipe operator (the LCEL idea, implemented natively).
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from typing import Any


# Purpose: Define the class `Runnable` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class Runnable:
    """Base abstraction: anything with an invoke() and a pipe operator.

    The pipe (`|`) composes two runnables so the output of the left becomes the
    input of the right — this is the core idea behind LangChain's LCEL.
    """

    def invoke(self, inputs: Any) -> Any:
        raise NotImplementedError

    def __or__(self, other: "Runnable") -> "Runnable":
        return RunnableSequence(self, other)


# Purpose: Define the class `RunnableSequence` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RunnableSequence(Runnable):
    """Two runnables run in order; the first's output feeds the second."""

    def __init__(self, first: Runnable, second: Runnable):
        self.first = first
        self.second = second

    def invoke(self, inputs: Any) -> Any:
        return self.second.invoke(self.first.invoke(inputs))


# Purpose: Define the class `PromptTemplate` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class PromptTemplate(Runnable):
    """Formats a string template with named inputs -> a single prompt string."""

    def __init__(self, template: str):
        self.template = template

    def invoke(self, inputs: dict) -> str:
        return self.template.format(**inputs)


# Purpose: Define the class `FakeLLM` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class FakeLLM(Runnable):
    """Deterministic stand-in for a real model; returns dicts like real clients."""

    def invoke(self, prompt: str) -> dict:
        return {"text": f"analysis for: {prompt}", "tokens": len(prompt) // 4}


# Purpose: Define the class `StrOutputParser` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class StrOutputParser(Runnable):
    """Extracts the text field from an LLM-style result dict."""

    def invoke(self, result: dict) -> str:
        return result["text"]


# Purpose: Define the function `main` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def main():
    chain = PromptTemplate("Summarize {topic} for {audience}.") | FakeLLM() | StrOutputParser()
    output = chain.invoke({"topic": "MCP protocol", "audience": "a bank risk officer"})
    print(output)
    print("steps in chain: 3 (template -> llm -> parser)")


if __name__ == "__main__":
    main()

# AUTO-DOCUMENTATION: logical comments: examples/11-langchain/medium.py
# Purpose: Runnable chain with conversation memory, a search tool, and callbacks,
#          persisted to disk (the LangChain toolkit idea in pure stdlib).
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import json
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


# Purpose: Define the class `CallbackHandler` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class CallbackHandler:
    """Receives lifecycle events so chains can be traced and observed."""

    def __init__(self):
        self.events: List[Dict[str, Any]] = []

    def on_chain_start(self, name: str, inputs: Any) -> None:
        self.events.append({"event": "start", "name": name,
                            "ts": time.time(), "inputs": str(inputs)[:120]})

    def on_chain_end(self, name: str, outputs: Any) -> None:
        self.events.append({"event": "end", "name": name,
                            "ts": time.time(), "outputs": str(outputs)[:120]})


# Purpose: Define the class `Runnable` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class Runnable:
    def __init__(self, name: str = "", callbacks: Optional[List[CallbackHandler]] = None):
        self.name = name or self.__class__.__name__
        self.callbacks = callbacks or []

    def _emit(self, event: str, payload: Any) -> None:
        for cb in self.callbacks:
            if event == "start":
                cb.on_chain_start(self.name, payload)
            else:
                cb.on_chain_end(self.name, payload)

    def invoke(self, inputs: Any) -> Any:
        raise NotImplementedError

    def __or__(self, other: "Runnable") -> "Runnable":
        return RunnableSequence(self, other)


# Purpose: Define the class `RunnableSequence` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RunnableSequence(Runnable):
    def __init__(self, first: Runnable, second: Runnable):
        super().__init__(name=f"{first.name}|{second.name}",
                         callbacks=first.callbacks or second.callbacks)
        self.first = first
        self.second = second

    def invoke(self, inputs: Any) -> Any:
        self._emit("start", inputs)
        first_out = self.first.invoke(inputs)
        if isinstance(first_out, dict) and isinstance(inputs, dict):
            merged = {**inputs, **first_out}
        else:
            merged = {**inputs, "output": first_out} if isinstance(inputs, dict) \
                else {"output": first_out}
        result = self.second.invoke(merged)
        self._emit("end", result)
        return result


# Purpose: Define the class `PromptTemplate` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class PromptTemplate(Runnable):
    def __init__(self, template: str, callbacks=None):
        super().__init__(name="PromptTemplate", callbacks=callbacks)
        self.template = template

    def invoke(self, inputs: dict) -> str:
        return self.template.format(**inputs)


# Purpose: Define the class `FakeLLM` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class FakeLLM(Runnable):
    def __init__(self, callbacks=None):
        super().__init__(name="FakeLLM", callbacks=callbacks)

    def invoke(self, prompt: str) -> dict:
        return {"text": f"based on: {prompt}", "tokens": len(prompt) // 4}


# Purpose: Define the class `StrOutputParser` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class StrOutputParser(Runnable):
    def __init__(self, callbacks=None):
        super().__init__(name="StrOutputParser", callbacks=callbacks)

    def invoke(self, result: dict) -> str:
        return result["text"]


# Purpose: Define the class `Tool` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class Tool:
    """A named callable the chain can invoke (the 'tools' concept)."""

    def __init__(self, name: str, description: str, handler: Callable):
        self.name = name
        self.description = description
        self.handler = handler


# Purpose: Define the class `ConversationMemory` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ConversationMemory:
    """Scoped per-user history, persisted as JSONL for restart safety."""

    def __init__(self, path: str):
        self.path = Path(path)

    def add(self, user: str, role: str, content: str) -> None:
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"user": user, "role": role, "content": content,
                                     "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}) + "\n")

    def history(self, user: str, limit: int = 4) -> List[str]:
        if not self.path.exists():
            return []
        rows = [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines()
                if json.loads(line)["user"] == user]
        return [f"{r['role']}: {r['content']}" for r in rows[-limit:]]


# Purpose: Define the class `ToolUseChain` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ToolUseChain(Runnable):
    """A chain step that may call a registered tool before answering."""

    def __init__(self, tools: List[Tool], llm: FakeLLM, callbacks=None):
        super().__init__(name="ToolUseChain", callbacks=callbacks)
        self.tools = {t.name: t for t in tools}
        self.llm = llm

    def invoke(self, inputs: dict) -> dict:
        tool_name = inputs.get("tool")
        question = inputs.get("q") or inputs.get("question") or ""
        if tool_name in self.tools:
            tool_result = self.tools[tool_name].handler(**inputs.get("tool_args", {}))
            self._emit("start", {"tool": tool_name, "result": str(tool_result)[:120]})
            return {"text": self.llm.invoke(f"{question} tool said {tool_result}")["text"]}
        return {"text": self.llm.invoke(question)["text"]}


# Purpose: Define the function `_remove` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _remove(path: str) -> None:
    """Best-effort delete with retries (Windows AV may briefly lock files)."""
    for _ in range(5):
        try:
            Path(path).unlink(missing_ok=True)
            return
        except PermissionError:
            time.sleep(0.1)


# Purpose: Define the function `main` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def main():
    path = "langchain_medium_memory.jsonl"
    callbacks = [CallbackHandler()]
    memory = ConversationMemory(path)

    def search(query: str = "") -> Dict[str, Any]:
        return {"top_result": f"document about {query}", "score": 0.93}

    tool = Tool("search", "Search the knowledge base", search)

    chain = PromptTemplate("Q: {q}\nAnswer concisely.", callbacks=callbacks)
    chain = chain | ToolUseChain([tool], FakeLLM(), callbacks) | StrOutputParser(callbacks)

    for question in ["What is MCP?", "How does RAG work?"]:
        answer = chain.invoke({"q": question, "tool": "search", "tool_args": {"query": question}})
        print(f"Q: {question}\nA: {answer}\n")
        memory.add("alice", "user", question)
        memory.add("alice", "assistant", answer)

    print("memory history:")
    for line in memory.history("alice"):
        print(" ", line)
    print("callback events:", len(callbacks[0].events))
    _remove(path)


if __name__ == "__main__":
    main()

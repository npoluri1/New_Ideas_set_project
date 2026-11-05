"""Researcher Agent — Gathers information via web search, RAG, and knowledge bases."""
# AUTO-DOCUMENTATION: logical comments: src/agents/researcher_agent.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import json
from typing import Any, Dict, Optional

from .base_agent import BaseAgent, AgentRole


# Purpose: Define the class `ResearcherAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ResearcherAgent(BaseAgent):
    def __init__(self, llm_caller=None, web_search_fn=None, rag_fn=None, name="researcher", **kwargs):
        super().__init__(
            role=AgentRole.RESEARCHER,
            name=name,
            description="Gathers and synthesizes information from web, databases, and knowledge bases.",
            llm_caller=llm_caller,
            **kwargs,
        )
        if web_search_fn:
            self.register_tool("web_search", web_search_fn, "Search the web for current information")
        if rag_fn:
            self.register_tool("rag_query", rag_fn, "Query the RAG knowledge base")

        self.register_tool("search_knowledge_base", self._search_kb, "Search internal knowledge base")
        self.register_tool("summarize_findings", self._summarize, "Summarize research findings")

    async def _search_kb(self, query: str = "", **kwargs) -> str:
        return json.dumps({"source": "knowledge_base", "query": query, "status": "searched"})

    async def _summarize(self, findings: str = "", **kwargs) -> str:
        return json.dumps({"summary": findings[:500], "status": "summarized"})

    async def think(self, task: str, context: Dict = None) -> str:
        prompt = (
            f"You are a research agent.\n"
            f"Task: {task}\n"
            f"Context: {json.dumps(context or {}, default=str)[:1500]}\n"
            f"Available tools:\n{self.get_tool_descriptions()}\n\n"
            f"Decide: search web, query knowledge base, summarize findings, or provide final answer.\n"
            f"Respond with JSON: {{\"thought\": \"...\", \"action\": \"tool_name\", \"action_input\": {{...}}}}"
        )
        if self.llm_caller:
            try:
                response = await self.llm_caller(prompt)
                content = response.get("content", "") if isinstance(response, dict) else str(response)
                try:
                    parsed = json.loads(content)
                    return json.dumps(parsed)
                except json.JSONDecodeError:
                    return json.dumps({"thought": content, "action": "final_answer", "action_input": {"answer": content}})
            except Exception:
                pass
        return json.dumps({
            "thought": "Researching",
            "action": "web_search",
            "action_input": {"query": task[:200]},
        })

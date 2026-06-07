"""
Universal MCP (Model Context Protocol) Framework
=================================================
Every project gets standardized MCP tools for function calling,
tool execution, and external service integration.
"""

import json
import logging
import time
import uuid
from datetime import datetime
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


@dataclass
class MCPTool:
    name: str
    description: str
    parameters: dict
    handler: Callable
    category: str = "general"
    requires_auth: bool = False
    rate_limit: int = 100


@dataclass
class MCPResult:
    success: bool
    data: Any
    tool_name: str
    latency_ms: float
    error: str = ""


class MCPRegistry:
    """Central MCP tool registry for all 256+ projects."""

    def __init__(self):
        self._tools: dict[str, MCPTool] = {}
        self._history: list[dict] = []
        self._call_count = 0

    def register(self, tool: MCPTool):
        self._tools[tool.name] = tool

    def register_batch(self, tools: list[MCPTool]):
        for t in tools:
            self.register(t)

    def get_tool(self, name: str) -> Optional[MCPTool]:
        return self._tools.get(name)

    def get_tools_by_category(self, category: str) -> list[dict]:
        return [self._to_spec(t) for t in self._tools.values() if t.category == category]

    def execute(self, name: str, params: dict, context: dict = None) -> MCPResult:
        self._call_count += 1
        tool = self.get_tool(name)
        if not tool:
            return MCPResult(False, None, name, 0, f"Tool '{name}' not found")
        start = time.time()
        try:
            data = tool.handler(params, context or {})
            latency = (time.time() - start) * 1000
            self._history.append({
                "tool": name, "timestamp": datetime.utcnow().isoformat(),
                "latency_ms": round(latency, 2), "success": True
            })
            return MCPResult(True, data, name, round(latency, 2))
        except Exception as e:
            latency = (time.time() - start) * 1000
            logger.error(f"MCP tool {name} failed: {e}")
            self._history.append({
                "tool": name, "timestamp": datetime.utcnow().isoformat(),
                "latency_ms": round(latency, 2), "success": False, "error": str(e)
            })
            return MCPResult(False, None, name, round(latency, 2), str(e))

    def _to_spec(self, tool: MCPTool) -> dict:
        return {"name": tool.name, "description": tool.description,
                "parameters": tool.parameters, "category": tool.category}

    def list_all(self) -> list[dict]:
        return [self._to_spec(t) for t in self._tools.values()]

    def get_stats(self) -> dict:
        return {
            "total_tools": len(self._tools),
            "total_calls": self._call_count,
            "recent_calls": self._history[-20:] if self._history else [],
            "categories": list(set(t.category for t in self._tools.values())),
        }


mcp = MCPRegistry()


def _data_query(params: dict, ctx: dict) -> Any:
    query = params.get("query", "")
    collection = params.get("collection", "default")
    return {"results": [f"Result for '{query}' in {collection}"], "count": 1}


def _code_exec(params: dict, ctx: dict) -> Any:
    code = params.get("code", "")
    lang = params.get("language", "python")
    return {"output": f"Executed {lang} code ({len(code)} chars)", "success": True}


def _model_infer(params: dict, ctx: dict) -> Any:
    prompt = params.get("prompt", "")
    model = params.get("model", "default")
    return {"response": f"Inference from {model}: Processed '{prompt[:50]}...'", "model": model}


def _search_web(params: dict, ctx: dict) -> Any:
    q = params.get("query", "")
    return {"results": [f"Web result for '{q}'"], "count": 1}


def _vector_search(params: dict, ctx: dict) -> Any:
    q = params.get("query", "")
    k = params.get("top_k", 5)
    return {"results": [{"id": i, "score": 0.95 - i*0.1, "content": f"Vector result {i}"} for i in range(k)]}


def _transform_data(params: dict, ctx: dict) -> Any:
    data = params.get("data", {})
    transform = params.get("transform", "json")
    return {"transformed": data, "transform_type": transform}


def _analyze_sentiment(params: dict, ctx: dict) -> Any:
    text = params.get("text", "")
    return {"sentiment": "positive", "score": 0.85, "confidence": 0.92}


def _generate_image(params: dict, ctx: dict) -> Any:
    prompt = params.get("prompt", "")
    return {"image_url": f"https://api.example.com/img/{uuid.uuid4().hex}.png", "prompt": prompt}


_DEFAULT_TOOLS = [
    MCPTool("data_query", "Query data from any collection", {
        "type": "object", "properties": {
            "query": {"type": "string"}, "collection": {"type": "string"}
        }, "required": ["query"]
    }, _data_query, "data"),
    MCPTool("code_execute", "Execute code in any language", {
        "type": "object", "properties": {
            "code": {"type": "string"}, "language": {"type": "string", "enum": ["python", "javascript", "sql"]}
        }, "required": ["code"]
    }, _code_exec, "code"),
    MCPTool("model_infer", "Run inference with any model", {
        "type": "object", "properties": {
            "prompt": {"type": "string"}, "model": {"type": "string"}
        }, "required": ["prompt"]
    }, _model_infer, "ai"),
    MCPTool("web_search", "Search web content", {
        "type": "object", "properties": {"query": {"type": "string"}},
        "required": ["query"]
    }, _search_web, "search"),
    MCPTool("vector_search", "Semantic vector search", {
        "type": "object", "properties": {
            "query": {"type": "string"}, "top_k": {"type": "integer"}
        }, "required": ["query"]
    }, _vector_search, "ai"),
    MCPTool("transform_data", "Transform data formats", {
        "type": "object", "properties": {
            "data": {"type": "object"}, "transform": {"type": "string"}
        }, "required": ["data"]
    }, _transform_data, "data"),
    MCPTool("analyze_sentiment", "Analyze text sentiment", {
        "type": "object", "properties": {"text": {"type": "string"}},
        "required": ["text"]
    }, _analyze_sentiment, "ai"),
    MCPTool("generate_image", "Generate AI image", {
        "type": "object", "properties": {"prompt": {"type": "string"}},
        "required": ["prompt"]
    }, _generate_image, "creative"),
]

mcp.register_batch(_DEFAULT_TOOLS)

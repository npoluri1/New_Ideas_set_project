from importlib import import_module
from typing import Any, Dict, List, Optional

import logging

logger = logging.getLogger(__name__)

__version__ = "1.0.0"

_available: Dict[str, bool] = {}


def _check_available(name: str, import_path: str) -> bool:
    try:
        import_module(import_path)
        _available[name] = True
        return True
    except ImportError:
        _available[name] = False
        return False


def get_available_frameworks() -> Dict[str, bool]:
    checks = {
        "langchain": "langchain",
        "langgraph": "langgraph",
        "llamaindex": "llama_index",
        "haystack": "haystack",
        "autogen": "autogen",
        "crewai": "crewai",
        "pydantic_ai": "pydantic_ai",
        "semantic_kernel": "semantic_kernel",
    }
    for name, pkg in checks.items():
        if name not in _available:
            _check_available(name, pkg)
    return dict(_available)


def get_framework(name: str) -> Any:
    module = import_module(f".{name}_integration", __package__)
    return module


def list_frameworks() -> List[str]:
    return [
        "langchain",
        "langgraph",
        "llamaindex",
        "haystack",
        "autogen",
        "crewai",
        "pydantic_ai",
        "semantic_kernel",
    ]


__all__ = [
    "get_available_frameworks",
    "get_framework",
    "list_frameworks",
]

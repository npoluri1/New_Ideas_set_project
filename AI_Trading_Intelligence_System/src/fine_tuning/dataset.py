"""Dataset Builder — Prepare datasets for fine-tuning from various sources."""
# AUTO-DOCUMENTATION: logical comments: src/fine_tuning/dataset.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import json
import logging
from typing import Any, Dict, List

log = logging.getLogger("dataset")


# Purpose: Define the class `DatasetBuilder` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class DatasetBuilder:
    def __init__(self):
        self._datasets: Dict[str, List[Dict]] = {}

    def build_from_conversations(self, conversations: List[Dict], dataset_name: str = "default") -> List[Dict]:
        formatted = []
        for conv in conversations:
            messages = conv.get("messages", [])
            if messages:
                formatted.append({
                    "instruction": messages[0].get("content", "") if messages else "",
                    "input": "",
                    "output": messages[-1].get("content", "") if len(messages) > 1 else "",
                    "messages": messages,
                })
        self._datasets[dataset_name] = formatted
        log.info(f"[DATASET] Built {len(formatted)} samples from conversations")
        return formatted

    def build_from_qa_pairs(self, pairs: List[Dict], dataset_name: str = "qa") -> List[Dict]:
        formatted = []
        for pair in pairs:
            formatted.append({
                "instruction": pair.get("question", ""),
                "input": pair.get("context", ""),
                "output": pair.get("answer", ""),
                "messages": [
                    {"role": "user", "content": pair.get("question", "")},
                    {"role": "assistant", "content": pair.get("answer", "")},
                ],
            })
        self._datasets[dataset_name] = formatted
        log.info(f"[DATASET] Built {len(formatted)} samples from QA pairs")
        return formatted

    def build_trading_dataset(self, trading_examples: List[Dict]) -> List[Dict]:
        formatted = []
        for ex in trading_examples:
            formatted.append({
                "instruction": f"Analyze this trading scenario: {ex.get('scenario', '')}",
                "input": json.dumps(ex.get("market_data", {})),
                "output": ex.get("analysis", ""),
                "messages": [
                    {"role": "user", "content": f"Scenario: {ex.get('scenario', '')}\nData: {json.dumps(ex.get('market_data', {}))}"},
                    {"role": "assistant", "content": ex.get("analysis", "")},
                ],
            })
        self._datasets["trading"] = formatted
        log.info(f"[DATASET] Built {len(formatted)} trading samples")
        return formatted

    def split(self, data: List[Dict], train_ratio: float = 0.8, val_ratio: float = 0.1) -> Dict:
        total = len(data)
        train_end = int(total * train_ratio)
        val_end = int(total * (train_ratio + val_ratio))
        return {"train": data[:train_end], "val": data[train_end:val_end], "test": data[val_end:]}

    def get_dataset(self, name: str) -> List[Dict]:
        return self._datasets.get(name, [])

    def stats(self) -> Dict:
        return {name: len(data) for name, data in self._datasets.items()}

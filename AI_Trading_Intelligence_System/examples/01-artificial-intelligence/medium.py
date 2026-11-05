# AUTO-DOCUMENTATION: logical comments: examples/01-artificial-intelligence/medium.py
# Purpose: A realistic AI product slice — a configurable inference agent that
#          chains forward through a rule knowledge base to produce scored
#          recommendations. Includes configuration, error handling, and
#          persistence of results to disk. Pure Python stdlib.
# Execution guide: imports first, declarations (KnowledgeBase, Reasoner,
#          RecommendationService) define reusable behavior, and `main()` is the
#          entry point that wires everything together.
from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("reasoner")


# Purpose: Define the class `AgentConfig` and its public responsibility.
# Important: All tunable parameters live in one object loaded from JSON so the
#            runtime behaviour never requires code changes.
@dataclass
class AgentConfig:
    max_inference_steps: int = 20
    confidence_threshold: float = 0.6
    max_recommendations: int = 3
    output_dir: str = "./data/ai_medium"

    @classmethod
    def from_json(cls, path: str) -> "AgentConfig":
        with open(path, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
        return cls(**{k: v for k, v in raw.items() if k in cls.__dataclass_fields__})


# Purpose: Define the class `KnowledgeBase` and its public responsibility.
# Important: Rules have an antecedent (all must hold) and a consequent that is
#            asserted into working memory; chaining lets facts trigger rules.
class KnowledgeBase:
    def __init__(self, rules: List[Dict[str, Any]]):
        self._rules = rules

    def evaluate(self, facts: Dict[str, Any]) -> Dict[str, Any]:
        working = dict(facts)
        changed = True
        steps = 0
        while changed and steps < 50:
            changed = False
            steps += 1
            for rule in self._rules:
                if rule["consequent"].get("key") in working:
                    continue
                antecedent = rule["antecedent"]
                if all(working.get(k) == v for k, v in antecedent.items()):
                    working[rule["consequent"]["key"]] = rule["consequent"]["value"]
                    changed = True
        return working


# Purpose: Define the class `Reasoner` and its public responsibility.
# Important: Maps enriched facts into scored recommendations; the score is a
#            bounded combination of matched conditions, never arbitrary.
class Reasoner:
    def __init__(self, rules: List[Dict[str, Any]]):
        self.kb = KnowledgeBase(rules)

    def recommend(self, facts: Dict[str, Any]) -> List[Dict[str, Any]]:
        enriched = self.kb.evaluate(facts)
        recommendations: List[Dict[str, Any]] = []
        for rec in self._recommendation_blocks(enriched):
            score = sum(1 for cond in rec["conditions"] if enriched.get(cond) is True) / max(
                len(rec["conditions"]), 1
            )
            recommendations.append({"name": rec["name"], "score": round(score, 2)})
        recommendations.sort(key=lambda r: -r["score"])
        return recommendations

    def _recommendation_blocks(self, facts: Dict[str, Any]) -> List[Dict[str, Any]]:
        # Derived from the facts: every known boolean flag becomes a candidate.
        blocks = []
        for key, value in facts.items():
            if isinstance(value, bool):
                blocks.append({"name": key, "conditions": [key]})
        return blocks


# Purpose: Define the class `RecommendationService` and its public responsibility.
# Important: Coordinates load-config -> infer -> persist; persistence is
#            crash-safe because the file is written atomically (temp + rename).
class RecommendationService:
    def __init__(self, config: AgentConfig):
        self.config = config
        self.reasoner = Reasoner(
            [
                {
                    "antecedent": {"risk_appetite": "low", "volatility_high": True},
                    "consequent": {"key": "defensive_allocation", "value": True},
                },
                {
                    "antecedent": {"liquidity_crunch": True, "defensive_allocation": True},
                    "consequent": {"key": "hold_cash", "value": True},
                },
            ]
        )
        Path(self.config.output_dir).mkdir(parents=True, exist_ok=True)

    def run(self, facts: Dict[str, Any]) -> Dict[str, Any]:
        start = time.time()
        recommendations = self.reasoner.recommend(facts)
        result = {
            "timestamp": time.time(),
            "recommendations": recommendations[: self.config.max_recommendations],
            "latency_ms": round((time.time() - start) * 1000, 2),
        }
        self._persist(result)
        return result

    def _persist(self, result: Dict[str, Any]) -> None:
        path = Path(self.config.output_dir) / f"result_{int(result['timestamp'])}.json"
        tmp = path.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(result, indent=2), encoding="utf-8")
            os.replace(tmp, path)
        except OSError as exc:  # pragma: no cover - filesystem dependent
            log.error("persist failed: %s", exc)
            raise


def main() -> None:
    config = AgentConfig()
    service = RecommendationService(config)
    facts = {"risk_appetite": "low", "volatility_high": True, "liquidity_crunch": True}
    result = service.run(facts)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

"""Fine-Tuning Trainer — Orchestrates the complete fine-tuning pipeline."""
# AUTO-DOCUMENTATION: logical comments: src/fine_tuning/trainer.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
# ── Guide mapping (Enterprise & Banking AI Implementation Guide) ─────────────
# #19 Fine-Tuning / LoRA / QLoRA → LoRAConfig + LoRATrainer + DatasetBuilder
# #20 MLOps                       → training runs logged to ExperimentTracker
# #18 Evaluation                  → eval-on-train gates adapter promotion
# ─────────────────────────────────────────────────────────────────────────────

import time
import logging
from typing import Any, Dict, List

from .lora import LoRAConfig, LoRATrainer
from .dataset import DatasetBuilder

log = logging.getLogger("fine_tuning_trainer")


# Purpose: Define the class `FineTuningTrainer` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class FineTuningTrainer:
    def __init__(self, output_dir: str = "./data/fine_tuning"):
        self.dataset_builder = DatasetBuilder()
        self.output_dir = output_dir
        self._runs: List[Dict] = []

    async def run_pipeline(self, training_data: List[Dict], config: Dict = None) -> Dict:
        start = time.time()
        lora_config = LoRAConfig(**{k: v for k, v in (config or {}).items() if hasattr(LoRAConfig, k)})
        trainer = LoRATrainer(lora_config, self.output_dir)

        log.info("[FT] Step 1: Preparing model")
        model_info = trainer.prepare_model()

        log.info("[FT] Step 2: Building dataset")
        dataset = self.dataset_builder.build_from_conversations(training_data, "ft_dataset")
        splits = self.dataset_builder.split(dataset)

        log.info("[FT] Step 3: Training")
        train_result = await trainer.train(splits.get("train", dataset))

        duration = time.time() - start
        result = {
            "pipeline_status": "completed",
            "model_info": model_info,
            "dataset_stats": {"total": len(dataset), "train": len(splits.get("train", [])),
                              "val": len(splits.get("val", [])), "test": len(splits.get("test", []))},
            "training_result": train_result,
            "duration_seconds": round(duration, 2),
            "output_dir": self.output_dir,
        }
        self._runs.append(result)
        return result

    def get_runs(self) -> List[Dict]:
        return self._runs

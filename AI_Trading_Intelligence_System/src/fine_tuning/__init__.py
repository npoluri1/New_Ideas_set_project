"""Fine-Tuning Pipeline — LoRA/QLoRA training, dataset preparation, and model management."""
# AUTO-DOCUMENTATION: logical comments: src/fine_tuning/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from .lora import LoRAConfig, LoRATrainer
from .dataset import DatasetBuilder
from .trainer import FineTuningTrainer

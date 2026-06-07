from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

__all__ = [
    "AxolotlConfigBuilder",
    "UnslothTrainer",
    "PEFTModel",
    "QLoRAConfig",
    "DeepSpeedTrainer",
    "available_tools",
]

_TOOLS: dict[str, bool] = {}

try:
    import axolotl  # noqa: F401
    _TOOLS["axolotl"] = True
except ImportError:
    _TOOLS["axolotl"] = False

if _TOOLS["axolotl"]:
    from .axolotl_config import AxolotlConfigBuilder
else:
    logger.warning("Axolotl not available")

try:
    import unsloth  # noqa: F401
    _TOOLS["unsloth"] = True
except ImportError:
    _TOOLS["unsloth"] = False

if _TOOLS["unsloth"]:
    from .unsloth_trainer import UnslothTrainer
else:
    logger.warning("Unsloth not available")

try:
    import peft  # noqa: F401
    _TOOLS["peft"] = True
except ImportError:
    _TOOLS["peft"] = False

if _TOOLS["peft"]:
    from .peft_lora import PEFTModel, QLoRAConfig
else:
    logger.warning("PEFT not available")

try:
    import deepspeed  # noqa: F401
    _TOOLS["deepspeed"] = True
except ImportError:
    _TOOLS["deepspeed"] = False

if _TOOLS["deepspeed"]:
    from .deepspeed_trainer import DeepSpeedTrainer
else:
    logger.warning("DeepSpeed not available")


def available_tools() -> dict[str, bool]:
    return dict(_TOOLS)

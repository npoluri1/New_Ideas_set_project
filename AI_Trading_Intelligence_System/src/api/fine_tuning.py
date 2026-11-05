"""Fine-Tuning API Routes — Dataset preparation and training management."""
# AUTO-DOCUMENTATION: logical comments: src/api/fine_tuning.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from typing import Any, Dict, List
from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/fine-tuning", tags=["fine-tuning"])

_trainer = None


# Purpose: Define the function `init_ft_routes` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def init_ft_routes(trainer):
    global _trainer
    _trainer = trainer


# Purpose: Define the class `FTTrainRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class FTTrainRequest(BaseModel):
    training_data: List[Dict[str, Any]]
    config: Dict[str, Any] = {}


# Purpose: Define the async function `start_training` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/train")
async def start_training(req: FTTrainRequest):
    if not _trainer:
        return {"status": "error", "message": "Trainer not initialized"}
    result = await _trainer.run_pipeline(req.training_data, req.config)
    return {"status": "success", **result, "timestamp": datetime.now().isoformat()}


# Purpose: Define the async function `list_runs` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/runs")
async def list_runs():
    if not _trainer:
        return {"runs": []}
    return {"runs": _trainer.get_runs()}


# Purpose: Define the async function `default_config` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/config/defaults")
async def default_config():
    from src.fine_tuning.lora import LoRAConfig
    return LoRAConfig().model_dump()

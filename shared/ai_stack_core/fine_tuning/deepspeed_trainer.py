from __future__ import annotations

import json
import logging
import os
import subprocess
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class ZeROStage(int, Enum):
    ZERO_0 = 0
    ZERO_1 = 1
    ZERO_2 = 2
    ZERO_3 = 3


class OffloadDevice(str, Enum):
    CPU = "cpu"
    NVME = "nvme"
    NONE = "none"


@dataclass
class DeepSpeedConfig:
    zero_stage: ZeROStage = ZeROStage.ZERO_2
    offload_device: OffloadDevice = OffloadDevice.NONE
    offload_param_pin_memory: bool = True
    offload_optimizer_pin_memory: bool = True
    nvme_path: str = "/nvme"
    nvme_buffer_count: int = 5
    gradient_accumulation_steps: int = 4
    gradient_clipping: float = 1.0
    train_batch_size: int = 16
    train_micro_batch_size_per_gpu: int = 4
    fp16_enabled: bool = False
    bf16_enabled: bool = True
    zero_optimization: Optional[Dict[str, Any]] = None
    optimizer_type: str = "AdamW"
    optimizer_params: Dict[str, float] = field(default_factory=lambda: {"lr": 2e-5, "betas": [0.9, 0.999], "eps": 1e-8, "weight_decay": 0.0})
    scheduler_type: str = "WarmupLR"
    scheduler_params: Dict[str, Any] = field(default_factory=lambda: {"warmup_min_lr": 0, "warmup_max_lr": 2e-5, "warmup_num_steps": 1000})
    steps_per_print: int = 100
    wall_clock_breakdown: bool = False
    autotuning: Dict[str, Any] = field(default_factory=dict)
    communication_data_type: Optional[str] = None
    elastic: bool = False


class DeepSpeedZeROConfigBuilder:
    @staticmethod
    def build_zero_2(cpu_offload: bool = False) -> Dict[str, Any]:
        config = {
            "zero_optimization": {
                "stage": 2, "allgather_partitions": True, "allgather_bucket_size": 5e8,
                "overlap_comm": True, "reduce_scatter": True, "reduce_bucket_size": 5e8,
                "contiguous_gradients": True,
            },
            "gradient_accumulation_steps": 4, "gradient_clipping": 1.0,
            "train_batch_size": 16, "train_micro_batch_size_per_gpu": 4,
        }
        if cpu_offload:
            config["zero_optimization"]["offload_optimizer"] = {"device": "cpu", "pin_memory": True}
        return config

    @staticmethod
    def build_zero_3(cpu_offload: bool = False, nvme_offload: bool = False) -> Dict[str, Any]:
        config = {
            "zero_optimization": {
                "stage": 3, "allgather_partitions": True, "allgather_bucket_size": 5e8,
                "overlap_comm": True, "reduce_scatter": True, "reduce_bucket_size": 5e8,
                "contiguous_gradients": True, "stage3_max_live_parameters": 1e9,
                "stage3_max_reuse_distance": 1e9, "stage3_prefetch_bucket_size": 5e8,
                "stage3_param_persistence_threshold": 1e6, "sub_group_size": 1e9,
                "stage3_gather_16bit_weights_on_model_save": True,
            },
            "gradient_accumulation_steps": 4, "gradient_clipping": 1.0,
            "train_batch_size": 16, "train_micro_batch_size_per_gpu": 4,
        }
        if cpu_offload:
            config["zero_optimization"]["offload_optimizer"] = {"device": "cpu", "pin_memory": True}
            config["zero_optimization"]["offload_param"] = {"device": "cpu", "pin_memory": True}
        if nvme_offload:
            config["zero_optimization"]["offload_optimizer"] = {"device": "nvme", "nvme_path": "/nvme", "pin_memory": True, "buffer_count": 5}
            config["zero_optimization"]["offload_param"] = {"device": "nvme", "nvme_path": "/nvme", "pin_memory": True, "buffer_count": 5}
        return config

    @staticmethod
    def build_zero_infinity() -> Dict[str, Any]:
        return {
            "zero_optimization": {
                "stage": 3, "allgather_partitions": True, "allgather_bucket_size": 5e8,
                "overlap_comm": True, "reduce_scatter": True, "reduce_bucket_size": 5e8,
                "contiguous_gradients": True, "stage3_max_live_parameters": 1e9,
                "stage3_max_reuse_distance": 1e9, "stage3_prefetch_bucket_size": 5e8,
                "stage3_param_persistence_threshold": 1e6, "sub_group_size": 1e9,
                "stage3_gather_16bit_weights_on_model_save": True,
                "offload_optimizer": {"device": "cpu", "pin_memory": True},
                "offload_param": {"device": "cpu", "pin_memory": True},
            },
            "gradient_accumulation_steps": 4, "gradient_clipping": 1.0,
            "train_batch_size": 16, "train_micro_batch_size_per_gpu": 4,
            "communication_data_type": "bf16",
        }


class DeepSpeedTrainer:
    def __init__(self, config: Optional[DeepSpeedConfig] = None):
        self.config = config or DeepSpeedConfig()

    def _import_deepspeed(self):
        try:
            import deepspeed
            return deepspeed
        except ImportError as e:
            raise ImportError("DeepSpeed not installed. Install with: pip install deepspeed") from e

    def build_config(self) -> Dict[str, Any]:
        config = {
            "train_batch_size": self.config.train_batch_size,
            "train_micro_batch_size_per_gpu": self.config.train_micro_batch_size_per_gpu,
            "gradient_accumulation_steps": self.config.gradient_accumulation_steps,
            "gradient_clipping": self.config.gradient_clipping,
            "steps_per_print": self.config.steps_per_print,
            "wall_clock_breakdown": self.config.wall_clock_breakdown,
        }
        if self.config.fp16_enabled:
            config["fp16"] = {"enabled": True, "auto_cast": None, "loss_scale": 0, "initial_scale_power": 16}
        if self.config.bf16_enabled:
            config["bf16"] = {"enabled": True}

        zero_cfg = self.config.zero_optimization or {
            "stage": self.config.zero_stage.value, "allgather_partitions": True,
            "allgather_bucket_size": 5e8, "overlap_comm": True, "reduce_scatter": True,
            "reduce_bucket_size": 5e8, "contiguous_gradients": True,
        }
        offload = self.config.offload_device
        if offload == OffloadDevice.CPU:
            zero_cfg["offload_optimizer"] = {"device": "cpu", "pin_memory": self.config.offload_optimizer_pin_memory}
            if self.config.zero_stage == ZeROStage.ZERO_3:
                zero_cfg["offload_param"] = {"device": "cpu", "pin_memory": self.config.offload_param_pin_memory}
        elif offload == OffloadDevice.NVME:
            zero_cfg["offload_optimizer"] = {"device": "nvme", "nvme_path": self.config.nvme_path,
                                              "pin_memory": True, "buffer_count": self.config.nvme_buffer_count}
        config["zero_optimization"] = zero_cfg
        config["optimizer"] = {"type": self.config.optimizer_type, "params": self.config.optimizer_params}
        config["scheduler"] = {"type": self.config.scheduler_type, "params": self.config.scheduler_params}
        if self.config.communication_data_type:
            config["communication_data_type"] = self.config.communication_data_type
        if self.config.autotuning:
            config["autotuning"] = self.config.autotuning
        return config

    def save_config(self, path: str) -> str:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(self.build_config(), f, indent=2)
        logger.info("DeepSpeed config saved to %s", path)
        return path

    def initialize(self, model: Any, config: Optional[Any] = None, **kwargs: Any) -> Any:
        deepspeed = self._import_deepspeed()
        ds_config = config or self.build_config()
        engine = deepspeed.initialize(model=model, config_params=ds_config, **kwargs)
        logger.info("DeepSpeed engine initialized (ZeRO stage %d)", self.config.zero_stage.value)
        return engine

    def autotune(self, model: Any, dataset: Any, output_dir: str = "./ds_autotune",
                 max_batch_size: Optional[int] = None, tuning_time: str = "30") -> Dict[str, Any]:
        deepspeed = self._import_deepspeed()
        config = self.build_config()
        config["autotuning"] = {
            "enabled": True, "results_dir": output_dir,
            "max_train_batch_size": max_batch_size or self.config.train_batch_size,
            "tuning_time": tuning_time,
        }
        config_path = os.path.join(output_dir, "ds_config.json")
        self.save_config(config_path)
        engine = deepspeed.initialize(model=model, training_data=dataset, config_params=config_path)
        return {"engine": engine, "config_path": config_path}

    def launch(self, script: str, num_gpus: Optional[int] = None,
               config_path: Optional[str] = None, master_port: int = 29500) -> subprocess.Popen:
        cmd = ["deepspeed", "--master_port", str(master_port)]
        if num_gpus:
            cmd.extend(["--num_gpus", str(num_gpus)])
        cmd.append(script)
        if config_path:
            cmd.extend(["--deepspeed_config", config_path])
        logger.info("Launching: %s", " ".join(cmd))
        return subprocess.Popen(cmd)

    @staticmethod
    def get_zero_stage_desc(stage: ZeROStage) -> str:
        return {
            ZeROStage.ZERO_0: "No sharding (DDP)",
            ZeROStage.ZERO_1: "Optimizer state sharding",
            ZeROStage.ZERO_2: "Optimizer + gradient sharding",
            ZeROStage.ZERO_3: "Optimizer + gradient + parameter sharding",
        }.get(stage, "Unknown")

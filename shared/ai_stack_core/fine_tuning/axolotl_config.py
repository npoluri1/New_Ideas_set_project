from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

logger = logging.getLogger(__name__)


class DatasetFormat(str, Enum):
    ALPACA = "alpaca"
    SHAREGPT = "sharegpt"
    CHAT_TEMPLATE = "chat_template"
    COMPLETION = "completion"
    TOOL_FORMAT = "tool_format"
    RAW = "raw"


class ModelArchitecture(str, Enum):
    LLAMA = "llama"
    MISTRAL = "mistral"
    QWEN2 = "qwen2"
    GEMMA = "gemma"
    PHI3 = "phi3"
    DBRX = "dbrx"
    FALCON = "falcon"
    OPT = "opt"
    GPT_NEOX = "gpt_neox"
    BAICHUAN = "baichuan"
    DEEPSEEK = "deepseek"
    STABLELM = "stablelm"
    COHERE = "cohere"
    OLMO = "olmo"


@dataclass
class LoraConfigAxolotl:
    r: int = 16
    alpha: int = 32
    dropout: float = 0.05
    target_modules: Optional[List[str]] = None
    target_linear: bool = True
    modules_to_save: Optional[List[str]] = None
    lora_on_fp16: bool = True


@dataclass
class DatasetConfig:
    path: str = ""
    format: DatasetFormat = DatasetFormat.ALPACA
    split: str = "train"
    ratio: float = 1.0
    shuffle: bool = True
    field_system: str = "system"
    field_instruction: str = "instruction"
    field_input: str = "input"
    field_output: str = "output"
    field_messages: str = "messages"
    field_conversations: str = "conversations"


@dataclass
class AxolotlConfig:
    base_model: str = ""
    model_architecture: ModelArchitecture = ModelArchitecture.LLAMA
    datasets: List[DatasetConfig] = field(default_factory=list)
    lora: LoraConfigAxolotl = field(default_factory=LoraConfigAxolotl)
    output_dir: str = "./axolotl_output"
    num_epochs: int = 3
    batch_size: int = 4
    grad_accum: int = 4
    learning_rate: float = 2e-4
    lr_scheduler: str = "cosine"
    warmup_ratio: float = 0.03
    max_seq_length: int = 2048
    sample_packing: bool = True
    bf16: bool = True
    fp16: bool = False
    flash_attention: bool = True
    gradient_checkpointing: bool = True
    deepspeed: Optional[str] = None
    wandb_project: Optional[str] = None
    wandb_run_name: Optional[str] = None
    hf_username: Optional[str] = None
    push_to_hub: bool = False
    hub_model_id: Optional[str] = None
    save_steps: int = 500
    eval_steps: int = 500
    logging_steps: int = 10
    save_total_limit: int = 3
    load_in_8bit: bool = False
    load_in_4bit: bool = True
    bnb_4bit_compute_dtype: str = "bf16"
    bnb_4bit_quant_type: str = "nf4"
    bnb_4bit_use_double_quant: bool = True
    peft: bool = True
    adapter: str = "lora"
    dataset_prepared_path: Optional[str] = None
    group_by_length: bool = False


class AxolotlConfigBuilder:
    def __init__(self, config: Optional[AxolotlConfig] = None):
        self.config = config or AxolotlConfig()

    def add_dataset(self, dataset: DatasetConfig) -> "AxolotlConfigBuilder":
        self.config.datasets.append(dataset)
        return self

    def add_dataset_from_hub(self, path: str, fmt: DatasetFormat = DatasetFormat.ALPACA,
                              split: str = "train") -> "AxolotlConfigBuilder":
        self.config.datasets.append(DatasetConfig(path=path, format=fmt, split=split))
        return self

    def build_yaml(self) -> str:
        model_type_map = {
            ModelArchitecture.LLAMA: "llama", ModelArchitecture.MISTRAL: "mistral",
            ModelArchitecture.QWEN2: "qwen2", ModelArchitecture.GEMMA: "gemma",
            ModelArchitecture.PHI3: "phi3", ModelArchitecture.DBRX: "dbrx",
            ModelArchitecture.FALCON: "falcon", ModelArchitecture.OPT: "opt",
            ModelArchitecture.GPT_NEOX: "gpt_neox",
        }
        config = {
            "base_model": self.config.base_model,
            "model_type": model_type_map.get(self.config.model_architecture, "llama"),
            "output_dir": self.config.output_dir,
            "datasets": [],
            "dataset_prepared_path": self.config.dataset_prepared_path,
            "num_epochs": self.config.num_epochs,
            "micro_batch_size": self.config.batch_size,
            "gradient_accumulation_steps": self.config.grad_accum,
            "learning_rate": self.config.learning_rate,
            "lr_scheduler": self.config.lr_scheduler,
            "warmup_ratio": self.config.warmup_ratio,
            "max_seq_length": self.config.max_seq_length,
            "sample_packing": self.config.sample_packing,
            "bf16": self.config.bf16, "fp16": self.config.fp16,
            "flash_attention": self.config.flash_attention,
            "gradient_checkpointing": self.config.gradient_checkpointing,
            "save_steps": self.config.save_steps,
            "eval_steps": self.config.eval_steps,
            "logging_steps": self.config.logging_steps,
            "save_total_limit": self.config.save_total_limit,
            "load_in_8bit": self.config.load_in_8bit,
            "load_in_4bit": self.config.load_in_4bit,
            "peft": self.config.peft,
            "adapter": self.config.adapter,
            "group_by_length": self.config.group_by_length,
        }
        if self.config.load_in_4bit:
            config["bnb_4bit_compute_dtype"] = self.config.bnb_4bit_compute_dtype
            config["bnb_4bit_quant_type"] = self.config.bnb_4bit_quant_type
            config["bnb_4bit_use_double_quant"] = self.config.bnb_4bit_use_double_quant
        if self.config.deepspeed:
            config["deepspeed"] = self.config.deepspeed

        config["lora_r"] = self.config.lora.r
        config["lora_alpha"] = self.config.lora.alpha
        config["lora_dropout"] = self.config.lora.dropout
        if self.config.lora.target_linear:
            config["lora_target_modules"] = self.config.lora.target_modules or []

        for ds in self.config.datasets:
            ds_cfg = {"path": ds.path, "type": ds.format.value, "split": ds.split, "ratio": ds.ratio}
            if ds.format == DatasetFormat.ALPACA:
                ds_cfg["field_system"] = ds.field_system
                ds_cfg["field_instruction"] = ds.field_instruction
                ds_cfg["field_input"] = ds.field_input
                ds_cfg["field_output"] = ds.field_output
            config["datasets"].append(ds_cfg)

        if self.config.wandb_project:
            config["wandb_project"] = self.config.wandb_project
            config["wandb_watch"] = "gradients"
            config["wandb_run_name"] = self.config.wandb_run_name or f"run_{self.config.base_model.split('/')[-1]}"
        if self.config.push_to_hub:
            config["hub_model_id"] = self.config.hub_model_id
            config["hub_strategy"] = "every_save"
            config["hub_username"] = self.config.hf_username

        return yaml.dump(config, default_flow_style=False, sort_keys=False, allow_unicode=True)

    def save_yaml(self, path: str) -> str:
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.build_yaml())
        logger.info("Axolotl config saved to %s", path)
        return path

    def launch(self, config_path: Optional[str] = None, multi_gpu: bool = False,
               num_processes: Optional[int] = None) -> subprocess.Popen:
        if config_path is None:
            config_path = os.path.join(self.config.output_dir, "config.yml")
            os.makedirs(os.path.dirname(config_path), exist_ok=True)
            self.save_yaml(config_path)
        if multi_gpu:
            cmd = ["accelerate", "launch"]
            if num_processes:
                cmd.extend(["--num_processes", str(num_processes)])
            cmd.extend(["-m", "axolotl.cli.train", config_path])
        else:
            cmd = [sys.executable, "-m", "axolotl.cli.train", config_path]
        logger.info("Launching: %s", " ".join(cmd))
        return subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    def validate(self) -> List[str]:
        errors = []
        if not self.config.base_model:
            errors.append("base_model is required")
        if not self.config.datasets:
            errors.append("at least one dataset is required")
        if self.config.batch_size < 1:
            errors.append("batch_size must be >= 1")
        if self.config.max_seq_length < 64:
            errors.append("max_seq_length must be >= 64")
        return errors

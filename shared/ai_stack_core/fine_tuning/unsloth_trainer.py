from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


@dataclass
class UnslothConfig:
    model_name: str = ""
    max_seq_length: int = 2048
    dtype: str = "auto"
    load_in_4bit: bool = True
    token: Optional[str] = None
    device_map: str = "auto"
    rope_scaling: Optional[Dict[str, Any]] = None
    use_gradient_checkpointing: str = "unsloth"
    random_state: int = 42


@dataclass
class QLoRAConfigUnsloth:
    r: int = 16
    target_modules: Optional[List[str]] = None
    lora_alpha: int = 16
    lora_dropout: float = 0.0
    bias: str = "none"
    use_rslora: bool = False
    loftq_config: Optional[Dict[str, Any]] = None


class UnslothTrainer:
    def __init__(self, config: Optional[UnslothConfig] = None, **kwargs: Any):
        self.config = config or UnslothConfig()
        for k, v in kwargs.items():
            if hasattr(self.config, k):
                setattr(self.config, k, v)
        self._model = None
        self._tokenizer = None
        self._trainer = None

    def _import_unsloth(self):
        try:
            from unsloth import FastLanguageModel, is_bfloat16_supported
            return FastLanguageModel, is_bfloat16_supported
        except ImportError as e:
            raise ImportError("Unsloth not installed. Install with: pip install unsloth") from e

    def load_model(self, model_name: Optional[str] = None, **overrides: Any) -> Tuple[Any, Any]:
        FastLanguageModel, _ = self._import_unsloth()
        if model_name:
            self.config.model_name = model_name
        for k, v in overrides.items():
            if hasattr(self.config, k):
                setattr(self.config, k, v)
        if not self.config.model_name:
            raise ValueError("model_name must be specified")
        self._model, self._tokenizer = FastLanguageModel.from_pretrained(
            model_name=self.config.model_name, max_seq_length=self.config.max_seq_length,
            dtype=self.config.dtype, load_in_4bit=self.config.load_in_4bit,
            token=self.config.token, device_map=self.config.device_map,
            rope_scaling=self.config.rope_scaling,
            use_gradient_checkpointing=self.config.use_gradient_checkpointing,
            random_state=self.config.random_state,
        )
        logger.info("Unsloth model loaded: %s (seq_len=%d, 4bit=%s)",
                     self.config.model_name, self.config.max_seq_length, self.config.load_in_4bit)
        return self._model, self._tokenizer

    def get_peft_model(self, lora_config: Optional[QLoRAConfigUnsloth] = None) -> Any:
        FastLanguageModel, _ = self._import_unsloth()
        if self._model is None:
            raise RuntimeError("Model not loaded. Call load_model() first.")
        lcfg = lora_config or QLoRAConfigUnsloth()
        self._model = FastLanguageModel.get_peft_model(
            self._model, r=lcfg.r, target_modules=lcfg.target_modules,
            lora_alpha=lcfg.lora_alpha, lora_dropout=lcfg.lora_dropout,
            bias=lcfg.bias, use_gradient_checkpointing="unsloth",
            random_state=self.config.random_state, use_rslora=lcfg.use_rslora,
            loftq_config=lcfg.loftq_config,
        )
        logger.info("PEFT model configured (r=%d, alpha=%d)", lcfg.r, lcfg.lora_alpha)
        return self._model

    def train(self, train_dataset: Any, eval_dataset: Optional[Any] = None,
              batch_size: int = 2, grad_accum: int = 4, num_epochs: int = 3,
              learning_rate: float = 2e-4, optim: str = "adamw_8bit",
              logging_steps: int = 1, save_steps: int = 0, max_steps: Optional[int] = None,
              warmup_ratio: float = 0.03, lr_scheduler_type: str = "linear",
              output_dir: str = "./unsloth_output", **kwargs: Any) -> Any:
        try:
            from trl import SFTTrainer
            from transformers import TrainingArguments
        except ImportError as e:
            raise ImportError("trl and transformers required") from e
        if self._model is None or self._tokenizer is None:
            raise RuntimeError("Model not loaded")
        args = TrainingArguments(
            output_dir=output_dir, per_device_train_batch_size=batch_size,
            gradient_accumulation_steps=grad_accum, num_train_epochs=num_epochs,
            max_steps=max_steps, learning_rate=learning_rate, optim=optim,
            logging_steps=logging_steps, save_steps=save_steps,
            warmup_ratio=warmup_ratio, lr_scheduler_type=lr_scheduler_type,
            bf16=True, save_total_limit=3, report_to="none", **kwargs,
        )
        self._trainer = SFTTrainer(
            model=self._model, tokenizer=self._tokenizer,
            train_dataset=train_dataset, eval_dataset=eval_dataset,
            args=args, max_seq_length=self.config.max_seq_length,
            dataset_num_proc=2, packing=True,
        )
        logger.info("Starting Unsloth training...")
        start = time.perf_counter()
        self._trainer.train()
        elapsed = time.perf_counter() - start
        logger.info("Training completed in %.2f minutes", elapsed / 60)
        return self._trainer

    def save_model(self, path: str, merge: bool = True, method: str = "merged_16bit") -> str:
        FastLanguageModel, _ = self._import_unsloth()
        if self._model is None:
            raise RuntimeError("Model not loaded")
        os.makedirs(path, exist_ok=True)
        if merge:
            self._model.save_pretrained_merged(path, self._tokenizer, method)
        else:
            self._model.save_pretrained(path)
            self._tokenizer.save_pretrained(path)
        logger.info("Model saved to %s (merged=%s)", path, merge)
        return path

    def push_to_hub(self, repo_id: str, merge: bool = True, method: str = "merged_16bit",
                    token: Optional[str] = None, private: bool = False) -> str:
        FastLanguageModel, _ = self._import_unsloth()
        if self._model is None:
            raise RuntimeError("Model not loaded")
        self._model.push_to_hub_merged(repo_id, self._tokenizer, method, token=token, private=private)
        logger.info("Model pushed to Hub: %s", repo_id)
        return repo_id

    def inference(self, prompt: str, max_new_tokens: int = 256, temperature: float = 0.7,
                  top_p: float = 0.95, top_k: int = 64, repetition_penalty: float = 1.0,
                  do_sample: bool = True, **kwargs: Any) -> Dict[str, Any]:
        FastLanguageModel, _ = self._import_unsloth()
        if self._model is None:
            raise RuntimeError("Model not loaded")
        FastLanguageModel.for_inference(self._model)
        start = time.perf_counter()
        inputs = self._tokenizer([prompt], return_tensors="pt", padding=True).to("cuda")
        outputs = self._model.generate(
            **inputs, max_new_tokens=max_new_tokens, temperature=temperature,
            top_p=top_p, top_k=top_k, repetition_penalty=repetition_penalty,
            do_sample=do_sample, **kwargs,
        )
        elapsed = (time.perf_counter() - start) * 1000
        text = self._tokenizer.decode(outputs[0], skip_special_tokens=True)
        response = text[len(prompt):] if text.startswith(prompt) else text
        return {"response": response, "latency_ms": round(elapsed, 2)}

    def get_memory_stats(self) -> Dict[str, Any]:
        try:
            import torch
            return {
                "allocated_gb": round(torch.cuda.memory_allocated() / (1024**3), 2),
                "reserved_gb": round(torch.cuda.memory_reserved() / (1024**3), 2),
                "max_allocated_gb": round(torch.cuda.max_memory_allocated() / (1024**3), 2),
            }
        except Exception:
            return {}

    def close(self) -> None:
        self._model = None
        self._tokenizer = None
        self._trainer = None

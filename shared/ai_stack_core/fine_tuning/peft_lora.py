from __future__ import annotations

import json
import logging
import os
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class PEFTMethod(str, Enum):
    LORA = "lora"
    QLORA = "qlora"
    IA3 = "ia3"
    ADALORA = "adalora"
    PROMPT_TUNING = "prompt_tuning"
    P_TUNING = "p_tuning"
    PREFIX_TUNING = "prefix_tuning"


class TaskType(str, Enum):
    CAUSAL_LM = "CAUSAL_LM"
    MASKED_LM = "MASKED_LM"
    SEQ_2_SEQ_LM = "SEQ_2_SEQ_LM"
    TOKEN_CLS = "TOKEN_CLS"
    SEQ_CLS = "SEQ_CLS"
    FEATURE_EXTRACTION = "FEATURE_EXTRACTION"


@dataclass
class QLoRAConfig:
    r: int = 16
    lora_alpha: int = 32
    lora_dropout: float = 0.0
    bias: str = "none"
    task_type: TaskType = TaskType.CAUSAL_LM
    target_modules: Optional[List[str]] = None
    modules_to_save: Optional[List[str]] = None
    use_rslora: bool = False
    init_lora_weights: bool = True
    loftq_config: Optional[Dict[str, Any]] = None
    bnb_4bit_compute_dtype: str = "bfloat16"
    bnb_4bit_quant_type: str = "nf4"
    bnb_4bit_use_double_quant: bool = True


class PEFTModel:
    def __init__(self, method: PEFTMethod = PEFTMethod.LORA):
        self.method = method
        self._peft_model = None
        self._peft_config = None
        self._active_adapters: Dict[str, Any] = {}

    def _import_peft(self):
        try:
            from peft import LoraConfig, IA3Config, AdaLoraConfig, PromptTuningConfig, get_peft_model
            return LoraConfig, IA3Config, AdaLoraConfig, PromptTuningConfig, get_peft_model
        except ImportError as e:
            raise ImportError("PEFT not installed. Install with: pip install peft") from e

    def setup_qlora(self, base_model: Any, qlora_config: Optional[QLoRAConfig] = None) -> Any:
        qcfg = qlora_config or QLoRAConfig()
        LoraConfig, _, _, _, get_peft_model = self._import_peft()
        try:
            import transformers
            bnb_config = transformers.BitsAndBytesConfig(
                load_in_4bit=True, bnb_4bit_compute_dtype=qcfg.bnb_4bit_compute_dtype,
                bnb_4bit_quant_type=qcfg.bnb_4bit_quant_type,
                bnb_4bit_use_double_quant=qcfg.bnb_4bit_use_double_quant,
            )
        except ImportError:
            bnb_config = None
        self._peft_config = LoraConfig(
            r=qcfg.r, lora_alpha=qcfg.lora_alpha, lora_dropout=qcfg.lora_dropout,
            bias=qcfg.bias, task_type=qcfg.task_type.value,
            target_modules=qcfg.target_modules, modules_to_save=qcfg.modules_to_save,
            use_rslora=qcfg.use_rslora, init_lora_weights=qcfg.init_lora_weights,
            loftq_config=qcfg.loftq_config,
        )
        self._peft_model = get_peft_model(base_model, self._peft_config)
        self.method = PEFTMethod.QLORA
        logger.info("QLoRA configured (r=%d, alpha=%d, quant=%s)", qcfg.r, qcfg.lora_alpha, qcfg.bnb_4bit_quant_type)
        return self._peft_model

    def setup_lora(self, base_model: Any, r: int = 16, lora_alpha: int = 32,
                   target_modules: Optional[List[str]] = None,
                   task_type: TaskType = TaskType.CAUSAL_LM, **kwargs: Any) -> Any:
        LoraConfig, _, _, _, get_peft_model = self._import_peft()
        self._peft_config = LoraConfig(r=r, lora_alpha=lora_alpha, task_type=task_type.value,
                                       target_modules=target_modules, **kwargs)
        self._peft_model = get_peft_model(base_model, self._peft_config)
        self.method = PEFTMethod.LORA
        return self._peft_model

    def setup_ia3(self, base_model: Any, target_modules: Optional[List[str]] = None,
                  task_type: TaskType = TaskType.CAUSAL_LM, **kwargs: Any) -> Any:
        _, IA3Config, _, _, get_peft_model = self._import_peft()
        self._peft_config = IA3Config(target_modules=target_modules, task_type=task_type.value,
                                      feedforward_modules=kwargs.pop("feedforward_modules", None), **kwargs)
        self._peft_model = get_peft_model(base_model, self._peft_config)
        self.method = PEFTMethod.IA3
        return self._peft_model

    def setup_adalora(self, base_model: Any, r: int = 8, target_modules: Optional[List[str]] = None,
                      task_type: TaskType = TaskType.CAUSAL_LM, **kwargs: Any) -> Any:
        _, _, AdaLoraConfig, _, get_peft_model = self._import_peft()
        self._peft_config = AdaLoraConfig(r=r, target_modules=target_modules, task_type=task_type.value, **kwargs)
        self._peft_model = get_peft_model(base_model, self._peft_config)
        self.method = PEFTMethod.ADALORA
        return self._peft_model

    def setup_prompt_tuning(self, base_model: Any, num_virtual_tokens: int = 20,
                            task_type: TaskType = TaskType.CAUSAL_LM, **kwargs: Any) -> Any:
        _, _, _, PromptTuningConfig, get_peft_model = self._import_peft()
        self._peft_config = PromptTuningConfig(
            num_virtual_tokens=num_virtual_tokens, task_type=task_type.value,
            tokenizer_name_or_path=kwargs.pop("tokenizer_name_or_path",
                                               getattr(base_model.config, "_name_or_path", "")),
            **kwargs,
        )
        self._peft_model = get_peft_model(base_model, self._peft_config)
        self.method = PEFTMethod.PROMPT_TUNING
        return self._peft_model

    def save_adapter(self, save_path: str, adapter_name: str = "default") -> str:
        if self._peft_model is None:
            raise RuntimeError("No PEFT model configured")
        os.makedirs(save_path, exist_ok=True)
        self._peft_model.save_pretrained(os.path.join(save_path, adapter_name))
        logger.info("Adapter '%s' saved to %s", adapter_name, save_path)
        return save_path

    def load_adapter(self, model: Any, adapter_path: str, adapter_name: str = "default",
                     is_trainable: bool = False) -> Any:
        try:
            from peft import PeftModel
        except ImportError:
            raise ImportError("PEFT not installed")
        self._peft_model = PeftModel.from_pretrained(model, adapter_path, adapter_name=adapter_name,
                                                     is_trainable=is_trainable)
        self._active_adapters[adapter_name] = adapter_path
        return self._peft_model

    def merge_adapter(self) -> Any:
        if self._peft_model is None:
            raise RuntimeError("No PEFT model loaded")
        self._peft_model = self._peft_model.merge_and_unload()
        return self._peft_model

    def unload_adapter(self) -> Any:
        if self._peft_model is None:
            raise RuntimeError("No PEFT model loaded")
        self._peft_model = self._peft_model.unload()
        return self._peft_model

    def add_multi_adapter(self, model: Any, adapter_config: QLoRAConfig, name: str = "adapter") -> Any:
        LoraConfig, _, _, _, _ = self._import_peft()
        config = LoraConfig(r=adapter_config.r, lora_alpha=adapter_config.lora_alpha,
                            lora_dropout=adapter_config.lora_dropout, bias=adapter_config.bias,
                            task_type=adapter_config.task_type.value,
                            target_modules=adapter_config.target_modules)
        model.add_adapter(name, config)
        self._active_adapters[name] = config
        return model

    def set_active_adapter(self, adapter_name: str) -> None:
        if self._peft_model is None:
            raise RuntimeError("No PEFT model loaded")
        self._peft_model.set_adapter(adapter_name)

    def disable_adapter(self) -> None:
        if self._peft_model is None:
            raise RuntimeError("No PEFT model loaded")
        self._peft_model.disable_adapter()

    def enable_adapter(self) -> None:
        if self._peft_model is None:
            raise RuntimeError("No PEFT model loaded")
        self._peft_model.enable_adapter()

    def get_trainable_params(self) -> Dict[str, Any]:
        if self._peft_model is None:
            return {}
        total = sum(p.numel() for p in self._peft_model.parameters())
        trainable = sum(p.numel() for p in self._peft_model.parameters() if p.requires_grad)
        return {
            "total_params": total, "trainable_params": trainable,
            "trainable_percent": round(100 * trainable / total, 4) if total > 0 else 0,
        }

    def get_active_adapters(self) -> Dict[str, Any]:
        return dict(self._active_adapters)

    def close(self) -> None:
        self._peft_model = None
        self._active_adapters = {}

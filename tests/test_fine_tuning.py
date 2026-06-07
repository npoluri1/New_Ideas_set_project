import pytest


def test_fine_tuning_init_structure():
    from shared.ai_stack_core.fine_tuning import available_tools
    tools = available_tools()
    assert isinstance(tools, dict)
    expected = {"axolotl", "unsloth", "peft", "deepspeed"}
    assert set(tools.keys()) == expected
    for name, available in tools.items():
        assert available is False


def test_axolotl_config():
    from shared.ai_stack_core.fine_tuning.axolotl_config import AxolotlConfig, AxolotlConfigBuilder
    config = AxolotlConfig(base_model="test/model")
    assert config.base_model == "test/model"
    assert config.num_epochs == 3
    assert config.lora.r == 16
    cfg = AxolotlConfigBuilder(config)
    result = cfg.build_yaml()
    assert "base_model: test/model" in result


def test_axolotl_add_dataset():
    from shared.ai_stack_core.fine_tuning.axolotl_config import (
        AxolotlConfig, AxolotlConfigBuilder, DatasetConfig, DatasetFormat,
    )
    builder = AxolotlConfigBuilder()
    builder.add_dataset(DatasetConfig(path="data.jsonl", format=DatasetFormat.ALPACA))
    assert len(builder.config.datasets) == 1
    assert builder.config.datasets[0].path == "data.jsonl"


def test_unsloth_config():
    from shared.ai_stack_core.fine_tuning.unsloth_trainer import UnslothConfig
    config = UnslothConfig(model_name="unsloth/test-model")
    assert config.model_name == "unsloth/test-model"
    assert config.max_seq_length == 2048
    assert config.load_in_4bit is True
    assert config.dtype == "auto"


def test_peft_qlora_config():
    from shared.ai_stack_core.fine_tuning.peft_lora import QLoRAConfig
    config = QLoRAConfig()
    assert config.r == 16
    assert config.lora_alpha == 32
    assert config.target_modules is None
    assert config.bnb_4bit_quant_type == "nf4"


def test_peft_model_init():
    from shared.ai_stack_core.fine_tuning.peft_lora import PEFTModel, PEFTMethod
    model = PEFTModel(method=PEFTMethod.LORA)
    assert model.method == PEFTMethod.LORA


def test_deepspeed_zero2_config():
    from shared.ai_stack_core.fine_tuning.deepspeed_trainer import DeepSpeedZeROConfigBuilder
    result = DeepSpeedZeROConfigBuilder.build_zero_2()
    assert isinstance(result, dict)
    assert result["zero_optimization"]["stage"] == 2


def test_deepspeed_zero3_config():
    from shared.ai_stack_core.fine_tuning.deepspeed_trainer import DeepSpeedZeROConfigBuilder
    result = DeepSpeedZeROConfigBuilder.build_zero_3(cpu_offload=True)
    assert result["zero_optimization"]["stage"] == 3
    assert "offload_optimizer" in result["zero_optimization"]
    assert result["zero_optimization"]["offload_optimizer"]["device"] == "cpu"


def test_deepspeed_trainer():
    from shared.ai_stack_core.fine_tuning.deepspeed_trainer import (
        DeepSpeedTrainer, DeepSpeedConfig, ZeROStage,
    )
    config = DeepSpeedConfig(zero_stage=ZeROStage.ZERO_3)
    assert config.zero_stage == ZeROStage.ZERO_3
    trainer = DeepSpeedTrainer(config=config)
    assert trainer.config.zero_stage == ZeROStage.ZERO_3
    result = trainer.build_config()
    assert isinstance(result, dict)
    assert result.get("bf16", {}).get("enabled") is True

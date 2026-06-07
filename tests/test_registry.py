import pytest


def test_registry_init_structure():
    from shared.ai_stack_core.registry import available_tools
    tools = available_tools()
    assert isinstance(tools, dict)
    expected = {"huggingface", "mlflow", "wandb"}
    assert set(tools.keys()) == expected
    for name, available in tools.items():
        assert available is False


def test_huggingface_hub_importable():
    from shared.ai_stack_core.registry.huggingface_hub import HuggingFaceHub, HFConfig
    config = HFConfig(token="test-token", cache_dir="./cache")
    assert config.token == "test-token"
    assert config.cache_dir == "./cache"
    hub = HuggingFaceHub(config=config)
    assert hub.config.token == "test-token"


def test_mlflow_registry_importable():
    from shared.ai_stack_core.registry.mlflow_registry import MLflowRegistry, MLflowConfig
    config = MLflowConfig(tracking_uri="./mlruns", experiment_name="test")
    assert config.tracking_uri == "./mlruns"
    assert config.experiment_name == "test"
    registry = MLflowRegistry(config=config)
    assert registry.config.tracking_uri == "./mlruns"


def test_wandb_artifacts_importable():
    from shared.ai_stack_core.registry.wandb_artifacts import WandbArtifacts, WandbConfig
    config = WandbConfig(entity="test-entity", project="test-project")
    assert config.entity == "test-entity"
    assert config.project == "test-project"
    artifacts = WandbArtifacts(config=config)
    assert artifacts.config.entity == "test-entity"

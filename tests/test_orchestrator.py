import pytest
from shared.ai_stack_core import AIStackOrchestrator, TechnologyRegistry, TechnologyCategory
from shared.ai_stack_core.orchestrator import TechnologyInfo


def test_orchestrator_has_new_categories():
    assert TechnologyCategory.INFERENCE.value == "inference"
    assert TechnologyCategory.FINE_TUNING.value == "fine_tuning"
    assert TechnologyCategory.DISTRIBUTED.value == "distributed"
    assert TechnologyCategory.REGISTRY.value == "registry"
    assert TechnologyCategory.DEPLOYMENT.value == "deployment"


def test_registry_register_new_categories():
    registry = TechnologyRegistry()
    registry.register("vllm", TechnologyCategory.INFERENCE, "0.6.0", "vLLM inference server")
    registry.register("peft", TechnologyCategory.FINE_TUNING, "0.12.0", "PEFT fine-tuning")
    registry.register("ray", TechnologyCategory.DISTRIBUTED, "2.30.0", "Ray cluster")
    registry.register("mlflow", TechnologyCategory.REGISTRY, "2.16.0", "MLflow registry")

    infos = registry.list_technologies(TechnologyCategory.INFERENCE)
    assert len(infos) == 1
    assert infos[0].name == "vllm"

    ft = registry.list_technologies(TechnologyCategory.FINE_TUNING)
    assert len(ft) == 1
    assert ft[0].name == "peft"

    dist = registry.list_technologies(TechnologyCategory.DISTRIBUTED)
    assert len(dist) == 1
    assert dist[0].name == "ray"

    reg = registry.list_technologies(TechnologyCategory.REGISTRY)
    assert len(reg) == 1
    assert reg[0].name == "mlflow"


def test_orchestrator_builds_pipeline_with_new_categories():
    orch = AIStackOrchestrator("TestProject")
    orch.register_technology("vllm", TechnologyCategory.INFERENCE, "0.6.0", "Inference")
    orch.register_technology("peft", TechnologyCategory.FINE_TUNING, "0.12.0", "Fine-tuning")

    info = orch.registry.get_info("vllm")
    assert info is not None
    assert info.category == TechnologyCategory.INFERENCE

    info = orch.registry.get_info("peft")
    assert info is not None
    assert info.category == TechnologyCategory.FINE_TUNING


def test_root_init_exports():
    from shared.ai_stack_core import inference, fine_tuning, distributed, registry, TechnologyCategory
    assert inference is not None
    assert fine_tuning is not None
    assert distributed is not None
    assert registry is not None
    assert TechnologyCategory is not None

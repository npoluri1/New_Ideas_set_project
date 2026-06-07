"""
Structural tests that verify the existence of expected classes, methods,
constants, and docstrings in each module. These run without any optional
dependencies and validate the codebase's implementation contracts.
"""

import ast
from pathlib import Path

import pytest

CLASS_METHODS = {
    "inference": {
        "vllm_server.py": {
            "VLLMServer": ["__init__", "generate", "generate_stream", "chat_completion", "load_lora_adapter", "get_metrics", "serve", "shutdown", "start_server"],
        },
        "ollama_client.py": {
            "OllamaClient": ["__init__", "generate", "chat", "generate_embeddings", "generate_stream", "pull_model", "create_model", "list_models", "close"],
        },
        "llamacpp_client.py": {
            "LLamaCppClient": ["__init__", "completion", "completion_stream", "chat_completion", "chat_completion_stream", "create_embedding", "batch_completion", "tokenize", "detokenize", "save_state", "load_state", "close", "load_model", "reset"],
        },
        "onnx_runtime.py": {
            "ONNXRuntimeEngine": ["__init__", "run", "run_with_iobinding", "get_input_meta", "get_output_meta", "get_model_meta", "quantize", "optimize", "close", "load_model", "session"],
        },
        "tensorrt_server.py": {
            "TensorRTEngineBuilder": ["__init__", "build_engine"],
            "TensorRTServer": ["__init__", "infer", "get_bindings", "get_engine_info"],
        },
    },
    "fine_tuning": {
        "axolotl_config.py": {
            "AxolotlConfigBuilder": ["__init__", "add_dataset", "add_dataset_from_hub", "build_yaml"],
        },
        "unsloth_trainer.py": {
            "UnslothTrainer": ["__init__", "train", "save_model", "load_model", "push_to_hub", "inference", "get_memory_stats", "close"],
        },
        "peft_lora.py": {
            "PEFTModel": ["__init__", "setup_lora", "setup_qlora", "save_adapter", "load_adapter", "merge_adapter", "get_trainable_params", "close"],
        },
        "deepspeed_trainer.py": {
            "DeepSpeedZeROConfigBuilder": ["build_zero_2", "build_zero_3", "build_zero_infinity"],
            "DeepSpeedTrainer": ["__init__", "build_config", "initialize", "launch", "autotune", "save_config"],
        },
    },
    "distributed": {
        "ray_cluster.py": {
            "RayCluster": ["__init__", "start", "connect", "shutdown", "remote", "put", "get", "create_actor"],
            "RayTuneJob": ["__init__", "hyperparameter_search", "get_best_result"],
            "RayServeDeployment": ["__init__", "deploy", "list_deployments", "shutdown"],
        },
    },
    "registry": {
        "huggingface_hub.py": {
            "HuggingFaceHub": ["__init__", "download_model", "upload_model", "inference", "create_space", "model_info", "whoami", "api"],
        },
        "mlflow_registry.py": {
            "MLflowRegistry": ["__init__", "start_run", "log_params", "log_metrics", "log_artifact", "log_model", "register_model", "transition_stage", "setup", "client"],
        },
        "wandb_artifacts.py": {
            "WandbArtifacts": ["__init__", "log_artifact", "get_artifact", "log_model", "log_dataset", "log_code", "list_versions", "login", "init_run", "finish"],
        },
    },
}

CONFIG_CLASSES = {
    "inference": {
        "vllm_server.py": ["VLLMConfig"],
        "ollama_client.py": ["OllamaConfig"],
        "llamacpp_client.py": ["LLamaCppConfig"],
        "onnx_runtime.py": ["ONNXConfig"],
        "tensorrt_server.py": ["TensorRTConfig"],
    },
    "fine_tuning": {
        "axolotl_config.py": ["AxolotlConfig", "DatasetConfig", "LoraConfigAxolotl"],
        "unsloth_trainer.py": ["UnslothConfig", "QLoRAConfigUnsloth"],
        "peft_lora.py": ["QLoRAConfig"],
        "deepspeed_trainer.py": ["DeepSpeedConfig"],
    },
    "distributed": {
        "ray_cluster.py": ["RayConfig", "RayTuneConfig", "RayServeConfig"],
    },
    "registry": {
        "huggingface_hub.py": ["HFConfig"],
        "mlflow_registry.py": ["MLflowConfig"],
        "wandb_artifacts.py": ["WandbConfig"],
    },
}

BASE = Path("shared/ai_stack_core")


@pytest.mark.parametrize("subpkg,filename,classes", [
    (sp, fn, cd)
    for sp, files in CLASS_METHODS.items()
    for fn, cd in files.items()
])
def test_class_methods_exist(subpkg, filename, classes):
    fp = BASE / subpkg / filename
    assert fp.exists(), f"{fp} does not exist"

    with open(fp, encoding="utf-8") as f:
        source = f.read()
    tree = ast.parse(source)

    class_names_found = {node.name for node in ast.walk(tree) if isinstance(node, ast.ClassDef)}

    for cls_name, expected_methods in classes.items():
        assert cls_name in class_names_found, (
            f"Expected class {cls_name} not found in {fp}. Found: {sorted(class_names_found)}"
        )

        cls_node = next(
            node for node in ast.walk(tree)
            if isinstance(node, ast.ClassDef) and node.name == cls_name
        )
        method_names = {
            item.name for item in cls_node.body
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
        }

        for m in expected_methods:
            assert m in method_names, (
                f"Expected method {cls_name}.{m} not found in {fp}. "
                f"Found methods: {sorted(method_names)}"
            )


@pytest.mark.parametrize("subpkg,filename,config_names", [
    (sp, fn, cnames)
    for sp, files in CONFIG_CLASSES.items()
    for fn, cnames in files.items()
])
def test_config_classes_exist(subpkg, filename, config_names):
    fp = BASE / subpkg / filename
    with open(fp, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    class_names_found = {node.name for node in ast.walk(tree) if isinstance(node, ast.ClassDef)}
    for name in config_names:
        assert name in class_names_found, (
            f"Expected config class {name} not found in {fp}"
        )


@pytest.mark.parametrize("subpkg,filename", [
    (sp, fn)
    for sp, files in CONFIG_CLASSES.items()
    for fn in files
])
def test_all_configs_are_dataclasses(subpkg, filename):
    fp = BASE / subpkg / filename
    with open(fp, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    config_names = CONFIG_CLASSES.get(subpkg, {}).get(filename, [])
    class_names_map = {node.name: node for node in ast.walk(tree) if isinstance(node, ast.ClassDef)}
    for name in config_names:
        node = class_names_map.get(name)
        assert node is not None, f"Config class {name} not found in {subpkg}/{filename}"
        has_dataclass = any(
            (isinstance(d, ast.Name) and d.id == "dataclass")
            or (isinstance(d, ast.Attribute) and d.attr == "dataclass")
            or (isinstance(d, ast.Call)
                and ((isinstance(d.func, ast.Name) and d.func.id == "dataclass")
                     or (isinstance(d.func, ast.Attribute) and d.func.attr == "dataclass")))
            for d in node.decorator_list
        )
        assert has_dataclass, (
            f"{name} in {subpkg}/{filename} should be decorated with @dataclass"
        )

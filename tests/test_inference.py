import pytest
from shared.ai_stack_core.inference import available_backends, InferenceBackend


def test_available_backends_structure():
    backends = available_backends()
    assert isinstance(backends, dict)
    expected = {"vllm", "ollama", "llamacpp", "onnx", "tensorrt"}
    assert set(backends.keys()) == expected
    for name, available in backends.items():
        assert isinstance(available, bool)


def test_all_backends_unavailable():
    backends = available_backends()
    for name, available in backends.items():
        assert available is False, f"{name} should not be available in test env"


@pytest.mark.asyncio
async def test_inference_backend_unavailable_raises():
    backend = InferenceBackend("vllm")
    with pytest.raises(ImportError, match="not available"):
        await backend.start()


def test_inference_backend_instance_not_started():
    backend = InferenceBackend("vllm")
    with pytest.raises(RuntimeError, match="not started"):
        _ = backend.instance


@pytest.mark.parametrize("backend_type", ["vllm", "ollama", "llamacpp", "onnx", "tensorrt"])
@pytest.mark.asyncio
async def test_all_backends_unavailable(backend_type):
    backend = InferenceBackend(backend_type)
    with pytest.raises(ImportError, match="not available"):
        await backend.start()

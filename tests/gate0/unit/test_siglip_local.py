from types import SimpleNamespace

import pytest

from gate0.adapters.embedding import EmbeddingResult
from gate0.adapters.siglip_local import LocalSiglipEmbeddingAdapter


class Tensor:
    device = SimpleNamespace(type="cpu")

    def __init__(self, values):
        self.values = values

    def detach(self):
        return self

    def to(self, device):
        assert device == "cpu"
        return self

    def reshape(self, *shape):
        return self

    def tolist(self):
        return self.values


class Output:
    def __init__(self, values):
        self.pooler_output = Tensor(values)


class Model:
    def get_image_features(self, **kwargs):
        return Output([[1.0, 2.0, 3.0]])

    def get_text_features(self, **kwargs):
        return Output([[4.0, 5.0, 6.0]])


class Processor:
    def __call__(self, **kwargs):
        return {"input": kwargs}


def adapter():
    return LocalSiglipEmbeddingAdapter(Model(), Processor())


def test_image_and_text_extract_pooler_output_only():
    result = adapter().embed("pixels", b"not-an-image")
    assert result.status == "FAILED"  # invalid bytes fail before model call
    result = adapter().embed("text", "hello")
    assert result.vector == (4.0, 5.0, 6.0)


def test_complete_model_output_is_not_a_vector():
    result = adapter()._result_from_output(Output([[1.0, 2.0]]))
    assert result.vector == (1.0, 2.0)
    with pytest.raises(TypeError):
        tuple(float(x) for x in Output([[1.0, 2.0]]))


def test_missing_pooler_output_fails_closed():
    result = adapter()._result_from_output(SimpleNamespace())
    assert result.failure_reason == "MISSING_POOLER_OUTPUT"


def test_nonfinite_pooler_output_fails_closed():
    result = adapter()._result_from_output(Output([[float("nan")]]))
    assert result.failure_reason == "NON_FINITE_POOLER_OUTPUT"


def test_unsupported_kind_and_type_fail_closed():
    assert adapter().embed("audio", "x").failure_reason == "UNSUPPORTED_KIND"
    assert adapter().embed("text", b"x").failure_reason == "INVALID_TEXT_INPUT"
    assert adapter().embed("pixels", "x").failure_reason == "INVALID_PIXELS_INPUT"


def test_non_cpu_configuration_fails_closed():
    with pytest.raises(ValueError, match="CPU_ONLY"):
        LocalSiglipEmbeddingAdapter(Model(), Processor(), device="mps")

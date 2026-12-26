"""Synthetic unit tests for gate0.adapters.siglip_local.

All tests run purely in-memory with temporary synthetic files and fake
model/processor doubles: no real transformers import, no model downloads,
no network access, and no real SigLIP inference.
"""
from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

from gate0.adapters.siglip_local import LocalSiglipEmbeddingAdapter, SiglipAssetIdentity


V1_PROCESSOR_ASSETS = (
    "config.json",
    "preprocessor_config.json",
    "special_tokens_map.json",
    "spiece.model",
    "tokenizer.json",
    "tokenizer_config.json",
)

TOKENIZER_MODEL_PROCESSOR_ASSETS = (
    "config.json",
    "preprocessor_config.json",
    "special_tokens_map.json",
    "tokenizer.json",
    "tokenizer.model",
    "tokenizer_config.json",
)


class _FakeTensor:
    def __init__(self, values: list[float], *, device_type: str = "cpu"):
        self._values = values
        self.device = SimpleNamespace(type=device_type)

    def detach(self) -> "_FakeTensor":
        return self

    def to(self, _device: str) -> "_FakeTensor":
        return self

    def reshape(self, *_shape: int) -> "_FakeTensor":
        return self

    def tolist(self) -> list[float]:
        return list(self._values)


class _RecordingProcessor:
    def __init__(self, *, reject_long_without_truncation: bool = False):
        self.calls: list[dict[str, object]] = []
        self.reject_long_without_truncation = reject_long_without_truncation

    def __call__(self, **kwargs):
        self.calls.append(dict(kwargs))
        text = kwargs.get("text")
        if self.reject_long_without_truncation and isinstance(text, str):
            tokens = text.split()
            max_length = kwargs.get("max_length")
            truncation = kwargs.get("truncation", False)
            if len(tokens) > 64 and not (truncation is True and isinstance(max_length, int) and max_length <= 64):
                raise ValueError("Sequence length exceeds 64 tokens without truncation")
        return {"input_ids": [1, 2, 3]}


class _FakeModel:
    def __init__(self, *, config: object = None, vector: list[float] | None = None, include_config: bool = True):
        if include_config:
            self.config = config
        self._vector = vector or [0.5, 0.25, -0.5]
        self.moved_to: list[str] = []
        self.eval_called = False
        self.text_calls: list[dict[str, object]] = []

    def to(self, device: str) -> "_FakeModel":
        self.moved_to.append(device)
        return self

    def eval(self) -> "_FakeModel":
        self.eval_called = True
        return self

    def get_text_features(self, **kwargs):
        self.text_calls.append(dict(kwargs))
        return SimpleNamespace(pooler_output=_FakeTensor(self._vector))


def _write_synthetic_bundle(
    tmp_path: Path,
    *,
    asset_names: tuple[str, ...] = V1_PROCESSOR_ASSETS,
    omit: set[str] | None = None,
) -> tuple[Path, str]:
    omit = omit or set()
    bundle = tmp_path / "siglip_bundle"
    bundle.mkdir(parents=True, exist_ok=True)
    weights_bytes = b"synthetic-safetensors-payload"
    (bundle / "model.safetensors").write_bytes(weights_bytes)
    weights_sha256 = hashlib.sha256(weights_bytes).hexdigest()
    for name in asset_names:
        if name in omit:
            continue
        (bundle / name).write_bytes(f"synthetic-content:{name}\n".encode("utf-8"))
    return bundle, weights_sha256


def _expected_processor_digest(bundle: Path, asset_names: tuple[str, ...]) -> str:
    hasher = hashlib.sha256()
    for name in sorted(asset_names):
        file_sha = hashlib.sha256((bundle / name).read_bytes()).hexdigest()
        hasher.update(name.encode("utf-8"))
        hasher.update(b"\0")
        hasher.update(file_sha.encode("ascii"))
        hasher.update(b"\n")
    return hasher.hexdigest()


def _install_fake_transformers(
    monkeypatch: pytest.MonkeyPatch,
    *,
    model: _FakeModel,
    processor: _RecordingProcessor | None = None,
) -> dict[str, list[tuple[tuple[object, ...], dict[str, object]]]]:
    calls: dict[str, list[tuple[tuple[object, ...], dict[str, object]]]] = {
        "model": [],
        "processor": [],
    }
    proc = processor or _RecordingProcessor()

    class _FakeSiglipModel:
        @classmethod
        def from_pretrained(cls, *args, **kwargs):
            calls["model"].append((args, dict(kwargs)))
            return model

    class _FakeSiglipProcessor:
        @classmethod
        def from_pretrained(cls, *args, **kwargs):
            calls["processor"].append((args, dict(kwargs)))
            return proc

    fake_module = ModuleType("transformers")
    fake_module.SiglipModel = _FakeSiglipModel
    fake_module.SiglipProcessor = _FakeSiglipProcessor
    monkeypatch.setitem(sys.modules, "transformers", fake_module)
    return calls


# ---------------------------------------------------------------------------
# Provenance digests and dimension resolution in load_cpu
# ---------------------------------------------------------------------------


def test_load_cpu_computes_v1_processor_and_preprocessing_digests_and_dimension(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bundle, weights_sha = _write_synthetic_bundle(tmp_path, asset_names=V1_PROCESSOR_ASSETS)
    fake_model = _FakeModel(config=SimpleNamespace(projection_dim=1152))
    calls = _install_fake_transformers(monkeypatch, model=fake_model)

    adapter = LocalSiglipEmbeddingAdapter.load_cpu(
        bundle, expected_weights_sha256=weights_sha, revision="rev-synthetic-1"
    )

    assert isinstance(adapter.asset_identity, SiglipAssetIdentity)
    assert adapter.asset_identity.model_root == str(bundle)
    assert adapter.asset_identity.revision == "rev-synthetic-1"
    assert adapter.asset_identity.weights_sha256 == weights_sha
    assert adapter.asset_identity.processor_digest == _expected_processor_digest(bundle, V1_PROCESSOR_ASSETS)
    assert adapter.asset_identity.preprocessing_digest == hashlib.sha256(
        (bundle / "preprocessor_config.json").read_bytes()
    ).hexdigest()
    assert adapter.asset_identity.processor_digest != "NOT_OBSERVED"
    assert adapter.asset_identity.preprocessing_digest != "NOT_OBSERVED"
    assert adapter.asset_identity.dimension == 1152

    assert os.environ["HF_HUB_OFFLINE"] == "1"
    assert os.environ["TRANSFORMERS_OFFLINE"] == "1"
    assert fake_model.moved_to == ["cpu"]
    assert fake_model.eval_called is True
    assert calls["model"][0][1] == {
        "local_files_only": True,
        "trust_remote_code": False,
        "use_safetensors": True,
    }
    assert calls["processor"][0][1] == {
        "local_files_only": True,
        "trust_remote_code": False,
    }


def test_load_cpu_supports_tokenizer_model_asset_family(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bundle, weights_sha = _write_synthetic_bundle(tmp_path, asset_names=TOKENIZER_MODEL_PROCESSOR_ASSETS)
    fake_model = _FakeModel(config=SimpleNamespace(projection_dim=1024))
    _install_fake_transformers(monkeypatch, model=fake_model)

    adapter = LocalSiglipEmbeddingAdapter.load_cpu(bundle, expected_weights_sha256=weights_sha)

    assert adapter.asset_identity is not None
    assert adapter.asset_identity.processor_digest == _expected_processor_digest(
        bundle, TOKENIZER_MODEL_PROCESSOR_ASSETS
    )
    assert adapter.asset_identity.preprocessing_digest == hashlib.sha256(
        (bundle / "preprocessor_config.json").read_bytes()
    ).hexdigest()
    assert adapter.asset_identity.dimension == 1024


@pytest.mark.parametrize("missing_asset", V1_PROCESSOR_ASSETS)
def test_load_cpu_fails_closed_when_v1_processor_asset_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, missing_asset: str
) -> None:
    bundle, weights_sha = _write_synthetic_bundle(
        tmp_path, asset_names=V1_PROCESSOR_ASSETS, omit={missing_asset}
    )
    fake_model = _FakeModel(config=SimpleNamespace(projection_dim=768))
    calls = _install_fake_transformers(monkeypatch, model=fake_model)

    with pytest.raises(ValueError, match=f"^PROCESSOR_ASSET_MISSING:{missing_asset}$"):
        LocalSiglipEmbeddingAdapter.load_cpu(bundle, expected_weights_sha256=weights_sha)

    assert calls["model"] == []
    assert calls["processor"] == []


@pytest.mark.parametrize("missing_asset", ("config.json", "preprocessor_config.json", "tokenizer.json"))
def test_load_cpu_fails_closed_when_tokenizer_model_family_asset_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, missing_asset: str
) -> None:
    bundle, weights_sha = _write_synthetic_bundle(
        tmp_path, asset_names=TOKENIZER_MODEL_PROCESSOR_ASSETS, omit={missing_asset}
    )
    fake_model = _FakeModel(config=SimpleNamespace(projection_dim=768))
    calls = _install_fake_transformers(monkeypatch, model=fake_model)

    with pytest.raises(ValueError, match=f"^PROCESSOR_ASSET_MISSING:{missing_asset}$"):
        LocalSiglipEmbeddingAdapter.load_cpu(bundle, expected_weights_sha256=weights_sha)

    assert calls["model"] == []
    assert calls["processor"] == []


def test_load_cpu_resolves_dimension_from_text_or_vision_config_fallbacks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bundle, weights_sha = _write_synthetic_bundle(tmp_path)

    text_fallback_model = _FakeModel(
        config=SimpleNamespace(text_config=SimpleNamespace(hidden_size=1024))
    )
    _install_fake_transformers(monkeypatch, model=text_fallback_model)
    adapter_text = LocalSiglipEmbeddingAdapter.load_cpu(bundle, expected_weights_sha256=weights_sha)
    assert adapter_text.asset_identity is not None
    assert adapter_text.asset_identity.dimension == 1024

    vision_fallback_model = _FakeModel(
        config=SimpleNamespace(
            projection_dim=None,
            text_config=SimpleNamespace(hidden_size=None),
            vision_config=SimpleNamespace(hidden_size=512),
        )
    )
    _install_fake_transformers(monkeypatch, model=vision_fallback_model)
    adapter_vision = LocalSiglipEmbeddingAdapter.load_cpu(bundle, expected_weights_sha256=weights_sha)
    assert adapter_vision.asset_identity is not None
    assert adapter_vision.asset_identity.dimension == 512


@pytest.mark.parametrize(
    "bad_model",
    [
        _FakeModel(include_config=False),
        _FakeModel(config=None),
        _FakeModel(config=SimpleNamespace()),
        _FakeModel(config=SimpleNamespace(projection_dim=0)),
        _FakeModel(config=SimpleNamespace(projection_dim=-768)),
        _FakeModel(config=SimpleNamespace(projection_dim=True)),
        _FakeModel(config=SimpleNamespace(text_config=SimpleNamespace(hidden_size=0))),
        _FakeModel(config=SimpleNamespace(vision_config=SimpleNamespace(hidden_size=-1))),
    ],
)
def test_load_cpu_fails_closed_when_dimension_unresolved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bad_model: _FakeModel
) -> None:
    bundle, weights_sha = _write_synthetic_bundle(tmp_path)
    _install_fake_transformers(monkeypatch, model=bad_model)

    with pytest.raises(ValueError, match="^MODEL_DIMENSION_UNRESOLVED$"):
        LocalSiglipEmbeddingAdapter.load_cpu(bundle, expected_weights_sha256=weights_sha)


# ---------------------------------------------------------------------------
# Explicit text truncation in embed
# ---------------------------------------------------------------------------


def test_embed_text_passes_truncation_and_default_max_length_without_model_config() -> None:
    processor = _RecordingProcessor(reject_long_without_truncation=True)
    model = _FakeModel(include_config=False)
    adapter = LocalSiglipEmbeddingAdapter(model, processor)

    long_query = " ".join(f"token{i}" for i in range(90))
    result = adapter.embed("text", long_query)

    assert result.status == "SUCCESS"
    assert result.vector == (0.5, 0.25, -0.5)
    assert processor.calls == [
        {
            "text": long_query,
            "padding": "max_length",
            "max_length": 64,
            "truncation": True,
            "return_tensors": "pt",
        }
    ]


def test_embed_text_uses_model_config_max_position_embeddings() -> None:
    processor = _RecordingProcessor()
    model = _FakeModel(
        config=SimpleNamespace(text_config=SimpleNamespace(max_position_embeddings=128))
    )
    adapter = LocalSiglipEmbeddingAdapter(model, processor)

    result = adapter.embed("text", "a ballet rehearsal in a sunlit studio")

    assert result.status == "SUCCESS"
    assert processor.calls == [
        {
            "text": "a ballet rehearsal in a sunlit studio",
            "padding": "max_length",
            "max_length": 128,
            "truncation": True,
            "return_tensors": "pt",
        }
    ]


def test_embed_text_falls_back_to_64_on_invalid_max_position_embeddings() -> None:
    for bad_value in (None, 0, -16, True):
        processor = _RecordingProcessor()
        model = _FakeModel(
            config=SimpleNamespace(text_config=SimpleNamespace(max_position_embeddings=bad_value))
        )
        adapter = LocalSiglipEmbeddingAdapter(model, processor)
        result = adapter.embed("text", "hello")
        assert result.status == "SUCCESS"
        assert processor.calls[0]["max_length"] == 64
        assert processor.calls[0]["truncation"] is True


def test_adapter_enforces_cpu_only() -> None:
    with pytest.raises(ValueError, match="^CPU_ONLY$"):
        LocalSiglipEmbeddingAdapter(_FakeModel(include_config=False), _RecordingProcessor(), device="mps")

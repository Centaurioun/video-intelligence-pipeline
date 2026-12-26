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


def _is_bounded_truncation(kwargs: dict[str, object]) -> bool:
    if kwargs.get("truncation") is not True:
        return False
    max_length = kwargs.get("max_length")
    return isinstance(max_length, int) and max_length <= 64


class _RecordingProcessor:
    def __init__(self, *, reject_long_without_truncation: bool = False):
        self.calls: list[dict[str, object]] = []
        self.reject_long_without_truncation = reject_long_without_truncation

    def _check_text_length(self, kwargs: dict[str, object]) -> None:
        text = kwargs.get("text")
        if not self.reject_long_without_truncation or not isinstance(text, str):
            return
        if len(text.split()) > 64 and not _is_bounded_truncation(kwargs):
            raise ValueError("Sequence length exceeds 64 tokens without truncation")

    def __call__(self, **kwargs):
        self.calls.append(dict(kwargs))
        self._check_text_length(kwargs)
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
        if name not in omit:
            (bundle / name).write_bytes(f"synthetic-content:{name}\n".encode("utf-8"))
    return bundle, weights_sha256


def _expected_processor_digest(bundle: Path, asset_names: tuple[str, ...]) -> str:
    hasher = hashlib.sha256()
    for name in sorted(asset_names):
        file_sha = hashlib.sha256((bundle / name).read_bytes()).hexdigest()
        hasher.update(f"{name}\0{file_sha}\n".encode("utf-8"))
    return hasher.hexdigest()


def _expected_preprocessing_digest(bundle: Path) -> str:
    return hashlib.sha256((bundle / "preprocessor_config.json").read_bytes()).hexdigest()


def _make_fake_loader(
    call_log: list[tuple[tuple[object, ...], dict[str, object]]],
    return_value: object,
):
    class _FakeLoader:
        @classmethod
        def from_pretrained(cls, *args, **kwargs):
            call_log.append((args, dict(kwargs)))
            return return_value

    return _FakeLoader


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
    fake_module = ModuleType("transformers")
    fake_module.SiglipModel = _make_fake_loader(calls["model"], model)
    fake_module.SiglipProcessor = _make_fake_loader(calls["processor"], proc)
    monkeypatch.setitem(sys.modules, "transformers", fake_module)
    return calls


def _expected_text_processor_call(text: str, max_length: int) -> dict[str, object]:
    return {
        "text": text,
        "padding": "max_length",
        "max_length": max_length,
        "truncation": True,
        "return_tensors": "pt",
    }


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
    assert adapter.asset_identity.preprocessing_digest == _expected_preprocessing_digest(bundle)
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
    assert adapter.asset_identity.preprocessing_digest == _expected_preprocessing_digest(bundle)
    assert adapter.asset_identity.dimension == 1024


@pytest.mark.parametrize(
    ("asset_names", "missing_asset"),
    [
        *((V1_PROCESSOR_ASSETS, asset) for asset in V1_PROCESSOR_ASSETS),
        *((TOKENIZER_MODEL_PROCESSOR_ASSETS, asset) for asset in ("config.json", "preprocessor_config.json", "tokenizer.json")),
    ],
)
def test_load_cpu_fails_closed_when_processor_asset_missing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    asset_names: tuple[str, ...],
    missing_asset: str,
) -> None:
    bundle, weights_sha = _write_synthetic_bundle(
        tmp_path, asset_names=asset_names, omit={missing_asset}
    )
    fake_model = _FakeModel(config=SimpleNamespace(projection_dim=768))
    calls = _install_fake_transformers(monkeypatch, model=fake_model)

    with pytest.raises(ValueError, match=f"^PROCESSOR_ASSET_MISSING:{missing_asset}$"):
        LocalSiglipEmbeddingAdapter.load_cpu(bundle, expected_weights_sha256=weights_sha)

    assert calls["model"] == []
    assert calls["processor"] == []


@pytest.mark.parametrize(
    ("config", "expected_dimension"),
    [
        (SimpleNamespace(text_config=SimpleNamespace(hidden_size=1024)), 1024),
        (
            SimpleNamespace(
                projection_dim=None,
                text_config=SimpleNamespace(hidden_size=None),
                vision_config=SimpleNamespace(hidden_size=512),
            ),
            512,
        ),
    ],
)
def test_load_cpu_resolves_dimension_from_text_or_vision_config_fallbacks(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    config: SimpleNamespace,
    expected_dimension: int,
) -> None:
    bundle, weights_sha = _write_synthetic_bundle(tmp_path)
    _install_fake_transformers(monkeypatch, model=_FakeModel(config=config))

    adapter = LocalSiglipEmbeddingAdapter.load_cpu(bundle, expected_weights_sha256=weights_sha)

    assert adapter.asset_identity is not None
    assert adapter.asset_identity.dimension == expected_dimension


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
    adapter = LocalSiglipEmbeddingAdapter(_FakeModel(include_config=False), processor)

    long_query = " ".join(f"token{i}" for i in range(90))
    result = adapter.embed("text", long_query)

    assert result.status == "SUCCESS"
    assert result.vector == (0.5, 0.25, -0.5)
    assert processor.calls == [_expected_text_processor_call(long_query, 64)]


def test_embed_text_uses_model_config_max_position_embeddings() -> None:
    processor = _RecordingProcessor()
    model = _FakeModel(
        config=SimpleNamespace(text_config=SimpleNamespace(max_position_embeddings=128))
    )
    adapter = LocalSiglipEmbeddingAdapter(model, processor)

    query = "a ballet rehearsal in a sunlit studio"
    result = adapter.embed("text", query)

    assert result.status == "SUCCESS"
    assert processor.calls == [_expected_text_processor_call(query, 128)]


@pytest.mark.parametrize("bad_value", [None, 0, -16, True])
def test_embed_text_falls_back_to_64_on_invalid_max_position_embeddings(bad_value: object) -> None:
    processor = _RecordingProcessor()
    model = _FakeModel(
        config=SimpleNamespace(text_config=SimpleNamespace(max_position_embeddings=bad_value))
    )
    adapter = LocalSiglipEmbeddingAdapter(model, processor)

    result = adapter.embed("text", "hello")

    assert result.status == "SUCCESS"
    assert processor.calls == [_expected_text_processor_call("hello", 64)]


def test_adapter_enforces_cpu_only() -> None:
    with pytest.raises(ValueError, match="^CPU_ONLY$"):
        LocalSiglipEmbeddingAdapter(_FakeModel(include_config=False), _RecordingProcessor(), device="mps")

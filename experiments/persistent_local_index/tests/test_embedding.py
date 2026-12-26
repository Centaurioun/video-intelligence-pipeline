"""TDD Task 4: local SigLIP embedding seam for indexing and query.

Two contracts are non-negotiable and inherited from the preserved spike:

1. text preprocessing MUST pass ``padding="max_length"`` (omitting it caused the
   original 7/7 MISS failure);
2. a requested-but-unavailable MPS device MUST fail loudly, never silently fall
   back to CPU.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

import persistent_local_index.cli as index_cli
import persistent_local_index.embedding as embedding
from persistent_local_index.embedding import (
    LocalSiglipProvenance,
    LocalSiglipSession,
    TEXT_MAX_LENGTH,
    assert_session_matches_space,
    build_verified_siglip_space,
    embed_images,
    embed_texts,
    l2_normalize,
    load_session,
)
from persistent_local_index.model_profile import ModelProfile, profile_semantic_space
from persistent_local_index.model_space import (
    TEXT_PREPROCESSING_CONTRACT,
    TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64,
    build_generation_spec,
    digest_image_preprocessing_assets,
    digest_processor_assets,
    load_manifest,
    semantic_space_id,
)
from persistent_local_index.storage import (
    PersistedSample,
    append_source_segment,
    connect_db,
    open_or_create_generation,
    read_generation_state,
)
from conftest import make_model_root


# --- fakes -----------------------------------------------------------------


class _RecordingProcessor:
    """Records call kwargs and passes the batch through, like a real processor."""

    def __init__(self):
        self.calls = []

    def __call__(self, **kwargs):
        self.calls.append(kwargs)
        forwarded = {"input_ids": _TensorStub()}
        for key in ("images", "text"):
            if key in kwargs:
                forwarded[key] = kwargs[key]
        return forwarded


class _TensorStub:
    def to(self, _device):
        return self


class _Output:
    def __init__(self, value: float, rows: int, columns: int = 768):
        self.pooler_output = _FakeTensor(value, rows, columns)


class _FakeTensor:
    """Faithful-enough stand-in for a torch tensor across the pooling seam."""

    def __init__(self, value: float, rows: int, columns: int):
        self._value = value
        self._rows = rows
        self._columns = columns

    @property
    def shape(self):
        return (self._rows, self._columns)

    def detach(self):
        return self

    def to(self, _device):
        return self

    def float(self):
        return self

    def numpy(self):
        return np.full((self._rows, self._columns), self._value, dtype=np.float32)

    def __array__(self, dtype=None):
        data = np.full((self._rows, self._columns), self._value, dtype=np.float32)
        return data.astype(dtype) if dtype else data


def _requested_rows(kwargs: dict) -> int:
    """How many rows the caller asked to embed in this call."""
    for key in ("images", "text", "input_ids"):
        value = kwargs.get(key)
        if value is None:
            continue
        if isinstance(value, (list, tuple)):
            return max(1, len(value))
    return 1


class _FakeModel:
    def __init__(self, value: float = 1.0, *, columns: int = 768, config: object | None = None):
        self.value = value
        self.columns = columns
        if config is not None:
            self.config = config
        self.image_calls = []
        self.text_calls = []

    def to(self, _device):
        return self

    def eval(self):
        return self

    def get_image_features(self, **kwargs):
        self.image_calls.append(kwargs)
        return _Output(self.value, _requested_rows(kwargs), self.columns)

    def get_text_features(self, **kwargs):
        self.text_calls.append(kwargs)
        return _Output(self.value, _requested_rows(kwargs), self.columns)


@dataclass
class _FakeAdapter:
    model: _FakeModel
    processor: _RecordingProcessor


def _session(value: float = 1.0) -> LocalSiglipSession:
    return LocalSiglipSession(
        adapter=_FakeAdapter(_FakeModel(value), _RecordingProcessor()),
        device="cpu",
        dimension=768,
    )


# --- l2 normalization ------------------------------------------------------


def test_l2_normalize_returns_unit_rows_float32():
    raw = np.array([[3.0, 4.0], [0.0, 5.0]], dtype=np.float32)
    unit = l2_normalize(raw)
    assert unit.dtype == np.float32
    np.testing.assert_allclose(np.linalg.norm(unit, axis=1), [1.0, 1.0], rtol=1e-6)
    np.testing.assert_allclose(unit[0], [0.6, 0.8], rtol=1e-6)


def test_l2_normalize_does_not_mutate_input():
    raw = np.array([[3.0, 4.0]], dtype=np.float32)
    before = raw.copy()
    l2_normalize(raw)
    np.testing.assert_array_equal(raw, before)


def test_l2_normalize_rejects_zero_rows():
    with pytest.raises(ValueError, match="ZERO_VECTOR"):
        l2_normalize(np.zeros((1, 768), dtype=np.float32))


def test_l2_normalize_rejects_non_finite():
    bad = np.ones((1, 768), dtype=np.float32)
    bad[0, 0] = np.inf
    with pytest.raises(ValueError, match="NON_FINITE"):
        l2_normalize(bad)


def test_l2_normalize_rejects_empty():
    with pytest.raises(ValueError, match="EMPTY_MATRIX"):
        l2_normalize(np.zeros((0, 768), dtype=np.float32))


# --- text contract ---------------------------------------------------------


def test_text_embedding_requests_max_length_padding():
    session = _session()
    embed_texts(session, ["a line of ballet students in a studio"])
    calls = session.adapter.processor.calls
    assert calls, "text branch never called the processor"
    assert calls[0].get("padding") == "max_length", (
        "TEXT_PREPROCESSING_MISSING_MAX_LENGTH_PADDING: got "
        f"padding={calls[0].get('padding')!r}"
    )


def test_text_embedding_enforces_explicit_truncation_and_max_length():
    session = _session()
    long_query = " ".join(f"token{i}" for i in range(100))
    out = embed_texts(session, [long_query])
    calls = session.adapter.processor.calls
    assert len(calls) == 1
    assert calls[0].get("padding") == "max_length"
    assert calls[0].get("max_length") == TEXT_MAX_LENGTH == 64
    assert calls[0].get("truncation") is True
    assert out.shape == (1, 768)
    np.testing.assert_allclose(np.linalg.norm(out, axis=1), [1.0], rtol=1e-6)


def test_text_embedding_preserves_row_and_dim_mismatch_guards():
    bad_dim_session = LocalSiglipSession(
        adapter=_FakeAdapter(_FakeModel(columns=512), _RecordingProcessor()),
        device="cpu",
        dimension=768,
    )
    with pytest.raises(ValueError, match="EMBEDDING_DIM_MISMATCH"):
        embed_texts(bad_dim_session, ["query"])

    class _WrongRowModel(_FakeModel):
        def get_text_features(self, **kwargs):
            self.text_calls.append(kwargs)
            return _Output(self.value, 1, self.columns)

    bad_row_session = LocalSiglipSession(
        adapter=_FakeAdapter(_WrongRowModel(), _RecordingProcessor()),
        device="cpu",
        dimension=768,
    )
    with pytest.raises(ValueError, match="TEXT_EMBED_ROW_MISMATCH"):
        embed_texts(bad_row_session, ["first", "second"])


def test_text_embedding_returns_normalized_float32_matrix():
    session = _session(value=2.0)
    out = embed_texts(session, ["one", "two"])
    assert out.dtype == np.float32
    assert out.shape == (2, 768)
    np.testing.assert_allclose(np.linalg.norm(out, axis=1), [1.0, 1.0], rtol=1e-6)


def test_text_embedding_empty_sequence_is_rejected():
    with pytest.raises(ValueError, match="NO_TEXTS"):
        embed_texts(_session(), [])


# --- image contract --------------------------------------------------------


def test_image_embedding_returns_normalized_matrix(tmp_path: Path):
    from PIL import Image

    paths = []
    for i in range(3):
        p = tmp_path / f"i{i}.png"
        Image.new("RGB", (32, 32), (i * 40, 10, 10)).save(p)
        paths.append(p)
    session = _session(value=3.0)
    out = embed_images(session, paths, batch_size=2)
    assert out.dtype == np.float32
    assert out.shape == (3, 768)
    np.testing.assert_allclose(np.linalg.norm(out, axis=1), [1.0, 1.0, 1.0], rtol=1e-6)


def test_image_embedding_batches_do_not_change_row_order(tmp_path: Path):
    from PIL import Image

    paths = []
    for i in range(5):
        p = tmp_path / f"i{i}.png"
        Image.new("RGB", (16, 16), (i * 20, 0, 0)).save(p)
        paths.append(p)
    single = _session(value=1.0)
    assert embed_images(single, paths, batch_size=1).shape[0] == 5
    assert len(single.adapter.model.image_calls) == 5
    batched = _session(value=1.0)
    embed_images(batched, paths, batch_size=4)
    assert len(batched.adapter.model.image_calls) == 2


def test_image_embedding_missing_file_fails_closed(tmp_path: Path):
    with pytest.raises(ValueError, match="IMAGE_MISSING"):
        embed_images(_session(), [tmp_path / "nope.png"])


def test_image_embedding_empty_sequence_is_rejected():
    with pytest.raises(ValueError, match="NO_IMAGES"):
        embed_images(_session(), [])


# --- device discipline -----------------------------------------------------


def test_requested_mps_unavailable_fails_loudly(monkeypatch):
    monkeypatch.setattr(embedding, "_mps_available", lambda: False)
    with pytest.raises(RuntimeError, match="MPS_REQUESTED_BUT_UNAVAILABLE"):
        embedding.require_device("mps")


def test_cpu_always_available(monkeypatch):
    monkeypatch.setattr(embedding, "_mps_available", lambda: False)
    assert embedding.require_device("cpu") == "cpu"


def test_unknown_device_rejected():
    with pytest.raises(ValueError, match="UNSUPPORTED_DEVICE"):
        embedding.require_device("cuda")


def test_load_session_verifies_weights_digest_before_loading(monkeypatch, tmp_path: Path):
    """A digest mismatch must fail closed before any model load is attempted."""
    (tmp_path / "model.safetensors").write_bytes(b"not the real weights")
    calls = []
    monkeypatch.setattr(
        embedding, "_load_adapter", lambda *a, **k: calls.append("loaded")
    )
    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        load_session(tmp_path, "0" * 64, device="cpu")
    assert calls == [], "adapter was loaded despite an invalid weights digest"


def test_load_session_missing_weights_fails_closed(tmp_path: Path):
    with pytest.raises(ValueError, match="MODEL_WEIGHTS_NOT_FOUND"):
        load_session(tmp_path, "0" * 64, device="cpu")


def test_load_session_moves_model_to_requested_device(monkeypatch, tmp_path: Path):
    """A valid digest + available MPS must produce an mps session, not a CPU one."""
    import hashlib

    make_model_root(tmp_path)
    payload = b"pretend weights"
    (tmp_path / "model.safetensors").write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    moved = []

    class _Model:
        def to(self, device):
            moved.append(str(device))
            return self

        def eval(self):
            return self

    class _Adapter:
        def __init__(self):
            self.model = _Model()
            self.device = "cpu"

    monkeypatch.setattr(embedding, "_mps_available", lambda: True)
    monkeypatch.setattr(embedding, "_load_adapter", lambda *a, **k: _Adapter())
    session = load_session(tmp_path, digest, device="mps")
    assert session.device == "mps"
    assert session.dimension == 768
    assert isinstance(session.provenance, LocalSiglipProvenance)
    assert session.provenance.processor_digest == digest_processor_assets(tmp_path)
    assert (
        session.provenance.image_preprocessing_digest
        == digest_image_preprocessing_assets(tmp_path)
    )
    assert any("mps" in value for value in moved)


def test_load_session_records_verified_provenance_and_never_not_observed(
    monkeypatch, tmp_path: Path
):
    """load_session computes SHA-256 processor/preprocessing digests outside frozen src/gate0."""
    import hashlib

    make_model_root(tmp_path)
    payload = b"verified weights payload"
    (tmp_path / "model.safetensors").write_bytes(payload)
    weights_digest = hashlib.sha256(payload).hexdigest()

    fake_config = SimpleNamespace(
        vision_config=SimpleNamespace(hidden_size=1152),
        text_config=SimpleNamespace(hidden_size=1152),
    )
    fake_adapter = _FakeAdapter(
        _FakeModel(columns=1152, config=fake_config), _RecordingProcessor()
    )
    monkeypatch.setattr(embedding, "_load_adapter", lambda *a, **k: fake_adapter)

    session = load_session(tmp_path, weights_digest, device="cpu")
    assert session.dimension == 1152
    assert isinstance(session.provenance, LocalSiglipProvenance)
    assert session.provenance.model_root == str(tmp_path)
    assert session.provenance.weights_sha256 == weights_digest
    assert session.provenance.processor_digest == digest_processor_assets(tmp_path)
    assert (
        session.provenance.image_preprocessing_digest
        == digest_image_preprocessing_assets(tmp_path)
    )
    assert session.provenance.processor_digest != "NOT_OBSERVED"
    assert session.provenance.image_preprocessing_digest != "NOT_OBSERVED"
    assert session.provenance.dimension == 1152
    assert session.provenance.text_padding == "max_length"
    assert session.provenance.text_max_length == 64
    assert session.provenance.text_truncation is True

    # Embedding output matches the config-derived dimension end to end.
    out = embed_texts(session, ["a query matching config dimension"])
    assert out.shape == (1, 1152)


def test_load_session_missing_processor_asset_fails_closed_before_loading(
    monkeypatch, tmp_path: Path
):
    """Missing required processor assets must fail closed before _load_adapter is called."""
    import hashlib

    make_model_root(tmp_path)
    (tmp_path / "preprocessor_config.json").unlink()
    payload = b"valid weights with missing processor asset"
    (tmp_path / "model.safetensors").write_bytes(payload)
    weights_digest = hashlib.sha256(payload).hexdigest()

    load_calls = []
    monkeypatch.setattr(
        embedding, "_load_adapter", lambda *a, **k: load_calls.append("loaded")
    )

    with pytest.raises(
        ValueError, match="PROCESSOR_ASSET_MISSING:preprocessor_config.json"
    ):
        load_session(tmp_path, weights_digest, device="cpu")
    assert load_calls == [], "adapter was loaded despite missing processor asset"


def test_load_session_config_dimension_binding_and_validation(
    monkeypatch, tmp_path: Path
):
    """Dimension binds from model.config, rejects mismatches/invalids, falls back only when absent."""
    import hashlib

    make_model_root(tmp_path)
    payload = b"dimension config test weights"
    (tmp_path / "model.safetensors").write_bytes(payload)
    weights_digest = hashlib.sha256(payload).hexdigest()

    # Top-level projection_dim when vision/text subconfigs are absent.
    proj_adapter = _FakeAdapter(
        _FakeModel(columns=1024, config=SimpleNamespace(projection_dim=1024)),
        _RecordingProcessor(),
    )
    monkeypatch.setattr(embedding, "_load_adapter", lambda *a, **k: proj_adapter)
    proj_session = load_session(tmp_path, weights_digest, device="cpu")
    assert proj_session.dimension == 1024
    assert proj_session.provenance.dimension == 1024

    # Synthetic double without model.config falls back to EMBEDDING_DIM (768).
    no_config_adapter = _FakeAdapter(_FakeModel(), _RecordingProcessor())
    monkeypatch.setattr(embedding, "_load_adapter", lambda *a, **k: no_config_adapter)
    fallback_session = load_session(tmp_path, weights_digest, device="cpu")
    assert fallback_session.dimension == 768
    assert fallback_session.provenance.dimension == 768

    # Vision/text dimension mismatch fails closed.
    mismatched_adapter = _FakeAdapter(
        _FakeModel(
            config=SimpleNamespace(
                vision_config=SimpleNamespace(hidden_size=1152),
                text_config=SimpleNamespace(hidden_size=768),
            )
        ),
        _RecordingProcessor(),
    )
    monkeypatch.setattr(embedding, "_load_adapter", lambda *a, **k: mismatched_adapter)
    with pytest.raises(ValueError, match="MODEL_CONFIG_DIMENSION_MISMATCH"):
        load_session(tmp_path, weights_digest, device="cpu")

    # Non-positive or non-int config dimension fails closed.
    invalid_adapter = _FakeAdapter(
        _FakeModel(config=SimpleNamespace(projection_dim=0)),
        _RecordingProcessor(),
    )
    monkeypatch.setattr(embedding, "_load_adapter", lambda *a, **k: invalid_adapter)
    with pytest.raises(ValueError, match="INVALID_MODEL_CONFIG_DIMENSION"):
        load_session(tmp_path, weights_digest, device="cpu")


def test_load_session_rejects_relative_model_root():
    with pytest.raises(ValueError, match="MODEL_PATH_MUST_BE_ABSOLUTE"):
        load_session(Path("relative/model"), "0" * 64, device="cpu")


# --- short/long query bounds & config vs observed dimension ----------------


def test_text_embedding_preserves_short_query_and_bounds_long_query():
    """Short queries retain all tokens padded to 64; long queries are truncated to 64."""

    class _TokenAwareProcessor:
        def __init__(self):
            self.token_batches: list[list[list[str]]] = []

        def __call__(self, *, text, padding, max_length, truncation, return_tensors):
            assert padding == "max_length"
            assert max_length == 64
            assert truncation is True
            assert return_tensors == "pt"
            processed = []
            for item in text:
                tokens = item.split()
                if truncation and len(tokens) > max_length:
                    tokens = tokens[:max_length]
                if padding == "max_length" and len(tokens) < max_length:
                    tokens = tokens + ["<pad>"] * (max_length - len(tokens))
                processed.append(tokens)
            self.token_batches.append(processed)
            return {"input_ids": _TensorStub(), "text": text}

    processor = _TokenAwareProcessor()
    session = LocalSiglipSession(
        adapter=_FakeAdapter(_FakeModel(), processor),
        device="cpu",
        dimension=768,
    )
    short_query = "ballet dancer leaps across stage"
    long_query = " ".join(f"tok{i}" for i in range(100))

    out = embed_texts(session, [short_query, long_query])
    assert out.shape == (2, 768)
    assert len(processor.token_batches) == 1
    short_tokens, long_tokens = processor.token_batches[0]
    assert len(short_tokens) == 64
    assert short_tokens[:5] == short_query.split()
    assert short_tokens[5:] == ["<pad>"] * 59
    assert len(long_tokens) == 64
    assert long_tokens == [f"tok{i}" for i in range(64)]


def test_provenance_distinguishes_config_dimension_from_observed_output_dimension(
    monkeypatch, tmp_path: Path
):
    """config_dimension reflects config metadata; observed_output_dimension is set only after output validation."""
    from PIL import Image

    make_model_root(tmp_path)
    payload = b"dim-separation-weights"
    (tmp_path / "model.safetensors").write_bytes(payload)
    weights_digest = hashlib.sha256(payload).hexdigest()

    # 1. Config-declared dimension is known at load time; runtime output is not yet observed.
    cfg = SimpleNamespace(
        vision_config=SimpleNamespace(hidden_size=768),
        text_config=SimpleNamespace(hidden_size=768),
    )
    monkeypatch.setattr(
        embedding,
        "_load_adapter",
        lambda *a, **k: _FakeAdapter(_FakeModel(columns=768, config=cfg), _RecordingProcessor()),
    )
    session = load_session(tmp_path, weights_digest, device="cpu")
    assert session.provenance is not None
    assert session.provenance.config_dimension == 768
    assert session.observed_output_dimension is None

    # After validated text output, observed_output_dimension is populated.
    embed_texts(session, ["short query"])
    assert session.observed_output_dimension == 768

    # 2. Synthetic double without config has config_dimension=None at load time.
    monkeypatch.setattr(
        embedding,
        "_load_adapter",
        lambda *a, **k: _FakeAdapter(_FakeModel(columns=768), _RecordingProcessor()),
    )
    no_cfg_session = load_session(tmp_path, weights_digest, device="cpu")
    assert no_cfg_session.provenance is not None
    assert no_cfg_session.provenance.config_dimension is None
    assert no_cfg_session.observed_output_dimension is None

    # 3. Runtime output width disagreeing with config_dimension fails closed without recording observation.
    mismatch_adapter = _FakeAdapter(_FakeModel(columns=512, config=cfg), _RecordingProcessor())
    monkeypatch.setattr(embedding, "_load_adapter", lambda *a, **k: mismatch_adapter)
    mismatch_session = load_session(tmp_path, weights_digest, device="cpu")
    assert mismatch_session.provenance is not None
    assert mismatch_session.provenance.config_dimension == 768
    assert mismatch_session.observed_output_dimension is None

    with pytest.raises(ValueError, match="EMBEDDING_DIM_MISMATCH:512!=768"):
        embed_texts(mismatch_session, ["query"])
    assert mismatch_session.observed_output_dimension is None

    img_path = tmp_path / "sample.png"
    Image.new("RGB", (16, 16), (10, 20, 30)).save(img_path)
    with pytest.raises(ValueError, match="EMBEDDING_DIM_MISMATCH:512!=768"):
        embed_images(mismatch_session, [img_path])
    assert mismatch_session.observed_output_dimension is None


def test_load_session_rejects_config_file_vs_adapter_config_mismatch(
    monkeypatch, tmp_path: Path
):
    make_model_root(tmp_path)
    (tmp_path / "config.json").write_text(
        json.dumps({"vision_config": {"hidden_size": 768}, "text_config": {"hidden_size": 768}}),
        encoding="utf-8",
    )
    payload = b"config-file-vs-adapter"
    (tmp_path / "model.safetensors").write_bytes(payload)
    weights_digest = hashlib.sha256(payload).hexdigest()

    adapter_1152 = _FakeAdapter(
        _FakeModel(columns=1152, config=SimpleNamespace(projection_dim=1152)),
        _RecordingProcessor(),
    )
    monkeypatch.setattr(embedding, "_load_adapter", lambda *a, **k: adapter_1152)
    with pytest.raises(ValueError, match="MODEL_CONFIG_DIMENSION_MISMATCH:config_file=768:adapter=1152"):
        load_session(tmp_path, weights_digest, device="cpu")

    # Invalid config.json dimension fails closed before _load_adapter.
    (tmp_path / "config.json").write_text(json.dumps({"projection_dim": -4}), encoding="utf-8")
    load_calls = []
    monkeypatch.setattr(embedding, "_load_adapter", lambda *a, **k: load_calls.append("loaded"))
    with pytest.raises(ValueError, match="INVALID_MODEL_CONFIG_DIMENSION"):
        load_session(tmp_path, weights_digest, device="cpu")
    assert load_calls == []


# --- authoritative SemanticSpace & persisted generation attribution --------


def _make_v1_bundle_and_profile(root: Path, *, text_contract: str = TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64):
    make_model_root(root)
    (root / "config.json").write_text(
        json.dumps({"vision_config": {"hidden_size": 768}, "text_config": {"hidden_size": 768}}),
        encoding="utf-8",
    )
    revision = "7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed"
    (root / "revision.txt").write_text(revision + "\n", encoding="utf-8")
    weights = b"v1-authoritative-profile-weights"
    (root / "model.safetensors").write_bytes(weights)
    weights_sha256 = hashlib.sha256(weights).hexdigest()
    processor_digest = digest_processor_assets(root)
    image_digest = digest_image_preprocessing_assets(root)
    profile = ModelProfile(
        profile_id="vip-v1-siglip-base-224",
        model_id="google/siglip-base-patch16-224",
        family="siglip",
        frozen_revision=revision,
        weights_sha256=weights_sha256,
        processor_asset_digests=(("processor", processor_digest),),
        processor_digest=processor_digest,
        image_preprocessing_digest=image_digest,
        text_preprocessing_contract=text_contract,
        image_size=224,
        patch_size=16,
        embedding_dim=768,
        output_dtype="float32",
        normalization="l2",
        loader_kind="siglip-v1",
        device_backend="cpu",
        precision_policy_id="v1-float32",
        precision_policy_version=1,
    )
    return profile


def test_load_session_binds_and_validates_v1_profile(
    monkeypatch, tmp_path: Path
):
    model_root = tmp_path / "model"
    profile = _make_v1_bundle_and_profile(model_root)
    expected_space = build_verified_siglip_space(
        model_root, profile.weights_sha256, profile=profile
    )
    cfg = SimpleNamespace(
        vision_config=SimpleNamespace(hidden_size=768),
        text_config=SimpleNamespace(hidden_size=768),
    )
    monkeypatch.setattr(
        embedding,
        "_load_adapter",
        lambda *a, **k: _FakeAdapter(_FakeModel(columns=768, config=cfg), _RecordingProcessor()),
    )

    session = load_session(
        model_root,
        profile.weights_sha256,
        device="cpu",
        profile=profile,
        expected_space=expected_space,
    )
    assert session.provenance is not None
    assert session.provenance.model_identity == profile.model_id
    assert session.provenance.frozen_revision == profile.frozen_revision
    assert session.provenance.profile_id == profile.profile_id
    assert session.provenance.text_preprocessing_contract == TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64
    assert session.provenance.config_dimension == 768
    assert session.observed_output_dimension is None


@pytest.mark.parametrize(
    ("overrides", "error_pattern"),
    [
        ({"text_preprocessing_contract": TEXT_PREPROCESSING_CONTRACT}, "MODEL_PROFILE_TEXT_CONTRACT_MISMATCH"),
        ({"weights_sha256": "a" * 64}, "MODEL_PROFILE_WEIGHTS_MISMATCH"),
        ({"processor_digest": "b" * 64}, "MODEL_PROFILE_PROCESSOR_DIGEST_MISMATCH"),
        ({"image_preprocessing_digest": "c" * 64}, "MODEL_PROFILE_IMAGE_PREPROCESSING_DIGEST_MISMATCH"),
    ],
)
def test_load_session_rejects_v1_profile_mismatches(
    tmp_path: Path, overrides: dict[str, object], error_pattern: str
):
    model_root = tmp_path / "model"
    profile = _make_v1_bundle_and_profile(model_root)
    with pytest.raises(ValueError, match=error_pattern):
        load_session(
            model_root,
            profile.weights_sha256,
            device="cpu",
            profile=replace(profile, **overrides),
        )


def test_load_session_rejects_space_identity_revision_and_config_dim_mismatches(
    monkeypatch, tmp_path: Path
):
    model_root = tmp_path / "model"
    profile = _make_v1_bundle_and_profile(model_root)
    expected_space = build_verified_siglip_space(
        model_root, profile.weights_sha256, profile=profile
    )
    with pytest.raises(ValueError, match="MODEL_IDENTITY_MISMATCH"):
        load_session(
            model_root,
            profile.weights_sha256,
            device="cpu",
            profile=profile,
            expected_space=replace(expected_space, model_identity="other/model"),
        )
    with pytest.raises(ValueError, match="MODEL_REVISION_MISMATCH"):
        load_session(
            model_root,
            profile.weights_sha256,
            device="cpu",
            profile=profile,
            expected_space=replace(expected_space, frozen_revision="0" * 40),
        )

    # Config dimension mismatch against profile fails closed.
    bad_cfg = SimpleNamespace(projection_dim=1152)
    (model_root / "config.json").write_text("synthetic-stub-no-json", encoding="utf-8")
    updated_proc = digest_processor_assets(model_root)
    updated_profile = replace(
        profile,
        processor_asset_digests=(("processor", updated_proc),),
        processor_digest=updated_proc,
    )
    monkeypatch.setattr(
        embedding,
        "_load_adapter",
        lambda *a, **k: _FakeAdapter(_FakeModel(columns=1152, config=bad_cfg), _RecordingProcessor()),
    )
    with pytest.raises(ValueError, match="MODEL_PROFILE_DIMENSION_MISMATCH"):
        load_session(model_root, updated_profile.weights_sha256, device="cpu", profile=updated_profile)


def test_persisted_generation_attribution_matches_independent_profile_identity_and_rejects_mismatches(
    monkeypatch, tmp_path: Path
):
    """Persisted manifest & SQLite generation_state match independently sourced profile identity."""
    from PIL import Image

    model_root = tmp_path / "model"
    profile = _make_v1_bundle_and_profile(model_root)
    expected_space = build_verified_siglip_space(
        model_root, profile.weights_sha256, profile=profile
    )
    assert expected_space == profile_semantic_space(profile)
    assert expected_space.text_preprocessing_contract == TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64

    cfg = SimpleNamespace(
        vision_config=SimpleNamespace(hidden_size=768),
        text_config=SimpleNamespace(hidden_size=768),
    )
    monkeypatch.setattr(
        embedding,
        "_load_adapter",
        lambda *a, **k: _FakeAdapter(_FakeModel(columns=768, config=cfg), _RecordingProcessor()),
    )
    session = load_session(model_root, profile.weights_sha256, device="cpu", profile=profile)
    assert_session_matches_space(session, expected_space)

    # Persist generation record and one synthetic vector row, then verify on-disk attribution.
    spec = build_generation_spec(expected_space)
    index_root = tmp_path / "index"
    generation = open_or_create_generation(index_root, spec)
    frame = tmp_path / "frame0.png"
    Image.new("RGB", (16, 16), (255, 0, 0)).save(frame)
    vectors = embed_images(session, [frame])
    assert session.observed_output_dimension == 768
    assert_session_matches_space(session, expected_space)

    conn = connect_db(generation)
    try:
        append_source_segment(
            generation,
            conn,
            source_sha256="f" * 64,
            source_metadata={
                "size_bytes": 128,
                "stream_index": 0,
                "codec": "h264",
                "width": 16,
                "height": 16,
                "timebase_num": 1,
                "timebase_den": 30,
                "duration_seconds": 1.0,
            },
            samples=[
                PersistedSample(
                    pts=0,
                    timebase_num=1,
                    timebase_den=30,
                    pts_time=0.0,
                    timestamp_human="00:00:00.000",
                    thumbnail_stage_path=frame,
                )
            ],
            normalized_vectors=vectors,
            expected_dim=spec.space.embedding_dim,
        )
        state = read_generation_state(conn)
    finally:
        conn.close()

    manifest = load_manifest(generation.manifest)
    assert manifest["generation_id"] == spec.generation_id
    assert manifest["space_id"] == semantic_space_id(expected_space)
    assert manifest["space"]["model_identity"] == profile.model_id
    assert manifest["space"]["frozen_revision"] == profile.frozen_revision
    assert manifest["space"]["weights_sha256"] == profile.weights_sha256
    assert manifest["space"]["processor_digest"] == profile.processor_digest
    assert manifest["space"]["image_preprocessing_digest"] == profile.image_preprocessing_digest
    assert manifest["space"]["text_preprocessing_contract"] == TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64
    assert manifest["space"]["embedding_dim"] == 768
    assert state["generation_id"] == spec.generation_id
    assert state["space_id"] == spec.space_id
    assert state["committed_row_count"] == 1
    assert state["committed_vector_bytes"] == 768 * 4

    # assert_session_matches_space fails closed on every identity/digest/contract/dimension mismatch.
    with pytest.raises(ValueError, match="SESSION_PROVENANCE_MISSING"):
        assert_session_matches_space(_session(), expected_space)

    mismatch_cases = [
        ("model_identity", replace(expected_space, model_identity="other/model")),
        ("frozen_revision", replace(expected_space, frozen_revision="0" * 40)),
        ("weights_sha256", replace(expected_space, weights_sha256="0" * 64)),
        ("processor_digest", replace(expected_space, processor_digest="0" * 64)),
        ("image_preprocessing_digest", replace(expected_space, image_preprocessing_digest="0" * 64)),
        ("text_preprocessing_contract", replace(expected_space, text_preprocessing_contract=TEXT_PREPROCESSING_CONTRACT)),
        ("embedding_dim", replace(expected_space, embedding_dim=1152)),
    ]
    for field_name, bad_space in mismatch_cases:
        with pytest.raises(ValueError, match=f"SESSION_SPACE_MISMATCH:{field_name}"):
            assert_session_matches_space(session, bad_space)


def test_cli_space_and_open_validated_session_enforce_truncated_contract_and_provenance(
    monkeypatch, tmp_path: Path
):
    model_root = tmp_path / "model"
    profile = _make_v1_bundle_and_profile(model_root)
    real_args = SimpleNamespace(
        model_root=str(model_root),
        weights_sha256=profile.weights_sha256,
        model_identity=profile.model_id,
        model_revision=profile.frozen_revision,
        fake_embedder=False,
    )
    space = index_cli._build_space(real_args)
    assert space.text_preprocessing_contract == TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64

    # Historical padding=max_length space must be rejected by _open_validated_session.
    historical_space = replace(space, text_preprocessing_contract=TEXT_PREPROCESSING_CONTRACT)
    with pytest.raises(ValueError, match="MODEL_SPACE_BINDING_MISMATCH"):
        index_cli._open_validated_session(
            model_root, profile.weights_sha256, "cpu", profile.frozen_revision, historical_space
        )

    # Valid real open binds model_identity/frozen_revision and passes assert_session_matches_space.
    cfg = SimpleNamespace(
        vision_config=SimpleNamespace(hidden_size=768),
        text_config=SimpleNamespace(hidden_size=768),
    )
    monkeypatch.setattr(
        embedding,
        "_load_adapter",
        lambda *a, **k: _FakeAdapter(_FakeModel(columns=768, config=cfg), _RecordingProcessor()),
    )
    opened = index_cli._open_validated_session(
        model_root, profile.weights_sha256, "cpu", profile.frozen_revision, space
    )
    assert isinstance(opened, LocalSiglipSession)
    assert opened.provenance is not None
    assert opened.provenance.model_identity == profile.model_id
    assert opened.provenance.frozen_revision == profile.frozen_revision
    assert opened.provenance.text_preprocessing_contract == TEXT_PREPROCESSING_CONTRACT_TRUNCATED_64

    # Mismatched session returned by loader is rejected at the CLI boundary.
    monkeypatch.setattr(
        index_cli,
        "load_session",
        lambda *a, **k: LocalSiglipSession(
            adapter=_FakeAdapter(_FakeModel(), _RecordingProcessor()),
            device="cpu",
            dimension=768,
            provenance=replace(opened.provenance, model_identity="spoofed/model"),
        ),
    )
    with pytest.raises(ValueError, match="MODEL_SPACE_BINDING_MISMATCH:SESSION_SPACE_MISMATCH:model_identity"):
        index_cli._open_validated_session(
            model_root, profile.weights_sha256, "cpu", profile.frozen_revision, space
        )

    # config.json dimension mismatch fails closed in _build_space for real V1.
    (model_root / "config.json").write_text(json.dumps({"projection_dim": 1152}), encoding="utf-8")
    with pytest.raises(ValueError, match="MODEL_CONFIG_DIMENSION_MISMATCH"):
        index_cli._build_space(real_args)


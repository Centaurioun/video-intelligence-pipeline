"""Gate-1 TDD: model-free SigLIP2 session SOURCE boundary.

The plan-named native adapter entry points (``open_siglip2_session`` /
``Siglip2Session.encode_image_paths`` / ``encode_texts``) do not exist yet.  This
module defines the *source* boundary only: no authentic tokenizer, processor,
model, device, cache, or network access.  The genuine native runtime remains
PENDING separate owner authorization and native acceptance.

Tests inject in-memory doubles; they never open a real model bundle.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Sequence

import numpy as np
import pytest

from persistent_local_index.model_profile import ModelProfile
from persistent_local_index.siglip2_native import (
    AuthenticSiglip2Session,
    Siglip2Session,
    open_authentic_siglip2_session,
    open_siglip2_session,
)


def _siglip2_profile(
    profile_id: str = "vip-v2-siglip2-base-224",
    *,
    device_backend: str = "pytorch-mps",
) -> ModelProfile:
    if profile_id == "vip-v2-siglip2-so400m-384":
        model_id, dim, size, patch = (
            "google/siglip2-so400m-patch14-384",
            1152,
            384,
            14,
        )
        text_contract = "vip-v2-siglip2-so400m-384:text-synthetic:v1"
    else:
        model_id, dim, size, patch = (
            "google/siglip2-base-patch16-224",
            768,
            224,
            16,
        )
        text_contract = "vip-v2-siglip2-base-224:text-synthetic:v1"
    assets = (("tokenizer.json", "d" * 64),)
    processor_payload = json.dumps(
        {
            "identity_mapping": "vip-processor-assets-v1",
            "assets": [{"name": name, "sha256": digest} for name, digest in sorted(assets)],
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return ModelProfile(
        profile_id=profile_id,
        model_id=model_id,
        family="siglip2",
        frozen_revision="1" * 40,
        weights_sha256="c" * 64,
        processor_asset_digests=assets,
        processor_digest=hashlib.sha256(processor_payload.encode("utf-8")).hexdigest(),
        image_preprocessing_digest="b" * 64,
        text_preprocessing_contract=text_contract,
        image_size=size,
        patch_size=patch,
        embedding_dim=dim,
        output_dtype="float32",
        normalization="l2",
        loader_kind="siglip2-auto",
        device_backend=device_backend,
        precision_policy_id="siglip2-fp16-compute-fp32-output",
        precision_policy_version=1,
    )


def _unit(seed: str, dim: int) -> np.ndarray:
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    rng = np.random.default_rng(int.from_bytes(digest[:8], "big"))
    vector = rng.standard_normal(dim).astype(np.float32)
    return vector / np.linalg.norm(vector)


class _FakeImplementation:
    """In-memory double: deterministic rows, records injected inputs."""

    def __init__(
        self,
        profile: ModelProfile,
        *,
        runtime_identity: str = "source-only-test-double/v1",
        authentic: bool = False,
    ) -> None:
        self.profile = profile
        self.runtime_identity = runtime_identity
        self.authentic = authentic
        self.image_calls: list[list[Any]] = []
        self.text_calls: list[list[str]] = []

    def encode_image_paths(self, paths: Sequence[Any]) -> np.ndarray:
        self.image_calls.append(list(paths))
        rows = [_unit(f"image:{path}", self.profile.embedding_dim) for path in paths]
        return np.stack(rows).astype(np.float32)

    def encode_texts(self, texts: Sequence[str]) -> np.ndarray:
        self.text_calls.append(list(texts))
        rows = [_unit(f"text:{text}", self.profile.embedding_dim) for text in texts]
        return np.stack(rows).astype(np.float32)


def _loader_for(implementation: Any):
    calls: list[tuple[Path, str]] = []

    def loader(model_root: Path, device: str) -> Any:
        calls.append((Path(model_root), device))
        return implementation

    loader.calls = calls  # type: ignore[attr-defined]
    return loader


def _model_root(tmp_path: Path) -> Path:
    root = tmp_path / "model"
    root.mkdir()
    return root


# --- open-time fail-closed boundary ---------------------------------------


def test_open_requires_an_injected_loader(tmp_path: Path):
    """No default authentic loader: source-only slice cannot silently load."""
    with pytest.raises(ValueError, match="SIGLIP2_AUTHENTIC_RUNTIME_UNAVAILABLE"):
        open_siglip2_session(_siglip2_profile(), _model_root(tmp_path), device="mps")


def _v1_profile() -> ModelProfile:
    """Valid V1 profile: a real profile, but not a SigLIP2 adapter target."""
    return ModelProfile(
        profile_id="vip-v1-siglip-base-224",
        model_id="google/siglip-base-patch16-224",
        family="siglip",
        frozen_revision="7fd15f0689c79d79e38b1c2e2e2370a7bf2761ed",
        weights_sha256="2c63cb7d1f2e95ba501893cbb8faeb4ea9a3af295498d35097126228659c2af8",
        processor_asset_digests=(
            ("processor", "4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980"),
        ),
        processor_digest="4806b21bbf8b71362f21a021f2be993f6339e67c212f776f73b03b8f12ea7980",
        image_preprocessing_digest="d11ccb80f15d358a11bdb070e92e2d889005874b7db15823d5f10d9b2533b14a",
        text_preprocessing_contract="padding=max_length",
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


def test_open_rejects_non_siglip2_profile(tmp_path: Path):
    with pytest.raises(ValueError, match="SIGLIP2_PROFILE_REQUIRED"):
        open_siglip2_session(
            _v1_profile(), _model_root(tmp_path), device="cpu", loader=lambda r, d: None
        )


def test_open_rejects_relative_model_root(tmp_path: Path):
    with pytest.raises(ValueError, match="SIGLIP2_MODEL_ROOT_MUST_BE_ABSOLUTE"):
        open_siglip2_session(
            _siglip2_profile(), Path("model"), device="mps", loader=lambda r, d: None
        )


def test_open_rejects_missing_model_root(tmp_path: Path):
    with pytest.raises(ValueError, match="SIGLIP2_MODEL_ROOT_NOT_FOUND"):
        open_siglip2_session(
            _siglip2_profile(),
            tmp_path / "missing",
            device="mps",
            loader=lambda r, d: None,
        )


def test_open_rejects_device_disagreeing_with_profile(tmp_path: Path):
    """The profile pins device_backend because it enters representation identity."""
    with pytest.raises(
        ValueError, match=r"SIGLIP2_DEVICE_PROFILE_MISMATCH:cpu!=mps"
    ):
        open_siglip2_session(
            _siglip2_profile(),
            _model_root(tmp_path),
            device="cpu",
            loader=lambda r, d: None,
        )


def test_open_rejects_non_callable_loader(tmp_path: Path):
    with pytest.raises(ValueError, match="SIGLIP2_LOADER_REQUIRED"):
        open_siglip2_session(
            _siglip2_profile(), _model_root(tmp_path), device="mps", loader="nope"
        )


def test_open_rejects_incomplete_session_interface(tmp_path: Path):
    class OnlyImages:
        runtime_identity = "partial/v1"

        def encode_image_paths(self, paths):
            return np.zeros((len(paths), 768), dtype=np.float32)

    with pytest.raises(
        ValueError, match=r"SIGLIP2_SESSION_INTERFACE_INCOMPLETE:encode_texts"
    ):
        open_siglip2_session(
            _siglip2_profile(),
            _model_root(tmp_path),
            device="mps",
            loader=lambda r, d: OnlyImages(),
        )


def test_open_rejects_implementation_without_runtime_identity(tmp_path: Path):
    implementation = _FakeImplementation(_siglip2_profile())
    implementation.runtime_identity = ""
    with pytest.raises(ValueError, match="SIGLIP2_SESSION_IDENTITY_REQUIRED"):
        open_siglip2_session(
            _siglip2_profile(),
            _model_root(tmp_path),
            device="mps",
            loader=lambda r, d: implementation,
        )


def test_open_refuses_authentic_claim_from_injected_double(tmp_path: Path):
    """A double may not impersonate an authentic runtime without native acceptance."""
    implementation = _FakeImplementation(_siglip2_profile(), authentic=True)
    with pytest.raises(
        ValueError, match="SIGLIP2_AUTHENTIC_HANDOFF_REQUIRES_NATIVE_ACCEPTANCE"
    ):
        open_siglip2_session(
            _siglip2_profile(),
            _model_root(tmp_path),
            device="mps",
            loader=lambda r, d: implementation,
        )


def test_open_rejects_implementation_without_declared_profile(tmp_path: Path):
    """An implementation that cannot declare its profile identity must fail closed."""

    class _NoProfile:
        runtime_identity = "synthetic:no-profile"

        def encode_image_paths(self, paths):
            return np.zeros((len(paths), 768), dtype=np.float32)

        def encode_texts(self, texts):
            return np.zeros((len(texts), 768), dtype=np.float32)

    with pytest.raises(ValueError, match="SIGLIP2_SESSION_PROFILE_MISMATCH"):
        open_siglip2_session(
            _siglip2_profile(),
            _model_root(tmp_path),
            device="mps",
            loader=lambda r, d: _NoProfile(),
        )


def test_open_rejects_implementation_for_another_profile(tmp_path: Path):
    other = _siglip2_profile("vip-v2-siglip2-so400m-384")
    with pytest.raises(ValueError, match="SIGLIP2_SESSION_PROFILE_MISMATCH"):
        open_siglip2_session(
            _siglip2_profile(),
            _model_root(tmp_path),
            device="mps",
            loader=lambda r, d: _FakeImplementation(other),
        )


# --- construction + output validation -------------------------------------


def test_open_passes_root_and_device_to_the_injected_loader(tmp_path: Path):
    profile = _siglip2_profile()
    root = _model_root(tmp_path)
    loader = _loader_for(_FakeImplementation(profile))
    session = open_siglip2_session(profile, root, device="mps", loader=loader)
    assert loader.calls == [(root, "mps")]
    assert session.profile is profile
    assert session.authentic is False


def test_session_encodes_768_rows_at_profile_width(tmp_path: Path):
    profile = _siglip2_profile()
    session = open_siglip2_session(
        profile,
        _model_root(tmp_path),
        device="mps",
        loader=lambda r, d: _FakeImplementation(profile),
    )
    images = session.encode_image_paths([tmp_path / "a.jpg", tmp_path / "b.jpg"])
    texts = session.encode_texts(["a query", "another query", "third"])
    assert images.shape == (2, 768) and images.dtype == np.float32
    assert texts.shape == (3, 768) and texts.dtype == np.float32


def test_session_encodes_1152_rows_at_profile_width(tmp_path: Path):
    profile = _siglip2_profile("vip-v2-siglip2-so400m-384")
    session = open_siglip2_session(
        profile,
        _model_root(tmp_path),
        device="mps",
        loader=lambda r, d: _FakeImplementation(profile),
    )
    assert session.encode_image_paths([tmp_path / "a.jpg"]).shape == (1, 1152)
    assert session.encode_texts(["q"]).shape == (1, 1152)


def test_session_rejects_wrong_row_count(tmp_path: Path):
    profile = _siglip2_profile()

    class WrongRows(_FakeImplementation):
        def encode_texts(self, texts):
            return np.zeros((1, 768), dtype=np.float32)

    session = open_siglip2_session(
        profile,
        _model_root(tmp_path),
        device="mps",
        loader=lambda r, d: WrongRows(profile),
    )
    with pytest.raises(ValueError, match="ADAPTER_OUTPUT_SHAPE_INVALID"):
        session.encode_texts(["one", "two"])


def test_session_rejects_wrong_width(tmp_path: Path):
    profile = _siglip2_profile()

    class WrongWidth(_FakeImplementation):
        def encode_image_paths(self, paths):
            return np.zeros((len(paths), 767), dtype=np.float32)

    session = open_siglip2_session(
        profile,
        _model_root(tmp_path),
        device="mps",
        loader=lambda r, d: WrongWidth(profile),
    )
    with pytest.raises(ValueError, match="ADAPTER_OUTPUT_SHAPE_INVALID"):
        session.encode_image_paths([tmp_path / "a.jpg"])


@pytest.mark.parametrize(
    "payload",
    [
        np.array([[np.nan] * 768], dtype=np.float32),
        np.array([[np.inf] * 768], dtype=np.float32),
        np.array([[1 + 2j] * 768], dtype=np.complex64),
        np.array([["not-a-number"] * 768]),
    ],
)
def test_session_rejects_invalid_values(tmp_path: Path, payload: np.ndarray):
    profile = _siglip2_profile()

    class BadValues(_FakeImplementation):
        def encode_texts(self, texts):
            return payload

    session = open_siglip2_session(
        profile,
        _model_root(tmp_path),
        device="mps",
        loader=lambda r, d: BadValues(profile),
    )
    with pytest.raises(ValueError, match="ADAPTER_OUTPUT_VALUES_INVALID"):
        session.encode_texts(["q"])


def test_session_normalizes_dtype_to_float32(tmp_path: Path):
    profile = _siglip2_profile()

    class Float64(_FakeImplementation):
        def encode_texts(self, texts):
            return np.ones((len(texts), 768), dtype=np.float64)

    session = open_siglip2_session(
        profile,
        _model_root(tmp_path),
        device="mps",
        loader=lambda r, d: Float64(profile),
    )
    rows = session.encode_texts(["q"])
    assert rows.dtype == np.float32
    assert rows.flags["C_CONTIGUOUS"]


# --- source-only proof -----------------------------------------------------


def test_open_and_encode_never_read_model_assets(tmp_path: Path, monkeypatch):
    """The source boundary must not open files inside the model root."""
    profile = _siglip2_profile()
    root = _model_root(tmp_path)
    (root / "tokenizer.json").write_bytes(b"sentinel")

    def _deny(self, *args, **kwargs):  # noqa: ANN001
        raise AssertionError(f"model asset opened by source-only boundary: {self}")

    monkeypatch.setattr(Path, "open", _deny)
    monkeypatch.setattr(Path, "read_bytes", _deny)
    monkeypatch.setattr(Path, "read_text", _deny)

    session = open_siglip2_session(
        profile,
        root,
        device="mps",
        loader=lambda r, d: _FakeImplementation(profile),
    )
    assert session.encode_texts(["q"])[0] is not None
    assert np.isfinite(session.encode_image_paths([tmp_path / "absent.jpg"])).all()


def test_open_does_not_call_loader_when_prevalidation_fails(tmp_path: Path):
    """Profile/root/device failures must refuse before any injected loader runs."""
    loader = _loader_for(_FakeImplementation(_siglip2_profile()))

    with pytest.raises(ValueError, match="SIGLIP2_DEVICE_PROFILE_MISMATCH"):
        open_siglip2_session(
            _siglip2_profile(), _model_root(tmp_path), device="cpu", loader=loader
        )
    with pytest.raises(ValueError, match="SIGLIP2_MODEL_ROOT_NOT_FOUND"):
        open_siglip2_session(
            _siglip2_profile(), tmp_path / "absent", device="mps", loader=loader
        )
    assert loader.calls == []


def test_open_accepts_implementation_without_authentic_attribute(tmp_path: Path):
    """A missing `authentic` flag is a non-claim; the wrapper still reports False."""
    profile = _siglip2_profile()
    implementation = _FakeImplementation(profile)
    del implementation.authentic

    session = open_siglip2_session(
        profile, _model_root(tmp_path), device="mps", loader=_loader_for(implementation)
    )

    assert session.authentic is False


def test_open_accepts_equal_value_profile_from_implementation(tmp_path: Path):
    """Value equality is the identity contract for a frozen profile dataclass."""
    profile = _siglip2_profile()
    equal_copy = _siglip2_profile()
    assert equal_copy == profile
    assert equal_copy is not profile

    session = open_siglip2_session(
        profile,
        _model_root(tmp_path),
        device="mps",
        loader=_loader_for(_FakeImplementation(equal_copy)),
    )

    assert session.profile is profile


def test_open_wrapper_reports_non_authentic_and_validates_width(tmp_path: Path):
    profile = _siglip2_profile()
    session = open_siglip2_session(
        profile,
        _model_root(tmp_path),
        device="mps",
        loader=_loader_for(_FakeImplementation(profile)),
    )

    assert session.authentic is False
    assert session.encode_image_paths([Path("a.jpg")]).shape == (1, 768)
    assert session.encode_texts(["a", "b"]).shape == (2, 768)


# --------------------------------------------------------------------------
# Authentic loader refusal tests using synthetic roots only
# --------------------------------------------------------------------------


def test_open_authentic_session_rejects_relative_root():
    with pytest.raises(ValueError, match="SIGLIP2_MODEL_ROOT_MUST_BE_ABSOLUTE"):
        open_authentic_siglip2_session(model_root=Path("relative/path"), device="cpu")


def test_open_authentic_session_rejects_missing_root(tmp_path: Path):
    with pytest.raises(ValueError, match="SIGLIP2_MODEL_ROOT_NOT_FOUND"):
        open_authentic_siglip2_session(model_root=tmp_path / "nonexistent", device="cpu")


def test_open_authentic_session_rejects_device_mismatch(tmp_path: Path):
    root = tmp_path / "synthetic-model"
    root.mkdir()
    profile_mps = _siglip2_profile(device_backend="pytorch-mps")
    with pytest.raises(ValueError, match="SIGLIP2_DEVICE_PROFILE_MISMATCH"):
        open_authentic_siglip2_session(profile=profile_mps, model_root=root, device="cpu")


def test_open_authentic_session_rejects_non_siglip2_profile(tmp_path: Path):
    root = tmp_path / "synthetic-model"
    root.mkdir()
    with pytest.raises(ValueError, match="SIGLIP2_PROFILE_REQUIRED"):
        open_authentic_siglip2_session(profile=_v1_profile(), model_root=root, device="cpu")


def test_open_authentic_session_rejects_unsupported_v2_profile(tmp_path: Path):
    root = tmp_path / "synthetic-model"
    root.mkdir()
    so400m = _siglip2_profile("vip-v2-siglip2-so400m-384")
    with pytest.raises(ValueError, match="UNSUPPORTED_SIGLIP2_PROFILE"):
        open_authentic_siglip2_session(profile=so400m, model_root=root, device="mps")


def test_open_authentic_session_enforces_safetensors_and_fp32(monkeypatch, tmp_path: Path):
    import sys
    from types import SimpleNamespace
    from persistent_local_index import siglip2_native

    calls = {}

    class _Loader:
        @staticmethod
        def from_pretrained(root, **kwargs):
            calls[root.name] = kwargs
            return object()

    class _Model:
        def to(self, _device):
            return self

        def eval(self):
            return self

        def parameters(self):
            import torch
            from types import SimpleNamespace

            return iter((SimpleNamespace(dtype=torch.float16),))

    class _ModelLoader:
        @staticmethod
        def from_pretrained(root, **kwargs):
            calls["model_root"] = (root, kwargs)
            return _Model()

    profile = _siglip2_profile(device_backend="pytorch-cpu")

    def _return_validated_profile(
        _profile, _root, _device, *, verified_weights_sha256=None
    ):
        calls["verified_weights_sha256"] = verified_weights_sha256
        return profile

    monkeypatch.setattr(
        siglip2_native, "_validate_authentic_open_profile",
        _return_validated_profile,
    )
    monkeypatch.setattr(siglip2_native, "_validate_authentic_local_assets", lambda *_: None)
    monkeypatch.setitem(
        sys.modules,
        "transformers",
        SimpleNamespace(AutoProcessor=_Loader, AutoModel=_ModelLoader),
    )

    with pytest.raises(ValueError, match="SIGLIP2_COMPUTE_DTYPE_UNSUPPORTED"):
        open_authentic_siglip2_session(profile=profile, model_root=tmp_path, device="cpu")
    model_kwargs = calls["model_root"][1]
    assert {key: value for key, value in model_kwargs.items() if key != "dtype"} == {
        "local_files_only": True,
        "trust_remote_code": False,
        "use_safetensors": True,
    }
    assert str(model_kwargs["dtype"]) == "torch.float32"
    assert calls[tmp_path.name] == {"local_files_only": True, "trust_remote_code": False}
    assert calls["verified_weights_sha256"] is None


def test_open_authentic_session_rejects_unapplied_fp16_precision_policy(tmp_path: Path):
    profile = _siglip2_profile(device_backend="pytorch-cpu")
    with pytest.raises(ValueError, match="SIGLIP2_PRECISION_POLICY_UNSUPPORTED"):
        open_authentic_siglip2_session(profile=profile, model_root=tmp_path, device="cpu")


def test_authentic_profile_defaults_to_implemented_fp32_policy(monkeypatch, tmp_path: Path):
    from persistent_local_index import model_space
    from persistent_local_index.siglip2_native import (
        PINNED_SIGLIP2_BASE_WEIGHTS_SHA256,
        build_authentic_siglip2_base_profile,
    )

    (tmp_path / "model.safetensors").write_bytes(b"fixture weights")
    for name in model_space.SIGLIP2_BASE_PROCESSOR_ASSETS:
        (tmp_path / name).write_bytes(b"fixture processor asset")
    monkeypatch.setattr(
        model_space, "digest_file",
        lambda path: PINNED_SIGLIP2_BASE_WEIGHTS_SHA256
        if Path(path).name == "model.safetensors" else "a" * 64,
    )

    profile = build_authentic_siglip2_base_profile(tmp_path)

    assert profile.precision_policy_id == "siglip2-fp32-compute-fp32-output"


def test_open_authentic_session_rejects_tampered_weights(tmp_path: Path):
    model_dir = tmp_path / "tampered_model"
    model_dir.mkdir()
    (model_dir / "model.safetensors").write_bytes(b"tampered weights content")
    # Synthetic processor assets keep this failure path independent of a local checkpoint.
    for name in ("config.json", "preprocessor_config.json", "special_tokens_map.json", "tokenizer.json", "tokenizer.model", "tokenizer_config.json"):
        (model_dir / name).write_bytes(b"dummy")

    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        open_authentic_siglip2_session(model_root=model_dir, device="cpu")


def test_caller_constructed_authentic_session_has_no_loader_capability(tmp_path: Path):
    session = AuthenticSiglip2Session(
        profile=_siglip2_profile(), runtime_identity="test", model=None,
        processor=None, device="cpu", model_root=tmp_path,
    )
    assert session.authentic is True
    assert session.is_loader_issued is False


def _authentic_siglip2_profile(*, device_backend: str = "pytorch-cpu") -> ModelProfile:
    from persistent_local_index.model_space import SIGLIP2_BASE_PROCESSOR_ASSETS

    assets = tuple((name, "d" * 64) for name in sorted(SIGLIP2_BASE_PROCESSOR_ASSETS))
    processor_payload = json.dumps(
        {
            "identity_mapping": "vip-processor-assets-v1",
            "assets": [{"name": name, "sha256": digest} for name, digest in assets],
        },
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    return ModelProfile(
        profile_id="vip-v2-siglip2-base-224",
        model_id="google/siglip2-base-patch16-224",
        family="siglip2",
        frozen_revision="1" * 40,
        weights_sha256="c" * 64,
        processor_asset_digests=assets,
        processor_digest=hashlib.sha256(processor_payload.encode("utf-8")).hexdigest(),
        image_preprocessing_digest="b" * 64,
        text_preprocessing_contract="siglip2-base-224:text-authentic:v1",
        image_size=224,
        patch_size=16,
        embedding_dim=768,
        output_dtype="float32",
        normalization="l2",
        loader_kind="siglip2-auto",
        device_backend=device_backend,
        precision_policy_id="siglip2-fp32-compute-fp32-output",
        precision_policy_version=1,
    )


def test_authentic_session_matches_profile_semantic_space_and_rejects_raw_or_cross_device(
    tmp_path: Path,
):
    from dataclasses import replace

    from persistent_local_index.model_profile import (
        _effective_image_preprocessing_digest,
        profile_semantic_space,
    )
    from persistent_local_index.model_space import build_generation_spec, semantic_space_id
    from persistent_local_index.siglip2_native import (
        _AUTHENTIC_SESSION_CAPABILITY,
        authentic_session_matches_space,
    )

    cpu_profile = _authentic_siglip2_profile(device_backend="pytorch-cpu")
    mps_profile = _authentic_siglip2_profile(device_backend="pytorch-mps")

    cpu_space = profile_semantic_space(cpu_profile)
    mps_space = profile_semantic_space(mps_profile)
    assert semantic_space_id(cpu_space) != semantic_space_id(mps_space)
    assert build_generation_spec(cpu_space, schema_version=2, provenance_contract_version=1).generation_id != (
        build_generation_spec(mps_space, schema_version=2, provenance_contract_version=1).generation_id
    )

    cpu_session = AuthenticSiglip2Session(
        profile=cpu_profile,
        runtime_identity="siglip2-base-native-authentic:test:cpu",
        model=None,
        processor=None,
        device="cpu",
        model_root=tmp_path,
        _loader_capability=_AUTHENTIC_SESSION_CAPABILITY,
    )
    mps_session = AuthenticSiglip2Session(
        profile=mps_profile,
        runtime_identity="siglip2-base-native-authentic:test:mps",
        model=None,
        processor=None,
        device="mps",
        model_root=tmp_path,
        _loader_capability=_AUTHENTIC_SESSION_CAPABILITY,
    )

    assert cpu_space.image_preprocessing_digest == _effective_image_preprocessing_digest(cpu_profile)
    assert authentic_session_matches_space(cpu_session, cpu_space) is True
    assert authentic_session_matches_space(mps_session, mps_space) is True

    # Cross-device space must be rejected.
    assert authentic_session_matches_space(cpu_session, mps_space) is False
    assert authentic_session_matches_space(mps_session, cpu_space) is False

    # Legacy raw preprocessor_config.json digest must be rejected.
    raw_space = replace(cpu_space, image_preprocessing_digest=cpu_profile.image_preprocessing_digest)
    assert authentic_session_matches_space(cpu_session, raw_space) is False


def test_profile_semantic_space_index_inputs_receipt_and_device_verification(
    monkeypatch, tmp_path: Path
):
    from dataclasses import asdict
    from types import SimpleNamespace

    from persistent_local_index import generation_provenance as prov
    from persistent_local_index import indexer as indexer_module
    from persistent_local_index.model_profile import profile_semantic_space
    from persistent_local_index.model_space import build_generation_spec
    from persistent_local_index.siglip2_native import _AUTHENTIC_SESSION_CAPABILITY
    from persistent_local_index.storage import generation_paths

    cpu_profile = _authentic_siglip2_profile(device_backend="pytorch-cpu")
    space = profile_semantic_space(cpu_profile)
    spec = build_generation_spec(space, schema_version=2, provenance_contract_version=1)

    source_video = tmp_path / "media" / "clip.mp4"
    source_video.parent.mkdir(parents=True, exist_ok=True)
    source_video.write_bytes(b"synthetic-video-payload")

    def fake_probe_stream(_path: Path):
        return SimpleNamespace(
            stream_index=0,
            codec="h264",
            width=32,
            height=32,
            timebase_num=1,
            timebase_den=1000,
            duration_seconds=5.0,
        )

    def fake_sample_one_pass(_snapshot: Path, _interval: float, out_dir: Path):
        out_dir.mkdir(parents=True, exist_ok=True)
        frame_path = out_dir / "frame_000000.jpg"
        frame_path.write_bytes(b"synthetic-frame")
        return [
            SimpleNamespace(
                image_path=frame_path,
                pts=0,
                timebase_num=1,
                timebase_den=1000,
                pts_time=0.0,
                timestamp_human="00:00:00.000",
            )
        ]

    def fake_make_thumbnail(_frame_path: Path, thumb_path: Path):
        thumb_path.parent.mkdir(parents=True, exist_ok=True)
        thumb_path.write_bytes(b"synthetic-thumb")

    monkeypatch.setattr(indexer_module, "probe_stream", fake_probe_stream)
    monkeypatch.setattr(indexer_module, "sample_one_pass", fake_sample_one_pass)
    monkeypatch.setattr(indexer_module, "make_thumbnail", fake_make_thumbnail)

    unit_row = np.zeros((1, 768), dtype=np.float32)
    unit_row[0, 0] = 1.0
    monkeypatch.setattr(
        AuthenticSiglip2Session,
        "encode_image_paths",
        lambda self, paths, *, batch_size=8: np.repeat(unit_row, len(list(paths)), axis=0),
    )

    session = AuthenticSiglip2Session(
        profile=cpu_profile,
        runtime_identity="siglip2-base-native-authentic:test:cpu",
        model=None,
        processor=None,
        device="cpu",
        model_root=tmp_path,
        _loader_capability=_AUTHENTIC_SESSION_CAPABILITY,
    )

    index_root = tmp_path / "index"
    summary = indexer_module.index_inputs(
        source_video,
        index_root,
        spec,
        session,
        execution_authorization_ref="test-auth-ref",
    )
    assert summary.failed == 0
    assert summary.indexed == 1

    paths = generation_paths(index_root / "generations" / spec.generation_id)
    receipt_files = list((paths.root / "provenance" / "receipts").glob("*.json"))
    assert len(receipt_files) == 1
    receipt_sha256 = receipt_files[0].stem

    # Verify receipt records the effective preprocessing digest and includes model_profile.py in source tree hash.
    verified_cpu = prov._verify_generation_receipt(paths, receipt_sha256, expected_device="cpu")
    assert verified_cpu.receipt["image_preprocessing_digest"] == space.image_preprocessing_digest
    assert verified_cpu.receipt["device"] == "cpu"

    expected_tree_hasher = hashlib.sha256()
    for name in (
        "cli.py",
        "generation_provenance.py",
        "indexer.py",
        "model_profile.py",
        "model_space.py",
        "search.py",
        "siglip2_native.py",
        "storage.py",
    ):
        expected_tree_hasher.update(name.encode("utf-8") + b"\0")
        expected_tree_hasher.update((Path(prov.__file__).parent / name).read_bytes())
    assert verified_cpu.receipt["producer_source_tree_sha256"] == expected_tree_hasher.hexdigest()

    # Cross-device receipt verification must fail closed.
    with pytest.raises(ValueError, match="PROVENANCE_DEVICE_MISMATCH"):
        prov._verify_generation_receipt(paths, receipt_sha256, expected_device="mps")

    # Attestation verification must also enforce expected_device.
    att_sha = prov.write_generation_review_attestation(
        paths,
        receipt_sha256,
        reviewer_identity="test-reviewer",
        finding="verified synthetic cpu generation",
    )
    verified_att = prov.verify_generation_attestation(paths, att_sha, expected_device="cpu")
    assert verified_att.receipt_sha256 == receipt_sha256
    with pytest.raises(ValueError, match="PROVENANCE_DEVICE_MISMATCH"):
        prov.verify_generation_attestation(paths, att_sha, expected_device="mps")
    assert asdict(spec.space)["image_preprocessing_digest"] == space.image_preprocessing_digest


def test_cli_build_space_siglip2_cpu_vs_mps_and_v1_invariance(tmp_path: Path):
    from argparse import Namespace

    from persistent_local_index import cli as cli_module
    from persistent_local_index.model_profile import profile_semantic_space
    from persistent_local_index.model_space import (
        SIGLIP2_BASE_PROCESSOR_ASSETS,
        TEXT_PREPROCESSING_CONTRACT,
        V1_PROCESSOR_ASSETS,
        SemanticSpace,
        build_generation_spec,
        digest_image_preprocessing_assets,
        digest_processor_assets,
        semantic_space_id,
    )
    from persistent_local_index.siglip2_native import build_authentic_siglip2_base_profile

    # SigLIP2: CPU and MPS must derive distinct space_id and generation_id via profile_semantic_space.
    v2_root = tmp_path / "siglip2_model"
    v2_root.mkdir()
    v2_weights = b"fake-siglip2-base-weights-content"
    (v2_root / "model.safetensors").write_bytes(v2_weights)
    v2_weights_sha256 = hashlib.sha256(v2_weights).hexdigest()
    revision = "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2"
    for name in SIGLIP2_BASE_PROCESSOR_ASSETS:
        (v2_root / name).write_text(f'{{"asset": "{name}"}}\n', encoding="utf-8")

    cpu_space = cli_module._build_space(
        Namespace(
            model_root=str(v2_root),
            weights_sha256=v2_weights_sha256,
            model_identity="google/siglip2-base-patch16-224",
            model_revision=revision,
            device="cpu",
            fake_embedder=False,
        )
    )
    mps_space = cli_module._build_space(
        Namespace(
            model_root=str(v2_root),
            weights_sha256=v2_weights_sha256,
            model_identity="google/siglip2-base-patch16-224",
            model_revision=revision,
            device="mps",
            fake_embedder=False,
        )
    )
    assert cpu_space == profile_semantic_space(
        build_authentic_siglip2_base_profile(
            v2_root,
            device_backend="pytorch-cpu",
            expected_weights_sha256=v2_weights_sha256,
            frozen_revision=revision,
        )
    )
    assert mps_space == profile_semantic_space(
        build_authentic_siglip2_base_profile(
            v2_root,
            device_backend="pytorch-mps",
            expected_weights_sha256=v2_weights_sha256,
            frozen_revision=revision,
        )
    )
    assert semantic_space_id(cpu_space) != semantic_space_id(mps_space)
    assert build_generation_spec(cpu_space, schema_version=2, provenance_contract_version=1).generation_id != (
        build_generation_spec(mps_space, schema_version=2, provenance_contract_version=1).generation_id
    )

    # V1 (vip-v1-siglip-base-224): raw preprocessor_config.json digest, space_id, and generation_id unchanged.
    v1_root = tmp_path / "siglip1_model"
    v1_root.mkdir()
    v1_weights = b"fake-siglip1-base-weights-content"
    (v1_root / "model.safetensors").write_bytes(v1_weights)
    v1_weights_sha256 = hashlib.sha256(v1_weights).hexdigest()
    for name in V1_PROCESSOR_ASSETS:
        (v1_root / name).write_text(f'{{"asset": "{name}"}}\n', encoding="utf-8")

    v1_space = cli_module._build_space(
        Namespace(
            model_root=str(v1_root),
            weights_sha256=v1_weights_sha256,
            model_identity="google/siglip-base-patch16-224",
            model_revision="2" * 40,
            device="cpu",
            fake_embedder=False,
        )
    )
    expected_v1 = SemanticSpace(
        model_identity="google/siglip-base-patch16-224",
        frozen_revision="2" * 40,
        weights_sha256=v1_weights_sha256,
        processor_digest=digest_processor_assets(v1_root),
        image_preprocessing_digest=digest_image_preprocessing_assets(v1_root),
        text_preprocessing_contract=TEXT_PREPROCESSING_CONTRACT,
        embedding_dim=768,
        dtype="float32",
        normalization="l2",
    )
    assert v1_space == expected_v1
    assert semantic_space_id(v1_space) == semantic_space_id(expected_v1)
    assert build_generation_spec(v1_space).generation_id == build_generation_spec(expected_v1).generation_id



"""RED-first contract tests for the frozen, local-only model bundle.

These tests intentionally define the seam for the local semantic-model loader;
they do not download weights, instantiate a real transformer, or touch media.
The loader must validate identity and all required assets before delegating to
the model runtime.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from persistent_local_index import local_model


def _bundle(root: Path, *, revision: str = "rev-local-1", weights: bytes = b"weights") -> tuple[Path, str]:
    root.mkdir(parents=True)
    for name in (
        "config.json",
        "preprocessor_config.json",
        "tokenizer.json",
        "tokenizer_config.json",
        "special_tokens_map.json",
        "spiece.model",
    ):
        (root / name).write_bytes(("asset:" + name).encode())
    (root / "revision.txt").write_text(revision, encoding="utf-8")
    (root / "model.safetensors").write_bytes(weights)
    return root, hashlib.sha256(weights).hexdigest()


def _stub_runtime(monkeypatch):
    """Keep contract tests offline while exposing the loader boundary."""
    calls = []

    def load(*args, **kwargs):
        calls.append((args, kwargs))
        return object()

    monkeypatch.setattr(local_model, "_load_runtime", load)
    return calls


def test_loader_requires_absolute_model_root(tmp_path: Path):
    with pytest.raises(ValueError, match="MODEL_ROOT_MUST_BE_ABSOLUTE"):
        local_model.load_local_model(
            Path("relative/model"), expected_weights_sha256="0" * 64,
            expected_revision="rev-local-1", device="cpu", offline=True,
        )


def test_loader_validates_digest_and_revision_before_runtime(monkeypatch, tmp_path: Path):
    root, digest = _bundle(tmp_path / "model")
    calls = _stub_runtime(monkeypatch)

    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        local_model.load_local_model(
            root, expected_weights_sha256="0" * 64,
            expected_revision="rev-local-1", device="cpu", offline=True,
        )
    assert calls == []

    with pytest.raises(ValueError, match="MODEL_REVISION_MISMATCH"):
        local_model.load_local_model(
            root, expected_weights_sha256=digest,
            expected_revision="different-revision", device="cpu", offline=True,
        )
    assert calls == []


def test_loader_requires_complete_processor_assets(monkeypatch, tmp_path: Path):
    root, digest = _bundle(tmp_path / "model")
    (root / "tokenizer.json").unlink()
    calls = _stub_runtime(monkeypatch)

    with pytest.raises(ValueError, match="PROCESSOR_ASSET_MISSING:tokenizer.json"):
        local_model.load_local_model(
            root, expected_weights_sha256=digest,
            expected_revision="rev-local-1", device="cpu", offline=True,
        )
    assert calls == []


def test_loader_exposes_processor_asset_digest_and_identity(monkeypatch, tmp_path: Path):
    root, digest = _bundle(tmp_path / "model")
    calls = _stub_runtime(monkeypatch)
    loaded = local_model.load_local_model(
        root, expected_weights_sha256=digest,
        expected_revision="rev-local-1", device="cpu", offline=True,
    )
    assert loaded.model_root == root.resolve()
    assert loaded.frozen_revision == "rev-local-1"
    assert loaded.weights_sha256 == digest
    assert len(loaded.processor_digest) == 64
    assert calls and calls[0][1].get("local_files_only") is True


def test_revalidate_rejects_mutated_weights_or_processor_assets(monkeypatch, tmp_path: Path):
    root, digest = _bundle(tmp_path / "model")
    _stub_runtime(monkeypatch)
    loaded = local_model.load_local_model(
        root, expected_weights_sha256=digest,
        expected_revision="rev-local-1", device="cpu", offline=True,
    )

    (root / "model.safetensors").write_bytes(b"changed")
    with pytest.raises(ValueError, match="MODEL_REVALIDATION_FAILED"):
        local_model.revalidate_local_model(loaded)


def test_requested_mps_never_falls_back_to_cpu(monkeypatch, tmp_path: Path):
    root, digest = _bundle(tmp_path / "model")
    calls = _stub_runtime(monkeypatch)
    monkeypatch.setattr(local_model, "_mps_available", lambda: False)

    with pytest.raises(RuntimeError, match="MPS_REQUESTED_BUT_UNAVAILABLE"):
        local_model.load_local_model(
            root, expected_weights_sha256=digest,
            expected_revision="rev-local-1", device="mps", offline=True,
        )
    assert calls == []


def test_offline_mode_is_explicit_and_forbids_network_fallback(monkeypatch, tmp_path: Path):
    root, digest = _bundle(tmp_path / "model")
    calls = _stub_runtime(monkeypatch)
    with pytest.raises(ValueError, match="OFFLINE_REQUIRED"):
        local_model.load_local_model(
            root, expected_weights_sha256=digest,
            expected_revision="rev-local-1", device="cpu", offline=False,
        )
    assert calls == []


def test_missing_weights_fails_closed_before_runtime(monkeypatch, tmp_path: Path):
    root, _ = _bundle(tmp_path / "model")
    (root / "model.safetensors").unlink()
    calls = _stub_runtime(monkeypatch)
    with pytest.raises(ValueError, match="MODEL_WEIGHTS_NOT_FOUND"):
        local_model.load_local_model(
            root, expected_weights_sha256="0" * 64,
            expected_revision="rev-local-1", device="cpu", offline=True,
        )
    assert calls == []


def _siglip2_base_bundle(
    root: Path,
    *,
    revision: str = "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
    weights: bytes = b"weights-siglip2-base",
) -> tuple[Path, str, str]:
    root.mkdir(parents=True)
    for name in local_model.SIGLIP2_BASE_PROCESSOR_ASSETS:
        (root / name).write_bytes(("asset:" + name).encode())
    (root / "revision.txt").write_text(revision, encoding="utf-8")
    (root / "model.safetensors").write_bytes(weights)
    weights_digest = hashlib.sha256(weights).hexdigest()
    proc_digest = local_model.digest_processor_assets(
        root, asset_names=local_model.SIGLIP2_BASE_PROCESSOR_ASSETS
    )
    return root, weights_digest, proc_digest


def test_validate_local_model_siglip2_base_assets(tmp_path: Path):
    root, weights_digest, proc_digest = _siglip2_base_bundle(tmp_path / "model")
    spec = local_model.LocalModelSpec(
        model_root=root.resolve(),
        weights_sha256=weights_digest,
        processor_digest=proc_digest,
        frozen_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        processor_assets=local_model.SIGLIP2_BASE_PROCESSOR_ASSETS,
    )
    observed = local_model.validate_local_model(spec)
    assert observed == (weights_digest, proc_digest, "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2")


def test_validate_local_model_missing_tokenizer_model_fails_closed(tmp_path: Path):
    root, weights_digest, proc_digest = _siglip2_base_bundle(tmp_path / "model")
    (root / "tokenizer.model").unlink()
    spec = local_model.LocalModelSpec(
        model_root=root.resolve(),
        weights_sha256=weights_digest,
        processor_digest=proc_digest,
        frozen_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        processor_assets=local_model.SIGLIP2_BASE_PROCESSOR_ASSETS,
    )
    with pytest.raises(ValueError, match="MODEL_PROCESSOR_ASSET_MISSING:tokenizer.model"):
        local_model.validate_local_model(spec)


def test_open_local_model_siglip2_base(tmp_path: Path):
    root, weights_digest, proc_digest = _siglip2_base_bundle(tmp_path / "model")
    spec = local_model.LocalModelSpec(
        model_root=root.resolve(),
        weights_sha256=weights_digest,
        processor_digest=proc_digest,
        frozen_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        processor_assets=local_model.SIGLIP2_BASE_PROCESSOR_ASSETS,
    )
    calls = []
    handle = local_model.open_local_model(
        spec,
        loader=lambda path, dev: calls.append((path, dev)) or "runtime-stub",
    )
    assert handle.runtime == "runtime-stub"
    assert handle.spec.processor_assets == local_model.SIGLIP2_BASE_PROCESSOR_ASSETS
    assert len(calls) == 1


def test_revalidate_local_model_siglip2_base_uses_bound_processor_assets(tmp_path: Path):
    root, weights_digest, proc_digest = _siglip2_base_bundle(tmp_path / "model")
    spec = local_model.LocalModelSpec(
        model_root=root.resolve(),
        weights_sha256=weights_digest,
        processor_digest=proc_digest,
        frozen_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        processor_assets=local_model.SIGLIP2_BASE_PROCESSOR_ASSETS,
    )
    handle = local_model.open_local_model(spec, loader=lambda _path, _device: "runtime-stub")

    assert local_model.revalidate_local_model(handle) is handle


def test_open_local_model_with_verified_token_hashes_siglip2_weights_exactly_twice(
    monkeypatch, tmp_path: Path
):
    import sys
    from types import SimpleNamespace

    from persistent_local_index import embedding, model_space, siglip2_native

    root, weights_digest, proc_digest = _siglip2_base_bundle(tmp_path / "siglip2")
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", weights_digest)

    weights_hashes: list[str] = []
    orig_local_sha = local_model._sha256
    orig_embed_digest = embedding._digest_file
    orig_space_digest = model_space.digest_file

    def _track_local_sha(path: Path) -> str:
        if Path(path).name == "model.safetensors":
            weights_hashes.append("local_model")
        return orig_local_sha(path)

    def _track_embed_digest(path: Path) -> str:
        if Path(path).name == "model.safetensors":
            weights_hashes.append("embedding")
        return orig_embed_digest(path)

    def _track_space_digest(path: Path) -> str:
        if Path(path).name == "model.safetensors":
            weights_hashes.append("model_space")
        return orig_space_digest(path)

    monkeypatch.setattr(local_model, "_sha256", _track_local_sha)
    monkeypatch.setattr(embedding, "_digest_file", _track_embed_digest)
    monkeypatch.setattr(model_space, "digest_file", _track_space_digest)

    fake_float32 = object()
    fake_torch = SimpleNamespace(
        float32=fake_float32,
        device=lambda dev: dev,
        backends=SimpleNamespace(
            mps=SimpleNamespace(is_built=lambda: False, is_available=lambda: False)
        ),
    )

    class _FakeModel:
        def to(self, _device):
            return self

        def eval(self):
            return self

        def parameters(self):
            return iter((SimpleNamespace(dtype=fake_float32),))

    fake_transformers = SimpleNamespace(
        AutoProcessor=SimpleNamespace(from_pretrained=lambda *a, **k: object()),
        AutoModel=SimpleNamespace(from_pretrained=lambda *a, **k: _FakeModel()),
    )
    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    monkeypatch.setitem(sys.modules, "transformers", fake_transformers)

    spec = local_model.LocalModelSpec(
        model_root=root.resolve(),
        weights_sha256=weights_digest,
        processor_digest=proc_digest,
        frozen_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        device="cpu",
        processor_assets=local_model.SIGLIP2_BASE_PROCESSOR_ASSETS,
    )
    handle = local_model.open_local_model(
        spec,
        loader=lambda checked_root, checked_device, *, _verified_open=None: embedding.load_session(
            checked_root,
            weights_digest,
            device=checked_device,
            _verified_open=_verified_open,
        ),
    )
    assert handle.runtime.authentic is True
    assert handle.runtime.is_loader_issued is True
    assert weights_hashes == ["local_model", "local_model"]


def test_open_local_model_toctou_fails_closed_on_mid_open_weight_or_processor_mutation(
    tmp_path: Path,
):
    root, weights_digest, proc_digest = _siglip2_base_bundle(tmp_path / "toctou-weights")
    spec = local_model.LocalModelSpec(
        model_root=root.resolve(),
        weights_sha256=weights_digest,
        processor_digest=proc_digest,
        frozen_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        processor_assets=local_model.SIGLIP2_BASE_PROCESSOR_ASSETS,
    )

    def _mutate_weights(checked_root: Path, _device: str, *, _verified_open=None):
        assert _verified_open is not None
        (checked_root / "model.safetensors").write_bytes(b"mutated-mid-open")
        return "leaked-runtime"

    with pytest.raises(ValueError, match="MODEL_IDENTITY_CHANGED_DURING_OPEN"):
        local_model.open_local_model(spec, loader=_mutate_weights)

    root2, weights_digest2, proc_digest2 = _siglip2_base_bundle(tmp_path / "toctou-proc")
    spec2 = local_model.LocalModelSpec(
        model_root=root2.resolve(),
        weights_sha256=weights_digest2,
        processor_digest=proc_digest2,
        frozen_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        processor_assets=local_model.SIGLIP2_BASE_PROCESSOR_ASSETS,
    )

    def _mutate_processor(checked_root: Path, _device: str, *, _verified_open=None):
        assert _verified_open is not None
        (checked_root / "config.json").write_bytes(b"mutated-config")
        return "leaked-runtime"

    with pytest.raises(ValueError, match="MODEL_IDENTITY_CHANGED_DURING_OPEN"):
        local_model.open_local_model(spec2, loader=_mutate_processor)


def test_forged_verified_open_context_is_rejected_by_load_session(tmp_path: Path):
    from persistent_local_index import embedding

    root, weights_digest, proc_digest = _siglip2_base_bundle(tmp_path / "forged")
    forged = local_model._VerifiedOpenContext(
        model_root=root.resolve(),
        weights_sha256=weights_digest,
        processor_digest=proc_digest,
        frozen_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        device="cpu",
        weights_name="model.safetensors",
        processor_assets=local_model.SIGLIP2_BASE_PROCESSOR_ASSETS,
        _capability=object(),
    )
    with pytest.raises(ValueError, match="INVALID_VERIFIED_OPEN_CONTEXT"):
        embedding.load_session(root.resolve(), weights_digest, device="cpu", _verified_open=forged)


def test_v1_siglip_local_streams_weights_in_chunks_without_read_bytes(monkeypatch, tmp_path: Path):
    import sys
    from types import SimpleNamespace

    from gate0.adapters import siglip_local

    root = tmp_path / "v1-model"
    root.mkdir()
    # Missing weights still fails with exact error.
    with pytest.raises(ValueError, match="MODEL_WEIGHTS_NOT_FOUND"):
        siglip_local.LocalSiglipEmbeddingAdapter.load_cpu(root, expected_weights_sha256="0" * 64)

    payload = b"a" * (siglip_local._SHA256_CHUNK_SIZE + 123)
    weights_path = root / "model.safetensors"
    weights_path.write_bytes(payload)
    expected = hashlib.sha256(payload).hexdigest()

    def _forbid_read_bytes(self):
        raise AssertionError("weights.read_bytes() must not be called")

    monkeypatch.setattr(Path, "read_bytes", _forbid_read_bytes)

    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        siglip_local.LocalSiglipEmbeddingAdapter.load_cpu(root, expected_weights_sha256="0" * 64)

    class _FakeSiglipModel:
        def to(self, device):
            assert device == "cpu"
            return self

        def eval(self):
            return self

    monkeypatch.setitem(
        sys.modules,
        "transformers",
        SimpleNamespace(
            SiglipModel=SimpleNamespace(from_pretrained=lambda *a, **k: _FakeSiglipModel()),
            SiglipProcessor=SimpleNamespace(from_pretrained=lambda *a, **k: object()),
        ),
    )
    adapter = siglip_local.LocalSiglipEmbeddingAdapter.load_cpu(
        root, expected_weights_sha256=expected, revision="rev-v1"
    )
    assert adapter.device == "cpu"
    assert adapter.asset_identity is not None
    assert adapter.asset_identity.weights_sha256 == expected

    with pytest.raises(ValueError, match="CPU_ONLY"):
        siglip_local.LocalSiglipEmbeddingAdapter(object(), object(), device="mps")


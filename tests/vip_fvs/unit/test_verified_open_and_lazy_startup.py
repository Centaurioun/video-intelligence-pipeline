"""Cohesive unit tests for verified-open token enforcement and lazy query startup."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from persistent_local_index import (
    generation_provenance,
    local_model,
    model_space,
    siglip2_native,
)
from persistent_local_index.embedding import DeferredEncoder
from persistent_local_index.model_space import (
    EMBEDDING_DIM,
    EMBEDDING_DTYPE,
    TEXT_PREPROCESSING_CONTRACT,
    SemanticSpace,
    build_generation_spec,
)
from persistent_local_index.search import query_generation_with_locations
from persistent_local_index.siglip2_native import open_authentic_siglip2_session
from persistent_local_index.storage import _V2_WRITE_PERMIT, open_or_create_generation


def _make_generation_spec() -> model_space.GenerationSpec:
    space = SemanticSpace(
        model_identity="google/siglip-base-patch16-384",
        frozen_revision="0" * 40,
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        image_preprocessing_digest="3" * 64,
        text_preprocessing_contract=TEXT_PREPROCESSING_CONTRACT,
        embedding_dim=EMBEDDING_DIM,
        dtype=EMBEDDING_DTYPE,
        normalization="l2",
    )
    return build_generation_spec(space, schema_version=2, provenance_contract_version=1)


def _make_siglip2_bundle(model_dir: Path, weights: bytes) -> tuple[str, str]:
    model_dir.mkdir(parents=True, exist_ok=True)
    (model_dir / "model.safetensors").write_bytes(weights)
    for name in model_space.SIGLIP2_BASE_PROCESSOR_ASSETS:
        (model_dir / name).write_bytes(f"asset:{name}".encode("utf-8"))
    weights_digest = hashlib.sha256(weights).hexdigest()
    proc_digest = model_space.digest_processor_assets(
        model_dir, asset_names=model_space.SIGLIP2_BASE_PROCESSOR_ASSETS
    )
    return weights_digest, proc_digest


def _install_fake_torch_and_transformers(monkeypatch: pytest.MonkeyPatch) -> None:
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

    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    monkeypatch.setitem(
        sys.modules,
        "transformers",
        SimpleNamespace(
            AutoProcessor=SimpleNamespace(from_pretrained=lambda *a, **k: object()),
            AutoModel=SimpleNamespace(from_pretrained=lambda *a, **k: _FakeModel()),
        ),
    )


def test_open_authentic_session_direct_call_hashes_weights_once_and_fails_closed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    model_dir = tmp_path / "direct_model"
    weights_digest, _ = _make_siglip2_bundle(model_dir, b"authentic-direct-weights")
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", weights_digest)

    weight_hash_calls: list[str] = []
    orig_digest_file = model_space.digest_file

    def _counting_digest(path: Path) -> str:
        if Path(path).name == "model.safetensors":
            weight_hash_calls.append(Path(path).name)
        return orig_digest_file(path)

    monkeypatch.setattr(model_space, "digest_file", _counting_digest)
    _install_fake_torch_and_transformers(monkeypatch)

    session = open_authentic_siglip2_session(model_root=model_dir.resolve(), device="cpu")
    assert session.authentic is True
    assert session.is_loader_issued is True
    assert weight_hash_calls == ["model.safetensors"]


def test_open_authentic_session_rejects_forged_verified_open_token(tmp_path: Path) -> None:
    model_dir = tmp_path / "forged_token_model"
    weights_digest, proc_digest = _make_siglip2_bundle(model_dir, b"weights")
    forged = local_model._VerifiedOpenContext(
        model_root=model_dir.resolve(),
        weights_sha256=weights_digest,
        processor_digest=proc_digest,
        frozen_revision="1" * 40,
        device="cpu",
        weights_name="model.safetensors",
        processor_assets=model_space.SIGLIP2_BASE_PROCESSOR_ASSETS,
        _capability=object(),
    )
    with pytest.raises(ValueError, match="INVALID_VERIFIED_OPEN_CONTEXT"):
        open_authentic_siglip2_session(
            model_root=model_dir.resolve(), device="cpu", _verified_open=forged
        )


def test_query_generation_with_locations_defers_embedder_on_empty_queries_and_empty_generation(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    spec = _make_generation_spec()
    index_root = tmp_path / "index"
    open_or_create_generation(index_root, spec, _v2_write_permit=_V2_WRITE_PERMIT)
    (index_root / "generations" / ".creation.lock").touch()
    monkeypatch.setattr(
        generation_provenance, "verify_generation_attestation", lambda _paths, _digest: object()
    )

    factory_calls: list[bool] = []
    deferred = DeferredEncoder(
        lambda: factory_calls.append(True)
        or (lambda texts: np.ones((len(texts), EMBEDDING_DIM), dtype=np.float32))
    )

    with pytest.raises(ValueError, match="NO_QUERIES"):
        query_generation_with_locations(
            index_root, spec, [], deferred, top_k=1, expected_attestation_sha256="a" * 64
        )
    assert factory_calls == []

    empty_hits = query_generation_with_locations(
        index_root, spec, ["hello"], deferred, top_k=1, expected_attestation_sha256="a" * 64
    )
    assert empty_hits == {"hello": ()}
    assert factory_calls == []


def _install_recording_transformers(
    monkeypatch: pytest.MonkeyPatch, consumed_weights: list[bytes]
) -> None:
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

    def _from_pretrained(root, **_kwargs):
        consumed_weights.append((Path(root) / "model.safetensors").read_bytes())
        return _FakeModel()

    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    monkeypatch.setitem(
        sys.modules,
        "transformers",
        SimpleNamespace(
            AutoProcessor=SimpleNamespace(from_pretrained=lambda *a, **k: object()),
            AutoModel=SimpleNamespace(from_pretrained=_from_pretrained),
        ),
    )


def test_open_local_model_refuses_swap_and_restore_consumed_artifact_mismatch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Regression 1: injected loader swaps A->B before load_session then restores A."""
    from persistent_local_index import embedding

    weights_a = b"A" * 4096
    weights_b = b"B" * 4096
    model_dir = tmp_path / "swap_and_restore"
    digest_a, proc_digest = _make_siglip2_bundle(model_dir, weights_a)
    (model_dir / "revision.txt").write_text("75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2", encoding="utf-8")
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", digest_a)

    consumed: list[bytes] = []
    _install_recording_transformers(monkeypatch, consumed)

    spec = local_model.LocalModelSpec(
        model_root=model_dir.resolve(),
        weights_sha256=digest_a,
        processor_digest=proc_digest,
        frozen_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        device="cpu",
        processor_assets=model_space.SIGLIP2_BASE_PROCESSOR_ASSETS,
    )

    def _swap_and_restore_loader(checked_root: Path, checked_device: str):
        weights_path = checked_root / "model.safetensors"
        weights_path.write_bytes(weights_b)
        try:
            return embedding.load_session(checked_root, digest_a, device=checked_device)
        finally:
            weights_path.write_bytes(weights_a)

    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        local_model.open_local_model(spec, loader=_swap_and_restore_loader)
    assert consumed == []


def test_stale_verified_open_token_cannot_authorize_replaced_or_repeated_open(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Regression 2: retained verified-open token cannot be reused after scope exit or swap."""
    from persistent_local_index import embedding

    weights_a = b"valid-artifact-A" * 64
    weights_b = b"swapped-artifact" * 64
    model_dir = tmp_path / "stale_token"
    digest_a, proc_digest = _make_siglip2_bundle(model_dir, weights_a)
    (model_dir / "revision.txt").write_text("75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2", encoding="utf-8")
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", digest_a)

    consumed: list[bytes] = []
    _install_recording_transformers(monkeypatch, consumed)

    captured_tokens: list[object] = []
    orig_open_authentic = siglip2_native.open_authentic_siglip2_session

    def _capturing_open_authentic(*args, **kwargs):
        token = kwargs.get("_verified_open")
        if token is not None:
            captured_tokens.append(token)
        return orig_open_authentic(*args, **kwargs)

    monkeypatch.setattr(siglip2_native, "open_authentic_siglip2_session", _capturing_open_authentic)

    spec = local_model.LocalModelSpec(
        model_root=model_dir.resolve(),
        weights_sha256=digest_a,
        processor_digest=proc_digest,
        frozen_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        device="cpu",
        processor_assets=model_space.SIGLIP2_BASE_PROCESSOR_ASSETS,
    )
    handle = local_model.open_local_model(
        spec,
        loader=lambda checked_root, checked_device: embedding.load_session(
            checked_root, digest_a, device=checked_device
        ),
    )
    assert handle.runtime.authentic is True
    assert consumed == [weights_a]
    assert len(captured_tokens) == 1
    retained_token = captured_tokens[0]

    # Reuse on unchanged artifact A must fail (revoked & single-use).
    with pytest.raises(ValueError, match="INVALID_VERIFIED_OPEN_CONTEXT"):
        orig_open_authentic(
            model_root=model_dir.resolve(), device="cpu", _verified_open=retained_token
        )

    # Replace artifact A with B and attempt reuse via direct kwarg AND via ambient binding.
    (model_dir / "model.safetensors").write_bytes(weights_b)
    with pytest.raises(ValueError, match="INVALID_VERIFIED_OPEN_CONTEXT"):
        orig_open_authentic(
            model_root=model_dir.resolve(), device="cpu", _verified_open=retained_token
        )
    with (
        local_model._bind_verified_open_context(retained_token),
        pytest.raises(ValueError, match="INVALID_VERIFIED_OPEN_CONTEXT"),
    ):
        embedding.load_session(model_dir.resolve(), digest_a, device="cpu")
    assert consumed == [weights_a]


def test_retained_profile_refuses_replaced_weights_and_retry_succeeds_after_restore(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Retained ModelProfile fails closed on replaced weights; valid restore retries cleanly."""
    from persistent_local_index import embedding

    weights_a = b"authentic-A" * 64
    weights_b = b"tampered--B" * 64
    model_dir = tmp_path / "profile_and_retry"
    digest_a, proc_digest = _make_siglip2_bundle(model_dir, weights_a)
    (model_dir / "revision.txt").write_text("75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2", encoding="utf-8")
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", digest_a)

    consumed: list[bytes] = []
    _install_recording_transformers(monkeypatch, consumed)

    profile = siglip2_native.build_authentic_siglip2_base_profile(model_dir.resolve())
    (model_dir / "model.safetensors").write_bytes(weights_b)

    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        open_authentic_siglip2_session(profile=profile, model_root=model_dir.resolve(), device="cpu")
    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        embedding.load_session(model_dir.resolve(), digest_a, device="cpu", profile=profile)
    assert consumed == []

    # Restore valid artifact A and retry: must succeed with no leaked failure state.
    (model_dir / "model.safetensors").write_bytes(weights_a)
    spec = local_model.LocalModelSpec(
        model_root=model_dir.resolve(),
        weights_sha256=digest_a,
        processor_digest=proc_digest,
        frozen_revision="75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2",
        device="cpu",
        processor_assets=model_space.SIGLIP2_BASE_PROCESSOR_ASSETS,
    )
    handle = local_model.open_local_model(
        spec,
        loader=lambda checked_root, checked_device: embedding.load_session(
            checked_root, digest_a, device=checked_device, profile=profile
        ),
    )
    assert handle.runtime.authentic is True
    assert handle.runtime.is_loader_issued is True
    assert consumed == [weights_a]


def test_live_verified_open_lease_rejects_mismatched_target_operation_and_double_consume(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A live lease cannot authorize a different path, device, operation, changed file, or 2nd open."""
    weights_a = b"live-lease-A" * 64
    weights_b = b"live-lease-B" * 65
    root_a = tmp_path / "root_a"
    root_b = tmp_path / "root_b"
    digest_a, _ = _make_siglip2_bundle(root_a, weights_a)
    _make_siglip2_bundle(root_b, weights_a)
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", digest_a)

    consumed: list[bytes] = []
    _install_recording_transformers(monkeypatch, consumed)
    stat_a = local_model._weights_stat_identity(root_a / "model.safetensors")

    with (
        local_model._mint_verified_open_lease(
            model_root=root_a.resolve(),
            weights_sha256=digest_a,
            device="cpu",
            weights_stat=stat_a,
            operation="other-operation",
        ) as wrong_op_token,
        pytest.raises(ValueError, match="INVALID_VERIFIED_OPEN_CONTEXT"),
    ):
        open_authentic_siglip2_session(
            model_root=root_a.resolve(), device="cpu", _verified_open=wrong_op_token
        )

    with local_model._mint_verified_open_lease(
        model_root=root_a.resolve(),
        weights_sha256=digest_a,
        device="cpu",
        weights_stat=stat_a,
        operation="siglip2-authentic-session",
    ) as live_token:
        # Different path identity is refused.
        with pytest.raises(ValueError, match="INVALID_VERIFIED_OPEN_CONTEXT"):
            open_authentic_siglip2_session(
                model_root=root_b.resolve(), device="cpu", _verified_open=live_token
            )
        # First valid consumption succeeds.
        session = open_authentic_siglip2_session(
            model_root=root_a.resolve(), device="cpu", _verified_open=live_token
        )
        assert session.authentic is True
        # Second consumption inside the same live scope is refused.
        with pytest.raises(ValueError, match="INVALID_VERIFIED_OPEN_CONTEXT"):
            open_authentic_siglip2_session(
                model_root=root_a.resolve(), device="cpu", _verified_open=live_token
            )

    # Replacing the file before first consumption inside a live lease is refused.
    with local_model._mint_verified_open_lease(
        model_root=root_a.resolve(),
        weights_sha256=digest_a,
        device="cpu",
        weights_stat=stat_a,
        operation="siglip2-authentic-session",
    ) as swapped_token:
        (root_a / "model.safetensors").write_bytes(weights_b)
        with pytest.raises(ValueError, match="INVALID_VERIFIED_OPEN_CONTEXT"):
            open_authentic_siglip2_session(
                model_root=root_a.resolve(), device="cpu", _verified_open=swapped_token
            )
    assert consumed == [weights_a]



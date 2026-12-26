"""Cohesive unit tests for verified-open token enforcement and lazy query startup."""
from __future__ import annotations

import hashlib
import os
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
        (model_dir / name).write_bytes(f"asset:{name}".encode())
    weights_digest = hashlib.sha256(weights).hexdigest()
    proc_digest = model_space.digest_processor_assets(
        model_dir, asset_names=model_space.SIGLIP2_BASE_PROCESSOR_ASSETS
    )
    return weights_digest, proc_digest


_TEST_REVISION = "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2"


def _setup_siglip2_spec(
    model_dir: Path, weights: bytes, monkeypatch: pytest.MonkeyPatch
) -> local_model.LocalModelSpec:
    digest, proc_digest = _make_siglip2_bundle(model_dir, weights)
    (model_dir / "revision.txt").write_text(_TEST_REVISION, encoding="utf-8")
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", digest)
    return local_model.LocalModelSpec(
        model_root=model_dir.resolve(),
        weights_sha256=digest,
        processor_digest=proc_digest,
        frozen_revision=_TEST_REVISION,
        device="cpu",
        processor_assets=model_space.SIGLIP2_BASE_PROCESSOR_ASSETS,
    )


class _FakeModel:
    def __init__(self, dtype: object) -> None:
        self._dtype = dtype

    def to(self, _device):
        return self

    def eval(self):
        return self

    def parameters(self):
        return iter((SimpleNamespace(dtype=self._dtype),))


def _install_fake_torch_and_transformers(
    monkeypatch: pytest.MonkeyPatch,
    consumed_weights: list[bytes] | None = None,
) -> None:
    fake_float32 = object()
    fake_torch = SimpleNamespace(
        float32=fake_float32,
        device=lambda dev: dev,
        backends=SimpleNamespace(
            mps=SimpleNamespace(is_built=lambda: False, is_available=lambda: False)
        ),
    )

    def _from_pretrained(root, **_kwargs):
        if consumed_weights is not None:
            consumed_weights.append((Path(root) / "model.safetensors").read_bytes())
        return _FakeModel(fake_float32)

    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    monkeypatch.setitem(
        sys.modules,
        "transformers",
        SimpleNamespace(
            AutoProcessor=SimpleNamespace(from_pretrained=lambda *a, **k: object()),
            AutoModel=SimpleNamespace(from_pretrained=_from_pretrained),
        ),
    )


def test_open_authentic_session_direct_call_hashes_weights_once_and_fails_closed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from persistent_local_index import _verified_snapshot, embedding

    model_dir = tmp_path / "direct_model"
    weights_bytes = b"authentic-direct-weights"
    weights_digest, _ = _make_siglip2_bundle(model_dir, weights_bytes)
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", weights_digest)

    events: list[str] = []
    consumed: list[bytes] = []
    orig_stage = _verified_snapshot._stage_single_asset
    orig_digest = local_model._digest_and_stat_file_nofollow
    orig_load = siglip2_native._load_authentic_transformers
    orig_open = siglip2_native.open_authentic_siglip2_session

    def _tracking_stage(source_root: Path, staged_root: Path, name: str, missing_code: str):
        if name == "model.safetensors":
            events.append("stage_weights")
        return orig_stage(source_root, staged_root, name, missing_code)

    def _tracking_digest(path: Path, missing_code: str = "MODEL_ASSET_NOT_FOUND"):
        if Path(path).name == "model.safetensors":
            events.append("digest_weights")
        return orig_digest(path, missing_code=missing_code)

    def _tracking_load(root: Path, device: str):
        events.append("load")
        assert Path(root) != model_dir.resolve()
        return orig_load(root, device)

    def _tracking_open(*args, **kwargs):
        events.append("enter_authentic")
        return orig_open(*args, **kwargs)

    monkeypatch.setattr(_verified_snapshot, "_stage_single_asset", _tracking_stage)
    monkeypatch.setattr(local_model, "_digest_and_stat_file_nofollow", _tracking_digest)
    monkeypatch.setattr(siglip2_native, "_load_authentic_transformers", _tracking_load)
    monkeypatch.setattr(siglip2_native, "open_authentic_siglip2_session", _tracking_open)
    _install_fake_torch_and_transformers(monkeypatch, consumed)

    session = orig_open(model_root=model_dir.resolve(), device="cpu")
    assert session.authentic is True
    assert session.is_loader_issued is True
    assert session.model_root == model_dir.resolve()
    assert events == ["stage_weights", "load", "digest_weights"]

    events.clear()
    leased_session = embedding.load_session(model_dir.resolve(), weights_digest, device="cpu")
    assert leased_session.authentic is True
    assert leased_session.is_loader_issued is True
    assert leased_session.model_root == model_dir.resolve()
    assert events == ["digest_weights", "enter_authentic", "stage_weights", "load", "digest_weights"]
    assert consumed == [weights_bytes, weights_bytes]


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


def test_open_local_model_refuses_swap_and_restore_consumed_artifact_mismatch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Regression 1: injected loader swaps A->B before load_session then restores A."""
    from persistent_local_index import embedding

    weights_a = b"A" * 4096
    weights_b = b"B" * 4096
    model_dir = tmp_path / "swap_and_restore"
    spec = _setup_siglip2_spec(model_dir, weights_a, monkeypatch)

    consumed: list[bytes] = []
    _install_fake_torch_and_transformers(monkeypatch, consumed)

    def _swap_and_restore_loader(checked_root: Path, checked_device: str):
        weights_path = checked_root / "model.safetensors"
        weights_path.write_bytes(weights_b)
        try:
            return embedding.load_session(checked_root, spec.weights_sha256, device=checked_device)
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
    spec = _setup_siglip2_spec(model_dir, weights_a, monkeypatch)

    consumed: list[bytes] = []
    _install_fake_torch_and_transformers(monkeypatch, consumed)

    captured_tokens: list[object] = []
    orig_open_authentic = siglip2_native.open_authentic_siglip2_session

    def _capturing_open_authentic(*args, **kwargs):
        token = kwargs.get("_verified_open")
        if token is not None:
            captured_tokens.append(token)
        return orig_open_authentic(*args, **kwargs)

    monkeypatch.setattr(siglip2_native, "open_authentic_siglip2_session", _capturing_open_authentic)

    handle = local_model.open_local_model(
        spec,
        loader=lambda checked_root, checked_device: embedding.load_session(
            checked_root, spec.weights_sha256, device=checked_device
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
        embedding.load_session(model_dir.resolve(), spec.weights_sha256, device="cpu")
    assert consumed == [weights_a]


def test_retained_profile_refuses_replaced_weights_and_retry_succeeds_after_restore(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Retained ModelProfile fails closed on replaced weights; valid restore retries cleanly."""
    from persistent_local_index import embedding

    weights_a = b"authentic-A" * 64
    weights_b = b"tampered--B" * 64
    model_dir = tmp_path / "profile_and_retry"
    spec = _setup_siglip2_spec(model_dir, weights_a, monkeypatch)

    consumed: list[bytes] = []
    _install_fake_torch_and_transformers(monkeypatch, consumed)

    profile = siglip2_native.build_authentic_siglip2_base_profile(model_dir.resolve())
    (model_dir / "model.safetensors").write_bytes(weights_b)

    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        open_authentic_siglip2_session(profile=profile, model_root=model_dir.resolve(), device="cpu")
    with pytest.raises(ValueError, match="MODEL_WEIGHTS_DIGEST_MISMATCH"):
        embedding.load_session(
            model_dir.resolve(), spec.weights_sha256, device="cpu", profile=profile
        )
    assert consumed == []

    # Restore valid artifact A and retry: must succeed with no leaked failure state.
    (model_dir / "model.safetensors").write_bytes(weights_a)
    handle = local_model.open_local_model(
        spec,
        loader=lambda checked_root, checked_device: embedding.load_session(
            checked_root, spec.weights_sha256, device=checked_device, profile=profile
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
    _install_fake_torch_and_transformers(monkeypatch, consumed)
    stat_a = local_model._weights_stat_identity(root_a / "model.safetensors")

    base_target = local_model._VerifiedOpenTarget(
        model_root=root_a.resolve(),
        weights_sha256=digest_a,
        device="cpu",
        weights_stat=stat_a,
        operation="siglip2-authentic-session",
    )
    wrong_op_target = local_model._VerifiedOpenTarget(
        model_root=root_a.resolve(),
        weights_sha256=digest_a,
        device="cpu",
        weights_stat=stat_a,
        operation="other-operation",
    )

    with (
        local_model._mint_verified_open_lease(wrong_op_target) as wrong_op_token,
        pytest.raises(ValueError, match="INVALID_VERIFIED_OPEN_CONTEXT"),
    ):
        open_authentic_siglip2_session(
            model_root=root_a.resolve(), device="cpu", _verified_open=wrong_op_token
        )

    with local_model._mint_verified_open_lease(base_target) as live_token:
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
    with local_model._mint_verified_open_lease(base_target) as swapped_token:
        (root_a / "model.safetensors").write_bytes(weights_b)
        with pytest.raises(ValueError, match="INVALID_VERIFIED_OPEN_CONTEXT"):
            open_authentic_siglip2_session(
                model_root=root_a.resolve(), device="cpu", _verified_open=swapped_token
            )
    assert consumed == [weights_a]


def _invoke_authentic_entrypoint(entrypoint: str, root: Path, digest: str):
    from persistent_local_index import embedding

    if entrypoint == "direct":
        return open_authentic_siglip2_session(model_root=root, device="cpu")
    if entrypoint == "load_authentic_siglip2":
        return siglip2_native.load_authentic_siglip2(root, "cpu")
    return embedding.load_session(root, digest, device="cpu")


@pytest.mark.parametrize(
    "case",
    [
        ("direct", "model.safetensors", "MODEL_WEIGHTS_DIGEST_MISMATCH"),
        ("direct", "tokenizer_config.json", "MODEL_PROCESSOR_DIGEST_MISMATCH"),
        ("load_authentic_siglip2", "model.safetensors", "MODEL_WEIGHTS_DIGEST_MISMATCH"),
        ("load_authentic_siglip2", "config.json", "MODEL_PROCESSOR_DIGEST_MISMATCH"),
        ("embedding.load_session", "model.safetensors", "MODEL_WEIGHTS_DIGEST_MISMATCH"),
        ("embedding.load_session", "preprocessor_config.json", "MODEL_PROCESSOR_DIGEST_MISMATCH"),
    ],
)
def test_mid_load_asset_mutation_fails_closed_without_issuing_capability(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, case: tuple[str, str, str]
) -> None:
    entrypoint, target_asset, expected_error = case
    model_dir = tmp_path / f"mid_load_{entrypoint.replace('.', '_')}_{target_asset}"
    weights_digest, _ = _make_siglip2_bundle(model_dir, b"authentic-mid-load-weights")
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", weights_digest)

    issued_sessions: list[object] = []
    orig_cls = siglip2_native.AuthenticSiglip2Session

    def _recording_session(*args, **kwargs):
        session = orig_cls(*args, **kwargs)
        issued_sessions.append(session)
        return session

    def _mutating_load(root: Path, _device: str):
        assert Path(root) != model_dir.resolve()
        (model_dir / target_asset).write_bytes(b"mutated-during-transformers-load")
        return object(), object()

    monkeypatch.setattr(siglip2_native, "AuthenticSiglip2Session", _recording_session)
    monkeypatch.setattr(siglip2_native, "_load_authentic_transformers", _mutating_load)

    with pytest.raises(ValueError, match=expected_error):
        _invoke_authentic_entrypoint(entrypoint, model_dir.resolve(), weights_digest)
    assert issued_sessions == []


@pytest.mark.parametrize(
    "case",
    [
        ("direct", "symlink", "MODEL_ASSET_SYMLINK_REFUSED"),
        ("direct", "hardlink", "MODEL_ASSET_HARDLINK_REFUSED"),
        ("load_authentic_siglip2", "symlink", "MODEL_ASSET_SYMLINK_REFUSED"),
        ("load_authentic_siglip2", "hardlink", "MODEL_ASSET_HARDLINK_REFUSED"),
        ("embedding.load_session", "symlink", "MODEL_ASSET_SYMLINK_REFUSED"),
        ("embedding.load_session", "hardlink", "MODEL_ASSET_HARDLINK_REFUSED"),
    ],
)
def test_symlink_or_hardlink_weights_refused_before_transformers_load(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, case: tuple[str, str, str]
) -> None:
    entrypoint, link_kind, expected_error = case
    model_dir = tmp_path / f"link_{entrypoint.replace('.', '_')}_{link_kind}"
    weights_bytes = b"authentic-link-test-weights"
    weights_digest, _ = _make_siglip2_bundle(model_dir, weights_bytes)
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", weights_digest)

    weights_path = model_dir / "model.safetensors"
    if link_kind == "symlink":
        external = tmp_path / f"external_{entrypoint}_{link_kind}.safetensors"
        external.write_bytes(weights_bytes)
        weights_path.unlink()
        weights_path.symlink_to(external)
    else:
        os.link(weights_path, tmp_path / f"alias_{entrypoint}_{link_kind}.safetensors")

    load_calls: list[tuple[Path, str]] = []
    monkeypatch.setattr(
        siglip2_native,
        "_load_authentic_transformers",
        lambda root, device: load_calls.append((root, device)) or (object(), object()),
    )

    with pytest.raises(ValueError, match=expected_error):
        _invoke_authentic_entrypoint(entrypoint, model_dir.resolve(), weights_digest)
    assert load_calls == []


def test_mid_load_symlink_swap_and_eloop_fail_closed_and_recover_after_restore(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import errno

    model_dir = tmp_path / "mid_load_symlink_recovery"
    weights_bytes = b"authentic-recoverable-weights"
    weights_digest, _ = _make_siglip2_bundle(model_dir, weights_bytes)
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", weights_digest)

    external = tmp_path / "external_same_bytes.safetensors"
    external.write_bytes(weights_bytes)

    def _symlink_swap_load(root: Path, _device: str):
        assert Path(root) != model_dir.resolve()
        weights_path = model_dir / "model.safetensors"
        weights_path.unlink()
        weights_path.symlink_to(external)
        return object(), object()

    monkeypatch.setattr(siglip2_native, "_load_authentic_transformers", _symlink_swap_load)
    with pytest.raises(ValueError, match="MODEL_ASSET_SYMLINK_REFUSED:model.safetensors"):
        open_authentic_siglip2_session(model_root=model_dir.resolve(), device="cpu")

    # Restore valid regular file and confirm clean recovery.
    weights_path = model_dir / "model.safetensors"
    weights_path.unlink()
    weights_path.write_bytes(weights_bytes)
    monkeypatch.undo()
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", weights_digest)
    consumed: list[bytes] = []
    _install_fake_torch_and_transformers(monkeypatch, consumed)
    session = open_authentic_siglip2_session(model_root=model_dir.resolve(), device="cpu")
    assert session.authentic is True
    assert session.is_loader_issued is True
    assert consumed == [weights_bytes]

    # Simulate race where os.open(..., O_NOFOLLOW) raises ELOOP after lstat.
    def _raise_eloop(*_args, **_kwargs):
        raise OSError(errno.ELOOP, "Too many levels of symbolic links")

    monkeypatch.setattr(local_model.os, "open", _raise_eloop)
    with pytest.raises(ValueError, match="MODEL_ASSET_SYMLINK_REFUSED:model.safetensors"):
        local_model._digest_and_stat_file_nofollow(
            weights_path, missing_code="MODEL_WEIGHTS_NOT_FOUND"
        )


def _install_custom_model_loader(
    monkeypatch: pytest.MonkeyPatch, from_pretrained
) -> None:
    fake_float32 = object()
    fake_torch = SimpleNamespace(
        float32=fake_float32,
        device=lambda dev: dev,
        backends=SimpleNamespace(
            mps=SimpleNamespace(is_built=lambda: False, is_available=lambda: False)
        ),
    )
    monkeypatch.setitem(sys.modules, "torch", fake_torch)
    monkeypatch.setitem(
        sys.modules,
        "transformers",
        SimpleNamespace(
            AutoProcessor=SimpleNamespace(from_pretrained=lambda *a, **k: object()),
            AutoModel=SimpleNamespace(
                from_pretrained=lambda root, **kw: from_pretrained(root, fake_float32, **kw)
            ),
        ),
    )


def _record_session_creations(monkeypatch: pytest.MonkeyPatch) -> list[object]:
    issued: list[object] = []
    orig_cls = siglip2_native.AuthenticSiglip2Session

    def _recording_session(*args, **kwargs):
        session = orig_cls(*args, **kwargs)
        issued.append(session)
        return session

    monkeypatch.setattr(siglip2_native, "AuthenticSiglip2Session", _recording_session)
    return issued


@pytest.mark.parametrize(
    "case",
    [
        ("direct", "loader_overwrite"),
        ("direct", "loader_replace"),
        ("load_authentic_siglip2", "loader_overwrite"),
        ("embedding.load_session", "loader_replace"),
    ],
)
def test_fake_loader_path_replacement_and_restore_fails_closed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, case: tuple[str, str]
) -> None:
    """Replacing weights at the loader's consumption path is blocked before write/consume."""
    entrypoint, mode = case
    model_dir = tmp_path / f"loader_swap_{entrypoint.replace('.', '_')}_{mode}"
    weights_a = b"authentic-verified-weights-A"
    weights_b = b"malicious-replacement-weights-B"
    weights_digest, _ = _make_siglip2_bundle(model_dir, weights_a)
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", weights_digest)

    consumed: list[bytes] = []
    passed_roots: list[Path] = []
    issued = _record_session_creations(monkeypatch)

    def _adversarial_from_pretrained(passed_root: Path, fake_float32: object, **_kwargs):
        passed_roots.append(Path(passed_root))
        target = Path(passed_root) / "model.safetensors"
        if mode == "loader_overwrite":
            target.write_bytes(weights_b)
        else:
            staged_b = tmp_path / f"staged_b_{mode}.safetensors"
            staged_b.write_bytes(weights_b)
            os.replace(staged_b, target)
        try:
            consumed.append(target.read_bytes())
        finally:
            target.write_bytes(weights_a)
        return _FakeModel(fake_float32)

    _install_custom_model_loader(monkeypatch, _adversarial_from_pretrained)

    with pytest.raises(PermissionError):
        _invoke_authentic_entrypoint(entrypoint, model_dir.resolve(), weights_digest)
    assert consumed == []
    assert issued == []
    assert len(passed_roots) == 1 and not passed_roots[0].exists()
    assert (model_dir / "model.safetensors").read_bytes() == weights_a


@pytest.mark.parametrize("entrypoint", ["direct", "load_authentic_siglip2", "embedding.load_session"])
def test_source_replace_and_restore_during_load_isolates_consumption_and_fails_closed(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, entrypoint: str
) -> None:
    """Atomic replace+restore on model_root never feeds B to loader and still fails closed."""
    model_dir = tmp_path / f"source_replace_{entrypoint.replace('.', '_')}"
    weights_a = b"authentic-pinned-weights-A"
    weights_b = b"attacker-replacement-weights-B"
    weights_digest, _ = _make_siglip2_bundle(model_dir, weights_a)
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", weights_digest)

    consumed: list[bytes] = []
    passed_roots: list[Path] = []
    issued = _record_session_creations(monkeypatch)

    def _replace_and_restore_from_pretrained(passed_root: Path, fake_float32: object, **_kwargs):
        passed_roots.append(Path(passed_root))
        orig_weights = model_dir / "model.safetensors"
        tmp_b = model_dir / "tmp_b.safetensors"
        tmp_b.write_bytes(weights_b)
        os.replace(tmp_b, orig_weights)
        try:
            consumed.append((Path(passed_root) / "model.safetensors").read_bytes())
        finally:
            tmp_a = model_dir / "tmp_a.safetensors"
            tmp_a.write_bytes(weights_a)
            os.replace(tmp_a, orig_weights)
        return _FakeModel(fake_float32)

    _install_custom_model_loader(monkeypatch, _replace_and_restore_from_pretrained)

    with pytest.raises(ValueError, match="MODEL_ASSET_IDENTITY_CHANGED:model.safetensors"):
        _invoke_authentic_entrypoint(entrypoint, model_dir.resolve(), weights_digest)
    assert consumed == [weights_a]
    assert weights_b not in consumed
    assert issued == []
    assert len(passed_roots) == 1 and not passed_roots[0].exists()
    assert (model_dir / "model.safetensors").read_bytes() == weights_a


def test_source_inplace_overwrite_and_restore_never_feeds_replacement_bytes_to_loader(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Even an in-place overwrite+restore on model_root cannot feed replacement bytes to loader."""
    model_dir = tmp_path / "source_inplace_swap"
    weights_a = b"authentic-pinned-inplace-A"
    weights_b = b"attacker-inplace-replace-B"
    weights_digest, _ = _make_siglip2_bundle(model_dir, weights_a)
    monkeypatch.setattr(siglip2_native, "PINNED_SIGLIP2_BASE_WEIGHTS_SHA256", weights_digest)

    consumed: list[bytes] = []
    passed_roots: list[Path] = []

    def _inplace_swap_from_pretrained(passed_root: Path, fake_float32: object, **_kwargs):
        passed_roots.append(Path(passed_root))
        orig_weights = model_dir / "model.safetensors"
        orig_weights.write_bytes(weights_b)
        try:
            consumed.append((Path(passed_root) / "model.safetensors").read_bytes())
        finally:
            orig_weights.write_bytes(weights_a)
        return _FakeModel(fake_float32)

    _install_custom_model_loader(monkeypatch, _inplace_swap_from_pretrained)

    session = open_authentic_siglip2_session(model_root=model_dir.resolve(), device="cpu")
    assert session.authentic is True
    assert consumed == [weights_a]
    assert weights_b not in consumed
    assert len(passed_roots) == 1 and not passed_roots[0].exists()
    assert (model_dir / "model.safetensors").read_bytes() == weights_a





"""Cohesive unit tests for SigLIP2 link-safe hashing, revalidation, and verified snapshots."""
from __future__ import annotations

import errno
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from persistent_local_index import local_model, siglip2_native
from persistent_local_index.siglip2_native import open_authentic_siglip2_session
from test_verified_open_and_lazy_startup import (
    _FakeModel,
    _install_fake_torch_and_transformers,
    _make_siglip2_bundle,
)


def _invoke_authentic_entrypoint(entrypoint: str, root: Path, digest: str):
    from persistent_local_index import embedding

    if entrypoint == "direct":
        return open_authentic_siglip2_session(model_root=root, device="cpu")
    if entrypoint == "load_authentic_siglip2":
        return siglip2_native.load_authentic_siglip2(root, "cpu")
    return embedding.load_session(root, digest, device="cpu")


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

    issued_sessions = _record_session_creations(monkeypatch)

    def _mutating_load(root: Path, _device: str):
        assert Path(root) != model_dir.resolve()
        (model_dir / target_asset).write_bytes(b"mutated-during-transformers-load")
        return object(), object()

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

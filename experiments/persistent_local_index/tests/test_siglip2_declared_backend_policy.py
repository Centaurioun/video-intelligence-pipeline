"""Synthetic tests for the Rank 3 single declared SigLIP2 backend policy."""
from __future__ import annotations

from argparse import Namespace
from dataclasses import replace
import hashlib
from pathlib import Path

import pytest

from persistent_local_index import cli as cli_module
from persistent_local_index.generation_provenance import _verify_generation_receipt
from persistent_local_index.indexer import index_inputs
from persistent_local_index.model_profile import (
    _effective_image_preprocessing_digest,
    profile_semantic_space,
)
from persistent_local_index.model_space import (
    SIGLIP2_BASE_PROCESSOR_ASSETS,
    build_generation_spec,
    canonical_json,
    digest_image_preprocessing_assets,
)
from persistent_local_index.siglip2_native import (
    _AUTHENTIC_SESSION_CAPABILITY,
    AUTHENTIC_TEXT_CONTRACT,
    AuthenticSiglip2Session,
    DeclaredSiglip2Spec,
    PINNED_SIGLIP2_BASE_REVISION,
    authentic_session_matches_space,
    build_authentic_siglip2_base_profile,
    build_declared_siglip2_base_profile,
    open_authentic_siglip2_session,
)
from persistent_local_index.storage import generation_paths


def _create_synthetic_siglip2_root(tmp_path: Path) -> tuple[Path, str]:
    model_root = tmp_path / "siglip2-model"
    model_root.mkdir()
    weights = b"synthetic-siglip2-weights"
    (model_root / "model.safetensors").write_bytes(weights)
    for name in SIGLIP2_BASE_PROCESSOR_ASSETS:
        (model_root / name).write_text(f'{{"asset": "{name}"}}\n', encoding="utf-8")
    return model_root, hashlib.sha256(weights).hexdigest()


def _build_declared_profile(model_root: Path, weights_sha: str):
    return build_declared_siglip2_base_profile(
        DeclaredSiglip2Spec(
            model_root=model_root,
            model_identity="google/siglip2-base-patch16-224",
            frozen_revision=PINNED_SIGLIP2_BASE_REVISION,
            weights_sha256=weights_sha,
            device="cpu",
            text_preprocessing_contract=AUTHENTIC_TEXT_CONTRACT,
        )
    )


def _loader_issued_session(model_root: Path, profile, *, device: str = "cpu") -> AuthenticSiglip2Session:
    return AuthenticSiglip2Session(
        profile=profile,
        runtime_identity=f"siglip2-base-native-authentic:{profile.frozen_revision}:{device}",
        model=None,
        processor=None,
        device=device,
        model_root=model_root,
        _loader_capability=_AUTHENTIC_SESSION_CAPABILITY,
    )


def test_build_authentic_profile_rejects_undeclared_backends(tmp_path: Path):
    for backend in ("pytorch-mps", "cpu", "mps"):
        with pytest.raises(ValueError, match="SIGLIP2_BACKEND_POLICY_UNSUPPORTED"):
            build_authentic_siglip2_base_profile(tmp_path, device_backend=backend)


def test_open_authentic_session_rejects_mps_before_root_or_load(tmp_path: Path):
    model_root, weights_sha = _create_synthetic_siglip2_root(tmp_path)
    profile_mps = replace(_build_declared_profile(model_root, weights_sha), device_backend="pytorch-mps")

    with pytest.raises(ValueError, match="SIGLIP2_BACKEND_POLICY_UNSUPPORTED"):
        open_authentic_siglip2_session(model_root=Path("relative/path"), device="mps")
    with pytest.raises(ValueError, match="SIGLIP2_BACKEND_POLICY_UNSUPPORTED"):
        open_authentic_siglip2_session(profile=profile_mps, model_root=model_root, device="mps")


def test_open_authentic_session_rejects_non_declared_cpu_backend_profile(tmp_path: Path):
    model_root, weights_sha = _create_synthetic_siglip2_root(tmp_path)
    profile_raw_cpu = replace(_build_declared_profile(model_root, weights_sha), device_backend="cpu")

    with pytest.raises(ValueError, match="SIGLIP2_BACKEND_POLICY_UNSUPPORTED"):
        open_authentic_siglip2_session(profile=profile_raw_cpu, model_root=model_root, device="cpu")


def test_authentic_session_matches_profile_semantic_space_effective_digest(tmp_path: Path):
    model_root, weights_sha = _create_synthetic_siglip2_root(tmp_path)
    profile_cpu = _build_declared_profile(model_root, weights_sha)
    canonical_space = profile_semantic_space(profile_cpu)
    raw_digest_space = replace(
        canonical_space, image_preprocessing_digest=profile_cpu.image_preprocessing_digest
    )
    session_cpu = _loader_issued_session(model_root, profile_cpu, device="cpu")
    assert authentic_session_matches_space(session_cpu, canonical_space) is True
    assert authentic_session_matches_space(session_cpu, raw_digest_space) is False

    profile_mps = replace(profile_cpu, device_backend="pytorch-mps")
    session_mps = _loader_issued_session(model_root, profile_mps, device="mps")
    assert authentic_session_matches_space(session_mps, profile_semantic_space(profile_mps)) is False


def test_persistent_cli_build_space_uses_profile_semantic_space_for_cpu(tmp_path: Path):
    model_root, weights_sha = _create_synthetic_siglip2_root(tmp_path)
    args_cpu = Namespace(
        model_root=str(model_root),
        weights_sha256=weights_sha,
        model_identity="google/siglip2-base-patch16-224",
        model_revision=PINNED_SIGLIP2_BASE_REVISION,
        device="cpu",
        fake_embedder=False,
    )
    space = cli_module._build_space(args_cpu)
    expected_profile = _build_declared_profile(model_root, weights_sha)
    assert space == profile_semantic_space(expected_profile)
    assert space.image_preprocessing_digest == _effective_image_preprocessing_digest(expected_profile)
    assert space.image_preprocessing_digest != digest_image_preprocessing_assets(model_root)


def test_persistent_cli_rejects_siglip2_mps_in_build_space_and_commands(tmp_path: Path, capsys):
    model_root, weights_sha = _create_synthetic_siglip2_root(tmp_path)
    args_mps = Namespace(
        model_root=str(model_root),
        weights_sha256=weights_sha,
        model_identity="google/siglip2-base-patch16-224",
        model_revision=PINNED_SIGLIP2_BASE_REVISION,
        device="mps",
        fake_embedder=False,
    )
    with pytest.raises(ValueError, match="SIGLIP2_BACKEND_POLICY_UNSUPPORTED"):
        cli_module._build_space(args_mps)

    media_dir = tmp_path / "media"
    media_dir.mkdir()
    index_root = tmp_path / "index-not-created"
    common_flags = [
        "--index-root", str(index_root),
        "--model-root", str(model_root),
        "--weights-sha256", weights_sha,
        "--model-identity", "google/siglip2-base-patch16-224",
        "--model-revision", PINNED_SIGLIP2_BASE_REVISION,
        "--device", "mps",
    ]
    assert cli_module.main(["index", "--input", str(media_dir), *common_flags]) == 4
    assert "SIGLIP2_BACKEND_POLICY_UNSUPPORTED" in capsys.readouterr().err
    assert not index_root.exists()

    assert cli_module.main(["query", "--query", "harbor", *common_flags]) == 4
    assert "SIGLIP2_BACKEND_POLICY_UNSUPPORTED" in capsys.readouterr().err


def test_declared_cpu_profile_passes_index_inputs_and_receipt_verification(tmp_path: Path):
    model_root, weights_sha = _create_synthetic_siglip2_root(tmp_path)
    profile = _build_declared_profile(model_root, weights_sha)
    space = profile_semantic_space(profile)
    v2_spec = build_generation_spec(space, schema_version=2, provenance_contract_version=1)
    session = _loader_issued_session(model_root, profile, device="cpu")
    assert authentic_session_matches_space(session, space) is True

    empty_media = tmp_path / "empty-media"
    empty_media.mkdir()
    root = tmp_path / "v2-index"
    summary = index_inputs(
        empty_media, root, v2_spec, session, execution_authorization_ref="synthetic-cpu-auth-ref"
    )
    assert summary.generation_id == v2_spec.generation_id
    assert summary.failed == 0

    gen_paths = generation_paths(root / "generations" / v2_spec.generation_id)
    receipt_files = list((gen_paths.root / "provenance" / "receipts").glob("*.json"))
    assert len(receipt_files) == 1
    verified = _verify_generation_receipt(gen_paths, receipt_files[0].stem)
    assert verified.receipt["device"] == "cpu"
    assert verified.receipt["image_preprocessing_digest"] == space.image_preprocessing_digest


def test_verify_generation_receipt_rejects_undeclared_mps_device(tmp_path: Path):
    model_root, weights_sha = _create_synthetic_siglip2_root(tmp_path)
    profile = _build_declared_profile(model_root, weights_sha)
    v2_spec = build_generation_spec(
        profile_semantic_space(profile), schema_version=2, provenance_contract_version=1
    )
    empty_media = tmp_path / "empty-media"
    empty_media.mkdir()
    root = tmp_path / "v2-index"
    index_inputs(
        empty_media,
        root,
        v2_spec,
        _loader_issued_session(model_root, profile, device="cpu"),
        execution_authorization_ref="synthetic-cpu-auth-ref",
    )
    gen_paths = generation_paths(root / "generations" / v2_spec.generation_id)
    receipt_file = next((gen_paths.root / "provenance" / "receipts").glob("*.json"))
    verified = _verify_generation_receipt(gen_paths, receipt_file.stem)

    mps_payload = dict(verified.receipt)
    mps_payload["device"] = "mps"
    mps_raw = canonical_json(mps_payload).encode("utf-8")
    mps_sha = hashlib.sha256(mps_raw).hexdigest()
    (gen_paths.root / "provenance" / "receipts" / f"{mps_sha}.json").write_bytes(mps_raw)
    with pytest.raises(ValueError, match="SIGLIP2_BACKEND_POLICY_UNSUPPORTED"):
        _verify_generation_receipt(gen_paths, mps_sha)

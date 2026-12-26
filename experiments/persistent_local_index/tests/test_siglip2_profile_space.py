"""Tests for canonical SigLIP2 profile semantic-space unification and provenance."""

from __future__ import annotations

from argparse import Namespace
from dataclasses import asdict, replace
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from persistent_local_index import cli as cli_module
from persistent_local_index import generation_provenance as prov
from persistent_local_index import indexer as indexer_module
from persistent_local_index.model_profile import (
    ModelProfile,
    _effective_image_preprocessing_digest,
    profile_semantic_space,
)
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
from persistent_local_index.siglip2_native import (
    _AUTHENTIC_SESSION_CAPABILITY,
    AuthenticSiglip2Session,
    authentic_session_matches_space,
)
from persistent_local_index.siglip2_profile_space import (
    Siglip2SpaceOptions,
    siglip2_device_backend,
    siglip2_profile_semantic_space,
)
from persistent_local_index.storage import generation_paths

_EXPECTED_PROVENANCE_SOURCE_FILES = (
    "cli.py",
    "generation_provenance.py",
    "indexer.py",
    "model_profile.py",
    "model_space.py",
    "search.py",
    "siglip2_native.py",
    "siglip2_profile_space.py",
    "storage.py",
)


def _authentic_siglip2_profile(*, device_backend: str = "pytorch-cpu") -> ModelProfile:
    assets = tuple((name, "d" * 64) for name in sorted(SIGLIP2_BASE_PROCESSOR_ASSETS))
    payload = json.dumps(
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
        processor_digest=hashlib.sha256(payload.encode("utf-8")).hexdigest(),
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


def _loader_session(profile: ModelProfile, device: str, model_root: Path) -> AuthenticSiglip2Session:
    return AuthenticSiglip2Session(
        profile=profile,
        runtime_identity=f"siglip2-base-native-authentic:test:{device}",
        model=None,
        processor=None,
        device=device,
        model_root=model_root,
        _loader_capability=_AUTHENTIC_SESSION_CAPABILITY,
    )


def _write_synthetic_model_root(root: Path, assets: tuple[str, ...], payload: bytes) -> str:
    root.mkdir(parents=True, exist_ok=True)
    (root / "model.safetensors").write_bytes(payload)
    for name in assets:
        (root / name).write_text(f'{{"asset": "{name}"}}\n', encoding="utf-8")
    return hashlib.sha256(payload).hexdigest()


def _stub_media_pipeline(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_probe(_path: Path):
        return SimpleNamespace(
            stream_index=0, codec="h264", width=32, height=32,
            timebase_num=1, timebase_den=1000, duration_seconds=5.0,
        )

    def fake_sample(_snapshot: Path, _interval: float, out_dir: Path):
        out_dir.mkdir(parents=True, exist_ok=True)
        frame = out_dir / "frame_000000.jpg"
        frame.write_bytes(b"synthetic-frame")
        return [
            SimpleNamespace(
                image_path=frame, pts=0, timebase_num=1, timebase_den=1000,
                pts_time=0.0, timestamp_human="00:00:00.000",
            )
        ]

    def fake_thumb(_frame: Path, thumb: Path):
        thumb.parent.mkdir(parents=True, exist_ok=True)
        thumb.write_bytes(b"synthetic-thumb")

    unit_row = np.zeros((1, 768), dtype=np.float32)
    unit_row[0, 0] = 1.0
    monkeypatch.setattr(indexer_module, "probe_stream", fake_probe)
    monkeypatch.setattr(indexer_module, "sample_one_pass", fake_sample)
    monkeypatch.setattr(indexer_module, "make_thumbnail", fake_thumb)
    monkeypatch.setattr(
        AuthenticSiglip2Session,
        "encode_image_paths",
        lambda self, paths, *, batch_size=8: np.repeat(unit_row, len(list(paths)), axis=0),
    )


def _expected_source_tree_sha256() -> str:
    hasher = hashlib.sha256()
    parent = Path(prov.__file__).parent
    for name in _EXPECTED_PROVENANCE_SOURCE_FILES:
        hasher.update(name.encode("utf-8") + b"\0")
        hasher.update((parent / name).read_bytes())
    return hasher.hexdigest()


def test_siglip2_device_backend_maps_explicit_devices_and_fails_closed():
    assert siglip2_device_backend("cpu") == "pytorch-cpu"
    assert siglip2_device_backend("mps") == "pytorch-mps"
    with pytest.raises(ValueError, match="UNSUPPORTED_DEVICE"):
        siglip2_device_backend("cuda")


def test_authentic_session_matches_profile_space_and_rejects_raw_or_cross_device(
    tmp_path: Path,
):
    cpu_profile = _authentic_siglip2_profile(device_backend="pytorch-cpu")
    mps_profile = _authentic_siglip2_profile(device_backend="pytorch-mps")
    cpu_space = profile_semantic_space(cpu_profile)
    mps_space = profile_semantic_space(mps_profile)

    assert semantic_space_id(cpu_space) != semantic_space_id(mps_space)
    assert (
        build_generation_spec(cpu_space, schema_version=2, provenance_contract_version=1).generation_id
        != build_generation_spec(mps_space, schema_version=2, provenance_contract_version=1).generation_id
    )

    cpu_session = _loader_session(cpu_profile, "cpu", tmp_path)
    mps_session = _loader_session(mps_profile, "mps", tmp_path)
    assert cpu_space.image_preprocessing_digest == _effective_image_preprocessing_digest(cpu_profile)
    assert authentic_session_matches_space(cpu_session, cpu_space) is True
    assert authentic_session_matches_space(mps_session, mps_space) is True
    assert authentic_session_matches_space(cpu_session, mps_space) is False
    assert authentic_session_matches_space(mps_session, cpu_space) is False

    raw_space = replace(cpu_space, image_preprocessing_digest=cpu_profile.image_preprocessing_digest)
    assert authentic_session_matches_space(cpu_session, raw_space) is False


def test_profile_space_index_receipt_and_device_verification(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
):
    _stub_media_pipeline(monkeypatch)
    cpu_profile = _authentic_siglip2_profile(device_backend="pytorch-cpu")
    space = profile_semantic_space(cpu_profile)
    spec = build_generation_spec(space, schema_version=2, provenance_contract_version=1)
    source_video = tmp_path / "media" / "clip.mp4"
    source_video.parent.mkdir(parents=True, exist_ok=True)
    source_video.write_bytes(b"synthetic-video-payload")

    session = _loader_session(cpu_profile, "cpu", tmp_path)
    summary = indexer_module.index_inputs(
        source_video, tmp_path / "index", spec, session, execution_authorization_ref="test-auth-ref",
    )
    assert summary.failed == 0 and summary.indexed == 1

    paths = generation_paths(tmp_path / "index" / "generations" / spec.generation_id)
    receipt_files = list((paths.root / "provenance" / "receipts").glob("*.json"))
    assert len(receipt_files) == 1
    receipt_sha256 = receipt_files[0].stem

    verified = prov._verify_generation_receipt(paths, receipt_sha256, expected_device="cpu")
    assert verified.receipt["image_preprocessing_digest"] == space.image_preprocessing_digest
    assert verified.receipt["device"] == "cpu"
    assert verified.receipt["producer_source_tree_sha256"] == _expected_source_tree_sha256()

    with pytest.raises(ValueError, match="PROVENANCE_DEVICE_MISMATCH"):
        prov._verify_generation_receipt(paths, receipt_sha256, expected_device="mps")

    att_sha = prov.write_generation_review_attestation(
        paths, receipt_sha256, reviewer_identity="test-reviewer", finding="verified synthetic cpu",
    )
    assert prov.verify_generation_attestation(paths, att_sha, expected_device="cpu").receipt_sha256 == receipt_sha256
    with pytest.raises(ValueError, match="PROVENANCE_DEVICE_MISMATCH"):
        prov.verify_generation_attestation(paths, att_sha, expected_device="mps")
    assert asdict(spec.space)["image_preprocessing_digest"] == space.image_preprocessing_digest


def test_cli_build_space_siglip2_separates_cpu_and_mps(tmp_path: Path):
    v2_root = tmp_path / "siglip2_model"
    weights_sha256 = _write_synthetic_model_root(
        v2_root, SIGLIP2_BASE_PROCESSOR_ASSETS, b"fake-siglip2-base-weights-content"
    )
    revision = "75de2d55ec2d0b4efc50b3e9ad70dba96a7b2fa2"

    def build(device: str) -> SemanticSpace:
        return cli_module._build_space(
            Namespace(
                model_root=str(v2_root), weights_sha256=weights_sha256,
                model_identity="google/siglip2-base-patch16-224",
                model_revision=revision, device=device, fake_embedder=False,
            )
        )

    cpu_space, mps_space = build("cpu"), build("mps")
    options = Siglip2SpaceOptions(expected_weights_sha256=weights_sha256, frozen_revision=revision)
    assert cpu_space == siglip2_profile_semantic_space(v2_root, device="cpu", options=options)
    assert mps_space == siglip2_profile_semantic_space(v2_root, device="mps", options=options)
    assert semantic_space_id(cpu_space) != semantic_space_id(mps_space)
    assert (
        build_generation_spec(cpu_space, schema_version=2, provenance_contract_version=1).generation_id
        != build_generation_spec(mps_space, schema_version=2, provenance_contract_version=1).generation_id
    )


def test_cli_build_space_preserves_v1_invariance(tmp_path: Path):
    v1_root = tmp_path / "siglip1_model"
    weights_sha256 = _write_synthetic_model_root(
        v1_root, V1_PROCESSOR_ASSETS, b"fake-siglip1-base-weights-content"
    )
    v1_space = cli_module._build_space(
        Namespace(
            model_root=str(v1_root), weights_sha256=weights_sha256,
            model_identity="google/siglip-base-patch16-224",
            model_revision="2" * 40, device="cpu", fake_embedder=False,
        )
    )
    expected_v1 = SemanticSpace(
        model_identity="google/siglip-base-patch16-224",
        frozen_revision="2" * 40,
        weights_sha256=weights_sha256,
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

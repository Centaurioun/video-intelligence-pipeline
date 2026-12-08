from __future__ import annotations

import json
from pathlib import Path

import pytest


def _fixture_config(tmp_path: Path) -> tuple[dict[str, object], str]:
    from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity
    from vip_fvs.local_semantic import CheckedSyntheticEG2Runtime, SyntheticEG2Profile
    from vip_fvs.query_modality import QueryModality
    from vip_fvs.reference_admission import (
        RegisteredReferenceEntry, ReferenceFrameSpec, ServerReferenceRegistry,
        compute_registry_snapshot_sha256,
    )
    from vip_fvs.retrieval_adapter import fake_text_embedder

    profile = SyntheticEG2Profile(
        profile_id="p3-synthetic-video-reference-profile-v1",
        model_identity="p3-synthetic-model-v1",
        processor_identity="p3-synthetic-processor-v1",
        encoder_contract_id="p3-synthetic-video-window-v1",
        preprocessing_id="p3-synthetic-preprocess-v1",
        dimension=2,
        normalization_tolerance=1e-6,
    )
    runtime = CheckedSyntheticEG2Runtime(
        profile=profile,
        text_encoder=fake_text_embedder,
        video_encoder=lambda _windows: None,
    )
    spec = runtime.bind_video_build_spec(VideoBuildSpec.synthetic_fixture())
    identity = build_video_identity(spec)
    entry = RegisteredReferenceEntry(
        reference_id="fixture-video-1",
        modality=QueryModality.VIDEO_REFERENCE,
        relative_path="manifest.json",
        expected_sha256="1" * 64,
        source_revision_id="fixture-reference-revision",
        provenance_ref="fixture-provenance",
        authorization_scope="SYNTHETIC_LOCAL_TEST_CLIENT",
        lifecycle_state="ACTIVE",
        synthetic_only=True,
        root_id="fixture-root",
        expected_manifest_sha256="2" * 64,
        stream_index=0,
        timebase=__import__("vip_fvs.visual_rag_contracts", fromlist=["RationalTimebase"]).RationalTimebase(1, 30),
        start_pts=0,
        end_pts_exclusive=2,
        sampling_policy_id=profile.sampling_policy_id,
        sampling_policy_version=profile.sampling_policy_version,
        frames=(ReferenceFrameSpec("frame-0", "frame.png", "3" * 64, 0),),
        source_sha256="4" * 64,
        occurrence_id="fixture-occurrence",
        construction_id=profile.window_construction_id,
    )
    registry = ServerReferenceRegistry(
        allowed_roots={"fixture-root": tmp_path}, entries={entry.reference_id: entry}
    )
    commitment = compute_registry_snapshot_sha256(registry)
    config: dict[str, object] = {
        "schema_id": "vip07.video-reference-serving-config.v1",
        "enabled": True,
        "operational_domain": "SYNTHETIC_ONLY",
        "expected_registry_snapshot_sha256": commitment,
        "allowed_roots": {"fixture-root": str(tmp_path)},
        "entries": [{
            "reference_id": entry.reference_id,
            "relative_path": entry.relative_path,
            "expected_sha256": entry.expected_sha256,
            "source_revision_id": entry.source_revision_id,
            "provenance_ref": entry.provenance_ref,
            "authorization_scope": entry.authorization_scope,
            "lifecycle_state": entry.lifecycle_state,
            "synthetic_only": entry.synthetic_only,
            "root_id": entry.root_id,
            "expected_manifest_sha256": entry.expected_manifest_sha256,
            "stream_index": entry.stream_index,
            "timebase": {"num": 1, "den": 30},
            "start_pts": entry.start_pts,
            "end_pts_exclusive": entry.end_pts_exclusive,
            "sampling_policy_id": entry.sampling_policy_id,
            "sampling_policy_version": entry.sampling_policy_version,
            "frames": [{"frame_id": "frame-0", "relative_path": "frame.png", "expected_sha256": "3" * 64, "pts": 0}],
            "source_sha256": entry.source_sha256,
            "occurrence_id": entry.occurrence_id,
            "construction_id": entry.construction_id,
        }],
        "serving_context": {
            "index_root": str(tmp_path / "index"),
            "video_generation_id": identity.video_generation_id,
            "video_revision_id": identity.video_revision_id,
            "video_space_id": identity.video_space_id,
            "expected_admission_receipt_sha256": "5" * 64,
            "expected_runtime_implementation_id": profile.profile_id,
            "expected_profile_fingerprint": profile.profile_fingerprint,
        },
    }
    return config, commitment


def _write(tmp_path: Path, config: dict[str, object], name: str = "config.json") -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(config), encoding="utf-8")
    return path


def test_disabled_returns_none_without_constructing_serving_context(tmp_path: Path) -> None:
    from vip_fvs.video_reference_context import (
        SyntheticVideoReferenceBootstrapAuthority,
        load_synthetic_video_reference_context,
    )
    config, commitment = _fixture_config(tmp_path)
    config["enabled"] = False
    calls = []
    assert load_synthetic_video_reference_context(
        _write(tmp_path, config),
        authority=SyntheticVideoReferenceBootstrapAuthority(commitment),
        synthetic_video_encoder=lambda windows: calls.append(tuple(windows)),
    ) is None
    assert calls == []


def test_invalid_authority_refuses_before_encoder_is_called(tmp_path: Path) -> None:
    from vip_fvs.video_reference_context import SyntheticVideoReferenceBootstrapAuthority, load_synthetic_video_reference_context
    config, _commitment = _fixture_config(tmp_path)
    calls = []
    with pytest.raises(ValueError, match="REFERENCE_REGISTRY_COMMITMENT_MISMATCH"):
        load_synthetic_video_reference_context(
            _write(tmp_path, config),
            authority=SyntheticVideoReferenceBootstrapAuthority("0" * 64),
            synthetic_video_encoder=lambda windows: calls.append(tuple(windows)),
        )
    assert calls == []


def test_missing_synthetic_encoder_remains_explicitly_unavailable(tmp_path: Path) -> None:
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow
    from vip_fvs.video_reference_context import SyntheticVideoReferenceBootstrapAuthority, load_synthetic_video_reference_context
    config, commitment = _fixture_config(tmp_path)
    context = load_synthetic_video_reference_context(
        _write(tmp_path, config), authority=SyntheticVideoReferenceBootstrapAuthority(commitment),
    )
    window = OrderedVideoWindow(
        source_sha256="a" * 64, stream_index=0, start_pts=0, end_pts_exclusive=1,
        timebase_num=1, timebase_den=30, construction_id=context.runtime.profile.window_construction_id,
        sampling_policy_id=context.runtime.profile.sampling_policy_id,
        sampling_policy_version=context.runtime.profile.sampling_policy_version,
        frames=(OrderedVideoFrame("frame-0", 0, "b" * 64, None),),
    )
    with pytest.raises(ValueError, match="SYNTHETIC_REFERENCE_CONTEXT_ENCODER_UNAVAILABLE"):
        context.runtime.encode_video_windows((window,))


def test_injected_encoder_runs_through_checked_runtime_and_rejects_malformed_batch(tmp_path: Path) -> None:
    import numpy as np
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt, VideoEmbeddingBatch, ordered_video_window_fingerprint
    from vip_fvs.video_reference_context import SyntheticVideoReferenceBootstrapAuthority, load_synthetic_video_reference_context
    config, commitment = _fixture_config(tmp_path)
    calls = []
    window = OrderedVideoWindow(
        source_sha256="a" * 64, stream_index=0, start_pts=0, end_pts_exclusive=1,
        timebase_num=1, timebase_den=30, construction_id="synthetic-window-v1",
        sampling_policy_id="synthetic-sampling-v1", sampling_policy_version=1,
        frames=(OrderedVideoFrame("frame-0", 0, "b" * 64, None),),
    )

    def encoder(windows):
        calls.append(tuple(windows))
        receipts = tuple(ProcessorReceipt(
            window_fingerprint=ordered_video_window_fingerprint(item),
            frame_ids=tuple(frame.frame_id for frame in item.frames),
            decoded_input_sha256s=tuple(frame.decoded_input_sha256 for frame in item.frames),
            retained_frame_count=len(item.frames), output_frame_ids=tuple(frame.frame_id for frame in item.frames),
            evidence_scope="preflight", processor_tensor_sha256=None, model_consumed_tensor_sha256=None,
        ) for item in windows)
        return VideoEmbeddingBatch(np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(windows), 1)), receipts)

    context = load_synthetic_video_reference_context(
        _write(tmp_path, config), authority=SyntheticVideoReferenceBootstrapAuthority(commitment),
        synthetic_video_encoder=encoder,
    )
    batch = context.runtime.encode_video_windows((window,))
    assert len(calls) == 1 and calls[0] == (window,)
    assert batch.vectors.shape == (1, 2)

    malformed = load_synthetic_video_reference_context(
        _write(tmp_path, config, "malformed.json"), authority=SyntheticVideoReferenceBootstrapAuthority(commitment),
        synthetic_video_encoder=lambda _windows: object(),
    )
    with pytest.raises((ValueError, TypeError)):
        malformed.runtime.encode_video_windows((window,))


def test_valid_fixture_builds_complete_immutable_context(tmp_path: Path) -> None:
    from vip_fvs.reference_admission import ServerReferenceRegistry, TrustedServerStartupContext
    from vip_fvs.local_semantic import CheckedSyntheticEG2Runtime
    from vip_fvs.video_reference_context import (
        SyntheticVideoReferenceBootstrapAuthority,
        load_synthetic_video_reference_context,
    )
    from vip_fvs.video_serving import VideoReferenceServingContext
    config, commitment = _fixture_config(tmp_path)
    context = load_synthetic_video_reference_context(
        _write(tmp_path, config),
        authority=SyntheticVideoReferenceBootstrapAuthority(commitment),
    )
    assert type(context) is VideoReferenceServingContext
    assert type(context.registry) is ServerReferenceRegistry
    assert type(context.runtime) is CheckedSyntheticEG2Runtime
    assert type(context.startup_context) is TrustedServerStartupContext
    assert context.startup_context.allow_video_reference is True
    assert context.startup_context.expected_registry_snapshot_sha256 == commitment
    assert context.video_build_spec is not None
    with pytest.raises((AttributeError, TypeError)):
        context.index_root = tmp_path / "changed"
    with pytest.raises(TypeError):
        context.video_build_spec.space["model_identity"] = "changed"


def test_registry_commitment_mismatch_rejects(tmp_path: Path) -> None:
    from vip_fvs.video_reference_context import SyntheticVideoReferenceBootstrapAuthority, load_synthetic_video_reference_context
    config, commitment = _fixture_config(tmp_path)
    config["entries"][0]["expected_sha256"] = "9" * 64  # type: ignore[index]
    with pytest.raises(ValueError, match="REFERENCE_REGISTRY_DIGEST_MISMATCH"):
        load_synthetic_video_reference_context(_write(tmp_path, config), authority=SyntheticVideoReferenceBootstrapAuthority(commitment))


def test_config_commitment_cannot_override_injected_authority(tmp_path: Path) -> None:
    from vip_fvs.video_reference_context import SyntheticVideoReferenceBootstrapAuthority, load_synthetic_video_reference_context
    config, commitment = _fixture_config(tmp_path)
    config["expected_registry_snapshot_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="REFERENCE_REGISTRY_COMMITMENT_MISMATCH"):
        load_synthetic_video_reference_context(_write(tmp_path, config), authority=SyntheticVideoReferenceBootstrapAuthority(commitment))


@pytest.mark.parametrize(("field", "value"), [
    ("modality", "IMAGE_REFERENCE"),
    ("lifecycle_state", "REVOKED"),
    ("authorization_scope", "UNTRUSTED"),
])
def test_entry_must_be_active_synthetic_video_fixture(tmp_path: Path, field: str, value: str) -> None:
    from vip_fvs.video_reference_context import SyntheticVideoReferenceBootstrapAuthority, load_synthetic_video_reference_context
    config, _ = _fixture_config(tmp_path)
    if field == "modality":
        # The closed schema does not accept client-selected modality.
        config["entries"][0]["modality"] = value  # type: ignore[index]
    else:
        config["entries"][0][field] = value  # type: ignore[index]
    with pytest.raises(ValueError):
        load_synthetic_video_reference_context(_write(tmp_path, config), authority=SyntheticVideoReferenceBootstrapAuthority(config["expected_registry_snapshot_sha256"]))


@pytest.mark.parametrize("field", ["video_generation_id", "video_revision_id", "video_space_id", "expected_runtime_implementation_id", "expected_profile_fingerprint"])
def test_target_and_runtime_bindings_are_checked(tmp_path: Path, field: str) -> None:
    from vip_fvs.video_reference_context import SyntheticVideoReferenceBootstrapAuthority, load_synthetic_video_reference_context
    config, commitment = _fixture_config(tmp_path)
    config["serving_context"][field] = "0" * 64  # type: ignore[index]
    with pytest.raises(ValueError):
        load_synthetic_video_reference_context(_write(tmp_path, config), authority=SyntheticVideoReferenceBootstrapAuthority(commitment))


def test_symlink_config_is_refused_before_read(tmp_path: Path) -> None:
    from vip_fvs.video_reference_context import SyntheticVideoReferenceBootstrapAuthority, load_synthetic_video_reference_context
    config, commitment = _fixture_config(tmp_path)
    real = _write(tmp_path, config, "real.json")
    link = tmp_path / "link.json"
    link.symlink_to(real)
    with pytest.raises(ValueError, match="VIDEO_REFERENCE_CONFIG_LINK_OR_TYPE_REFUSED"):
        load_synthetic_video_reference_context(link, authority=SyntheticVideoReferenceBootstrapAuthority(commitment))


def test_symlink_index_root_is_refused(tmp_path: Path) -> None:
    from vip_fvs.video_reference_context import SyntheticVideoReferenceBootstrapAuthority, load_synthetic_video_reference_context
    config, commitment = _fixture_config(tmp_path)
    target = tmp_path / "target"
    target.mkdir()
    link = tmp_path / "index-link"
    link.symlink_to(target, target_is_directory=True)
    config["serving_context"]["index_root"] = str(link)  # type: ignore[index]
    with pytest.raises(ValueError, match="INDEX_ROOT_SYMLINK_REFUSED"):
        load_synthetic_video_reference_context(_write(tmp_path, config), authority=SyntheticVideoReferenceBootstrapAuthority(commitment))

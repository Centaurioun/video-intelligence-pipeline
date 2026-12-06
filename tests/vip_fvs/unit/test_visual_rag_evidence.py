"""TDD unit tests for NT3-P2 WP-NT-3 authoritative lookup, trust boundaries, and image validation."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image
import pytest


def _png_bytes(color: tuple[int, int, int], size: tuple[int, int] = (16, 16)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, color=color).save(buf, format="PNG")
    return buf.getvalue()


def _unit_vec(seed: float = 1.0) -> np.ndarray:
    v = np.zeros((1, 768), dtype=np.float32)
    v[0, 0] = seed
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    return v


def _make_persisted_fixture(tmp_path: Path):
    from persistent_local_index.storage import (
        PersistedSample,
        append_source_segment,
        connect_db,
        open_or_create_generation,
    )
    from persistent_local_index.video_persistence import (
        AdmissionDecision as VideoAdmissionDecision,
        AdmissionTrustExpectation,
        VideoBuildSpec,
        append_video_window,
        begin_video_finalization,
        build_video_identity,
        open_video_revision,
        publish_video_admission,
        resume_video_finalization,
        temporal_binding_sha256,
        video_revision_paths,
    )
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt, ordered_video_window_fingerprint
    from vip_fvs.point_metadata_snapshot import LexicalScope, PointMetadataSnapshotRecord, stable_point_key
    from vip_fvs.visual_rag_contracts import (
        DisclosureScope,
        PointCandidateIdentity,
        RationalTimebase,
        ServerDisclosureContext,
        TrustedIndexContext,
        VideoWindowCandidateIdentity,
        build_signed_binding_manifest_payload,
        load_trusted_native_frame_binding_manifest,
    )

    tb = RationalTimebase(1, 1000)
    frames_dir = tmp_path / "artifacts"
    frames_dir.mkdir(parents=True, exist_ok=True)
    raw0 = _png_bytes((200, 10, 10), (16, 16))
    sha0 = hashlib.sha256(raw0).hexdigest()
    f0 = frames_dir / "f0.png"
    f0.write_bytes(raw0)

    src_sha = hashlib.sha256(b"synthetic-source-bytes").hexdigest()
    src_file = tmp_path / "synthetic.json"
    src_file.write_bytes(b"synthetic-source-bytes")

    # 1. Persist synthetic POINT generation
    pt_index_root = tmp_path / "point_index"
    pt_spec = {
        "schema_version": 1,
        "generation_id": "a" * 64,
        "space_id": "b" * 64,
        "space": {
            "schema_id": "vip07.point-space.v1",
            "representation_kind": "POINT",
            "dimension": 768,
            "dtype": "<f4",
            "normalization_tolerance": 1e-6,
        },
        "policy": {"schema_id": "vip07.point-policy.v1"},
        "d01_fingerprint": "4" * 64,
    }
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine, SemanticSpace

    pt_space = SemanticSpace(
        model_identity="test-eg2",
        frozen_revision="r1",
        weights_sha256="w" * 64,
        processor_digest="p" * 64,
        image_preprocessing_digest="i" * 64,
        text_preprocessing_contract="padding=max_length",
        embedding_dim=768,
        dtype="float32",
        normalization="l2",
    )
    pt_gen_spec = PersistentLocalSemanticIndexEngine().build_generation_spec(pt_space)
    pt_paths = open_or_create_generation(pt_index_root, pt_gen_spec)
    conn = connect_db(pt_paths)
    try:
        append_source_segment(
            pt_paths,
            conn,
            source_sha256=src_sha,
            source_metadata={
                "source_revision": "src-rev-1",
                "size_bytes": 22,
                "codec": "synthetic",
                "width": 16,
                "height": 16,
                "stream_index": 0,
                "timebase_num": 1,
                "timebase_den": 1000,
                "duration_seconds": 4.0,
            },
            samples=[PersistedSample(0, 1, 1000, 0.0, "00:00:00.000", f0)],
            normalized_vectors=_unit_vec(1.0),
            expected_dim=768,
            stream_index=0,
        )
    finally:
        conn.close()

    pt_scope = LexicalScope(
        generation_id=pt_gen_spec.generation_id,
        revision_id="src-rev-1",
        representation="POINT",
        semantic_space_id=pt_gen_spec.space_id,
        runtime_identity="test-rt",
    )
    pt_rec = PointMetadataSnapshotRecord(
        source_revision_id="src-rev-1",
        occurrence_id="occ-1",
        source_sample_pts=0,
        source_timebase_num=1,
        source_timebase_den=1000,
        selected_stream_index=0,
        occurrence_identity_state="VERIFIED",
        stream_attribution_state="VERIFIED",
        text="arabesque",
        provenance_ref="transcript:0000",
        source_digest=src_sha,
    )
    pt_key = stable_point_key(pt_rec.to_point_identity(pt_scope))

    # 2. Persist synthetic VIDEO_WINDOW generation
    w_frames = tuple(
        OrderedVideoFrame(f"f{i}", i * 1000, sha0, Image.new("RGB", (16, 16), (10, 10, 10)))
        for i in range(4)
    )
    win = OrderedVideoWindow(
        source_sha256=src_sha,
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=4000,
        timebase_num=1,
        timebase_den=1000,
        construction_id="ordered-window-v1",
        sampling_policy_id="ordered-4frame-v1",
        sampling_policy_version=1,
        frames=w_frames,
    )
    wf = ordered_video_window_fingerprint(win)
    tb_sha = temporal_binding_sha256(
        window_fingerprint=wf,
        occurrence_id="occ-1",
        source_revision_id="src-rev-1",
        source_sha256=src_sha,
        authorization_ref="auth-1",
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=4000,
        timebase_num=1,
        timebase_den=1000,
    )
    cov = [
        {
            "expected_ordinal": 0,
            "window_fingerprint": wf,
            "source_sha256": src_sha,
            "stream_index": 0,
            "start_pts": 0,
            "end_pts_exclusive": 4000,
            "timebase_num": 1,
            "timebase_den": 1000,
            "construction_id": "ordered-window-v1",
            "sampling_policy_id": "ordered-4frame-v1",
            "sampling_policy_version": 1,
            "occurrence_bindings": [
                {
                    "occurrence_id": "occ-1",
                    "source_revision_id": "src-rev-1",
                    "authorization_ref": "auth-1",
                    "temporal_binding_sha256": tb_sha,
                }
            ],
        }
    ]
    vd_spec = VideoBuildSpec(
        runtime_identity="f" * 64,
        space={
            "schema_id": "vip07.video-space.v1",
            "representation_kind": "VIDEO_WINDOW",
            "model_identity": "test-eg2",
            "processor_identity": "proc",
            "encoder_contract_id": "c1",
            "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
            "dimension": 768,
            "dtype": "<f4",
            "normalization_tolerance": 1e-6,
        },
        policy={
            "schema_id": "vip07.video-policy.v1",
            "window_construction_id": "ordered-window-v1",
            "sampling_policy_id": "ordered-4frame-v1",
            "sampling_policy_version": 1,
            "preprocessing_id": "prep-1",
            "stream_selection_policy_id": "stream-0",
            "source_time_policy_id": "pts-1",
        },
        declared_inventory=[
            {
                "inventory_ordinal": 0,
                "occurrence_id": "occ-1",
                "source_revision_id": "src-rev-1",
                "source_sha256": src_sha,
                "authorization_ref": "auth-1",
            }
        ],
        expected_coverage=cov,
        qualification_mode="SYNTHETIC",
    )
    vd_id = build_video_identity(vd_spec)
    vd_index_root = tmp_path / "video_index"
    vd_paths = video_revision_paths(vd_index_root, vd_id.video_generation_id, vd_id.video_revision_id)
    proc_rec = ProcessorReceipt(
        window_fingerprint=wf,
        frame_ids=tuple(f"f{i}" for i in range(4)),
        decoded_input_sha256s=(sha0, sha0, sha0, sha0),
        retained_frame_count=4,
        output_frame_ids=tuple(f"f{i}" for i in range(4)),
        evidence_scope="preflight",
        processor_tensor_sha256=None,
        model_consumed_tensor_sha256=None,
    )
    with open_video_revision(vd_paths, vd_id, create=True) as store:
        append_video_window(store, win, proc_rec, cov[0]["occurrence_bindings"], _unit_vec(1.0)[0])
        begin_video_finalization(store)
    vd_seal = resume_video_finalization(vd_paths, vd_id)
    from persistent_local_index.video_persistence import (
        _admission_receipt_sha256,
        _domain_sha,
        canonical_json_bytes,
    )
    expected_adm_receipt = {
        "schema_id": "vip07.video-admission-receipt.v1",
        "generation_id": vd_seal["generation_id"],
        "revision_id": vd_seal["revision_id"],
        "seal_receipt_sha256": _domain_sha(b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00", canonical_json_bytes(dict(vd_seal))),
        "immutable_manifest_sha256": vd_seal["immutable_manifest_sha256"],
        "logical_records_sha256": vd_seal["logical_records_sha256"],
        "coverage_state": vd_seal["coverage_state"],
        "decision": "ADMITTED",
        "trusted_authorization_ref": "auth-1",
    }
    adm_sha = _admission_receipt_sha256(expected_adm_receipt)
    publish_video_admission(
        vd_paths,
        vd_seal,
        VideoAdmissionDecision(decision="ADMITTED", trusted_authorization_ref="auth-1"),
        AdmissionTrustExpectation(vd_id.video_generation_id, vd_id.video_revision_id, adm_sha, expected_qualification_mode="SYNTHETIC"),
    )

    # 3. Trusted native frame binding manifest for POINT & VIDEO_WINDOW
    body = {
        "schema_id": "vip07.native-pts-frame-binding-manifest.v1",
        "generation_id": pt_gen_spec.generation_id,
        "source_revision_id": "src-rev-1",
        "source_sha256": src_sha,
        "coordinate_domain": "SYNTHETIC_PTS",
        "bindings": [
            {
                "binding_id": "bind-0",
                "source_revision_id": "src-rev-1",
                "source_sha256": src_sha,
                "stream_index": 0,
                "sample_pts": 0,
                "timebase_num": 1,
                "timebase_den": 1000,
                "coordinate_domain": "SYNTHETIC_PTS",
                "artifact_sha256": sha0,
                "relative_path": "f0.png",
                "mime_type": "image/png",
                "width": 16,
                "height": 16,
                "configuration_digest": "3" * 64,
            }
        ],
    }
    doc, m_sha = build_signed_binding_manifest_payload(body)
    mpath = frames_dir / "manifest.json"
    mpath.write_text(json.dumps(doc), encoding="utf-8")
    manifest = load_trusted_native_frame_binding_manifest(mpath, allowed_root=frames_dir, expected_manifest_sha256=m_sha)

    index_ctx = TrustedIndexContext(
        point_index_root=pt_index_root,
        point_generation_id=pt_gen_spec.generation_id,
        point_semantic_space_id=pt_gen_spec.space_id,
        point_metadata_records={pt_key: pt_rec},
        video_index_root=vd_index_root,
        video_generation_id=vd_id.video_generation_id,
        video_revision_id=vd_id.video_revision_id,
        video_admission_receipt_sha256=adm_sha,
        video_expected_mode="SYNTHETIC",
    )
    pt = PointCandidateIdentity(
        generation_id=pt_gen_spec.generation_id,
        semantic_space_id=pt_gen_spec.space_id,
        point_key=pt_key,
        source_revision_id="src-rev-1",
        source_sha256=src_sha,
        occurrence_id="occ-1",
        selected_stream_index=0,
        source_sample_pts=0,
        timebase=tb,
        coordinate_domain="SYNTHETIC_PTS",
    )
    vw = VideoWindowCandidateIdentity(
        generation_id=vd_id.video_generation_id,
        revision_id=vd_id.video_revision_id,
        video_space_id=vd_id.video_space_id,
        profile_fingerprint=vd_spec.runtime_identity,
        window_fingerprint=wf,
        source_sha256=src_sha,
        selected_stream_index=0,
        start_pts=0,
        end_pts_exclusive=4000,
        timebase=tb,
        occurrence_id="occ-1",
        coordinate_domain="SYNTHETIC_PTS",
    )
    disclosure = ServerDisclosureContext(
        scope=DisclosureScope.SYNTHETIC_LOCAL_TEST_CLIENT,
        authorized_synthetic_only=True,
        authorized_generation_ids=frozenset({pt_gen_spec.generation_id, vd_id.video_generation_id}),
        authorized_artifact_root=frames_dir,
    )
    return frames_dir, manifest, index_ctx, pt, vw, disclosure, raw0, sha0


def test_r62_persisted_lookup_nonexistent_stale_and_provenance(tmp_path):
    from vip_fvs.visual_rag_contracts import (
        DisclosureScope,
        PointCandidateIdentity,
        RationalTimebase,
        ServerDisclosureContext,
        VisualEvidenceRequest,
        build_signed_binding_manifest_payload,
        load_trusted_native_frame_binding_manifest,
    )
    from vip_fvs.visual_rag_evidence import inspect_visual_evidence

    frames_dir, manifest, index_ctx, pt, vw, disclosure, raw0, sha0 = _make_persisted_fixture(tmp_path)

    # R62-01 / R62-04: Persisted POINT lookup without session history -> candidate_existence=MEASURED, retrieval_history=NOT_OBSERVED
    bundle, imgs = inspect_visual_evidence(
        VisualEvidenceRequest(candidates=(pt,), include_images=True, client_supplied_rank=1, client_supplied_score=0.99),
        index_context=index_ctx,
        artifact_root=frames_dir,
        binding_manifest=manifest,
        disclosure=disclosure,
        session_retrieval_history=None,
    )
    assert imgs == (raw0,)
    item = bundle["items"][0]
    assert item["candidate_existence"]["evidence_class"] == "MEASURED"
    assert item["candidate_existence"]["index_admitted"] is True
    assert item["retrieval_evidence"]["evidence_class"] is None
    assert item["retrieval_evidence"]["retrieval_history_status"] == "NOT_OBSERVED"
    assert item["retrieval_evidence"]["rank"] is None
    assert item["grounding_constraints"]["can_claim_retrieval_match"] is False
    assert bundle["budget"]["delivered_frames"] == 1
    assert bundle["budget"]["observed_metadata_bytes"] == len(json.dumps(bundle, sort_keys=True, separators=(",", ":")).encode("utf-8"))

    # R62-01 / R62-03: Persisted VIDEO_WINDOW lookup keeps index revision distinct from source_revision_id
    vd_bundle, _ = inspect_visual_evidence(
        VisualEvidenceRequest(candidates=(vw,), include_images=False),
        index_context=index_ctx,
        artifact_root=frames_dir,
        binding_manifest=None,
        disclosure=disclosure,
    )
    vd_attr = vd_bundle["items"][0]["source_attribution"]
    assert vd_attr["index_revision_id"] == vw.revision_id
    assert vd_attr["source_revision_id"] == "src-rev-1"
    assert vd_attr["index_revision_id"] != vd_attr["source_revision_id"]

    # R62-02: Nonexistent POINT candidate refused before artifact access
    bad_pt = PointCandidateIdentity(
        generation_id=pt.generation_id,
        semantic_space_id=pt.semantic_space_id,
        point_key="pk-nonexistent",
        source_revision_id="src-rev-1",
        source_sha256=pt.source_sha256,
        occurrence_id="occ-1",
        selected_stream_index=0,
        source_sample_pts=0,
        timebase=RationalTimebase(1, 1000),
        coordinate_domain="SYNTHETIC_PTS",
    )
    with pytest.raises(ValueError, match="CANDIDATE_IDENTITY_UNVERIFIED"):
        inspect_visual_evidence(
            VisualEvidenceRequest(candidates=(bad_pt,), include_images=True),
            index_context=index_ctx,
            artifact_root=frames_dir,
            binding_manifest=manifest,
            disclosure=disclosure,
        )

    # F62-02: Stale-generation binding manifest rejected
    stale_doc, stale_sha = build_signed_binding_manifest_payload(
        {
            "schema_id": "vip07.native-pts-frame-binding-manifest.v1",
            "generation_id": "9" * 64,
            "source_revision_id": "src-rev-1",
            "source_sha256": pt.source_sha256,
            "coordinate_domain": "SYNTHETIC_PTS",
            "bindings": [],
        }
    )
    stale_path = frames_dir / "stale_manifest.json"
    stale_path.write_text(json.dumps(stale_doc), encoding="utf-8")
    stale_manifest = load_trusted_native_frame_binding_manifest(stale_path, allowed_root=frames_dir, expected_manifest_sha256=stale_sha)
    b_stale, imgs_stale = inspect_visual_evidence(
        VisualEvidenceRequest(candidates=(pt,), include_images=True),
        index_context=index_ctx,
        artifact_root=frames_dir,
        binding_manifest=stale_manifest,
        disclosure=disclosure,
    )
    assert imgs_stale == ()
    assert b_stale["items"][0]["visual_artifacts"][0]["availability"] == "UNAVAILABLE"

    # R62-05: Disclosure bound to trusted generation & artifact root
    wrong_disc = ServerDisclosureContext(
        scope=DisclosureScope.SYNTHETIC_LOCAL_TEST_CLIENT,
        authorized_synthetic_only=True,
        authorized_generation_ids=frozenset({"f" * 64}),
        authorized_artifact_root=frames_dir,
    )
    with pytest.raises(PermissionError, match="DISCLOSURE_NOT_AUTHORIZED"):
        inspect_visual_evidence(
            VisualEvidenceRequest(candidates=(pt,), include_images=True),
            index_context=index_ctx,
            artifact_root=frames_dir,
            binding_manifest=manifest,
            disclosure=wrong_disc,
        )


def test_r62_image_format_dimensions_symlink_and_budgets(tmp_path):
    from vip_fvs.visual_rag_contracts import VisualEvidenceRequest, VisualRagBudget
    from vip_fvs.visual_rag_evidence import inspect_visual_evidence

    frames_dir, manifest, index_ctx, pt, _vw, disclosure, _raw0, _sha0 = _make_persisted_fixture(tmp_path)

    # R62-08: Wrong image dimensions (32x32 instead of declared 16x16) with valid sha256 fails closed
    wrong_dim = _png_bytes((200, 10, 10), (32, 32))
    wrong_sha = hashlib.sha256(wrong_dim).hexdigest()
    (frames_dir / "f0.png").write_bytes(wrong_dim)
    from vip_fvs.visual_rag_contracts import build_signed_binding_manifest_payload, load_trusted_native_frame_binding_manifest
    doc2, sha2 = build_signed_binding_manifest_payload(
        {
            "schema_id": "vip07.native-pts-frame-binding-manifest.v1",
            "generation_id": pt.generation_id,
            "source_revision_id": "src-rev-1",
            "source_sha256": pt.source_sha256,
            "coordinate_domain": "SYNTHETIC_PTS",
            "bindings": [
                {
                    "binding_id": "bind-0",
                    "source_revision_id": "src-rev-1",
                    "source_sha256": pt.source_sha256,
                    "stream_index": 0,
                    "sample_pts": 0,
                    "timebase_num": 1,
                    "timebase_den": 1000,
                    "coordinate_domain": "SYNTHETIC_PTS",
                    "artifact_sha256": wrong_sha,
                    "relative_path": "f0.png",
                    "mime_type": "image/png",
                    "width": 16,
                    "height": 16,
                    "configuration_digest": "3" * 64,
                }
            ],
        }
    )
    m2 = frames_dir / "m2.json"
    m2.write_text(json.dumps(doc2), encoding="utf-8")
    manifest2 = load_trusted_native_frame_binding_manifest(m2, allowed_root=frames_dir, expected_manifest_sha256=sha2)
    with pytest.raises(ValueError, match="VISUAL_EVIDENCE_IMAGE_MISMATCH"):
        inspect_visual_evidence(
            VisualEvidenceRequest(candidates=(pt,), include_images=True),
            index_context=index_ctx,
            artifact_root=frames_dir,
            binding_manifest=manifest2,
            disclosure=disclosure,
        )

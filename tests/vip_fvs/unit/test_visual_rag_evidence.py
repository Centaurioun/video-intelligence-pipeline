"""TDD unit tests for NT3-P2 canonical POINT/VIDEO_WINDOW admission, trust boundaries, and delivery (R63-01..R63-10)."""
from __future__ import annotations

import hashlib
import io
import json
import os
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


def _make_canonical_persisted_fixture(tmp_path: Path):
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
        _admission_receipt_sha256,
        _domain_sha,
        append_video_window,
        begin_video_finalization,
        build_video_identity,
        canonical_json_bytes,
        open_video_revision,
        publish_video_admission,
        resume_video_finalization,
        temporal_binding_sha256,
        video_revision_paths,
    )
    from vip_fvs.eg2_runtime import OrderedVideoFrame, OrderedVideoWindow, ProcessorReceipt, ordered_video_window_fingerprint
    from vip_fvs.multi_source_index import _manifest_binding, _persist_manifest_binding
    from vip_fvs.point_metadata_snapshot import (
        LexicalScope,
        PointMetadataSnapshotRecord,
        build_point_metadata_snapshot,
        stable_point_key,
    )
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine, SemanticSpace
    from vip_fvs.source_adapter import (
        MultiSourceManifest,
        SourceManifestEntry,
        _canonical_manifest_bytes,
        _manifest_body,
        save_multi_source_manifest,
    )
    from gate0.inventory import ProbeEvidence, SourceOccurrence, build_inventory, opaque_id
    from gate0.policy import PolicyDecision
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

    raw1 = _png_bytes((10, 200, 10), (16, 16))
    sha1 = hashlib.sha256(raw1).hexdigest()
    f1 = frames_dir / "f1.png"
    f1.write_bytes(raw1)

    src_bytes = b"synthetic-source-bytes"
    src_sha = hashlib.sha256(src_bytes).hexdigest()
    src_file = tmp_path / "synthetic.json"
    src_file.write_bytes(src_bytes)

    # 1. Canonical MultiSourceManifest + source_manifest.json
    auth = PolicyDecision(
        "policy-nt3", ("src-rev-1",), "DISCOVER", "SYNTHETIC",
        ("source_manifest", "discovery_authorization"), "LOCAL_ONLY", "LOCAL",
        "2030-01-01T00:00:00Z", None, "e" * 64, "ALLOW", True,
    )
    inventory = build_inventory(
        (SourceOccurrence("occ-1", "src-rev-1", "content-1", src_file),),
        {"src-rev-1": ProbeEvidence({"streams": [{"index": 0, "codec_type": "video"}]}, (1, 1000))},
        auth,
        now="2026-12-01T00:00:00Z",
    )
    sm_doc = {"records": list(inventory.source_records), "revision_ids": ["src-rev-1"]}
    sm_bytes = _canonical_manifest_bytes(sm_doc)
    sm_digest = hashlib.sha256(sm_bytes).hexdigest()
    source_manifest_path = tmp_path / "source_manifest.json"
    source_manifest_path.write_bytes(sm_bytes)
    sm_artifact_id = opaque_id("artifact", {"type": "source_manifest.json", "digest": sm_digest})

    entry = SourceManifestEntry(
        "src-rev-1", "content-1", src_file, src_sha, 0, "unique_probe",
        inventory.inventory_digest, auth.policy_decision_id, "PRESERVED", sm_artifact_id, sm_digest,
        "occ-1", "VERIFIED",
    )
    manifest_digest = hashlib.sha256(_canonical_manifest_bytes(_manifest_body((entry,)))).hexdigest()
    pt_manifest = MultiSourceManifest((entry,), manifest_digest)
    save_multi_source_manifest(pt_manifest, tmp_path / "manifest.json")

    # 2. Persist synthetic POINT generation + source_locations + manifest binding + PointMetadataSnapshot
    pt_index_root = tmp_path / "point_index"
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
                "size_bytes": len(src_bytes),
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
        with conn:
            conn.execute(
                "INSERT INTO source_locations (path, source_sha256, last_observed_size, last_observed_mtime_ns, last_observed_at) VALUES (?, ?, ?, ?, ?)",
                (str(src_file), src_sha, len(src_bytes), src_file.stat().st_mtime_ns, "2026-12-01T00:00:00Z"),
            )
    finally:
        conn.close()
    _persist_manifest_binding(pt_index_root, _manifest_binding(pt_manifest, pt_gen_spec.generation_id, pt_gen_spec.space_id))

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
    pt_snapshot = build_point_metadata_snapshot(
        pt_scope,
        (pt_rec,),
        manifest_digest=pt_manifest.manifest_digest,
        expected_attestation_sha256=None,
    )
    pt_key = stable_point_key(pt_rec.to_point_identity(pt_scope))

    # 3. Persist synthetic VIDEO_WINDOW generation with consistent deterministic frame inventory (F65-03)
    raw2 = _png_bytes((10, 10, 200), (16, 16))
    sha2 = hashlib.sha256(raw2).hexdigest()
    raw3 = _png_bytes((200, 200, 10), (16, 16))
    sha3 = hashlib.sha256(raw3).hexdigest()
    frame_inventory = (
        (raw0, sha0),
        (raw1, sha1),
        (raw2, sha2),
        (raw3, sha3),
    )
    w_frames = tuple(
        OrderedVideoFrame(f"f{i}", i * 1000, f_sha, Image.open(io.BytesIO(f_raw)).convert("RGB"))
        for i, (f_raw, f_sha) in enumerate(frame_inventory)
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
        decoded_input_sha256s=(sha0, sha1, sha2, sha3),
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

    # 4. Separate generation-committed binding manifests for POINT and VIDEO_WINDOW
    pt_doc, pt_m_sha = build_signed_binding_manifest_payload(
        {
            "schema_id": "vip07.native-pts-frame-binding-manifest.v1",
            "generation_id": pt_gen_spec.generation_id,
            "source_revision_id": "src-rev-1",
            "source_sha256": src_sha,
            "coordinate_domain": "SYNTHETIC_PTS",
            "bindings": [
                {
                    "binding_id": "bind-pt-0",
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
    )
    pt_mpath = frames_dir / "pt_manifest.json"
    pt_mpath.write_text(json.dumps(pt_doc), encoding="utf-8")
    pt_bmanifest = load_trusted_native_frame_binding_manifest(pt_mpath, allowed_root=frames_dir, expected_manifest_sha256=pt_m_sha)

    vd_doc, vd_m_sha = build_signed_binding_manifest_payload(
        {
            "schema_id": "vip07.native-pts-frame-binding-manifest.v1",
            "generation_id": vd_id.video_generation_id,
            "source_revision_id": "src-rev-1",
            "source_sha256": src_sha,
            "coordinate_domain": "SYNTHETIC_PTS",
            "bindings": [
                {
                    "binding_id": "bind-vd-1000",
                    "source_revision_id": "src-rev-1",
                    "source_sha256": src_sha,
                    "stream_index": 0,
                    "sample_pts": 1000,
                    "timebase_num": 1,
                    "timebase_den": 1000,
                    "coordinate_domain": "SYNTHETIC_PTS",
                    "artifact_sha256": sha1,
                    "relative_path": "f1.png",
                    "mime_type": "image/png",
                    "width": 16,
                    "height": 16,
                    "configuration_digest": "3" * 64,
                },
                {
                    "binding_id": "bind-vd-4000-end",
                    "source_revision_id": "src-rev-1",
                    "source_sha256": src_sha,
                    "stream_index": 0,
                    "sample_pts": 4000,  # end_pts_exclusive -> must be excluded!
                    "timebase_num": 1,
                    "timebase_den": 1000,
                    "coordinate_domain": "SYNTHETIC_PTS",
                    "artifact_sha256": sha0,
                    "relative_path": "f0.png",
                    "mime_type": "image/png",
                    "width": 16,
                    "height": 16,
                    "configuration_digest": "3" * 64,
                },
            ],
        }
    )
    vd_mpath = frames_dir / "vd_manifest.json"
    vd_mpath.write_text(json.dumps(vd_doc), encoding="utf-8")
    vd_bmanifest = load_trusted_native_frame_binding_manifest(vd_mpath, allowed_root=frames_dir, expected_manifest_sha256=vd_m_sha)

    index_ctx = TrustedIndexContext(
        point_index_root=pt_index_root,
        point_generation_spec=pt_gen_spec,
        point_manifest=pt_manifest,
        point_metadata_snapshot=pt_snapshot,
        expected_point_snapshot_sha256=pt_snapshot.snapshot_digest,
        point_source_manifest_paths=(source_manifest_path,),
        allowed_inventory_root=tmp_path,
        video_index_root=vd_index_root,
        video_generation_id=vd_id.video_generation_id,
        video_revision_id=vd_id.video_revision_id,
        video_admission_receipt_sha256=adm_sha,
        video_expected_mode="SYNTHETIC",
        trusted_coordinate_domain="SYNTHETIC_PTS",
        point_runtime_identity=pt_scope.runtime_identity,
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
    return frames_dir, pt_bmanifest, vd_bmanifest, index_ctx, pt, vw, disclosure, raw0, sha0, raw1, sha1


def test_r63_01_02_point_canonical_snapshot_and_tamper_refused(tmp_path):
    from vip_fvs.visual_rag_contracts import TrustedIndexContext, VisualEvidenceRequest
    from vip_fvs.visual_rag_evidence import inspect_visual_evidence

    frames_dir, pt_bm, _vd_bm, index_ctx, pt, _vw, disclosure, raw0, _sha0, _raw1, _sha1 = _make_canonical_persisted_fixture(tmp_path)

    # R63-01: Canonical POINT verification succeeds
    bundle, imgs = inspect_visual_evidence(
        VisualEvidenceRequest(candidates=(pt,), include_images=True),
        index_context=index_ctx,
        artifact_root=frames_dir,
        binding_manifest=pt_bm,
        disclosure=disclosure,
    )
    assert imgs == (raw0,)
    assert bundle["items"][0]["candidate_existence"]["evidence_class"] == "MEASURED"

    # R63-02: Tampered POINT snapshot commitment refused
    bad_ctx = TrustedIndexContext(
        **{**index_ctx.__dict__, "expected_point_snapshot_sha256": "0" * 64}
    )
    with pytest.raises(ValueError, match="POINT_METADATA_SNAPSHOT_DIGEST_MISMATCH"):
        inspect_visual_evidence(
            VisualEvidenceRequest(candidates=(pt,), include_images=True),
            index_context=bad_ctx,
            artifact_root=frames_dir,
            binding_manifest=pt_bm,
            disclosure=disclosure,
        )


def test_r63_03_video_window_runtime_identity_mismatch_refused(tmp_path):
    from vip_fvs.visual_rag_contracts import VideoWindowCandidateIdentity, VisualEvidenceRequest
    from vip_fvs.visual_rag_evidence import inspect_visual_evidence

    frames_dir, _pt_bm, vd_bm, index_ctx, _pt, vw, disclosure, _raw0, _sha0, _raw1, _sha1 = _make_canonical_persisted_fixture(tmp_path)
    bad_vw = VideoWindowCandidateIdentity(**{**vw.__dict__, "profile_fingerprint": "9" * 64})
    with pytest.raises(ValueError, match="CANDIDATE_IDENTITY_UNVERIFIED"):
        inspect_visual_evidence(
            VisualEvidenceRequest(candidates=(bad_vw,), include_images=True),
            index_context=index_ctx,
            artifact_root=frames_dir,
            binding_manifest=vd_bm,
            disclosure=disclosure,
        )


def test_r63_04_05_server_coordinate_domain_and_complete_provenance_scoping(tmp_path):
    from vip_fvs.visual_rag_contracts import TrustedIndexContext, VideoWindowCandidateIdentity, VisualEvidenceRequest
    from vip_fvs.visual_rag_evidence import inspect_visual_evidence

    frames_dir, _pt_bm, vd_bm, index_ctx, _pt, vw, disclosure, _raw0, _sha0, _raw1, _sha1 = _make_canonical_persisted_fixture(tmp_path)

    # R63-04: Server-owned trusted_coordinate_domain=SOURCE_PTS rejects synthetic disclosure even if caller sent SYNTHETIC_PTS
    non_synth_ctx = TrustedIndexContext(**{**index_ctx.__dict__, "trusted_coordinate_domain": "SOURCE_PTS"})
    with pytest.raises(ValueError, match="VISUAL_EVIDENCE_COORDINATE_DOMAIN_MISMATCH"):
        inspect_visual_evidence(
            VisualEvidenceRequest(candidates=(vw,), include_images=True),
            index_context=non_synth_ctx,
            artifact_root=frames_dir,
            binding_manifest=vd_bm,
            disclosure=disclosure,
        )

    # R63-05: Historical retrieval provenance requires complete candidate identity (including revision_id + profile_fingerprint)
    mismatched_hist = {
        vw.window_fingerprint: {
            "generation_id": vw.generation_id,
            "index_revision_id": vw.revision_id,
            "video_space_id": vw.video_space_id,
            "profile_fingerprint": "0" * 64,  # wrong profile_fingerprint!
            "source_revision_id": "src-rev-1",
            "occurrence_id": "occ-1",
            "original_query": "arabesque",
            "rank": 1,
            "rrf_score": 0.016,
        }
    }
    b_unmatched, _ = inspect_visual_evidence(
        VisualEvidenceRequest(candidates=(vw,), include_images=False),
        index_context=index_ctx,
        artifact_root=frames_dir,
        binding_manifest=None,
        disclosure=disclosure,
        session_retrieval_history=mismatched_hist,
    )
    assert b_unmatched["items"][0]["retrieval_evidence"]["retrieval_history_status"] == "NOT_OBSERVED"
    assert b_unmatched["items"][0]["grounding_constraints"]["can_claim_retrieval_match"] is False


def test_r63_06_raw_and_base64_budgets_enforced_before_file_read(tmp_path, monkeypatch):
    from vip_fvs.visual_rag_contracts import VisualEvidenceRequest, VisualRagBudget
    from vip_fvs.visual_rag_evidence import inspect_visual_evidence

    frames_dir, pt_bm, _vd_bm, index_ctx, pt, _vw, disclosure, raw0, _sha0, _raw1, _sha1 = _make_canonical_persisted_fixture(tmp_path)

    target_fds: set[int] = set()
    read_target_calls: list[int] = []
    orig_open = os.open
    orig_read = os.read

    def _spy_open(path, flags, *args, **kwargs):
        fd = orig_open(path, flags, *args, **kwargs)
        if str(path) == "f0.png":
            target_fds.add(fd)
        return fd

    def _spy_read(fd: int, n: int) -> bytes:
        if fd in target_fds:
            read_target_calls.append(n)
        return orig_read(fd, n)

    monkeypatch.setattr(os, "open", _spy_open)
    monkeypatch.setattr(os, "read", _spy_read)
    # raw0 is 92 bytes -> base64 is 124 bytes. Allow raw=200 but cap base64=100 -> must fail BEFORE os.read on f0.png!
    with pytest.raises(ValueError, match="VISUAL_RAG_BUDGET_EXCEEDED"):
        inspect_visual_evidence(
            VisualEvidenceRequest(candidates=(pt,), include_images=True),
            index_context=index_ctx,
            artifact_root=frames_dir,
            binding_manifest=pt_bm,
            disclosure=disclosure,
            budget=VisualRagBudget(max_total_raw_bytes=200, max_total_base64_bytes=100),
        )
    assert len(target_fds) == 1
    assert read_target_calls == []


def test_r63_07_08_positive_video_window_and_mixed_point_video_delivery(tmp_path):
    from vip_fvs.visual_rag_contracts import VisualEvidenceRequest
    from vip_fvs.visual_rag_evidence import inspect_visual_evidence

    frames_dir, pt_bm, vd_bm, index_ctx, pt, vw, disclosure, raw0, sha0, raw1, sha1 = _make_canonical_persisted_fixture(tmp_path)

    # R63-07 & R63-08: Mixed POINT + VIDEO_WINDOW request delivers both, excludes end_pts_exclusive=4000, separates revisions
    bundle, imgs = inspect_visual_evidence(
        VisualEvidenceRequest(candidates=(pt, vw), include_images=True),
        index_context=index_ctx,
        artifact_root=frames_dir,
        binding_manifest=(pt_bm, vd_bm),
        disclosure=disclosure,
    )
    assert imgs == (raw0, raw1)
    assert bundle["budget"]["observed_candidates"] == 2
    assert bundle["budget"]["delivered_frames"] == 2
    vd_item = bundle["items"][1]
    assert vd_item["candidate_type"] == "VIDEO_WINDOW"
    assert vd_item["source_attribution"]["index_revision_id"] == vw.revision_id
    assert vd_item["source_attribution"]["source_revision_id"] == "src-rev-1"
    assert len(vd_item["visual_artifacts"]) == 1  # pts=4000 excluded, only pts=1000 included!
    assert vd_item["visual_artifacts"][0]["sample_pts"] == 1000
    assert vd_item["visual_artifacts"][0]["artifact_sha256"] == sha1
    assert vd_item["visual_artifacts"][0]["width"] == 16


def test_r63_09_multiframe_image_container_refused(tmp_path):
    from vip_fvs.visual_rag_contracts import VisualEvidenceRequest, build_signed_binding_manifest_payload, load_trusted_native_frame_binding_manifest
    from vip_fvs.visual_rag_evidence import inspect_visual_evidence

    frames_dir, _pt_bm, _vd_bm, index_ctx, pt, _vw, disclosure, _raw0, _sha0, _raw1, _sha1 = _make_canonical_persisted_fixture(tmp_path)

    # Build a 2-frame animated GIF claiming to be a single frame
    gif_buf = io.BytesIO()
    f_a = Image.new("RGB", (16, 16), (255, 0, 0))
    f_b = Image.new("RGB", (16, 16), (0, 255, 0))
    f_a.save(gif_buf, format="GIF", save_all=True, append_images=[f_b], duration=100, loop=0)
    gif_bytes = gif_buf.getvalue()
    gif_sha = hashlib.sha256(gif_bytes).hexdigest()
    (frames_dir / "anim.gif").write_bytes(gif_bytes)

    doc, msha = build_signed_binding_manifest_payload(
        {
            "schema_id": "vip07.native-pts-frame-binding-manifest.v1",
            "generation_id": pt.generation_id,
            "source_revision_id": "src-rev-1",
            "source_sha256": pt.source_sha256,
            "coordinate_domain": "SYNTHETIC_PTS",
            "bindings": [
                {
                    "binding_id": "bind-gif",
                    "source_revision_id": "src-rev-1",
                    "source_sha256": pt.source_sha256,
                    "stream_index": 0,
                    "sample_pts": 0,
                    "timebase_num": 1,
                    "timebase_den": 1000,
                    "coordinate_domain": "SYNTHETIC_PTS",
                    "artifact_sha256": gif_sha,
                    "relative_path": "anim.gif",
                    "mime_type": "image/gif",
                    "width": 16,
                    "height": 16,
                    "configuration_digest": "3" * 64,
                }
            ],
        }
    )
    mpath = frames_dir / "gif_manifest.json"
    mpath.write_text(json.dumps(doc), encoding="utf-8")
    gif_bm = load_trusted_native_frame_binding_manifest(mpath, allowed_root=frames_dir, expected_manifest_sha256=msha)

    with pytest.raises(ValueError, match="VISUAL_EVIDENCE_MULTIFRAME_REFUSED"):
        inspect_visual_evidence(
            VisualEvidenceRequest(candidates=(pt,), include_images=True),
            index_context=index_ctx,
            artifact_root=frames_dir,
            binding_manifest=gif_bm,
            disclosure=disclosure,
        )

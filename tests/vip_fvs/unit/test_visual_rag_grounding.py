"""TDD unit tests for NT3-P4 visual RAG grounding, abstention, and 10 restored regression challenges (I64-03)."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from tests.vip_fvs.unit.test_visual_rag_evidence import (
    _make_canonical_persisted_fixture,
    _png_bytes,
)


def _serialize_binding_manifest(bm) -> dict:
    from vip_fvs.visual_rag_contracts import build_signed_binding_manifest_payload

    body = {
        "schema_id": bm.schema_id,
        "generation_id": bm.generation_id,
        "source_revision_id": bm.source_revision_id,
        "source_sha256": bm.source_sha256,
        "coordinate_domain": bm.coordinate_domain,
        "bindings": [
            {
                "binding_id": b.binding_id,
                "source_revision_id": b.source_revision_id,
                "source_sha256": b.source_sha256,
                "stream_index": b.stream_index,
                "sample_pts": b.sample_pts,
                "timebase_num": b.timebase.num,
                "timebase_den": b.timebase.den,
                "coordinate_domain": b.coordinate_domain,
                "artifact_sha256": b.artifact_sha256,
                "relative_path": b.relative_path,
                "mime_type": b.mime_type,
                "width": b.width,
                "height": b.height,
                "configuration_digest": b.configuration_digest,
            }
            for b in bm.bindings
        ],
    }
    payload, _sha = build_signed_binding_manifest_payload(body)
    return payload


def _write_server_config(
    tmp_path: Path,
    fix_tuple: tuple,
    *,
    allow_image_bytes: bool = True,
    authorized_generation_ids: list[str] | None = None,
    authorized_artifact_root: str | None = None,
    expected_manifest_sha: str | None = None,
) -> Path:
    frames_dir, pt_bm, vd_bm, index_ctx, pt_cand, vd_cand, _disc, _raw0, _sha0, _raw1, _sha1 = fix_tuple

    pt_bm_path = tmp_path / "pt_binding_manifest.json"
    pt_bm_payload = _serialize_binding_manifest(pt_bm)
    pt_bm_path.write_text(json.dumps(pt_bm_payload), encoding="utf-8")

    vd_bm_path = tmp_path / "vd_binding_manifest.json"
    vd_bm_payload = _serialize_binding_manifest(vd_bm)
    vd_bm_path.write_text(json.dumps(vd_bm_payload), encoding="utf-8")

    import dataclasses
    pt_snap_path = tmp_path / "point_snapshot.json"
    snap = index_ctx.point_metadata_snapshot
    pt_snap_payload = {
        "schema_id": snap.schema_id,
        "scope": {
            "generation_id": snap.scope.generation_id,
            "revision_id": snap.scope.revision_id,
            "representation": snap.scope.representation,
            "semantic_space_id": snap.scope.semantic_space_id,
            "runtime_identity": snap.scope.runtime_identity,
        },
        "manifest_digest": snap.manifest_digest,
        "expected_attestation_sha256": snap.expected_attestation_sha256,
        "records": [dataclasses.asdict(r) for r in snap.records],
        "snapshot_digest": snap.snapshot_digest,
        "synthetic_qualification": snap.synthetic_qualification,
    }
    pt_snap_path.write_text(json.dumps(pt_snap_payload), encoding="utf-8")

    from vip_fvs.source_adapter import save_multi_source_manifest

    pt_multi_manifest_path = tmp_path / "multi_source_manifest.json"
    save_multi_source_manifest(index_ctx.point_manifest, pt_multi_manifest_path)

    pt_space = index_ctx.point_generation_spec.space
    cfg = {
        "disclosure": {
            "scope": "SYNTHETIC_LOCAL_TEST_CLIENT" if allow_image_bytes else "METADATA_ONLY",
            "authorized_synthetic_only": allow_image_bytes,
            "authorized_generation_ids": authorized_generation_ids
            if authorized_generation_ids is not None
            else [pt_cand.generation_id, vd_cand.generation_id],
            "authorized_artifact_root": authorized_artifact_root
            if authorized_artifact_root is not None
            else str(frames_dir),
        },
        "artifact_root": str(frames_dir),
        "binding_manifests": [
            {
                "path": str(pt_bm_path),
                "expected_sha256": expected_manifest_sha or pt_bm.manifest_sha256,
                "allowed_root": str(tmp_path),
            },
            {
                "path": str(vd_bm_path),
                "expected_sha256": vd_bm.manifest_sha256,
                "allowed_root": str(tmp_path),
            },
        ],
        "point_index": {
            "index_root": str(index_ctx.point_index_root),
            "manifest_path": str(pt_multi_manifest_path),
            "manifest_allowed_root": str(tmp_path),
            "semantic_space": dataclasses.asdict(pt_space),
            "snapshot_path": str(pt_snap_path),
            "expected_snapshot_sha256": index_ctx.expected_point_snapshot_sha256,
            "runtime_identity": snap.scope.runtime_identity,
            "source_manifest_paths": [str(p) for p in index_ctx.point_source_manifest_paths],
            "allowed_inventory_root": str(index_ctx.allowed_inventory_root),
            "expected_attestation_sha256": index_ctx.expected_attestation_sha256,
        },
        "video_index": {
            "index_root": str(index_ctx.video_index_root),
            "generation_id": index_ctx.video_generation_id,
            "revision_id": index_ctx.video_revision_id,
            "admission_receipt_sha256": index_ctx.video_admission_receipt_sha256,
            "expected_mode": "SYNTHETIC",
        },
        "trusted_coordinate_domain": "SYNTHETIC_PTS",
    }
    cfg_path = tmp_path / "visual_rag_config.json"
    cfg_path.write_text(json.dumps(cfg), encoding="utf-8")
    return cfg_path


def test_i64_03_restored_challenge_1_to_6_and_server_config_loader(tmp_path: Path) -> None:
    """Challenges 1-6: nonexistent candidate, stale gen, mismatched digest/stream, unauthorized gen/root, wrong dims, caller rank/score ignored."""
    from vip_fvs.visual_rag_contracts import PointCandidateIdentity, VisualEvidenceRequest
    from vip_fvs.visual_rag_evidence import (
        inspect_visual_evidence,
        load_server_visual_rag_context,
        parse_candidate_lookup_requests,
    )

    fix = _make_canonical_persisted_fixture(tmp_path)
    frames_dir, pt_bm, _vd_bm, index_ctx, pt_cand, _vd_cand, _disc, raw0, _sha0, _raw1, _sha1 = fix
    cfg_path = _write_server_config(tmp_path, fix)
    loaded = load_server_visual_rag_context(cfg_path)

    # 1. Nonexistent candidate ID
    bad_point = PointCandidateIdentity(
        generation_id=pt_cand.generation_id,
        semantic_space_id=pt_cand.semantic_space_id,
        point_key="0" * 64,
        source_revision_id=pt_cand.source_revision_id,
        source_sha256=pt_cand.source_sha256,
        occurrence_id=pt_cand.occurrence_id,
        selected_stream_index=pt_cand.selected_stream_index,
        coordinate_domain="SYNTHETIC_PTS",
        source_sample_pts=pt_cand.source_sample_pts,
        timebase=pt_cand.timebase,
    )
    with pytest.raises(ValueError, match="CANDIDATE_IDENTITY_UNVERIFIED"):
        inspect_visual_evidence(
            VisualEvidenceRequest(candidates=(bad_point,), include_images=True),
            index_context=loaded.index_context,
            artifact_root=loaded.artifact_root,
            binding_manifest=loaded.binding_manifests,
            disclosure=loaded.disclosure,
        )

    # 2. Stale / mismatched generation ID
    stale_point = PointCandidateIdentity(
        generation_id="a" * 64,
        semantic_space_id=pt_cand.semantic_space_id,
        point_key=pt_cand.point_key,
        source_revision_id=pt_cand.source_revision_id,
        source_sha256=pt_cand.source_sha256,
        occurrence_id=pt_cand.occurrence_id,
        selected_stream_index=pt_cand.selected_stream_index,
        coordinate_domain="SYNTHETIC_PTS",
        source_sample_pts=pt_cand.source_sample_pts,
        timebase=pt_cand.timebase,
    )
    with pytest.raises(ValueError, match="CANDIDATE_IDENTITY_UNVERIFIED"):
        inspect_visual_evidence(
            VisualEvidenceRequest(candidates=(stale_point,), include_images=True),
            index_context=loaded.index_context,
            artifact_root=loaded.artifact_root,
            binding_manifest=loaded.binding_manifests,
            disclosure=loaded.disclosure,
        )

    # 3. Mismatched stream index / source digest
    bad_stream = PointCandidateIdentity(
        generation_id=pt_cand.generation_id,
        semantic_space_id=pt_cand.semantic_space_id,
        point_key=pt_cand.point_key,
        source_revision_id=pt_cand.source_revision_id,
        source_sha256=pt_cand.source_sha256,
        occurrence_id=pt_cand.occurrence_id,
        selected_stream_index=99,
        coordinate_domain="SYNTHETIC_PTS",
        source_sample_pts=pt_cand.source_sample_pts,
        timebase=pt_cand.timebase,
    )
    with pytest.raises(ValueError, match="CANDIDATE_IDENTITY_UNVERIFIED"):
        inspect_visual_evidence(
            VisualEvidenceRequest(candidates=(bad_stream,), include_images=True),
            index_context=loaded.index_context,
            artifact_root=loaded.artifact_root,
            binding_manifest=loaded.binding_manifests,
            disclosure=loaded.disclosure,
        )

    # 4a. Unauthorized generation_id in disclosure -> PermissionError(DISCLOSURE_NOT_AUTHORIZED)
    unauth_gen_cfg = _write_server_config(tmp_path, fix, authorized_generation_ids=["other-gen"])
    unauth_gen_ctx = load_server_visual_rag_context(unauth_gen_cfg)
    with pytest.raises(PermissionError, match="DISCLOSURE_NOT_AUTHORIZED"):
        inspect_visual_evidence(
            VisualEvidenceRequest(candidates=(pt_cand,), include_images=True),
            index_context=unauth_gen_ctx.index_context,
            artifact_root=unauth_gen_ctx.artifact_root,
            binding_manifest=unauth_gen_ctx.binding_manifests,
            disclosure=unauth_gen_ctx.disclosure,
        )

    # 4b. Unauthorized artifact_root in disclosure
    unauth_root_cfg = _write_server_config(tmp_path, fix, authorized_artifact_root="/nonexistent/root")
    unauth_root_ctx = load_server_visual_rag_context(unauth_root_cfg)
    with pytest.raises(PermissionError, match="DISCLOSURE_NOT_AUTHORIZED"):
        inspect_visual_evidence(
            VisualEvidenceRequest(candidates=(pt_cand,), include_images=True),
            index_context=unauth_root_ctx.index_context,
            artifact_root=unauth_root_ctx.artifact_root,
            binding_manifest=unauth_root_ctx.binding_manifests,
            disclosure=unauth_root_ctx.disclosure,
        )

    # 5. Wrong image dimensions (bytes valid PNG, dimensions differ from binding)
    try:
        (frames_dir / "f0.png").write_bytes(_png_bytes((200, 10, 10), (32, 32)))
        with pytest.raises(ValueError, match="VISUAL_EVIDENCE_IMAGE_MISMATCH|VISUAL_EVIDENCE_DIGEST_MISMATCH"):
            inspect_visual_evidence(
                VisualEvidenceRequest(candidates=(pt_cand,), include_images=True),
                index_context=loaded.index_context,
                artifact_root=loaded.artifact_root,
                binding_manifest=loaded.binding_manifests,
                disclosure=loaded.disclosure,
            )
    finally:
        (frames_dir / "f0.png").write_bytes(raw0)

    # 6. Caller-supplied rank/score/artifact_root ignored; retrieval_evidence remains NOT_OBSERVED without session history
    parsed = parse_candidate_lookup_requests([
        {
            "candidate_type": "POINT",
            "generation_id": pt_cand.generation_id,
            "semantic_space_id": pt_cand.semantic_space_id,
            "point_key": pt_cand.point_key,
            "source_revision_id": pt_cand.source_revision_id,
            "source_sha256": pt_cand.source_sha256,
            "occurrence_id": pt_cand.occurrence_id,
            "selected_stream_index": pt_cand.selected_stream_index,
            "coordinate_domain": "SYNTHETIC_PTS",
            "source_sample_pts": pt_cand.source_sample_pts,
            "timebase_num": pt_cand.timebase.num,
            "timebase_den": pt_cand.timebase.den,
            "rank": 1,
            "score": 0.999,
            "artifact_root": "/tmp/attacker",
        }
    ])
    bundle, imgs = inspect_visual_evidence(
        VisualEvidenceRequest(candidates=parsed, include_images=True, client_supplied_rank=1, client_supplied_score=0.999),
        index_context=loaded.index_context,
        artifact_root=loaded.artifact_root,
        binding_manifest=loaded.binding_manifests,
        disclosure=loaded.disclosure,
    )
    assert len(imgs) == 1
    item = bundle["items"][0]
    assert item["retrieval_evidence"]["evidence_class"] is None
    assert item["retrieval_evidence"]["retrieval_history_status"] == "NOT_OBSERVED"
    assert item["grounding_constraints"]["can_claim_retrieval_match"] is False
    assert item["grounding_constraints"]["visual_inspection_status"] == "NOT_OBSERVED"
    assert item["grounding_constraints"]["audio_evidence_status"] == "NOT_OBSERVED"
    assert item["source_attribution"]["semantic_space_id"] == pt_cand.semantic_space_id
    assert item["source_attribution"]["point_key"] == pt_cand.point_key
    assert item["source_attribution"]["runtime_identity"] == index_ctx.point_metadata_snapshot.scope.runtime_identity
    assert item["visual_artifacts"][0]["binding_manifest_sha256"] == pt_bm.manifest_sha256


def test_i64_03_restored_challenge_7_to_10_history_missing_binding_6frame_and_symlinks(tmp_path: Path) -> None:
    """Challenges 7-10: trusted session history MATCHED, missing binding abstention, 6-frame source-context preview, leaf+intermediate symlinks."""
    from vip_fvs.visual_rag_contracts import VisualEvidenceRequest
    from vip_fvs.visual_rag_evidence import inspect_visual_evidence, load_server_visual_rag_context

    fix = _make_canonical_persisted_fixture(tmp_path)
    frames_dir, _pt_bm, _vd_bm, _index_ctx, pt_cand, _vd_cand, _disc, _raw0, _sha0, _raw1, _sha1 = fix
    cfg_path = _write_server_config(tmp_path, fix)
    loaded = load_server_visual_rag_context(cfg_path)

    # 7. Legitimate trusted session history -> MATCHED + can_claim_retrieval_match=True
    session_hist = {
        pt_cand.point_key: {
            "generation_id": pt_cand.generation_id,
            "semantic_space_id": pt_cand.semantic_space_id,
            "point_key": pt_cand.point_key,
            "source_revision_id": pt_cand.source_revision_id,
            "occurrence_id": pt_cand.occurrence_id,
            "selected_stream_index": pt_cand.selected_stream_index,
            "source_sample_pts": pt_cand.source_sample_pts,
            "timebase_num": pt_cand.timebase.num,
            "timebase_den": pt_cand.timebase.den,
            "original_query": "red frame",
            "rank": 1,
            "rrf_score": 0.032,
            "dense_score": 0.91,
        }
    }
    bundle_hist, _ = inspect_visual_evidence(
        VisualEvidenceRequest(candidates=(pt_cand,), include_images=False),
        index_context=loaded.index_context,
        artifact_root=loaded.artifact_root,
        binding_manifest=loaded.binding_manifests,
        disclosure=loaded.disclosure,
        session_retrieval_history=session_hist,
    )
    item_hist = bundle_hist["items"][0]
    assert item_hist["retrieval_evidence"]["evidence_class"] == "MATCHED"
    assert item_hist["grounding_constraints"]["can_claim_retrieval_match"] is True
    assert item_hist["visual_artifacts"][0]["availability"] == "METADATA_ONLY"
    assert item_hist["visual_artifacts"][0]["evidence_class"] is None
    assert item_hist["visual_artifacts"][0]["observation_status"] == "NOT_OBSERVED"

    # 8. Missing binding -> CANDIDATE_NATIVE_FRAME_UNBOUND, availability UNAVAILABLE
    bundle_unbound, imgs_unbound = inspect_visual_evidence(
        VisualEvidenceRequest(candidates=(pt_cand,), include_images=True),
        index_context=loaded.index_context,
        artifact_root=loaded.artifact_root,
        binding_manifest=(),
        disclosure=loaded.disclosure,
    )
    assert imgs_unbound == ()
    assert bundle_unbound["items"][0]["visual_artifacts"][0]["availability"] == "UNAVAILABLE"
    assert "CANDIDATE_NATIVE_FRAME_UNBOUND" in bundle_unbound["items"][0]["grounding_constraints"]["abstention_reasons"]

    # 9. Source-context preview refused (CACHED_PREVIEW_UNAVAILABLE)
    with pytest.raises(ValueError, match="CACHED_PREVIEW_UNAVAILABLE"):
        inspect_visual_evidence(
            VisualEvidenceRequest(
                candidates=(pt_cand,),
                include_images=True,
                request_source_context_preview="6_frames",
            ),
            index_context=loaded.index_context,
            artifact_root=loaded.artifact_root,
            binding_manifest=loaded.binding_manifests,
            disclosure=loaded.disclosure,
        )

    # 10. Leaf symlink AND intermediate directory symlink refused
    real_dir = tmp_path / "real_dir"
    real_dir.mkdir(exist_ok=True)
    real_file = real_dir / "f0.png"
    real_file.write_bytes((frames_dir / "f0.png").read_bytes())

    # 10a: leaf symlink
    leaf_link = frames_dir / "f0.png"
    leaf_backup = frames_dir / "f0.png.bak"
    leaf_link.rename(leaf_backup)
    try:
        os.symlink(real_file, leaf_link)
        with pytest.raises(ValueError, match="VISUAL_EVIDENCE_SYMLINK_REFUSED"):
            inspect_visual_evidence(
                VisualEvidenceRequest(candidates=(pt_cand,), include_images=True),
                index_context=loaded.index_context,
                artifact_root=loaded.artifact_root,
                binding_manifest=loaded.binding_manifests,
                disclosure=loaded.disclosure,
            )
    finally:
        if leaf_link.is_symlink() or leaf_link.exists():
            leaf_link.unlink()
        leaf_backup.rename(leaf_link)

    # 10b: intermediate directory symlink
    sym_root = tmp_path / "sym_frames_dir"
    os.symlink(frames_dir, sym_root)
    with pytest.raises(ValueError, match="VISUAL_EVIDENCE_SYMLINK_REFUSED"):
        inspect_visual_evidence(
            VisualEvidenceRequest(candidates=(pt_cand,), include_images=True),
            index_context=loaded.index_context,
            artifact_root=sym_root,
            binding_manifest=loaded.binding_manifests,
            disclosure=loaded.disclosure,
        )


def test_f65_04_missing_trusted_runtime_identity_refused_without_snapshot_fallback(tmp_path: Path) -> None:
    """F65-04/R65-07: Refuse missing runtime_identity in config and TrustedIndexContext without falling back to snapshot."""
    from dataclasses import replace
    from vip_fvs.visual_rag_contracts import VisualEvidenceRequest
    from vip_fvs.visual_rag_evidence import inspect_visual_evidence, load_server_visual_rag_context

    fix = _make_canonical_persisted_fixture(tmp_path)
    _frames_dir, _pt_bm, _vd_bm, index_ctx, pt_cand, _vd_cand, _disc, _raw0, _sha0, _raw1, _sha1 = fix
    cfg_path = _write_server_config(tmp_path, fix)
    loaded = load_server_visual_rag_context(cfg_path)

    # 1. Config missing point_index.runtime_identity -> VISUAL_RAG_CONFIG_INVALID
    raw_cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    del raw_cfg["point_index"]["runtime_identity"]
    bad_cfg = tmp_path / "bad_runtime_cfg.json"
    bad_cfg.write_text(json.dumps(raw_cfg), encoding="utf-8")
    with pytest.raises(ValueError, match="VISUAL_RAG_CONFIG_INVALID"):
        load_server_visual_rag_context(bad_cfg)

    # 2. Direct TrustedIndexContext missing point_runtime_identity -> CANDIDATE_IDENTITY_UNVERIFIED
    ctx_no_rt = replace(loaded.index_context, point_runtime_identity=None)
    with pytest.raises(ValueError, match="CANDIDATE_IDENTITY_UNVERIFIED"):
        inspect_visual_evidence(
            VisualEvidenceRequest(candidates=(pt_cand,), include_images=False),
            index_context=ctx_no_rt,
            artifact_root=loaded.artifact_root,
            binding_manifest=loaded.binding_manifests,
            disclosure=loaded.disclosure,
        )

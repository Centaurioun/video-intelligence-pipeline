"""TDD unit tests for NT3-P1 WP-NT-3 typed contracts, disclosure, and budgets (C61-T01..T12)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest


def test_c61_t01_t02_t03_temporal_identity_and_timebase_contracts():
    from vip_fvs.visual_rag_contracts import (
        NativePtsFrameBinding,
        PointCandidateIdentity,
        RationalTimebase,
        VideoWindowCandidateIdentity,
        verify_temporal_attribution,
    )

    tb_ms = RationalTimebase(1, 1000)
    tb_fps = RationalTimebase(1, 30)

    pt = PointCandidateIdentity(
        generation_id="a" * 64,
        semantic_space_id="b" * 64,
        point_key="pk-1",
        source_revision_id="rev-1",
        source_sha256="c" * 64,
        occurrence_id="occ-1",
        selected_stream_index=0,
        source_sample_pts=4000,
        timebase=tb_ms,
        coordinate_domain="SYNTHETIC_PTS",
    )
    vw = VideoWindowCandidateIdentity(
        generation_id="d" * 64,
        revision_id="12345678-1234-4123-8123-123456789abc",
        video_space_id="e" * 64,
        profile_fingerprint="f" * 64,
        window_fingerprint="1" * 64,
        source_sha256="c" * 64,
        selected_stream_index=0,
        start_pts=4000,
        end_pts_exclusive=8000,
        timebase=tb_ms,
        occurrence_id="occ-1",
        coordinate_domain="SYNTHETIC_PTS",
    )
    frame_ok = NativePtsFrameBinding(
        binding_id="bind-1",
        source_revision_id="rev-1",
        source_sha256="c" * 64,
        stream_index=0,
        sample_pts=4000,
        timebase=tb_ms,
        coordinate_domain="SYNTHETIC_PTS",
        artifact_sha256="2" * 64,
        relative_path="frames/f0.png",
        mime_type="image/png",
        width=224,
        height=224,
        configuration_digest="3" * 64,
    )

    # C61-T01: Exact POINT frame match
    verify_temporal_attribution(pt, frame_ok)

    # C61-T02: Half-open VIDEO_WINDOW containment [4000, 8000)
    verify_temporal_attribution(vw, frame_ok)
    frame_at_end = NativePtsFrameBinding(
        binding_id="bind-end",
        source_revision_id="rev-1",
        source_sha256="c" * 64,
        stream_index=0,
        sample_pts=8000,
        timebase=tb_ms,
        coordinate_domain="SYNTHETIC_PTS",
        artifact_sha256="2" * 64,
        relative_path="frames/f1.png",
        mime_type="image/png",
        width=224,
        height=224,
        configuration_digest="3" * 64,
    )
    with pytest.raises(ValueError, match="VISUAL_EVIDENCE_OUT_OF_WINDOW"):
        verify_temporal_attribution(vw, frame_at_end)

    # C61-T03: Incompatible timebase or coordinate domain refused
    frame_bad_tb = NativePtsFrameBinding(
        binding_id="bind-tb",
        source_revision_id="rev-1",
        source_sha256="c" * 64,
        stream_index=0,
        sample_pts=4000,
        timebase=tb_fps,
        coordinate_domain="SYNTHETIC_PTS",
        artifact_sha256="2" * 64,
        relative_path="frames/f2.png",
        mime_type="image/png",
        width=224,
        height=224,
        configuration_digest="3" * 64,
    )
    with pytest.raises(ValueError, match="VISUAL_EVIDENCE_TIMEBASE_MISMATCH"):
        verify_temporal_attribution(pt, frame_bad_tb)

    frame_bad_domain = NativePtsFrameBinding(
        binding_id="bind-dom",
        source_revision_id="rev-1",
        source_sha256="c" * 64,
        stream_index=0,
        sample_pts=4000,
        timebase=tb_ms,
        coordinate_domain="SOURCE_PTS",
        artifact_sha256="2" * 64,
        relative_path="frames/f3.png",
        mime_type="image/png",
        width=224,
        height=224,
        configuration_digest="3" * 64,
    )
    with pytest.raises(ValueError, match="VISUAL_EVIDENCE_COORDINATE_DOMAIN_MISMATCH"):
        verify_temporal_attribution(vw, frame_bad_domain)


def test_c61_t04_t06_t08_t09_manifest_disclosure_and_budgets(tmp_path):
    from vip_fvs.visual_rag_contracts import (
        BudgetAccountant,
        DisclosureScope,
        ServerDisclosureContext,
        VisualRagBudget,
        base64_encoded_size,
        build_signed_binding_manifest_payload,
        load_trusted_native_frame_binding_manifest,
    )

    # C61-T04: Tampered manifest refused
    body = {
        "schema_id": "vip07.native-pts-frame-binding-manifest.v1",
        "generation_id": "a" * 64,
        "source_revision_id": "rev-1",
        "source_sha256": "c" * 64,
        "coordinate_domain": "SYNTHETIC_PTS",
        "bindings": [
            {
                "binding_id": "b1",
                "source_revision_id": "rev-1",
                "source_sha256": "c" * 64,
                "stream_index": 0,
                "sample_pts": 0,
                "timebase_num": 1,
                "timebase_den": 1000,
                "coordinate_domain": "SYNTHETIC_PTS",
                "artifact_sha256": "2" * 64,
                "relative_path": "f0.png",
                "mime_type": "image/png",
                "width": 224,
                "height": 224,
                "configuration_digest": "3" * 64,
            }
        ],
    }
    doc, expected_sha = build_signed_binding_manifest_payload(body)
    mpath = tmp_path / "binding_manifest.json"
    mpath.write_text(json.dumps(doc), encoding="utf-8")

    loaded = load_trusted_native_frame_binding_manifest(
        mpath, allowed_root=tmp_path, expected_manifest_sha256=expected_sha
    )
    assert loaded.manifest_sha256 == expected_sha

    tampered = dict(doc)
    tampered["bindings"] = [dict(doc["bindings"][0], sample_pts=9999)]
    mpath.write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(ValueError, match="VISUAL_EVIDENCE_MANIFEST_DIGEST_MISMATCH"):
        load_trusted_native_frame_binding_manifest(
            mpath, allowed_root=tmp_path, expected_manifest_sha256=expected_sha
        )

    # C61-T06: Default-deny disclosure & caller cannot elevate; bound to trusted synthetic scope
    assert ServerDisclosureContext(DisclosureScope.METADATA_ONLY).allows_image_bytes is False
    assert ServerDisclosureContext(DisclosureScope.PROTECTED_ARCHIVE).allows_image_bytes is False
    assert ServerDisclosureContext(DisclosureScope.EXTERNAL_CLOUD_AI).allows_image_bytes is False
    scoped_disc = ServerDisclosureContext(
        DisclosureScope.SYNTHETIC_LOCAL_TEST_CLIENT,
        authorized_synthetic_only=True,
        authorized_generation_ids=frozenset({"a" * 64}),
        authorized_artifact_root=tmp_path,
    )
    assert scoped_disc.allows_image_bytes is True

    # F62-05: Hard budget ceilings cannot be configured upwards
    with pytest.raises(ValueError, match="VISUAL_RAG_BUDGET_EXCEEDED"):
        VisualRagBudget(max_candidates=100)
    with pytest.raises(ValueError, match="VISUAL_RAG_BUDGET_EXCEEDED"):
        VisualRagBudget(max_frames_per_candidate=100)
    with pytest.raises(ValueError, match="VISUAL_RAG_BUDGET_EXCEEDED"):
        VisualRagBudget(max_total_raw_bytes=100 * 1024 * 1024)

    # C61-T08 & C61-T09: 6-frame composite refused & base64/raw budgets deterministic
    budget = VisualRagBudget()
    acc = BudgetAccountant(budget)
    with pytest.raises(ValueError, match="VISUAL_RAG_BUDGET_EXCEEDED"):
        acc.reserve_frames(candidate_frames=6)
    assert base64_encoded_size(3) == 4
    assert base64_encoded_size(4) == 8
    acc2 = BudgetAccountant(VisualRagBudget(max_total_raw_bytes=100, max_total_base64_bytes=120))
    with pytest.raises(ValueError, match="VISUAL_RAG_BUDGET_EXCEEDED"):
        acc2.reserve_artifact_bytes(96)  # b64 = 128 > 120

    # F62-04: Intermediate directory symlink inside allowed_root must be refused
    from vip_fvs.visual_rag_contracts import read_regular_file_bounded_nofollow
    real_sub = tmp_path / "real_sub"
    real_sub.mkdir()
    (real_sub / "img.png").write_bytes(b"png")
    alias_sub = tmp_path / "alias_sub"
    alias_sub.symlink_to(real_sub)
    with pytest.raises(ValueError, match="VISUAL_EVIDENCE_SYMLINK_REFUSED"):
        read_regular_file_bounded_nofollow(alias_sub / "img.png", allowed_root=tmp_path, max_bytes=1024)

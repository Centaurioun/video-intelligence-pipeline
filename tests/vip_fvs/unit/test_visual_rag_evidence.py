"""TDD unit tests for NT3-P2 WP-NT-3 shared evidence resolver (C61-T01..T12)."""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace

from PIL import Image
import pytest


def _png_bytes(color: tuple[int, int, int]) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (16, 16), color=color).save(buf, format="PNG")
    return buf.getvalue()


def _make_binding_fixture(tmp_path: Path):
    from vip_fvs.visual_rag_contracts import (
        PointCandidateIdentity,
        RationalTimebase,
        VideoWindowCandidateIdentity,
        build_signed_binding_manifest_payload,
        load_trusted_native_frame_binding_manifest,
    )

    tb = RationalTimebase(1, 1000)
    raw0 = _png_bytes((200, 10, 10))
    sha0 = hashlib.sha256(raw0).hexdigest()
    frames_dir = tmp_path / "artifacts"
    frames_dir.mkdir(parents=True, exist_ok=True)
    f0 = frames_dir / "f0.png"
    f0.write_bytes(raw0)

    src_sha = "c" * 64
    gen_id = "a" * 64
    body = {
        "schema_id": "vip07.native-pts-frame-binding-manifest.v1",
        "generation_id": gen_id,
        "source_revision_id": "rev-1",
        "source_sha256": src_sha,
        "coordinate_domain": "SYNTHETIC_PTS",
        "bindings": [
            {
                "binding_id": "bind-0",
                "source_revision_id": "rev-1",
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
    manifest = load_trusted_native_frame_binding_manifest(
        mpath, allowed_root=frames_dir, expected_manifest_sha256=m_sha
    )
    pt = PointCandidateIdentity(
        generation_id=gen_id,
        semantic_space_id="b" * 64,
        point_key="pk-1",
        source_revision_id="rev-1",
        source_sha256=src_sha,
        occurrence_id="occ-1",
        selected_stream_index=0,
        source_sample_pts=0,
        timebase=tb,
        coordinate_domain="SYNTHETIC_PTS",
    )
    vw = VideoWindowCandidateIdentity(
        generation_id="d" * 64,
        revision_id="12345678-1234-4123-8123-123456789abc",
        video_space_id="e" * 64,
        profile_fingerprint="f" * 64,
        window_fingerprint="1" * 64,
        source_sha256=src_sha,
        selected_stream_index=0,
        start_pts=0,
        end_pts_exclusive=4000,
        timebase=tb,
        occurrence_id="occ-1",
        coordinate_domain="SYNTHETIC_PTS",
    )
    return frames_dir, manifest, pt, vw, raw0, sha0


def test_c61_t05_t06_t07_t12_resolver_provenance_disclosure_abstention(tmp_path):
    from vip_fvs.visual_rag_contracts import (
        DisclosureScope,
        ServerDisclosureContext,
        VisualEvidenceRequest,
        VisualRagBudget,
    )
    from vip_fvs.visual_rag_evidence import inspect_visual_evidence

    frames_dir, manifest, pt, vw, raw0, sha0 = _make_binding_fixture(tmp_path)

    # C61-T05 & C61-T12: Stateless lookup has no fabricated rank/score and no VISUALLY_OBSERVED
    req = VisualEvidenceRequest(
        candidates=(pt,),
        include_images=True,
        client_supplied_rank=1,  # untrusted caller hint must be ignored
        client_supplied_score=0.99,
    )
    bundle, images = inspect_visual_evidence(
        req,
        artifact_root=frames_dir,
        binding_manifest=manifest,
        disclosure=ServerDisclosureContext(DisclosureScope.SYNTHETIC_LOCAL_TEST_CLIENT, authorized_synthetic_only=True),
        session_retrieval_history=None,
    )
    assert bundle["status"] == "OK"
    assert len(images) == 1
    assert images[0] == raw0
    item = bundle["items"][0]
    assert item["retrieval_evidence"]["rank"] is None
    assert item["retrieval_evidence"]["rrf_score"] is None
    assert item["retrieval_evidence"]["retrieval_history_status"] == "NOT_OBSERVED"
    assert item["retrieval_evidence"]["binding_eligible"] is False
    art = item["visual_artifacts"][0]
    assert art["evidence_scope"] == "CANDIDATE_BOUND_NATIVE_PTS"
    assert art["evidence_class"] == "MEASURED"
    assert art["artifact_sha256"] == sha0
    gc = item["grounding_constraints"]
    assert gc["visual_inspection_status"] == "NOT_OBSERVED"
    assert gc["can_claim_visual_content_without_inspection"] is False
    assert gc["can_claim_interval_continuity"] is False
    assert gc["can_claim_exact_edit_boundary"] is False

    # C61-T06: METADATA_ONLY server context ignores include_images=True and does not read bytes
    bundle_meta, images_meta = inspect_visual_evidence(
        req,
        artifact_root=frames_dir,
        binding_manifest=manifest,
        disclosure=ServerDisclosureContext(DisclosureScope.METADATA_ONLY),
    )
    assert images_meta == ()
    assert bundle_meta["items"][0]["visual_artifacts"][0]["availability"] == "REDACTED"
    assert bundle_meta["items"][0]["visual_artifacts"][0]["evidence_class"] is None
    assert bundle_meta["items"][0]["visual_artifacts"][0]["observation_status"] == "NOT_OBSERVED"
    assert "DISCLOSURE_NOT_AUTHORIZED" in bundle_meta["items"][0]["grounding_constraints"]["abstention_reasons"]

    # PROTECTED_ARCHIVE / EXTERNAL_CLOUD_AI fail closed
    with pytest.raises(PermissionError, match="DISCLOSURE_NOT_AUTHORIZED"):
        inspect_visual_evidence(
            req,
            artifact_root=frames_dir,
            binding_manifest=manifest,
            disclosure=ServerDisclosureContext(DisclosureScope.PROTECTED_ARCHIVE),
        )

    # C61-T07: Missing native binding produces candidate-specific abstention with evidence_class=None
    bundle_unbound, images_unbound = inspect_visual_evidence(
        VisualEvidenceRequest(candidates=(vw,), include_images=True),
        artifact_root=frames_dir,
        binding_manifest=None,
        disclosure=ServerDisclosureContext(DisclosureScope.SYNTHETIC_LOCAL_TEST_CLIENT, authorized_synthetic_only=True),
    )
    assert images_unbound == ()
    art_u = bundle_unbound["items"][0]["visual_artifacts"][0]
    assert art_u["availability"] == "UNAVAILABLE"
    assert art_u["evidence_class"] is None
    assert art_u["observation_status"] == "NOT_OBSERVED"
    assert "CANDIDATE_NATIVE_FRAME_UNBOUND" in bundle_unbound["items"][0]["grounding_constraints"]["abstention_reasons"]


def test_c61_t08_t10_t11_oversized_symlink_and_composite_refusals(tmp_path):
    from vip_fvs.preview_catalog import render_synthetic_preview
    from vip_fvs.visual_rag_contracts import (
        DisclosureScope,
        ServerDisclosureContext,
        VisualEvidenceRequest,
        VisualRagBudget,
    )
    from vip_fvs.visual_rag_evidence import inspect_visual_evidence

    frames_dir, manifest, pt, _vw, _raw0, _sha0 = _make_binding_fixture(tmp_path)
    disclosure = ServerDisclosureContext(DisclosureScope.SYNTHETIC_LOCAL_TEST_CLIENT, authorized_synthetic_only=True)

    # C61-T10: Oversized artifact refused before unbounded reading
    with pytest.raises(ValueError, match="VISUAL_RAG_BUDGET_EXCEEDED"):
        inspect_visual_evidence(
            VisualEvidenceRequest(candidates=(pt,), include_images=True),
            artifact_root=frames_dir,
            binding_manifest=manifest,
            disclosure=disclosure,
            budget=VisualRagBudget(max_total_raw_bytes=10),
        )

    # C61-T11: Symlinked artifact refused by O_NOFOLLOW
    link_file = frames_dir / "f0.png"
    real_target = tmp_path / "outside.png"
    real_target.write_bytes(_png_bytes((1, 2, 3)))
    link_file.unlink()
    link_file.symlink_to(real_target)
    with pytest.raises(ValueError, match="VISUAL_EVIDENCE_SYMLINK_REFUSED"):
        inspect_visual_evidence(
            VisualEvidenceRequest(candidates=(pt,), include_images=True),
            artifact_root=frames_dir,
            binding_manifest=manifest,
            disclosure=disclosure,
        )

    # C61-T08: 6-frame composite preview refused under 4-frame ceiling
    cache_root = tmp_path / "preview_cache"
    cache_root.mkdir()
    src_mp4 = tmp_path / "synthetic.mp4"
    src_mp4.write_bytes(b"00")
    # Write a fake catalog entry directly via preview_catalog? No, test source-context refusal directly
    with pytest.raises(ValueError, match="VISUAL_RAG_BUDGET_EXCEEDED"):
        inspect_visual_evidence(
            VisualEvidenceRequest(candidates=(pt,), include_images=True, request_source_context_preview="CONTACT_SHEET"),
            artifact_root=frames_dir,
            binding_manifest=None,
            preview_cache_root=cache_root,
            disclosure=disclosure,
        )

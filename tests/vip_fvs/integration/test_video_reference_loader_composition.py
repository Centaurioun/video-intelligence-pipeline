"""Composition coverage for the authorized synthetic P4 loader seam."""
from __future__ import annotations

import json
from pathlib import Path

from tests.vip_fvs.integration import test_video_reference_retrieval as p3a


def _loader_config(fixture, tmp_path: Path) -> tuple[dict[str, object], str]:
    entry = fixture["registry"].entries["p3-video-reference-9"]
    config: dict[str, object] = {
        "schema_id": "vip07.video-reference-serving-config.v1",
        "enabled": True,
        "operational_domain": "SYNTHETIC_ONLY",
        "expected_registry_snapshot_sha256": fixture["registry_commitment"],
        "allowed_roots": {entry.root_id: str(fixture["registry"].allowed_roots[entry.root_id])},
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
            "timebase": {"num": entry.timebase.num, "den": entry.timebase.den},
            "start_pts": entry.start_pts,
            "end_pts_exclusive": entry.end_pts_exclusive,
            "sampling_policy_id": entry.sampling_policy_id,
            "sampling_policy_version": entry.sampling_policy_version,
            "frames": [{
                "frame_id": frame.frame_id, "relative_path": frame.relative_path,
                "expected_sha256": frame.expected_sha256, "pts": frame.pts,
            } for frame in entry.frames],
            "source_sha256": entry.source_sha256,
            "occurrence_id": entry.occurrence_id,
            "construction_id": entry.construction_id,
        }],
        "serving_context": {
            "index_root": str(fixture["index_root"]),
            "video_generation_id": fixture["identity"].video_generation_id,
            "video_revision_id": fixture["identity"].video_revision_id,
            "video_space_id": fixture["identity"].video_space_id,
            "expected_admission_receipt_sha256": fixture["admission_digest"],
            "expected_runtime_implementation_id": fixture["profile"].profile_id,
            "expected_profile_fingerprint": fixture["profile"].profile_fingerprint,
        },
    }
    path = tmp_path / "loader-config.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    return config, fixture["registry_commitment"]


def _tree_bytes(root: Path) -> dict[Path, bytes]:
    return {path: path.read_bytes() for path in root.rglob("*") if path.is_file()}


def test_loader_context_retrieves_admitted_video_deterministically_without_mutation(tmp_path: Path) -> None:
    from vip_fvs.video_reference_context import (
        SyntheticVideoReferenceBootstrapAuthority,
        load_synthetic_video_reference_context,
    )
    from vip_fvs.video_serving import search_by_video_reference
    fixture = p3a._make_reference_fixture(tmp_path)
    _config, commitment = _loader_config(fixture, tmp_path)
    path = tmp_path / "loader-config.json"
    before_index = _tree_bytes(fixture["index_root"])
    before_sources = dict(fixture["original_reference_files"])
    context = load_synthetic_video_reference_context(
        path,
        authority=SyntheticVideoReferenceBootstrapAuthority(commitment),
        synthetic_video_encoder=fixture["runtime"].video_encoder,
    )
    first = search_by_video_reference(context, "p3-video-reference-9", top_k=5)
    second = search_by_video_reference(context, "p3-video-reference-9", top_k=5)

    hit, = first["hits"]
    assert hit["rank"] == 1
    assert hit["source_sha256"] == "a" * 64
    assert (hit["stream_index"], hit["start_pts"], hit["end_pts_exclusive"],
            hit["timebase_num"], hit["timebase_den"]) == (0, 0, 2, 1, 30)
    assert hit["generation_id"] == fixture["identity"].video_generation_id
    assert first["query_provenance"]["reference_id"] == "p3-video-reference-9"
    assert first["query_provenance"]["ordered_frame_pts"] == (10, 20)
    semantic = lambda result: (result["status"], tuple(
        (item["rank"], item["source_sha256"], item["start_pts"], item["end_pts_exclusive"])
        for item in result["hits"]
    ), result["query_provenance"]["reference_id"])
    assert semantic(first) == semantic(second)
    assert _tree_bytes(fixture["index_root"]) == before_index
    assert {item: item.read_bytes() for item in before_sources} == before_sources

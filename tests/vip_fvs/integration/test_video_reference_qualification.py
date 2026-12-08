"""Supplementary composed qualification for P3 video-reference serving.

This file is owned by P3-D.  The frozen P3-A module remains the source of the
synthetic admitted target and registered-reference fixture; this module adds
independent assertions and failure-path coverage without editing that contract.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from persistent_local_index.storage import WriterLock
from tests.vip_fvs.integration import test_video_reference_retrieval as p3a


def _invoke(fixture, monkeypatch):
    from vip_fvs import video_serving

    reads = p3a._instrument_admitted_reader(monkeypatch)
    context = p3a._make_service_context(fixture)
    result = video_serving.search_by_video_reference(
        context, "p3-video-reference-9", top_k=10
    )
    return result, reads


def test_video_reference_qualification_reconciles_query_and_candidate_provenance(
    tmp_path: Path, monkeypatch,
) -> None:
    fixture = p3a._make_reference_fixture(tmp_path)
    result, reads = _invoke(fixture, monkeypatch)

    # Independent expectations from the fixture specification, not from result.
    assert len(reads) == 1
    assert len(fixture["query_calls"]) == 1
    assert len(fixture["query_calls"][0]) == 1
    assert len(fixture["query_calls"][0][0].frames) == 2
    query = result["query_provenance"]
    assert query["query_modality"] == "VIDEO_REFERENCE"
    assert query["reference_id"] == "p3-video-reference-9"
    entry = fixture["registry"].entries["p3-video-reference-9"]
    # The selected primary file digest and full ordered-reference manifest
    # commitment describe different objects and must remain separate fields.
    assert query["query_media_sha256"] == entry.expected_sha256
    assert query["video_manifest_sha256"] == entry.expected_manifest_sha256
    ordered_reference_media_sha256 = hashlib.sha256(
        "".join(frame.expected_sha256 for frame in entry.frames).encode("ascii")
    ).hexdigest()
    assert query["ordered_reference_media_sha256"] == ordered_reference_media_sha256
    assert query["query_media_sha256"] != query["video_manifest_sha256"]
    assert query["ordered_reference_media_sha256"] != query["query_media_sha256"]
    assert query["ordered_reference_media_sha256"] != query["video_manifest_sha256"]
    assert query["source_revision_id"] == "query-source-revision-9"
    assert query["ordered_frame_pts"] == (10, 20)
    assert query["query_stream_index"] == entry.stream_index
    assert query["query_timebase_num"] == entry.timebase.num
    assert query["query_timebase_den"] == entry.timebase.den
    assert query["query_start_pts"] == entry.start_pts
    assert query["query_end_pts_exclusive"] == entry.end_pts_exclusive
    assert len(query["ordered_frame_digests"]) == 2
    assert query["processor_receipt"]["evidence_scope"] == "preflight"
    assert query["original_query"] is None
    assert query["rrf_score"] is None

    hit, = result["hits"]
    expected = fixture["identity"].expected_coverage[0]
    assert hit["source_sha256"] == expected["source_sha256"] == "a" * 64
    assert hit["source_sha256"] != query["source_sha256"]
    assert hit["processor_receipt"]["evidence_scope"] == "forward_bound"
    assert hit["processor_receipt"] != query["processor_receipt"]
    assert (hit["stream_index"], hit["start_pts"], hit["end_pts_exclusive"],
            hit["timebase_num"], hit["timebase_den"]) == (0, 0, 2, 1, 30)
    assert hit["generation_id"] == fixture["identity"].video_generation_id
    assert hit["revision_id"] == fixture["identity"].video_revision_id
    assert all(path.read_bytes() == original for path, original
               in fixture["original_reference_files"].items())


def test_video_reference_qualification_scores_only_captured_snapshot_after_mutation(
    tmp_path: Path, monkeypatch,
) -> None:
    fixture = p3a._make_reference_fixture(tmp_path)
    captured_vectors = fixture["paths"].vectors.read_bytes()

    def mutate_after_capture() -> None:
        with WriterLock(fixture["paths"].lock):
            fixture["paths"].vectors.write_bytes(b"\xff" + captured_vectors[1:])

    fixture["encode_callbacks"].append(mutate_after_capture)
    result, reads = _invoke(fixture, monkeypatch)

    assert len(reads) == 1
    assert fixture["paths"].vectors.read_bytes() != captured_vectors
    assert len(fixture["query_calls"]) == 1
    assert result["hits"][0]["score"] == 1.0
    assert result["hits"][0]["source_sha256"] == "a" * 64


def test_video_reference_qualification_releases_revision_lock_when_encoding_fails(
    tmp_path: Path, monkeypatch,
) -> None:
    fixture = p3a._make_reference_fixture(tmp_path)
    fixture["encode_callbacks"].append(
        lambda: (_ for _ in ()).throw(RuntimeError("synthetic encoder failure"))
    )
    from vip_fvs import video_serving

    context = p3a._make_service_context(fixture)
    with pytest.raises(ValueError, match="REFERENCE_ADMISSION_FAILED"):
        video_serving.search_by_video_reference(context, "p3-video-reference-9", top_k=10)

    with WriterLock(fixture["paths"].lock):
        pass

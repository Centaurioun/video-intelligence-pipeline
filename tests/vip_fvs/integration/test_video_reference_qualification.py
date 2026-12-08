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


def test_video_reference_refuses_corrupt_persisted_vectors_before_encoding(
    tmp_path: Path, monkeypatch,
) -> None:
    from vip_fvs import video_serving

    fixture = p3a._make_reference_fixture(tmp_path)
    read_calls = p3a._instrument_admitted_reader(monkeypatch)
    original_vectors = fixture["paths"].vectors.read_bytes()
    fixture["paths"].vectors.write_bytes(original_vectors + b"corruption")

    with pytest.raises(ValueError, match="REFERENCE_ADMISSION_FAILED"):
        video_serving.search_by_video_reference(
            p3a._make_service_context(fixture), "p3-video-reference-9", top_k=10
        )

    assert len(read_calls) == 1
    assert fixture["query_calls"] == []
    assert fixture["paths"].vectors.read_bytes() == original_vectors + b"corruption"
    with WriterLock(fixture["paths"].lock):
        pass


def test_video_reference_refuses_mutation_during_snapshot_capture_and_releases_resources(
    tmp_path: Path, monkeypatch,
) -> None:
    import os

    from persistent_local_index import video_persistence
    from vip_fvs import video_serving

    fixture = p3a._make_reference_fixture(tmp_path)
    read_calls = p3a._instrument_admitted_reader(monkeypatch)
    original_check = video_persistence._ensure_admitted_payloads_unchanged
    original_verify = video_persistence._verify_admitted_video_revision_snapshot
    original_close = video_persistence.os.close
    database_fds: list[int] = []
    closed_database_fds: list[int] = []
    mutated = False

    def record_database_fd(*args, **kwargs):
        database_fd = kwargs.get("database_fd")
        if type(database_fd) is int:
            database_fds.append(database_fd)
        return original_verify(*args, **kwargs)

    def record_database_close(fd: int) -> None:
        if fd in database_fds:
            closed_database_fds.append(fd)
        original_close(fd)

    def mutate_before_final_consistency_check(paths, signatures):
        nonlocal mutated
        replacement = paths.root / "qualification-vector-replacement.tmp"
        replacement.write_bytes(paths.vectors.read_bytes() + b"changed during capture")
        os.replace(replacement, paths.vectors)
        mutated = True
        return original_check(paths, signatures)

    monkeypatch.setattr(
        video_persistence,
        "_ensure_admitted_payloads_unchanged",
        mutate_before_final_consistency_check,
    )
    monkeypatch.setattr(
        video_persistence, "_verify_admitted_video_revision_snapshot", record_database_fd
    )
    monkeypatch.setattr(video_persistence.os, "close", record_database_close)
    with pytest.raises(ValueError, match="REFERENCE_ADMISSION_FAILED"):
        video_serving.search_by_video_reference(
            p3a._make_service_context(fixture), "p3-video-reference-9", top_k=10
        )

    assert mutated
    assert len(read_calls) == 1
    assert fixture["query_calls"] == []
    assert len(database_fds) == 1
    assert closed_database_fds == database_fds
    with WriterLock(fixture["paths"].lock):
        pass


@pytest.mark.parametrize("refusal", ["incompatible_target", "wrong_admission_commitment"])
def test_video_reference_refuses_unqualified_target_before_p1_encoding(
    tmp_path: Path, monkeypatch, refusal: str,
) -> None:
    from dataclasses import replace

    from vip_fvs import video_serving

    fixture = p3a._make_reference_fixture(tmp_path)
    read_calls = p3a._instrument_admitted_reader(monkeypatch)
    context = p3a._make_service_context(fixture)
    if refusal == "incompatible_target":
        startup = replace(
            fixture["startup_context"],
            expected_generation_id="f" * 64,
        )
        context = replace(context, startup_context=startup)
    else:
        # The wrong server-owned receipt cannot turn the admitted fixture into
        # an authorized target; persistence must refuse before P1 encoding.
        context = replace(context, expected_admission_receipt_sha256="f" * 64)

    index_payloads = {
        path: path.read_bytes()
        for path in (
            fixture["paths"].manifest,
            fixture["paths"].vectors,
            fixture["paths"].database,
        )
    }
    with pytest.raises(ValueError, match="REFERENCE_(VIDEO_TARGET_IDENTITY|ADMISSION_FAILED)"):
        video_serving.search_by_video_reference(context, "p3-video-reference-9", top_k=10)

    assert fixture["query_calls"] == []
    assert len(read_calls) == (0 if refusal == "incompatible_target" else 1)
    assert all(path.read_bytes() == content for path, content in index_payloads.items())
    assert all(path.read_bytes() == content
               for path, content in fixture["original_reference_files"].items())
    with WriterLock(fixture["paths"].lock):
        pass


def test_video_reference_and_text_routes_have_identical_scoring_for_equal_vectors(
    tmp_path: Path, monkeypatch,
) -> None:
    from vip_fvs import video_serving

    fixture = p3a._make_reference_fixture(tmp_path)
    text_result = video_serving.search_admitted_video(
        index_root=fixture["index_root"],
        generation_id=fixture["identity"].video_generation_id,
        revision_id=fixture["identity"].video_revision_id,
        admission_receipt_sha256=fixture["admission_digest"],
        runtime=fixture["runtime"],
        query="synthetic query with the same frozen unit vector",
        top_k=10,
    )
    reference_result, read_calls = _invoke(fixture, monkeypatch)

    assert len(read_calls) == 1
    assert len(fixture["query_calls"]) == 1
    text_hit, = text_result["hits"]
    reference_hit, = reference_result["hits"]
    shared_fields = (
        "rank", "score", "window_fingerprint", "source_sha256", "stream_index",
        "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
        "generation_id", "revision_id", "video_space_id", "profile_fingerprint",
    )
    assert tuple(text_hit[field] for field in shared_fields) == tuple(
        reference_hit[field] for field in shared_fields
    )


def test_text_video_query_contract_is_unchanged(tmp_path: Path) -> None:
    from vip_fvs import video_serving

    fixture = p3a._make_reference_fixture(tmp_path)
    text_result = video_serving.search_admitted_video(
        index_root=fixture["index_root"],
        generation_id=fixture["identity"].video_generation_id,
        revision_id=fixture["identity"].video_revision_id,
        admission_receipt_sha256=fixture["admission_digest"],
        runtime=fixture["runtime"],
        query="a dancer turns",
        top_k=10,
    )

    assert set(text_result) == {
        "operation", "status", "query", "generation_id", "revision_id",
        "representation_kind", "video_space_id", "profile_fingerprint", "hits",
    }
    assert (text_result["operation"], text_result["status"], text_result["query"],
            text_result["representation_kind"]) == (
        "query-video", "OK", "a dancer turns", "VIDEO_WINDOW",
    )
    hit, = text_result["hits"]
    assert set(hit) == {
        "rank", "score", "representation_kind", "generation_id", "revision_id",
        "video_space_id", "profile_fingerprint", "vector_row_id", "expected_ordinal",
        "window_fingerprint", "source_sha256", "stream_index", "start_pts",
        "end_pts_exclusive", "timebase_num", "timebase_den", "occurrence_bindings",
        "frames", "policy", "processor_receipt", "evidence_class", "binding_eligible",
    }
    expected = fixture["identity"].expected_coverage[0]
    assert (hit["rank"], hit["score"], hit["expected_ordinal"], hit["window_fingerprint"],
            hit["source_sha256"], hit["stream_index"], hit["start_pts"],
            hit["end_pts_exclusive"], hit["timebase_num"], hit["timebase_den"]) == (
        1, 1.0, expected["expected_ordinal"], expected["window_fingerprint"],
        expected["source_sha256"], expected["stream_index"], expected["start_pts"],
        expected["end_pts_exclusive"], expected["timebase_num"], expected["timebase_den"],
    )
    assert "query_provenance" not in text_result
    assert str(tmp_path) not in repr(text_result)

    with pytest.raises(ValueError, match="VIDEO_RETRIEVAL_QUERY_INVALID"):
        video_serving.search_admitted_video(
            index_root=fixture["index_root"],
            generation_id=fixture["identity"].video_generation_id,
            revision_id=fixture["identity"].video_revision_id,
            admission_receipt_sha256=fixture["admission_digest"],
            runtime=fixture["runtime"],
            query="   ",
            top_k=10,
        )


def test_empty_video_admission_is_not_supported_by_existing_persistence_api() -> None:
    from dataclasses import replace

    from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity

    # C4 permits a valid empty retrieval only when persistence admits one; keep
    # this API limitation explicit and do not weaken admission to manufacture it.
    with pytest.raises(ValueError, match="EXPECTED_COVERAGE_MUST_BE_NONEMPTY"):
        build_video_identity(replace(VideoBuildSpec.synthetic_fixture(), expected_coverage=()))

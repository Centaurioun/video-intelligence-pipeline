from __future__ import annotations

import hashlib
import json
import os
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from persistent_local_index._video_revision_handle import (
    AdmittedVideoRevisionHandle,
    map_vectors_readonly,
)
from persistent_local_index.video_persistence import (
    AdmissionDecision,
    AdmissionTrustExpectation,
    VideoBuildSpec,
    _authenticated_snapshot_digest,
    append_video_window,
    begin_video_finalization,
    build_video_identity,
    open_admitted_video_revision_handle,
    open_video_revision,
    publish_video_admission,
    read_admitted_video_revision,
    resume_video_finalization,
    temporal_binding_sha256,
    video_revision_paths,
)
from vip_fvs.eg2_runtime import (
    OrderedVideoFrame,
    OrderedVideoWindow,
    ProcessorReceipt,
    ordered_video_window_fingerprint,
)
from vip_fvs.local_semantic import SyntheticEG2Profile, resolve_synthetic_eg2_runtime
from vip_fvs.video_retrieval import _score_video_window_snapshot, rank_admitted_video_windows
from vip_fvs.video_serving import VideoRevisionHandleStore, search_admitted_video


def _open_fd_count() -> int:
    return len(os.listdir("/proc/self/fd"))


def _unit_vector(dim: int, hot_index: int) -> np.ndarray:
    vec = np.zeros((dim,), dtype="<f4")
    vec[hot_index % dim] = 1.0
    return vec


def _make_test_profile(dimension: int, profile_suffix: str) -> SyntheticEG2Profile:
    return SyntheticEG2Profile(
        profile_id=f"vip07-handle-test-{profile_suffix}",
        model_identity=f"vip07-handle-model-{profile_suffix}",
        processor_identity="vip07-handle-processor-v1",
        encoder_contract_id="vip07-handle-encoder-contract-v1",
        preprocessing_id="vip07-handle-preprocessing-v1",
        dimension=dimension,
        normalization_tolerance=1e-6,
        runtime_identity=f"vip07-handle-runtime-{profile_suffix}",
    )


def _make_window_entry(
    base_cov: dict, base_binding: dict, idx: int, profile_suffix: str,
) -> tuple[OrderedVideoWindow, ProcessorReceipt, dict]:
    start_pts = idx * 10
    end_pts = start_pts + 2
    frame_id = f"frame-{idx}"
    frame_digest = hashlib.sha256(f"frame-{profile_suffix}-{idx}".encode()).hexdigest()
    frame = OrderedVideoFrame(frame_id, start_pts, frame_digest, None)
    window = OrderedVideoWindow(
        base_cov["source_sha256"], base_cov["stream_index"],
        start_pts, end_pts,
        base_cov["timebase_num"], base_cov["timebase_den"],
        base_cov["construction_id"], base_cov["sampling_policy_id"],
        base_cov["sampling_policy_version"], (frame,),
    )
    fp = ordered_video_window_fingerprint(window)
    binding = {
        **base_binding,
        "temporal_binding_sha256": temporal_binding_sha256(
            window_fingerprint=fp,
            occurrence_id=base_binding["occurrence_id"],
            source_revision_id=base_binding["source_revision_id"],
            source_sha256=window.source_sha256,
            authorization_ref=base_binding["authorization_ref"],
            stream_index=window.stream_index,
            start_pts=window.start_pts,
            end_pts_exclusive=window.end_pts_exclusive,
            timebase_num=window.timebase_num,
            timebase_den=window.timebase_den,
        ),
    }
    cov = {
        **base_cov,
        "expected_ordinal": idx,
        "start_pts": start_pts,
        "end_pts_exclusive": end_pts,
        "window_fingerprint": fp,
        "occurrence_bindings": (binding,),
    }
    receipt = ProcessorReceipt(
        fp, (frame_id,), (frame_digest,), 1, None, "preflight", None, None,
    )
    return window, receipt, cov


def _publish_synthetic_admission(paths, identity, seal) -> AdmissionTrustExpectation:
    def _canonical(value):
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()

    admission = {
        "schema_id": "vip07.video-admission-receipt.v1",
        "generation_id": identity.video_generation_id,
        "revision_id": identity.video_revision_id,
        "seal_receipt_sha256": hashlib.sha256(
            b"VIP07:VIDEO-SEAL-RECEIPT:v1\x00" + _canonical(seal)
        ).hexdigest(),
        "immutable_manifest_sha256": seal["immutable_manifest_sha256"],
        "logical_records_sha256": seal["logical_records_sha256"],
        "coverage_state": "COMPLETE",
        "decision": "ADMITTED",
        "trusted_authorization_ref": "auth:synthetic-handle-test",
    }
    receipt_digest = hashlib.sha256(
        b"VIP07:VIDEO-ADMISSION-RECEIPT:v1\x00" + _canonical(admission)
    ).hexdigest()
    trust = AdmissionTrustExpectation(
        identity.video_generation_id,
        identity.video_revision_id,
        receipt_digest,
        expected_qualification_mode="SYNTHETIC",
    )
    publish_video_admission(
        paths, seal, AdmissionDecision("ADMITTED", admission["trusted_authorization_ref"]), trust,
    )
    return trust


def _persist_and_seal_revision(paths, identity, entries, vectors):
    with open_video_revision(paths, identity, create=True) as store:
        for (window, receipt, cov), vec in zip(entries, vectors, strict=True):
            append_video_window(store, window, receipt, cov["occurrence_bindings"], vec)
        begin_video_finalization(store)
    return resume_video_finalization(paths, identity)


def _build_admitted_revision(
    index_root: Path,
    *,
    dimension: int = 8,
    vectors: list[np.ndarray] | None = None,
    profile_suffix: str = "v1",
):
    """Persist, seal, and admit a synthetic video revision with arbitrary window count & dimension."""
    if vectors is None:
        vectors = [_unit_vector(dimension, i) for i in range(6)]
    profile = _make_test_profile(dimension, profile_suffix)
    template = VideoBuildSpec.synthetic_fixture()
    base_cov = dict(template.expected_coverage[0])
    base_binding = dict(base_cov["occurrence_bindings"][0])
    base_inv = dict(template.declared_inventory[0])

    entries = [_make_window_entry(base_cov, base_binding, idx, profile_suffix) for idx in range(len(vectors))]
    spec_template = replace(
        template,
        declared_inventory=(base_inv,),
        expected_coverage=tuple(cov for _, _, cov in entries),
    )
    query_vec = _unit_vector(dimension, 0)
    runtime = resolve_synthetic_eg2_runtime(
        profile=profile,
        text_encoder=lambda texts: np.tile(query_vec, (len(texts), 1)),
        video_encoder=lambda _windows: None,
    )
    bound_spec = runtime.bind_video_build_spec(spec_template)
    identity = build_video_identity(bound_spec)
    paths = video_revision_paths(index_root, identity.video_generation_id, identity.video_revision_id)
    seal = _persist_and_seal_revision(paths, identity, entries, vectors)
    trust = _publish_synthetic_admission(paths, identity, seal)
    return profile, runtime, identity, paths, trust


def test_over_64mib_archive_opens_and_searches_without_size_cap_or_fd_leak(tmp_path):
    """Archive exceeding the old 64 MiB cap (~71.7 MiB vectors) must verify, map, search, and close cleanly."""
    dimension = 65_536  # 256 KiB per float32 vector
    window_count = 280  # 280 * 256 KiB = 71.68 MiB > 64 MiB
    vectors = [_unit_vector(dimension, 1 if i != 137 else 0) for i in range(window_count)]

    index_root = tmp_path / "index"
    profile, runtime, identity, paths, trust = _build_admitted_revision(
        index_root, dimension=dimension, vectors=vectors, profile_suffix="large64m",
    )
    assert paths.vectors.stat().st_size > 64 * 1024 * 1024

    fd_before = _open_fd_count()
    with open_admitted_video_revision_handle(paths, trust) as handle:
        assert isinstance(handle, AdmittedVideoRevisionHandle)
        assert handle.window_count == window_count
        assert handle.vector_matrix.shape == (window_count, dimension)
        assert handle.vector_matrix.flags.writeable is False
        digest = _authenticated_snapshot_digest(handle)
        assert len(digest) == 64

        target_fp = handle.expected_coverage[137]["window_fingerprint"]
        fetched = handle.fetch_window_by_fingerprint(target_fp)
        assert fetched is not None
        assert fetched.vector_row_id == 137
        assert fetched.expected_ordinal == 137
        assert handle.fetch_window_by_fingerprint("0" * 64) is None

    assert _open_fd_count() == fd_before

    response = search_admitted_video(
        index_root=index_root,
        generation_id=identity.video_generation_id,
        revision_id=identity.video_revision_id,
        admission_receipt_sha256=trust.admission_receipt_sha256,
        runtime=runtime,
        query="find window 137",
        top_k=5,
    )
    assert response["status"] == "OK"
    assert len(response["hits"]) == 5
    assert response["hits"][0]["vector_row_id"] == 137
    assert response["hits"][0]["score"] == pytest.approx(1.0)
    assert _open_fd_count() == fd_before


def test_handle_lazy_scoring_matches_legacy_snapshot_parity_and_cohort_ties(tmp_path):
    """Lazy top-K handle scoring must match legacy snapshot scoring bit-for-bit including tie cohorts."""
    dim = 8
    # 5 exact ties at score=1.0 (rows 0, 2, 4, 6, 8) and 5 at score=0.5 (rows 1, 3, 5, 7, 9)
    half = np.asarray([0.5, np.sqrt(0.75), 0, 0, 0, 0, 0, 0], dtype="<f4")
    half = (half / np.linalg.norm(half.astype(np.float64))).astype("<f4")
    vectors = [_unit_vector(dim, 0) if i % 2 == 0 else half for i in range(10)]

    profile, _runtime, _identity, paths, trust = _build_admitted_revision(
        tmp_path / "index", dimension=dim, vectors=vectors, profile_suffix="parity",
    )
    query_vec = _unit_vector(dim, 0)

    legacy_snapshot = read_admitted_video_revision(paths, trust)
    with open_admitted_video_revision_handle(paths, trust) as handle:
        _assert_parity_across_top_k(handle, legacy_snapshot, query_vec, profile)


def _assert_parity_across_top_k(handle, legacy_snapshot, query_vec, profile) -> None:
    for top_k in (1, 2, 3, 5, 7, 10, 20):
        legacy_hits = _score_video_window_snapshot(legacy_snapshot, query_vec, profile, top_k)
        handle_hits = _score_video_window_snapshot(handle, query_vec, profile, top_k)
        assert handle_hits == legacy_hits
        if top_k <= 5:
            assert [h.vector_row_id for h in handle_hits] == [0, 2, 4, 6, 8][:top_k]


@pytest.mark.parametrize("artifact_attr", ["manifest", "database", "vectors", "seal_receipt", "admission_receipt"])
def test_single_byte_tamper_fails_closed_with_zero_fd_leak(tmp_path, artifact_attr):
    """Mutating a single byte in any of the 5 artifacts must fail closed and leak zero fds."""
    _profile, _runtime, _identity, paths, trust = _build_admitted_revision(
        tmp_path / "index", dimension=8, profile_suffix=f"tamper-{artifact_attr}",
    )
    target: Path = getattr(paths, artifact_attr)
    raw = bytearray(target.read_bytes())
    raw[-1] ^= 0x01
    target.write_bytes(bytes(raw))

    fd_before = _open_fd_count()
    with pytest.raises(ValueError):
        open_admitted_video_revision_handle(paths, trust)
    assert _open_fd_count() == fd_before


@pytest.mark.parametrize("artifact_attr", ["database", "vectors"])
def test_symlink_substitution_fails_closed_with_zero_fd_leak(tmp_path, artifact_attr):
    """Replacing database or vectors with a symlink must be refused via O_NOFOLLOW with zero fd leak."""
    _profile, _runtime, _identity, paths, trust = _build_admitted_revision(
        tmp_path / "index", dimension=8, profile_suffix=f"symlink-{artifact_attr}",
    )
    target: Path = getattr(paths, artifact_attr)
    moved = tmp_path / f"moved_{artifact_attr}"
    target.rename(moved)
    target.symlink_to(moved)

    fd_before = _open_fd_count()
    with pytest.raises(ValueError, match="VIDEO_SNAPSHOT_FILE_NOT_REGULAR"):
        open_admitted_video_revision_handle(paths, trust)
    assert _open_fd_count() == fd_before


def test_mid_open_replacement_fails_closed_with_zero_fd_leak(tmp_path, monkeypatch):
    """If an artifact is replaced on disk during verification, open must fail with VIDEO_SNAPSHOT_FILE_CHANGED."""
    import persistent_local_index.video_persistence as vp

    _profile, _runtime, _identity, paths, trust = _build_admitted_revision(
        tmp_path / "index", dimension=8, profile_suffix="race",
    )
    original_check = vp.ensure_admitted_artifacts_unchanged

    def replace_then_check(check_paths, signatures):
        replacement = check_paths.vectors.with_suffix(".f32.new")
        replacement.write_bytes(check_paths.vectors.read_bytes())
        os.replace(replacement, check_paths.vectors)
        return original_check(check_paths, signatures)

    monkeypatch.setattr(vp, "ensure_admitted_artifacts_unchanged", replace_then_check)
    fd_before = _open_fd_count()
    with pytest.raises(ValueError, match="VIDEO_SNAPSHOT_FILE_CHANGED"):
        open_admitted_video_revision_handle(paths, trust)
    assert _open_fd_count() == fd_before


def test_handle_store_reuses_per_generation_evicts_and_re_verifies_on_reopen(tmp_path, monkeypatch):
    """VideoRevisionHandleStore caches per generation, closes on LRU eviction, and re-verifies on reopen."""
    import persistent_local_index.video_persistence as vp

    index_root = tmp_path / "index"
    _p1, rt1, id1, paths1, trust1 = _build_admitted_revision(index_root, dimension=8, profile_suffix="gen1")
    _p2, rt2, id2, paths2, trust2 = _build_admitted_revision(index_root, dimension=8, profile_suffix="gen2")

    open_calls: list[tuple[str, str]] = []
    real_open = vp.open_admitted_video_revision_handle

    def counting_open(paths, expected_trust):
        open_calls.append((expected_trust.video_generation_id, expected_trust.video_revision_id))
        return real_open(paths, expected_trust)

    monkeypatch.setattr(vp, "open_admitted_video_revision_handle", counting_open)

    fd_before = _open_fd_count()
    with VideoRevisionHandleStore(max_entries=1) as store, store.bind():
        r1 = search_admitted_video(
            index_root=index_root, generation_id=id1.video_generation_id,
            revision_id=id1.video_revision_id, admission_receipt_sha256=trust1.admission_receipt_sha256,
            runtime=rt1, query="first query", top_k=3,
        )
        r2 = search_admitted_video(
            index_root=index_root, generation_id=id1.video_generation_id,
            revision_id=id1.video_revision_id, admission_receipt_sha256=trust1.admission_receipt_sha256,
            runtime=rt1, query="second query", top_k=3,
        )
        assert r1["status"] == "OK" and r2["status"] == "OK"
        assert len(open_calls) == 1
        assert len(store) == 1
        key1 = (str(paths1.root), id1.video_generation_id, id1.video_revision_id, "SYNTHETIC", trust1.admission_receipt_sha256)
        handle1 = store._entries[key1]
        assert handle1.is_closed is False

        # Opening generation 2 must evict and deterministically close handle1.
        r3 = search_admitted_video(
            index_root=index_root, generation_id=id2.video_generation_id,
            revision_id=id2.video_revision_id, admission_receipt_sha256=trust2.admission_receipt_sha256,
            runtime=rt2, query="gen2 query", top_k=3,
        )
        assert r3["status"] == "OK"
        assert len(open_calls) == 2
        assert len(store) == 1
        assert handle1.is_closed is True

        # Tampering with gen1 while evicted MUST be caught on reopen (never bypassed by stat/mtime).
        raw = bytearray(paths1.vectors.read_bytes())
        raw[0] ^= 0xFF
        paths1.vectors.write_bytes(bytes(raw))
        with pytest.raises(ValueError, match="VIDEO_SEALED_PAYLOAD_DIGEST_MISMATCH"):
            rank_admitted_video_windows(
                paths1, id1.video_generation_id, id1.video_revision_id,
                trust1, rt1, "reopen tampered", top_k=3,
            )
        assert len(open_calls) == 3

    assert _open_fd_count() == fd_before


def test_closed_handle_refuses_operations_and_zero_window_mmap_works(tmp_path):
    """Closed handles fail closed; 0-byte vectors map to an empty read-only (0, D) array."""
    _profile, _runtime, _identity, paths, trust = _build_admitted_revision(
        tmp_path / "index", dimension=8, profile_suffix="closecheck",
    )
    fd_before = _open_fd_count()
    handle = open_admitted_video_revision_handle(paths, trust)
    handle.close()
    assert handle.is_closed is True
    assert _open_fd_count() == fd_before

    with pytest.raises(ValueError, match="VIDEO_REVISION_HANDLE_CLOSED"):
        _ = handle.vector_matrix
    with pytest.raises(ValueError, match="VIDEO_REVISION_HANDLE_CLOSED"):
        handle.fetch_window_by_fingerprint("0" * 64)

    empty_file = tmp_path / "empty.f32"
    empty_file.write_bytes(b"")
    fd = os.open(empty_file, os.O_RDONLY)
    try:
        mapping, matrix = map_vectors_readonly(fd, 0, 16)
        assert mapping is None
        assert matrix.shape == (0, 16)
        assert matrix.dtype == np.dtype("<f4")
        assert matrix.flags.writeable is False
    finally:
        os.close(fd)
    assert _open_fd_count() == fd_before


def test_visual_rag_evidence_uses_indexed_handle_lookup_without_fd_leak(tmp_path):
    """visual_rag_evidence._resolve_authoritative_video_window must work via indexed handle lookup."""
    from vip_fvs.visual_rag_evidence import _resolve_authoritative_video_window

    profile, _runtime, identity, _paths, trust = _build_admitted_revision(
        tmp_path / "index", dimension=8, profile_suffix="evidence",
    )
    cov = identity.expected_coverage[2]
    occ = cov["occurrence_bindings"][0]
    cand = SimpleNamespace(
        generation_id=identity.video_generation_id,
        revision_id=identity.video_revision_id,
        video_space_id=identity.video_space_id,
        profile_fingerprint=profile.profile_fingerprint,
        window_fingerprint=cov["window_fingerprint"],
        coordinate_domain="SOURCE_NATIVE_PTS",
        source_sha256=cov["source_sha256"],
        selected_stream_index=cov["stream_index"],
        start_pts=cov["start_pts"],
        end_pts_exclusive=cov["end_pts_exclusive"],
        timebase=SimpleNamespace(num=cov["timebase_num"], den=cov["timebase_den"]),
        occurrence_id=occ["occurrence_id"],
    )
    index_context = SimpleNamespace(
        video_index_root=tmp_path / "index",
        video_generation_id=identity.video_generation_id,
        video_revision_id=identity.video_revision_id,
        video_admission_receipt_sha256=trust.admission_receipt_sha256,
        video_expected_mode="SYNTHETIC",
        trusted_coordinate_domain="SOURCE_NATIVE_PTS",
    )
    fd_before = _open_fd_count()
    resolved = _resolve_authoritative_video_window(cand, index_context)
    assert resolved.authoritative_occurrence_id == occ["occurrence_id"]
    assert resolved.authoritative_source_revision_id == occ["source_revision_id"]
    assert resolved.authoritative_runtime_identity == profile.profile_fingerprint
    assert _open_fd_count() == fd_before

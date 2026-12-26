from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

from vip_fvs import personal_library_publication as pub
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.personal_library_management import LibraryManagement
from vip_fvs.personal_library_registry import PersonalLibraryRegistry


def test_query_too_long_rejected():
    with pytest.raises(ValueError, match="LIBRARY_QUERY_TOO_LONG"):
        pub.search(Path("/nonexistent"), "lib-test", None, None, "a" * 1025, top_k=5)


def test_query_invalid_rejected():
    with pytest.raises(ValueError, match="LIBRARY_QUERY_INVALID"):
        pub.search(Path("/nonexistent"), "lib-test", None, None, "   ", top_k=5)
    with pytest.raises(ValueError, match="LIBRARY_QUERY_INVALID"):
        pub.search(Path("/nonexistent"), "lib-test", None, None, "ok", top_k=0)


def test_fstat_tuple_returns_5_ints(tmp_path):
    p = tmp_path / "sample.bin"
    p.write_bytes(b"hello")
    tup = pub._fstat_tuple(p)
    assert len(tup) == 5
    assert all(isinstance(v, int) for v in tup)


def test_fstat_tuple_rejects_symlink(tmp_path):
    target = tmp_path / "target.bin"
    target.write_bytes(b"hello")
    link = tmp_path / "link.bin"
    link.symlink_to(target)
    with pytest.raises((OSError, ValueError)):
        pub._fstat_tuple(link)


def test_generation_cache_uses_rlock_and_dict():
    assert hasattr(pub, "_GENERATION_CACHE")
    assert hasattr(pub, "_GENERATION_CACHE_LOCK")
    assert isinstance(pub._GENERATION_CACHE, dict)
    # RLock can be acquired twice on the same thread without deadlock.
    with pub._GENERATION_CACHE_LOCK:
        with pub._GENERATION_CACHE_LOCK:
            pass


def test_matrix_returns_read_only_cached_array(tmp_path):
    from types import SimpleNamespace

    vec_path = tmp_path / "vectors.bin"
    data = np.array([[1.0, 0.0], [0.0, 1.0]], dtype="<f4")
    raw = data.tobytes()
    vec_path.write_bytes(raw)
    sha = hashlib.sha256(raw).hexdigest()
    artifact = SimpleNamespace(kind="vectors", relative_path="vectors.bin", sha256=sha)
    manifest = SimpleNamespace(library_id="lib-1", sha256="a" * 64, artifacts=(artifact,))
    identity = SimpleNamespace(expected_coverage=({"w": 1}, {"w": 2}))
    key = (str(tmp_path.resolve()), "lib-1", "a" * 64)
    stat_tuple = pub._fstat_tuple(vec_path)
    with pub._GENERATION_CACHE_LOCK:
        pub._GENERATION_CACHE[key] = {
            "manifest": manifest,
            "identity": identity,
            "job_id": "job-1",
            "snapshot": None,
            "current_stat": None,
            "record_stat": None,
            "artifact_stats": {"vectors": stat_tuple},
            "matrix": None,
        }
    try:
        m1 = pub._matrix(tmp_path, manifest, identity)
        assert not m1.flags.writeable
        assert m1.shape == (2, 2)
        m2 = pub._matrix(tmp_path, manifest, identity)
        assert m1 is m2
    finally:
        with pub._GENERATION_CACHE_LOCK:
            pub._GENERATION_CACHE.pop(key, None)


def _synthetic_space(**overrides):
    space = {
        "schema_id": "vip07.video-space.v1",
        "representation_kind": "VIDEO_WINDOW",
        "model_identity": "synthetic-model-v1",
        "processor_identity": "synthetic-processor-v1",
        "encoder_contract_id": "synthetic-encoder-v1",
        "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
        "dimension": 2,
        "dtype": "<f4",
        "normalization_tolerance": 1e-6,
    }
    space.update(overrides)
    return space


def _synthetic_identity(mode="SYNTHETIC", space=None, runtime_identity="rt-1", video_space_id=None):
    from types import SimpleNamespace
    from vip_fvs.video_retrieval import derive_video_space_id

    resolved_space = _synthetic_space() if space is None else space
    resolved_id = derive_video_space_id(resolved_space) if video_space_id is None else video_space_id
    return SimpleNamespace(
        generation={"qualification_mode": mode},
        video_generation_id="gen-1",
        video_revision_id="rev-1",
        video_space_id=resolved_id,
        video_policy_id="policy-1",
        runtime_identity=runtime_identity,
        space=resolved_space,
        declared_inventory=(
            {
                "occurrence_id": "occ-1",
                "source_revision_id": "srev-1",
                "relative_path": "a.mp4",
                "source_sha256": "1" * 64,
            },
            {
                "occurrence_id": "occ-2",
                "source_revision_id": "srev-2",
                "relative_path": "b.mp4",
                "source_sha256": "2" * 64,
            },
        ),
        expected_coverage=(
            {
                "window_fingerprint": "wf-2",
                "expected_ordinal": 0,
                "stream_index": 0,
                "start_pts": 0,
                "end_pts_exclusive": 100,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": (
                    {"occurrence_id": "occ-1", "source_revision_id": "srev-1"},
                ),
            },
            {
                "window_fingerprint": "wf-1",
                "expected_ordinal": 1,
                "stream_index": 0,
                "start_pts": 100,
                "end_pts_exclusive": 200,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": (
                    {"occurrence_id": "occ-2", "source_revision_id": "srev-2"},
                ),
            },
        ),
    )


def _synthetic_manifest():
    from types import SimpleNamespace

    return SimpleNamespace(
        sha256="b" * 64,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
    )


class _BoundClient:
    def __init__(self, vector, *, runtime_identity="rt-1", video_space_id=None, space=None):
        from vip_fvs.video_retrieval import derive_video_space_id

        self._vector = vector
        self.runtime_identity = runtime_identity
        self.space = _synthetic_space() if space is None else space
        self.video_space_id = derive_video_space_id(self.space) if video_space_id is None else video_space_id
        self.calls = 0

    def embed_texts(self, texts, timeout=10):
        self.calls += 1
        return [self._vector]


def test_search_norm_tolerance_atol_1e6(tmp_path):
    matrix = np.array([[1.0, 0.0], [0.0, 1.0]], dtype="<f4")
    matrix.setflags(write=False)

    manifest = _synthetic_manifest()
    identity = _synthetic_identity()
    bad_norm_client = _BoundClient([1.0 + 1e-4, 0.0])
    inv = 1.0 / np.sqrt(2.0)
    tie_client = _BoundClient([inv, inv])

    with patch.object(pub, "completed_generation", return_value=(manifest, identity)), \
         patch.object(pub, "_matrix", return_value=matrix):
        with pytest.raises(ValueError, match="QUERY_VECTOR_INVALID"):
            pub.search(tmp_path, "lib-1", None, bad_norm_client, "hello", top_k=2)

        res = pub.search(tmp_path, "lib-1", None, tie_client, "hello", top_k=2)
        assert res["generation"] == "b" * 64
        assert res["generation_id"] == "gen-1"
        assert res["revision_id"] == "rev-1"
        assert res["library_id"] == "lib-1"
        assert res["query_sha256"] == hashlib.sha256(b"hello").hexdigest()
        assert res["snapshot_sha256"] == "b" * 64
        assert "compatibility_sha256" in res
        assert "query_id" in res
        assert len(res["hits"]) == 2
        # Tie-break by window_fingerprint: wf-1 comes before wf-2
        assert res["hits"][0]["window_fingerprint"] == "wf-1"
        assert res["hits"][1]["window_fingerprint"] == "wf-2"
        hit = res["hits"][0]
        assert hit["relative_path"] == "b.mp4"
        assert hit["source_sha256"] == "2" * 64
        assert hit["evidence_class"] == "MATCHED"
        assert hit["binding_eligible"] is True
        assert isinstance(hit["score"], float)
        assert hit["rank"] == 1


def _make_cache_entry(manifest, identity, stat_tuple):
    return {
        "manifest": manifest,
        "identity": identity,
        "job_id": "job-1",
        "snapshot": None,
        "current_stat": None,
        "record_stat": None,
        "artifact_stats": {"vectors": stat_tuple},
        "matrix": None,
        "row_norms": None,
    }


def _write_vec_fixture(tmp_path, name, array):
    from types import SimpleNamespace

    vec_path = tmp_path / name
    raw = array.astype("<f4").tobytes()
    vec_path.write_bytes(raw)
    sha = hashlib.sha256(raw).hexdigest()
    artifact = SimpleNamespace(kind="vectors", relative_path=name, sha256=sha)
    identity = SimpleNamespace(expected_coverage=tuple({"w": i} for i in range(len(array))))
    return vec_path, artifact, identity


def test_generation_cache_lru_eviction_and_superseded_pruning(monkeypatch):
    monkeypatch.setattr(pub, "_GENERATION_CACHE_MAX_ENTRIES", 2)
    monkeypatch.setattr(pub, "_GENERATION_CACHE_MAX_MATRIX_BYTES", 1024 * 1024)
    k1 = ("/idx", "lib-1", "1" * 64)
    k1_new = ("/idx", "lib-1", "2" * 64)
    k2 = ("/idx", "lib-2", "3" * 64)
    k3 = ("/idx", "lib-3", "4" * 64)
    with pub._GENERATION_CACHE_LOCK:
        saved = dict(pub._GENERATION_CACHE)
        pub._GENERATION_CACHE.clear()
    try:
        pub._cache_store(k1, {"matrix": None, "row_norms": None})
        pub._cache_store(k1_new, {"matrix": None, "row_norms": None})
        assert k1 not in pub._GENERATION_CACHE
        assert k1_new in pub._GENERATION_CACHE

        pub._cache_store(k2, {"matrix": None, "row_norms": None})
        with pub._GENERATION_CACHE_LOCK:
            pub._cache_touch(k1_new)
        pub._cache_store(k3, {"matrix": None, "row_norms": None})
        assert isinstance(pub._GENERATION_CACHE, dict)
        assert set(pub._GENERATION_CACHE) == {k1_new, k3}
        assert k2 not in pub._GENERATION_CACHE
    finally:
        with pub._GENERATION_CACHE_LOCK:
            pub._GENERATION_CACHE.clear()
            pub._GENERATION_CACHE.update(saved)


def test_generation_cache_matrix_byte_cap_and_tamper_eviction(tmp_path, monkeypatch):
    from types import SimpleNamespace

    arr1 = np.array([[1.0, 0.0], [0.0, 1.0]], dtype="<f4")  # 16 bytes
    arr2 = np.array([[0.0, 1.0], [1.0, 0.0]], dtype="<f4")  # 16 bytes
    arr_big = np.ones((8, 4), dtype="<f4")  # 128 bytes
    p1, a1, id1 = _write_vec_fixture(tmp_path, "v1.bin", arr1)
    p2, a2, id2 = _write_vec_fixture(tmp_path, "v2.bin", arr2)
    p3, a3, id3 = _write_vec_fixture(tmp_path, "v3.bin", arr_big)
    m1 = SimpleNamespace(library_id="lib-1", sha256="a" * 64, artifacts=(a1,))
    m2 = SimpleNamespace(library_id="lib-2", sha256="b" * 64, artifacts=(a2,))
    m3 = SimpleNamespace(library_id="lib-3", sha256="c" * 64, artifacts=(a3,))
    k1 = (str(tmp_path.resolve()), "lib-1", "a" * 64)
    k2 = (str(tmp_path.resolve()), "lib-2", "b" * 64)
    k3 = (str(tmp_path.resolve()), "lib-3", "c" * 64)

    monkeypatch.setattr(pub, "_GENERATION_CACHE_MAX_ENTRIES", 8)
    monkeypatch.setattr(pub, "_GENERATION_CACHE_MAX_MATRIX_BYTES", 24)
    with pub._GENERATION_CACHE_LOCK:
        saved = dict(pub._GENERATION_CACHE)
        pub._GENERATION_CACHE.clear()
    try:
        pub._cache_store(k1, _make_cache_entry(m1, id1, pub._fstat_tuple(p1)))
        pub._cache_store(k2, _make_cache_entry(m2, id2, pub._fstat_tuple(p2)))
        pub._cache_store(k3, _make_cache_entry(m3, id3, pub._fstat_tuple(p3)))

        pub._matrix(tmp_path, m1, id1)
        assert k1 in pub._GENERATION_CACHE and pub._GENERATION_CACHE[k1]["row_norms"] is not None
        pub._matrix(tmp_path, m2, id2)
        assert k1 not in pub._GENERATION_CACHE
        assert k2 in pub._GENERATION_CACHE

        # Oversized single matrix must not breach the byte cap.
        pub._matrix(tmp_path, m3, id3)
        assert pub._GENERATION_CACHE[k3]["matrix"] is None
        total = sum(pub._entry_matrix_bytes(e) for e in pub._GENERATION_CACHE.values())
        assert total <= 24

        # Tampering with a cached vector file evicts the entry and raises VECTOR_CHANGED.
        p2.write_bytes(b"\x00" * 16)
        with pytest.raises(ValueError, match="VECTOR_CHANGED"):
            pub._matrix(tmp_path, m2, id2)
        assert k2 not in pub._GENERATION_CACHE
    finally:
        with pub._GENERATION_CACHE_LOCK:
            pub._GENERATION_CACHE.clear()
            pub._GENERATION_CACHE.update(saved)


def test_matrix_and_search_reject_zero_and_non_finite_vectors(tmp_path):
    from types import SimpleNamespace

    for bad_row in ([0.0, 0.0], [float("nan"), 1.0], [float("inf"), 1.0]):
        arr = np.array([[1.0, 0.0], bad_row], dtype="<f4")
        vec_path, artifact, identity = _write_vec_fixture(tmp_path, "bad.bin", arr)
        manifest = SimpleNamespace(
            library_id="lib-bad", sha256="d" * 64, artifacts=(artifact,),
            coverage_state="COMPLETE", excluded_occurrences=(),
        )
        with pytest.raises(ValueError, match="LIBRARY_VECTOR_INVALID"):
            pub._matrix(tmp_path, manifest, identity)

        bad_matrix = arr.copy()
        bad_matrix.setflags(write=False)
        search_identity = _synthetic_identity()
        with patch.object(pub, "completed_generation", return_value=(manifest, search_identity)), \
             patch.object(pub, "_matrix", return_value=bad_matrix):
            with pytest.raises(ValueError, match="LIBRARY_VECTOR_INVALID"):
                pub.search(tmp_path, "lib-bad", None, _BoundClient([1.0, 0.0]), "hello", top_k=1)


def test_search_matches_brute_force_reference_with_ties_and_multi_bindings(tmp_path):
    from types import SimpleNamespace
    from vip_fvs.video_retrieval import derive_video_space_id

    rng = np.random.default_rng(42)
    rows = 40
    dim = 16
    raw_matrix = rng.standard_normal((rows, dim))
    matrix = (raw_matrix / np.linalg.norm(raw_matrix, axis=1, keepdims=True)).astype("<f4")
    # Force exact ties across rows 3, 7, 15, and 29 (including multi-binding windows).
    tie_vec = np.array([1.0] + [0.0] * (dim - 1), dtype="<f4")
    for idx in (3, 7, 15, 29):
        matrix[idx] = tie_vec
    matrix.setflags(write=False)

    inventory = tuple(
        {
            "occurrence_id": f"occ-{i:02d}",
            "source_revision_id": f"srev-{i:02d}",
            "relative_path": f"v{i:02d}.mp4",
            "source_sha256": f"{i:064x}",
        }
        for i in range(rows + 5)
    )
    coverage = []
    for i in range(rows):
        if i in (7, 29):
            bindings = (
                {"occurrence_id": f"occ-{i + 1:02d}", "source_revision_id": f"srev-{i + 1:02d}"},
                {"occurrence_id": f"occ-{i:02d}", "source_revision_id": f"srev-{i:02d}"},
            )
        else:
            bindings = (
                {"occurrence_id": f"occ-{i:02d}", "source_revision_id": f"srev-{i:02d}"},
            )
        coverage.append({
            "window_fingerprint": f"wf-{rows - i:03d}",
            "expected_ordinal": i,
            "stream_index": 0,
            "start_pts": i * 100,
            "end_pts_exclusive": (i + 1) * 100,
            "timebase_num": 1,
            "timebase_den": 30,
            "occurrence_bindings": bindings,
        })
    space = _synthetic_space(dimension=dim)
    manifest = SimpleNamespace(sha256="e" * 64, coverage_state="COMPLETE", excluded_occurrences=())
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="gen-1", video_revision_id="rev-1",
        video_space_id=derive_video_space_id(space),
        video_policy_id="policy-1", runtime_identity="rt-1", space=space,
        declared_inventory=inventory, expected_coverage=tuple(coverage),
    )
    query_vec = np.zeros(dim, dtype=np.float64)
    query_vec[0] = 1.0
    client = _BoundClient(query_vec.tolist(), space=space)

    # Brute-force reference matching video_retrieval normalized inner-product scoring.
    ref_scores = np.clip(np.sum(matrix.astype(np.float64) * query_vec, axis=1, dtype=np.float64), -1.0, 1.0)
    ref_hits = pub._materialize_hits(identity, ref_scores, range(rows))
    ref_hits.sort(key=lambda h: (
        -h["score"], h["window_fingerprint"], h["occurrence_id"], h["source_revision_id"],
    ))

    with patch.object(pub, "completed_generation", return_value=(manifest, identity)), \
         patch.object(pub, "_matrix", return_value=matrix):
        for top_k in (1, 3, 5, 10):
            res = pub.search(tmp_path, "lib-parity", None, client, "query", top_k=top_k)
            expected = [dict(h, rank=idx) for idx, h in enumerate(ref_hits[:top_k], start=1)]
            assert res["hits"] == expected


def test_publish_hashes_artifacts_at_most_twice_and_rejects_pre_guard_tampering(tmp_path, monkeypatch):
    from persistent_local_index.video_persistence import (
        append_video_window,
        begin_video_finalization,
        build_video_identity,
        open_video_revision,
        resume_video_finalization,
        video_revision_paths,
    )
    from personal_library_examples import _generated_video_spec
    from vip_fvs.personal_library_indexing import VideoWindowUnit, _references, _unit_receipt
    from vip_fvs.personal_library_inventory import InventoryRoot, scan_inventory

    library_id = "lib_" + "b" * 32
    source_root = tmp_path / "source"
    source_root.mkdir()
    (source_root / "clip.mp4").write_bytes(b"synthetic-mp4-bytes")
    root = InventoryRoot.create(source_root, library_id)
    inventory = scan_inventory(root)
    entry = inventory.entries[0]
    spec, window, bindings = _generated_video_spec(entry, b"generated encoded frame")
    identity = build_video_identity(spec)
    index = tmp_path / "index"
    index.mkdir()
    paths = video_revision_paths(index, identity.video_generation_id, identity.video_revision_id)
    unit = VideoWindowUnit(entry=entry, window=window, occurrence_bindings=bindings)
    with open_video_revision(paths, identity, create=True) as store:
        append_video_window(
            store, unit.window, _unit_receipt(unit), unit.occurrence_bindings,
            np.array([0.6, 0.8], dtype=np.float32),
        )
        begin_video_finalization(store)
    resume_video_finalization(paths, identity)

    jobs = JobStore(tmp_path / "jobs.sqlite3")
    try:
        refs = _references(identity)
        job = jobs.create_job(library_id, unit_ids=tuple(refs))
        jobs.transition(job.job_id, "RUNNING", execution_id="exec-1")
        for unit_id, ref in refs.items():
            jobs.checkpoint(job.job_id, unit_id, artifact_ref=ref)
        jobs.transition(job.job_id, "COMPLETE")

        hash_passes = {"gen": 0, "verify": 0}
        orig_hash_once = pub._hash_artifact_once
        orig_verify = pub.verify_generation_artifacts

        def counted_hash_once(*args, **kwargs):
            hash_passes["gen"] += 1
            return orig_hash_once(*args, **kwargs)

        def counted_verify(*args, **kwargs):
            hash_passes["verify"] += 1
            return orig_verify(*args, **kwargs)

        monkeypatch.setattr(pub, "_hash_artifact_once", counted_hash_once)
        monkeypatch.setattr(pub, "verify_generation_artifacts", counted_verify)
        manifest = pub.publish(index, root, inventory, jobs, job.job_id, identity, expected_current=None)
        # 5 artifacts hashed once in _generation + 1 verify_generation_artifacts call inside publication_guard = 2 passes.
        assert hash_passes["gen"] == 5
        assert hash_passes["verify"] == 1

        # Tampering after scan_inventory and before publication_guard completes still fails closed.
        orig_scan = pub.scan_inventory

        def tamper_after_scan(*args, **kwargs):
            result = orig_scan(*args, **kwargs)
            paths.vectors.write_bytes(b"tampered")
            return result

        monkeypatch.setattr(pub, "scan_inventory", tamper_after_scan)
        with pytest.raises(ValueError, match="ARTIFACT"):
            pub.publish(index, root, inventory, jobs, job.job_id, identity, expected_current=manifest.sha256)
    finally:
        jobs.close()


def _binding_for(source):
    from vip_fvs.video_retrieval import video_space_binding_from_space

    return video_space_binding_from_space(
        source.runtime_identity, source.space, video_space_id=source.video_space_id,
    )


@pytest.mark.parametrize("case", [
    ([2.0, 0.0], [1.0, 0.0], "VIDEO_RETRIEVAL_WINDOW_EMBEDDING_INVALID", "LIBRARY_VECTOR_INVALID"),
    ([1.0 + 1e-4, 0.0], [1.0, 0.0], "VIDEO_RETRIEVAL_WINDOW_EMBEDDING_INVALID", "LIBRARY_VECTOR_INVALID"),
    ([0.5, 0.0], [1.0, 0.0], "VIDEO_RETRIEVAL_WINDOW_EMBEDDING_INVALID", "LIBRARY_VECTOR_INVALID"),
    ([0.0, 0.0], [1.0, 0.0], "VIDEO_RETRIEVAL_WINDOW_EMBEDDING_INVALID", "LIBRARY_VECTOR_INVALID"),
    ([float("nan"), 0.0], [1.0, 0.0], "VIDEO_RETRIEVAL_WINDOW_EMBEDDING_INVALID", "LIBRARY_VECTOR_INVALID"),
    ([float("inf"), 0.0], [1.0, 0.0], "VIDEO_RETRIEVAL_WINDOW_EMBEDDING_INVALID", "LIBRARY_VECTOR_INVALID"),
    ([1.0, 0.0], [float("nan"), 0.0], "VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID", "QUERY_VECTOR_INVALID"),
    ([1.0, 0.0], [float("inf"), 0.0], "VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID", "QUERY_VECTOR_INVALID"),
    ([1.0, 0.0], [0.0, 0.0], "VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID", "QUERY_VECTOR_INVALID"),
    ([1.0, 0.0], [1.0 + 2e-6, 0.0], "VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID", "QUERY_VECTOR_INVALID"),
    ([1.0, 0.0], [1.0, 0.0, 0.0], "VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID", "QUERY_VECTOR_INVALID"),
])
def test_search_rejects_invalid_window_and_query_vectors_matching_video_retrieval(tmp_path, case):
    from vip_fvs.video_retrieval import score_video_window_vectors

    first_row, query_vec, retrieval_err, search_err = case
    matrix = np.array([first_row, [0.0, 1.0]], dtype="<f4")
    matrix.setflags(write=False)
    manifest = _synthetic_manifest()
    identity = _synthetic_identity()
    client = _BoundClient(query_vec)
    binding = _binding_for(identity)

    with pytest.raises(ValueError, match=retrieval_err):
        score_video_window_vectors(np.asarray(query_vec, dtype=np.float64), matrix, binding)

    with patch.object(pub, "completed_generation", return_value=(manifest, identity)), \
         patch.object(pub, "_matrix", return_value=matrix):
        with pytest.raises(ValueError, match=search_err):
            pub.search(tmp_path, "lib-1", None, client, "hello", top_k=2)


def test_search_preserves_float64_boundary_norm_near_1e6(tmp_path):
    matrix = np.array([[1.0, 0.0], [0.0, 1.0]], dtype="<f4")
    matrix.setflags(write=False)
    manifest = _synthetic_manifest()
    identity = _synthetic_identity()
    # Within 1e-6 in float64; float32 cast would shift past 1e-6 for some values.
    near_unit = _BoundClient([1.0 + 9.5e-7, 0.0])

    with patch.object(pub, "completed_generation", return_value=(manifest, identity)), \
         patch.object(pub, "_matrix", return_value=matrix):
        res = pub.search(tmp_path, "lib-1", None, near_unit, "hello", top_k=1)
        assert res["hits"][0]["score"] == 1.0


_SPACE_FIELD_MUTATIONS = [
    ("schema_id", "vip07.video-space.v2"),
    ("d01_fingerprint", "0" * 64),
    ("representation_kind", "IMAGE"),
    ("model_identity", "other-model"),
    ("processor_identity", "other-processor"),
    ("encoder_contract_id", "other-encoder"),
    ("dimension", 3),
    ("dimension", True),
    ("dtype", "<f8"),
    ("normalization_tolerance", 1e-5),
    ("extra_field", "injected"),
]


def _mutated_space(base_space, mutation):
    field, value = mutation
    mutated = dict(base_space)
    mutated[field] = value
    return mutated


def _drifted_synthetic_identity(mutation):
    from vip_fvs.video_retrieval import derive_video_space_id

    field, value = mutation
    base_space = _synthetic_space()
    old_id = derive_video_space_id(base_space)
    if field == "runtime_identity":
        return _synthetic_identity(space=base_space, runtime_identity=value, video_space_id=old_id)
    if field == "video_space_id":
        return _synthetic_identity(space=base_space, runtime_identity="rt-1", video_space_id=value)
    return _synthetic_identity(
        space=_mutated_space(base_space, mutation),
        runtime_identity="rt-1",
        video_space_id=old_id,
    )


@pytest.mark.parametrize("mutation", [
    ("runtime_identity", "rt-other"),
    ("video_space_id", "0" * 64),
    *_SPACE_FIELD_MUTATIONS,
])
def test_search_rejects_space_or_runtime_mismatch_matching_video_retrieval(tmp_path, mutation):
    from vip_fvs.video_retrieval import validate_video_space_compatibility

    identity = _drifted_synthetic_identity(mutation)
    manifest = _synthetic_manifest()
    client = _BoundClient([1.0, 0.0])
    binding = _binding_for(client)

    with pytest.raises(ValueError, match="VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE"):
        validate_video_space_compatibility(identity.runtime_identity, identity.video_space_id, identity.space, binding)

    with patch.object(pub, "completed_generation", return_value=(manifest, identity)):
        with pytest.raises(ValueError, match="LIBRARY_CLIENT_PROFILE_MISMATCH"):
            pub.search(tmp_path, "lib-1", None, client, "hello", top_k=1)
    assert client.calls == 0


@pytest.mark.parametrize("mutation", _SPACE_FIELD_MUTATIONS)
def test_personal_local_rejects_each_space_field_retained_or_rehashed_id(tmp_path, mutation):
    from vip_fvs.personal_model_client import PersonalModelExecutionClient
    from vip_fvs.personal_production import production_profile, production_release
    from vip_fvs.video_retrieval import derive_video_space_id

    prod_space, _policy, prod_runtime = production_profile()
    old_id = derive_video_space_id(prod_space)
    mutated = _mutated_space(prod_space, mutation)
    manifest = _synthetic_manifest()
    client = PersonalModelExecutionClient(tmp_path / "owner.sock", production_release(), client_id="reader")
    try:
        for candidate_id in (old_id, derive_video_space_id(mutated)):
            drifted = _synthetic_identity(
                mode="PERSONAL_LOCAL",
                space=mutated,
                runtime_identity=prod_runtime,
                video_space_id=candidate_id,
            )
            with patch.object(pub, "completed_generation", return_value=(manifest, drifted)):
                with pytest.raises(ValueError, match="LIBRARY_CLIENT_PROFILE_MISMATCH"):
                    pub.search(tmp_path, "lib-1", None, client, "hello", top_k=1)
    finally:
        client.close()


def test_production_binding_matches_governing_video_persistence_space_id():
    from persistent_local_index.video_persistence import (
        VideoBuildSpec,
        _VIDEO_SPACE_DOMAIN,
        _domain_sha,
        build_video_identity,
        canonical_json_bytes,
    )
    from vip_fvs.personal_production import production_profile
    from vip_fvs.video_retrieval import derive_video_space_id

    prod_space, _policy, prod_runtime = production_profile()
    binding = pub._production_space_binding()
    expected_id = _domain_sha(_VIDEO_SPACE_DOMAIN, canonical_json_bytes(prod_space))
    assert binding.runtime_identity == prod_runtime
    assert binding.canonical_space() == prod_space
    assert binding.schema_id == "vip07.video-space.v1"
    assert binding.d01_fingerprint == prod_space["d01_fingerprint"]
    assert binding.video_space_id == expected_id
    assert derive_video_space_id(prod_space) == expected_id

    fixture_spec = VideoBuildSpec.synthetic_fixture()
    fixture_identity = build_video_identity(fixture_spec)
    assert derive_video_space_id(fixture_identity.space) == fixture_identity.video_space_id


def test_search_rejects_unbound_synthetic_client_and_unknown_or_mismatched_modes(tmp_path):
    from types import SimpleNamespace

    manifest = _synthetic_manifest()

    class UnboundClient:
        def embed_texts(self, texts, timeout=10):
            return [[1.0, 0.0]]

    class ProductionImageClient:
        _release = SimpleNamespace(production_images=True)

        def embed_texts(self, texts, timeout=10):
            return [[1.0, 0.0]]

    with patch.object(pub, "completed_generation", return_value=(manifest, _synthetic_identity())):
        with pytest.raises(ValueError, match="LIBRARY_CLIENT_PROFILE_MISMATCH"):
            pub.search(tmp_path, "lib-1", None, UnboundClient(), "hello", top_k=1)
        with pytest.raises(ValueError, match="LIBRARY_INDEX_PROFILE_MISMATCH"):
            pub.search(tmp_path, "lib-1", None, ProductionImageClient(), "hello", top_k=1)

    for bad_mode in ("REAL_EG2", "UNKNOWN", None):
        identity = _synthetic_identity(mode=bad_mode)
        with patch.object(pub, "completed_generation", return_value=(manifest, identity)):
            with pytest.raises(ValueError, match="LIBRARY_INDEX_PROFILE_MISMATCH"):
                pub.search(tmp_path, "lib-1", None, _BoundClient([1.0, 0.0]), "hello", top_k=1)


def test_personal_local_search_delegates_space_and_norm_checks(tmp_path):
    from vip_fvs.personal_model_client import PersonalModelExecutionClient
    from vip_fvs.personal_production import production_profile, production_release

    prod_space, _policy, prod_runtime = production_profile()
    prod_binding = pub._production_space_binding()
    manifest = _synthetic_manifest()
    unit_row = np.zeros((1, 768), dtype="<f4")
    unit_row[0, 0] = 1.0
    unit_row.setflags(write=False)

    valid_identity = _synthetic_identity(
        mode="PERSONAL_LOCAL",
        space=dict(prod_space),
        runtime_identity=prod_runtime,
        video_space_id=prod_binding.video_space_id,
    )
    client = PersonalModelExecutionClient(tmp_path / "owner.sock", production_release(), client_id="reader")
    try:
        with patch.object(pub, "completed_generation", return_value=(manifest, valid_identity)), \
             patch.object(pub, "_matrix", return_value=unit_row), \
             patch.object(client, "embed_texts", return_value=[[1.0] + [0.0] * 767]):
            res = pub.search(tmp_path, "lib-1", None, client, "hello", top_k=1)
            assert len(res["hits"]) == 1
            assert res["hits"][0]["score"] == 1.0

        bad_matrix = np.zeros((1, 768), dtype="<f4")
        bad_matrix[0, 0] = 2.0
        bad_matrix.setflags(write=False)
        with patch.object(pub, "completed_generation", return_value=(manifest, valid_identity)), \
             patch.object(pub, "_matrix", return_value=bad_matrix), \
             patch.object(client, "embed_texts", return_value=[[1.0] + [0.0] * 767]):
            with pytest.raises(ValueError, match="LIBRARY_VECTOR_INVALID"):
                pub.search(tmp_path, "lib-1", None, client, "hello", top_k=1)

        drifted = _synthetic_identity(
            mode="PERSONAL_LOCAL",
            space=dict(prod_space, encoder_contract_id="drifted-contract"),
            runtime_identity=prod_runtime,
            video_space_id=prod_binding.video_space_id,
        )
        with patch.object(pub, "completed_generation", return_value=(manifest, drifted)):
            with pytest.raises(ValueError, match="LIBRARY_CLIENT_PROFILE_MISMATCH"):
                pub.search(tmp_path, "lib-1", None, client, "hello", top_k=1)

        bad_id = _synthetic_identity(
            mode="PERSONAL_LOCAL",
            space=dict(prod_space),
            runtime_identity=prod_runtime,
            video_space_id="0" * 64,
        )
        with patch.object(pub, "completed_generation", return_value=(manifest, bad_id)):
            with pytest.raises(ValueError, match="LIBRARY_CLIENT_PROFILE_MISMATCH"):
                pub.search(tmp_path, "lib-1", None, client, "hello", top_k=1)

        with patch.object(pub, "completed_generation", return_value=(manifest, valid_identity)):
            with pytest.raises(ValueError, match="LIBRARY_CLIENT_PROFILE_MISMATCH"):
                pub.search(tmp_path, "lib-1", None, _BoundClient([1.0] + [0.0] * 767), "hello", top_k=1)
    finally:
        client.close()


def test_search_rejects_forged_noncanonical_id_and_self_consistent_altered_space(tmp_path):
    from vip_fvs.video_retrieval import derive_video_space_id

    manifest = _synthetic_manifest()
    forged_id = "f" * 64
    forged_identity = _synthetic_identity(video_space_id=forged_id)
    forged_client = _BoundClient([1.0, 0.0], video_space_id=forged_id)
    with patch.object(pub, "completed_generation", return_value=(manifest, forged_identity)):
        with pytest.raises(ValueError, match="LIBRARY_CLIENT_PROFILE_MISMATCH"):
            pub.search(tmp_path, "lib-1", None, forged_client, "hello", top_k=1)

    altered_space = _synthetic_space(encoder_contract_id="altered-encoder")
    rehashed_identity = _synthetic_identity(
        space=altered_space,
        video_space_id=derive_video_space_id(altered_space),
    )
    valid_client = _BoundClient([1.0, 0.0])
    with patch.object(pub, "completed_generation", return_value=(manifest, rehashed_identity)):
        with pytest.raises(ValueError, match="LIBRARY_CLIENT_PROFILE_MISMATCH"):
            pub.search(tmp_path, "lib-1", None, valid_client, "hello", top_k=1)
    assert valid_client.calls == 0

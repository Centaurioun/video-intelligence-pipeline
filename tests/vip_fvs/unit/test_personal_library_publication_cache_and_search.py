from __future__ import annotations

import hashlib
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest

from test_personal_library_publication_rcs import (
    _BoundClient,
    _synthetic_identity,
    _synthetic_space,
)
from vip_fvs import personal_library_publication as pub
from vip_fvs.personal_library_jobs import JobStore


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
    for bad_row in ([0.0, 0.0], [float("nan"), 1.0], [float("inf"), 1.0]):
        arr = np.array([[1.0, 0.0], bad_row], dtype="<f4")
        _vec_path, artifact, identity = _write_vec_fixture(tmp_path, "bad.bin", arr)
        manifest = SimpleNamespace(
            library_id="lib-bad", sha256="d" * 64, artifacts=(artifact,),
            coverage_state="COMPLETE", excluded_occurrences=(),
        )
        with pytest.raises(ValueError, match="LIBRARY_VECTOR_INVALID"):
            pub._matrix(tmp_path, manifest, identity)

        bad_matrix = arr.copy()
        bad_matrix.setflags(write=False)
        search_identity = _synthetic_identity()
        empty_snapshot = SimpleNamespace(entries=())
        with patch.object(pub, "completed_generation_with_inventory", return_value=(manifest, search_identity, empty_snapshot)), \
             patch.object(pub, "_matrix", return_value=bad_matrix):
            with pytest.raises(ValueError, match="LIBRARY_VECTOR_INVALID"):
                pub.search(tmp_path, "lib-bad", None, _BoundClient([1.0, 0.0]), "hello", top_k=1)


def _parity_fixture(rows: int, dim: int):
    from vip_fvs.video_retrieval import derive_video_space_id

    rng = np.random.default_rng(42)
    raw_matrix = rng.standard_normal((rows, dim))
    matrix = (raw_matrix / np.linalg.norm(raw_matrix, axis=1, keepdims=True)).astype("<f4")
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
    coverage = tuple(
        {
            "window_fingerprint": f"wf-{rows - i:03d}",
            "expected_ordinal": i,
            "stream_index": 0,
            "start_pts": i * 100,
            "end_pts_exclusive": (i + 1) * 100,
            "timebase_num": 1,
            "timebase_den": 30,
            "occurrence_bindings": (
                (
                    {"occurrence_id": f"occ-{i + 1:02d}", "source_revision_id": f"srev-{i + 1:02d}"},
                    {"occurrence_id": f"occ-{i:02d}", "source_revision_id": f"srev-{i:02d}"},
                )
                if i in (7, 29)
                else ({"occurrence_id": f"occ-{i:02d}", "source_revision_id": f"srev-{i:02d}"},)
            ),
        }
        for i in range(rows)
    )
    space = _synthetic_space(dimension=dim)
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="gen-1", video_revision_id="rev-1",
        video_space_id=derive_video_space_id(space),
        video_policy_id="policy-1", runtime_identity="rt-1", space=space,
        declared_inventory=inventory, expected_coverage=coverage,
    )
    snapshot = SimpleNamespace(
        entries=tuple(
            SimpleNamespace(
                occurrence_id=m["occurrence_id"],
                source_revision_id=m["source_revision_id"],
                relative_path=m["relative_path"],
                sha256=m["source_sha256"],
            )
            for m in inventory
        ),
    )
    return matrix, space, identity, snapshot


def test_search_matches_brute_force_reference_with_ties_and_multi_bindings(tmp_path):
    rows, dim = 40, 16
    matrix, space, identity, snapshot = _parity_fixture(rows, dim)
    manifest = SimpleNamespace(sha256="e" * 64, coverage_state="COMPLETE", excluded_occurrences=())
    query_vec = np.zeros(dim, dtype=np.float64)
    query_vec[0] = 1.0
    client = _BoundClient(query_vec.tolist(), space=space)

    ref_scores = np.clip(np.sum(matrix.astype(np.float64) * query_vec, axis=1, dtype=np.float64), -1.0, 1.0)
    ref_hits = pub._materialize_hits(identity, ref_scores, range(rows), snapshot)
    ref_hits.sort(key=lambda h: (
        -h["score"], h["window_fingerprint"], h["occurrence_id"], h["source_revision_id"],
    ))

    with patch.object(pub, "completed_generation_with_inventory", return_value=(manifest, identity, snapshot)), \
         patch.object(pub, "_matrix", return_value=matrix):
        for top_k in (1, 3, 5, 10):
            res = pub.search(tmp_path, "lib-parity", None, client, "query", top_k=top_k)
            expected = [dict(h, rank=idx) for idx, h in enumerate(ref_hits[:top_k], start=1)]
            assert res["hits"] == expected
            assert all(h["relative_path"].endswith(".mp4") for h in res["hits"])


def _build_sealed_unit_fixture(tmp_path):
    from persistent_local_index.video_persistence import (
        append_video_window,
        begin_video_finalization,
        build_video_identity,
        open_video_revision,
        resume_video_finalization,
        video_revision_paths,
    )
    from personal_library_examples import _generated_video_spec
    from vip_fvs.personal_library_indexing import VideoWindowUnit, _unit_receipt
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
    return library_id, root, inventory, identity, index, paths


def test_publish_hashes_artifacts_at_most_twice_and_rejects_pre_guard_tampering(tmp_path, monkeypatch):
    from vip_fvs.personal_library_indexing import _references

    library_id, root, inventory, identity, index, paths = _build_sealed_unit_fixture(tmp_path)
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
        assert hash_passes["gen"] == 5
        assert hash_passes["verify"] == 1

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

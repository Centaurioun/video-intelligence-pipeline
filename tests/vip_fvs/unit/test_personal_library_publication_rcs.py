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


def test_search_norm_tolerance_atol_1e6(tmp_path):
    from types import SimpleNamespace

    matrix = np.array([[1.0, 0.0], [0.0, 1.0]], dtype="<f4")
    matrix.setflags(write=False)

    manifest = SimpleNamespace(
        sha256="b" * 64,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
    )
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="gen-1",
        video_revision_id="rev-1",
        video_space_id="space-1",
        video_policy_id="policy-1",
        runtime_identity="rt-1",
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

    class BadNormClient:
        def embed_texts(self, texts, timeout=10):
            return [[1.0 + 1e-4, 0.0]]

    class TieClient:
        def embed_texts(self, texts, timeout=10):
            inv = 1.0 / np.sqrt(2.0)
            return [[inv, inv]]

    with patch.object(pub, "completed_generation", return_value=(manifest, identity)), \
         patch.object(pub, "_matrix", return_value=matrix):
        with pytest.raises(ValueError, match="QUERY_VECTOR_INVALID"):
            pub.search(tmp_path, "lib-1", None, BadNormClient(), "hello", top_k=2)

        res = pub.search(tmp_path, "lib-1", None, TieClient(), "hello", top_k=2)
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


def test_matrix_uses_read_only_memmap_and_rejects_tampered_vectors(tmp_path):
    from types import SimpleNamespace

    vec_path = tmp_path / "vectors.bin"
    data = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]], dtype="<f4")
    raw = data.tobytes()
    vec_path.write_bytes(raw)
    sha = hashlib.sha256(raw).hexdigest()
    artifact = SimpleNamespace(kind="vectors", relative_path="vectors.bin", sha256=sha)
    manifest = SimpleNamespace(library_id="lib-mmap", sha256="c" * 64, artifacts=(artifact,))
    identity = SimpleNamespace(expected_coverage=({"w": 1}, {"w": 2}))
    key = (str(tmp_path.resolve()), "lib-mmap", "c" * 64)
    stat_tuple = pub._fstat_tuple(vec_path)
    pub._cache_put(key, {
        "manifest": manifest,
        "identity": identity,
        "job_id": "job-mmap",
        "snapshot": None,
        "current_stat": None,
        "record_stat": None,
        "artifact_stats": {"vectors": stat_tuple},
        "matrix": None,
        "row_norms": None,
    })
    try:
        m1 = pub._matrix(tmp_path, manifest, identity)
        assert isinstance(m1, np.memmap)
        assert not m1.flags.writeable
        assert m1.shape == (2, 3)
        assert pub._matrix(tmp_path, manifest, identity) is m1
        # Tamper with vector bytes on disk (changing size/mtime so _fstat_tuple changes)
        tampered = np.array([[0.5, 0.5, 0.0], [0.0, 1.0, 0.0]], dtype="<f4").tobytes() + b"\x00\x00\x00\x00"
        vec_path.write_bytes(tampered)
        with pytest.raises(ValueError, match="VECTOR_CHANGED"):
            pub._matrix(tmp_path, manifest, identity)
    finally:
        with pub._GENERATION_CACHE_LOCK:
            entry = pub._GENERATION_CACHE.pop(key, None)
            pub._release_cache_entry(entry)


def test_generation_cache_lru_eviction_bounds_size_and_closes_memmap_fds(tmp_path, monkeypatch):
    from types import SimpleNamespace

    monkeypatch.setattr(pub, "_GENERATION_CACHE_MAX_ENTRIES", 2)
    with pub._GENERATION_CACHE_LOCK:
        for entry in list(pub._GENERATION_CACHE.values()):
            pub._release_cache_entry(entry)
        pub._GENERATION_CACHE.clear()

    fd_dir = Path("/proc/self/fd")
    baseline_fds = len(list(fd_dir.iterdir())) if fd_dir.exists() else None
    opened_memmaps = []
    keys = []
    try:
        for idx in range(5):
            digest = f"{idx:064x}"
            vec_path = tmp_path / f"vec_{idx}.bin"
            raw = np.array([[1.0, float(idx)], [0.0, 1.0]], dtype="<f4").tobytes()
            vec_path.write_bytes(raw)
            sha = hashlib.sha256(raw).hexdigest()
            artifact = SimpleNamespace(kind="vectors", relative_path=vec_path.name, sha256=sha)
            manifest = SimpleNamespace(library_id=f"lib-{idx}", sha256=digest, artifacts=(artifact,))
            identity = SimpleNamespace(expected_coverage=({"w": 1}, {"w": 2}))
            key = (str(tmp_path.resolve()), f"lib-{idx}", digest)
            keys.append(key)
            pub._cache_put(key, {
                "manifest": manifest,
                "identity": identity,
                "job_id": f"job-{idx}",
                "snapshot": None,
                "current_stat": None,
                "record_stat": None,
                "artifact_stats": {"vectors": pub._fstat_tuple(vec_path)},
                "matrix": None,
                "row_norms": None,
            })
            mm = pub._matrix(tmp_path, manifest, identity)
            assert isinstance(mm, np.memmap)
            opened_memmaps.append(mm)
            assert len(pub._GENERATION_CACHE) <= 2

        # First 3 memmaps were evicted and must have their underlying mmap closed
        assert len(pub._GENERATION_CACHE) == 2
        for evicted_mm in opened_memmaps[:3]:
            assert evicted_mm._mmap.closed
        for live_mm in opened_memmaps[3:]:
            assert not live_mm._mmap.closed
    finally:
        with pub._GENERATION_CACHE_LOCK:
            for key in keys:
                entry = pub._GENERATION_CACHE.pop(key, None)
                pub._release_cache_entry(entry)
    if baseline_fds is not None:
        assert len(list(fd_dir.iterdir())) <= baseline_fds


def _build_tie_parity_fixture(tmp_path, *, n_rows: int = 200, dim: int = 16):
    from types import SimpleNamespace

    rng = np.random.default_rng(42)
    raw_vecs = rng.normal(size=(n_rows, dim)).astype("<f4")
    q = np.zeros(dim, dtype=np.float64)
    q[0] = 1.0
    for tied_row in (5, 42, 99, 150, 199):
        raw_vecs[tied_row] = np.zeros(dim, dtype="<f4")
        raw_vecs[tied_row, 0] = 0.8
        raw_vecs[tied_row, 1] = 0.6

    vec_path = tmp_path / "vectors.bin"
    raw = raw_vecs.tobytes()
    vec_path.write_bytes(raw)
    artifact = SimpleNamespace(
        kind="vectors",
        relative_path="vectors.bin",
        sha256=hashlib.sha256(raw).hexdigest(),
    )
    manifest = SimpleNamespace(
        library_id="lib-tie",
        sha256="d" * 64,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
        artifacts=(artifact,),
    )
    declared_inventory = tuple(
        {
            "occurrence_id": f"occ-{i:03d}",
            "source_revision_id": f"srev-{i:03d}",
            "relative_path": f"clip_{i:03d}.mp4",
            "source_sha256": f"{i:064x}",
        }
        for i in range(n_rows)
    )
    expected_coverage = tuple(
        {
            "window_fingerprint": f"wf-{n_rows - i:04d}",
            "expected_ordinal": i,
            "stream_index": 0,
            "start_pts": i * 30,
            "end_pts_exclusive": (i + 1) * 30,
            "timebase_num": 1,
            "timebase_den": 30,
            "occurrence_bindings": (
                (
                    {"occurrence_id": "occ-042", "source_revision_id": "srev-042"},
                    {"occurrence_id": "occ-043", "source_revision_id": "srev-043"},
                )
                if i == 42
                else ({"occurrence_id": f"occ-{i:03d}", "source_revision_id": f"srev-{i:03d}"},)
            ),
        }
        for i in range(n_rows)
    )
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="gen-tie",
        video_revision_id="rev-tie",
        video_space_id="space-tie",
        video_policy_id="policy-tie",
        runtime_identity="rt-tie",
        declared_inventory=declared_inventory,
        expected_coverage=expected_coverage,
    )
    return raw_vecs, q, vec_path, manifest, identity


def _brute_force_reference_hits(raw_vecs, q, expected_coverage, top_k: int):
    ref_lengths = np.linalg.norm(raw_vecs.astype(np.float64), axis=1)
    ref_scores = np.clip((raw_vecs.astype(np.float64) @ q) / (ref_lengths * np.linalg.norm(q)), -1.0, 1.0)
    ref_hits = [
        (
            -float(ref_scores[row]),
            win["window_fingerprint"],
            b["occurrence_id"],
            b["source_revision_id"],
            len(win["occurrence_bindings"]) == 1,
        )
        for row, win in enumerate(expected_coverage)
        for b in win["occurrence_bindings"]
    ]
    ref_hits.sort()
    return ref_hits[:top_k]


def test_search_argpartition_exact_parity_with_ties_and_multi_binding(tmp_path):
    raw_vecs, q, vec_path, manifest, identity = _build_tie_parity_fixture(tmp_path)

    class FixedClient:
        def embed_texts(self, texts, timeout=10):
            return [q.tolist()]

    key = (str(tmp_path.resolve()), "lib-tie", "d" * 64)
    pub._cache_put(key, {
        "manifest": manifest,
        "identity": identity,
        "job_id": "job-tie",
        "snapshot": None,
        "current_stat": None,
        "record_stat": None,
        "artifact_stats": {"vectors": pub._fstat_tuple(vec_path)},
        "matrix": None,
        "row_norms": None,
    })
    try:
        with patch.object(pub, "completed_generation", return_value=(manifest, identity)):
            res = pub.search(tmp_path, "lib-tie", None, FixedClient(), "query", top_k=5)
        expected_keys = _brute_force_reference_hits(raw_vecs, q, identity.expected_coverage, top_k=5)
        actual_keys = [
            (-h["score"], h["window_fingerprint"], h["occurrence_id"], h["source_revision_id"], h["binding_eligible"])
            for h in res["hits"]
        ]
        assert actual_keys == expected_keys
        assert [h["rank"] for h in res["hits"]] == [1, 2, 3, 4, 5]
    finally:
        with pub._GENERATION_CACHE_LOCK:
            entry = pub._GENERATION_CACHE.pop(key, None)
            pub._release_cache_entry(entry)


def test_completed_generation_with_inventory_uses_single_checkpoint_query(tmp_path):
    from types import SimpleNamespace

    store = JobStore(tmp_path / "jobs.sqlite3")
    try:
        lib_id = "lib_" + "a" * 32
        job = store.create_job(lib_id, unit_ids=("wf-1", "wf-2"))
        store.transition(job.job_id, "RUNNING", execution_id="exec-1")
        store.checkpoint(job.job_id, "wf-1", artifact_ref="ref-1")
        store.checkpoint(job.job_id, "wf-2", artifact_ref="ref-2")
        store.transition(job.job_id, "COMPLETE")

        manifest = SimpleNamespace(sha256="e" * 64)
        identity = SimpleNamespace(expected_coverage=())
        snapshot = SimpleNamespace(entries=())
        queries = []
        store._db.set_trace_callback(queries.append)
        try:
            with patch.object(pub, "_load_with_snapshot", return_value=(manifest, identity, job.job_id, snapshot)), \
                 patch.object(pub, "_references", return_value={"wf-1": "ref-1", "wf-2": "ref-2"}):
                got_manifest, got_identity, got_snapshot = pub.completed_generation_with_inventory(tmp_path, lib_id, store)
        finally:
            store._db.set_trace_callback(None)
        assert (got_manifest, got_identity, got_snapshot) == (manifest, identity, snapshot)
        checkpoint_queries = [q for q in queries if "job_checkpoints" in q]
        assert len(checkpoint_queries) == 1
    finally:
        store.close()


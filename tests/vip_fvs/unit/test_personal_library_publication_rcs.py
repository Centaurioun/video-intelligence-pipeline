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


def test_search_window_budget_top_k_prevents_duplicate_crowding(tmp_path):
    from types import SimpleNamespace

    matrix = np.array(
        [
            [1.0, 0.0],
            [0.8, 0.6],
            [0.0, 1.0],
        ],
        dtype="<f4",
    )
    matrix.setflags(write=False)

    manifest = SimpleNamespace(
        sha256="c" * 64,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
    )
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="gen-dup",
        video_revision_id="rev-dup",
        video_space_id="space-dup",
        video_policy_id="policy-dup",
        runtime_identity="rt-dup",
        declared_inventory=(
            {
                "occurrence_id": "occ-a1",
                "source_revision_id": "srev-a1",
                "relative_path": "copy1/clip.mp4",
                "source_sha256": "1" * 64,
            },
            {
                "occurrence_id": "occ-a2",
                "source_revision_id": "srev-a2",
                "relative_path": "copy2/clip.mp4",
                "source_sha256": "1" * 64,
            },
            {
                "occurrence_id": "occ-b1",
                "source_revision_id": "srev-b1",
                "relative_path": "distinct/b.mp4",
                "source_sha256": "2" * 64,
            },
            {
                "occurrence_id": "occ-c1",
                "source_revision_id": "srev-c1",
                "relative_path": "distinct/c.mp4",
                "source_sha256": "3" * 64,
            },
        ),
        expected_coverage=(
            {
                "window_fingerprint": "wf-a",
                "expected_ordinal": 0,
                "stream_index": 0,
                "start_pts": 0,
                "end_pts_exclusive": 100,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": (
                    {"occurrence_id": "occ-a2", "source_revision_id": "srev-a2"},
                    {"occurrence_id": "occ-a1", "source_revision_id": "srev-a1"},
                ),
            },
            {
                "window_fingerprint": "wf-b",
                "expected_ordinal": 1,
                "stream_index": 0,
                "start_pts": 100,
                "end_pts_exclusive": 200,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": (
                    {"occurrence_id": "occ-b1", "source_revision_id": "srev-b1"},
                ),
            },
            {
                "window_fingerprint": "wf-c",
                "expected_ordinal": 2,
                "stream_index": 0,
                "start_pts": 200,
                "end_pts_exclusive": 300,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": (
                    {"occurrence_id": "occ-c1", "source_revision_id": "srev-c1"},
                ),
            },
        ),
    )

    class QueryClient:
        def embed_texts(self, texts, timeout=10):
            return [[1.0, 0.0]]

    with patch.object(pub, "completed_generation", return_value=(manifest, identity)), \
         patch.object(pub, "_matrix", return_value=matrix):
        res = pub.search(tmp_path, "lib-dup", None, QueryClient(), "duplicate check", top_k=2)

    hits = res["hits"]
    assert [(h["window_fingerprint"], h["occurrence_id"], h["rank"]) for h in hits] == [
        ("wf-a", "occ-a1", 1),
        ("wf-a", "occ-a2", 1),
        ("wf-b", "occ-b1", 2),
    ]
    assert hits[0]["binding_eligible"] is False
    assert hits[1]["binding_eligible"] is False
    assert hits[2]["binding_eligible"] is True
    assert hits[0]["relative_path"] == "copy1/clip.mp4"
    assert hits[1]["relative_path"] == "copy2/clip.mp4"
    assert hits[2]["relative_path"] == "distinct/b.mp4"
    assert hits[0]["source_sha256"] == "1" * 64
    assert hits[2]["source_sha256"] == "2" * 64


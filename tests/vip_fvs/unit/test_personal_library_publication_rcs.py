from __future__ import annotations

import hashlib
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest

from vip_fvs import personal_library_publication as pub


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
        assert "relative_path" not in hit
        assert "relative_path" not in res["hits"][1]
        assert hit["source_sha256"] == "2" * 64
        assert hit["evidence_class"] == "MATCHED"
        assert hit["binding_eligible"] is True
        assert isinstance(hit["score"], float)
        assert hit["rank"] == 1

        res_with_paths = pub.search(
            tmp_path, "lib-1", None, TieClient(), "hello", top_k=2, include_relative_path=True
        )
        assert [h["relative_path"] for h in res_with_paths["hits"]] == ["b.mp4", "a.mp4"]


class _ScopePolicy:
    def __init__(self, allowed_ids, allow_relative_path):
        self._ids = frozenset(allowed_ids)
        self.allow_relative_path = allow_relative_path

    def __contains__(self, item) -> bool:
        return item in self._ids


def _path_gate_manifest_and_identity():
    from types import SimpleNamespace

    manifest = SimpleNamespace(
        sha256="c" * 64,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
    )
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="gen-path-1",
        video_revision_id="rev-path-1",
        video_space_id="space-path-1",
        video_policy_id="policy-path-1",
        runtime_identity="rt-path-1",
        declared_inventory=(
            {
                "occurrence_id": "occ-1",
                "source_revision_id": "srev-1",
                "relative_path": "private/family/clip-a.mp4",
                "source_sha256": "1" * 64,
            },
            {
                "occurrence_id": "occ-2",
                "source_revision_id": "srev-2",
                "relative_path": "private/family/clip-b.mp4",
                "source_sha256": "2" * 64,
            },
        ),
        expected_coverage=(
            {
                "window_fingerprint": "wf-1",
                "expected_ordinal": 0,
                "stream_index": 0,
                "start_pts": 0,
                "end_pts_exclusive": 90,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": (
                    {"occurrence_id": "occ-1", "source_revision_id": "srev-1"},
                ),
            },
            {
                "window_fingerprint": "wf-2",
                "expected_ordinal": 1,
                "stream_index": 0,
                "start_pts": 90,
                "end_pts_exclusive": 180,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": (
                    {"occurrence_id": "occ-2", "source_revision_id": "srev-2"},
                ),
            },
        ),
    )
    return manifest, identity


def _path_gate_client():
    from types import SimpleNamespace

    return SimpleNamespace(client_id="path-gate-client", embed_texts=lambda texts, timeout=10: [[1.0, 0.0]])


@pytest.fixture
def path_gate_service(tmp_path, monkeypatch):
    from vip_fvs.personal_library_jobs import JobStore
    from vip_fvs.personal_library_management import LibraryManagement
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry

    manifest, identity = _path_gate_manifest_and_identity()
    matrix = np.array([[1.0, 0.0], [0.6, 0.8]], dtype="<f4")
    matrix.setflags(write=False)
    monkeypatch.setattr(pub, "_completed_generation_for_caller", lambda *_a: (manifest, identity, "c" * 64))
    monkeypatch.setattr(pub, "_matrix", lambda *_a, **_kw: matrix)

    registry = PersonalLibraryRegistry(tmp_path / "registry")
    jobs = JobStore(tmp_path / "jobs")
    folder = tmp_path / "generated"
    folder.mkdir()
    service = LibraryManagement(registry, jobs, tmp_path / "index", (folder,), client=_path_gate_client())
    lib_id = service.desktop("library_create", {"path": str(folder)})["library_id"]
    try:
        yield service, lib_id
    finally:
        registry.close()
        jobs.close()


def test_publication_search_path_gate_preserves_pagination_and_rejects_non_bool(tmp_path, monkeypatch):
    manifest, identity = _path_gate_manifest_and_identity()
    matrix = np.array([[1.0, 0.0], [0.6, 0.8]], dtype="<f4")
    matrix.setflags(write=False)
    client = _path_gate_client()

    with patch.object(pub, "_completed_generation_for_caller", return_value=(manifest, identity, "c" * 64)), \
         patch.object(pub, "_matrix", return_value=matrix):
        moment_default = pub.search(tmp_path, "lib-1", None, client, "dance", top_k=1, offset=1)
        video_default = pub.search(tmp_path, "lib-1", None, client, "dance", top_k=2, mode="VIDEO")
        moment_with_paths = pub.search(
            tmp_path, "lib-1", None, client, "dance", top_k=1, offset=1, include_relative_path=True
        )

    assert moment_default["total"] == 2
    assert len(moment_default["hits"]) == 1
    assert moment_default["hits"][0]["rank"] == 2
    assert moment_default["hits"][0]["occurrence_id"] == "occ-2"
    assert "relative_path" not in moment_default["hits"][0]
    assert all("relative_path" not in h for h in video_default["hits"])

    assert moment_with_paths["total"] == 2
    assert moment_with_paths["hits"][0]["rank"] == 2
    assert moment_with_paths["hits"][0]["relative_path"] == "private/family/clip-b.mp4"

    for bad_value in (1, 0, "true", None, []):
        with pytest.raises(ValueError, match="LIBRARY_QUERY_INVALID"):
            pub.search(
                tmp_path, "lib-1", None, client, "dance", top_k=1, include_relative_path=bad_value
            )


def _assert_hits_omit_relative_path(result):
    for hit in result["hits"]:
        assert "relative_path" not in hit


def test_library_management_dispatch_desktop_and_mcp_path_gating(path_gate_service):
    service, lib_id = path_gate_service
    args = {"library_id": lib_id, "query": "dance", "top_k": 2}

    desktop_res = service.desktop("library_search", args)
    assert [h["relative_path"] for h in desktop_res["hits"]] == [
        "private/family/clip-a.mp4",
        "private/family/clip-b.mp4",
    ]

    scoped_set = service._dispatch("library_search", args, scope=frozenset({lib_id}))
    scoped_denied = service._dispatch("library_search", args, scope=_ScopePolicy({lib_id}, False))
    scoped_non_bool = service._dispatch("library_search", args, scope=_ScopePolicy({lib_id}, "yes"))
    scoped_allowed = service._dispatch("library_search", args, scope=_ScopePolicy({lib_id}, True))

    _assert_hits_omit_relative_path(scoped_set)
    _assert_hits_omit_relative_path(scoped_denied)
    _assert_hits_omit_relative_path(scoped_non_bool)
    assert [h["relative_path"] for h in scoped_allowed["hits"]] == [
        "private/family/clip-a.mp4",
        "private/family/clip-b.mp4",
    ]

    mcp_default = service.mcp_handlers(frozenset({lib_id}))["library_search"](
        library_id=lib_id, query="dance", top_k=2, compact=False
    )
    mcp_non_bool = service.mcp_handlers(
        frozenset({lib_id}), allow_relative_path="yes"
    )["library_search"](library_id=lib_id, query="dance", top_k=2, compact=False)
    mcp_allowed_verbose = service.mcp_handlers(
        frozenset({lib_id}), allow_relative_path=True
    )["library_search"](library_id=lib_id, query="dance", top_k=2, compact=False)
    mcp_allowed_compact = service.mcp_handlers(
        frozenset({lib_id}), allow_relative_path=True
    )["library_search"](library_id=lib_id, query="dance", top_k=2, compact=True)

    _assert_hits_omit_relative_path(mcp_default)
    _assert_hits_omit_relative_path(mcp_non_bool)
    assert [h["relative_path"] for h in mcp_allowed_verbose["hits"]] == [
        "private/family/clip-a.mp4",
        "private/family/clip-b.mp4",
    ]
    _assert_hits_omit_relative_path(mcp_allowed_compact)


_EXPECTED_HIT_KEYS = frozenset({
    "score",
    "generation_id",
    "revision_id",
    "video_space_id",
    "window_fingerprint",
    "expected_ordinal",
    "vector_row_id",
    "stream_index",
    "start_pts",
    "end_pts_exclusive",
    "timebase_num",
    "timebase_den",
    "occurrence_id",
    "source_revision_id",
    "source_sha256",
    "evidence_class",
    "binding_eligible",
    "rank",
})


def _duplicate_clip_identity():
    from types import SimpleNamespace

    dup_sha, distinct_sha = "1" * 64, "2" * 64
    manifest = SimpleNamespace(sha256="d" * 64, coverage_state="COMPLETE", excluded_occurrences=())
    inv_rows = (
        ("occ-c", "srev-3", "copies/c.mp4", dup_sha),
        ("occ-a", "srev-2", "copies/a2.mp4", dup_sha),
        ("occ-a", "srev-1", "copies/a1.mp4", dup_sha),
        ("occ-d", "srev-4", "distinct/d.mp4", distinct_sha),
    )
    declared_inventory = tuple(
        {"occurrence_id": occ, "source_revision_id": rev, "relative_path": rel, "source_sha256": sha}
        for occ, rev, rel, sha in inv_rows
    )
    dup_bindings = tuple(
        {"occurrence_id": occ, "source_revision_id": rev}
        for occ, rev, _, _ in inv_rows[:3]
    )
    win_specs = (
        ("wf-dup", 0, 0, 90, dup_bindings),
        ("wf-distinct", 1, 90, 180, ({"occurrence_id": "occ-d", "source_revision_id": "srev-4"},)),
        ("wf-empty", 2, 180, 270, ()),
    )
    expected_coverage = tuple(
        {
            "window_fingerprint": wf, "expected_ordinal": ordinal, "stream_index": 0,
            "start_pts": start, "end_pts_exclusive": end, "timebase_num": 1, "timebase_den": 30,
            "occurrence_bindings": bindings,
        }
        for wf, ordinal, start, end, bindings in win_specs
    )
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="gen-dup-1", video_revision_id="rev-dup-1",
        video_space_id="space-dup-1", video_policy_id="policy-dup-1", runtime_identity="rt-dup-1",
        declared_inventory=declared_inventory, expected_coverage=expected_coverage,
    )
    return manifest, identity


@pytest.mark.parametrize("mode", ["MOMENT", "VIDEO"])
def test_duplicate_copies_emit_one_primary_occurrence_without_new_hit_keys(mode):
    manifest, identity = _duplicate_clip_identity()
    scores = np.array([0.95, 0.70, 0.50], dtype=np.float64)

    res = pub.rank_publication("lib-dup", "sunset", manifest, identity, scores, 2, mode, 0, False)

    assert res["total"] == 2
    assert len(res["hits"]) == 2
    first, second = res["hits"]
    assert first["window_fingerprint"] == "wf-dup"
    assert (first["occurrence_id"], first["source_revision_id"]) == ("occ-a", "srev-1")
    assert first["source_sha256"] == "1" * 64
    assert first["binding_eligible"] is False
    assert first["rank"] == 1
    assert second["window_fingerprint"] == "wf-distinct"
    assert (second["occurrence_id"], second["source_revision_id"]) == ("occ-d", "srev-4")
    assert second["source_sha256"] == "2" * 64
    assert second["binding_eligible"] is True
    assert second["rank"] == 2
    assert set(first.keys()) == _EXPECTED_HIT_KEYS
    assert set(second.keys()) == _EXPECTED_HIT_KEYS


def test_best_per_video_deduplicates_by_source_sha256_and_falls_back_when_empty():
    ranked = [
        {"window_fingerprint": "w1", "occurrence_id": "occ-1", "source_revision_id": "r1", "source_sha256": "a" * 64},
        {"window_fingerprint": "w2", "occurrence_id": "occ-2", "source_revision_id": "r2", "source_sha256": "a" * 64},
        {"window_fingerprint": "w3", "occurrence_id": "occ-3", "source_revision_id": "r3", "source_sha256": "b" * 64},
        {"window_fingerprint": "w4", "occurrence_id": "occ-4", "source_revision_id": "r4", "source_sha256": ""},
        {"window_fingerprint": "w5", "occurrence_id": "occ-4", "source_revision_id": "r4", "source_sha256": ""},
        {"window_fingerprint": "w6", "occurrence_id": "occ-5", "source_revision_id": "r5", "source_sha256": ""},
    ]

    deduped = pub._best_per_video(ranked)

    assert [h["window_fingerprint"] for h in deduped] == ["w1", "w3", "w4", "w6"]
    assert [h["window_fingerprint"] for h in pub._best_per_video(ranked, limit=2)] == ["w1", "w3"]


from __future__ import annotations

import hashlib
from collections import OrderedDict
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest

from vip_fvs import personal_library_publication as pub
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.video_retrieval import derive_video_space_id


def _synthetic_space():
    return {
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


def _synthetic_manifest():
    return SimpleNamespace(
        sha256="b" * 64,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
    )


class _BoundClient:
    def __init__(self, vector):
        self._vector = vector
        self.runtime_identity = "rt-1"
        self.space = _synthetic_space()
        self.video_space_id = derive_video_space_id(self.space)

    def embed_texts(self, texts, timeout=10):
        return [self._vector]


@contextmanager
def _isolated_generation_cache(monkeypatch, *, max_entries: int, max_matrix_bytes: int):
    monkeypatch.setattr(pub, "_GENERATION_CACHE_MAX_ENTRIES", max_entries)
    monkeypatch.setattr(pub, "_GENERATION_CACHE_MAX_MATRIX_BYTES", max_matrix_bytes)
    with pub._GENERATION_CACHE_LOCK:
        saved = OrderedDict(pub._GENERATION_CACHE)
        pub._GENERATION_CACHE.clear()
    try:
        yield
    finally:
        with pub._GENERATION_CACHE_LOCK:
            pub._GENERATION_CACHE.clear()
            pub._GENERATION_CACHE.update(saved)


def _tie_break_search_fixture():
    inv = 1.0 / np.sqrt(2.0)
    vectors = (
        [[1.0, 0.0]] * 2
        + [[inv, inv]] * 8
        + [[0.0, 1.0]] * 2
    )
    matrix = np.array(vectors, dtype="<f4")
    matrix.setflags(write=False)
    specs = (
        ("wf-hi-b", "occ-b", "srev-2"), ("wf-hi-a", "occ-a", "srev-1"),
        ("wf-tie-d", "occ-4", "srev-4"), ("wf-tie-b", "occ-2", "srev-2"),
        ("wf-tie-b", "occ-2", "srev-1"), ("wf-tie-b", "occ-1", "srev-9"),
        ("wf-tie-a", "occ-9", "srev-9"), ("wf-tie-c", "occ-3", "srev-3"),
        ("wf-tie-e", "occ-5", "srev-5"), ("wf-tie-a", "occ-0", "srev-1"),
        ("wf-lo-b", "occ-8", "srev-8"), ("wf-lo-a", "occ-7", "srev-7"),
    )
    declared = tuple(
        {
            "occurrence_id": occ_id,
            "source_revision_id": srev_id,
            "relative_path": f"{occ_id}.mp4",
            "source_sha256": "a" * 64,
        }
        for _, occ_id, srev_id in specs
    )
    windows = tuple(
        {
            "window_fingerprint": wf,
            "expected_ordinal": ordinal,
            "stream_index": 0,
            "start_pts": ordinal * 100,
            "end_pts_exclusive": (ordinal + 1) * 100,
            "timebase_num": 1,
            "timebase_den": 30,
            "occurrence_bindings": ({"occurrence_id": occ_id, "source_revision_id": srev_id},),
        }
        for ordinal, (wf, occ_id, srev_id) in enumerate(specs)
    )
    space = _synthetic_space()
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="gen-1",
        video_revision_id="rev-1",
        video_space_id=derive_video_space_id(space),
        video_policy_id="policy-1",
        runtime_identity="rt-1",
        space=space,
        declared_inventory=declared,
        expected_coverage=windows,
    )
    return _synthetic_manifest(), identity, matrix, _BoundClient([1.0, 0.0])


def test_generation_cache_bounded_lru_and_superseded_eviction(monkeypatch):
    assert isinstance(pub._GENERATION_CACHE, OrderedDict)
    with _isolated_generation_cache(monkeypatch, max_entries=3, max_matrix_bytes=32), pub._GENERATION_CACHE_LOCK:
        for idx in range(4):
            key = ("/root", f"lib-{idx}", f"{idx:064x}")
            pub._GENERATION_CACHE[key] = {"matrix": None}
            pub._GENERATION_CACHE.move_to_end(key)
            if idx == 1:
                pub._GENERATION_CACHE.move_to_end(("/root", "lib-0", f"{0:064x}"))
            pub._enforce_cache_limits_locked()
        assert len(pub._GENERATION_CACHE) == 3
        assert ("/root", "lib-1", f"{1:064x}") not in pub._GENERATION_CACHE
        assert ("/root", "lib-0", f"{0:064x}") in pub._GENERATION_CACHE

        new_key = ("/root", "lib-0", "f" * 64)
        pub._evict_superseded_locked("/root", "lib-0", "f" * 64)
        pub._GENERATION_CACHE[new_key] = {"matrix": None}
        pub._enforce_cache_limits_locked()
        assert ("/root", "lib-0", f"{0:064x}") not in pub._GENERATION_CACHE
        assert new_key in pub._GENERATION_CACHE
        assert ("/root", "lib-2", f"{2:064x}") in pub._GENERATION_CACHE


def test_generation_cache_matrix_byte_budget_eviction(monkeypatch):
    with _isolated_generation_cache(monkeypatch, max_entries=8, max_matrix_bytes=32), pub._GENERATION_CACHE_LOCK:
        for idx in range(3):
            key = ("/root", f"mlib-{idx}", f"{idx:064x}")
            pub._GENERATION_CACHE[key] = {"matrix": np.ones((4, 1), dtype="<f4")}
            pub._GENERATION_CACHE.move_to_end(key)
            pub._enforce_cache_limits_locked()
        assert pub._cached_matrix_bytes_locked() <= 32
        assert ("/root", "mlib-0", f"{0:064x}") not in pub._GENERATION_CACHE
        assert len(pub._GENERATION_CACHE) == 2


def test_search_bounded_topk_matches_full_sort_prefix(tmp_path):
    manifest, identity, matrix, client = _tie_break_search_fixture()
    with patch.object(pub, "completed_generation", return_value=(manifest, identity)), \
         patch.object(pub, "_matrix", return_value=matrix):
        top5 = pub.search(tmp_path, "lib-1", None, client, "hello", top_k=5)["hits"]
        full = pub.search(tmp_path, "lib-1", None, client, "hello", top_k=12)["hits"]
    assert top5 == full[:5]


def test_search_bounded_topk_preserves_kth_boundary_tie_breaking(tmp_path):
    manifest, identity, matrix, client = _tie_break_search_fixture()
    with patch.object(pub, "completed_generation", return_value=(manifest, identity)), \
         patch.object(pub, "_matrix", return_value=matrix):
        top5 = pub.search(tmp_path, "lib-1", None, client, "hello", top_k=5)["hits"]
    assert [
        (h["window_fingerprint"], h["occurrence_id"], h["source_revision_id"], h["rank"])
        for h in top5
    ] == [
        ("wf-hi-a", "occ-a", "srev-1", 1),
        ("wf-hi-b", "occ-b", "srev-2", 2),
        ("wf-tie-a", "occ-0", "srev-1", 3),
        ("wf-tie-a", "occ-9", "srev-9", 4),
        ("wf-tie-b", "occ-1", "srev-9", 5),
    ]


def test_hash_artifact_nofollow_streams_sha256_and_rejects_symlinks(tmp_path):
    sub = tmp_path / "rev"
    sub.mkdir()
    artifact = sub / "vectors.bin"
    payload = b"vip-rc03-stream-payload" * 1024
    artifact.write_bytes(payload)

    digest, size = pub._hash_artifact_nofollow(tmp_path, "rev/vectors.bin")
    assert digest == hashlib.sha256(payload).hexdigest()
    assert size == len(payload)

    link = sub / "link.bin"
    link.symlink_to(artifact)
    with pytest.raises((OSError, ValueError)):
        pub._hash_artifact_nofollow(tmp_path, "rev/link.bin")

    with pytest.raises(ValueError, match="PUBLICATION_LINK"):
        pub._hash_artifact_nofollow(tmp_path, "../escape.bin")


def test_completed_generation_with_inventory_uses_single_job_read(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    lib_id = "lib_" + "7" * 32
    try:
        job = store.create_job(lib_id, unit_ids=("u1", "u2"))
        store.transition(job.job_id, "RUNNING", execution_id="exec-1")
        store.checkpoint(job.job_id, "u1", artifact_ref="ref-1")
        store.checkpoint(job.job_id, "u2", artifact_ref="ref-2")
        store.transition(job.job_id, "COMPLETE")

        manifest = _synthetic_manifest()
        identity = SimpleNamespace(declared_inventory=(), expected_coverage=())
        snapshot = object()
        queries: list[str] = []
        store._db.set_trace_callback(queries.append)
        with patch.object(pub, "_load_with_snapshot", return_value=(manifest, identity, job.job_id, snapshot)), \
             patch.object(pub, "_references", return_value={"u1": "ref-1", "u2": "ref-2"}):
            got = pub.completed_generation_with_inventory(tmp_path, lib_id, store)
        store._db.set_trace_callback(None)
        assert got == (manifest, identity, snapshot)
        assert len(queries) == 1
    finally:
        store.close()

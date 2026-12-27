from __future__ import annotations

from collections import OrderedDict
import hashlib
import os
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest

from test_personal_library_publication_rcs import (
    _BoundClient,
    _coverage_window,
    _occurrence,
    _synthetic_manifest,
    _synthetic_space,
)
from vip_fvs import personal_library_publication as pub
from vip_fvs._personal_library_publication_ops import (
    attach_cached_matrix,
    hash_generation_artifacts_nofollow,
    store_generation_entry,
    total_cached_matrix_bytes,
)
from vip_fvs.personal_library_jobs import JobStore
from vip_fvs.video_retrieval import derive_video_space_id


def test_generation_cache_bounded_lru_byte_budget_and_superseded_eviction():
    assert isinstance(pub._GENERATION_CACHE, OrderedDict)
    cache: OrderedDict[tuple[str, str, str], dict] = OrderedDict()
    k1 = ("/idx", "lib-a", "1" * 64)
    k2 = ("/idx", "lib-b", "2" * 64)
    k3 = ("/idx", "lib-c", "3" * 64)
    k1_new = ("/idx", "lib-a", "4" * 64)

    store_generation_entry(cache, k1, {"matrix": None}, max_entries=2)
    store_generation_entry(cache, k2, {"matrix": None}, max_entries=2)
    cache.move_to_end(k1)  # k2 is now LRU
    store_generation_entry(cache, k3, {"matrix": None}, max_entries=2)
    assert list(cache.keys()) == [k1, k3]

    # Superseded digest for same (index_root, library_id) evicts immediately.
    store_generation_entry(cache, k1_new, {"matrix": None}, max_entries=4)
    assert k1 not in cache
    assert list(cache.keys()) == [k3, k1_new]

    # Matrix byte budget evicts oldest entry and rejects single oversized matrix.
    m_small = np.ones((4, 4), dtype="<f4")  # 64 bytes
    m_small.setflags(write=False)
    attach_cached_matrix(cache, k3, m_small, max_matrix_bytes=96)
    attach_cached_matrix(cache, k1_new, m_small, max_matrix_bytes=96)
    assert total_cached_matrix_bytes(cache) <= 96
    assert list(cache.keys()) == [k1_new]

    m_huge = np.ones((10, 10), dtype="<f4")  # 400 bytes > 96
    m_huge.setflags(write=False)
    attach_cached_matrix(cache, k1_new, m_huge, max_matrix_bytes=96)
    assert cache[k1_new]["matrix"] is None
    assert total_cached_matrix_bytes(cache) == 0


def _build_kth_tie_identity():
    space = _synthetic_space()
    declared = (
        _occurrence("occ-a", "srev-1", "1"),
        _occurrence("occ-b", "srev-2", "2"),
        _occurrence("occ-c", "srev-1", "3"),
        _occurrence("occ-d", "srev-1", "4"),
    )
    coverage = (
        _coverage_window("wf-top", 0, ({"occurrence_id": "occ-a", "source_revision_id": "srev-1"},)),
        _coverage_window("wf-tie-z", 1, ({"occurrence_id": "occ-a", "source_revision_id": "srev-1"},)),
        _coverage_window(
            "wf-tie-a",
            2,
            (
                {"occurrence_id": "occ-b", "source_revision_id": "srev-2"},
                {"occurrence_id": "occ-b", "source_revision_id": "srev-1"},
                {"occurrence_id": "occ-a", "source_revision_id": "srev-1"},
            ),
        ),
        _coverage_window("wf-low", 3, ({"occurrence_id": "occ-d", "source_revision_id": "srev-1"},)),
    )
    return SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="gen-tie",
        video_revision_id="rev-tie",
        video_space_id=derive_video_space_id(space),
        video_policy_id="policy-tie",
        runtime_identity="rt-tie",
        space=space,
        declared_inventory=declared,
        expected_coverage=coverage,
    )


def test_search_bounded_top_k_preserves_exact_kth_boundary_ties(tmp_path):
    inv = np.float32(1.0 / np.sqrt(2.0))
    matrix = np.array(
        [
            [1.0, 0.0],    # score 1.0
            [inv, inv],    # score ~0.7071 (tied at K-th boundary)
            [inv, inv],    # score ~0.7071 (tied at K-th boundary, 3 bindings)
            [0.0, 1.0],    # score 0.0
        ],
        dtype="<f4",
    )
    matrix.setflags(write=False)
    manifest = _synthetic_manifest()
    identity = _build_kth_tie_identity()
    snapshot = SimpleNamespace(
        entries=(
            SimpleNamespace(occurrence_id="occ-a", source_revision_id="srev-1", relative_path="a.mp4", sha256="1" * 64),
            SimpleNamespace(occurrence_id="occ-b", source_revision_id="srev-1", relative_path="b_v1.mp4", sha256="2" * 64),
            SimpleNamespace(occurrence_id="occ-b", source_revision_id="srev-2", relative_path="b_v2.mp4", sha256="2" * 64),
            SimpleNamespace(occurrence_id="occ-d", source_revision_id="srev-1", relative_path="d.mp4", sha256="4" * 64),
        ),
    )
    client = _BoundClient([1.0, 0.0], runtime_identity="rt-tie")

    with patch.object(pub, "completed_generation_with_inventory", return_value=(manifest, identity, snapshot)), \
         patch.object(pub, "_matrix", return_value=matrix):
        res = pub.search(tmp_path, "lib-tie", None, client, "hello", top_k=3)

    assert [
        (h["rank"], h["window_fingerprint"], h["occurrence_id"], h["source_revision_id"], h["relative_path"])
        for h in res["hits"]
    ] == [
        (1, "wf-top", "occ-a", "srev-1", "a.mp4"),
        (2, "wf-tie-a", "occ-a", "srev-1", "a.mp4"),
        (3, "wf-tie-a", "occ-b", "srev-1", "b_v1.mp4"),
    ]


def _make_mutated_fstat(real_fstat):
    calls = {"n": 0}

    def mutated_fstat(fd):
        res = real_fstat(fd)
        calls["n"] += 1
        if calls["n"] == 2:
            return os.stat_result((
                res.st_mode, res.st_ino, res.st_dev, res.st_nlink, res.st_uid,
                res.st_gid, res.st_size, res.st_atime, res.st_mtime + 1, res.st_ctime,
            ))
        return res

    return mutated_fstat


def test_single_pass_nofollow_hashing_and_stat_change_detection(tmp_path):
    sub = tmp_path / "rev"
    sub.mkdir()
    data = b"sealed-artifact-payload"
    artifact = sub / "vectors.bin"
    artifact.write_bytes(data)

    hashed = hash_generation_artifacts_nofollow(tmp_path, (("vectors", artifact),))
    assert hashed == [{
        "artifact_id": "vectors",
        "kind": "vectors",
        "relative_path": "rev/vectors.bin",
        "sha256": hashlib.sha256(data).hexdigest(),
        "byte_count": len(data),
    }]

    link = sub / "link.bin"
    link.symlink_to(artifact)
    with pytest.raises(ValueError, match="PUBLICATION_LINK"):
        hash_generation_artifacts_nofollow(tmp_path, (("vectors", link),))

    with patch("os.fstat", side_effect=_make_mutated_fstat(os.fstat)):
        with pytest.raises(ValueError, match="PUBLICATION_CHANGED"):
            hash_generation_artifacts_nofollow(tmp_path, (("vectors", artifact),))


def test_generation_avoids_redundant_verify_call_and_completed_gen_single_sql(tmp_path):
    jobs = JobStore(tmp_path / "jobs.sqlite3")
    lib_id = "lib_" + "c" * 32
    wf = "a" * 64
    job = jobs.create_job(lib_id, unit_ids=(wf,))
    jobs.transition(job.job_id, "RUNNING", execution_id="exec-1")
    manifest_sha = "d" * 64
    jobs.checkpoint(job.job_id, wf, artifact_ref=f"{manifest_sha}:0:{wf}")
    jobs.transition(job.job_id, "COMPLETE")

    identity = SimpleNamespace(
        immutable_manifest_sha256=manifest_sha,
        expected_coverage=({"window_fingerprint": wf, "expected_ordinal": 0},),
    )
    manifest = _synthetic_manifest()
    snapshot = SimpleNamespace(library_id=lib_id)

    queries: list[str] = []
    jobs._db.set_trace_callback(queries.append)
    with patch.object(pub, "_load_with_snapshot", return_value=(manifest, identity, job.job_id, snapshot)):
        got_manifest, got_identity, got_snapshot = pub.completed_generation_with_inventory(
            tmp_path, lib_id, jobs,
        )
    jobs._db.set_trace_callback(None)
    jobs.close()

    assert (got_manifest, got_identity, got_snapshot) == (manifest, identity, snapshot)
    assert len(queries) == 1
    assert queries[0].count("job_checkpoints") == 1

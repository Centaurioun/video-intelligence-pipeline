from __future__ import annotations

import hashlib
import os
from collections import OrderedDict
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest

from vip_fvs import personal_library_publication as pub
from vip_fvs.video_retrieval import derive_video_space_id


def _synthetic_space(dimension: int = 2) -> dict:
    return {
        "schema_id": "vip07.video-space.v1",
        "representation_kind": "VIDEO_WINDOW",
        "model_identity": "synthetic-model-v1",
        "processor_identity": "synthetic-processor-v1",
        "encoder_contract_id": "synthetic-encoder-v1",
        "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176",
        "dimension": dimension,
        "dtype": "<f4",
        "normalization_tolerance": 1e-6,
    }


def _synthetic_manifest() -> SimpleNamespace:
    return SimpleNamespace(
        sha256="b" * 64,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
    )


class _BoundClient:
    def __init__(self, vector, *, space: dict):
        self._vector = vector
        self.runtime_identity = "rt-1"
        self.space = space
        self.video_space_id = derive_video_space_id(space)

    def embed_texts(self, texts, timeout=10):
        return [self._vector]


def _make_window_entry(row: int, spec: tuple[list[float], str, str, str, str]):
    _, window_fp, occ, srev, rel_path = spec
    inv = {
        "occurrence_id": occ,
        "source_revision_id": srev,
        "source_sha256": f"{row:064x}",
    }
    cov = {
        "window_fingerprint": window_fp,
        "expected_ordinal": row,
        "stream_index": 0,
        "start_pts": row * 10,
        "end_pts_exclusive": (row + 1) * 10,
        "timebase_num": 1,
        "timebase_den": 30,
        "occurrence_bindings": ({"occurrence_id": occ, "source_revision_id": srev},),
    }
    snap_entry = SimpleNamespace(
        occurrence_id=occ,
        source_revision_id=srev,
        relative_path=rel_path,
        sha256=f"{row:064x}",
    )
    return inv, cov, snap_entry


def _build_boundary_tie_fixture():
    space = _synthetic_space(dimension=2)
    specs = [
        ([1.0, 0.0], "wf-high-1", "occ-high-0", "srev-h-0", "high_0.mp4"),
        ([1.0, 0.0], "wf-high-0", "occ-high-1", "srev-h-1", "high_1.mp4"),
        ([0.6, 0.8], "wf-tie-z", "occ-tie-5", "srev-tie-0", "tie_0.mp4"),
        ([0.6, 0.8], "wf-tie-b", "occ-tie-4", "srev-tie-1", "tie_1.mp4"),
        ([0.6, 0.8], "wf-tie-a", "occ-tie-3", "srev-tie-2", "tie_2.mp4"),
        ([0.6, 0.8], "wf-tie-m", "occ-tie-2", "srev-tie-3", "tie_3.mp4"),
        ([0.6, 0.8], "wf-tie-c", "occ-tie-1", "srev-tie-4", "tie_4.mp4"),
        ([0.6, 0.8], "wf-tie-a", "occ-tie-0", "srev-tie-5", "tie_5.mp4"),
        ([0.0, 1.0], "wf-low-0", "occ-low-0", "srev-l-0", "low_0.mp4"),
        ([0.0, 1.0], "wf-low-1", "occ-low-1", "srev-l-1", "low_1.mp4"),
        ([0.0, 1.0], "wf-low-2", "occ-low-2", "srev-l-2", "low_2.mp4"),
        ([0.0, 1.0], "wf-low-3", "occ-low-3", "srev-l-3", "low_3.mp4"),
    ]
    vectors = [vec for vec, *_ in specs]
    entries = [_make_window_entry(row, spec) for row, spec in enumerate(specs)]
    matrix = np.asarray(vectors, dtype="<f4")
    matrix.setflags(write=False)
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="gen-1",
        video_revision_id="rev-1",
        video_space_id=derive_video_space_id(space),
        video_policy_id="policy-1",
        runtime_identity="rt-1",
        space=space,
        declared_inventory=tuple(inv for inv, _, _ in entries),
        expected_coverage=tuple(cov for _, cov, _ in entries),
    )
    snapshot = SimpleNamespace(entries=tuple(snap for _, _, snap in entries))
    return space, identity, snapshot, matrix


def test_generation_cache_bounded_lru_count_and_byte_budget_eviction(monkeypatch):
    assert isinstance(pub._GENERATION_CACHE, OrderedDict)
    monkeypatch.setattr(pub, "_GENERATION_CACHE_MAX_ENTRIES", 2)
    monkeypatch.setattr(pub, "_GENERATION_CACHE_MAX_MATRIX_BYTES", 32)
    with pub._GENERATION_CACHE_LOCK:
        saved = dict(pub._GENERATION_CACHE)
        pub._GENERATION_CACHE.clear()
    try:
        k1 = ("/idx", "lib-1", "1" * 64)
        k2 = ("/idx", "lib-2", "2" * 64)
        k3 = ("/idx", "lib-3", "3" * 64)
        with pub._GENERATION_CACHE_LOCK:
            pub._GENERATION_CACHE[k1] = {"matrix": np.zeros((2, 2), dtype="<f4")}
            pub._GENERATION_CACHE[k2] = {"matrix": np.zeros((2, 2), dtype="<f4")}
            pub._GENERATION_CACHE.move_to_end(k1)
            pub._GENERATION_CACHE[k3] = {"matrix": None}
            pub._enforce_generation_cache_limits(protect_key=k3)
            assert list(pub._GENERATION_CACHE.keys()) == [k1, k3]

            pub._GENERATION_CACHE[k3]["matrix"] = np.zeros((3, 2), dtype="<f4")
            pub._enforce_generation_cache_limits(protect_key=k3)
            assert list(pub._GENERATION_CACHE.keys()) == [k3]
            assert pub._cache_total_matrix_bytes() == 24

            pub._GENERATION_CACHE[k3]["matrix"] = np.zeros((5, 2), dtype="<f4")
            pub._enforce_generation_cache_limits(protect_key=k3)
            assert pub._GENERATION_CACHE[k3]["matrix"] is None
            assert pub._cache_total_matrix_bytes() == 0
    finally:
        with pub._GENERATION_CACHE_LOCK:
            pub._GENERATION_CACHE.clear()
            pub._GENERATION_CACHE.update(saved)


def test_generation_cache_evicts_superseded_digest_for_same_library():
    with pub._GENERATION_CACHE_LOCK:
        saved = dict(pub._GENERATION_CACHE)
        pub._GENERATION_CACHE.clear()
    try:
        old_same = ("/idx", "lib-a", "a" * 64)
        new_same = ("/idx", "lib-a", "b" * 64)
        other_lib = ("/idx", "lib-b", "c" * 64)
        with pub._GENERATION_CACHE_LOCK:
            pub._GENERATION_CACHE[old_same] = {"matrix": None}
            pub._GENERATION_CACHE[new_same] = {"matrix": None}
            pub._GENERATION_CACHE[other_lib] = {"matrix": None}
            pub._evict_superseded_generations("/idx", "lib-a", "b" * 64)
            assert old_same not in pub._GENERATION_CACHE
            assert new_same in pub._GENERATION_CACHE
            assert other_lib in pub._GENERATION_CACHE
    finally:
        with pub._GENERATION_CACHE_LOCK:
            pub._GENERATION_CACHE.clear()
            pub._GENERATION_CACHE.update(saved)


def test_search_bounded_topk_preserves_kth_boundary_ties_and_parity(tmp_path):
    space, identity, snapshot, matrix = _build_boundary_tie_fixture()
    manifest = _synthetic_manifest()
    client = _BoundClient([1.0, 0.0], space=space)

    with patch.object(pub, "completed_generation_with_inventory", return_value=(manifest, identity, snapshot)), \
         patch.object(pub, "_matrix", return_value=matrix):
        result = pub.search(tmp_path, "lib-1", None, client, "boundary tie query", top_k=5)

    hits = result["hits"]
    assert [h["rank"] for h in hits] == [1, 2, 3, 4, 5]
    assert [(h["window_fingerprint"], h["occurrence_id"], h["relative_path"]) for h in hits] == [
        ("wf-high-0", "occ-high-1", "high_1.mp4"),
        ("wf-high-1", "occ-high-0", "high_0.mp4"),
        ("wf-tie-a", "occ-tie-0", "tie_5.mp4"),
        ("wf-tie-a", "occ-tie-3", "tie_2.mp4"),
        ("wf-tie-b", "occ-tie-4", "tie_1.mp4"),
    ]


def test_hash_artifact_streaming_single_pass_and_fstat_drift_detection(tmp_path, monkeypatch):
    nested = tmp_path / "rev"
    nested.mkdir()
    payload = b"sealed-artifact-bytes-" * 1024
    artifact = nested / "vectors.bin"
    artifact.write_bytes(payload)

    root_fd = os.open(tmp_path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0))
    try:
        sha, size, stat_sig = pub._hash_artifact_streaming(root_fd, "rev/vectors.bin")
        assert sha == hashlib.sha256(payload).hexdigest()
        assert size == len(payload)
        assert len(stat_sig) == 5

        symlink = nested / "link.bin"
        symlink.symlink_to(artifact)
        with pytest.raises(OSError):
            pub._hash_artifact_streaming(root_fd, "rev/link.bin")

        real_fstat = os.fstat
        calls = {"count": 0}

        def drifting_fstat(fd):
            st = real_fstat(fd)
            calls["count"] += 1
            if calls["count"] == 2:
                return os.stat_result((
                    st.st_mode, st.st_ino, st.st_dev, st.st_nlink,
                    st.st_uid, st.st_gid, st.st_size,
                    st.st_atime, st.st_mtime + 1, st.st_ctime,
                ))
            return st

        monkeypatch.setattr(os, "fstat", drifting_fstat)
        with pytest.raises(ValueError, match="LIBRARY_GENERATION_ARTIFACT_CHANGED_DURING_READ"):
            pub._hash_artifact_streaming(root_fd, "rev/vectors.bin")
    finally:
        os.close(root_fd)

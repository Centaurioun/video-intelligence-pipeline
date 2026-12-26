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
        runtime_identity = "rt-1"
        video_space_id = "space-1"

        def embed_texts(self, texts, timeout=10):
            return [[1.0 + 1e-4, 0.0]]

    class TieClient:
        runtime_identity = "rt-1"
        video_space_id = "space-1"

        def embed_texts(self, texts, timeout=10):
            inv = 1.0 / np.sqrt(2.0)
            return [[inv, inv]]

    with patch.object(pub, "completed_generation", return_value=(manifest, identity)), \
         patch.object(pub, "_matrix", return_value=matrix):
        with pytest.raises(ValueError, match="QUERY_VECTOR_INVALID"):
            pub.search(tmp_path, "lib-1", None, BadNormClient(), "hello", top_k=2)

        res = pub.search(tmp_path, "lib-1", None, TieClient(), "hello", top_k=2)
        assert not matrix.flags.writeable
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


def _synthetic_search_fixture(mode="SYNTHETIC", *, space=None):
    from types import SimpleNamespace

    manifest = SimpleNamespace(
        sha256="c" * 64,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
    )
    identity = SimpleNamespace(
        generation={"qualification_mode": mode},
        video_generation_id="gen-1",
        video_revision_id="rev-1",
        video_space_id="space-1",
        video_policy_id="policy-1",
        runtime_identity="rt-1",
        space=space if space is not None else {"normalization_tolerance": 1e-6},
        declared_inventory=(
            {
                "occurrence_id": "occ-1",
                "source_revision_id": "srev-1",
                "relative_path": "a.mp4",
                "source_sha256": "1" * 64,
            },
        ),
        expected_coverage=(
            {
                "window_fingerprint": "wf-1",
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
        ),
    )
    return manifest, identity


class _SyntheticClient:
    def __init__(self, *, runtime_identity="rt-1", video_space_id="space-1", vector=(1.0, 0.0)):
        self.runtime_identity = runtime_identity
        self.video_space_id = video_space_id
        self._vector = list(vector)

    def embed_texts(self, texts, timeout=10):
        return [self._vector]


@pytest.mark.parametrize(
    "bad_matrix",
    [
        np.array([[1.0 + 1e-4, 0.0]], dtype="<f4"),
        np.array([[2.0, 0.0]], dtype="<f4"),
        np.array([[0.0, 0.0]], dtype="<f4"),
        np.array([[np.nan, 0.0]], dtype="<f4"),
        np.array([[np.inf, 0.0]], dtype="<f4"),
        np.empty((0, 2), dtype="<f4"),
    ],
)
def test_search_rejects_non_unit_or_invalid_persisted_vectors(tmp_path, bad_matrix):
    manifest, identity = _synthetic_search_fixture()
    bad_matrix.setflags(write=False)
    client = _SyntheticClient()
    with patch.object(pub, "completed_generation", return_value=(manifest, identity)), \
         patch.object(pub, "_matrix", return_value=bad_matrix):
        with pytest.raises(ValueError, match="LIBRARY_VECTOR_INVALID"):
            pub.search(tmp_path, "lib-1", None, client, "hello", top_k=1)
    assert not bad_matrix.flags.writeable


def test_search_rejects_query_norm_outside_strict_1e6_tolerance(tmp_path):
    manifest, identity = _synthetic_search_fixture()
    matrix = np.array([[1.0, 0.0]], dtype="<f4")
    matrix.setflags(write=False)
    # 1.0 + 5e-6 previously passed np.isclose(..., atol=1e-6) due to default rtol=1e-5.
    for bad_vector in ((1.0 + 5e-6, 0.0), (1.0, 0.0, 0.0)):
        client = _SyntheticClient(vector=bad_vector)
        with patch.object(pub, "completed_generation", return_value=(manifest, identity)), \
             patch.object(pub, "_matrix", return_value=matrix):
            with pytest.raises(ValueError, match="QUERY_VECTOR_INVALID"):
                pub.search(tmp_path, "lib-1", None, client, "hello", top_k=1)


def test_search_rejects_synthetic_client_and_index_profile_mismatches(tmp_path):
    from types import SimpleNamespace

    manifest, identity = _synthetic_search_fixture()
    matrix = np.array([[1.0, 0.0]], dtype="<f4")

    class UnboundClient:
        def embed_texts(self, texts, timeout=10):
            return [[1.0, 0.0]]

    with patch.object(pub, "completed_generation", return_value=(manifest, identity)), \
         patch.object(pub, "_matrix", return_value=matrix):
        for client in (
            UnboundClient(),
            _SyntheticClient(runtime_identity="other-rt"),
            _SyntheticClient(video_space_id="other-space"),
        ):
            with pytest.raises(ValueError, match="LIBRARY_CLIENT_PROFILE_MISMATCH"):
                pub.search(tmp_path, "lib-1", None, client, "hello", top_k=1)

        prod_client = _SyntheticClient()
        prod_client._release = SimpleNamespace(production_images=True)
        with pytest.raises(ValueError, match="LIBRARY_INDEX_PROFILE_MISMATCH"):
            pub.search(tmp_path, "lib-1", None, prod_client, "hello", top_k=1)


@pytest.mark.parametrize("bad_mode", ["REAL_EG2", "UNKNOWN", "", None])
def test_search_rejects_unrecognized_qualification_mode(tmp_path, bad_mode):
    manifest, identity = _synthetic_search_fixture(mode=bad_mode)
    matrix = np.array([[1.0, 0.0]], dtype="<f4")
    with patch.object(pub, "completed_generation", return_value=(manifest, identity)), \
         patch.object(pub, "_matrix", return_value=matrix):
        with pytest.raises(ValueError, match="LIBRARY_INDEX_PROFILE_MISMATCH"):
            pub.search(tmp_path, "lib-1", None, _SyntheticClient(), "hello", top_k=1)


def test_search_validates_personal_local_runtime_space_and_tolerance(tmp_path):
    from persistent_local_index.video_persistence import (
        _VIDEO_SPACE_DOMAIN,
        _domain_sha,
        canonical_json_bytes,
    )
    from vip_fvs.personal_model_client import PersonalModelExecutionClient
    from vip_fvs.personal_production import production_profile, production_release

    expected_space, _policy, expected_runtime = production_profile()
    expected_space_id = _domain_sha(_VIDEO_SPACE_DOMAIN, canonical_json_bytes(expected_space))
    release = production_release()
    client = PersonalModelExecutionClient(tmp_path / "owner.sock", release, client_id="reader")
    matrix = np.array([[1.0] + [0.0] * 767], dtype="<f4")
    matrix.setflags(write=False)

    try:
        manifest, base_identity = _synthetic_search_fixture(mode="PERSONAL_LOCAL", space=dict(expected_space))
        base_identity.runtime_identity = expected_runtime
        base_identity.video_space_id = expected_space_id

        with patch.object(pub, "completed_generation", return_value=(manifest, base_identity)), \
             patch.object(pub, "_matrix", return_value=matrix), \
             patch.object(client, "embed_texts", return_value=[[1.0] + [0.0] * 767]):
            result = pub.search(tmp_path, "lib-1", None, client, "hello", top_k=1)
            assert len(result["hits"]) == 1
            assert result["hits"][0]["score"] == pytest.approx(1.0)

        with patch.object(pub, "completed_generation", return_value=(manifest, base_identity)), \
             patch.object(pub, "_matrix", return_value=matrix):
            with pytest.raises(ValueError, match="LIBRARY_CLIENT_PROFILE_MISMATCH"):
                pub.search(tmp_path, "lib-1", None, _SyntheticClient(), "hello", top_k=1)

        for field, bad_value in (
            ("runtime_identity", "wrong-runtime"),
            ("video_space_id", "0" * 64),
            ("space", dict(expected_space, normalization_tolerance=1e-3)),
        ):
            _, bad_identity = _synthetic_search_fixture(mode="PERSONAL_LOCAL", space=dict(expected_space))
            bad_identity.runtime_identity = expected_runtime
            bad_identity.video_space_id = expected_space_id
            setattr(bad_identity, field, bad_value)
            with patch.object(pub, "completed_generation", return_value=(manifest, bad_identity)), \
                 patch.object(pub, "_matrix", return_value=matrix):
                with pytest.raises(ValueError, match="LIBRARY_INDEX_PROFILE_MISMATCH"):
                    pub.search(tmp_path, "lib-1", None, client, "hello", top_k=1)
    finally:
        client.close()

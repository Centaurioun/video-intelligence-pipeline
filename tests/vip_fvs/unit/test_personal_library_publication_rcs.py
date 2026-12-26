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


def _synthetic_identity(mode="SYNTHETIC", space=None, runtime_identity="rt-1", video_space_id="space-1"):
    from types import SimpleNamespace

    return SimpleNamespace(
        generation={"qualification_mode": mode},
        video_generation_id="gen-1",
        video_revision_id="rev-1",
        video_space_id=video_space_id,
        video_policy_id="policy-1",
        runtime_identity=runtime_identity,
        space=_synthetic_space() if space is None else space,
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
    def __init__(self, vector, *, runtime_identity="rt-1", video_space_id="space-1", space=None):
        self._vector = vector
        self.runtime_identity = runtime_identity
        self.video_space_id = video_space_id
        self.space = _synthetic_space() if space is None else space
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


@pytest.mark.parametrize("bad_row", [
    [2.0, 0.0],
    [1.0 + 1e-4, 0.0],
    [0.5, 0.0],
    [0.0, 0.0],
    [float("nan"), 0.0],
    [float("inf"), 0.0],
])
def test_search_rejects_non_unit_or_nonfinite_persisted_vectors_matching_video_retrieval(tmp_path, bad_row):
    from vip_fvs.video_retrieval import VideoSpaceBinding, score_video_window_vectors

    matrix = np.array([bad_row, [0.0, 1.0]], dtype="<f4")
    matrix.setflags(write=False)
    manifest = _synthetic_manifest()
    identity = _synthetic_identity()
    client = _BoundClient([1.0, 0.0])
    binding = VideoSpaceBinding(
        runtime_identity=identity.runtime_identity,
        video_space_id=identity.video_space_id,
        model_identity=identity.space["model_identity"],
        processor_identity=identity.space["processor_identity"],
        encoder_contract_id=identity.space["encoder_contract_id"],
        dimension=2,
    )

    with pytest.raises(ValueError, match="VIDEO_RETRIEVAL_WINDOW_EMBEDDING_INVALID"):
        score_video_window_vectors(np.asarray([1.0, 0.0], dtype=np.float64), matrix, binding)

    with patch.object(pub, "completed_generation", return_value=(manifest, identity)), \
         patch.object(pub, "_matrix", return_value=matrix):
        with pytest.raises(ValueError, match="LIBRARY_VECTOR_INVALID"):
            pub.search(tmp_path, "lib-1", None, client, "hello", top_k=2)


@pytest.mark.parametrize("bad_query", [
    [float("nan"), 0.0],
    [float("inf"), 0.0],
    [0.0, 0.0],
    [1.0 + 2e-6, 0.0],
    [1.0, 0.0, 0.0],
])
def test_search_rejects_invalid_query_vectors_matching_video_retrieval(tmp_path, bad_query):
    from vip_fvs.video_retrieval import VideoSpaceBinding, score_video_window_vectors

    matrix = np.array([[1.0, 0.0], [0.0, 1.0]], dtype="<f4")
    matrix.setflags(write=False)
    manifest = _synthetic_manifest()
    identity = _synthetic_identity()
    client = _BoundClient(bad_query)
    binding = VideoSpaceBinding(
        runtime_identity=identity.runtime_identity,
        video_space_id=identity.video_space_id,
        model_identity=identity.space["model_identity"],
        processor_identity=identity.space["processor_identity"],
        encoder_contract_id=identity.space["encoder_contract_id"],
        dimension=2,
    )

    with pytest.raises(ValueError, match="VIDEO_RETRIEVAL_QUERY_EMBEDDING_INVALID"):
        score_video_window_vectors(np.asarray(bad_query, dtype=np.float64), matrix, binding)

    with patch.object(pub, "completed_generation", return_value=(manifest, identity)), \
         patch.object(pub, "_matrix", return_value=matrix):
        with pytest.raises(ValueError, match="QUERY_VECTOR_INVALID"):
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


@pytest.mark.parametrize("drift", [
    ("runtime_identity", "rt-other"),
    ("video_space_id", "space-other"),
    ("model_identity", "other-model"),
    ("processor_identity", "other-processor"),
    ("encoder_contract_id", "other-encoder"),
    ("dimension", 3),
    ("dtype", "<f8"),
    ("normalization_tolerance", 1e-5),
])
def test_search_rejects_space_or_runtime_mismatch_matching_video_retrieval(tmp_path, drift):
    from vip_fvs.video_retrieval import VideoSpaceBinding, validate_video_space_compatibility

    field, value = drift
    space = _synthetic_space()
    runtime_identity = "rt-1"
    video_space_id = "space-1"
    if field == "runtime_identity":
        runtime_identity = value
    elif field == "video_space_id":
        video_space_id = value
    else:
        space[field] = value

    identity = _synthetic_identity(space=space, runtime_identity=runtime_identity, video_space_id=video_space_id)
    manifest = _synthetic_manifest()
    client = _BoundClient([1.0, 0.0])
    binding = VideoSpaceBinding(
        runtime_identity=client.runtime_identity,
        video_space_id=client.video_space_id,
        model_identity=client.space["model_identity"],
        processor_identity=client.space["processor_identity"],
        encoder_contract_id=client.space["encoder_contract_id"],
        dimension=client.space["dimension"],
    )

    with pytest.raises(ValueError, match="VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE"):
        validate_video_space_compatibility(identity.runtime_identity, identity.video_space_id, identity.space, binding)

    with patch.object(pub, "completed_generation", return_value=(manifest, identity)):
        with pytest.raises(ValueError, match="LIBRARY_CLIENT_PROFILE_MISMATCH"):
            pub.search(tmp_path, "lib-1", None, client, "hello", top_k=1)
    assert client.calls == 0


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

        with patch.object(pub, "completed_generation", return_value=(manifest, valid_identity)):
            with pytest.raises(ValueError, match="LIBRARY_CLIENT_PROFILE_MISMATCH"):
                pub.search(tmp_path, "lib-1", None, _BoundClient([1.0] + [0.0] * 767), "hello", top_k=1)
    finally:
        client.close()

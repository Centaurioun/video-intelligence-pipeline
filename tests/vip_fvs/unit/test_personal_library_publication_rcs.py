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


def _inv_entry(occ_id, rev_id, relative_path, sha_char):
    return {
        "occurrence_id": occ_id,
        "source_revision_id": rev_id,
        "relative_path": relative_path,
        "source_sha256": sha_char * 64,
    }


def _window_entry(window_fingerprint, expected_ordinal, start_pts, occurrence_bindings):
    return {
        "window_fingerprint": window_fingerprint,
        "expected_ordinal": expected_ordinal,
        "stream_index": 0,
        "start_pts": start_pts,
        "end_pts_exclusive": start_pts + 100,
        "timebase_num": 1,
        "timebase_den": 30,
        "occurrence_bindings": occurrence_bindings,
    }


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
            _inv_entry("occ-1", "srev-1", "a.mp4", "1"),
            _inv_entry("occ-2", "srev-2", "b.mp4", "2"),
        ),
        expected_coverage=(
            _window_entry("wf-2", 0, 0, ({"occurrence_id": "occ-1", "source_revision_id": "srev-1"},)),
            _window_entry("wf-1", 1, 100, ({"occurrence_id": "occ-2", "source_revision_id": "srev-2"},)),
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
        assert hit["binding_eligible"] is False
        assert isinstance(hit["score"], float)
        assert hit["rank"] == 1
        assert hit["occurrence_bindings"] == [_inv_entry("occ-2", "srev-2", "b.mp4", "2")]


def _duplicate_window_identity():
    tie_bindings = (
        {"occurrence_id": "occ-c2", "source_revision_id": "srev-c2"},
        {"occurrence_id": "occ-c1", "source_revision_id": "srev-c1"},
    )
    identity = _synthetic_identity()
    identity.declared_inventory = (
        _inv_entry("occ-b", "srev-b", "copy_b.mp4", "a"),
        _inv_entry("occ-a", "srev-a", "copy_a.mp4", "a"),
        _inv_entry("occ-c1", "srev-c1", "tie_1.mp4", "b"),
        _inv_entry("occ-c2", "srev-c2", "tie_2.mp4", "b"),
        _inv_entry("occ-solo", "srev-solo", "solo.mp4", "d"),
    )
    identity.expected_coverage = (
        # Intentionally unsorted to verify deterministic sorting.
        _window_entry(
            "wf-dup", 0, 0,
            (
                {"occurrence_id": "occ-b", "source_revision_id": "srev-b"},
                {"occurrence_id": "occ-a", "source_revision_id": "srev-a"},
            ),
        ),
        _window_entry("wf-tie", 5, 100, tie_bindings),
        _window_entry("wf-tie", 2, 200, tie_bindings),
        _window_entry("wf-solo", 3, 300, ({"occurrence_id": "occ-solo", "source_revision_id": "srev-solo"},)),
    )
    return identity


def test_search_ranks_unique_windows_without_duplicate_crowding_and_nests_sorted_bindings(tmp_path):
    # Row 0 (high score, 2 duplicate copies), Row 1 (tied lower score, ordinal 5),
    # Row 2 (tied lower score, ordinal 2, same fingerprint prefix tie-break test),
    # Row 3 (single occurrence, highest score).
    matrix = np.array([[0.8, 0.6], [0.6, 0.8], [0.6, 0.8], [1.0, 0.0]], dtype="<f4")
    matrix.setflags(write=False)
    manifest = _synthetic_manifest()
    identity = _duplicate_window_identity()

    with patch.object(pub, "completed_generation", return_value=(manifest, identity)), \
         patch.object(pub, "_matrix", return_value=matrix):
        res = pub.search(tmp_path, "lib-dup", None, _BoundClient([1.0, 0.0]), "query", top_k=3)

    assert len(res["hits"]) == 3
    assert [h["rank"] for h in res["hits"]] == [1, 2, 3]
    assert [h["window_fingerprint"] for h in res["hits"]] == ["wf-solo", "wf-dup", "wf-tie"]
    # Tie on score + window_fingerprint breaks by ascending expected_ordinal (2 before 5).
    assert res["hits"][2]["expected_ordinal"] == 2

    solo_hit = res["hits"][0]
    assert solo_hit["binding_eligible"] is False
    assert solo_hit["occurrence_id"] == "occ-solo"
    assert solo_hit["source_revision_id"] == "srev-solo"
    assert solo_hit["relative_path"] == "solo.mp4"
    assert solo_hit["source_sha256"] == "d" * 64
    assert solo_hit["occurrence_bindings"] == [_inv_entry("occ-solo", "srev-solo", "solo.mp4", "d")]

    dup_hit = res["hits"][1]
    assert dup_hit["binding_eligible"] is False
    assert dup_hit["occurrence_id"] is None
    assert dup_hit["source_revision_id"] is None
    assert dup_hit["relative_path"] == ""
    assert dup_hit["source_sha256"] == "a" * 64
    assert dup_hit["occurrence_bindings"] == [
        _inv_entry("occ-a", "srev-a", "copy_a.mp4", "a"),
        _inv_entry("occ-b", "srev-b", "copy_b.mp4", "a"),
    ]


def _occurrence(
    occurrence_id: str,
    source_revision_id: str,
    relative_path: str,
    sha_char: str,
) -> dict:
    return {
        "occurrence_id": occurrence_id,
        "source_revision_id": source_revision_id,
        "relative_path": relative_path,
        "source_sha256": sha_char * 64,
    }


def _coverage_window(
    window_fingerprint: str,
    ordinal: int,
    bindings: tuple[dict, ...],
) -> dict:
    return {
        "window_fingerprint": window_fingerprint,
        "expected_ordinal": ordinal,
        "stream_index": 0,
        "start_pts": ordinal * 100,
        "end_pts_exclusive": (ordinal + 1) * 100,
        "timebase_num": 1,
        "timebase_den": 30,
        "occurrence_bindings": bindings,
    }


def _make_binding_eligibility_generation():
    from types import SimpleNamespace
    from vip_fvs.video_retrieval import derive_video_space_id

    space = _synthetic_space()
    manifest = SimpleNamespace(
        sha256="c" * 64,
        coverage_state="COMPLETE",
        excluded_occurrences=(),
    )
    identity = SimpleNamespace(
        generation={"qualification_mode": "SYNTHETIC"},
        video_generation_id="gen-2",
        video_revision_id="rev-2",
        video_space_id=derive_video_space_id(space),
        video_policy_id="policy-2",
        runtime_identity="rt-2",
        space=space,
        declared_inventory=(
            _occurrence("occ-single", "srev-single", "single.mp4", "1"),
            _occurrence("occ-dup-a", "srev-dup", "dup_a.mp4", "2"),
            _occurrence("occ-dup-b", "srev-dup", "dup_b.mp4", "2"),
        ),
        expected_coverage=(
            _coverage_window(
                "wf-single",
                0,
                ({"occurrence_id": "occ-single", "source_revision_id": "srev-single"},),
            ),
            _coverage_window(
                "wf-multi",
                1,
                (
                    {"occurrence_id": "occ-dup-b", "source_revision_id": "srev-dup"},
                    {"occurrence_id": "occ-dup-a", "source_revision_id": "srev-dup"},
                ),
            ),
        ),
    )
    return manifest, identity


def test_search_matched_hits_never_binding_eligible(tmp_path):
    matrix = np.array([[1.0, 0.0], [0.0, 1.0]], dtype="<f4")
    matrix.setflags(write=False)
    manifest, identity = _make_binding_eligibility_generation()
    inv = 1.0 / np.sqrt(2.0)
    equal_client = _BoundClient([inv, inv], runtime_identity="rt-2")

    with patch.object(pub, "completed_generation", return_value=(manifest, identity)), \
         patch.object(pub, "_matrix", return_value=matrix):
        res = pub.search(tmp_path, "lib-2", None, equal_client, "hello", top_k=5)

    assert len(res["hits"]) == 2
    assert [
        (h["window_fingerprint"], h["occurrence_id"]) for h in res["hits"]
    ] == [
        ("wf-multi", None),
        ("wf-single", "occ-single"),
    ]
    assert [b["occurrence_id"] for b in res["hits"][0]["occurrence_bindings"]] == [
        "occ-dup-a",
        "occ-dup-b",
    ]
    assert [b["occurrence_id"] for b in res["hits"][1]["occurrence_bindings"]] == [
        "occ-single",
    ]
    for hit in res["hits"]:
        assert hit["evidence_class"] == "MATCHED"
        assert hit["binding_eligible"] is False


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

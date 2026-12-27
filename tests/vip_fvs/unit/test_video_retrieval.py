from __future__ import annotations

import importlib.util
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import numpy as np
import pytest

from persistent_local_index.video_persistence import (
    AdmittedVideoRevisionSnapshot,
    AdmittedVideoWindowRecord,
    VideoWindowOccurrence,
)
from vip_fvs.local_semantic import SyntheticEG2Profile, resolve_synthetic_eg2_runtime


def _profile(**overrides):
    values = {
        "profile_id": "video-retrieval-test-v1",
        "model_identity": "synthetic-eg2-model-v1",
        "processor_identity": "synthetic-eg2-processor-v1",
        "encoder_contract_id": "synthetic-eg2-joint-window-v1",
        "preprocessing_id": "synthetic-eg2-preprocess-v1",
        "dimension": 2,
        "normalization_tolerance": 1e-6,
    }
    values.update(overrides)
    return SyntheticEG2Profile(**values)


def _snapshot(profile):
    def record(row_id, ordinal, start_pts):
        return AdmittedVideoWindowRecord(
            vector_row_id=row_id,
            expected_ordinal=ordinal,
            metadata={
                "window_fingerprint": f"{row_id + 1:064x}",
                "source_sha256": "a" * 64,
                "stream_index": 0,
                "start_pts": start_pts,
                "end_pts_exclusive": start_pts + 2,
                "timebase_num": 1,
                "timebase_den": 30,
                "construction_id": profile.window_construction_id,
                "sampling_policy_id": profile.sampling_policy_id,
                "sampling_policy_version": profile.sampling_policy_version,
                "frames": (),
            },
            occurrence_bindings=(VideoWindowOccurrence(
                f"occurrence-{row_id}", f"revision-{row_id}", "synthetic-auth", "b" * 64
            ),),
            processor_receipt={"evidence_scope": "preflight"},
        )

    policy = {
        "window_construction_id": profile.window_construction_id,
        "sampling_policy_id": profile.sampling_policy_id,
        "sampling_policy_version": profile.sampling_policy_version,
        "preprocessing_id": profile.preprocessing_id,
        "stream_selection_policy_id": profile.stream_selection_policy_id,
        "source_time_policy_id": profile.source_time_policy_id,
    }
    space = {
        "schema_id": "vip07.video-space.v1",
        "representation_kind": "VIDEO_WINDOW",
        "model_identity": profile.model_identity,
        "processor_identity": profile.processor_identity,
        "encoder_contract_id": profile.encoder_contract_id,
        "d01_fingerprint": profile.d01_fingerprint,
        "dimension": profile.dimension,
        "dtype": "<f4",
        "normalization_tolerance": profile.normalization_tolerance,
    }
    from vip_fvs.video_retrieval import derive_video_space_id

    return AdmittedVideoRevisionSnapshot(
        generation_id="c" * 64,
        revision_id="123e4567-e89b-42d3-a456-426614174000",
        video_space_id=derive_video_space_id(space),
        runtime_identity=profile.profile_fingerprint,
        space=space,
        policy=policy,
        records=(record(0, 3, 30), record(1, 1, 10), record(2, 1, 20)),
        vectors=(
            np.asarray([1.0, 0.0], dtype="<f4").tobytes(),
            np.asarray([1.0, 0.0], dtype="<f4").tobytes(),
            np.asarray([1.0, 0.0], dtype="<f4").tobytes(),
        ),
    )


def _runtime(profile, *, query=(1.0, 0.0), calls=None):
    def encode(texts):
        if calls is not None:
            calls.append(tuple(texts))
        return np.tile(np.asarray([query], dtype=np.float32), (len(texts), 1))

    return resolve_synthetic_eg2_runtime(
        profile=profile,
        text_encoder=encode,
        video_encoder=lambda _windows: None,
    )


def test_private_video_window_scorer_uses_exact_score_and_stable_ties():
    from vip_fvs.video_retrieval import _score_video_window_snapshot

    profile = _profile()
    snapshot = _snapshot(profile)

    hits = _score_video_window_snapshot(
        snapshot, np.asarray([1.0, 0.0], dtype=np.float32), profile, 10
    )

    assert isinstance(hits, tuple)
    assert [(hit.expected_ordinal, hit.vector_row_id) for hit in hits] == [
        (1, 1), (1, 2), (3, 0),
    ]
    assert [hit.rank for hit in hits] == [1, 2, 3]
    assert [hit.score for hit in hits] == [1.0, 1.0, 1.0]
    assert all(hit.generation_id == snapshot.generation_id for hit in hits)
    assert all(hit.revision_id == snapshot.revision_id for hit in hits)
    assert all(hit.video_space_id == snapshot.video_space_id for hit in hits)


@pytest.mark.parametrize("query_vector", [
    np.asarray([1.0], dtype=np.float32),
    np.asarray([1.0, 0.0], dtype=np.float64),
    np.asarray([np.nan, 0.0], dtype=np.float32),
    np.asarray([0.0, 0.0], dtype=np.float32),
    np.asarray([0.8, 0.0], dtype=np.float32),
])
def test_private_video_window_scorer_rejects_invalid_vectors(query_vector):
    from vip_fvs.video_retrieval import _score_video_window_snapshot

    profile = _profile()
    snapshot = _snapshot(profile)
    with pytest.raises(ValueError):
        _score_video_window_snapshot(snapshot, query_vector, profile, 10)

    invalid_snapshot = replace(
        snapshot,
        vectors=(np.asarray([2.0, 0.0], dtype="<f4").tobytes(),
                 *snapshot.vectors[1:]),
    )
    with pytest.raises(ValueError, match="VIDEO_RETRIEVAL_PERSISTED_VECTOR_INVALID"):
        _score_video_window_snapshot(
            invalid_snapshot, np.asarray([1.0, 0.0], dtype=np.float32), profile, 10
        )


def test_video_retrieval_module_exposes_backend_boundary():
    spec = importlib.util.find_spec("vip_fvs.video_retrieval")
    assert spec is not None, "ordered-video retrieval backend module must exist"


def test_rank_admitted_video_windows_uses_exact_stable_order_and_attribution(monkeypatch):
    from vip_fvs import video_retrieval

    profile = _profile()
    snapshot = _snapshot(profile)
    calls = []
    runtime = _runtime(profile, calls=calls)
    monkeypatch.setattr(video_retrieval, "read_admitted_video_revision", lambda *_: snapshot)

    result = video_retrieval.rank_admitted_video_windows(
        Path("/synthetic/index"), snapshot.generation_id, snapshot.revision_id,
        object(), runtime, "find this", top_k=99,
    )

    assert tuple(hit.expected_ordinal for hit in result.hits) == (1, 1, 3)
    assert tuple(hit.vector_row_id for hit in result.hits) == (1, 2, 0)
    assert all(hit.score == 1.0 for hit in result.hits)
    first = result.hits[0]
    assert first.source_sha256 == "a" * 64
    assert first.occurrence_bindings[0].source_revision_id == "revision-1"
    assert (first.start_pts, first.end_pts_exclusive, first.timebase_num, first.timebase_den) == (10, 12, 1, 30)
    assert first.evidence_class == "MATCHED" and first.binding_eligible is False
    assert calls == [("find this",)]
    with pytest.raises((FrozenInstanceError, AttributeError)):
        first.score = 0.0


@pytest.mark.parametrize("top_k", [True, False, 0, -1, 1.5, "2"])
def test_video_retrieval_rejects_invalid_top_k(top_k, monkeypatch):
    from vip_fvs import video_retrieval

    profile = _profile()
    snapshot = _snapshot(profile)
    monkeypatch.setattr(video_retrieval, "read_admitted_video_revision", lambda *_: snapshot)
    with pytest.raises(ValueError, match="TOP_K"):
        video_retrieval.rank_admitted_video_windows(
            Path("/synthetic/index"), snapshot.generation_id, snapshot.revision_id,
            object(), _runtime(profile), "query", top_k=top_k,
        )


@pytest.mark.parametrize("query", ["", "   ", None, 7])
def test_video_retrieval_rejects_invalid_query_before_encoding(query, monkeypatch):
    from vip_fvs import video_retrieval

    profile = _profile()
    snapshot = _snapshot(profile)
    calls = []
    monkeypatch.setattr(video_retrieval, "read_admitted_video_revision", lambda *_: snapshot)
    with pytest.raises(ValueError, match="QUERY"):
        video_retrieval.rank_admitted_video_windows(
            Path("/synthetic/index"), snapshot.generation_id, snapshot.revision_id,
            object(), _runtime(profile, calls=calls), query,
        )
    assert calls == []


def test_video_retrieval_refuses_profile_mismatch_before_query_encoding(monkeypatch):
    from vip_fvs import video_retrieval

    persisted_profile = _profile()
    snapshot = _snapshot(persisted_profile)
    other_profile = _profile(preprocessing_id="different-preprocess-v1")
    calls = []
    monkeypatch.setattr(video_retrieval, "read_admitted_video_revision", lambda *_: snapshot)
    with pytest.raises(ValueError, match="PROFILE_INCOMPATIBLE"):
        video_retrieval.rank_admitted_video_windows(
            Path("/synthetic/index"), snapshot.generation_id, snapshot.revision_id,
            object(), _runtime(other_profile, calls=calls), "query",
        )
    assert calls == []


def test_video_retrieval_rejects_non_unit_persisted_vector_without_normalizing(monkeypatch):
    from dataclasses import replace

    from vip_fvs import video_retrieval

    profile = _profile()
    snapshot = _snapshot(profile)
    malformed = replace(
        snapshot,
        vectors=(np.asarray([2.0, 0.0], dtype="<f4").tobytes(), *snapshot.vectors[1:]),
    )
    monkeypatch.setattr(video_retrieval, "read_admitted_video_revision", lambda *_: malformed)
    with pytest.raises(ValueError, match="PERSISTED_VECTOR_INVALID"):
        video_retrieval.rank_admitted_video_windows(
            Path("/synthetic/index"), snapshot.generation_id, snapshot.revision_id,
            object(), _runtime(profile), "query",
        )


def test_empty_ranked_result_still_requires_compatible_profile(monkeypatch):
    from dataclasses import replace

    from vip_fvs import video_retrieval

    profile = _profile()
    snapshot = replace(_snapshot(profile), records=(), vectors=())
    monkeypatch.setattr(video_retrieval, "read_admitted_video_revision", lambda *_: snapshot)
    result = video_retrieval.rank_admitted_video_windows(
        Path("/synthetic/index"), snapshot.generation_id, snapshot.revision_id,
        object(), _runtime(profile), "query",
    )
    assert result.hits == ()
    with pytest.raises(ValueError, match="PROFILE_INCOMPATIBLE"):
        video_retrieval.rank_admitted_video_windows(
            Path("/synthetic/index"), snapshot.generation_id, snapshot.revision_id,
            object(), _runtime(_profile(model_identity="other-model")), "query",
        )


def test_provisional_real_eg2_isolated_from_normal_synthetic_retrieval():
    from persistent_local_index.video_persistence import AdmissionTrustExpectation, VideoBuildSpec, build_video_identity
    from vip_fvs import video_retrieval
    from vip_fvs.local_semantic import RealEG2Profile, resolve_real_eg2_runtime

    # P13-R10 & P13-R11: provisional_qualification=True cannot enter normal admitted retrieval
    trust = AdmissionTrustExpectation(
        video_generation_id="a" * 64,
        video_revision_id="11111111-1111-4111-8111-111111111111",
        admission_receipt_sha256="b" * 64,
        provisional_qualification=True,
        expected_qualification_mode="REAL_EG2",
    )
    with pytest.raises(ValueError, match="VIDEO_PROVISIONAL_QUALIFICATION_NOT_ADMITTED"):
        video_retrieval.rank_admitted_video_windows(
            Path("/synthetic/index"), trust.video_generation_id, trust.video_revision_id,
            trust, _runtime(_profile()), "query",
        )

    # P13-R12: real and synthetic VideoBuildSpec produce disjoint generation IDs
    from persistent_local_index.video_persistence import temporal_binding_sha256

    tb = temporal_binding_sha256(
        window_fingerprint="f" * 64,
        occurrence_id="occ-1",
        source_revision_id="rev-1",
        source_sha256="e" * 64,
        authorization_ref="auth-1",
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=10,
        timebase_num=1,
        timebase_den=30,
    )
    syn_spec = VideoBuildSpec(
        runtime_identity="rt-1",
        space={"schema_id": "vip07.video-space.v1", "representation_kind": "VIDEO_WINDOW", "model_identity": "m", "processor_identity": "p", "encoder_contract_id": "c", "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176", "dimension": 768, "dtype": "<f4", "normalization_tolerance": 1e-6},
        policy={"schema_id": "vip07.video-policy.v1", "window_construction_id": "w", "sampling_policy_id": "s", "sampling_policy_version": 1, "preprocessing_id": "pre", "stream_selection_policy_id": "str", "source_time_policy_id": "source-pts-v1"},
        declared_inventory=[{"inventory_ordinal": 0, "occurrence_id": "occ-1", "source_revision_id": "rev-1", "source_sha256": "e" * 64, "authorization_ref": "auth-1"}],
        expected_coverage=[{"expected_ordinal": 0, "window_fingerprint": "f" * 64, "source_sha256": "e" * 64, "stream_index": 0, "start_pts": 0, "end_pts_exclusive": 10, "timebase_num": 1, "timebase_den": 30, "construction_id": "w", "sampling_policy_id": "s", "sampling_policy_version": 1, "occurrence_bindings": [{"occurrence_id": "occ-1", "source_revision_id": "rev-1", "authorization_ref": "auth-1", "temporal_binding_sha256": tb}]}],
        qualification_mode="SYNTHETIC",
    )
    real_spec = VideoBuildSpec(
        runtime_identity=syn_spec.runtime_identity,
        space=syn_spec.space,
        policy=syn_spec.policy,
        declared_inventory=syn_spec.declared_inventory,
        expected_coverage=syn_spec.expected_coverage,
        qualification_mode="REAL_EG2",
    )
    assert build_video_identity(syn_spec).video_generation_id != build_video_identity(real_spec).video_generation_id

    # Real runtime cannot call normal synthetic retrieval
    real_profile = RealEG2Profile(
        profile_id="vip07-real-eg2-v1",
        model_identity="google/embeddinggemma-2",
        model_revision="f9972ac22e696a105c482202646979e33e4b5a1e",
        weights_sha256="1" * 64,
        processor_digest="2" * 64,
        processor_identity="EmbeddingGemma2Processor",
        encoder_contract_id="vip07-real-eg2-contract-v1",
        preprocessing_id="vip07-real-eg2-preproc-v1",
        prompt_name="Retrieval-query",
        representation_kind="VIDEO_WINDOW",
    )
    unit = np.zeros((1, 768), dtype=np.float32)
    unit[0, 0] = 1.0
    real_rt = resolve_real_eg2_runtime(
        profile=real_profile,
        text_encoder=lambda q: np.repeat(unit, len(q), axis=0),
        video_encoder=lambda ws: None,
    )
    with pytest.raises(ValueError, match="VIDEO_RETRIEVAL_CHECKED_SYNTHETIC_RUNTIME_REQUIRED"):
        video_retrieval.rank_admitted_video_windows(
            Path("/synthetic/index"), "a" * 64, "11111111-1111-4111-8111-111111111111",
            object(), real_rt, "query",
        )


def test_default_synthetic_reader_refuses_persisted_real_eg2_and_ordinary_admission_refuses(tmp_path):
    from persistent_local_index.video_persistence import (
        AdmissionDecision,
        AdmissionTrustExpectation,
        VideoBuildSpec,
        append_video_window,
        begin_video_finalization,
        build_video_identity,
        open_video_revision,
        publish_video_admission,
        read_admitted_video_revision,
        record_provisional_real_eg2_qualification,
        resume_video_finalization,
        temporal_binding_sha256,
        video_revision_paths,
    )
    from vip_fvs.eg2_runtime import (
        OrderedVideoFrame,
        OrderedVideoWindow,
        ProcessorReceipt,
        ordered_video_window_fingerprint,
    )

    window = OrderedVideoWindow(
        source_sha256="e" * 64,
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=10,
        timebase_num=1,
        timebase_den=30,
        construction_id="w",
        sampling_policy_id="s",
        sampling_policy_version=1,
        frames=(OrderedVideoFrame("f0", 1, "a" * 64, None),),
    )
    wf = ordered_video_window_fingerprint(window)
    tb = temporal_binding_sha256(
        window_fingerprint=wf,
        occurrence_id="occ-1",
        source_revision_id="rev-1",
        source_sha256="e" * 64,
        authorization_ref="auth-1",
        stream_index=0,
        start_pts=0,
        end_pts_exclusive=10,
        timebase_num=1,
        timebase_den=30,
    )
    real_spec = VideoBuildSpec(
        runtime_identity="rt-real",
        space={"schema_id": "vip07.video-space.v1", "representation_kind": "VIDEO_WINDOW", "model_identity": "m", "processor_identity": "p", "encoder_contract_id": "c", "d01_fingerprint": "4342bac72a65554bc06abb8eda6e5200da3393dbd3fda6427669a7cb6f8b4176", "dimension": 768, "dtype": "<f4", "normalization_tolerance": 1e-6},
        policy={"schema_id": "vip07.video-policy.v1", "window_construction_id": "w", "sampling_policy_id": "s", "sampling_policy_version": 1, "preprocessing_id": "pre", "stream_selection_policy_id": "str", "source_time_policy_id": "source-pts-v1"},
        declared_inventory=[{"inventory_ordinal": 0, "occurrence_id": "occ-1", "source_revision_id": "rev-1", "source_sha256": "e" * 64, "authorization_ref": "auth-1"}],
        expected_coverage=[{"expected_ordinal": 0, "window_fingerprint": wf, "source_sha256": "e" * 64, "stream_index": 0, "start_pts": 0, "end_pts_exclusive": 10, "timebase_num": 1, "timebase_den": 30, "construction_id": "w", "sampling_policy_id": "s", "sampling_policy_version": 1, "occurrence_bindings": [{"occurrence_id": "occ-1", "source_revision_id": "rev-1", "authorization_ref": "auth-1", "temporal_binding_sha256": tb}]}],
        qualification_mode="REAL_EG2",
    )
    identity = build_video_identity(real_spec)
    paths = video_revision_paths(tmp_path / "vid", identity.video_generation_id, identity.video_revision_id)
    vec = np.zeros((1, 768), dtype=np.float32)
    vec[0, 0] = 1.0
    receipt_obj = ProcessorReceipt(
        window_fingerprint=wf,
        frame_ids=("f0",),
        decoded_input_sha256s=("a" * 64,),
        retained_frame_count=1,
        output_frame_ids=("f0",),
        evidence_scope="preflight",
        processor_tensor_sha256=None,
        model_consumed_tensor_sha256=None,
    )
    with open_video_revision(paths, identity, create=True) as store:
        append_video_window(
            store,
            window,
            receipt_obj,
            real_spec.expected_coverage[0]["occurrence_bindings"],
            vec[0],
        )
        begin_video_finalization(store)
    seal = resume_video_finalization(paths, identity)

    # Q-R08: ordinary admission writer refuses REAL_EG2 seal
    with pytest.raises(ValueError, match="VIDEO_REAL_MODE_CANNOT_RECEIVE_ORDINARY_ADMISSION"):
        publish_video_admission(
            paths,
            seal,
            AdmissionDecision(decision="ADMITTED", trusted_authorization_ref="auth"),
            AdmissionTrustExpectation(identity.video_generation_id, identity.video_revision_id, "0" * 64),
        )

    # Provisional qualification receipt succeeds, but default synthetic reader refuses it (Q-R07)
    prov_receipt, prov_digest = record_provisional_real_eg2_qualification(paths, seal, trusted_authorization_ref="p13-qual")
    assert prov_receipt["decision"] == "PROVISIONAL_QUALIFICATION"
    with pytest.raises(ValueError):
        read_admitted_video_revision(
            paths,
            AdmissionTrustExpectation(identity.video_generation_id, identity.video_revision_id, prov_digest),
        )


@pytest.mark.parametrize("mutation", [
    ("video_space_id", "0" * 64),
    ("schema_id", "vip07.video-space.v2"),
    ("d01_fingerprint", "0" * 64),
    ("representation_kind", "IMAGE"),
    ("model_identity", "other-model"),
    ("processor_identity", "other-processor"),
    ("encoder_contract_id", "other-encoder"),
    ("dimension", 3),
    ("dtype", "<f8"),
    ("normalization_tolerance", 1e-5),
    ("extra_field", "injected"),
])
def test_require_compatible_snapshot_rejects_tampered_space_or_id(mutation):
    from vip_fvs import video_retrieval

    profile = _profile()
    runtime = _runtime(profile)
    snapshot = _snapshot(profile)
    field, value = mutation
    if field == "video_space_id":
        candidates = (replace(snapshot, video_space_id=value),)
    else:
        tampered_space = dict(snapshot.space)
        tampered_space[field] = value
        candidates = (
            replace(snapshot, space=tampered_space),
            replace(
                snapshot,
                space=tampered_space,
                video_space_id=video_retrieval.derive_video_space_id(tampered_space),
            ),
        )
    for bad_snapshot in candidates:
        with pytest.raises(ValueError, match="VIDEO_RETRIEVAL_PROFILE_INCOMPATIBLE"):
            video_retrieval._require_compatible_snapshot(
                bad_snapshot, snapshot.generation_id, snapshot.revision_id, runtime,
            )


def test_require_compatible_snapshot_matches_persisted_build_video_identity():
    from persistent_local_index.video_persistence import VideoBuildSpec, build_video_identity
    from vip_fvs import video_retrieval

    profile = _profile()
    runtime = _runtime(profile)
    template = VideoBuildSpec.synthetic_fixture()
    bound_spec = runtime.bind_video_build_spec(template)
    identity = build_video_identity(bound_spec)
    binding = video_retrieval._binding_from_runtime_profile(profile)
    assert binding.video_space_id == identity.video_space_id
    assert binding.canonical_space() == identity.space
    snapshot = replace(_snapshot(profile), video_space_id=identity.video_space_id, space=identity.space)
    video_retrieval._require_compatible_snapshot(
        snapshot, snapshot.generation_id, snapshot.revision_id, runtime,
    )


def test_score_video_window_vectors_chunked_float64_exact_parity():
    from vip_fvs import video_retrieval

    dim = 16
    profile = _profile(dimension=dim)
    rng = np.random.default_rng(42)
    num_rows = video_retrieval._SCORE_CHUNK_ROWS + 37
    raw = rng.standard_normal((num_rows, dim)).astype(np.float64)
    raw /= np.linalg.norm(raw, axis=1, keepdims=True)
    window_vectors = raw.astype(np.float32)
    # Re-normalize in float32 if needed so every float32 row stays within 1e-6 of unit norm.
    row_norms = np.linalg.norm(window_vectors.astype(np.float64), axis=1, keepdims=True)
    window_vectors = (window_vectors.astype(np.float64) / row_norms).astype(np.float32)

    q_raw = rng.standard_normal(dim).astype(np.float64)
    q_raw /= np.linalg.norm(q_raw)
    query_vector = q_raw.astype(np.float32)
    query64 = query_vector.astype(np.float64)

    expected = tuple(
        (float(np.sum(query64 * row.astype(np.float64), dtype=np.float64)), idx)
        for idx, row in enumerate(window_vectors)
    )
    actual = video_retrieval.score_video_window_vectors(query_vector, window_vectors, profile)
    assert actual == expected


@pytest.mark.parametrize("bad_row", [
    np.asarray([np.nan, 0.0], dtype=np.float32),
    np.asarray([np.inf, 0.0], dtype=np.float32),
    np.asarray([0.0, 0.0], dtype=np.float32),
    np.asarray([1.0 + 1e-4, 0.0], dtype=np.float32),
])
def test_score_video_window_vectors_rejects_invalid_row_in_later_chunk(bad_row):
    from vip_fvs import video_retrieval

    profile = _profile(dimension=2)
    num_rows = video_retrieval._SCORE_CHUNK_ROWS + 10
    window_vectors = np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (num_rows, 1))
    window_vectors[video_retrieval._SCORE_CHUNK_ROWS + 5] = bad_row
    query_vector = np.asarray([1.0, 0.0], dtype=np.float32)

    with pytest.raises(ValueError, match="VIDEO_RETRIEVAL_WINDOW_EMBEDDING_INVALID"):
        video_retrieval.score_video_window_vectors(query_vector, window_vectors, profile)



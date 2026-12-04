from __future__ import annotations

import importlib.util
from dataclasses import FrozenInstanceError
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
        "representation_kind": "VIDEO_WINDOW",
        "model_identity": profile.model_identity,
        "processor_identity": profile.processor_identity,
        "encoder_contract_id": profile.encoder_contract_id,
        "d01_fingerprint": profile.d01_fingerprint,
        "dimension": profile.dimension,
        "dtype": "<f4",
        "normalization_tolerance": profile.normalization_tolerance,
    }
    return AdmittedVideoRevisionSnapshot(
        generation_id="c" * 64,
        revision_id="123e4567-e89b-42d3-a456-426614174000",
        video_space_id="d" * 64,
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

from __future__ import annotations

from dataclasses import replace
import hashlib

import numpy as np
import pytest

from persistent_local_index.video_persistence import (
    AdmittedVideoRevisionSnapshot,
    AdmittedVideoWindowRecord,
    VideoWindowOccurrence,
)
from vip_fvs.local_semantic import SyntheticEG2Profile, resolve_synthetic_eg2_runtime
from vip_fvs.pilot_retrieval import PilotRetrievalAuthority, retrieve_pilot_video_windows


def _fixture():
    profile = SyntheticEG2Profile(
        profile_id="pilot-video-v1",
        model_identity="synthetic-model-v1",
        processor_identity="synthetic-processor-v1",
        encoder_contract_id="synthetic-video-v1",
        preprocessing_id="synthetic-preprocess-v1",
        dimension=2,
        normalization_tolerance=1e-6,
    )
    source = "a" * 64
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
    records = tuple(
        AdmittedVideoWindowRecord(
            vector_row_id=i,
            expected_ordinal=i,
            metadata={
                "window_fingerprint": f"{i + 1:064x}",
                "source_sha256": source,
                "stream_index": 2,
                "start_pts": 900 + i * 300,
                "end_pts_exclusive": 1200 + i * 300,
                "timebase_num": 1,
                "timebase_den": 25,
                "frames": (),
            },
            occurrence_bindings=(VideoWindowOccurrence(
                f"occ-{i}", f"revision-{i}", "synthetic-scope", "b" * 64,
            ),),
            processor_receipt={"evidence_scope": "synthetic"},
        )
        for i in range(2)
    )
    snapshot = AdmittedVideoRevisionSnapshot(
        generation_id="c" * 64,
        revision_id="123e4567-e89b-42d3-a456-426614174000",
        video_space_id="d" * 64,
        runtime_identity=profile.profile_fingerprint,
        space=space,
        policy=policy,
        records=records,
        vectors=(
            np.asarray([1.0, 0.0], dtype="<f4").tobytes(),
            np.asarray([0.0, 1.0], dtype="<f4").tobytes(),
        ),
    )
    calls = []

    def embed(texts):
        calls.append(tuple(texts))
        return np.tile(np.asarray([[1.0, 0.0]], dtype=np.float32), (len(texts), 1))

    runtime = resolve_synthetic_eg2_runtime(
        profile=profile, text_encoder=embed, video_encoder=lambda _windows: None,
    )
    query = "synthetic ballet turn"
    authority = PilotRetrievalAuthority(
        run_id="pilot-run-synthetic-01",
        query_sha256=hashlib.sha256(query.encode("utf-8")).hexdigest(),
        generation_id=snapshot.generation_id,
        revision_id=snapshot.revision_id,
        video_space_id=snapshot.video_space_id,
        profile_fingerprint=profile.profile_fingerprint,
        source_sha256s=(source,),
        window_fingerprints=tuple(r.metadata["window_fingerprint"] for r in records),
    )
    return snapshot, runtime, query, authority, calls


def test_pilot_retrieval_uses_exact_query_scope_and_shared_scorer_attribution(monkeypatch):
    import vip_fvs.video_retrieval as video_retrieval

    snapshot, runtime, query, authority, calls = _fixture()
    score_calls = []
    original = video_retrieval._score_video_window_snapshot

    def score(*args, **kwargs):
        score_calls.append((args, kwargs))
        return original(*args, **kwargs)

    monkeypatch.setattr(video_retrieval, "_score_video_window_snapshot", score)
    from vip_fvs import pilot_retrieval
    monkeypatch.setattr(pilot_retrieval, "_score_video_window_snapshot", score)

    result = retrieve_pilot_video_windows(snapshot, runtime, query, authority)

    assert calls == [(query,)]
    assert len(score_calls) == 1
    assert result.run_id == authority.run_id
    assert result.query_sha256 == authority.query_sha256
    assert [hit.rank for hit in result.hits] == [1, 2]
    assert [hit.vector_row_id for hit in result.hits] == [0, 1]
    first = result.hits[0]
    assert (first.generation_id, first.revision_id, first.video_space_id) == (
        snapshot.generation_id, snapshot.revision_id, snapshot.video_space_id,
    )
    assert first.source_sha256 == "a" * 64
    assert first.stream_index == 2
    assert (first.start_pts, first.end_pts_exclusive) == (900, 1200)
    assert (first.timebase_num, first.timebase_den) == (1, 25)


def test_pilot_retrieval_refuses_query_index_and_corpus_scope_drift():
    snapshot, runtime, query, authority, _ = _fixture()

    with pytest.raises(ValueError, match="PILOT_RETRIEVAL_QUERY_SCOPE_MISMATCH"):
        retrieve_pilot_video_windows(snapshot, runtime, query + " ", authority)
    with pytest.raises(ValueError, match="PILOT_RETRIEVAL_INDEX_SCOPE_MISMATCH"):
        retrieve_pilot_video_windows(
            replace(snapshot, generation_id="e" * 64), runtime, query, authority,
        )
    altered = replace(snapshot.records[0], metadata={
        **snapshot.records[0].metadata,
        "window_fingerprint": "f" * 64,
    })
    with pytest.raises(ValueError, match="PILOT_RETRIEVAL_CORPUS_SCOPE_MISMATCH"):
        retrieve_pilot_video_windows(
            replace(snapshot, records=(altered, snapshot.records[1])), runtime, query, authority,
        )


def test_pilot_retrieval_rejects_unchecked_runtime_before_embedding():
    snapshot, runtime, query, authority, calls = _fixture()
    with pytest.raises(ValueError, match="PILOT_RETRIEVAL_SYNTHETIC_RUNTIME_REQUIRED"):
        retrieve_pilot_video_windows(snapshot, object(), query, authority)
    assert calls == []


def test_pilot_retrieval_does_not_write_or_reopen_persistence(monkeypatch):
    snapshot, runtime, query, authority, _ = _fixture()
    import persistent_local_index.video_persistence as persistence

    def forbidden(*_args, **_kwargs):
        raise AssertionError("pilot retrieval must consume the supplied snapshot")

    monkeypatch.setattr(persistence, "read_admitted_video_revision", forbidden)
    result = retrieve_pilot_video_windows(snapshot, runtime, query, authority, top_k=1)
    assert len(result.hits) == 1

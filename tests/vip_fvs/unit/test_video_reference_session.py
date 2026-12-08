from __future__ import annotations

from vip_fvs.video_reference_session import (
    MAX_CANDIDATE_RECORDS,
    MAX_HISTORY_BYTES,
    RETENTION_SECONDS,
    VideoReferenceSessionHistory,
)


def _result(*, fp="window-1", generation="g1", query="dance", modality="VIDEO_REFERENCE", rank=1):
    return {
        "generation_id": generation,
        "revision_id": "r1",
        "video_space_id": "space1",
        "profile_fingerprint": "profile1",
        "query_provenance": {"query_modality": modality, "original_query": query, "reference_id": "ref1"},
        "hits": [{
            "rank": rank, "score": 0.9, "window_fingerprint": fp,
            "source_revision_id": "source-r1", "occurrence_id": "occ1",
            "occurrence_bindings": [{"source_revision_id": "source-r1", "occurrence_id": "occ1"}],
            "source_sha256": "a" * 64, "frames": [{"image_bytes": b"secret"}],
            "image_bytes": b"secret", "path": "/private/video.mp4", "embedding": [1.0],
        }],
    }


def test_session_is_instance_scoped_and_untrusted_or_wrong_key_is_not_observed():
    first = VideoReferenceSessionHistory()
    second = VideoReferenceSessionHistory()
    first.record_search(first.session_key, "VIDEO_REFERENCE", _result())
    identity = {
        "generation_id": "g1", "index_revision_id": "r1", "video_space_id": "space1",
        "profile_fingerprint": "profile1", "window_fingerprint": "window-1",
        "source_revision_id": "source-r1",
    }
    assert first.resolve(first.session_key, identity).status == "MATCHED"
    assert first.resolve(second.session_key, identity).status == "NOT_OBSERVED"
    assert second.resolve(second.session_key, identity).status == "NOT_OBSERVED"
    assert first.session_key != second.session_key


def test_exact_full_identity_required_and_projection_is_live_and_private():
    history = VideoReferenceSessionHistory()
    key = history.session_key
    history.record_search(key, "VIDEO_REFERENCE", _result())
    identity = {
        "generation_id": "g1", "index_revision_id": "r1", "video_space_id": "space1",
        "profile_fingerprint": "profile1", "window_fingerprint": "window-1",
        "source_revision_id": "source-r1",
    }
    assert history.resolve(key, identity).status == "MATCHED"
    for field in identity:
        changed = dict(identity, **{field: "wrong"})
        assert history.resolve(key, changed).status == "NOT_OBSERVED"
    projection = history.resolver_projection(key)
    row = projection["window-1"]
    assert row["retrieval_history_status"] == "MATCHED"
    assert row["query_modality"] == "VIDEO_REFERENCE"
    assert row["original_query"] == "dance"
    assert row["occurrence_bindings"] == [{"source_revision_id": "source-r1", "occurrence_id": "occ1"}]
    assert not {"image_bytes", "frames", "embedding", "path", "source_sha256"} & row.keys()
    row["occurrence_bindings"].clear()
    assert history.resolver_projection(key)["window-1"]["occurrence_bindings"]
    history.record_search(key, "VIDEO_REFERENCE", _result(fp="window-2", query="later"))
    assert history.resolver_projection(key)["window-2"]["original_query"] == "later"


def test_repeat_retrieval_and_cross_modality_collision_are_ambiguous():
    history = VideoReferenceSessionHistory()
    key = history.session_key
    history.record_search(key, "VIDEO_REFERENCE", _result())
    history.record_search(key, "VIDEO_REFERENCE", _result(query="again"))
    identity = {
        "generation_id": "g1", "index_revision_id": "r1", "video_space_id": "space1",
        "profile_fingerprint": "profile1", "window_fingerprint": "window-1",
        "source_revision_id": "source-r1",
    }
    assert history.resolve(key, identity).status == "AMBIGUOUS"
    assert history.resolver_projection(key)["window-1"] == {"retrieval_history_status": "AMBIGUOUS"}

    other = VideoReferenceSessionHistory()
    other.record_search(other.session_key, "POINT", _result(modality="POINT"))
    assert other.resolve(other.session_key, identity).status == "MATCHED"
    other.record_search(other.session_key, "TEXT_VIDEO", _result(modality="TEXT_VIDEO"))
    assert other.resolve(other.session_key, identity).status == "AMBIGUOUS"


def test_count_and_serialized_byte_overflow_fail_closed_without_eviction():
    history = VideoReferenceSessionHistory()
    key = history.session_key
    for i in range(MAX_CANDIDATE_RECORDS):
        history.record_search(key, "VIDEO_REFERENCE", _result(fp=f"w{i}"))
    history.record_search(key, "VIDEO_REFERENCE", _result(fp="overflow"))
    assert len(history._records) == 0
    assert history.resolve(key, {"window_fingerprint": "w0"}).status == "NOT_OBSERVED"
    assert history.resolver_projection(key) == {}

    byte_limited = VideoReferenceSessionHistory()
    for i in range(700):
        row = _result(fp=f"byte-{i}")
        row["hits"][0].update({
            "source_revision_id": "s" * 2048,
            "occurrence_id": "o" * 2048,
            "reference_id": "r" * 2048,
            "artifact_sha256": "a" * 2048,
        })
        byte_limited.record_search(byte_limited.session_key, "VIDEO_REFERENCE", row)
        if byte_limited.resolver_projection(byte_limited.session_key) == {}:
            break
    assert byte_limited.resolver_projection(byte_limited.session_key) == {}


def test_expiry_uses_monotonic_clock_and_does_not_rebind():
    now = [10.0]
    history = VideoReferenceSessionHistory(clock=lambda: now[0])
    key = history.session_key
    history.record_search(key, "VIDEO_REFERENCE", _result())
    now[0] += RETENTION_SECONDS
    assert history.resolve(key, {"window_fingerprint": "window-1"}).status == "NOT_OBSERVED"
    assert history.resolver_projection(key) == {}


def test_point_and_text_video_history_cannot_substitute_video_provenance():
    history = VideoReferenceSessionHistory()
    key = history.session_key
    history.record_search(key, "POINT", _result(modality="POINT"))
    history.record_search(key, "TEXT_VIDEO", _result(modality="TEXT_VIDEO"))
    identity = {
        "generation_id": "g1", "index_revision_id": "r1", "video_space_id": "space1",
        "profile_fingerprint": "profile1", "window_fingerprint": "window-1",
        "source_revision_id": "source-r1",
    }
    assert history.resolve(key, identity).status == "AMBIGUOUS"


def test_incomplete_identity_is_not_projected_as_matched():
    history = VideoReferenceSessionHistory()
    key = history.session_key
    incomplete = _result()
    incomplete["hits"][0].pop("occurrence_bindings")
    incomplete["hits"][0].pop("source_revision_id")
    incomplete["hits"][0].pop("occurrence_id")
    history.record_search(key, "VIDEO_REFERENCE", incomplete)
    assert "window-1" not in history.resolver_projection(key)

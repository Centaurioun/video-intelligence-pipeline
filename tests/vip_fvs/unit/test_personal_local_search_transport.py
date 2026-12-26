from __future__ import annotations

import argparse
import hashlib
from types import SimpleNamespace

import pytest

from vip_fvs.personal_local_library_search import (
    PersonalLocalLibrarySearchHit,
    PersonalLocalLibrarySearchResult,
)
from vip_fvs.personal_local_library_session import PersonalLocalLibrarySearchSession
from vip_fvs.personal_local_search_transport import (
    add_personal_local_library_search_startup_arguments,
    execute_personal_local_library_search,
    open_personal_local_library_search_from_transport_args,
    serialize_personal_local_library_search_b22,
)


def _hit(rank: int, score: float, suffix: str) -> PersonalLocalLibrarySearchHit:
    return PersonalLocalLibrarySearchHit(
        rank=rank,
        score=score,
        generation_id="g" * 64,
        revision_id="video-revision-1",
        row_id=rank - 1,
        expected_ordinal=rank - 1,
        window_fingerprint=f"window-{suffix}",
        occurrence_id=f"occurrence-{suffix}",
        source_revision_id=f"source-revision-{suffix}",
        source_sha256="s" * 64,
        stream_index=0,
        start_pts=1001 if rank == 1 else 0,
        end_pts_exclusive=2003 if rank == 1 else 2,
        timebase_num=1001 if rank == 1 else 1,
        timebase_den=30000 if rank == 1 else 30,
        processor_receipt={"profile_fingerprint": "p" * 64},
        policy={"representation": "VIDEO_WINDOW"},
    )


def test_library_startup_arguments_are_added_once_with_canonical_destinations():
    parser = argparse.ArgumentParser()
    add_personal_local_library_search_startup_arguments(parser)
    args = parser.parse_args([
        "--personal-local-library-search-authorization-record", "/tmp/auth.json",
        "--expected-personal-local-library-search-authorization-sha256", "a" * 64,
        "--personal-local-library-model-root", "/tmp/model",
        "--personal-local-library-model-revision", "revision",
        "--personal-local-library-weights-sha256", "b" * 64,
        "--personal-local-library-processor-digest", "c" * 64,
    ])
    assert args.personal_local_library_search_authorization_record == "/tmp/auth.json"
    assert args.expected_personal_local_library_search_authorization_sha256 == "a" * 64
    assert args.personal_local_library_model_root == "/tmp/model"
    assert args.personal_local_library_model_revision == "revision"
    assert args.personal_local_library_weights_sha256 == "b" * 64
    assert args.personal_local_library_processor_digest == "c" * 64


def test_opener_disabled_or_partial_arguments_fail_closed():
    assert open_personal_local_library_search_from_transport_args(SimpleNamespace()) == (None, None)
    with pytest.raises(ValueError, match="PERSONAL_LOCAL_LIBRARY_STARTUP_ARGUMENTS_INCOMPLETE"):
        open_personal_local_library_search_from_transport_args(
            SimpleNamespace(personal_local_library_search_authorization_record="/tmp/auth.json")
        )


def test_shared_search_emits_exact_b22_payload_and_preserves_zero_score_candidates(monkeypatch):
    snapshot_sha = "a" * 64
    compatibility_sha = "b" * 64
    query = "unseen song"
    query_sha = hashlib.sha256(query.encode("utf-8")).hexdigest()
    result = PersonalLocalLibrarySearchResult(
        query_id="q-123",
        snapshot_sha256=snapshot_sha,
        query_sha256=query_sha,
        compatibility_sha256=compatibility_sha,
        hits=(_hit(1, 0.0, "m4-a"), _hit(2, 0.0, "m4-b")),
    )
    session = object.__new__(PersonalLocalLibrarySearchSession)
    session.authorization = SimpleNamespace(to_dict=lambda: {
        "snapshot_sha256": snapshot_sha,
        "compatibility_sha256": compatibility_sha,
    })
    lease = SimpleNamespace(query_id="q-123")

    def execute_authorized_query(self, submitted_query, *, top_k, executor):
        assert submitted_query == query
        assert top_k == 2
        return executor.execute(lease)

    monkeypatch.setattr(
        PersonalLocalLibrarySearchSession,
        "execute_authorized_query",
        execute_authorized_query,
    )

    class Executor:
        def execute(self, submitted_lease):
            assert submitted_lease is lease
            return result

    result_out = execute_personal_local_library_search(
        session, Executor(), query=query, top_k=2,
    )
    assert result_out is result
    payload = serialize_personal_local_library_search_b22(result_out)

    assert set(payload) == {
        "query_id", "snapshot_sha256", "query_sha256", "compatibility_sha256", "hits",
    }
    assert payload["query_id"] == "q-123"
    assert payload["query_sha256"] == query_sha
    assert payload["compatibility_sha256"] == compatibility_sha
    assert len(payload["hits"]) == 2
    assert [hit["rank"] for hit in payload["hits"]] == [1, 2]
    assert [hit["score"] for hit in payload["hits"]] == [0.0, 0.0]
    assert [hit["occurrence_id"] for hit in payload["hits"]] == [
        "occurrence-m4-a", "occurrence-m4-b",
    ]
    assert [
        (hit["start_pts"], hit["end_pts_exclusive"], hit["timebase_num"], hit["timebase_den"])
        for hit in payload["hits"]
    ] == [(1001, 2003, 1001, 30000), (0, 2, 1, 30)]
    expected_hit_fields = {
        "rank", "score", "generation_id", "revision_id", "row_id", "expected_ordinal",
        "window_fingerprint", "occurrence_id", "source_revision_id", "source_sha256",
        "stream_index", "start_pts", "end_pts_exclusive", "timebase_num", "timebase_den",
        "processor_receipt", "policy", "evidence_class", "binding_eligible",
    }
    assert all(set(hit) == expected_hit_fields for hit in payload["hits"])
    assert all("source_availability" not in hit for hit in payload["hits"])
    assert all("source_availability_evidence" not in hit for hit in payload["hits"])
    assert all("candidate_type" not in hit for hit in payload["hits"])
    assert "status" not in payload


def test_shared_search_rejects_result_bound_to_another_query(monkeypatch):
    query = "blue door"
    snapshot_sha = "a" * 64
    compatibility_sha = "b" * 64
    result = PersonalLocalLibrarySearchResult(
        query_id="q-123",
        snapshot_sha256=snapshot_sha,
        query_sha256="c" * 64,
        compatibility_sha256=compatibility_sha,
        hits=(_hit(1, 0.8, "m4-a"),),
    )
    session = object.__new__(PersonalLocalLibrarySearchSession)
    session.authorization = SimpleNamespace(to_dict=lambda: {
        "snapshot_sha256": snapshot_sha,
        "compatibility_sha256": compatibility_sha,
    })
    lease = SimpleNamespace(query_id="q-123")

    def execute_authorized_query(self, _query, *, top_k, executor):
        return executor.execute(lease)

    monkeypatch.setattr(
        PersonalLocalLibrarySearchSession,
        "execute_authorized_query",
        execute_authorized_query,
    )

    class Executor:
        def execute(self, _lease):
            return result

    with pytest.raises(ValueError, match="LIBRARY_SEARCH_RESULT_BINDING_INVALID"):
        execute_personal_local_library_search(session, Executor(), query=query, top_k=1)


def test_opener_rejects_fake_and_real_eg2_mode_ambiguity(tmp_path):
    with pytest.raises(ValueError, match="FAKE_AND_REAL_EG2_MODE_AMBIGUOUS"):
        open_personal_local_library_search_from_transport_args(
            SimpleNamespace(
                fake_embedder=True,
                real_eg2_model_root=str(tmp_path / "model"),
            )
        )
    with pytest.raises(ValueError, match="FAKE_AND_REAL_EG2_MODE_AMBIGUOUS"):
        open_personal_local_library_search_from_transport_args(
            SimpleNamespace(
                fake_embedder=True,
                real_eg2_receipt_json=str(tmp_path / "receipt.json"),
            )
        )
    with pytest.raises(ValueError, match="FAKE_AND_REAL_EG2_MODE_AMBIGUOUS"):
        open_personal_local_library_search_from_transport_args(
            SimpleNamespace(
                fake_embedder=True,
                expected_real_eg2_receipt_sha256="a" * 64,
            )
        )


def test_opener_preserves_default_loader_and_sampler_without_fake_embedder(monkeypatch, tmp_path):
    from gate0.canonical_json import canonical_bytes
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from test_personal_local_library_session import _authorization
    from vip_fvs.eg2_model_loader import load_controlled_local_eg2_runtime

    _, model_root, identity, _, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    identity_path = tmp_path / "direct-identity.json"
    identity_raw = canonical_bytes(identity.canonical_record())
    identity_path.write_bytes(identity_raw)
    state_root = tmp_path / "state"
    state_root.mkdir()
    auth_value = _authorization(
        _root=state_root,
        _direct_path=identity_path,
        runtime_identity=identity.runtime_identity,
    )
    auth_raw = canonical_bytes(auth_value)
    auth_sha = hashlib.sha256(auth_raw).hexdigest()
    auth_path = tmp_path / "auth.json"
    auth_path.write_bytes(auth_raw)

    session = SimpleNamespace(close=lambda: None)
    monkeypatch.setattr(
        "vip_fvs.personal_local_library_session.open_existing_authorized_library_session",
        lambda **_kwargs: session,
    )
    args = SimpleNamespace(
        personal_local_library_search_authorization_record=str(auth_path),
        expected_personal_local_library_search_authorization_sha256=auth_sha,
        personal_local_library_model_root=str(model_root),
        personal_local_library_model_revision=identity.model_revision,
        personal_local_library_weights_sha256=identity.weights_sha256,
        personal_local_library_processor_digest=identity.processor_digest,
        fake_embedder=False,
    )
    opened_session, executor = open_personal_local_library_search_from_transport_args(args)
    assert opened_session is session
    assert executor._runtime_loader is load_controlled_local_eg2_runtime
    assert executor._resource_sampler is None


def test_opener_with_fake_embedder_binds_synthetic_loader_and_process_sampler(monkeypatch, tmp_path):
    import sys
    import numpy as np
    from gate0.canonical_json import canonical_bytes
    from test_eg2_candidate_identity import _fixed_fake_runtime_inputs
    from test_personal_local_library_session import _authorization
    from vip_fvs.personal_local_library_search import (
        _sample_process_resources,
        current_personal_local_library_implementation_sha256,
        current_personal_local_library_search_implementation_sha256,
    )
    from vip_fvs.personal_local_library_session import initialize_new_authorized_library_session

    _, model_root, identity, profiles, _, _ = _fixed_fake_runtime_inputs(tmp_path)
    identity_path = tmp_path / "direct-identity.json"
    identity_raw = canonical_bytes(identity.canonical_record())
    identity_path.write_bytes(identity_raw)
    state_root = tmp_path / "state"
    state_root.mkdir()
    auth_value = _authorization(
        _root=state_root,
        _direct_path=identity_path,
        runtime_identity=identity.runtime_identity,
        query_implementation_sha256=current_personal_local_library_search_implementation_sha256(),
        library_implementation_sha256=current_personal_local_library_implementation_sha256(),
    )
    auth_raw = canonical_bytes(auth_value)
    auth_sha = hashlib.sha256(auth_raw).hexdigest()
    auth_path = tmp_path / "auth.json"
    auth_path.write_bytes(auth_raw)
    preview = {name: auth_value[name] for name in (
        "snapshot_sha256", "members", "compatibility_sha256", "state_root_path",
        "state_root_device", "state_root_inode", "direct_modality_identity_path",
        "direct_modality_identity_sha256",
    )}
    init_session = initialize_new_authorized_library_session(
        trusted_local_preview=preview,
        stable_authorization_record=auth_raw,
        expected_authorization_sha256=auth_sha,
    )
    init_session.close()

    args = SimpleNamespace(
        personal_local_library_search_authorization_record=str(auth_path),
        expected_personal_local_library_search_authorization_sha256=auth_sha,
        personal_local_library_model_root=str(model_root),
        personal_local_library_model_revision=identity.model_revision,
        personal_local_library_weights_sha256=identity.weights_sha256,
        personal_local_library_processor_digest=identity.processor_digest,
        fake_embedder=True,
    )
    opened_session, executor = open_personal_local_library_search_from_transport_args(args)
    try:
        assert executor._resource_sampler is _sample_process_resources
        assert executor._runtime_loader is not None

        # Verify loader works without torch/sentence_transformers in sys.modules.
        monkeypatch.setitem(sys.modules, "torch", None)
        monkeypatch.setitem(sys.modules, "sentence_transformers", None)
        captured_runtimes = []

        class ProbeExecutor:
            def execute(self, active_lease):
                request = executor._controlled_library_loader_request(active_lease.construction_gate)
                point_rt, video_rt = executor._runtime_loader(**request)
                assert point_rt is None
                assert video_rt.profile == profiles[1]
                vecs1 = video_rt.embed_texts(("find leap", "second query"))
                vecs2 = video_rt.embed_texts(("find leap", "second query"))
                assert vecs1.shape == (2, profiles[1].dimension)
                assert vecs1.dtype == np.float32
                assert np.allclose(vecs1, vecs2)
                norms = np.linalg.norm(vecs1.astype(np.float64), axis=1)
                assert np.allclose(norms, 1.0, atol=1e-6)
                captured_runtimes.append(video_rt)
                active_lease.record_outcome(
                    "COMPLETED", constructor_entries=1,
                    query_encoding_attempts=1, query_encoding_successes=1,
                )
                return "ok"

        assert opened_session.execute_authorized_query("find leap", top_k=1, executor=ProbeExecutor()) == "ok"
        assert len(captured_runtimes) == 1
    finally:
        opened_session.close()


def test_serialize_b22_thaws_frozen_mapping_proxy_and_tuples_for_json_roundtrip():
    import json
    from types import MappingProxyType

    frozen_hit = PersonalLocalLibrarySearchHit(
        rank=1,
        score=0.5,
        generation_id="g" * 64,
        revision_id="video-revision-1",
        row_id=0,
        expected_ordinal=0,
        window_fingerprint="w" * 64,
        occurrence_id="occ-1",
        source_revision_id="source-rev-1",
        source_sha256="s" * 64,
        stream_index=0,
        start_pts=1001,
        end_pts_exclusive=2003,
        timebase_num=1001,
        timebase_den=30000,
        processor_receipt=MappingProxyType({
            "frame_ids": ("frame-0",),
            "nested": MappingProxyType({"k": ("v",)}),
        }),
        policy=MappingProxyType({
            "sampling_policy_id": "policy-1",
            "tags": ("a", "b"),
        }),
    )
    query = "find leap"
    result = PersonalLocalLibrarySearchResult(
        query_id="q-1",
        snapshot_sha256="a" * 64,
        query_sha256=hashlib.sha256(query.encode("utf-8")).hexdigest(),
        compatibility_sha256="b" * 64,
        hits=(frozen_hit,),
    )
    payload = serialize_personal_local_library_search_b22(result)
    assert json.loads(json.dumps(payload)) == payload
    assert payload["hits"][0]["processor_receipt"] == {
        "frame_ids": ["frame-0"],
        "nested": {"k": ["v"]},
    }
    assert payload["hits"][0]["policy"] == {
        "sampling_policy_id": "policy-1",
        "tags": ["a", "b"],
    }


def test_serialize_b22_rejects_invalid_and_not_observed_evidence_classes():
    from dataclasses import replace

    query = "find leap"
    query_sha = hashlib.sha256(query.encode("utf-8")).hexdigest()

    for approved in ("MEASURED", "MATCHED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED", "EDITORIAL_INFERENCE"):
        hit = replace(_hit(1, 0.5, "ok"), evidence_class=approved)
        result = PersonalLocalLibrarySearchResult(
            query_id="q-1",
            snapshot_sha256="a" * 64,
            query_sha256=query_sha,
            compatibility_sha256="b" * 64,
            hits=(hit,),
        )
        payload = serialize_personal_local_library_search_b22(result)
        assert payload["hits"][0]["evidence_class"] == approved

    for invalid in ("NOT_OBSERVED", "", "OBSERVED", "UNKNOWN", None, 123):
        hit = replace(_hit(1, 0.5, "bad"), evidence_class=invalid)
        result = PersonalLocalLibrarySearchResult(
            query_id="q-1",
            snapshot_sha256="a" * 64,
            query_sha256=query_sha,
            compatibility_sha256="b" * 64,
            hits=(hit,),
        )
        with pytest.raises(ValueError, match="^INVALID_EVIDENCE_CLASS$"):
            serialize_personal_local_library_search_b22(result)

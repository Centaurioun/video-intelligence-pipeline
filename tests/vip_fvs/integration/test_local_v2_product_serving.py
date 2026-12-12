from __future__ import annotations

import pytest


def _strict_ordinary_v2_response(monkeypatch, *, authorization_ref: str):
    """Serve one synthetic hit through the real Strict wrapper boundary."""
    from pathlib import Path

    from persistent_local_index.video_persistence import (
        AdmittedVideoRevisionSnapshot,
        VideoWindowOccurrence,
        _ADMITTED_VIDEO_SNAPSHOT_SEAL,
        video_revision_paths,
    )
    from persistent_local_index import video_persistence
    from vip_fvs import local_semantic, ordinary_v2_admission, video_retrieval, video_serving
    from vip_fvs.local_semantic import CheckedRealEG2Runtime, DirectModalityEG2Identity
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles

    digest = "a" * 64
    identity = DirectModalityEG2Identity(
        representation_id="vip07-real-eg2-point-direct-modality-v2", representation_version=2,
        model_revision="fixture-revision", model_inventory_sha256=digest, weights_sha256="b" * 64,
        processor_identity="EmbeddingGemma2Processor", processor_digest="c" * 64,
        tokenizer_inventory_sha256="d" * 64, effective_modality_config_sha256="e" * 64,
        runtime_lock_sha256="f" * 64, runtime_identity="fixture-runtime", package_set_sha256="1" * 64,
        lexical_interpreter_sha256="2" * 64, encoder_contract_id="fixture-contract",
        encoder_implementation_sha256="3" * 64, prompt_name="Retrieval-query", prompt_task="search result",
        prompt_text="task: search result | query: ", route_contract_id="fixture-route",
        preprocessing_policy_id="fixture-preprocessing", capability_kind="POINT",
    )
    profile = _build_direct_modality_eg2_profiles(identity)[1]
    runtime = CheckedRealEG2Runtime(
        profile=profile, text_encoder=lambda _queries: None, video_encoder=lambda _windows: None,
        is_test_double=True,
    )
    snapshot = AdmittedVideoRevisionSnapshot(
        generation_id="generation-1", revision_id="revision-1", video_space_id="space-1",
        runtime_identity=profile.profile_fingerprint, space={}, policy={}, records=(), vectors=(),
        _seal=_ADMITTED_VIDEO_SNAPSHOT_SEAL,
    )
    capability = ordinary_v2_admission.VerifiedOrdinaryV2AdmissionCapability(
        snapshot_sha256="4" * 64, admission_commitment_sha256="5" * 64,
        generation_id=snapshot.generation_id, revision_id=snapshot.revision_id,
        _seal=ordinary_v2_admission._ADMISSION_SEAL,
    )
    source_sha256 = "6" * 64
    frame_digest = "7" * 64
    hit = video_retrieval.VideoWindowSearchHit(
        rank=1, score=0.875, generation_id=snapshot.generation_id, revision_id=snapshot.revision_id,
        video_space_id=snapshot.video_space_id, profile_fingerprint=profile.profile_fingerprint,
        vector_row_id=4, expected_ordinal=0, window_fingerprint="8" * 64,
        source_sha256=source_sha256, stream_index=2, start_pts=90000, end_pts_exclusive=99000,
        timebase_num=1, timebase_den=90000,
        occurrence_bindings=(VideoWindowOccurrence(
            "occ-1", "source-rev-1", authorization_ref, "9" * 64,
        ),),
        frames=({"frame_id": "frame-1", "pts": 90000, "decoded_input_sha256": frame_digest},),
        policy={"schema_id": "vip07.video-policy.v1", "source_time_policy_id": "strict-timebase-v1",
                "evidence_scope": "forward_bound"},
        processor_receipt={
            "schema_id": "vip07.video-processor-receipt.v1", "frame_ids": ["frame-1"],
            "output_frame_ids": ["frame-1"], "decoded_input_sha256s": [frame_digest],
            "retained_frame_count": 1, "evidence_scope": "preflight",
        },
        evidence_class="MATCHED", binding_eligible=True,
    )
    result = video_retrieval.VideoWindowSearchResult(
        query="dancer turns", generation_id=snapshot.generation_id, revision_id=snapshot.revision_id,
        video_space_id=snapshot.video_space_id, profile_fingerprint=profile.profile_fingerprint,
        hits=(hit,),
    )
    monkeypatch.setattr(local_semantic, "is_controlled_real_runtime", lambda _runtime: True)
    monkeypatch.setattr(
        video_persistence,
        "read_admitted_ordinary_v2_video_revision", lambda *_args, **_kwargs: (snapshot, capability),
    )
    monkeypatch.setattr(video_retrieval, "search_admitted_ordinary_v2_video_snapshot",
                        lambda **_kwargs: result)
    return video_serving.search_admitted_ordinary_v2_video(
        paths=video_revision_paths(Path("/tmp/vip-local-v2-index"), "a" * 64,
                                   "123e4567-e89b-42d3-a456-426614174000"),
        commitment=object(), source_rights=object(), output_evidence=object(),
        source_rights_trust=object(), output_trust=object(), source_rights_expected_scope=object(),
        output_expected_scope=object(), runtime=runtime, query=result.query, top_k=1, now_utc=object(),
    )


def test_ordinary_v2_strict_hit_matches_r193_response_contract(monkeypatch):
    # Exact response shape and values from the R193 Strict projection baseline.
    from vip_fvs.local_semantic import DirectModalityEG2Identity
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles

    result = _strict_ordinary_v2_response(
        monkeypatch, authorization_ref="synthetic-authorization-r276",
    )
    identity = DirectModalityEG2Identity(
        representation_id="vip07-real-eg2-point-direct-modality-v2", representation_version=2,
        model_revision="fixture-revision", model_inventory_sha256="a" * 64, weights_sha256="b" * 64,
        processor_identity="EmbeddingGemma2Processor", processor_digest="c" * 64,
        tokenizer_inventory_sha256="d" * 64, effective_modality_config_sha256="e" * 64,
        runtime_lock_sha256="f" * 64, runtime_identity="fixture-runtime", package_set_sha256="1" * 64,
        lexical_interpreter_sha256="2" * 64, encoder_contract_id="fixture-contract",
        encoder_implementation_sha256="3" * 64, prompt_name="Retrieval-query", prompt_task="search result",
        prompt_text="task: search result | query: ", route_contract_id="fixture-route",
        preprocessing_policy_id="fixture-preprocessing", capability_kind="POINT",
    )
    profile_fingerprint = _build_direct_modality_eg2_profiles(identity)[1].profile_fingerprint
    frame_digest = "7" * 64
    assert result == {
        "operation": "query-video", "status": "OK", "query": "dancer turns",
        "generation_id": "generation-1", "revision_id": "revision-1",
        "representation_kind": "VIDEO_WINDOW", "video_space_id": "space-1",
        "profile_fingerprint": profile_fingerprint,
        "hits": [{
            "rank": 1, "score": 0.875, "representation_kind": "VIDEO_WINDOW",
            "generation_id": "generation-1", "revision_id": "revision-1", "video_space_id": "space-1",
            "profile_fingerprint": profile_fingerprint, "vector_row_id": 4, "expected_ordinal": 0,
            "window_fingerprint": "8" * 64, "source_sha256": "6" * 64, "stream_index": 2,
            "start_pts": 90000, "end_pts_exclusive": 99000, "timebase_num": 1, "timebase_den": 90000,
            "occurrence_bindings": [{
                "occurrence_id": "occ-1", "source_revision_id": "source-rev-1",
                "authorization_ref": "synthetic-authorization-r276", "temporal_binding_sha256": "9" * 64,
            }],
            "frames": [{"frame_id": "frame-1", "pts": 90000, "decoded_input_sha256": frame_digest}],
            "policy": {"schema_id": "vip07.video-policy.v1", "source_time_policy_id": "strict-timebase-v1",
                       "evidence_scope": "forward_bound"},
            "processor_receipt": {
                "schema_id": "vip07.video-processor-receipt.v1", "frame_ids": ["frame-1"],
                "output_frame_ids": ["frame-1"], "decoded_input_sha256s": [frame_digest],
                "retained_frame_count": 1, "evidence_scope": "preflight",
            },
            "evidence_class": "MATCHED", "binding_eligible": True,
        }],
    }


def test_ordinary_v2_strict_hit_preserves_r193_unsafe_authorization_ref_refusal(monkeypatch):
    with pytest.raises(ValueError, match="VIDEO_QUERY_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        _strict_ordinary_v2_response(monkeypatch, authorization_ref="private-path/authorization.json")


def test_ordinary_v2_search_refuses_snapshot_without_capability_before_encoding(monkeypatch):
    from persistent_local_index.video_persistence import AdmittedVideoRevisionSnapshot, _ADMITTED_VIDEO_SNAPSHOT_SEAL
    from vip_fvs import ordinary_v2_admission, video_retrieval
    from vip_fvs.local_semantic import (
        CheckedRealEG2Runtime, DirectModalityEG2Identity,
    )
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles

    digest = "a" * 64
    identity = DirectModalityEG2Identity(
        representation_id="vip07-real-eg2-point-direct-modality-v2", representation_version=2,
        model_revision="fixture-revision", model_inventory_sha256=digest, weights_sha256="b" * 64,
        processor_identity="EmbeddingGemma2Processor", processor_digest="c" * 64,
        tokenizer_inventory_sha256="d" * 64, effective_modality_config_sha256="e" * 64,
        runtime_lock_sha256="f" * 64, runtime_identity="fixture-runtime", package_set_sha256="1" * 64,
        lexical_interpreter_sha256="2" * 64, encoder_contract_id="fixture-contract",
        encoder_implementation_sha256="3" * 64, prompt_name="Retrieval-query", prompt_task="search result",
        prompt_text="task: search result | query: ", route_contract_id="fixture-route",
        preprocessing_policy_id="fixture-preprocessing", capability_kind="POINT",
    )
    profile = _build_direct_modality_eg2_profiles(identity)[1]
    encoding_calls = []
    runtime = CheckedRealEG2Runtime(
        profile=profile,
        text_encoder=lambda queries: encoding_calls.append(tuple(queries)),
        video_encoder=lambda _windows: None,
        is_test_double=True,
    )
    monkeypatch.setattr(video_retrieval, "is_controlled_real_runtime", lambda _runtime: True)
    snapshot = AdmittedVideoRevisionSnapshot(
        generation_id="generation-1", revision_id="revision-1", video_space_id="space-1",
        runtime_identity=profile.profile_fingerprint, space={}, policy={}, records=(), vectors=(),
        _seal=_ADMITTED_VIDEO_SNAPSHOT_SEAL,
    )
    capability = ordinary_v2_admission.VerifiedOrdinaryV2AdmissionCapability(
        snapshot_sha256="4" * 64, admission_commitment_sha256="5" * 64,
        generation_id="generation-1", revision_id="revision-1",
        _seal=ordinary_v2_admission._ADMISSION_SEAL,
    )

    def refuse(_snapshot, _capability):
        raise ordinary_v2_admission.OrdinaryV2AdmissionDenied("capability identity mismatch")

    monkeypatch.setattr(ordinary_v2_admission, "require_ordinary_v2_admission_capability", refuse)
    with pytest.raises(ordinary_v2_admission.OrdinaryV2AdmissionDenied, match="capability identity"):
        video_retrieval.search_admitted_ordinary_v2_video_snapshot(
            snapshot=snapshot, capability=capability, runtime=runtime, query="dance",
        )
    assert encoding_calls == []


def test_ordinary_v2_product_service_reads_authenticated_snapshot_and_uses_v2_scorer(monkeypatch):
    from pathlib import Path
    from persistent_local_index import video_persistence
    from persistent_local_index.video_persistence import (
        AdmittedVideoRevisionSnapshot, _ADMITTED_VIDEO_SNAPSHOT_SEAL,
    )
    from vip_fvs import ordinary_v2_admission, video_retrieval, video_serving
    from vip_fvs import local_semantic
    from vip_fvs.local_semantic import CheckedRealEG2Runtime, DirectModalityEG2Identity
    from vip_fvs.eg2_model_loader import _build_direct_modality_eg2_profiles

    digest = "a" * 64
    identity = DirectModalityEG2Identity(
        representation_id="vip07-real-eg2-point-direct-modality-v2", representation_version=2,
        model_revision="fixture-revision", model_inventory_sha256=digest, weights_sha256="b" * 64,
        processor_identity="EmbeddingGemma2Processor", processor_digest="c" * 64,
        tokenizer_inventory_sha256="d" * 64, effective_modality_config_sha256="e" * 64,
        runtime_lock_sha256="f" * 64, runtime_identity="fixture-runtime", package_set_sha256="1" * 64,
        lexical_interpreter_sha256="2" * 64, encoder_contract_id="fixture-contract",
        encoder_implementation_sha256="3" * 64, prompt_name="Retrieval-query", prompt_task="search result",
        prompt_text="task: search result | query: ", route_contract_id="fixture-route",
        preprocessing_policy_id="fixture-preprocessing", capability_kind="POINT",
    )
    profile = _build_direct_modality_eg2_profiles(identity)[1]
    runtime = CheckedRealEG2Runtime(
        profile=profile, text_encoder=lambda _queries: None, video_encoder=lambda _windows: None,
        is_test_double=True,
    )
    snapshot = AdmittedVideoRevisionSnapshot(
        generation_id="generation-1", revision_id="revision-1", video_space_id="space-1",
        runtime_identity=profile.profile_fingerprint, space={}, policy={}, records=(), vectors=(),
        _seal=_ADMITTED_VIDEO_SNAPSHOT_SEAL,
    )
    capability = ordinary_v2_admission.VerifiedOrdinaryV2AdmissionCapability(
        snapshot_sha256="4" * 64, admission_commitment_sha256="5" * 64,
        generation_id="generation-1", revision_id="revision-1",
        _seal=ordinary_v2_admission._ADMISSION_SEAL,
    )
    read_calls = []
    score_calls = []
    monkeypatch.setattr(local_semantic, "is_controlled_real_runtime", lambda _runtime: True)
    monkeypatch.setattr(
        video_persistence, "read_admitted_ordinary_v2_video_revision",
        lambda paths, **kwargs: (read_calls.append((paths, kwargs)) or (snapshot, capability)),
    )
    monkeypatch.setattr(
        video_retrieval, "search_admitted_ordinary_v2_video_snapshot",
        lambda **kwargs: (
            score_calls.append(kwargs) or video_retrieval.VideoWindowSearchResult(
                query=kwargs["query"], generation_id=snapshot.generation_id,
                revision_id=snapshot.revision_id, video_space_id=snapshot.video_space_id,
                profile_fingerprint=profile.profile_fingerprint, hits=(),
            )
        ),
    )

    paths = video_persistence.video_revision_paths(
        Path("/tmp/vip-local-v2-index"), "a" * 64, "123e4567-e89b-42d3-a456-426614174000",
    )
    result = video_serving.search_admitted_ordinary_v2_video(
        paths=paths, commitment=object(), source_rights=object(), output_evidence=object(),
        source_rights_trust=object(), output_trust=object(), source_rights_expected_scope=object(),
        output_expected_scope=object(), runtime=runtime, query="bale barında egzersiz yapan dansçı",
        top_k=7, now_utc=object(),
    )

    assert result["status"] == "NO_MATCH"
    assert result == {
        "operation": "query-video", "status": "NO_MATCH", "query": "bale barında egzersiz yapan dansçı",
        "generation_id": "generation-1", "revision_id": "revision-1",
        "representation_kind": "VIDEO_WINDOW", "video_space_id": "space-1",
        "profile_fingerprint": profile.profile_fingerprint, "hits": [],
    }
    assert set(result) == {
        "operation", "status", "query", "generation_id", "revision_id", "representation_kind",
        "video_space_id", "profile_fingerprint", "hits",
    }
    assert len(read_calls) == 1 and read_calls[0][0] is paths
    assert score_calls[0]["snapshot"] is snapshot
    assert score_calls[0]["capability"] is capability
    assert score_calls[0]["runtime"] is runtime
    assert score_calls[0]["top_k"] == 7


def test_shared_cli_mcp_and_bridge_transport_contract_and_session_isolation(monkeypatch, tmp_path):
    import argparse
    import hashlib
    import json
    from types import SimpleNamespace

    from vip_fvs import cli, local_v2_authority, local_v2_session, mcp_tools
    from vip_fvs.bridge import BridgeServer

    calls = []

    supervisors = []

    class Supervisor:
        def __init__(self):
            self.closed = False
            supervisors.append(self)

        def search(self, query, *, top_k=10):
            calls.append((query, top_k))
            return {"status": "NO_MATCH", "query": query, "top_k": top_k, "hits": []}

        def close(self):
            self.closed = True

    def new_session():
        return local_v2_session.LocalV2ServingSession(Supervisor())

    resolved_session = object()

    # All argparse entrypoints share the same closed three-flag definition.
    cli_args = cli._parser().parse_args([
        "query-video-v2", "--query", "fixture-query", "--top-k", "3",
        "--local-v2-selected", "--local-v2-config", str(tmp_path / "startup.json"),
        "--expected-local-v2-config-sha256", "a" * 64,
    ])
    mcp_parser = argparse.ArgumentParser()
    local_v2_session.add_local_v2_startup_arguments(mcp_parser)
    mcp_args = mcp_parser.parse_args([
        "--local-v2-selected", "--local-v2-config", str(tmp_path / "startup.json"),
        "--expected-local-v2-config-sha256", "a" * 64,
    ])
    assert (cli_args.local_v2_selected, cli_args.local_v2_config,
            cli_args.expected_local_v2_config_sha256) == (
        mcp_args.local_v2_selected, mcp_args.local_v2_config,
        mcp_args.expected_local_v2_config_sha256,
    )

    # The common resolver validates file digest and forwards only a verifier-issued config.
    raw = b"closed startup fixture"
    path = tmp_path / "startup.json"
    path.write_bytes(raw)
    digest = hashlib.sha256(raw).hexdigest()
    startup = object()
    monkeypatch.setattr(local_v2_authority, "load_local_v2_startup_config",
                        lambda value, *, expected_config_sha256: (value, expected_config_sha256, startup))
    opened = []
    monkeypatch.setattr(local_v2_session, "open_local_v2_serving_session",
                        lambda *, selection, startup_config: opened.append((selection, startup_config)) or resolved_session)
    resolved = local_v2_session.open_local_v2_from_transport_args(SimpleNamespace(
        local_v2_selected=True, local_v2_config=str(path), expected_local_v2_config_sha256=digest,
    ))
    assert resolved is resolved_session and opened == [(True, (raw, digest, startup))]
    with pytest.raises(local_v2_session.LocalV2SessionError, match="STARTUP_FLAGS_INCOMPLETE"):
        local_v2_session.open_local_v2_from_transport_args(SimpleNamespace(
            local_v2_selected=True, local_v2_config=None, expected_local_v2_config_sha256=digest,
        ))

    # CLI, MCP tool, and bridge route all share one session handle; request payloads
    # cannot add authority fields, and shutdown remains deterministic and idempotent.
    cli_session = new_session()
    monkeypatch.setattr(local_v2_session, "open_local_v2_from_transport_args", lambda _args: cli_session)
    assert cli.main([
        "query-video-v2", "--query", "cli-query", "--top-k", "2",
        "--local-v2-selected", "--local-v2-config", str(path),
        "--expected-local-v2-config-sha256", digest,
    ]) == 0
    mcp_session = new_session()
    mcp_result = mcp_tools.build_local_v2_video_search_tool(mcp_session)("mcp-query", top_k=4)
    assert mcp_result["query"] == "mcp-query"
    bridge_session = new_session()
    bridge = BridgeServer(object(), local_v2_session=bridge_session)
    bridge_reply = json.loads(bridge.handle_line(json.dumps({
        "protocol_version": 1, "request_id": "v2-query", "operation": "search_video_v2",
        "arguments": {"query": "bridge-query", "top_k": 5},
    }).encode()))
    assert bridge_reply["result"]["query"] == "bridge-query", bridge_reply
    refused = json.loads(bridge.handle_line(json.dumps({
        "protocol_version": 1, "request_id": "v2-authority", "operation": "search_video_v2",
        "arguments": {"query": "must-refuse", "grant": "caller-authority"},
    }).encode()))
    assert refused["status"] == "ERROR"
    assert calls == [("cli-query", 2), ("mcp-query", 4), ("bridge-query", 5)]
    bridge.close()
    cli_session.close()
    cli_session.close()
    mcp_session.close()
    assert all(item.closed for item in supervisors)

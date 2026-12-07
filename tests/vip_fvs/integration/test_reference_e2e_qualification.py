"""Model-free persisted POINT E2E qualification (Architect Ruling 098.1)."""
from __future__ import annotations

import json
import hashlib
from dataclasses import replace
from types import SimpleNamespace

import pytest

from tests.vip_fvs.integration.test_reference_interfaces import _serving_context
from tests.vip_fvs.integration.test_reference_interfaces_supplementary import (
    _write_image_config,
)
from tests.vip_fvs.unit.test_image_reference_retrieval import _persisted_fixture


def _handler(fx, *, context=None):
    from vip_fvs.mcp_tools import build_search_by_image_tool

    return build_search_by_image_tool(context or _serving_context(fx))


def test_ac98_01_persisted_attested_point_retrieval_invokes_encoder_once(tmp_path):
    fx = _persisted_fixture(tmp_path)
    result = _handler(fx)(reference_id="reference-image-1", top_k=3)
    assert result["status"] == "OK"
    assert result["target"]["representation"] == "POINT"
    assert [hit["row_id"] for hit in result["hits"]] == [0, 1, 2]
    assert len(fx["encoder_calls"]) == 1


def test_ac98_02_ranking_and_commitments_are_stable(tmp_path):
    fx = _persisted_fixture(tmp_path)
    handler = _handler(fx)
    first = handler(reference_id="reference-image-1", top_k=3)
    second = handler(reference_id="reference-image-1", top_k=3)
    assert [(x["row_id"], x["rank"], x["dense_score"]) for x in first["hits"]] == [
        (x["row_id"], x["rank"], x["dense_score"]) for x in second["hits"]
    ]
    assert first["target"]["generation_attestation_sha256"] == fx["attestation_sha"]
    assert first["target"]["metadata_snapshot_sha256"] == fx["snapshot_sha"]


def test_ac98_03_cli_mcp_bridge_results_have_exact_parity(tmp_path, capsys):
    from vip_fvs import bridge, cli, mcp_server

    fx = _persisted_fixture(tmp_path)
    handler = _handler(fx)
    arguments = {"reference_id": "reference-image-1", "top_k": 3}
    expected = handler(**arguments)
    content, is_error = mcp_server._invoke_handler(handler, arguments)
    assert not is_error
    mcp_result = json.loads(content[0].text)
    bridge_server = bridge.BridgeServer.__new__(bridge.BridgeServer)
    bridge_server._search_by_image = handler
    bridge_result = bridge_server._dispatch("search_by_image", arguments)
    assert cli._emit_product_result(expected, fx["runtime"], is_index=False) == 0
    cli_result = json.loads(capsys.readouterr().out)
    cli_result.pop("runtime_mode")
    assert cli_result == mcp_result == bridge_result == expected


def test_ac98_03_reference_provenance_reconciles_to_registered_media(tmp_path):
    fx = _persisted_fixture(tmp_path)
    result = _handler(fx)(reference_id="reference-image-1", top_k=1)
    entry = fx["registry"].entries["reference-image-1"]
    assert result["reference"] == {
        "reference_id": entry.reference_id,
        "media_sha256": entry.expected_sha256,
        "source_revision_id": entry.source_revision_id,
        "provenance_ref": entry.provenance_ref,
    }


def test_ac98_04_candidate_provenance_reconciles_to_persisted_snapshot(tmp_path):
    fx = _persisted_fixture(tmp_path)
    result = _handler(fx)(reference_id="reference-image-1", top_k=3)
    hits = result["hits"]
    assert [hit["candidate_source_sha256"] for hit in hits] == [fx["candidate_sha"]] * 3
    assert [hit["source_sample_pts"] for hit in hits] == [0, 30, 60]
    assert all(hit["stream_index"] == 2 for hit in hits)
    assert all(hit["source_revision_id"] == "candidate-revision-1" for hit in hits)
    assert all(hit["occurrence_id"] == "candidate-occurrence-1" for hit in hits)
    assert all(hit["source_timebase"] == {"num": 1, "den": 30} for hit in hits)
    assert all(hit["stream_attribution_state"] == "VERIFIED" for hit in hits)


def test_ac98_04_candidate_bound_visual_inspection_matches_reference_provenance(
    tmp_path, monkeypatch,
):
    from vip_fvs import visual_rag_evidence
    from vip_fvs.mcp_tools import build_search_by_image_tool, build_visual_evidence_tool
    from vip_fvs.visual_rag_contracts import LoadedServerVisualRagContext, ResolvedCandidate

    fx = _persisted_fixture(tmp_path)
    context = _serving_context(fx)
    context.session_history = {}
    result = build_search_by_image_tool(context)(reference_id="reference-image-1", top_k=1)
    identity_json = result["hits"][0]["candidate_identity"]
    history = context.session_history[identity_json["point_key"]]
    observed = {}

    def inspect(request, **kwargs):
        observed["candidate"] = request.candidates[0]
        observed["history"] = kwargs["session_retrieval_history"]
        return ({"status": "OK", "items": [], "budget": {"max_serialized_response_bytes": 10000}}, [])

    monkeypatch.setattr(visual_rag_evidence, "inspect_visual_evidence", inspect)
    tool = build_visual_evidence_tool(
        LoadedServerVisualRagContext(None, None, None, ()),
        session_history=context.session_history,
    )
    visual_result = tool(candidates=[identity_json])
    assert visual_result["status"] == "OK"
    candidate = observed["candidate"]
    assert candidate.point_key == identity_json["point_key"]
    assert observed["history"][candidate.point_key] == history
    resolved = ResolvedCandidate(
        identity=candidate,
        authoritative_source_revision_id=candidate.source_revision_id,
        authoritative_occurrence_id=candidate.occurrence_id,
        trusted_coordinate_domain=candidate.coordinate_domain,
    )
    evidence, matched = visual_rag_evidence._retrieval_evidence_block(
        resolved, context.session_history,
    )
    assert matched is True
    assert evidence["evidence_class"] == "MATCHED"
    assert evidence["query_modality"] == "IMAGE_REFERENCE"
    assert evidence["reference_id"] == "reference-image-1"
    assert evidence["query_media_sha256"] == fx["image_sha"]
    assert evidence["rrf_score"] is None
    assert evidence["original_query"] is None


def test_ac98_05_retained_history_has_no_fabricated_query_or_fusion(tmp_path):
    fx = _persisted_fixture(tmp_path)
    context = _serving_context(fx)
    context.session_history = {}
    result = _handler(fx, context=context)(reference_id="reference-image-1", top_k=1)
    history = next(iter(context.session_history.values()))
    assert history["query_modality"] == "IMAGE_REFERENCE"
    assert history["reference_id"] == result["reference"]["reference_id"]
    assert history["query_media_sha256"] == result["reference"]["media_sha256"]
    assert history["candidate_source_sha256"] == result["hits"][0]["candidate_source_sha256"]
    assert history["source_sample_pts"] == result["hits"][0]["source_sample_pts"]
    assert history["original_query"] is None
    assert history["rrf_score"] is None


def test_ac98_06_non_synthetic_disclosure_is_refused_before_encoding(tmp_path):
    fx = _persisted_fixture(tmp_path)
    from vip_fvs.reference_admission import (
        ServerReferenceRegistry, compute_registry_snapshot_sha256,
    )
    entry = fx["registry"].entries["reference-image-1"]
    changed = replace(
        entry, authorization_scope="UNAUTHORIZED_REAL_MEDIA", synthetic_only=False,
    )
    context = _serving_context(fx)
    context.registry = ServerReferenceRegistry(
        allowed_roots=fx["registry"].allowed_roots,
        entries={entry.reference_id: changed},
    )
    context.startup_context = replace(
        context.startup_context,
        expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(context.registry),
    )
    with pytest.raises((ValueError, PermissionError)):
        _handler(fx, context=context)(reference_id=entry.reference_id, top_k=1)
    assert fx["encoder_calls"] == []


def test_ac98_06_metadata_only_scope_is_denied_before_media_read(tmp_path, monkeypatch):
    fx = _persisted_fixture(tmp_path)
    from vip_fvs.reference_admission import (
        ServerReferenceRegistry, compute_registry_snapshot_sha256,
    )
    from vip_fvs import reference_admission

    entry = fx["registry"].entries["reference-image-1"]
    metadata_only = replace(entry, authorization_scope="METADATA_ONLY")
    registry = ServerReferenceRegistry(
        allowed_roots=fx["registry"].allowed_roots,
        entries={entry.reference_id: metadata_only},
    )
    context = _serving_context(fx)
    context.registry = registry
    context.startup_context = replace(
        context.startup_context,
        expected_registry_snapshot_sha256=compute_registry_snapshot_sha256(registry),
    )
    reads = []
    monkeypatch.setattr(reference_admission, "_read_from_bound_root", lambda *a, **kw: reads.append(a))
    with pytest.raises(ValueError, match="REFERENCE_SCOPE_NOT_AUTHORIZED"):
        _handler(fx, context=context)(reference_id=entry.reference_id, top_k=1)
    assert reads == []
    assert fx["encoder_calls"] == []


def test_ac98_07_symlinked_reference_is_refused_before_encoding(tmp_path):
    fx = _persisted_fixture(tmp_path)
    root = fx["registry"].allowed_roots["root_0"]
    (root / "ref.png").unlink()
    (root / "ref.png").symlink_to(tmp_path / "index" / "generations" / "current" / "vectors.f32")
    with pytest.raises((ValueError, PermissionError, OSError)):
        _handler(fx)(reference_id="reference-image-1", top_k=1)
    assert fx["encoder_calls"] == []


def test_ac98_07_unregistered_reference_is_refused_before_encoding(tmp_path):
    fx = _persisted_fixture(tmp_path)
    with pytest.raises(PermissionError, match="REFERENCE_UNKNOWN_OR_EXPIRED"):
        _handler(fx)(reference_id="not-registered", top_k=1)
    assert fx["encoder_calls"] == []


def test_ac98_08_invalid_persisted_attestation_fails_closed(tmp_path):
    fx = _persisted_fixture(tmp_path)
    context = _serving_context(fx)
    context.expected_attestation_sha256 = "0" * 64
    with pytest.raises((ValueError, PermissionError)):
        _handler(fx, context=context)(reference_id="reference-image-1", top_k=1)
    assert fx["encoder_calls"] == []


def test_ac98_08_valid_empty_index_is_no_match_not_integrity_failure(tmp_path):
    fx = _persisted_fixture(tmp_path, empty=True)
    result = _handler(fx)(reference_id="reference-image-1", top_k=3)
    assert result["status"] == "NO_MATCH"
    assert result["hits"] == []
    assert len(fx["encoder_calls"]) == 1


def test_ac98_09_cli_and_mcp_startup_paths_register_closed_tool(tmp_path, monkeypatch, capsys):
    from vip_fvs import cli, mcp_server, source_adapter, trusted_discovery_context

    fx = _persisted_fixture(tmp_path)
    context = _serving_context(fx)
    context.point_metadata_snapshot = fx["snapshot"]
    context.expected_point_snapshot_sha256 = fx["snapshot_sha"]
    context.active_generation_spec = fx["spec"]
    from vip_fvs.local_semantic import semantic_space_for_real_eg2_profile
    context.semantic_space = semantic_space_for_real_eg2_profile(fx["runtime"].profile)
    context.expected_metadata_scope = fx["scope"]
    context.manifest = SimpleNamespace(
        manifest_digest=fx["manifest_sha"],
        entries=(SimpleNamespace(revision_id="candidate-revision-1"),),
    )
    context.point_metadata_snapshot = fx["snapshot"]
    context.expected_point_snapshot_sha256 = fx["snapshot_sha"]
    context.expected_point_revision_id = "candidate-revision-1"
    context.derived_storage_root = None
    context.point_sidecar_path = None
    image_config = _write_image_config(fx, tmp_path / "image-config.json")
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", encoding="utf-8")
    hybrid = tmp_path / "hybrid.json"
    hybrid.write_text("{}", encoding="utf-8")
    startup = tmp_path / "cli-startup.json"
    startup.write_text(json.dumps({
        "schema_id": "vip07.image-reference-cli-startup.v1", "enabled": True,
        "operational_domain": "SYNTHETIC_ONLY", "manifest_path": str(manifest),
        "index_root": str(fx["index_root"]), "expected_attestation_sha256": fx["attestation_sha"],
        "hybrid_config_path": str(hybrid), "image_reference_config_path": str(image_config),
        "model_profile_path": None,
    }), encoding="utf-8")
    monkeypatch.setenv("VIP_FVS_IMAGE_REFERENCE_STARTUP_JSON", str(startup))
    monkeypatch.setattr(trusted_discovery_context, "build_trusted_discovery_context", lambda **kw: context)
    monkeypatch.setattr(cli, "_product_runtime", lambda *a, **kw: (fx["runtime"], None))
    monkeypatch.setattr(source_adapter, "load_multi_source_manifest", lambda _path: context.manifest)
    monkeypatch.setattr(
        trusted_discovery_context, "load_image_reference_serving_context",
        lambda _path, _ctx: _serving_context(fx),
    )
    assert cli.main(["search-by-image", "--reference-id", "reference-image-1", "--top-k", "1"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "OK"
    assert payload["hits"][0]["row_id"] == 0
    from vip_fvs.visual_rag_contracts import (
        PointCandidateIdentity, RationalTimebase, ResolvedCandidate,
    )
    from vip_fvs.visual_rag_evidence import _retrieval_evidence_block
    identity = payload["hits"][0]["candidate_identity"]
    point = PointCandidateIdentity(
        generation_id=identity["generation_id"],
        semantic_space_id=identity["semantic_space_id"],
        point_key=identity["point_key"],
        source_revision_id=identity["source_revision_id"],
        source_sha256=identity["source_sha256"],
        occurrence_id=identity["occurrence_id"],
        selected_stream_index=identity["selected_stream_index"],
        source_sample_pts=identity["source_sample_pts"],
        timebase=RationalTimebase(identity["timebase_num"], identity["timebase_den"]),
        coordinate_domain=identity["coordinate_domain"],
    )
    resolved = ResolvedCandidate(point, point.source_revision_id, point.occurrence_id,
                                 point.coordinate_domain)
    stateless, matched = _retrieval_evidence_block(resolved, {})
    assert matched is False and stateless["retrieval_history_status"] == "NOT_OBSERVED"
    from vip_fvs.mcp_tools import _store_session_retrieval_history
    ambiguous_history = {}
    _store_session_retrieval_history(ambiguous_history, point.point_key, {"original_query": None})
    _store_session_retrieval_history(ambiguous_history, point.point_key, {"original_query": "conflict"})
    ambiguous, matched = _retrieval_evidence_block(resolved, ambiguous_history)
    assert matched is False and ambiguous["retrieval_history_status"] == "AMBIGUOUS"
    assert ambiguous["original_query"] is None

    # Build the actual MCP server through its normal startup wiring. Runtime and
    # manifest are local synthetic inputs; no model or provider is consulted.
    from mcp import types
    monkeypatch.setattr(cli, "_product_runtime", lambda *a, **kw: (
        SimpleNamespace(profile=fx["runtime"].profile, semantic_space=context.semantic_space), None,
    ))
    server = mcp_server._build_server(SimpleNamespace(
        manifest=str(manifest), index_root=str(fx["index_root"]), model_profile_json=None,
        source_manifest_json=(), fake_embedder=True, real_eg2_model_root=None,
        real_eg2_receipt_json=None, expected_real_eg2_receipt_sha256=None,
        video_config_json=None, expected_attestation_sha256=fx["attestation_sha"],
        attribute_verified_occurrences=False, hybrid_config_json=None,
        visual_rag_config_json=None, image_reference_config_json=str(image_config),
    ))
    assert hasattr(server, "_request_handlers")
    assert server.name == "vip-fvs"
    async def invoke_mcp():
        listing = await server._request_handlers["tools/list"].handler(
            None, types.PaginatedRequestParams(),
        )
        assert "search_by_image" in {tool.name for tool in listing.tools}
        return await server._request_handlers["tools/call"].handler(
            None, types.CallToolRequestParams(
                name="search_by_image", arguments={"reference_id": "reference-image-1", "top_k": 1},
            ),
        )
    import asyncio
    mcp_result = asyncio.run(invoke_mcp())
    assert not mcp_result.is_error
    mcp_payload = json.loads(mcp_result.content[0].text)
    assert mcp_payload["status"] == "OK"
    assert mcp_payload["hits"][0]["row_id"] == 0


def test_ac98_10_bridge_startup_and_result_retain_reconcilable_trace(tmp_path, monkeypatch):
    from vip_fvs import bridge, cli, source_adapter, trusted_discovery_context
    from vip_fvs.local_semantic import semantic_space_for_real_eg2_profile

    fx = _persisted_fixture(tmp_path)
    context = _serving_context(fx)
    context.point_metadata_snapshot = fx["snapshot"]
    context.expected_point_snapshot_sha256 = fx["snapshot_sha"]
    context.expected_point_revision_id = "candidate-revision-1"
    context.derived_storage_root = None
    context.point_sidecar_path = None
    context.manifest = SimpleNamespace(
        manifest_digest=fx["manifest_sha"],
        entries=(SimpleNamespace(revision_id="candidate-revision-1"),),
    )
    image_config = _write_image_config(fx, tmp_path / "image-config.json")
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", encoding="utf-8")
    collections = tmp_path / "index" / "collections.sqlite3"
    collections.touch()
    semantic_space = semantic_space_for_real_eg2_profile(fx["runtime"].profile)
    startup_runtime = SimpleNamespace(profile=fx["runtime"].profile, semantic_space=semantic_space)
    monkeypatch.setattr(cli, "_product_runtime", lambda *a, **kw: (startup_runtime, None))
    monkeypatch.setattr(source_adapter, "load_multi_source_manifest", lambda _path: context.manifest)
    monkeypatch.setattr(trusted_discovery_context, "build_trusted_discovery_context", lambda **kw: context)
    monkeypatch.setattr(
        trusted_discovery_context, "load_image_reference_serving_context",
        lambda _path, _ctx: _serving_context(fx),
    )
    server = bridge._build_server(SimpleNamespace(
        manifest=str(manifest), index_root=str(fx["index_root"]), fake_embedder=True,
        real_eg2_model_root=None, real_eg2_receipt_json=None,
        expected_real_eg2_receipt_sha256=None, source_manifest_json=[],
        source_playback_policy=None, preview_cache_root=None, allowed_inventory_root=None,
        expected_attestation_sha256=fx["attestation_sha"], attribute_verified_occurrences=False,
        collections_db=str(collections), synthetic_recovery_config=None, model_profile_json=None,
        hybrid_config_json=None, video_config_json=None, visual_rag_config_json=None,
        image_reference_config_json=str(image_config),
    ))
    candidate_source = tmp_path / "candidate.mp4"
    source_sha_before = hashlib.sha256(candidate_source.read_bytes()).hexdigest()
    try:
        response = json.loads(server.handle_line(json.dumps({
            "protocol_version": 1, "request_id": "ac98-10", "operation": "search_by_image",
            "arguments": {"reference_id": "reference-image-1", "top_k": 1},
        }).encode()))
        result = response["result"]
        assert response["status"] == "OK"
        assert result["reference"]["media_sha256"] == fx["image_sha"]
        hit = result["hits"][0]
        history = server._session_history[hit["candidate_identity"]["point_key"]]
        assert history["candidate_source_sha256"] == hit["candidate_source_sha256"]
        assert history["query_media_sha256"] == result["reference"]["media_sha256"]
        assert history["source_sample_pts"] == hit["source_sample_pts"]
        assert hashlib.sha256(candidate_source.read_bytes()).hexdigest() == source_sha_before
    finally:
        server.close()
        monkeypatch.undo()

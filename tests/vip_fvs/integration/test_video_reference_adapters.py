"""MCP adapter contracts for the P4 VIDEO_REFERENCE route."""
from __future__ import annotations

import runpy
from pathlib import Path

import pytest

pytest.importorskip("mcp")


def _video_result():
    return {
        "status": "OK",
        "generation_id": "1" * 64,
        "revision_id": "12345678-1234-4234-8234-123456789012",
        "video_space_id": "2" * 64,
        "profile_fingerprint": "3" * 64,
        "query_provenance": {
            "query_modality": "VIDEO_REFERENCE",
            "reference_id": "registered-ref",
            "query_media_sha256": "a" * 64,
            "processor_receipt": {"evidence_scope": "preflight"},
        },
        "hits": [{
            "generation_id": "1" * 64,
            "revision_id": "12345678-1234-4234-8234-123456789012",
            "index_revision_id": "12345678-1234-4234-8234-123456789012",
            "video_space_id": "2" * 64,
            "profile_fingerprint": "3" * 64,
            "window_fingerprint": "4" * 64,
            "source_revision_id": "source-revision-1",
            "occurrence_id": "occurrence-1",
            "rank": 1,
            "score": 0.9,
            "start_pts": 10,
            "end_pts_exclusive": 20,
            "timebase_num": 1,
            "timebase_den": 30,
            "processor_receipt": {"evidence_scope": "forward_bound"},
        }],
    }


def _context_fixture_helpers():
    fixture_path = Path(__file__).parents[1] / "unit" / "test_video_reference_context.py"
    helpers = runpy.run_path(str(fixture_path))
    return helpers["_fixture_config"], helpers["_write"]


def _bridge_line(operation, arguments, request_id):
    import json
    return json.dumps({
        "protocol_version": 1, "request_id": request_id,
        "operation": operation, "arguments": arguments,
    }).encode()


def _video_reference_fixture(tmp_path):
    fixture_path = Path(__file__).parents[1] / "integration" / "test_video_reference_retrieval.py"
    helpers = runpy.run_path(str(fixture_path))
    fixture = helpers["_make_reference_fixture"](tmp_path)
    return fixture, helpers["_make_service_context"](fixture)


def _product_discovery_options(tmp_path):
    """Build a real synthetic product DiscoveryExecutionContext from local inputs."""
    import hashlib
    from vip_fvs.cli import _fake_runtime
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
    from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry

    index_root = tmp_path / "product-index"
    index_root.mkdir(parents=True)
    source_path = tmp_path / "synthetic-source.bin"
    source_path.write_bytes(b"synthetic discovery fixture")
    source_sha256 = hashlib.sha256(source_path.read_bytes()).hexdigest()
    runtime = _fake_runtime()
    manifest = MultiSourceManifest(
        entries=(SourceManifestEntry(
            revision_id="synthetic-product-revision",
            content_id="synthetic-product-content",
            source_path=source_path,
            source_sha256=source_sha256,
            selected_stream_index=0,
            selection_source="synthetic_fixture",
            inventory_digest="a" * 64,
            policy_decision_ref="synthetic-product-policy",
            custody_state="PRESERVED",
            occurrence_id="synthetic-product-occurrence",
        ),),
        manifest_digest=hashlib.sha256(b"synthetic product manifest").hexdigest(),
    )
    return {
        "index_root": index_root,
        "manifest": manifest,
        "runtime": runtime,
        "semantic_space": runtime.semantic_space,
        "engine": PersistentLocalSemanticIndexEngine(),
    }


def _write_video_only_visual_config(tmp_path, serving_context, expected_window):
    """Create a metadata-only visual config bound to an actual synthetic P3 window."""
    import json
    from vip_fvs.visual_rag_contracts import build_signed_binding_manifest_payload

    timebase = {
        "num": expected_window["timebase_num"],
        "den": expected_window["timebase_den"],
    }
    source_revision_id = expected_window["occurrence_bindings"][0]["source_revision_id"]
    binding_body = {
        "schema_id": "vip07.native-pts-frame-binding-manifest.v1",
        "generation_id": serving_context.startup_context.expected_generation_id,
        "source_revision_id": source_revision_id,
        "source_sha256": expected_window["source_sha256"],
        "coordinate_domain": "SYNTHETIC_PTS",
        "bindings": [{
            "binding_id": "synthetic-window-frame-0",
            "source_revision_id": source_revision_id,
            "source_sha256": expected_window["source_sha256"],
            "stream_index": expected_window["stream_index"],
            "sample_pts": expected_window["start_pts"],
            "timebase_num": timebase["num"],
            "timebase_den": timebase["den"],
            "coordinate_domain": "SYNTHETIC_PTS",
            "artifact_sha256": "f" * 64,
            "relative_path": "withheld.png",
            "mime_type": "image/png",
            "width": 8,
            "height": 8,
            "configuration_digest": "e" * 64,
        }],
    }
    manifest_payload, manifest_sha256 = build_signed_binding_manifest_payload(binding_body)
    manifest_path = tmp_path / "native-pts-bindings.json"
    manifest_path.write_text(json.dumps(manifest_payload), encoding="utf-8")
    config = {
        "disclosure": {"scope": "METADATA_ONLY", "authorized_synthetic_only": False},
        "artifact_root": None,
        "binding_manifests": [{
            "path": str(manifest_path),
            "expected_sha256": manifest_sha256,
            "allowed_root": str(tmp_path),
        }],
        "video_index": {
            "index_root": str(serving_context.index_root),
            "generation_id": serving_context.startup_context.expected_generation_id,
            "revision_id": serving_context.startup_context.expected_video_revision_id,
            "admission_receipt_sha256": serving_context.expected_admission_receipt_sha256,
            "expected_mode": "SYNTHETIC",
        },
        "trusted_coordinate_domain": "SYNTHETIC_PTS",
    }
    config_path = tmp_path / "visual-rag-video-config.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    return config_path


def _inspection_candidate_from_hit(hit):
    return {
        "candidate_type": "VIDEO_WINDOW",
        "generation_id": hit["generation_id"],
        "revision_id": hit["revision_id"],
        "video_space_id": hit["video_space_id"],
        "profile_fingerprint": hit["profile_fingerprint"],
        "window_fingerprint": hit["window_fingerprint"],
        "source_sha256": hit["source_sha256"],
        "occurrence_id": hit["occurrence_bindings"][0]["occurrence_id"],
        "selected_stream_index": hit["stream_index"],
        "coordinate_domain": "SYNTHETIC_PTS",
        "start_pts": hit["start_pts"],
        "end_pts_exclusive": hit["end_pts_exclusive"],
        "timebase_num": hit["timebase_num"],
        "timebase_den": hit["timebase_den"],
    }


def test_mcp_video_tool_has_exact_public_arguments_and_delegates(monkeypatch):
    from vip_fvs import video_serving
    from vip_fvs.mcp_tools import build_search_by_video_reference_tool
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory

    calls = []
    expected = _video_result()
    monkeypatch.setattr(video_serving, "search_by_video_reference", lambda *args: calls.append(args) or expected)
    context = object()
    history = VideoReferenceSessionHistory()
    projection = {}
    handler = build_search_by_video_reference_tool(
        context, session_history=history, session_key=history.session_key,
        resolver_history=projection,
    )

    assert handler(reference_id="registered-ref", top_k=7) == expected
    handler.commit_session_history()
    assert calls == [(context, "registered-ref", 7)]
    assert projection["4" * 64]["retrieval_history_status"] == "MATCHED"
    assert projection["4" * 64]["query_modality"] == "VIDEO_REFERENCE"


def test_mcp_video_route_is_hidden_without_context_and_rejects_direct_call():
    import asyncio
    import json
    import mcp.types as types
    from vip_fvs.mcp_server import _TOOLS, _make_server, _enabled_tool_specs, _valid_arguments

    tool = next((tool for tool in _TOOLS if tool.name == "search_by_video"), None)
    assert tool is not None
    assert set(tool.inputSchema["properties"]) == {"reference_id", "top_k"}
    assert tool.inputSchema["additionalProperties"] is False
    assert tool.inputSchema["required"] == ["reference_id"]
    assert "search_by_video" not in {item.name for item in _enabled_tool_specs({"search_video": lambda: None})}
    assert "search_by_video" in {item.name for item in _enabled_tool_specs({"search_by_video": lambda: None})}
    server = _make_server({"search_video": lambda **_: {"status": "OK"}})
    listed = asyncio.run(server._request_handlers["tools/list"].handler(None, types.PaginatedRequestParams()))
    assert "search_by_video" not in {item.name for item in listed.tools}
    unknown = asyncio.run(server._request_handlers["tools/call"].handler(
        None, types.CallToolRequestParams(name="search_by_video", arguments={"reference_id": "r"})
    ))
    assert unknown.is_error is True
    assert json.loads(unknown.content[0].text)["error_code"] == "MCP_TOOL_UNKNOWN"
    enabled = _make_server(
        {"search_by_video": lambda **_: {"status": "OK"}},
        session_transport="single_peer_stdio",
    )
    enabled_list = asyncio.run(enabled._request_handlers["tools/list"].handler(None, types.PaginatedRequestParams()))
    assert "search_by_video" in {item.name for item in enabled_list.tools}
    for forged in (
        {"reference_id": "r", "session_key": "forged"},
        {"reference_id": "r", "candidate_ref": "forged"},
        {"reference_id": "r", "window_fingerprint": "forged"},
        {"reference_id": "r", "generation_id": "forged"},
        {"reference_id": "r", "index_root": "/tmp"},
        {"reference_id": "r", "vector": [1, 2]},
        {"reference_id": "r", "runtime": "fake"},
        {"reference_id": "r", "registry_commitment": "0" * 64},
        {"reference_id": "r", "provenance": {"window_fingerprint": "x"}},
    ):
        assert not _valid_arguments("search_by_video", forged)


def test_mcp_video_history_is_server_instance_local_and_wrong_key_abstains():
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory

    result = _video_result()
    one = VideoReferenceSessionHistory()
    two = VideoReferenceSessionHistory()
    identity = {key: value for key, value in result["hits"][0].items()
                if key in {"generation_id", "index_revision_id", "video_space_id",
                           "profile_fingerprint", "window_fingerprint", "source_revision_id"}}
    one.record_search(one.session_key, "VIDEO_REFERENCE", result)
    assert one.resolve(one.session_key, identity).status == "MATCHED"
    assert two.resolve(two.session_key, identity).status == "NOT_OBSERVED"
    reconnected = VideoReferenceSessionHistory()
    assert reconnected.resolve(reconnected.session_key, identity).status == "NOT_OBSERVED"
    assert one.resolve(None, identity).status == "NOT_OBSERVED"


def test_mcp_video_top_k_has_established_error_projection():
    import json
    from vip_fvs.mcp_server import _invoke_handler, _valid_arguments
    from vip_fvs.mcp_tools import build_search_by_video_reference_tool
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory

    assert _valid_arguments("search_by_video", {"reference_id": "r", "top_k": 1})
    assert not _valid_arguments("search_by_video", {"reference_id": "r", "top_k": 0})
    assert not _valid_arguments("search_by_video", {"reference_id": "r", "top_k": True})
    history = VideoReferenceSessionHistory()
    handler = build_search_by_video_reference_tool(
        object(), session_history=history,
        session_key=history.session_key, resolver_history={},
    )
    content, is_error = _invoke_handler(handler, {"reference_id": "r", "top_k": 0})
    assert is_error is True
    assert json.loads(content[0].text)["error_code"] == "INVALID_TOP_K"


def test_mcp_actual_video_reference_dispatch_resolves_session_provenance(tmp_path):
    import asyncio
    import json
    import mcp.types as types
    from vip_fvs.mcp_server import _make_server
    from vip_fvs.mcp_tools import build_product_handlers
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory

    fixture_root = tmp_path / "mcp"
    fixture_root.mkdir()
    p3_fixture, video_context = _video_reference_fixture(fixture_root / "p3")
    expected = p3_fixture["identity"].expected_coverage[0]
    visual_config = _write_video_only_visual_config(fixture_root, video_context, expected)
    history = VideoReferenceSessionHistory()
    projection = {}
    handlers = build_product_handlers(
        **_product_discovery_options(fixture_root),
        video_reference_context=video_context,
        video_reference_session_history=history,
        session_history=projection,
        visual_rag_config=visual_config,
    )
    server = _make_server(handlers, session_transport="single_peer_stdio")

    async def call(name, arguments):
        return await server._request_handlers["tools/call"].handler(
            None, types.CallToolRequestParams(name=name, arguments=arguments),
        )

    search_response = asyncio.run(call("search_by_video", {
        "reference_id": "p3-video-reference-9", "top_k": 1,
    }))
    assert search_response.is_error is False
    search_payload = json.loads(search_response.content[0].text)
    assert search_payload["status"] == "OK"
    hit = search_payload["hits"][0]
    assert (
        hit["start_pts"], hit["end_pts_exclusive"], hit["timebase_num"], hit["timebase_den"]
    ) == (expected["start_pts"], expected["end_pts_exclusive"], expected["timebase_num"], expected["timebase_den"])
    candidate = _inspection_candidate_from_hit(hit)
    # Lookup ignores caller-supplied provenance/rank/score and uses retained canonical history.
    candidate.update({
        "source_revision_id": "forged-source",
        "rank": 999,
        "score": 0.0,
        "original_query": "forged-query",
        "query_modality": "POINT",
        "reference_id": "forged-reference",
        "query_media_sha256": "0" * 64,
        "retrieval_history_status": "MATCHED",
    })
    inspect_response = asyncio.run(call("inspect_visual_evidence", {
        "candidates": [candidate], "include_images": True,
    }))
    assert inspect_response.is_error is False
    assert len(inspect_response.content) == 1
    bundle = json.loads(inspect_response.content[0].text)
    item = bundle["items"][0]
    evidence = item["retrieval_evidence"]
    assert evidence["evidence_class"] == "MATCHED"
    assert evidence["query_modality"] == "VIDEO_REFERENCE"
    assert evidence["reference_id"] == "p3-video-reference-9"
    assert evidence["query_media_sha256"] == search_payload["query_provenance"]["query_media_sha256"]
    assert evidence["rank"] == hit["rank"]
    assert evidence["dense_score"] == hit["score"]
    assert item["grounding_constraints"]["can_claim_retrieval_match"] is True
    assert item["visual_artifacts"][0]["availability"] == "REDACTED"
    assert not any(getattr(content, "type", None) == "image" for content in inspect_response.content)

    forged_identity = _inspection_candidate_from_hit(hit)
    forged_identity["generation_id"] = "f" * 64
    refused = asyncio.run(call("inspect_visual_evidence", {
        "candidates": [forged_identity],
    }))
    assert refused.is_error is True
    assert json.loads(refused.content[0].text)["error_code"] == "CANDIDATE_IDENTITY_UNVERIFIED"

    # A separate MCP server is a reconnect/new instance: its actual inspector abstains.
    sibling_handlers = build_product_handlers(
        **_product_discovery_options(fixture_root / "sibling"),
        video_reference_context=video_context,
        video_reference_session_history=VideoReferenceSessionHistory(),
        session_history={},
        visual_rag_config=visual_config,
    )
    sibling = _make_server(sibling_handlers, session_transport="single_peer_stdio")
    sibling_response = asyncio.run(sibling._request_handlers["tools/call"].handler(
        None, types.CallToolRequestParams(
            name="inspect_visual_evidence",
            arguments={"candidates": [_inspection_candidate_from_hit(hit)]},
        ),
    ))
    sibling_bundle = json.loads(sibling_response.content[0].text)
    assert sibling_bundle["items"][0]["retrieval_evidence"]["retrieval_history_status"] == "NOT_OBSERVED"

    # Real MCP dispatch commits twice; duplicate retained retrievals stay explicit as AMBIGUOUS.
    asyncio.run(call("search_by_video", {"reference_id": "p3-video-reference-9", "top_k": 1}))
    repeated = asyncio.run(call("inspect_visual_evidence", {
        "candidates": [_inspection_candidate_from_hit(hit)],
    }))
    repeated_bundle = json.loads(repeated.content[0].text)
    assert repeated_bundle["items"][0]["retrieval_evidence"]["retrieval_history_status"] == "AMBIGUOUS"


def test_mcp_actual_search_serialization_failure_does_not_commit_history(tmp_path, monkeypatch):
    import asyncio
    import json
    import mcp.types as types
    import vip_fvs.mcp_server as mcp_server
    from vip_fvs.mcp_server import _make_server
    from vip_fvs.mcp_tools import build_product_handlers
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory

    fixture_root = tmp_path / "mcp-serialization"
    fixture_root.mkdir()
    p3_fixture, video_context = _video_reference_fixture(fixture_root / "p3")
    expected = p3_fixture["identity"].expected_coverage[0]
    visual_config = _write_video_only_visual_config(fixture_root, video_context, expected)
    history = VideoReferenceSessionHistory()
    handlers = build_product_handlers(
        **_product_discovery_options(fixture_root),
        video_reference_context=video_context,
        video_reference_session_history=history,
        session_history={},
        visual_rag_config=visual_config,
    )
    server = _make_server(handlers, session_transport="single_peer_stdio")
    original_dumps = mcp_server.json.dumps

    def reject_search_payload(value, *args, **kwargs):
        if isinstance(value, dict) and "hits" in value:
            raise TypeError("synthetic transport serialization failure")
        return original_dumps(value, *args, **kwargs)

    with monkeypatch.context() as scoped:
        scoped.setattr(mcp_server.json, "dumps", reject_search_payload)
        failed = asyncio.run(server._request_handlers["tools/call"].handler(
            None, types.CallToolRequestParams(
                name="search_by_video",
                arguments={"reference_id": "p3-video-reference-9", "top_k": 1},
            ),
        ))
    assert failed.is_error is True
    assert json.loads(failed.content[0].text)["error_code"] == "DISCOVERY_FAILED"

    target = p3_fixture["identity"].expected_coverage[0]
    candidate = {
        "candidate_type": "VIDEO_WINDOW",
        "generation_id": video_context.startup_context.expected_generation_id,
        "revision_id": video_context.startup_context.expected_video_revision_id,
        "video_space_id": video_context.startup_context.expected_space_id,
        "profile_fingerprint": video_context.startup_context.expected_profile_fingerprint,
        "window_fingerprint": target["window_fingerprint"],
        "source_sha256": target["source_sha256"],
        "occurrence_id": target["occurrence_bindings"][0]["occurrence_id"],
        "selected_stream_index": target["stream_index"],
        "coordinate_domain": "SYNTHETIC_PTS",
        "start_pts": target["start_pts"],
        "end_pts_exclusive": target["end_pts_exclusive"],
        "timebase_num": target["timebase_num"],
        "timebase_den": target["timebase_den"],
    }
    inspection = asyncio.run(server._request_handlers["tools/call"].handler(
        None, types.CallToolRequestParams(
            name="inspect_visual_evidence", arguments={"candidates": [candidate]},
        ),
    ))
    bundle = json.loads(inspection.content[0].text)
    assert bundle["items"][0]["retrieval_evidence"]["retrieval_history_status"] == "NOT_OBSERVED"


def test_mcp_video_discovery_requires_complete_validated_enabled_context(tmp_path, monkeypatch):
    from vip_fvs.mcp_tools import is_video_reference_context_enabled
    from vip_fvs.video_reference_context import (
        SyntheticVideoReferenceBootstrapAuthority,
        load_synthetic_video_reference_context,
    )
    from vip_fvs.mcp_server import _make_server
    import asyncio
    import json
    import mcp.types as types
    _fixture_config, _write = _context_fixture_helpers()

    config, commitment = _fixture_config(tmp_path)
    (tmp_path / "index").mkdir()
    valid = load_synthetic_video_reference_context(
        _write(tmp_path, config),
        authority=SyntheticVideoReferenceBootstrapAuthority(commitment),
    )
    assert is_video_reference_context_enabled(valid) is True

    disabled_config = dict(config, enabled=False)
    disabled = load_synthetic_video_reference_context(
        _write(tmp_path, disabled_config, "disabled.json"),
        authority=SyntheticVideoReferenceBootstrapAuthority(commitment),
    )
    incompatible = __import__("dataclasses").replace(
        valid,
        startup_context=__import__("dataclasses").replace(valid.startup_context, allow_video_reference=False),
    )
    incompatible_binding = __import__("dataclasses").replace(
        valid,
        startup_context=__import__("dataclasses").replace(
            valid.startup_context, expected_profile_fingerprint="0" * 64,
        ),
    )
    incomplete = __import__("dataclasses").replace(valid, video_build_spec=None)
    calls = []
    monkeypatch.setattr(
        "vip_fvs.video_serving.search_by_video_reference",
        lambda *args: calls.append(args) or _video_result(),
    )

    for context in (None, disabled, incomplete, incompatible, incompatible_binding, object()):
        assert is_video_reference_context_enabled(context) is False
        handlers = {"search_video": lambda **_: {"status": "OK"}}
        if is_video_reference_context_enabled(context):
            handlers["search_by_video"] = lambda **_: {"status": "OK"}
        server = _make_server(handlers)
        listed = asyncio.run(server._request_handlers["tools/list"].handler(None, types.PaginatedRequestParams()))
        assert "search_by_video" not in {tool.name for tool in listed.tools}
        response = asyncio.run(server._request_handlers["tools/call"].handler(
            None, types.CallToolRequestParams(name="search_by_video", arguments={"reference_id": "fixture-video-1"})
        ))
        assert response.is_error is True
        assert json.loads(response.content[0].text)["error_code"] == "MCP_TOOL_UNKNOWN"
    assert calls == []

    from vip_fvs.mcp_tools import build_search_by_video_reference_tool
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory
    history = VideoReferenceSessionHistory()
    valid_search = build_search_by_video_reference_tool(
        valid, session_history=history, session_key=history.session_key, resolver_history={},
    )
    valid_server = _make_server(
        {"search_by_video": valid_search}, session_transport="single_peer_stdio",
    )
    enabled_result = asyncio.run(valid_server._request_handlers["tools/call"].handler(
        None, types.CallToolRequestParams(name="search_by_video", arguments={"reference_id": "fixture-video-1"})
    ))
    assert enabled_result.is_error is False
    assert calls == [(valid, "fixture-video-1", 10)]


def test_mcp_video_route_fails_closed_for_unsupported_transport_before_history_use():
    import asyncio
    import json
    import mcp.types as types
    from vip_fvs.mcp_server import _make_server

    calls = []
    history_refreshes = []
    def search(**_):
        calls.append("search")
        return {"status": "OK"}
    search.commit_session_history = lambda: calls.append("commit")
    search.discard_session_history = lambda: None
    def inspect(**_):
        return {"status": "OK"}
    inspect.set_video_history_refresh = lambda callback: history_refreshes.append(callback)
    server = _make_server(
        {"search_by_video": search, "inspect_visual_evidence": inspect},
        session_transport="unsupported-multiplexed",
    )
    assert history_refreshes == [None]
    listed = asyncio.run(server._request_handlers["tools/list"].handler(None, types.PaginatedRequestParams()))
    assert "search_by_video" not in {tool.name for tool in listed.tools}
    response = asyncio.run(server._request_handlers["tools/call"].handler(
        None, types.CallToolRequestParams(name="search_by_video", arguments={"reference_id": "r"})
    ))
    assert response.is_error is True
    assert json.loads(response.content[0].text)["error_code"] == "MCP_TOOL_UNKNOWN"
    assert calls == []


def test_mcp_video_serialization_failure_does_not_commit_history(monkeypatch):
    import asyncio
    import mcp.types as types
    from vip_fvs import video_serving
    from vip_fvs.mcp_server import _make_server
    from vip_fvs.mcp_tools import build_search_by_video_reference_tool
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory

    history = VideoReferenceSessionHistory()
    projection = {}
    result = _video_result()
    result["not_json_serializable"] = object()
    monkeypatch.setattr(video_serving, "search_by_video_reference", lambda *_: result)
    search = build_search_by_video_reference_tool(
        object(), session_history=history, session_key=history.session_key,
        resolver_history=projection,
    )
    server = _make_server({"search_by_video": search}, session_transport="single_peer_stdio")
    response = asyncio.run(server._request_handlers["tools/call"].handler(
        None, types.CallToolRequestParams(name="search_by_video", arguments={"reference_id": "registered-ref"})
    ))
    assert response.is_error is True
    hit = result["hits"][0]
    identity = {key: hit[key] for key in (
        "generation_id", "index_revision_id", "video_space_id", "profile_fingerprint",
        "window_fingerprint", "source_revision_id",
    )}
    assert history.resolve(history.session_key, identity).status == "NOT_OBSERVED"


def test_mcp_video_registry_commitment_tampering_disables_tool(monkeypatch, tmp_path):
    import asyncio
    import json
    from dataclasses import replace
    import mcp.types as types
    from vip_fvs.mcp_server import _make_server
    from vip_fvs.mcp_tools import is_video_reference_context_enabled, build_search_by_video_reference_tool
    from vip_fvs.reference_admission import ServerReferenceRegistry
    from vip_fvs.video_reference_context import (
        SyntheticVideoReferenceBootstrapAuthority,
        load_synthetic_video_reference_context,
    )
    from vip_fvs.video_reference_session import VideoReferenceSessionHistory
    _fixture_config, _write = _context_fixture_helpers()

    config, commitment = _fixture_config(tmp_path)
    (tmp_path / "index").mkdir()
    context = load_synthetic_video_reference_context(
        _write(tmp_path, config),
        authority=SyntheticVideoReferenceBootstrapAuthority(commitment),
    )
    assert is_video_reference_context_enabled(context) is True

    entries = dict(context.registry.entries)
    entries["fixture-video-1"] = replace(
        entries["fixture-video-1"], provenance_ref="replacement-provenance",
    )
    replacement_registry = ServerReferenceRegistry(
        allowed_roots=context.registry.allowed_roots,
        entries=entries,
    )
    tampered = replace(context, registry=replacement_registry)
    assert is_video_reference_context_enabled(tampered) is False

    p3_calls = []
    monkeypatch.setattr(
        "vip_fvs.video_serving.search_by_video_reference",
        lambda *args: p3_calls.append(args) or _video_result(),
    )
    history = VideoReferenceSessionHistory()
    handlers = {"search_video": lambda **_: {"status": "OK"}}
    if is_video_reference_context_enabled(tampered):
        handlers["search_by_video"] = build_search_by_video_reference_tool(
            tampered,
            session_history=history,
            session_key=history.session_key,
            resolver_history={},
        )
    server = _make_server(handlers, session_transport="single_peer_stdio")
    listed = asyncio.run(
        server._request_handlers["tools/list"].handler(None, types.PaginatedRequestParams())
    )
    assert "search_by_video" not in {tool.name for tool in listed.tools}
    response = asyncio.run(server._request_handlers["tools/call"].handler(
        None,
        types.CallToolRequestParams(
            name="search_by_video", arguments={"reference_id": "fixture-video-1"},
        ),
    ))
    assert response.is_error is True
    assert json.loads(response.content[0].text)["error_code"] == "MCP_TOOL_UNKNOWN"
    assert p3_calls == []


def test_bridge_actual_video_reference_search_inspection_and_reconnect(tmp_path, monkeypatch):
    import json
    from vip_fvs.bridge import BridgeServer
    from vip_fvs.trusted_discovery_context import build_trusted_discovery_context

    fixture_root = tmp_path / "bridge"
    fixture_root.mkdir()
    p3_fixture, video_context = _video_reference_fixture(fixture_root / "p3")
    expected = p3_fixture["identity"].expected_coverage[0]
    visual_config = _write_video_only_visual_config(fixture_root, video_context, expected)
    discovery = build_trusted_discovery_context(**_product_discovery_options(fixture_root))

    server = BridgeServer(
        discovery,
        visual_rag_config=visual_config,
        video_reference_context=video_context,
    )
    search_response = json.loads(server.handle_line(_bridge_line(
        "search_by_video", {"reference_id": "p3-video-reference-9", "top_k": 1}, "bridge-search-1",
    )))
    hit = search_response["result"]["hits"][0]
    assert (
        hit["start_pts"], hit["end_pts_exclusive"], hit["timebase_num"], hit["timebase_den"]
    ) == (expected["start_pts"], expected["end_pts_exclusive"], expected["timebase_num"], expected["timebase_den"])
    candidate = _inspection_candidate_from_hit(hit)
    inspection = json.loads(server.handle_line(_bridge_line(
        "inspect_visual_evidence", {"candidates": [candidate], "include_images": True}, "bridge-inspect-1",
    )))
    item = inspection["result"]["bundle"]["items"][0]
    assert item["retrieval_evidence"]["evidence_class"] == "MATCHED"
    assert item["retrieval_evidence"]["reference_id"] == "p3-video-reference-9"
    assert item["source_attribution"]["coordinate_domain"] == "SYNTHETIC_PTS"
    assert item["source_attribution"]["start_pts"] == hit["start_pts"]
    assert item["source_attribution"]["end_pts_exclusive"] == hit["end_pts_exclusive"]
    assert item["source_attribution"]["timebase_num"] == hit["timebase_num"]
    assert item["source_attribution"]["timebase_den"] == hit["timebase_den"]
    assert item["visual_artifacts"][0]["availability"] == "REDACTED"
    assert inspection["result"]["images"] == []

    # A new actual Bridge instance has an empty store and reports NOT_OBSERVED.
    reconnected = BridgeServer(
        discovery,
        visual_rag_config=visual_config,
        video_reference_context=video_context,
    )
    reset = json.loads(reconnected.handle_line(_bridge_line(
        "inspect_visual_evidence", {"candidates": [candidate]}, "bridge-reconnect-inspect",
    )))
    reset_item = reset["result"]["bundle"]["items"][0]
    assert reset_item["retrieval_evidence"]["retrieval_history_status"] == "NOT_OBSERVED"

    # Actual duplicate bridge searches are serialized and retained as AMBIGUOUS.
    reconnected.handle_line(_bridge_line(
        "search_by_video", {"reference_id": "p3-video-reference-9", "top_k": 1}, "bridge-search-2",
    ))
    reconnected.handle_line(_bridge_line(
        "search_by_video", {"reference_id": "p3-video-reference-9", "top_k": 1}, "bridge-search-3",
    ))
    ambiguous = json.loads(reconnected.handle_line(_bridge_line(
        "inspect_visual_evidence", {"candidates": [candidate]}, "bridge-ambiguous-inspect",
    )))
    ambiguous_item = ambiguous["result"]["bundle"]["items"][0]
    assert ambiguous_item["retrieval_evidence"]["retrieval_history_status"] == "AMBIGUOUS"

    # A real retrieval whose transport serialization exceeds budget is not retained.
    failed_server = BridgeServer(
        discovery,
        visual_rag_config=visual_config,
        video_reference_context=video_context,
    )
    encode = failed_server._encode
    with monkeypatch.context() as scoped:
        scoped.setattr(
            failed_server,
            "_encode",
            lambda response, **_kwargs: encode(response, max_bytes=1),
        )
        failed_search = json.loads(failed_server.handle_line(_bridge_line(
            "search_by_video", {"reference_id": "p3-video-reference-9", "top_k": 1}, "bridge-failed-serialization",
        )))
    assert failed_search["error_code"] == "VISUAL_RAG_BUDGET_EXCEEDED"
    failed_inspection = json.loads(failed_server.handle_line(_bridge_line(
        "inspect_visual_evidence", {"candidates": [candidate]}, "bridge-failed-inspect",
    )))
    failed_item = failed_inspection["result"]["bundle"]["items"][0]
    assert failed_item["retrieval_evidence"]["retrieval_history_status"] == "NOT_OBSERVED"

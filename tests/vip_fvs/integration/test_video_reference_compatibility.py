"""Synthetic end-to-end compatibility checks for the three VIDEO_REFERENCE adapters."""
from __future__ import annotations

import asyncio
import hashlib
import json
from pathlib import Path

import pytest

pytest.importorskip("mcp")


def _semantic_projection(payload: dict[str, object]) -> dict[str, object]:
    return {
        "status": payload["status"],
        "generation_id": payload["generation_id"],
        "revision_id": payload["revision_id"],
        "video_space_id": payload["video_space_id"],
        "profile_fingerprint": payload["profile_fingerprint"],
        "query_provenance": payload["query_provenance"],
        "hits": [{
            "candidate_type": hit["representation_kind"],
            "generation_id": hit["generation_id"],
            "revision_id": hit["revision_id"],
            "video_space_id": hit["video_space_id"],
            "profile_fingerprint": hit["profile_fingerprint"],
            "window_fingerprint": hit["window_fingerprint"],
            "source_sha256": hit["source_sha256"],
            "occurrence_bindings": hit["occurrence_bindings"],
            "stream_index": hit["stream_index"],
            "start_pts": hit["start_pts"],
            "end_pts_exclusive": hit["end_pts_exclusive"],
            "timebase_num": hit["timebase_num"],
            "timebase_den": hit["timebase_den"],
            "rank": hit["rank"],
            "processor_receipt": hit["processor_receipt"],
            "processor_receipt_sha256": hashlib.sha256(json.dumps(
                hit["processor_receipt"], sort_keys=True, separators=(",", ":"),
            ).encode("utf-8")).hexdigest(),
        } for hit in payload["hits"]],
        "query_source_revision_id": payload["query_provenance"]["source_revision_id"],
        "query_source_sha256": payload["query_provenance"]["source_sha256"],
        "query_stream_index": payload["query_provenance"]["query_stream_index"],
        "query_pts": (
            payload["query_provenance"]["query_start_pts"],
            payload["query_provenance"]["query_end_pts_exclusive"],
            payload["query_provenance"]["query_timebase_num"],
            payload["query_provenance"]["query_timebase_den"],
        ),
        "query_processor_receipt_sha256": hashlib.sha256(json.dumps(
            payload["query_provenance"]["processor_receipt"],
            sort_keys=True, separators=(",", ":"),
        ).encode("utf-8")).hexdigest(),
        "video_manifest_sha256": payload["query_provenance"]["video_manifest_sha256"],
    }


def _write_serving_config(fixture: dict[str, object], path: Path) -> Path:
    registry = fixture["registry"]
    entry = next(iter(registry.entries.values()))
    identity = fixture["identity"]
    profile = fixture["profile"]
    roots = {key: str(value) for key, value in registry.allowed_roots.items()}
    config = {
        "schema_id": "vip07.video-reference-serving-config.v1",
        "enabled": True,
        "operational_domain": "SYNTHETIC_ONLY",
        "expected_registry_snapshot_sha256": fixture["registry_commitment"],
        "allowed_roots": roots,
        "entries": [{
            "reference_id": entry.reference_id,
            "relative_path": entry.relative_path,
            "expected_sha256": entry.expected_sha256,
            "source_revision_id": entry.source_revision_id,
            "provenance_ref": entry.provenance_ref,
            "authorization_scope": entry.authorization_scope,
            "lifecycle_state": entry.lifecycle_state,
            "synthetic_only": entry.synthetic_only,
            "root_id": entry.root_id,
            "expected_manifest_sha256": entry.expected_manifest_sha256,
            "stream_index": entry.stream_index,
            "timebase": {"num": entry.timebase.num, "den": entry.timebase.den},
            "start_pts": entry.start_pts,
            "end_pts_exclusive": entry.end_pts_exclusive,
            "sampling_policy_id": entry.sampling_policy_id,
            "sampling_policy_version": entry.sampling_policy_version,
            "frames": [{
                "frame_id": frame.frame_id,
                "relative_path": frame.relative_path,
                "expected_sha256": frame.expected_sha256,
                "pts": frame.pts,
            } for frame in entry.frames],
            "source_sha256": entry.source_sha256,
            "occurrence_id": entry.occurrence_id,
            "construction_id": entry.construction_id,
        }],
        "serving_context": {
            "index_root": str(fixture["index_root"]),
            "video_generation_id": identity.video_generation_id,
            "video_revision_id": identity.video_revision_id,
            "video_space_id": identity.video_space_id,
            "expected_admission_receipt_sha256": fixture["admission_digest"],
            "expected_runtime_implementation_id": profile.profile_id,
            "expected_profile_fingerprint": profile.profile_fingerprint,
        },
    }
    path.write_text(json.dumps(config, sort_keys=True, separators=(",", ":")), encoding="utf-8")
    return path


def test_actual_synthetic_retrieval_has_three_adapter_semantic_parity(
    tmp_path: Path, monkeypatch, capsys,
):
    """Exercise CLI loading, P3 retrieval and both server adapters on fixture media."""
    from tests.vip_fvs.integration.test_video_reference_retrieval import _make_reference_fixture
    from vip_fvs import cli

    fixture = _make_reference_fixture(tmp_path)
    config_path = _write_serving_config(fixture, tmp_path / "serving.json")
    monkeypatch.setenv("VIP_FVS_VIDEO_REFERENCE_CONFIG_JSON", str(config_path))
    monkeypatch.setenv(
        "VIP_FVS_VIDEO_REFERENCE_EXPECTED_REGISTRY_SHA256", fixture["registry_commitment"],
    )

    # Exercise the public CLI command and its real config loader. The encoder
    # must be supplied by trusted CLI Python startup code, never by environment.
    cli_status = cli.main([
        "search-by-video", "--reference-id", "p3-video-reference-9", "--top-k", "10",
    ])
    cli_payload = json.loads(capsys.readouterr().out)
    assert cli_status == 0
    assert cli_payload["retrieval_provenance"] == "NOT_OBSERVED"

    from vip_fvs.bridge import BridgeServer
    # Server startup obtains its context through the same actual closed loader
    # and code-bound encoder as CLI startup; P3 itself is unmocked.
    server_context = cli._load_cli_video_reference_context()
    assert server_context is not None

    source_path = tmp_path / "mcp-manifest-source.bin"
    source_path.write_bytes(b"synthetic manifest placeholder")
    from argparse import Namespace
    from tests.vip_fvs.integration.test_mcp_server import _manifest
    _manifest_record, manifest_path = _manifest((source_path,))
    point_index_root = tmp_path / "point-index"
    point_index_root.mkdir()
    from vip_fvs.mcp_server import _build_server
    server = _build_server(Namespace(
        manifest=str(manifest_path),
        index_root=str(point_index_root),
        model_profile_json=None,
        source_manifest_json=(),
        fake_embedder=True,
        real_eg2_model_root=None,
        real_eg2_receipt_json=None,
        expected_real_eg2_receipt_sha256=None,
        video_config_json=None,
        expected_attestation_sha256=None,
        attribute_verified_occurrences=False,
        hybrid_config_json=None,
        visual_rag_config_json=None,
        image_reference_config_json=None,
    ), video_reference_context=server_context)
    import mcp.types as types
    listed = asyncio.run(server._request_handlers["tools/list"].handler(
        None, types.PaginatedRequestParams(),
    ))
    assert "search_by_video" in {tool.name for tool in listed.tools}
    mcp_response = asyncio.run(server._request_handlers["tools/call"].handler(
        None,
        types.CallToolRequestParams(
            name="search_by_video",
            arguments={"reference_id": "p3-video-reference-9", "top_k": 10},
        ),
    ))
    assert mcp_response.is_error is False
    mcp_payload = json.loads(mcp_response.content[0].text)

    bridge = BridgeServer(object(), video_reference_context=server_context)
    assert "search_by_video" in bridge.operations
    bridge_response = json.loads(bridge.handle_line(json.dumps({
        "protocol_version": 1,
        "request_id": "actual-synthetic-retrieval",
        "operation": "search_by_video",
        "arguments": {"reference_id": "p3-video-reference-9", "top_k": 10},
    }).encode()))
    assert bridge_response["status"] == "OK"
    bridge_payload = bridge_response["result"]

    projected = [_semantic_projection(payload) for payload in (cli_payload, mcp_payload, bridge_payload)]
    assert projected[0] == projected[1] == projected[2]
    assert projected[0]["hits"]
    for hit in projected[0]["hits"]:
        assert hit["candidate_type"] == "VIDEO_WINDOW"
        assert hit["start_pts"] < hit["end_pts_exclusive"]
        assert hit["timebase_num"] > 0 and hit["timebase_den"] > 0
        assert hit["rank"] >= 1
        assert hit["processor_receipt"]
        assert len(hit["processor_receipt"]["window_fingerprint"]) == 64
    assert projected[0]["query_source_revision_id"] == "query-source-revision-9"
    assert projected[0]["query_pts"] == (0, 30, 1, 1000)
    assert projected[0]["query_stream_index"] == 1
    assert all(
        hit["source_sha256"] != projected[0]["query_source_sha256"]
        for hit in projected[0]["hits"]
    )
    expected_coverage = {
        row["window_fingerprint"]: row
        for row in fixture["identity"].expected_coverage
    }
    assert [hit["rank"] for hit in projected[0]["hits"]] == list(
        range(1, len(projected[0]["hits"]) + 1)
    )
    for hit in projected[0]["hits"]:
        expected = expected_coverage[hit["window_fingerprint"]]
        assert hit["source_sha256"] == expected["source_sha256"]
        assert hit["occurrence_bindings"] == list(expected["occurrence_bindings"])
        assert hit["stream_index"] == expected["stream_index"]
        assert (
            hit["start_pts"], hit["end_pts_exclusive"],
            hit["timebase_num"], hit["timebase_den"],
        ) == (
            expected["start_pts"], expected["end_pts_exclusive"],
            expected["timebase_num"], expected["timebase_den"],
        )
    candidate_identity = {
        "generation_id": projected[0]["hits"][0]["generation_id"],
        "index_revision_id": projected[0]["hits"][0]["revision_id"],
        "video_space_id": projected[0]["hits"][0]["video_space_id"],
        "profile_fingerprint": projected[0]["hits"][0]["profile_fingerprint"],
        "window_fingerprint": projected[0]["hits"][0]["window_fingerprint"],
        **projected[0]["hits"][0]["occurrence_bindings"][0],
    }
    assert len(candidate_identity["window_fingerprint"]) == 64
    assert candidate_identity["source_revision_id"]
    assert candidate_identity["occurrence_id"]

    # Unknown references are refused by the real P3 service and projected
    # consistently through each actual adapter's error envelope.
    assert cli.main([
        "search-by-video", "--reference-id", "not-registered", "--top-k", "10",
    ]) == 1
    cli_refusal = json.loads(capsys.readouterr().out)
    mcp_refusal_response = asyncio.run(server._request_handlers["tools/call"].handler(
        None,
        types.CallToolRequestParams(
            name="search_by_video", arguments={"reference_id": "not-registered", "top_k": 10},
        ),
    ))
    assert mcp_refusal_response.is_error is True
    mcp_refusal = json.loads(mcp_refusal_response.content[0].text)
    bridge_refusal = json.loads(bridge.handle_line(json.dumps({
        "protocol_version": 1,
        "request_id": "unregistered-reference",
        "operation": "search_by_video",
        "arguments": {"reference_id": "not-registered", "top_k": 10},
    }).encode()))
    refusal_projection = lambda item: (item["status"], item["error_code"])
    assert refusal_projection(cli_refusal) == refusal_projection(mcp_refusal)
    assert refusal_projection(cli_refusal) == refusal_projection(bridge_refusal["result"])


def test_disabled_reference_routes_and_existing_point_text_routes(monkeypatch, capsys):
    from vip_fvs import cli
    from vip_fvs.bridge import BridgeServer
    from vip_fvs.mcp_server import _TOOLS, _make_server
    import mcp.types as types

    monkeypatch.delenv("VIP_FVS_VIDEO_REFERENCE_CONFIG_JSON", raising=False)
    monkeypatch.delenv("VIP_FVS_VIDEO_REFERENCE_EXPECTED_REGISTRY_SHA256", raising=False)
    assert cli.main(["search-by-video", "--reference-id", "fixture-video-1"]) == 1
    assert json.loads(capsys.readouterr().out) == {
        "command": "search-by-video",
        "status": "UNAVAILABLE",
        "error_code": "VIDEO_REFERENCE_DISABLED",
    }
    query_args = cli._parser().parse_args([
        "query-video", "--query", "walking through a doorway", "--index-root", "/tmp/index",
        "--generation-id", "generation", "--revision-id", "revision",
        "--admission-receipt-sha256", "a" * 64,
        "--runtime-profile", "vip07-query-video-synthetic-v1",
    ])
    assert query_args.command == "query-video"
    with pytest.raises(SystemExit) as invalid_top_k:
        cli._parser().parse_args([
            "search-by-video", "--reference-id", "fixture-video-1", "--top-k", "0",
        ])
    assert invalid_top_k.value.code == 2

    server = _make_server({}, session_transport="single_peer_stdio")
    listed = asyncio.run(server._request_handlers["tools/list"].handler(
        None, types.PaginatedRequestParams(),
    ))
    listed_names = {tool.name for tool in listed.tools}
    assert "search_by_video" not in listed_names
    declared_names = {tool.name for tool in _TOOLS}
    assert {"search", "search_hybrid", "search_video"} <= declared_names
    unknown = asyncio.run(server._request_handlers["tools/call"].handler(
        None,
        types.CallToolRequestParams(name="search_by_video", arguments={"reference_id": "r"}),
    ))
    assert unknown.is_error is True
    assert json.loads(unknown.content[0].text)["error_code"] == "MCP_TOOL_UNKNOWN"

    bridge = BridgeServer(object())
    assert "search_by_video" not in bridge.operations
    assert {"search", "search_hybrid", "search_video"} <= bridge.operations
    bridge_unknown = json.loads(bridge.handle_line(json.dumps({
        "protocol_version": 1,
        "request_id": "disabled-reference-route",
        "operation": "search_by_video",
        "arguments": {"reference_id": "r"},
    }).encode()))
    assert bridge_unknown["error_code"] == "BRIDGE_OPERATION_UNSUPPORTED"


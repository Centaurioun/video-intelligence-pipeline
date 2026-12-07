"""094E supplementary assurance for the frozen P4-POINT contract."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pytest

from tests.vip_fvs.integration.test_reference_interfaces import _serving_context
from tests.vip_fvs.unit.test_image_reference_retrieval import _persisted_fixture


def _discovery_context(fx):
    ctx = _serving_context(fx)
    ctx.point_metadata_snapshot = fx["snapshot"]
    ctx.expected_point_snapshot_sha256 = fx["snapshot_sha"]
    ctx.expected_attestation_sha256 = fx["attestation_sha"]
    ctx.active_generation_spec = fx["spec"]
    from vip_fvs.local_semantic import semantic_space_for_real_eg2_profile
    ctx.semantic_space = semantic_space_for_real_eg2_profile(fx["runtime"].profile)
    object.__setattr__(fx["runtime"], "semantic_space", ctx.semantic_space)
    ctx.expected_metadata_scope = fx["scope"]
    from types import SimpleNamespace
    ctx.manifest = SimpleNamespace(
        manifest_digest=fx["manifest_sha"],
        entries=(SimpleNamespace(revision_id=fx["scope"].revision_id),),
    )
    return ctx


def _write_image_config(fx, path: Path) -> Path:
    from vip_fvs.reference_admission import compute_registry_snapshot_sha256

    registry = fx["registry"]
    entry = registry.entries["reference-image-1"]
    payload = {
        "schema_id": "vip07.image-reference-serving-config.v1",
        "enabled": True,
        "operational_domain": "SYNTHETIC_ONLY",
        "expected_registry_snapshot_sha256": compute_registry_snapshot_sha256(registry),
        "allowed_roots": {key: str(value) for key, value in registry.allowed_roots.items()},
        "entries": [{
            "reference_id": entry.reference_id,
            "relative_path": entry.relative_path,
            "expected_sha256": entry.expected_sha256,
            "source_revision_id": entry.source_revision_id,
            "provenance_ref": entry.provenance_ref,
            "authorization_scope": entry.authorization_scope,
            "root_id": entry.root_id,
        }],
    }
    path.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")
    return path


def _install_trusted_context(monkeypatch, fx):
    from vip_fvs import cli, source_adapter, trusted_discovery_context

    ctx = _discovery_context(fx)
    monkeypatch.setattr(trusted_discovery_context, "build_trusted_discovery_context", lambda **kwargs: ctx)
    monkeypatch.setattr(cli, "_product_runtime", lambda *args, **kwargs: (fx["runtime"], None))
    monkeypatch.setattr(source_adapter, "load_multi_source_manifest", lambda _path: object())
    return ctx


def _write_cli_startup_config(tmp_path: Path, fx, image_config: Path) -> Path:
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", encoding="utf-8")
    hybrid = tmp_path / "hybrid.json"
    hybrid.write_text("{}", encoding="utf-8")
    startup = tmp_path / "cli-startup.json"
    startup.write_text(json.dumps({
        "schema_id": "vip07.image-reference-cli-startup.v1",
        "enabled": True,
        "operational_domain": "SYNTHETIC_ONLY",
        "manifest_path": str(manifest),
        "index_root": str(fx["index_root"]),
        "expected_attestation_sha256": fx["attestation_sha"],
        "hybrid_config_path": str(hybrid),
        "image_reference_config_path": str(image_config),
        "model_profile_path": None,
    }, sort_keys=True), encoding="utf-8")
    return startup


def test_094e_cli_main_loads_trusted_startup_and_runs_one_p2_call(tmp_path, monkeypatch, capsys):
    from vip_fvs import cli

    fx = _persisted_fixture(tmp_path)
    ctx = _install_trusted_context(monkeypatch, fx)
    image_config = _write_image_config(fx, tmp_path / "image-config.json")
    startup = _write_cli_startup_config(tmp_path, fx, image_config)
    monkeypatch.setenv("VIP_FVS_IMAGE_REFERENCE_STARTUP_JSON", str(startup))
    calls = []
    engine = ctx.engine
    original = engine.query_image_reference

    def once(*args, **kwargs):
        calls.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(engine, "query_image_reference", once)
    monkeypatch.setattr("vip_fvs.semantic_index.PersistentLocalSemanticIndexEngine", lambda: engine)

    assert cli.main(["search-by-image", "--reference-id", "reference-image-1", "--top-k", "2"]) == 0
    response = json.loads(capsys.readouterr().out)
    assert response["status"] == "OK"
    assert len(calls) == 1


def test_094e_cli_is_disabled_without_trusted_startup(tmp_path, monkeypatch, capsys):
    from vip_fvs import cli

    monkeypatch.delenv("VIP_FVS_IMAGE_REFERENCE_STARTUP_JSON", raising=False)
    assert cli.main(["search-by-image", "--reference-id", "reference-image-1"]) == 1
    response = json.loads(capsys.readouterr().out)
    assert response["error_code"] == "IMAGE_REFERENCE_DISABLED"


def test_094e_bridge_normal_initialization_consumes_reference_once(tmp_path, monkeypatch):
    from vip_fvs import bridge

    fx = _persisted_fixture(tmp_path)
    context = _discovery_context(fx)
    image_config = _write_image_config(fx, tmp_path / "image-config.json")
    engine = context.engine
    calls = []
    original = engine.query_image_reference

    def once(*args, **kwargs):
        calls.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(engine, "query_image_reference", once)
    server = bridge.BridgeServer(context, image_reference_config=image_config)
    try:
        response = json.loads(server.handle_line(json.dumps({
            "protocol_version": 1,
            "request_id": "supp-094e",
            "operation": "search_by_image",
            "arguments": {"reference_id": "reference-image-1", "top_k": 2},
        }).encode()))
        assert response["status"] == "OK"
        assert len(calls) == 1
        with pytest.raises(ValueError, match="BRIDGE_ARGUMENTS_INVALID"):
            server._dispatch("search_by_image", {"reference_id": "reference-image-1", "top_k": True})
    finally:
        server.close()
    disabled = bridge.BridgeServer(context)
    try:
        assert disabled._dispatch("search_by_image", {"reference_id": "reference-image-1"})["status"] == "UNAVAILABLE"
        with pytest.raises(ValueError, match="BRIDGE_ARGUMENTS_INVALID"):
            disabled._dispatch("search_by_image", {"reference_id": "reference-image-1", "top_k": True})
    finally:
        disabled.close()


def test_094e_empty_result_and_attestation_refusal_are_distinct(tmp_path):
    from vip_fvs.mcp_tools import build_search_by_image_tool

    empty = _persisted_fixture(tmp_path / "empty", empty=True)
    result = build_search_by_image_tool(_serving_context(empty))(
        reference_id="reference-image-1", top_k=2,
    )
    assert result["status"] == "NO_MATCH"
    broken = _persisted_fixture(tmp_path / "broken")
    context = _serving_context(broken)
    context.expected_attestation_sha256 = "0" * 64
    with pytest.raises(ValueError) as exc:
        build_search_by_image_tool(context)(reference_id="reference-image-1", top_k=2)
    assert "NO_MATCH" not in str(exc.value)


def test_094e_session_identity_is_explicit_and_reaches_visual_inspection(tmp_path, monkeypatch):
    from vip_fvs.mcp_tools import build_search_by_image_tool, build_visual_evidence_tool
    from vip_fvs.visual_rag_contracts import LoadedServerVisualRagContext
    from vip_fvs import visual_rag_evidence

    fx = _persisted_fixture(tmp_path)
    context = _serving_context(fx)
    context.session_history = {}
    result = build_search_by_image_tool(context)(reference_id="reference-image-1", top_k=1)
    hit = result["hits"][0]
    identity = hit["candidate_identity"]
    row = context.session_history[identity["point_key"]]
    assert row["rrf_score"] is None
    assert row["original_query"] is None
    assert "query_text" not in row
    observed = {}

    def inspect(request, **kwargs):
        observed["candidates"] = request.candidates
        observed["history"] = kwargs["session_retrieval_history"]
        return ({"status": "OK", "items": [], "budget": {"max_serialized_response_bytes": 10000}}, [])

    monkeypatch.setattr(visual_rag_evidence, "inspect_visual_evidence", inspect)
    visual = LoadedServerVisualRagContext(None, None, None, ())
    response = build_visual_evidence_tool(visual, session_history=context.session_history)(
        candidates=[identity],
    )
    assert response["status"] == "OK"
    parsed = observed["candidates"][0]
    assert {
        "candidate_type": "POINT",
        "generation_id": parsed.generation_id,
        "semantic_space_id": parsed.semantic_space_id,
        "point_key": parsed.point_key,
        "source_revision_id": parsed.source_revision_id,
        "source_sha256": parsed.source_sha256,
        "occurrence_id": parsed.occurrence_id,
        "selected_stream_index": parsed.selected_stream_index,
        "source_sample_pts": parsed.source_sample_pts,
        "timebase_num": parsed.timebase.num,
        "timebase_den": parsed.timebase.den,
        "coordinate_domain": parsed.coordinate_domain,
    } == identity
    assert observed["history"][identity["point_key"]] == row
    resolved = visual_rag_evidence.ResolvedCandidate(
        identity=parsed,
        authoritative_source_revision_id=parsed.source_revision_id,
        authoritative_occurrence_id=parsed.occurrence_id,
        trusted_coordinate_domain=parsed.coordinate_domain,
    )
    evidence, matched = visual_rag_evidence._retrieval_evidence_block(
        resolved, context.session_history,
    )
    assert matched is True
    assert evidence["retrieval_history_status"] == "AVAILABLE"
    assert evidence["evidence_class"] == "MATCHED"
    assert evidence["rrf_score"] is None
    assert evidence["original_query"] is None


def test_094e_mcp_closed_schema_and_strict_boolean_top_k():
    from vip_fvs import mcp_server

    tool = next(tool for tool in mcp_server._TOOLS if tool.name == "search_by_image")
    schema = tool.inputSchema
    assert schema["additionalProperties"] is False
    assert set(schema["properties"]) == {"reference_id", "top_k"}
    assert not mcp_server._valid_arguments("search_by_image", {
        "reference_id": "reference-image-1", "top_k": True,
    })
    assert mcp_server._valid_arguments("search", {"query": "walk"})
    assert mcp_server._valid_arguments("search_video", {"query": "walk"})


def test_094e_mcp_server_builds_with_trusted_image_config(tmp_path, monkeypatch):
    import asyncio
    from vip_fvs import cli, mcp_server, source_adapter, trusted_discovery_context
    import mcp.types as types

    fx = _persisted_fixture(tmp_path)
    ctx = _discovery_context(fx)
    image_config = _write_image_config(fx, tmp_path / "image-config.json")
    monkeypatch.setattr(trusted_discovery_context, "build_trusted_discovery_context", lambda **kwargs: ctx)
    monkeypatch.setattr(cli, "_product_runtime", lambda *args, **kwargs: (fx["runtime"], None))
    monkeypatch.setattr(source_adapter, "load_multi_source_manifest", lambda _path: object())
    monkeypatch.setattr("vip_fvs.semantic_index.PersistentLocalSemanticIndexEngine", lambda: ctx.engine)
    calls = []
    original = ctx.engine.query_image_reference

    def once(*args, **kwargs):
        calls.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(ctx.engine, "query_image_reference", once)
    args = argparse.Namespace(
        manifest=str(tmp_path / "manifest.json"), index_root=str(fx["index_root"]),
        fake_embedder=True, model_profile_json=None, source_manifest_json=[],
        image_reference_config_json=str(image_config), expected_attestation_sha256=fx["attestation_sha"],
    )
    Path(args.manifest).write_text("{}", encoding="utf-8")
    server = mcp_server._build_server(args)
    assert "tools/list" in server._request_handlers
    assert "tools/call" in server._request_handlers
    listed = asyncio.run(server._request_handlers["tools/list"].handler(None, types.PaginatedRequestParams()))
    assert "search_by_image" in {tool.name for tool in listed.tools}
    result = asyncio.run(server._request_handlers["tools/call"].handler(None, types.CallToolRequestParams(
        name="search_by_image", arguments={"reference_id": "reference-image-1", "top_k": 2},
    )))
    assert not result.is_error
    assert len(calls) == 1

    args.image_reference_config_json = None
    disabled_server = mcp_server._build_server(args)
    disabled = asyncio.run(disabled_server._request_handlers["tools/list"].handler(
        None, types.PaginatedRequestParams(),
    ))
    assert "search_by_image" not in {tool.name for tool in disabled.tools}

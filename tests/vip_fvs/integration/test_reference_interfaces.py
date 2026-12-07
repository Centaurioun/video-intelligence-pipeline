"""P4-POINT image-reference serving contract (Architect Rulings 094–094.2).

This checkpoint deliberately tests the product boundary around the accepted P2
operation. The common handler tests use the persisted, attested SQLite/vector
fixture from the frozen P2 acceptance module and call the real
PersistentLocalSemanticIndexEngine; a fabricated P2-shaped result is not a
substitute for that trust-boundary evidence. The adapters are checked separately
for strict request shape and delegation to that common handler. Full persisted
end-to-end qualification remains a P5 responsibility.
"""
from __future__ import annotations

import inspect
from types import SimpleNamespace

import pytest

from tests.vip_fvs.unit.test_image_reference_retrieval import _persisted_fixture


def _serving_context(fx):
    """Operator-owned startup bindings; no values below come from a request."""
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine

    return SimpleNamespace(
        enabled=True,
        operational_domain="SYNTHETIC_ONLY",
        index_root=fx["index_root"],
        generation_spec=fx["spec"],
        registry=fx["registry"],
        startup_context=fx["startup"],
        runtime=fx["runtime"],
        engine=PersistentLocalSemanticIndexEngine(),
        expected_attestation_sha256=fx["attestation_sha"],
        metadata_snapshot=fx["snapshot"],
        expected_metadata_snapshot_sha256=fx["snapshot_sha"],
        expected_metadata_scope=fx["scope"],
        expected_manifest_digest=fx["manifest_sha"],
    )


def _require_common_handler_builder():
    from vip_fvs import mcp_tools

    builder = getattr(mcp_tools, "build_search_by_image_tool", None)
    assert callable(builder), (
        "INTERFACE_RED: common server-owned search_by_image handler is not implemented"
    )
    return builder


def test_ac94_01_server_owned_bindings_and_real_p2_consumption(tmp_path):
    """A trusted startup context reaches real P2 once; clients supply only ID/top_k."""
    fx = _persisted_fixture(tmp_path)
    builder = _require_common_handler_builder()
    handler = builder(_serving_context(fx))
    assert tuple(inspect.signature(handler).parameters) == ("reference_id", "top_k")

    result = handler(reference_id="reference-image-1", top_k=3)

    assert result["status"] == "OK"
    assert result["operation"] == "search-by-image"
    assert result["query_modality"] == "IMAGE_REFERENCE"
    assert result["reference"] == {
        "reference_id": "reference-image-1",
        "media_sha256": fx["image_sha"],
        "source_revision_id": "reference-revision-1",
        "provenance_ref": "fixture:reference-image-1",
    }
    assert result["target"] == {
        "representation": "POINT",
        "generation_id": fx["spec"].generation_id,
        "semantic_space_id": fx["spec"].space_id,
        "generation_attestation_sha256": fx["attestation_sha"],
        "metadata_snapshot_sha256": fx["snapshot_sha"],
    }
    assert [hit["row_id"] for hit in result["hits"]] == [0, 1, 2]
    assert [hit["rank"] for hit in result["hits"]] == [1, 2, 3]
    assert all(hit["candidate_source_sha256"] == fx["candidate_sha"] for hit in result["hits"])
    assert all(hit["source_revision_id"] == "candidate-revision-1" for hit in result["hits"])
    assert all(hit["occurrence_id"] == "candidate-occurrence-1" for hit in result["hits"])
    assert [hit["source_sample_pts"] for hit in result["hits"]] == [0, 30, 60]
    assert all(hit["source_timebase"] == {"num": 1, "den": 30} for hit in result["hits"])
    assert all("dense_score" in hit and "rrf_score" not in hit for hit in result["hits"])
    assert "query_text" not in result
    assert len(fx["encoder_calls"]) == 1


def test_ac94_02_only_opaque_registered_reference_ids_are_admitted(tmp_path, monkeypatch):
    fx = _persisted_fixture(tmp_path)
    handler = _require_common_handler_builder()(_serving_context(fx))
    from vip_fvs import reference_admission

    reads = []
    real_read = reference_admission._read_from_bound_root

    def observe_read(*args, **kwargs):
        reads.append(args[0] if args else kwargs.get("path"))
        return real_read(*args, **kwargs)

    monkeypatch.setattr(reference_admission, "_read_from_bound_root", observe_read)
    with pytest.raises((ValueError, PermissionError), match="REFERENCE|UNKNOWN|REGISTERED"):
        handler(reference_id="../../private/image.png", top_k=1)
    assert reads == []
    assert fx["encoder_calls"] == []


@pytest.mark.parametrize("top_k", [True, False, 0, -1, 101, "1", 1.0])
def test_ac94_03_top_k_is_strict_positive_and_bounded(tmp_path, top_k):
    fx = _persisted_fixture(tmp_path)
    handler = _require_common_handler_builder()(_serving_context(fx))
    with pytest.raises((TypeError, ValueError), match="TOP_K|top_k|INVALID"):
        handler(reference_id="reference-image-1", top_k=top_k)
    assert fx["encoder_calls"] == []


@pytest.mark.parametrize("override", [
    {"expected_attestation_sha256": "0" * 64},
    {"registry": object()},
    {"startup_context": object()},
    {"runtime": object()},
    {"index_root": "/tmp/untrusted-index"},
])
def test_ac94_01_request_cannot_override_server_trust_bindings(tmp_path, override):
    fx = _persisted_fixture(tmp_path)
    handler = _require_common_handler_builder()(_serving_context(fx))
    with pytest.raises(TypeError):
        handler(reference_id="reference-image-1", top_k=1, **override)
    assert fx["encoder_calls"] == []


def test_ac94_05_dense_score_serialization_never_claims_fusion(tmp_path):
    fx = _persisted_fixture(tmp_path)
    handler = _require_common_handler_builder()(_serving_context(fx))
    result = handler(reference_id="reference-image-1", top_k=1)
    hit = result["hits"][0]
    assert type(hit["dense_score"]) is float
    assert "rrf_score" not in hit
    assert "lexical_score" not in hit
    assert "query_text" not in result


def test_ac94_06_reference_and_candidate_provenance_remain_distinct(tmp_path):
    fx = _persisted_fixture(tmp_path)
    handler = _require_common_handler_builder()(_serving_context(fx))
    result = handler(reference_id="reference-image-1", top_k=1)
    hit = result["hits"][0]
    assert result["reference"]["media_sha256"] == fx["image_sha"]
    assert hit["candidate_source_sha256"] == fx["candidate_sha"]
    assert result["reference"]["source_revision_id"] != hit["source_revision_id"]
    assert result["reference"]["provenance_ref"] != hit["provenance_ref"]


def test_ac94_07_session_history_binds_reference_and_candidate_identity(tmp_path):
    fx = _persisted_fixture(tmp_path)
    config = _serving_context(fx)
    config.session_history = {}
    handler = _require_common_handler_builder()(config)
    result = handler(reference_id="reference-image-1", top_k=1)
    history = config.session_history
    assert history
    records = list(history.values())
    assert any(
        row.get("query_modality") == "IMAGE_REFERENCE"
        and row.get("reference_id") == "reference-image-1"
        and row.get("query_media_sha256") == fx["image_sha"]
        and row.get("candidate_source_sha256") == result["hits"][0]["candidate_source_sha256"]
        and row.get("source_sample_pts") == result["hits"][0]["source_sample_pts"]
        and row.get("source_timebase_num") == 1
        and row.get("source_timebase_den") == 30
        and "query_text" not in row
        and row.get("rrf_score") is None
        for row in records
    )


def test_ac94_08_errors_fail_closed_without_private_path_disclosure(tmp_path):
    fx = _persisted_fixture(tmp_path)
    handler = _require_common_handler_builder()(_serving_context(fx))
    with pytest.raises((ValueError, PermissionError)) as exc_info:
        handler(reference_id="missing-reference", top_k=1)
    assert str(fx["index_root"]) not in str(exc_info.value)


def test_ac94_09_disabled_or_missing_capability_fails_closed(tmp_path):
    fx = _persisted_fixture(tmp_path)
    config = _serving_context(fx)
    config.enabled = False
    handler = _require_common_handler_builder()(config)
    with pytest.raises((ValueError, PermissionError), match="DISABLED|UNAVAILABLE|CAPABILITY"):
        handler(reference_id="reference-image-1", top_k=1)
    assert fx["encoder_calls"] == []


def test_ac94_10_existing_mcp_tools_keep_closed_schemas():
    from vip_fvs import mcp_server

    assert "search" in {tool.name for tool in mcp_server._TOOLS}
    assert "search_hybrid" in {tool.name for tool in mcp_server._TOOLS}
    assert "search_video" in {tool.name for tool in mcp_server._TOOLS}


def test_ac94_04_cli_surface_exposes_only_registered_reference_search():
    from vip_fvs.cli import _parser

    args = _parser().parse_args([
        "search-by-image", "--reference-id", "reference-image-1", "--top-k", "3",
    ])
    assert args.command == "search-by-image"
    assert args.reference_id == "reference-image-1"
    assert args.top_k == 3
    assert not hasattr(args, "index_root")
    assert not hasattr(args, "expected_attestation_sha256")


def test_ac94_04_mcp_surface_has_closed_search_by_image_schema():
    from vip_fvs import mcp_server

    tool = next((tool for tool in mcp_server._TOOLS if tool.name == "search_by_image"), None)
    assert tool is not None, "INTERFACE_RED: MCP search_by_image tool is not registered"
    assert tool.inputSchema["required"] == ["reference_id"]
    assert set(tool.inputSchema["properties"]) == {"reference_id", "top_k"}
    assert tool.inputSchema["additionalProperties"] is False
    assert mcp_server._valid_arguments("search_by_image", {"reference_id": "reference-image-1"})
    assert not mcp_server._valid_arguments("search_by_image", {
        "reference_id": "reference-image-1", "expected_attestation_sha256": "0" * 64,
    })


def test_ac94_04_bridge_surface_exposes_closed_search_by_image_dispatch():
    from vip_fvs import bridge

    assert "search_by_image" in bridge._OPERATIONS
    assert bridge._SEARCH_BY_IMAGE_FIELDS == {"reference_id", "top_k"}


def test_ac94_04_cli_mcp_bridge_serialize_the_same_shared_retrieval(tmp_path, capsys):
    """Exercise each adapter boundary with the common handler and real P2 fixture."""
    import json
    from vip_fvs import bridge, cli, mcp_server

    fx = _persisted_fixture(tmp_path)
    handler = _require_common_handler_builder()(_serving_context(fx))
    arguments = {"reference_id": "reference-image-1", "top_k": 3}
    expected = handler(**arguments)

    mcp_content, is_error = mcp_server._invoke_handler(handler, arguments)
    assert not is_error
    mcp_result = json.loads(mcp_content[0].text)

    bridge_server = bridge.BridgeServer.__new__(bridge.BridgeServer)
    bridge_server._search_by_image = handler
    bridge_result = bridge_server._dispatch("search_by_image", arguments)

    assert cli._emit_product_result(expected, fx["runtime"], is_index=False) == 0
    cli_result = json.loads(capsys.readouterr().out)
    cli_result.pop("runtime_mode")
    assert cli_result == mcp_result == bridge_result == expected


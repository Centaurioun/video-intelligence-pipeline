"""Supplementary model-free qualification for Architect Ruling 099."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from dataclasses import replace
from pathlib import Path

import pytest

from tests.vip_fvs.integration.test_p4_ruling_095_regressions import (
    _prepare_normal_startup_files,
)


def _startup_args(fx, manifest, hybrid, image_config):
    index_root = fx["index_root"] if isinstance(fx, dict) else fx.index_root
    attestation_sha = fx.get("attestation_sha") if isinstance(fx, dict) else None
    return argparse.Namespace(
        manifest=str(manifest), index_root=str(index_root),
        fake_embedder=True, model_profile_json=None, source_manifest_json=[],
        real_eg2_model_root=None, real_eg2_receipt_json=None,
        expected_real_eg2_receipt_sha256=None,
        image_reference_config_json=str(image_config),
        hybrid_config_json=str(hybrid), expected_attestation_sha256=attestation_sha,
        attribute_verified_occurrences=False, video_config_json=None,
        visual_rag_config_json=None, collections_db=str(index_root / "collections.sqlite3"),
        source_playback_policy=None, preview_cache_root=None, allowed_inventory_root=None,
        synthetic_recovery_config=None,
    )


def _cli_startup(fx, manifest, hybrid, image_config, path: Path) -> Path:
    path.write_text(json.dumps({
        "schema_id": "vip07.image-reference-cli-startup.v1", "enabled": True,
        "operational_domain": "SYNTHETIC_ONLY", "manifest_path": str(manifest),
        "index_root": str(fx["index_root"]),
        "expected_attestation_sha256": fx["attestation_sha"],
        "hybrid_config_path": str(hybrid),
        "image_reference_config_path": str(image_config), "model_profile_path": None,
    }, sort_keys=True), encoding="utf-8")
    return path


def _canonical(result):
    return {
        "operation": result["operation"],
        "status": result["status"],
        "query_modality": result["query_modality"],
        "reference": result["reference"],
        "target": result["target"],
        "hits": result["hits"],
    }


def _p2_visual_fixture(tmp_path: Path):
    from tests.vip_fvs.integration.test_p4_ruling_095_regressions import _write_manifest_for_fixture
    from tests.vip_fvs.integration.test_reference_interfaces import _serving_context
    from tests.vip_fvs.unit.test_image_reference_retrieval import _persisted_fixture
    from tests.vip_fvs.unit.test_visual_rag_evidence import _png_bytes
    from vip_fvs.mcp_tools import build_search_by_image_tool, build_visual_evidence_tool
    from vip_fvs.source_adapter import (
        MultiSourceManifest, _canonical_manifest_bytes, _manifest_body,
        load_multi_source_manifest, save_multi_source_manifest,
    )
    from vip_fvs.point_metadata_snapshot import build_point_metadata_snapshot
    from vip_fvs.multi_source_index import _manifest_binding, _persist_manifest_binding
    from vip_fvs.reels_contracts import MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    from vip_fvs.visual_rag_contracts import (
        DisclosureScope, LoadedServerVisualRagContext, NativePtsFrameBinding,
        RationalTimebase, ServerDisclosureContext, TrustedIndexContext,
        build_signed_binding_manifest_payload,
        load_trusted_native_frame_binding_manifest,
    )

    fx = _persisted_fixture(tmp_path)
    manifest_path = _write_manifest_for_fixture(fx, tmp_path / "manifest.json")
    manifest_v1 = load_multi_source_manifest(manifest_path)
    entry = replace(
        manifest_v1.entries[0], occurrence_id=fx["snapshot"].records[0].occurrence_id,
        occurrence_identity_state="VERIFIED",
    )
    manifest_entries = (entry,)
    manifest_digest = hashlib.sha256(_canonical_manifest_bytes(_manifest_body(
        manifest_entries, schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    ))).hexdigest()
    manifest = MultiSourceManifest(
        manifest_entries, manifest_digest, schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    )
    save_multi_source_manifest(manifest, manifest_path)
    _persist_manifest_binding(
        fx["index_root"],
        _manifest_binding(manifest, fx["spec"].generation_id, fx["spec"].space_id),
    )
    serving = _serving_context(fx)
    serving.session_history = {}
    result = build_search_by_image_tool(serving)(reference_id="reference-image-1", top_k=1)
    identity = result["hits"][0]["candidate_identity"]
    snapshot = build_point_metadata_snapshot(
        fx["scope"], fx["snapshot"].records,
        manifest_digest=manifest.manifest_digest,
        expected_attestation_sha256=fx["attestation_sha"],
    )
    index_context = TrustedIndexContext(
        point_index_root=fx["index_root"], point_generation_spec=fx["spec"],
        point_manifest=manifest, point_metadata_snapshot=snapshot,
        expected_point_snapshot_sha256=snapshot.snapshot_digest,
        expected_attestation_sha256=fx["attestation_sha"],
        point_runtime_identity=fx["scope"].runtime_identity,
        trusted_coordinate_domain="SYNTHETIC_PTS",
    )
    artifact_root = tmp_path / "p2-point-artifacts"
    artifact_root.mkdir()
    image_bytes = _png_bytes((35, 120, 210), (16, 16))
    artifact_sha = hashlib.sha256(image_bytes).hexdigest()
    (artifact_root / "point.png").write_bytes(image_bytes)
    binding = NativePtsFrameBinding(
        binding_id="p2-point-binding", source_revision_id=identity["source_revision_id"],
        source_sha256=identity["source_sha256"],
        stream_index=identity["selected_stream_index"], sample_pts=identity["source_sample_pts"],
        timebase=RationalTimebase(identity["timebase_num"], identity["timebase_den"]),
        coordinate_domain=identity["coordinate_domain"], artifact_sha256=artifact_sha,
        relative_path="point.png", mime_type="image/png", width=16, height=16,
        configuration_digest="a" * 64,
    )
    binding_payload, binding_sha = build_signed_binding_manifest_payload({
        "schema_id": "vip07.native-pts-frame-binding-manifest.v1",
        "generation_id": identity["generation_id"],
        "source_revision_id": identity["source_revision_id"],
        "source_sha256": identity["source_sha256"],
        "coordinate_domain": identity["coordinate_domain"],
        "bindings": [{
            "binding_id": binding.binding_id,
            "source_revision_id": binding.source_revision_id,
            "source_sha256": binding.source_sha256,
            "stream_index": binding.stream_index,
            "sample_pts": binding.sample_pts,
            "timebase_num": binding.timebase.num,
            "timebase_den": binding.timebase.den,
            "coordinate_domain": binding.coordinate_domain,
            "artifact_sha256": binding.artifact_sha256,
            "relative_path": binding.relative_path,
            "mime_type": binding.mime_type,
            "width": binding.width,
            "height": binding.height,
            "configuration_digest": binding.configuration_digest,
        }],
    })
    binding_path = tmp_path / "p2-point-binding-manifest.json"
    binding_path.write_text(json.dumps(binding_payload, sort_keys=True), encoding="utf-8")
    binding_manifest = load_trusted_native_frame_binding_manifest(
        binding_path, allowed_root=tmp_path, expected_manifest_sha256=binding_sha,
    )

    def visual_tool(*, metadata_only=False):
        disclosure = ServerDisclosureContext(
            scope=(DisclosureScope.METADATA_ONLY if metadata_only else DisclosureScope.SYNTHETIC_LOCAL_TEST_CLIENT),
            authorized_synthetic_only=not metadata_only,
            authorized_generation_ids=frozenset({identity["generation_id"]}),
            authorized_artifact_root=None if metadata_only else artifact_root,
        )
        loaded = LoadedServerVisualRagContext(
            index_context=index_context, disclosure=disclosure,
            artifact_root=artifact_root, binding_manifests=(binding_manifest,),
        )
        return build_visual_evidence_tool(loaded, session_history=serving.session_history)

    return fx, serving, result, identity, artifact_root, image_bytes, artifact_sha, visual_tool


def test_s99_01_normal_trusted_startup_exercises_p2_on_cli_mcp_and_bridge(
    tmp_path: Path, monkeypatch, capsys,
):
    from vip_fvs import bridge, cli, mcp_server
    import mcp.types as types

    from tests.vip_fvs.integration.test_p4_ruling_096_coexistence import (
        _prepare_default_fake_hybrid_startup,
        _with_isolated_image_binding,
    )

    base, base_manifest, base_hybrid = _prepare_default_fake_hybrid_startup(tmp_path / "base")
    image_fx, image_manifest, image_hybrid, image_config, _snapshot = _prepare_normal_startup_files(
        tmp_path / "image",
    )
    _with_isolated_image_binding(image_config, image_fx, image_manifest, image_hybrid)
    monkeypatch.setenv(
        "VIP_FVS_IMAGE_REFERENCE_STARTUP_JSON",
        str(_cli_startup(image_fx, image_manifest, image_hybrid, image_config, tmp_path / "cli-startup.json")),
    )
    assert cli.main([
        "query-multi", "--manifest", str(base_manifest), "--query", "arabesque",
        "--index-root", str(base.index_root), "--top-k", "1", "--fake-embedder",
    ]) == 0
    cli_p1 = json.loads(capsys.readouterr().out)
    assert cli_p1["operation"] == "query-multi"
    assert cli_p1["candidates"]
    assert cli_p1["candidates"][0]["revision_id"] == base.manifest.entries[0].revision_id

    assert cli.main(["search-by-image", "--reference-id", "reference-image-1", "--top-k", "1"]) == 0
    cli_result = json.loads(capsys.readouterr().out)

    mcp_args = _startup_args(base, base_manifest, base_hybrid, image_config)
    mcp_args.expected_attestation_sha256 = None
    mcp = mcp_server._build_server(mcp_args)
    mcp_result = asyncio.run(mcp._request_handlers["tools/call"].handler(
        None, types.CallToolRequestParams(
            name="search_by_image", arguments={"reference_id": "reference-image-1", "top_k": 1},
        ),
    ))
    assert not mcp_result.is_error
    mcp_payload = json.loads(mcp_result.content[0].text)
    mcp_p1 = asyncio.run(mcp._request_handlers["tools/call"].handler(
        None, types.CallToolRequestParams(name="search", arguments={"query": "arabesque"}),
    ))
    assert not mcp_p1.is_error
    assert json.loads(mcp_p1.content[0].text)["status"] in {"OK", "COMPLETE"}

    bridge_args = _startup_args(base, base_manifest, base_hybrid, image_config)
    bridge_args.expected_attestation_sha256 = None
    Path(bridge_args.collections_db).touch()
    br = bridge._build_server(bridge_args)
    try:
        bridge_p1 = json.loads(br.handle_line(json.dumps({
            "protocol_version": 1, "request_id": "s99-01-p1", "operation": "search",
            "arguments": {"query": "arabesque"},
        }).encode()))
        bridge_payload = json.loads(br.handle_line(json.dumps({
            "protocol_version": 1, "request_id": "s99-01",
            "operation": "search_by_image",
            "arguments": {"reference_id": "reference-image-1", "top_k": 1},
        }).encode()))["result"]
    finally:
        br.close()

    assert [x["status"] for x in (cli_result, mcp_payload, bridge_payload)] == ["OK"] * 3
    assert bridge_p1["status"] == "OK"
    assert bridge_p1["result"]["status"] in {"OK", "COMPLETE"}
    assert cli_result["hits"][0]["row_id"] == mcp_payload["hits"][0]["row_id"] == bridge_payload["hits"][0]["row_id"] == 0


def test_s99_02_independent_cli_mcp_bridge_responses_reconcile_canonical_fields(
    tmp_path: Path, monkeypatch, capsys,
):
    from vip_fvs import bridge, cli, mcp_server
    import mcp.types as types

    fx, manifest, hybrid, image_config, _snapshot = _prepare_normal_startup_files(tmp_path)
    monkeypatch.setenv(
        "VIP_FVS_IMAGE_REFERENCE_STARTUP_JSON",
        str(_cli_startup(fx, manifest, hybrid, image_config, tmp_path / "cli-startup.json")),
    )
    assert cli.main(["search-by-image", "--reference-id", "reference-image-1", "--top-k", "2"]) == 0
    cli_result = json.loads(capsys.readouterr().out)

    mcp = mcp_server._build_server(_startup_args(fx, manifest, hybrid, image_config))
    mcp_call = asyncio.run(mcp._request_handlers["tools/call"].handler(
        None, types.CallToolRequestParams(
            name="search_by_image", arguments={"reference_id": "reference-image-1", "top_k": 2},
        ),
    ))
    assert not mcp_call.is_error
    mcp_result = json.loads(mcp_call.content[0].text)

    args = _startup_args(fx, manifest, hybrid, image_config)
    Path(args.collections_db).touch()
    br = bridge._build_server(args)
    try:
        bridge_result = json.loads(br.handle_line(json.dumps({
            "protocol_version": 1, "request_id": "s99-02", "operation": "search_by_image",
            "arguments": {"reference_id": "reference-image-1", "top_k": 2},
        }).encode()))["result"]
    finally:
        br.close()

    assert _canonical(cli_result) == _canonical(mcp_result) == _canonical(bridge_result)
    assert cli_result["reference"]["media_sha256"] == fx["image_sha"]
    assert all(hit["candidate_source_sha256"] == fx["candidate_sha"] for hit in cli_result["hits"])


def test_s99_05_session_history_states_remain_distinct(tmp_path: Path):
    _fx, serving, _result, identity, _root, _raw, _sha, visual_tool = _p2_visual_fixture(tmp_path)
    candidates = [identity]

    retained_row = serving.session_history[identity["point_key"]]
    serving.session_history.clear()
    unseen = visual_tool()(candidates=candidates)
    assert unseen["bundle"]["items"][0]["retrieval_evidence"]["retrieval_history_status"] == "NOT_OBSERVED"
    serving.session_history[identity["point_key"]] = retained_row
    matched = visual_tool()(candidates=candidates)
    assert matched["bundle"]["items"][0]["retrieval_evidence"]["evidence_class"] == "MATCHED"
    from vip_fvs.mcp_tools import _store_session_retrieval_history
    serving.session_history.clear()
    _store_session_retrieval_history(
        serving.session_history, identity["point_key"], {"original_query": None},
    )
    _store_session_retrieval_history(
        serving.session_history, identity["point_key"], {"original_query": "conflicting query"},
    )
    ambiguous = visual_tool()(candidates=candidates)
    assert ambiguous["bundle"]["items"][0]["retrieval_evidence"]["retrieval_history_status"] == "AMBIGUOUS"


def test_s99_03_returned_point_identity_enters_canonical_visual_inspection(tmp_path: Path):
    _fx, _serving, result, identity, _root, image_bytes, sha, visual_tool = _p2_visual_fixture(tmp_path)
    inspected = visual_tool()(candidates=[identity], include_images=True)
    assert inspected["status"] == "OK"
    item = inspected["bundle"]["items"][0]
    assert item["candidate_existence"]["evidence_class"] == "MEASURED"
    assert item["retrieval_evidence"]["evidence_class"] == "MATCHED"
    assert item["candidate_id"] == identity["point_key"]
    assert item["grounding_constraints"]["visual_inspection_status"] == "NOT_OBSERVED"
    assert item["grounding_constraints"]["can_claim_visual_content_without_inspection"] is False
    assert inspected["images"][0]["artifact_sha256"] == sha
    import base64
    assert hashlib.sha256(base64.b64decode(inspected["images"][0]["data_base64"])).digest() == hashlib.sha256(image_bytes).digest()
    assert result["hits"][0]["candidate_identity"] == identity


def test_s99_04_synthetic_disclosure_digest_and_metadata_only_redaction(tmp_path: Path):
    _fx, _serving, _result, identity, _root, _raw, sha, visual_tool = _p2_visual_fixture(tmp_path)
    authorized = visual_tool()(candidates=[identity], include_images=True)
    assert authorized["images"][0]["artifact_sha256"] == sha
    metadata_only = visual_tool(metadata_only=True)(candidates=[identity], include_images=True)
    assert metadata_only["images"] == []
    artifact = metadata_only["bundle"]["items"][0]["visual_artifacts"][0]
    assert artifact["availability"] == "REDACTED"


def test_s99_06_symlink_refusal_is_specific_and_precedes_reference_encoder(tmp_path: Path):
    from tests.vip_fvs.integration.test_reference_interfaces import _serving_context
    from tests.vip_fvs.unit.test_image_reference_retrieval import _persisted_fixture
    from vip_fvs.mcp_tools import build_search_by_image_tool

    fx = _persisted_fixture(tmp_path)
    entry = fx["registry"].entries["reference-image-1"]
    bound_root = fx["registry"].allowed_roots[entry.root_id]
    (bound_root / entry.relative_path).unlink()
    (bound_root / entry.relative_path).symlink_to(fx["candidate_path"])
    with pytest.raises(ValueError, match="VISUAL_EVIDENCE_SYMLINK_REFUSED"):
        build_search_by_image_tool(_serving_context(fx))(
            reference_id="reference-image-1", top_k=1,
        )
    assert fx["encoder_calls"] == []

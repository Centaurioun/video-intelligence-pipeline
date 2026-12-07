"""Task 100A: ordinary server startup must bind retrieval and inspection generations."""
from __future__ import annotations

import argparse
import base64
import hashlib
import asyncio
import json
import os
import pytest
from dataclasses import asdict, replace
from pathlib import Path
import sys

from tests.vip_fvs.integration.test_p4_ruling_095_regressions import (
    _prepare_normal_startup_files,
)


def _visual_config(tmp_path: Path, fx, manifest_path: Path, snapshot) -> Path:
    import hashlib
    from tests.vip_fvs.unit.test_visual_rag_evidence import _png_bytes
    from vip_fvs.visual_rag_contracts import (
        NativePtsFrameBinding, RationalTimebase, build_signed_binding_manifest_payload,
    )
    from vip_fvs.multi_source_index import _manifest_binding, _persist_manifest_binding
    from vip_fvs.source_adapter import load_multi_source_manifest

    manifest = load_multi_source_manifest(manifest_path)
    _persist_manifest_binding(
        fx["index_root"],
        _manifest_binding(manifest, fx["spec"].generation_id, fx["spec"].space_id),
    )
    artifact_root = tmp_path / "visual-artifacts"
    artifact_root.mkdir()
    image_bytes = _png_bytes((35, 120, 210), (16, 16))
    artifact_sha = hashlib.sha256(image_bytes).hexdigest()
    (artifact_root / "point.png").write_bytes(image_bytes)
    record = snapshot.records[0]
    binding = NativePtsFrameBinding(
        binding_id="100a-point-binding", source_revision_id=record.source_revision_id,
        source_sha256=record.source_digest, stream_index=record.selected_stream_index,
        sample_pts=record.source_sample_pts,
        timebase=RationalTimebase(record.source_timebase_num, record.source_timebase_den),
        coordinate_domain="SYNTHETIC_PTS", artifact_sha256=artifact_sha,
        relative_path="point.png", mime_type="image/png", width=16, height=16,
        configuration_digest="a" * 64,
    )
    binding_payload, binding_sha = build_signed_binding_manifest_payload({
        "schema_id": "vip07.native-pts-frame-binding-manifest.v1",
        "generation_id": fx["spec"].generation_id,
        "source_revision_id": binding.source_revision_id,
        "source_sha256": binding.source_sha256,
        "coordinate_domain": "SYNTHETIC_PTS",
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
    binding_path = tmp_path / "native-pts-bindings.json"
    binding_path.write_text(json.dumps(binding_payload, sort_keys=True), encoding="utf-8")
    cfg = {
        "disclosure": {
            "scope": "SYNTHETIC_LOCAL_TEST_CLIENT", "authorized_synthetic_only": True,
            "authorized_generation_ids": [fx["spec"].generation_id],
            "authorized_artifact_root": str(artifact_root),
        },
        "artifact_root": str(artifact_root),
        "binding_manifests": [{
            "path": str(binding_path), "expected_sha256": binding_sha,
            "allowed_root": str(tmp_path),
        }],
        "point_index": {
            "index_root": str(fx["index_root"]),
            "manifest_path": str(manifest_path),
            "snapshot_path": str(tmp_path / "snapshot.json"),
            "expected_snapshot_sha256": snapshot.snapshot_digest,
            "semantic_space": asdict(fx["spec"].space),
            "generation_schema_version": 2,
            "provenance_contract_version": 1,
            "expected_generation_id": fx["spec"].generation_id,
            "expected_attestation_sha256": fx["attestation_sha"],
            "runtime_identity": snapshot.scope.runtime_identity,
        },
        "trusted_coordinate_domain": "SYNTHETIC_PTS",
    }
    (tmp_path / "snapshot.json").write_text(json.dumps(asdict(snapshot)), encoding="utf-8")
    path = tmp_path / "visual-config.json"
    path.write_text(json.dumps(cfg, sort_keys=True), encoding="utf-8")
    return path


def _upgrade_fixture_manifest(fx, manifest_path: Path, hybrid_path: Path):
    from vip_fvs.point_metadata_snapshot import build_point_metadata_snapshot
    from vip_fvs.reels_contracts import MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    from vip_fvs.source_adapter import (
        MultiSourceManifest, _canonical_manifest_bytes, _manifest_body,
        load_multi_source_manifest, save_multi_source_manifest,
    )

    original = load_multi_source_manifest(manifest_path)
    entry = replace(
        original.entries[0], occurrence_id=fx["snapshot"].records[0].occurrence_id,
        occurrence_identity_state="VERIFIED",
    )
    entries = (entry,)
    digest = hashlib.sha256(_canonical_manifest_bytes(_manifest_body(
        entries, schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    ))).hexdigest()
    manifest = MultiSourceManifest(
        entries, digest, schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    )
    save_multi_source_manifest(manifest, manifest_path)
    snapshot = build_point_metadata_snapshot(
        fx["scope"], fx["snapshot"].records, manifest_digest=digest,
        expected_attestation_sha256=fx["attestation_sha"],
    )
    hybrid_path.write_text(json.dumps({
        "expected_snapshot_sha256": snapshot.snapshot_digest,
        "snapshot": asdict(snapshot),
    }, sort_keys=True), encoding="utf-8")
    return snapshot


def _assert_search_and_inspection(search_result: dict, inspected: dict, fx, snapshot, image_digest: str):
    import hashlib
    from tests.vip_fvs.unit.test_visual_rag_evidence import _png_bytes

    assert search_result["query_modality"] == "IMAGE_REFERENCE"
    assert search_result["reference"]["media_sha256"] == fx["image_sha"]
    hit = search_result["hits"][0]
    identity = hit["candidate_identity"]
    assert hit["dense_score"] == 1.0
    assert identity["source_sample_pts"] == snapshot.records[0].source_sample_pts
    assert identity["timebase_num"] == snapshot.records[0].source_timebase_num
    assert identity["timebase_den"] == snapshot.records[0].source_timebase_den
    assert identity["coordinate_domain"] == "SYNTHETIC_PTS"
    assert "query_text" not in search_result and "query_text" not in identity
    bundle = inspected.get("bundle", inspected)
    item = bundle["items"][0]
    assert item["retrieval_evidence"]["query_modality"] == "IMAGE_REFERENCE"
    assert item["retrieval_evidence"]["rrf_score"] is None
    assert item["retrieval_evidence"]["dense_score"] == 1.0
    assert item["retrieval_evidence"]["original_query"] is None
    assert item["retrieval_evidence"]["reference_id"] == search_result["reference"]["reference_id"]
    assert item["retrieval_evidence"]["query_media_sha256"] == search_result["reference"]["media_sha256"]
    assert image_digest == hashlib.sha256(_png_bytes((35, 120, 210), (16, 16))).hexdigest()


def _args(fx, manifest_path: Path, hybrid_path: Path, image_config: Path,
          visual_config: Path, *, collections: Path) -> argparse.Namespace:
    return argparse.Namespace(
        manifest=str(manifest_path), index_root=str(fx["index_root"]),
        fake_embedder=True, model_profile_json=None, source_manifest_json=[],
        real_eg2_model_root=None, real_eg2_receipt_json=None,
        expected_real_eg2_receipt_sha256=None,
        image_reference_config_json=str(image_config),
        hybrid_config_json=str(hybrid_path), visual_rag_config_json=str(visual_config),
        expected_attestation_sha256=fx["attestation_sha"],
        attribute_verified_occurrences=False, video_config_json=None,
        collections_db=str(collections), source_playback_policy=None,
        preview_cache_root=None, allowed_inventory_root=None,
        synthetic_recovery_config=None,
    )


def test_100a_ordinary_mcp_image_candidate_is_inspectable_in_same_session(tmp_path: Path):
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    fx, manifest, hybrid, image_config, _snapshot = _prepare_normal_startup_files(tmp_path)
    snapshot = _upgrade_fixture_manifest(fx, manifest, hybrid)
    visual_config = _visual_config(tmp_path, fx, manifest, snapshot)
    env = os.environ.copy()
    env.pop("VIP_FVS_TRUST_CONFIG", None)
    env.pop("VIP_FVS_ACTIVATION_SLOT", None)
    repo_root = Path(__file__).resolve().parents[3]
    server_params = StdioServerParameters(
        command=sys.executable,
        args=[
            "-m", "vip_fvs.mcp_server", "--manifest", str(manifest),
            "--index-root", str(fx["index_root"]), "--fake-embedder",
            "--hybrid-config-json", str(hybrid),
            "--image-reference-config-json", str(image_config),
            "--visual-rag-config-json", str(visual_config),
            "--expected-attestation-sha256", fx["attestation_sha"],
        ],
        cwd=str(repo_root), env=env,
    )

    async def _run_transport_session():
        async with stdio_client(server_params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                search = await session.call_tool(
                    "search_by_image", {"reference_id": "reference-image-1", "top_k": 1},
                )
                assert not search.is_error
                result = json.loads(search.content[0].text)
                candidate = result["hits"][0]["candidate_identity"]
                inspect = await session.call_tool(
                    "inspect_visual_evidence",
                    {"candidates": [candidate], "include_images": True},
                )
                assert not inspect.is_error
                observed = json.loads(inspect.content[0].text)
                assert observed["status"] == "OK", observed
                assert len(inspect.content) == 2 and inspect.content[1].type == "image"
                image_digest = hashlib.sha256(base64.b64decode(inspect.content[1].data)).hexdigest()
                _assert_search_and_inspection(result, observed, fx, snapshot, image_digest)

    asyncio.run(_run_transport_session())


def test_100a_ordinary_bridge_image_candidate_is_inspectable_in_same_session(tmp_path: Path):
    from vip_fvs.bridge import _build_server

    fx, manifest, hybrid, image_config, _snapshot = _prepare_normal_startup_files(tmp_path)
    snapshot = _upgrade_fixture_manifest(fx, manifest, hybrid)
    visual_config = _visual_config(tmp_path, fx, manifest, snapshot)
    collections = fx["index_root"] / "bridge-collections.sqlite3"
    collections.touch()
    server = _build_server(_args(
        fx, manifest, hybrid, image_config, visual_config, collections=collections,
    ))
    try:
        search = json.loads(server.handle_line(json.dumps({
            "protocol_version": 1, "request_id": "100a-search", "operation": "search_by_image",
            "arguments": {"reference_id": "reference-image-1", "top_k": 1},
        }).encode()))["result"]
        candidate = search["hits"][0]["candidate_identity"]
        inspected = json.loads(server.handle_line(json.dumps({
            "protocol_version": 1, "request_id": "100a-inspect", "operation": "inspect_visual_evidence",
            "arguments": {"candidates": [candidate], "include_images": True},
        }).encode()))["result"]
        assert inspected["status"] == "OK", inspected
        assert len(inspected["images"]) == 1
        image = inspected["images"][0]
        image_bytes = base64.b64decode(image["data_base64"])
        image_digest = hashlib.sha256(image_bytes).hexdigest()
        assert image_digest == image["artifact_sha256"]
        _assert_search_and_inspection(
            search, inspected, fx, snapshot, image_digest,
        )
    finally:
        server.close()


def test_100a_visual_startup_preserves_schema_v1_default(tmp_path: Path):
    from vip_fvs.visual_rag_evidence import load_server_visual_rag_context
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine

    fx, manifest, _hybrid, _image_config, snapshot = _prepare_normal_startup_files(tmp_path)
    snapshot_path = tmp_path / "legacy-snapshot.json"
    snapshot_path.write_text(json.dumps(asdict(snapshot)), encoding="utf-8")
    legacy = tmp_path / "legacy-visual-config.json"
    legacy.write_text(json.dumps({
        "disclosure": {"scope": "METADATA_ONLY"},
        "point_index": {
            "index_root": str(fx["index_root"]), "manifest_path": str(manifest),
                "snapshot_path": str(snapshot_path),
                "expected_snapshot_sha256": snapshot.snapshot_digest,
            "semantic_space": asdict(fx["spec"].space),
            "runtime_identity": fx["scope"].runtime_identity,
        },
    }), encoding="utf-8")
    loaded = load_server_visual_rag_context(legacy)
    expected = PersistentLocalSemanticIndexEngine().build_generation_spec(fx["spec"].space)
    assert loaded.index_context.point_generation_spec.schema_version == 1
    assert loaded.index_context.point_generation_spec.generation_id == expected.generation_id


@pytest.mark.parametrize("mutation", ["missing_provenance", "missing_generation", "incorrect_generation_id"])
def test_100a_schema_v2_visual_startup_requires_explicit_trusted_commitments(tmp_path: Path, mutation: str):
    from vip_fvs.visual_rag_evidence import load_server_visual_rag_context

    fx, manifest, _hybrid, _image_config, snapshot = _prepare_normal_startup_files(tmp_path)
    config_path = _visual_config(tmp_path, fx, manifest, snapshot)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if mutation == "missing_provenance":
        del config["point_index"]["provenance_contract_version"]
    elif mutation == "missing_generation":
        del config["point_index"]["expected_generation_id"]
    else:
        config["point_index"]["expected_generation_id"] = "0" * 64
    config_path.write_text(json.dumps(config, sort_keys=True), encoding="utf-8")
    with pytest.raises(ValueError, match="VISUAL_RAG_CONFIG_INVALID"):
        load_server_visual_rag_context(config_path)

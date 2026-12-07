"""Focused startup-isolation and coexistence regressions for Ruling 096A."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.vip_fvs.integration.test_p4_ruling_095_regressions import (
    _prepare_normal_startup_files,
)


def _bridge_args(fx, manifest_path, hybrid_path, image_config):
    collections_path = fx["index_root"] / "collections.sqlite3"
    collections_path.touch()
    return argparse.Namespace(
        manifest=str(manifest_path), index_root=str(fx["index_root"]),
        fake_embedder=True, model_profile_json=None, source_manifest_json=[],
        real_eg2_model_root=None, real_eg2_receipt_json=None,
        expected_real_eg2_receipt_sha256=None,
        image_reference_config_json=str(image_config),
        hybrid_config_json=str(hybrid_path), video_config_json=None,
        visual_rag_config_json=None, expected_attestation_sha256=fx["attestation_sha"],
        attribute_verified_occurrences=False, collections_db=str(collections_path),
        source_playback_policy=None, preview_cache_root=None,
        allowed_inventory_root=None, synthetic_recovery_config=None,
    )


def _mcp_args(fx, manifest_path, hybrid_path, image_config):
    return argparse.Namespace(
        manifest=str(manifest_path), index_root=str(fx["index_root"]),
        fake_embedder=True, model_profile_json=None, source_manifest_json=[],
        real_eg2_model_root=None, real_eg2_receipt_json=None,
        expected_real_eg2_receipt_sha256=None,
        image_reference_config_json=str(image_config),
        hybrid_config_json=str(hybrid_path),
        expected_attestation_sha256=fx["attestation_sha"],
        attribute_verified_occurrences=False,
        video_config_json=None, visual_rag_config_json=None,
    )


def _prepare_default_fake_hybrid_startup(tmp_path: Path):
    tmp_path.mkdir(parents=True, exist_ok=True)
    import numpy as np
    from persistent_local_index.storage import (
        PersistedSample,
        append_source_segment,
        connect_db,
        open_or_create_generation,
    )
    from vip_fvs.cli import _fake_runtime
    from vip_fvs.lexical_sidecar import LexicalScope
    from vip_fvs.multi_source_index import _manifest_binding, _persist_manifest_binding
    from vip_fvs.point_metadata_snapshot import build_point_metadata_snapshot
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
    from vip_fvs.reels_contracts import MULTI_SOURCE_MANIFEST_V1_1_SCHEMA
    from vip_fvs.source_adapter import (
        MultiSourceManifest,
        _canonical_manifest_bytes,
        _manifest_body,
        save_multi_source_manifest,
    )
    from tests.vip_fvs.integration.test_hybrid_product_serving import _persist_three_point_fixture

    fixture_context, _scope, fixture_snapshot, _db = _persist_three_point_fixture(tmp_path)
    root = tmp_path / "default-fake-index"
    original_manifest = fixture_context.manifest
    manifest_body = _manifest_body(
        original_manifest.entries, schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    )
    manifest_digest = hashlib.sha256(_canonical_manifest_bytes(manifest_body)).hexdigest()
    manifest = MultiSourceManifest(
        original_manifest.entries, manifest_digest,
        schema_version=MULTI_SOURCE_MANIFEST_V1_1_SCHEMA,
    )
    entry = manifest.entries[0]
    runtime = _fake_runtime()
    engine = PersistentLocalSemanticIndexEngine()
    spec = engine.build_generation_spec(runtime.semantic_space)
    paths = open_or_create_generation(root, spec)
    text_vectors = runtime.text_embedder(["arabesque"] * len(fixture_snapshot.records))
    thumbnail = tmp_path / "base-thumb.png"
    thumbnail.write_bytes(b"synthetic-thumbnail")
    samples = [
        PersistedSample(
            pts=record.source_sample_pts,
            timebase_num=record.source_timebase_num,
            timebase_den=record.source_timebase_den,
            pts_time=record.source_sample_pts * record.source_timebase_num / record.source_timebase_den,
            timestamp_human=f"pts-{record.source_sample_pts}",
            thumbnail_stage_path=thumbnail,
        )
        for record in fixture_snapshot.records
    ]
    conn = connect_db(paths)
    try:
        append_source_segment(
            paths, conn,
            source_sha256=entry.source_sha256,
            source_metadata={
                "source_revision": entry.revision_id,
                "size_bytes": entry.source_path.stat().st_size,
                "codec": "synthetic", "width": 64, "height": 64,
                "stream_index": entry.selected_stream_index,
                "timebase_num": 1, "timebase_den": 1000,
                "duration_seconds": 3.0,
            },
            samples=samples,
            normalized_vectors=np.asarray(text_vectors, dtype=np.float32),
            expected_dim=runtime.semantic_space.embedding_dim,
            stream_index=entry.selected_stream_index,
        )
        conn.execute(
            "INSERT INTO source_locations (path, source_sha256, last_observed_size, "
            "last_observed_mtime_ns, last_observed_at) VALUES (?, ?, ?, ?, ?)",
            (str(entry.source_path), entry.source_sha256, entry.source_path.stat().st_size,
             entry.source_path.stat().st_mtime_ns, "2026-12-07T00:00:00Z"),
        )
        conn.commit()
    finally:
        conn.close()
    _persist_manifest_binding(root, _manifest_binding(manifest, spec.generation_id, spec.space_id))

    scope = LexicalScope(
        generation_id=spec.generation_id,
        revision_id=entry.revision_id,
        representation="POINT",
        semantic_space_id=spec.space_id,
        runtime_identity=runtime.runtime_identity,
    )
    snapshot = build_point_metadata_snapshot(
        scope, fixture_snapshot.records, manifest_digest=manifest.manifest_digest,
    )
    manifest_path = tmp_path / "base-manifest.json"
    save_multi_source_manifest(manifest, manifest_path)
    hybrid_path = tmp_path / "base-hybrid.json"
    hybrid_path.write_text(json.dumps({
        "expected_snapshot_sha256": snapshot.snapshot_digest,
        "snapshot": asdict(snapshot),
    }, sort_keys=True), encoding="utf-8")
    return SimpleNamespace(
        index_root=root,
        manifest=manifest,
        runtime=runtime,
        semantic_space=runtime.semantic_space,
        engine=engine,
        snapshot=snapshot,
    ), manifest_path, hybrid_path


def _with_isolated_image_binding(image_config: Path, fx, manifest_path, hybrid_path) -> Path:
    raw = json.loads(image_config.read_text(encoding="utf-8"))
    raw["schema_id"] = "vip07.image-reference-serving-config.v2"
    raw["serving_context"] = {
        "manifest_path": str(manifest_path),
        "index_root": str(fx["index_root"]),
        "hybrid_config_path": str(hybrid_path),
        "expected_attestation_sha256": fx["attestation_sha"],
    }
    image_config.write_text(json.dumps(raw, sort_keys=True), encoding="utf-8")
    return image_config


def _mcp_call(server, name: str, arguments: dict[str, object]):
    import asyncio
    import json
    import mcp.types as types

    result = asyncio.run(server._request_handlers["tools/call"].handler(
        None, types.CallToolRequestParams(name=name, arguments=arguments),
    ))
    return result.is_error, json.loads(result.content[0].text)


@pytest.mark.parametrize("surface", ["mcp", "bridge"])
@pytest.mark.parametrize("enabled", [False, True])
def test_096a_image_registry_does_not_replace_discovery_runtime(
    tmp_path: Path, surface: str, enabled: bool,
):
    from vip_fvs.local_semantic import CheckedLocalSemanticRuntime

    fx, manifest_path, hybrid_path, image_config, _snapshot = _prepare_normal_startup_files(tmp_path)
    raw = json.loads(image_config.read_text(encoding="utf-8"))
    raw["enabled"] = enabled
    image_config.write_text(json.dumps(raw, sort_keys=True), encoding="utf-8")

    if surface == "bridge":
        from vip_fvs.bridge import _build_server
        server = _build_server(_bridge_args(fx, manifest_path, hybrid_path, image_config))
        runtime = server._context.runtime
        image_handler_enabled = server._search_by_image is not None
    else:
        from vip_fvs.mcp_server import _build_server
        import asyncio
        import mcp.types as types
        server = _build_server(_mcp_args(fx, manifest_path, hybrid_path, image_config))
        runtime = None
        listed = asyncio.run(server._request_handlers["tools/list"].handler(
            None, types.PaginatedRequestParams(),
        ))
        image_handler_enabled = "search_by_image" in {tool.name for tool in listed.tools}
    try:
        if surface == "bridge":
            assert type(runtime) is CheckedLocalSemanticRuntime
            assert runtime.fake is True
        else:
            assert runtime is None
        assert image_handler_enabled is enabled
    finally:
        if surface == "bridge":
            server.close()


@pytest.mark.parametrize("surface", ["mcp", "bridge"])
def test_096b_disabled_image_configuration_never_resolves_image_runtime(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
    surface: str,
):
    from vip_fvs import trusted_discovery_context

    fx, manifest_path, hybrid_path, image_config, _snapshot = _prepare_normal_startup_files(tmp_path)
    raw = json.loads(image_config.read_text(encoding="utf-8"))
    raw["enabled"] = False
    image_config.write_text(json.dumps(raw, sort_keys=True), encoding="utf-8")

    def forbidden_resolver():
        raise AssertionError("disabled image route resolved its runtime")

    monkeypatch.setattr(
        trusted_discovery_context, "resolve_synthetic_image_reference_runtime", forbidden_resolver,
    )
    if surface == "bridge":
        from vip_fvs.bridge import _build_server
        server = _build_server(_bridge_args(fx, manifest_path, hybrid_path, image_config))
        try:
            assert server._search_by_image is None
        finally:
            server.close()
    else:
        from vip_fvs.mcp_server import _build_server
        import asyncio
        import mcp.types as types
        server = _build_server(_mcp_args(fx, manifest_path, hybrid_path, image_config))
        listed = asyncio.run(server._request_handlers["tools/list"].handler(
            None, types.PaginatedRequestParams(),
        ))
        assert "search_by_image" not in {tool.name for tool in listed.tools}


def test_096c_enabled_image_config_loads_its_independent_trusted_context(
    tmp_path: Path,
):
    from vip_fvs.bridge import _build_server
    from vip_fvs.local_semantic import CheckedLocalSemanticRuntime, CheckedRealEG2Runtime

    fx, manifest_path, hybrid_path, image_config, _snapshot = _prepare_normal_startup_files(tmp_path)
    _with_isolated_image_binding(image_config, fx, manifest_path, hybrid_path)

    server = _build_server(_bridge_args(fx, manifest_path, hybrid_path, image_config))
    try:
        assert type(server._context.runtime) is CheckedLocalSemanticRuntime
        assert server._search_by_image is not None
        # The image handler's captured context must be checked by its successful P2 query;
        # the shared context remains the ordinary fake POINT runtime.
        assert not isinstance(server._context.runtime, CheckedRealEG2Runtime)
    finally:
        server.close()


@pytest.mark.parametrize("surface", ["mcp", "bridge"])
def test_096d_normal_server_coexists_text_hybrid_and_image_search(
    tmp_path: Path, surface: str,
):
    from vip_fvs.cli import _fake_runtime
    from vip_fvs.local_semantic import CheckedLocalSemanticRuntime

    base, base_manifest, base_hybrid = _prepare_default_fake_hybrid_startup(tmp_path / "base")
    image_fx, image_manifest, image_hybrid, image_config, _snapshot = _prepare_normal_startup_files(
        tmp_path / "image",
    )
    _with_isolated_image_binding(image_config, image_fx, image_manifest, image_hybrid)

    if surface == "mcp":
        from vip_fvs.mcp_server import _build_server

        args = argparse.Namespace(
            manifest=str(base_manifest), index_root=str(base.index_root),
            fake_embedder=True, model_profile_json=None, source_manifest_json=[],
            real_eg2_model_root=None, real_eg2_receipt_json=None,
            expected_real_eg2_receipt_sha256=None,
            image_reference_config_json=str(image_config),
            hybrid_config_json=str(base_hybrid), expected_attestation_sha256=None,
            attribute_verified_occurrences=True,
            video_config_json=None, visual_rag_config_json=None,
        )
        server = _build_server(args)
        is_error, text_result = _mcp_call(server, "search", {"query": "arabesque"})
        assert not is_error and text_result["status"] in {"OK", "COMPLETE"}
        assert text_result["candidates"][0]["occurrence_identity_state"] == "VERIFIED", text_result["candidates"][0]
        assert text_result["candidates"][0]["stream_attribution_state"] == "VERIFIED", text_result["candidates"][0]
        is_error, hybrid_result = _mcp_call(server, "search_hybrid", {"query": "arabesque"})
        assert not is_error and hybrid_result["status"] in {"HYBRID", "DENSE_ONLY"}, (text_result, hybrid_result)
        is_error, image_result = _mcp_call(
            server, "search_by_image", {"reference_id": "reference-image-1", "top_k": 2},
        )
        assert not is_error and image_result["status"] == "OK"
        for name in ("search", "search_hybrid"):
            is_error, result = _mcp_call(server, name, {"query": "arabesque"})
            assert not is_error and result["status"] in {"OK", "COMPLETE", "HYBRID", "DENSE_ONLY"}
    else:
        from vip_fvs.bridge import _build_server

        collections_path = base.index_root / "collections.sqlite3"
        collections_path.touch()
        args = argparse.Namespace(
            manifest=str(base_manifest), index_root=str(base.index_root),
            fake_embedder=True, model_profile_json=None, source_manifest_json=[],
            real_eg2_model_root=None, real_eg2_receipt_json=None,
            expected_real_eg2_receipt_sha256=None,
            image_reference_config_json=str(image_config),
            hybrid_config_json=str(base_hybrid), video_config_json=None,
            visual_rag_config_json=None, expected_attestation_sha256=None,
            attribute_verified_occurrences=True, collections_db=str(collections_path),
            source_playback_policy=None, preview_cache_root=None,
            allowed_inventory_root=None, synthetic_recovery_config=None,
        )
        server = _build_server(args)
        assert type(server._context.runtime) is CheckedLocalSemanticRuntime
        assert server._context.runtime.semantic_space == _fake_runtime().semantic_space
        operations = (
            ("search", {"query": "arabesque"}, {"OK", "COMPLETE"}),
            ("search_hybrid", {"query": "arabesque"}, {"HYBRID", "DENSE_ONLY"}),
            ("search_by_image", {"reference_id": "reference-image-1", "top_k": 2}, {"OK"}),
        )
        for operation, arguments, expected in operations:
            response = json.loads(server.handle_line(json.dumps({
                "protocol_version": 1,
                "request_id": f"coexist-{operation}",
                "operation": operation,
                "arguments": arguments,
            }).encode()))
            assert response["result"]["status"] in expected, response["result"]
        for operation, arguments, expected in operations[:2]:
            response = json.loads(server.handle_line(json.dumps({
                "protocol_version": 1,
                "request_id": f"coexist-after-image-{operation}",
                "operation": operation,
                "arguments": arguments,
            }).encode()))
            assert response["result"]["status"] in expected, response["result"]
        server.close()


def test_096e_malformed_isolated_binding_refuses_enabled_image_route(tmp_path: Path):
    from vip_fvs.bridge import _build_server

    fx, manifest_path, hybrid_path, image_config, _snapshot = _prepare_normal_startup_files(tmp_path)
    _with_isolated_image_binding(image_config, fx, manifest_path, hybrid_path)
    raw = json.loads(image_config.read_text(encoding="utf-8"))
    raw["serving_context"]["expected_attestation_sha256"] = "invalid"
    image_config.write_text(json.dumps(raw, sort_keys=True), encoding="utf-8")

    with pytest.raises(ValueError, match="IMAGE_REFERENCE_SERVING_CONTEXT_INVALID"):
        _build_server(_bridge_args(fx, manifest_path, hybrid_path, image_config))

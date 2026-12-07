"""Focused regressions for the P4 corrective ruling 095.1.

This module is additive. The accepted P1, P2 and P4 frozen acceptance blobs are
not modified here.
"""
from __future__ import annotations

from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.vip_fvs.unit.test_image_reference_retrieval import _persisted_fixture


def _serving_context(fx, manifest):
    from vip_fvs.local_semantic import semantic_space_for_real_eg2_profile
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine

    return SimpleNamespace(
        index_root=fx["index_root"],
        manifest=manifest,
        runtime=fx["runtime"],
        semantic_space=semantic_space_for_real_eg2_profile(fx["runtime"].profile),
        engine=PersistentLocalSemanticIndexEngine(),
        expected_attestation_sha256=fx["attestation_sha"],
        point_metadata_snapshot=fx["snapshot"],
        expected_point_snapshot_sha256=fx["snapshot_sha"],
        active_generation_spec=fx["spec"],
    )


def _write_image_config(fx, path: Path) -> Path:
    from vip_fvs.reference_admission import compute_registry_snapshot_sha256

    registry = fx["registry"]
    entry = registry.entries["reference-image-1"]
    path.write_text(json.dumps({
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
    }, sort_keys=True), encoding="utf-8")
    return path


def _prepare_normal_startup_files(tmp_path: Path):
    from vip_fvs.source_adapter import (
        load_multi_source_manifest,
    )

    fx = _persisted_fixture(tmp_path / "p2-index")
    manifest_path = _write_manifest_for_fixture(fx, tmp_path / "manifest.json")
    trusted_manifest = load_multi_source_manifest(manifest_path)
    from vip_fvs.point_metadata_snapshot import build_point_metadata_snapshot
    snapshot = build_point_metadata_snapshot(
        fx["scope"],
        fx["snapshot"].records,
        manifest_digest=trusted_manifest.manifest_digest,
        expected_attestation_sha256=fx["attestation_sha"],
    )
    hybrid_path = tmp_path / "hybrid.json"
    hybrid_path.write_text(json.dumps({
        "expected_snapshot_sha256": snapshot.snapshot_digest,
        "snapshot": asdict(snapshot),
    }, sort_keys=True), encoding="utf-8")
    image_config = _write_image_config(fx, tmp_path / "image-config.json")
    return fx, manifest_path, hybrid_path, image_config, snapshot


def _write_manifest_for_fixture(fx, manifest_path: Path, *, revision_id: str | None = None) -> Path:
    from vip_fvs.source_adapter import (
        SourceManifestEntry,
        _canonical_manifest_bytes,
        _manifest_body,
        MultiSourceManifest,
        save_multi_source_manifest,
    )

    entry = SourceManifestEntry(
        revision_id=revision_id or fx["scope"].revision_id,
        content_id="synthetic-candidate-content",
        source_path=fx["candidate_path"],
        source_sha256=fx["candidate_sha"],
        selected_stream_index=2,
        selection_source="synthetic-fixture",
        inventory_digest=hashlib.sha256(b"synthetic inventory").hexdigest(),
        policy_decision_ref="synthetic-fixture-policy",
        custody_state="SYNTHETIC",
    )
    entries = (entry,)
    digest = hashlib.sha256(_canonical_manifest_bytes(_manifest_body(entries))).hexdigest()
    manifest = MultiSourceManifest(entries, digest)
    save_multi_source_manifest(manifest, manifest_path)
    return manifest_path


def test_095a_normal_runtime_resolver_binds_checked_image_test_double_and_schema_v2():
    from vip_fvs.cli import _product_runtime
    from vip_fvs.local_semantic import CheckedRealEG2Runtime
    from vip_fvs.trusted_discovery_context import synthetic_image_reference_generation_spec

    runtime, _ = _product_runtime(
        SimpleNamespace(
            fake_embedder=True, model_profile_json=None, model_root=None,
            model_identity=None, model_revision=None, weights_sha256=None,
            pilot_authorization=None, output_root=None,
            image_reference_mode=True,
        ),
        index_operation=False,
    )

    assert type(runtime) is CheckedRealEG2Runtime
    assert runtime.is_test_double is True
    assert callable(runtime.image_encoder)
    spec = synthetic_image_reference_generation_spec(runtime)
    assert spec.schema_version == 2


def test_095a_normal_cli_startup_consumes_persisted_image_index(tmp_path: Path, monkeypatch, capsys):
    from vip_fvs import cli

    fx, manifest_path, hybrid_path, image_config, _snapshot = _prepare_normal_startup_files(tmp_path)
    startup_path = tmp_path / "cli-startup.json"
    startup_path.write_text(json.dumps({
        "schema_id": "vip07.image-reference-cli-startup.v1",
        "enabled": True,
        "operational_domain": "SYNTHETIC_ONLY",
        "manifest_path": str(manifest_path),
        "index_root": str(fx["index_root"]),
        "expected_attestation_sha256": fx["attestation_sha"],
        "hybrid_config_path": str(hybrid_path),
        "image_reference_config_path": str(image_config),
        "model_profile_path": None,
    }, sort_keys=True), encoding="utf-8")
    monkeypatch.setenv("VIP_FVS_IMAGE_REFERENCE_STARTUP_JSON", str(startup_path))

    assert cli.main(["search-by-image", "--reference-id", "reference-image-1", "--top-k", "2"]) == 0
    output = json.loads(capsys.readouterr().out)
    assert output["status"] == "OK"
    assert output["runtime_mode"] == "synthetic-eg2-test-double"
    assert output["query_modality"] == "IMAGE_REFERENCE"


def test_095a_normal_mcp_startup_consumes_persisted_image_index(tmp_path: Path):
    import asyncio
    import argparse
    import mcp.types as types
    from vip_fvs.mcp_server import _build_server

    fx, manifest_path, hybrid_path, image_config, _snapshot = _prepare_normal_startup_files(tmp_path)
    args = argparse.Namespace(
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
    server = _build_server(args)

    result = asyncio.run(server._request_handlers["tools/call"].handler(
        None, types.CallToolRequestParams(
            name="search_by_image",
            arguments={"reference_id": "reference-image-1", "top_k": 2},
        ),
    ))
    assert not result.is_error
    assert json.loads(result.content[0].text)["status"] == "OK"


def test_095a_normal_bridge_startup_consumes_persisted_image_index(tmp_path: Path):
    import argparse
    from vip_fvs.bridge import _build_server

    fx, manifest_path, hybrid_path, image_config, _snapshot = _prepare_normal_startup_files(tmp_path)
    collections_path = fx["index_root"] / "collections.sqlite3"
    collections_path.touch()
    server = _build_server(argparse.Namespace(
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
    ))
    try:
        response = json.loads(server.handle_line(json.dumps({
            "protocol_version": 1,
            "request_id": "ruling-095",
            "operation": "search_by_image",
            "arguments": {"reference_id": "reference-image-1", "top_k": 2},
        }).encode()))
        assert response["status"] == "OK"
        assert response["result"]["status"] == "OK"
    finally:
        server.close()


def test_095b_expected_manifest_is_independent_of_metadata_snapshot(tmp_path: Path):
    from vip_fvs.trusted_discovery_context import load_image_reference_serving_context
    fx = _persisted_fixture(tmp_path)
    trusted_manifest_digest = "9" * 64
    manifest = SimpleNamespace(
        manifest_digest=trusted_manifest_digest,
        entries=(SimpleNamespace(revision_id=fx["scope"].revision_id),),
    )
    serving = _serving_context(fx, manifest)
    config = _write_image_config(fx, tmp_path / "image-config.json")

    image_context = load_image_reference_serving_context(config, serving)

    assert image_context.expected_manifest_digest == trusted_manifest_digest
    assert image_context.expected_metadata_scope.revision_id == fx["scope"].revision_id


def test_095b_snapshot_for_unbound_revision_refuses_before_reference_read(tmp_path: Path, monkeypatch):
    from vip_fvs import reference_admission
    from vip_fvs.mcp_tools import build_search_by_image_tool
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
    from vip_fvs.source_adapter import load_multi_source_manifest
    from vip_fvs.trusted_discovery_context import (
        build_trusted_discovery_context,
        load_image_reference_serving_context,
        synthetic_image_reference_generation_spec,
        synthetic_image_reference_semantic_space,
    )
    fx = _persisted_fixture(tmp_path)
    manifest_path = _write_manifest_for_fixture(
        fx, tmp_path / "other-manifest.json", revision_id="trusted-other-revision",
    )
    manifest = load_multi_source_manifest(manifest_path)
    serving = build_trusted_discovery_context(
        index_root=fx["index_root"],
        manifest=manifest,
        runtime=fx["runtime"],
        semantic_space=synthetic_image_reference_semantic_space(fx["runtime"]),
        engine=PersistentLocalSemanticIndexEngine(),
        expected_attestation_sha256=fx["attestation_sha"],
        point_metadata_snapshot=fx["snapshot"],
        expected_point_snapshot_sha256=fx["snapshot_sha"],
        active_generation_spec=synthetic_image_reference_generation_spec(fx["runtime"]),
    )
    config = _write_image_config(fx, tmp_path / "image-config.json")
    reads: list[object] = []
    original_read = reference_admission._read_from_bound_root

    def observe_read(*args, **kwargs):
        reads.append(args[0] if args else kwargs.get("path"))
        return original_read(*args, **kwargs)

    monkeypatch.setattr(reference_admission, "_read_from_bound_root", observe_read)
    try:
        image_context = load_image_reference_serving_context(config, serving)
    except ValueError:
        assert reads == []
        assert fx["encoder_calls"] == []
        return
    handler = build_search_by_image_tool(image_context)

    with pytest.raises((ValueError, PermissionError)):
        handler(reference_id="reference-image-1", top_k=1)
    assert reads == []
    assert fx["encoder_calls"] == []


def test_095b_cli_startup_read_is_bounded_before_allocation(tmp_path: Path, monkeypatch):
    from vip_fvs import cli

    oversized = tmp_path / "oversized-startup.json"
    oversized.write_bytes(b" " * (1_048_576 + 8))
    monkeypatch.setenv("VIP_FVS_IMAGE_REFERENCE_STARTUP_JSON", str(oversized))
    calls: list[Path] = []
    original = Path.read_bytes

    def observe_read(path: Path) -> bytes:
        calls.append(path)
        return original(path)

    monkeypatch.setattr(Path, "read_bytes", observe_read)
    with pytest.raises(ValueError, match="IMAGE_REFERENCE_STARTUP_CONFIG_TOO_LARGE"):
        cli._handle_search_by_image_command(
            SimpleNamespace(reference_id="reference-image-1", top_k=1),
        )

    assert calls == []


def test_095c_visual_evidence_preserves_image_reference_query_identity():
    from vip_fvs.visual_rag_contracts import (
        PointCandidateIdentity,
        RationalTimebase,
        ResolvedCandidate,
    )
    from vip_fvs.visual_rag_evidence import _retrieval_evidence_block

    candidate = PointCandidateIdentity(
        generation_id="a" * 64,
        semantic_space_id="b" * 64,
        point_key="point-key-1",
        source_revision_id="source-revision-1",
        source_sha256="c" * 64,
        occurrence_id="occurrence-1",
        selected_stream_index=2,
        source_sample_pts=30,
        timebase=RationalTimebase(1, 30),
    )
    resolved = ResolvedCandidate(
        identity=candidate,
        authoritative_source_revision_id="source-revision-1",
        authoritative_occurrence_id="occurrence-1",
        trusted_coordinate_domain="SYNTHETIC_PTS",
    )
    history = {
        candidate.point_key: {
            "generation_id": candidate.generation_id,
            "semantic_space_id": candidate.semantic_space_id,
            "point_key": candidate.point_key,
            "source_revision_id": candidate.source_revision_id,
            "occurrence_id": candidate.occurrence_id,
            "selected_stream_index": candidate.selected_stream_index,
            "source_sample_pts": candidate.source_sample_pts,
            "timebase_num": 1,
            "timebase_den": 30,
            "query_modality": "IMAGE_REFERENCE",
            "reference_id": "reference-image-1",
            "query_media_sha256": "d" * 64,
            "original_query": None,
            "rrf_score": None,
            "rank": 1,
        },
    }

    evidence, matched = _retrieval_evidence_block(resolved, history)

    assert matched is True
    assert evidence["query_modality"] == "IMAGE_REFERENCE"
    assert evidence["reference_id"] == "reference-image-1"
    assert evidence["query_media_sha256"] == "d" * 64
    assert evidence["original_query"] is None
    assert evidence["rrf_score"] is None


def test_095c_conflicting_point_history_is_marked_ambiguous_not_overwritten():
    from vip_fvs.mcp_tools import _record_session_retrieval_hits

    history: dict[str, dict[str, object]] = {}
    response = {
        "status": "HYBRID",
        "candidates": [{
            "point_key": "same-point",
            "generation_id": "generation-1",
            "semantic_space_id": "space-1",
            "source_revision_id": "revision-1",
            "occurrence_id": "occurrence-1",
            "selected_stream_index": 2,
            "source_sample_pts": 30,
            "timebase_num": 1,
            "timebase_den": 30,
            "rank": 1,
            "score": 0.5,
        }],
    }

    _record_session_retrieval_hits(history, query="first", response=response)
    _record_session_retrieval_hits(history, query="second", response=response)

    assert history["same-point"].get("retrieval_history_status") == "AMBIGUOUS"


def test_095c_image_reference_writer_uses_collision_guard(tmp_path: Path):
    from tests.vip_fvs.integration.test_reference_interfaces import _serving_context
    from vip_fvs.mcp_tools import build_search_by_image_tool
    from vip_fvs.visual_rag_contracts import (
        PointCandidateIdentity,
        RationalTimebase,
        ResolvedCandidate,
    )
    from vip_fvs.visual_rag_evidence import _retrieval_evidence_block

    fx = _persisted_fixture(tmp_path)
    first = build_search_by_image_tool(_serving_context(fx))(
        reference_id="reference-image-1", top_k=1,
    )
    point_key = first["hits"][0]["candidate_identity"]["point_key"]
    history: dict[str, dict[str, object]] = {point_key: {"original_query": "older modality"}}
    context = _serving_context(fx)
    handler = build_search_by_image_tool(context, session_history=history)

    handler(reference_id="reference-image-1", top_k=1)

    assert history[point_key].get("retrieval_history_status") == "AMBIGUOUS"
    identity = first["hits"][0]["candidate_identity"]
    candidate = PointCandidateIdentity(
        generation_id=identity["generation_id"],
        semantic_space_id=identity["semantic_space_id"],
        point_key=point_key,
        source_revision_id=identity["source_revision_id"],
        source_sha256=identity["source_sha256"],
        occurrence_id=identity["occurrence_id"],
        selected_stream_index=identity["selected_stream_index"],
        source_sample_pts=identity["source_sample_pts"],
        timebase=RationalTimebase(identity["timebase_num"], identity["timebase_den"]),
    )
    evidence, matched = _retrieval_evidence_block(
        ResolvedCandidate(
            identity=candidate,
            authoritative_source_revision_id=candidate.source_revision_id,
            authoritative_occurrence_id=candidate.occurrence_id,
            trusted_coordinate_domain="SYNTHETIC_PTS",
        ),
        history,
    )
    assert matched is False
    assert evidence["retrieval_history_status"] == "AMBIGUOUS"

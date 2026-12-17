"""Shared-service parity tests for W3 MCP tools (video + hybrid point retrieval)."""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest

from tests.vip_fvs.integration.test_video_serving import _persist_admitted_synthetic_revision
from tests.vip_fvs.integration.test_w2_trust_challenges import _setup_fixture
from vip_fvs.mcp_tools import build_product_handlers
from vip_fvs.point_metadata_snapshot import (
    build_point_metadata_snapshot,
    materialize_point_lexical_sidecar,
)
from vip_fvs.source_adapter import MultiSourceManifest, _canonical_manifest_bytes, _manifest_body


def test_w3_mcp_hybrid_point_parity_with_cli_and_shared_service(monkeypatch, capsys, tmp_path):
    import vip_fvs.cli as cli

    context, scope, records, _paths, m_dig, _att = _setup_fixture(tmp_path, schema_version=1)
    sm_doc = {
        "records": list(context.inventory_payloads[0].source_records),
        "revision_ids": [scope.revision_id],
    }
    sm_bytes = _canonical_manifest_bytes(sm_doc)
    import hashlib
    from gate0.identity import opaque_id

    sm_digest = hashlib.sha256(sm_bytes).hexdigest()
    source_manifest_path = tmp_path / "source_manifest.json"
    source_manifest_path.write_bytes(sm_bytes)

    sm_artifact_id = opaque_id("artifact", {"type": "source_manifest.json", "digest": sm_digest})
    bound_entry = replace(
        context.manifest.entries[0],
        inventory_artifact_id=sm_artifact_id,
        inventory_payload_digest=sm_digest,
    )
    bound_entries = (bound_entry,)
    bound_manifest_body = _manifest_body(bound_entries)
    bound_manifest_digest = hashlib.sha256(_canonical_manifest_bytes(bound_manifest_body)).hexdigest()
    bound_manifest_body["manifest_digest"] = bound_manifest_digest
    bound_manifest = MultiSourceManifest(bound_entries, bound_manifest_digest)
    from vip_fvs.multi_source_index import _manifest_binding, _persist_manifest_binding

    _persist_manifest_binding(
        context.index_root,
        _manifest_binding(bound_manifest, scope.generation_id, scope.semantic_space_id),
    )
    context = replace(context, manifest=bound_manifest)

    snapshot = build_point_metadata_snapshot(scope, records, manifest_digest=bound_manifest_digest)
    sidecar_dir = tmp_path / "sidecars"
    sidecar_path = sidecar_dir / "points.fts5.sqlite"
    materialize_point_lexical_sidecar(
        context,
        snapshot,
        expected_snapshot_sha256=snapshot.snapshot_digest,
        sidecar_path=sidecar_path,
        storage_root=sidecar_dir,
    )
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_bytes(_canonical_manifest_bytes(bound_manifest_body))

    handlers = build_product_handlers(
        index_root=context.index_root,
        manifest=bound_manifest,
        runtime=context.runtime,
        semantic_space=context.semantic_space,
        engine=context.engine,
        allow_verified_multi_occurrence_attribution=True,
        source_manifest_paths=(source_manifest_path,),
        point_metadata_snapshot=snapshot,
        expected_point_snapshot_sha256=snapshot.snapshot_digest,
        derived_storage_root=sidecar_dir,
        point_sidecar_path=sidecar_path,
    )
    assert "search_hybrid" in handlers
    mcp_out = handlers["search_hybrid"](query="arabesque", top_k=5, per_query_top_k=2)

    # Compare with CLI output
    hybrid_cfg = tmp_path / "hybrid_trust.json"
    hybrid_cfg.write_text(
        json.dumps({
            "expected_snapshot_sha256": snapshot.snapshot_digest,
            "derived_storage_root": str(sidecar_dir),
            "sidecar_path": str(sidecar_path),
            "snapshot": {
                "schema_id": snapshot.schema_id,
                "manifest_digest": snapshot.manifest_digest,
                "expected_attestation_sha256": snapshot.expected_attestation_sha256,
                "snapshot_digest": snapshot.snapshot_digest,
                "scope": scope.__dict__,
                "records": [r.__dict__ for r in snapshot.records],
            },
        }),
        encoding="utf-8",
    )
    monkeypatch.setenv("VIP_FVS_HYBRID_CONFIG", str(hybrid_cfg))
    monkeypatch.setattr(cli, "_product_runtime", lambda *_a, **_kw: (context.runtime, None))
    rc = cli.main([
        "query-multi",
        "--manifest", str(manifest_path),
        "--source-manifest-json", str(source_manifest_path),
        "--attribute-verified-occurrences",
        "--index-root", str(context.index_root),
        "--query", "arabesque",
        "--top-k", "5",
        "--per-query-top-k", "2",
        "--hybrid",
    ])
    assert rc == 0
    cli_out = json.loads(capsys.readouterr().out)

    assert mcp_out["status"] == cli_out["status"] == "HYBRID"
    assert mcp_out["representation_kind"] == cli_out["representation_kind"] == "POINT"
    assert mcp_out["metadata_snapshot_id"] == cli_out["metadata_snapshot_id"]
    assert len(mcp_out["candidates"]) == len(cli_out["candidates"]) == 3
    for mcp_cand, cli_cand in zip(mcp_out["candidates"], cli_out["candidates"]):
        assert mcp_cand["source_revision_id"] == cli_cand["source_revision_id"]
        assert mcp_cand["occurrence_id"] == cli_cand["occurrence_id"]
        assert mcp_cand["source_sample_pts"] == cli_cand["source_sample_pts"]
        assert mcp_cand["source_timebase_num"] == cli_cand["source_timebase_num"]
        assert mcp_cand["source_timebase_den"] == cli_cand["source_timebase_den"]
        assert mcp_cand["selected_stream_index"] == cli_cand["selected_stream_index"]
        assert mcp_cand["channel_ranks"] == cli_cand["channel_ranks"]
        assert mcp_cand["evidence_class"] == cli_cand["evidence_class"] == "MATCHED"
        assert mcp_cand["binding_eligible"] is cli_cand["binding_eligible"] is False


def test_search_mcp_projects_availability_evidence_without_changing_retrieval(tmp_path):
    from vip_fvs.discovery_service import DiscoveryRequest, discover
    from vip_fvs.mcp_tools import build_search_tool

    context, scope, _records, _paths, _manifest_digest, _attestation = _setup_fixture(
        tmp_path, schema_version=1,
    )
    for evidence, public_state in (
        ("AVAILABLE", "AVAILABLE"),
        ("UNAVAILABLE", "UNAVAILABLE"),
        ("NOT_OBSERVED", "UNKNOWN"),
    ):
        evidence_context = replace(
            context, source_availability_by_revision={scope.revision_id: evidence},
        )
        direct = discover(DiscoveryRequest(query="arabesque", top_k=5), context=evidence_context)
        projected = build_search_tool(evidence_context)("arabesque", top_k=5)
        assert projected["status"] == direct.status
        assert len(projected["candidates"]) == len(direct.candidates)
        for actual, public in zip(direct.candidates, projected["candidates"]):
            assert public["rank"] == actual.rank
            assert public["source_availability"] == public_state
            assert public["source_availability_evidence"] == actual.source_availability == evidence


def test_w3_mcp_video_serving_parity_with_cli(capsys, tmp_path):
    import vip_fvs.cli as cli
    from vip_fvs.local_semantic import fake_text_embedder, resolve_synthetic_eg2_runtime

    index_root = tmp_path / "video_index"
    profile, identity, trust = _persist_admitted_synthetic_revision(index_root)
    runtime = resolve_synthetic_eg2_runtime(
        profile=profile,
        text_encoder=fake_text_embedder,
        video_encoder=lambda _windows: None,
    )

    from tests.vip_fvs.integration.test_w2_trust_challenges import _setup_fixture

    pt_dir = tmp_path / "pt"
    pt_dir.mkdir(parents=True, exist_ok=True)
    context, _scope, _records, _paths, _m_dig, _att = _setup_fixture(pt_dir, schema_version=1)
    handlers = build_product_handlers(
        index_root=context.index_root,
        manifest=context.manifest,
        runtime=context.runtime,
        semantic_space=context.semantic_space,
        engine=context.engine,
        video_config={
            "index_root": index_root,
            "generation_id": identity.video_generation_id,
            "revision_id": identity.video_revision_id,
            "admission_receipt_sha256": trust.admission_receipt_sha256,
            "runtime": runtime,
        },
    )
    assert "search_video" in handlers
    mcp_out = handlers["search_video"](query="a dancer turns", top_k=5)

    rc = cli.main([
        "query-video",
        "--query", "a dancer turns",
        "--index-root", str(index_root),
        "--generation-id", identity.video_generation_id,
        "--revision-id", identity.video_revision_id,
        "--admission-receipt-sha256", trust.admission_receipt_sha256,
        "--runtime-profile", profile.profile_id,
    ])
    assert rc == 0
    cli_out = json.loads(capsys.readouterr().out)

    assert mcp_out["status"] == cli_out["status"] == "OK"
    assert mcp_out["representation_kind"] == cli_out["representation_kind"] == "VIDEO_WINDOW"
    assert mcp_out["generation_id"] == cli_out["generation_id"]
    assert mcp_out["revision_id"] == cli_out["revision_id"]
    assert len(mcp_out["hits"]) == len(cli_out["hits"])
    for mcp_hit, cli_hit in zip(mcp_out["hits"], cli_out["hits"]):
        assert mcp_hit["source_sha256"] == cli_hit["source_sha256"]
        assert mcp_hit["stream_index"] == cli_hit["stream_index"]
        assert mcp_hit["start_pts"] == cli_hit["start_pts"]
        assert mcp_hit["end_pts_exclusive"] == cli_hit["end_pts_exclusive"]
        assert mcp_hit["timebase_num"] == cli_hit["timebase_num"]
        assert mcp_hit["timebase_den"] == cli_hit["timebase_den"]
        assert mcp_hit["window_fingerprint"] == cli_hit["window_fingerprint"]
        assert mcp_hit["evidence_class"] == cli_hit["evidence_class"] == "MATCHED"
        assert mcp_hit["binding_eligible"] is cli_hit["binding_eligible"] is False

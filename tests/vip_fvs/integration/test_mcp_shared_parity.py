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


def test_authorized_missing_original_is_observed_without_changing_direct_or_mcp_results(tmp_path):
    from dataclasses import replace
    from vip_fvs.discovery_service import DiscoveryRequest, discover, resolve_candidate_reference
    from vip_fvs.mcp_tools import build_search_tool
    from vip_fvs.source_playback_policy import SourcePlaybackAuthorization

    context, scope, _records, _paths, _manifest_digest, _attestation = _setup_fixture(
        tmp_path, schema_version=1,
    )
    original = context.manifest.entries[0].source_path
    retained_generated_source = tmp_path / "retained-generated-source.bin"
    original.rename(retained_generated_source)
    assert retained_generated_source.is_file() and not original.exists()

    egress_digest = "2" * 64
    policy = SourcePlaybackAuthorization(
        policy_decision_id="synthetic_playback_policy",
        revision_scope=(scope.revision_id,), purpose="SOURCE_PLAYBACK",
        sensitivity_consent="SYNTHETIC", allowed_artifact_types=("source_media",),
        provider_model_boundary="LOCAL_ONLY", retention_class="SOURCE_REFERENCE",
        expires_at="2099-01-01T00:00:00Z", revocation_ref=None,
        egress_manifest_digest=egress_digest, decision="ALLOW", effective_at_use=True,
    )
    authorized = replace(
        context,
        source_playback_policy_resolver=lambda revision_id: policy if revision_id == scope.revision_id else None,
        source_playback_egress_manifest_digest=egress_digest,
    )
    direct = discover(DiscoveryRequest(query="arabesque", top_k=5), context=authorized)
    projected = build_search_tool(authorized)("arabesque", top_k=5)

    assert direct.candidates
    assert direct.candidates[0].source_availability == "UNAVAILABLE"
    assert projected["status"] == direct.status
    assert len(projected["candidates"]) == len(direct.candidates)
    for actual, public in zip(direct.candidates, projected["candidates"]):
        assert public["rank"] == actual.rank
        assert public["source_availability"] == "UNAVAILABLE"
        assert public["source_availability_evidence"] == "UNAVAILABLE"
        direct_hit = resolve_candidate_reference(authorized, actual.candidate_ref).candidate
        mcp_hit = resolve_candidate_reference(authorized, public["candidate_ref"]).candidate
        assert (direct_hit.revision_id, direct_hit.occurrence_id, direct_hit.source_sample_pts,
                direct_hit.source_timebase_num, direct_hit.source_timebase_den,
                direct_hit.selected_stream_index) == (
            mcp_hit.revision_id, mcp_hit.occurrence_id, mcp_hit.source_sample_pts,
            mcp_hit.source_timebase_num, mcp_hit.source_timebase_den,
            mcp_hit.selected_stream_index,
        )
        assert not any("path" in key.lower() or "locator" in key.lower() or "playback" in key.lower()
                       for key in public)
    assert retained_generated_source.is_file()


def test_authorized_accessibility_does_not_claim_currentness_or_grant_playback(tmp_path):
    from dataclasses import replace
    from vip_fvs.discovery_service import DiscoveryRequest, discover, resolve_candidate_source_playback
    from vip_fvs.source_playback_policy import SourcePlaybackAuthorization

    context, scope, _records, _paths, _manifest_digest, _attestation = _setup_fixture(
        tmp_path, schema_version=1,
    )
    egress_digest = "2" * 64
    policy = SourcePlaybackAuthorization(
        policy_decision_id="synthetic_playback_policy",
        revision_scope=(scope.revision_id,), purpose="SOURCE_PLAYBACK",
        sensitivity_consent="SYNTHETIC", allowed_artifact_types=("source_media",),
        provider_model_boundary="LOCAL_ONLY", retention_class="SOURCE_REFERENCE",
        expires_at="2099-01-01T00:00:00Z", revocation_ref=None,
        egress_manifest_digest=egress_digest, decision="ALLOW", effective_at_use=True,
    )
    authorized = replace(
        context,
        source_playback_policy_resolver=lambda revision_id: policy if revision_id == scope.revision_id else None,
        source_playback_egress_manifest_digest=egress_digest,
    )
    first = discover(DiscoveryRequest(query="arabesque", top_k=5), context=authorized)
    assert first.candidates and first.candidates[0].source_availability == "AVAILABLE"
    original = context.manifest.entries[0].source_path
    retained_generated_source = tmp_path / "retained-original-source.bin"
    original.rename(retained_generated_source)
    original.write_bytes(b"changed generated source bytes")

    changed = discover(DiscoveryRequest(query="arabesque", top_k=5), context=authorized)
    assert changed.candidates and changed.candidates[0].source_availability == "AVAILABLE"
    assert [candidate.rank for candidate in changed.candidates] == [candidate.rank for candidate in first.candidates]
    assert retained_generated_source.is_file()
    with pytest.raises(ValueError, match="SOURCE_PLAYBACK_UNAVAILABLE"):
        resolve_candidate_source_playback(authorized, changed.candidates[0].candidate_ref)


def test_unauthorized_source_availability_is_not_probed(tmp_path, monkeypatch):
    from vip_fvs.discovery_service import DiscoveryRequest, discover
    from vip_fvs.mcp_tools import build_search_tool

    context, scope, _records, _paths, _manifest_digest, _attestation = _setup_fixture(
        tmp_path, schema_version=1,
    )
    import vip_fvs.source_adapter as source_adapter

    probes = []

    def forbidden_probe(_path):
        probes.append(_path)
        raise AssertionError("unauthorized source availability probe")

    monkeypatch.setattr(source_adapter, "_observe_source_availability_nofollow", forbidden_probe)
    direct = discover(DiscoveryRequest(query="arabesque", top_k=5), context=context)
    projected = build_search_tool(context)("arabesque", top_k=5)

    assert not probes
    assert direct.candidates and direct.candidates[0].source_availability == "NOT_OBSERVED"
    assert projected["candidates"][0]["source_availability"] == "UNKNOWN"
    assert projected["candidates"][0]["source_availability_evidence"] == "NOT_OBSERVED"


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


def test_mcp_hybrid_unconfigured_and_per_query_top_k_default_parity(tmp_path):
    import inspect
    from vip_fvs.mcp_tools import build_hybrid_point_search_tool

    context, _scope, _records, _paths, _m_dig, _att = _setup_fixture(tmp_path, schema_version=1)
    unconfigured_context = replace(
        context,
        point_metadata_snapshot=None,
        expected_point_snapshot_sha256=None,
    )
    handlers_without_hybrid = build_product_handlers(
        index_root=unconfigured_context.index_root,
        manifest=unconfigured_context.manifest,
        runtime=unconfigured_context.runtime,
        semantic_space=unconfigured_context.semantic_space,
        engine=unconfigured_context.engine,
    )
    assert "search_hybrid" not in handlers_without_hybrid

    direct_unconfigured = build_hybrid_point_search_tool(unconfigured_context)(query="arabesque")
    assert direct_unconfigured == {
        "status": "UNAVAILABLE",
        "error_code": "HYBRID_SEARCH_UNCONFIGURED",
        "candidates": [],
    }

    handlers_tracked = build_product_handlers(
        index_root=context.index_root,
        manifest=context.manifest,
        runtime=context.runtime,
        semantic_space=context.semantic_space,
        engine=context.engine,
        point_metadata_snapshot=None,
        expected_point_snapshot_sha256=None,
        session_history={},
    )
    assert "search_hybrid" not in handlers_tracked

    # Configured tracked handler must share per_query_top_k=10 default with raw_hybrid and Bridge
    from vip_fvs.point_metadata_snapshot import build_point_metadata_snapshot

    scope = _scope
    snap = build_point_metadata_snapshot(scope, _records, manifest_digest=context.manifest.manifest_digest)
    handlers_configured = build_product_handlers(
        index_root=context.index_root,
        manifest=context.manifest,
        runtime=context.runtime,
        semantic_space=context.semantic_space,
        engine=context.engine,
        point_metadata_snapshot=snap,
        expected_point_snapshot_sha256=snap.snapshot_digest,
        session_history={},
    )
    assert "search_hybrid" in handlers_configured
    sig = inspect.signature(handlers_configured["search_hybrid"])
    assert sig.parameters["per_query_top_k"].default == 10


def test_e12_and_e21_multi_query_cli_mcp_parity_fallback_and_refusals(tmp_path, monkeypatch):
    import asyncio
    import os
    import socket
    import subprocess
    import sys
    from mcp.client.session import ClientSession
    from mcp.client.stdio import stdio_client
    from tests.vip_fvs.integration.test_mcp_server import _create_index, _read_json_result, _server_params
    from vip_fvs.cli_multi_source import _synthetic_profile
    from vip_fvs.multi_query import discover_with_terminology
    from vip_fvs.trusted_discovery_context import build_trusted_discovery_context
    from vip_fvs.cli import _fake_profile_runtime
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
    from vip_fvs.source_adapter import load_multi_source_manifest

    repo = Path(__file__).resolve().parents[3]
    profile_path = tmp_path / "profile.json"
    profile_path.write_text(json.dumps(_synthetic_profile(), sort_keys=True), encoding="utf-8")
    manifest_path, index_root = _create_index(tmp_path, model_profile_path=profile_path)
    env = dict(
        os.environ,
        PYTHONPATH=f"{repo / 'src'}:{repo / 'experiments'}:{repo / 'scripts'}",
    )

    def _run_cli(query: str, *, extra_args: tuple[str, ...] = ()) -> dict[str, object]:
        proc = subprocess.run(
            [
                sys.executable, "-m", "vip_fvs.cli", "query-multi",
                "--manifest", str(manifest_path),
                "--index-root", str(index_root),
                "--model-profile-json", str(profile_path),
                "--fake-embedder",
                "--response-version", "discovery-v1",
                "--query", query,
                "--top-k", "5",
                *extra_args,
            ],
            cwd=repo, env=env, capture_output=True, text=True, check=True,
        )
        return json.loads(proc.stdout)

    def _partition_labels(items: list[dict[str, object]], key: str) -> list[int]:
        mapping: dict[object, int] = {}
        labels = []
        for item in items:
            value = item[key]
            if value not in mapping:
                mapping[value] = len(mapping)
            labels.append(mapping[value])
        return labels

    queries = ("red dance", "blue", "arabesque")
    cli_outputs = {q: _run_cli(q) for q in queries}
    cli_no_match = _run_cli("red dance", extra_args=("--codec", "not-a-real-codec"))
    assert cli_no_match["status"] == "NO_MATCH"
    assert cli_no_match["candidates"] == []

    async def _run_mcp_queries():
        results = {}
        details = {}
        async with stdio_client(_server_params(
            manifest_path, index_root, repo, model_profile_path=profile_path,
        )) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as client:
                await client.initialize()
                for q in queries:
                    res = _read_json_result(await client.call_tool(
                        "search", {"query": q, "top_k": 5},
                    ))
                    results[q] = res
                    details[q] = [
                        _read_json_result(await client.call_tool(
                            "candidate_detail", {"candidate_ref": c["candidate_ref"]},
                        ))
                        for c in res["candidates"]
                    ]
                no_match = _read_json_result(await client.call_tool(
                    "search", {"query": "red dance", "metadata_filter": {"codec": "not-a-real-codec"}},
                ))
                intel = _read_json_result(await client.call_tool(
                    "search_intelligence", {"query": "arabesque", "top_k": 5, "per_query_top_k": 5},
                ))
                stale_ref = _read_json_result(await client.call_tool(
                    "candidate_detail", {"candidate_ref": "nonexistent-or-stale-ref"},
                ))
        return results, details, no_match, intel, stale_ref

    mcp_outputs, mcp_details, mcp_no_match, mcp_intel, mcp_stale_ref = asyncio.run(_run_mcp_queries())

    assert mcp_no_match["status"] == "NO_MATCH"
    assert mcp_no_match["candidates"] == []
    assert mcp_stale_ref["status"] == "ERROR"
    assert mcp_stale_ref["error_code"] == "DISCOVERY_REFERENCE_UNKNOWN_OR_EXPIRED"

    for q in queries:
        cli_res = cli_outputs[q]
        mcp_res = mcp_outputs[q]
        assert cli_res["status"] == mcp_res["status"] == "OK"
        assert len(cli_res["candidates"]) == len(mcp_res["candidates"]) > 0
        assert _partition_labels(cli_res["candidates"], "source_revision_ref") == _partition_labels(
            mcp_res["candidates"], "source_revision_ref",
        )
        assert _partition_labels(cli_res["candidates"], "source_occurrence_ref") == _partition_labels(
            mcp_res["candidates"], "source_occurrence_ref",
        )
        for cli_c, mcp_c, detail in zip(cli_res["candidates"], mcp_res["candidates"], mcp_details[q], strict=True):
            assert (
                cli_c["rank"], cli_c["candidate_type"], cli_c["source_sample_pts"],
                cli_c["source_timebase_num"], cli_c["source_timebase_den"],
                cli_c["selected_stream_index"], cli_c["evidence_class"],
                cli_c["interval_availability"],
            ) == (
                mcp_c["rank"], mcp_c["candidate_type"], mcp_c["source_sample_pts"],
                mcp_c["source_timebase_num"], mcp_c["source_timebase_den"],
                mcp_c["selected_stream_index"], mcp_c["evidence_class"],
                mcp_c["interval_availability"],
            )
            assert abs(cli_c["score"] - mcp_c["score"]) < 1e-9
            assert mcp_c["source_availability"] == "UNKNOWN"
            assert mcp_c["source_availability_evidence"] == "NOT_OBSERVED"
            assert detail["status"] == "OK"
            assert detail["candidate"]["candidate_ref"] == mcp_c["candidate_ref"]

    # E21: Assisted-unavailable fallback to local direct mode with zero external egress
    runtime = _fake_profile_runtime(str(profile_path))
    ctx = build_trusted_discovery_context(
        index_root=index_root,
        manifest=load_multi_source_manifest(manifest_path),
        runtime=runtime,
        semantic_space=runtime.semantic_space,
        engine=PersistentLocalSemanticIndexEngine(),
    )

    def _forbidden_network(*_a, **_kw):
        raise AssertionError("external cloud egress attempted during local fallback")

    monkeypatch.setattr(socket, "create_connection", _forbidden_network)
    fallback = discover_with_terminology(
        "arabesque",
        context=ctx,
        top_k=5,
        per_query_top_k=5,
        assisted_expander=lambda *_a: (_ for _ in ()).throw(RuntimeError("ASSISTED_UNAVAILABLE")),
    )
    assert fallback.retrieval.status == "OK"
    assert list(fallback.retrieval.queries) == mcp_intel["queries"]
    assert len(fallback.retrieval.candidates) == len(mcp_intel["candidates"])
    for local_c, mcp_c in zip(fallback.retrieval.candidates, mcp_intel["candidates"], strict=True):
        assert (
            local_c.rank,
            local_c.candidate.source_sample_pts,
            local_c.candidate.source_timebase_num,
            local_c.candidate.source_timebase_den,
            local_c.candidate.selected_stream_index,
            local_c.candidate.evidence_class,
        ) == (
            mcp_c["fused_rank"],
            mcp_c["source_sample_pts"],
            mcp_c["source_timebase_num"],
            mcp_c["source_timebase_den"],
            mcp_c["selected_stream_index"],
            mcp_c["evidence_class"],
        )


def test_personal_library_search_mcp_and_shared_cli_parity_across_five_sources(
    tmp_path, monkeypatch,
):
    from types import SimpleNamespace
    import anyio
    import numpy as np
    from mcp.client.session import ClientSession
    from mcp.shared.message import SessionMessage
    from vip_fvs import mcp_server, personal_library_publication as pub, personal_mcp_cli
    from vip_fvs.personal_library_jobs import JobStore
    from vip_fvs.personal_library_management import LibraryManagement
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry

    registry = PersonalLibraryRegistry(tmp_path / "registry")
    jobs = JobStore(tmp_path / "jobs")
    folder = tmp_path / "generated"
    folder.mkdir()
    try:
        service = LibraryManagement(
            registry, jobs, tmp_path / "index", (folder,),
            client=SimpleNamespace(client_id="parity-client", embed_texts=lambda texts, timeout: [[1.0, 0.0]]),
        )
        key = service.desktop("library_create", {"path": str(folder)})["library_id"]
        manifest = SimpleNamespace(sha256="c" * 64, coverage_state="COMPLETE", excluded_occurrences=[])
        sources = [
            ("occ-a", "rev-a", "1" * 64, "private/one/clip.mov"),
            ("occ-b", "rev-b", "2" * 64, "private/two/clip.mov"),
            ("occ-c", "rev-c", "3" * 64, "private/three/same.mov"),
            ("occ-d", "rev-d", "4" * 64, "private/four/same.mov"),
            ("occ-e", "rev-e", "5" * 64, "private/five/echo.mov"),
        ]
        window_specs = [
            ("occ-a", "rev-a", "wf-00", 0, 0, 90000, 1, 90000, [1.0, 0.0]),
            ("occ-a", "rev-a", "wf-01", 0, 45000, 135000, 1, 90000, [0.998, float(np.sqrt(1.0 - 0.998**2))]),
            ("occ-a", "rev-a", "wf-02", 0, 90000, 180000, 1, 90000, [0.995, float(np.sqrt(1.0 - 0.995**2))]),
            ("occ-a", "rev-a", "wf-03", 0, 900000, 990000, 1, 90000, [0.990, float(np.sqrt(1.0 - 0.990**2))]),
            ("occ-a", "rev-a", "wf-04", 1, 50000, 80000, 1, 1000, [0.985, float(np.sqrt(1.0 - 0.985**2))]),
            ("occ-b", "rev-b", "wf-05", 0, 0, 3003, 1001, 30000, [0.940, float(np.sqrt(1.0 - 0.940**2))]),
            ("occ-d", "rev-d", "wf-07", 1, 1000, 2000, 1, 1000, [0.930, float(np.sqrt(1.0 - 0.930**2))]),
            ("occ-c", "rev-c", "wf-06", 0, 120, 240, 1, 60, [0.930, float(np.sqrt(1.0 - 0.930**2))]),
            ("occ-e", "rev-e", "wf-08", 0, 15, 45, 1, 30, [0.920, float(np.sqrt(1.0 - 0.920**2))]),
        ]
        identity = SimpleNamespace(
            generation={"qualification_mode": "GENERATED"},
            video_generation_id="g" * 64,
            video_revision_id="11111111-1111-4111-8111-111111111111",
            video_space_id="s" * 64,
            video_policy_id="p" * 64,
            runtime_identity={},
            declared_inventory=[
                dict(occurrence_id=occ, source_revision_id=rev, source_sha256=sha, relative_path=rel)
                for occ, rev, sha, rel in sources
            ],
            expected_coverage=[
                dict(
                    window_fingerprint=wf, expected_ordinal=idx, stream_index=s_idx,
                    start_pts=s_pts, end_pts_exclusive=e_pts, timebase_num=tb_n, timebase_den=tb_d,
                    occurrence_bindings=[dict(occurrence_id=occ, source_revision_id=rev)],
                )
                for idx, (occ, rev, wf, s_idx, s_pts, e_pts, tb_n, tb_d, _vec) in enumerate(window_specs)
            ],
        )
        matrix = np.array([vec for *_, vec in window_specs], dtype=np.float32)
        monkeypatch.setattr(pub, "_completed_generation_for_caller", lambda *_a: (manifest, identity, "t"))
        monkeypatch.setattr(pub, "_matrix", lambda *_a, **_kw: matrix)

        handlers = service.mcp_handlers([key], client_id="parity-client")
        server = mcp_server._make_server(handlers)

        async def _run_shared_cli_and_mcp():
            client_send, server_receive = anyio.create_memory_object_stream[SessionMessage](0)
            server_send, client_receive = anyio.create_memory_object_stream[SessionMessage](0)
            async with anyio.create_task_group() as group:
                group.start_soon(
                    server.run, server_receive, server_send, server.create_initialization_options(),
                )
                async with ClientSession(client_receive, client_send) as client:
                    await client.initialize()
                    # Default personal_mcp_cli search mode is VIDEO
                    name_v, args_v = personal_mcp_cli.parse(["search", key, "--english-query", "dance", "--top-k", "5"])
                    assert name_v == "library_search" and args_v["mode"] == "VIDEO"
                    cli_video = await personal_mcp_cli.fetch_request(client, name_v, args_v)
                    mcp_video = json.loads((await client.call_tool(
                        "library_search", {"library_id": key, "query": "dance", "mode": "VIDEO", "top_k": 5},
                    )).content[0].text)

                    name_m, args_m = personal_mcp_cli.parse([
                        "search", key, "--english-query", "dance", "--mode", "MOMENT", "--top-k", "5",
                    ])
                    cli_moment = await personal_mcp_cli.fetch_request(client, name_m, args_m)
                    mcp_moment = json.loads((await client.call_tool(
                        "library_search", {"library_id": key, "query": "dance", "mode": "MOMENT", "top_k": 5},
                    )).content[0].text)

                    # Multi-page cursor continuation via shared CLI page walker (2 + 2 + 1)
                    pages = []
                    for page_num in (1, 2, 3):
                        p_name, p_args = personal_mcp_cli.parse([
                            "search", key, "--english-query", "dance", "--mode", "VIDEO",
                            "--top-k", "2", "--page", str(page_num),
                        ])
                        pages.append(await personal_mcp_cli.fetch_request(client, p_name, p_args))
                await client_send.aclose()
                await client_receive.aclose()
                group.cancel_scope.cancel()
            return cli_video, mcp_video, cli_moment, mcp_moment, pages

        cli_video, mcp_video, cli_moment, mcp_moment, pages = anyio.run(_run_shared_cli_and_mcp)
        direct_video = handlers["library_search"](library_id=key, query="dance", mode="VIDEO", top_k=5)
        direct_moment = handlers["library_search"](library_id=key, query="dance", mode="MOMENT", top_k=5)

        assert cli_video["hits"] == mcp_video["hits"] == direct_video["hits"]
        assert [h["source_sha256"] for h in cli_video["hits"]] == [sha for _, _, sha, _ in sources]
        assert all("relative_path" not in h for h in cli_video["hits"])

        assert cli_moment["hits"] == mcp_moment["hits"] == direct_moment["hits"]
        assert [h["occurrence_id"] for h in cli_moment["hits"]] == ["occ-a"] * 5
        assert [(h["stream_index"], h["start_pts"], h["end_pts_exclusive"], h["timebase_num"], h["timebase_den"])
                for h in cli_moment["hits"]] == [(s[3], s[4], s[5], s[6], s[7]) for s in window_specs[:5]]

        paged_hits = pages[0]["hits"] + pages[1]["hits"] + pages[2]["hits"]
        assert [h["occurrence_id"] for h in paged_hits] == ["occ-a", "occ-b", "occ-c", "occ-d", "occ-e"]
        assert [h["rank"] for h in paged_hits] == [1, 2, 3, 4, 5]
    finally:
        registry.close()
        jobs.close()

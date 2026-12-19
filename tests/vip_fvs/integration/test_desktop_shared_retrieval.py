"""Integration tests for D1/D4 desktop bridge shared retrieval and 3-interface parity."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from gate0.identity import opaque_id
from gate0.inventory import ProbeEvidence, SourceOccurrence, build_inventory
from gate0.policy import PolicyDecision
from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.storage import (
    PersistedSample,
    append_source_segment,
    connect_db,
    open_or_create_generation,
)
from tests.vip_fvs.integration.test_video_serving import _persist_admitted_synthetic_revision
from vip_fvs.bridge import BridgeServer
from vip_fvs.discovery_service import DiscoveryExecutionContext
from vip_fvs.lexical_sidecar import LexicalScope
from vip_fvs.multi_source_index import _manifest_binding, _persist_manifest_binding
from vip_fvs.point_metadata_snapshot import (
    PointMetadataSnapshotRecord,
    build_point_metadata_snapshot,
    materialize_point_lexical_sidecar,
)
from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
from vip_fvs.source_adapter import (
    MultiSourceManifest,
    SourceManifestEntry,
    _canonical_manifest_bytes,
    _manifest_body,
)


def _build_desktop_fixtures(tmp_path: Path):
    import vip_fvs.cli as cli

    # 1. Video index
    video_root = tmp_path / "video_index"
    profile, identity, trust = _persist_admitted_synthetic_revision(video_root)
    video_cfg_path = tmp_path / "video_config.json"
    video_cfg_path.write_text(
        json.dumps({
            "index_root": str(video_root),
            "generation_id": identity.video_generation_id,
            "revision_id": identity.video_revision_id,
            "admission_receipt_sha256": trust.admission_receipt_sha256,
            "profile_id": profile.profile_id,
        }),
        encoding="utf-8",
    )

    # 2. Point index using real cli._fake_runtime()
    pt_dir = tmp_path / "pt"
    pt_dir.mkdir(parents=True, exist_ok=True)
    fake_rt = cli._fake_runtime()
    space = fake_rt.semantic_space
    spec = build_generation_spec(space, schema_version=1)
    source_path = pt_dir / "ballet.mp4"
    payload = b"synthetic-ballet-source-bytes"
    source_path.write_bytes(payload)
    source_sha256 = hashlib.sha256(payload).hexdigest()
    revision_id = "rev-ballet-1"
    occurrence_id = "occ-ballet-1"

    authorization = PolicyDecision(
        "policy-ballet-1", (revision_id,), "DISCOVER", "SYNTHETIC",
        ("source_manifest", "discovery_authorization"), "LOCAL_ONLY", "LOCAL",
        "2030-01-01T00:00:00Z", None, "e" * 64, "ALLOW", True,
    )
    inventory = build_inventory(
        (SourceOccurrence(occurrence_id, revision_id, "content-ballet-1", source_path),),
        {revision_id: ProbeEvidence({"streams": [{"index": 0, "codec_type": "video"}]}, (1, 1000))},
        authorization,
        now="2026-12-01T00:00:00Z",
    )
    sm_doc = {"records": list(inventory.source_records), "revision_ids": [revision_id]}
    sm_bytes = _canonical_manifest_bytes(sm_doc)
    sm_digest = hashlib.sha256(sm_bytes).hexdigest()
    source_manifest_path = pt_dir / "source_manifest.json"
    source_manifest_path.write_bytes(sm_bytes)
    sm_artifact_id = opaque_id("artifact", {"type": "source_manifest.json", "digest": sm_digest})

    entry = SourceManifestEntry(
        revision_id, "content-ballet-1", source_path, source_sha256, 0, "unique_probe",
        inventory.inventory_digest, authorization.policy_decision_id, "PRESERVED",
        sm_artifact_id, sm_digest, occurrence_id, "VERIFIED",
    )
    manifest_body = _manifest_body((entry,))
    manifest_digest = hashlib.sha256(_canonical_manifest_bytes(manifest_body)).hexdigest()
    manifest_body["manifest_digest"] = manifest_digest
    manifest = MultiSourceManifest((entry,), manifest_digest)
    manifest_path = pt_dir / "manifest.json"
    manifest_path.write_bytes(_canonical_manifest_bytes(manifest_body))

    index_root = pt_dir / "indexes"
    paths = open_or_create_generation(index_root, spec)
    q_vec = fake_rt.text_embedder(["arabesque"])[0]
    ortho = np.zeros_like(q_vec)
    ortho[0] = -q_vec[1]
    ortho[1] = q_vec[0]
    ortho = ortho / np.linalg.norm(ortho)
    vec_b = 0.8 * q_vec + 0.6 * ortho
    vec_b = vec_b / np.linalg.norm(vec_b)
    vectors = np.stack([q_vec, vec_b, ortho]).astype(np.float32)

    conn = connect_db(paths)
    try:
        thumb_dir = pt_dir / "thumbs"
        thumb_dir.mkdir(parents=True, exist_ok=True)
        samples = []
        for idx, pts in enumerate((0, 1000, 2000)):
            thumb = thumb_dir / f"t_{idx}.png"
            thumb.write_bytes(b"png")
            samples.append(PersistedSample(pts, 1, 1000, pts / 1000.0, f"00:00:0{idx}.000", thumb))
        append_source_segment(
            paths, conn, source_sha256=source_sha256,
            source_metadata={
                "source_revision": revision_id, "size_bytes": len(payload),
                "codec": "h264", "width": 64, "height": 64, "stream_index": 0,
                "timebase_num": 1, "timebase_den": 1000, "duration_seconds": 3.0,
            },
            samples=samples, normalized_vectors=vectors, expected_dim=space.embedding_dim,
        )
        with conn:
            conn.execute(
                "INSERT INTO source_locations (path, source_sha256, last_observed_size, last_observed_mtime_ns, last_observed_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (str(source_path), source_sha256, len(payload), source_path.stat().st_mtime_ns, "2026-12-06T00:00:00Z"),
            )
    finally:
        conn.close()

    _persist_manifest_binding(index_root, _manifest_binding(manifest, spec.generation_id, spec.space_id))
    context = DiscoveryExecutionContext(
        index_root=index_root, manifest=manifest, runtime=fake_rt,
        semantic_space=space, engine=PersistentLocalSemanticIndexEngine(),
        inventory_payloads=(inventory,),
    )
    scope = LexicalScope(
        generation_id=spec.generation_id, revision_id=revision_id,
        representation="POINT", semantic_space_id=spec.space_id,
        runtime_identity=fake_rt.runtime_identity,
    )
    records = [
        PointMetadataSnapshotRecord(
            revision_id, occurrence_id, 0, 1, 1000, 0, "VERIFIED", "VERIFIED",
            "stage lighting warmup", "manifest:rev-ballet-1#0", source_sha256, "ACTIVE",
        ),
        PointMetadataSnapshotRecord(
            revision_id, occurrence_id, 1000, 1, 1000, 0, "VERIFIED", "VERIFIED",
            "center stage arabesque extension", "manifest:rev-ballet-1#1000", source_sha256, "ACTIVE",
        ),
        PointMetadataSnapshotRecord(
            revision_id, occurrence_id, 2000, 1, 1000, 0, "VERIFIED", "VERIFIED",
            "soloist arabesque finale", "manifest:rev-ballet-1#2000", source_sha256, "ACTIVE",
        ),
    ]
    snapshot = build_point_metadata_snapshot(scope, records, manifest_digest=manifest_digest)
    sidecar_dir = pt_dir / "sidecars"
    sidecar_path = sidecar_dir / "points.fts5.sqlite"
    materialize_point_lexical_sidecar(
        context, snapshot, expected_snapshot_sha256=snapshot.snapshot_digest,
        sidecar_path=sidecar_path, storage_root=sidecar_dir,
    )
    hybrid_cfg_path = pt_dir / "hybrid_trust.json"
    hybrid_cfg_path.write_text(
        json.dumps({
            "expected_snapshot_sha256": snapshot.snapshot_digest,
            "derived_storage_root": str(sidecar_dir),
            "sidecar_path": str(sidecar_path),
            "snapshot": {
                "schema_id": snapshot.schema_id,
                "synthetic_qualification": snapshot.synthetic_qualification,
                "manifest_digest": snapshot.manifest_digest,
                "expected_attestation_sha256": snapshot.expected_attestation_sha256,
                "snapshot_digest": snapshot.snapshot_digest,
                "scope": scope.__dict__,
                "records": [r.__dict__ for r in snapshot.records],
            },
        }),
        encoding="utf-8",
    )
    collections_db = index_root / "collections.sqlite3"
    return {
        "index_root": index_root,
        "manifest_path": manifest_path,
        "source_manifest_path": source_manifest_path,
        "collections_db": collections_db,
        "hybrid_cfg_path": hybrid_cfg_path,
        "video_cfg_path": video_cfg_path,
        "video_root": video_root,
        "video_profile": profile,
        "video_identity": identity,
        "video_trust": trust,
    }


def test_d_t09_unconfigured_bridge_returns_explicit_unavailable(tmp_path):
    fixtures = _build_desktop_fixtures(tmp_path)
    repo_root = Path(__file__).resolve().parents[3]
    env = dict(
        os.environ,
        PYTHONPATH=f"{repo_root / 'src'}:{repo_root / 'experiments'}:{repo_root / 'scripts'}",
    )
    requests = "\n".join([
        json.dumps({"protocol_version": 1, "request_id": "r1", "operation": "search_hybrid", "arguments": {"query": "arabesque"}}),
        json.dumps({"protocol_version": 1, "request_id": "r2", "operation": "search_video", "arguments": {"query": "a dancer turns"}}),
    ]) + "\n"
    proc = subprocess.run(
        [
            sys.executable, "-m", "vip_fvs.bridge",
            "--manifest", str(fixtures["manifest_path"]),
            "--index-root", str(fixtures["index_root"]),
            "--fake-embedder",
            "--collections-db", str(fixtures["collections_db"]),
        ],
        input=requests,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    lines = [json.loads(line) for line in proc.stdout.strip().splitlines()]
    assert lines[0]["result"]["status"] == "UNAVAILABLE"
    assert lines[0]["result"]["error_code"] == "HYBRID_SEARCH_UNCONFIGURED"
    assert lines[1]["result"]["status"] == "UNAVAILABLE"
    assert lines[1]["result"]["error_code"] == "VIDEO_SEARCH_UNCONFIGURED"


def test_d_t02_t03_t04_t08_bridge_subprocess_hybrid_and_video(tmp_path):
    fixtures = _build_desktop_fixtures(tmp_path)
    repo_root = Path(__file__).resolve().parents[3]
    env = dict(
        os.environ,
        PYTHONPATH=f"{repo_root / 'src'}:{repo_root / 'experiments'}:{repo_root / 'scripts'}",
    )
    requests = "\n".join([
        json.dumps({"protocol_version": 1, "request_id": "r_dense", "operation": "search", "arguments": {"query": "arabesque", "top_k": 2}}),
        json.dumps({"protocol_version": 1, "request_id": "r_hybrid", "operation": "search_hybrid", "arguments": {"query": "arabesque", "top_k": 5, "per_query_top_k": 2}}),
        json.dumps({"protocol_version": 1, "request_id": "r_video", "operation": "search_video", "arguments": {"query": "a dancer turns", "top_k": 5}}),
        json.dumps({"protocol_version": 1, "request_id": "r_override", "operation": "search_hybrid", "arguments": {"query": "arabesque", "expected_snapshot_sha256": "f" * 64}}),
    ]) + "\n"
    proc = subprocess.run(
        [
            sys.executable, "-m", "vip_fvs.bridge",
            "--manifest", str(fixtures["manifest_path"]),
            "--source-manifest-json", str(fixtures["source_manifest_path"]),
            "--attribute-verified-occurrences",
            "--index-root", str(fixtures["index_root"]),
            "--fake-embedder",
            "--collections-db", str(fixtures["collections_db"]),
            "--hybrid-config-json", str(fixtures["hybrid_cfg_path"]),
            "--video-config-json", str(fixtures["video_cfg_path"]),
        ],
        input=requests,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    lines = [json.loads(line) for line in proc.stdout.strip().splitlines()]
    assert lines[0]["status"] == "OK"
    assert lines[1]["result"]["status"] == "HYBRID"
    assert {c["source_sample_pts"] for c in lines[1]["result"]["candidates"]} == {0, 1000, 2000}
    assert lines[2]["result"]["status"] == "OK"
    assert lines[2]["result"]["representation_kind"] == "VIDEO_WINDOW"
    assert lines[3]["status"] == "ERROR"
    assert lines[3]["error_code"] == "BRIDGE_ARGUMENTS_INVALID"


@pytest.mark.skipif(importlib.util.find_spec("mcp") is None, reason="mcp SDK not installed")
def test_d_t05_t06_three_interface_parity_desktop_cli_mcp(tmp_path):
    import anyio
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client

    fixtures = _build_desktop_fixtures(tmp_path)
    repo_root = Path(__file__).resolve().parents[3]
    env = dict(
        os.environ,
        PYTHONPATH=f"{repo_root / 'src'}:{repo_root / 'experiments'}:{repo_root / 'scripts'}",
        VIP_FVS_HYBRID_CONFIG=str(fixtures["hybrid_cfg_path"]),
        VIP_FVS_VIDEO_CONFIG=str(fixtures["video_cfg_path"]),
    )

    # 1. Desktop bridge subprocess
    bridge_reqs = "\n".join([
        json.dumps({"protocol_version": 1, "request_id": "b_pt", "operation": "search_hybrid", "arguments": {"query": "arabesque", "top_k": 5, "per_query_top_k": 2}}),
        json.dumps({"protocol_version": 1, "request_id": "b_vid", "operation": "search_video", "arguments": {"query": "a dancer turns", "top_k": 5}}),
    ]) + "\n"
    bridge_proc = subprocess.run(
        [
            sys.executable, "-m", "vip_fvs.bridge",
            "--manifest", str(fixtures["manifest_path"]),
            "--source-manifest-json", str(fixtures["source_manifest_path"]),
            "--attribute-verified-occurrences",
            "--index-root", str(fixtures["index_root"]),
            "--fake-embedder",
            "--collections-db", str(fixtures["collections_db"]),
            "--hybrid-config-json", str(fixtures["hybrid_cfg_path"]),
            "--video-config-json", str(fixtures["video_cfg_path"]),
        ],
        input=bridge_reqs,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    b_pt, b_vid = [json.loads(line)["result"] for line in bridge_proc.stdout.strip().splitlines()]

    # 2. CLI subprocess
    cli_pt = json.loads(subprocess.run(
        [
            sys.executable, "-m", "vip_fvs.cli", "query-multi",
            "--manifest", str(fixtures["manifest_path"]),
            "--source-manifest-json", str(fixtures["source_manifest_path"]),
            "--attribute-verified-occurrences",
            "--index-root", str(fixtures["index_root"]),
            "--fake-embedder",
            "--query", "arabesque",
            "--top-k", "5",
            "--per-query-top-k", "2",
            "--hybrid",
        ],
        env=env, capture_output=True, text=True, check=True,
    ).stdout)
    cli_vid = json.loads(subprocess.run(
        [
            sys.executable, "-m", "vip_fvs.cli", "query-video",
            "--query", "a dancer turns",
            "--index-root", str(fixtures["video_root"]),
            "--generation-id", fixtures["video_identity"].video_generation_id,
            "--revision-id", fixtures["video_identity"].video_revision_id,
            "--admission-receipt-sha256", fixtures["video_trust"].admission_receipt_sha256,
            "--runtime-profile", fixtures["video_profile"].profile_id,
        ],
        env=env, capture_output=True, text=True, check=True,
    ).stdout)

    # 3. Native MCP subprocess
    mcp_results = {}

    async def _run_mcp():
        params = StdioServerParameters(
            command=sys.executable,
            args=[
                "-m", "vip_fvs.mcp_server",
                "--manifest", str(fixtures["manifest_path"]),
                "--index-root", str(fixtures["index_root"]),
                "--fake-embedder",
                "--source-manifest-json", str(fixtures["source_manifest_path"]),
                "--attribute-verified-occurrences",
            ],
            env=env,
        )
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as session:
                await session.initialize()
                mcp_results["pt"] = json.loads((await session.call_tool("search_hybrid", {"query": "arabesque", "top_k": 5, "per_query_top_k": 2})).content[0].text)
                mcp_results["vid"] = json.loads((await session.call_tool("search_video", {"query": "a dancer turns", "top_k": 5})).content[0].text)

    anyio.run(_run_mcp)
    m_pt, m_vid = mcp_results["pt"], mcp_results["vid"]

    # Point parity across Bridge, CLI, MCP (D-R08: cardinality, ordering, lexical-only retention)
    assert b_pt["status"] == cli_pt["status"] == m_pt["status"] == "HYBRID"
    assert b_pt["representation_kind"] == cli_pt["representation_kind"] == m_pt["representation_kind"] == "POINT"
    assert len(b_pt["candidates"]) == len(cli_pt["candidates"]) == len(m_pt["candidates"]) > 0
    expected_pt_ranks = list(range(1, len(b_pt["candidates"]) + 1))
    assert [c["rank"] for c in b_pt["candidates"]] == expected_pt_ranks
    assert [c["rank"] for c in cli_pt["candidates"]] == expected_pt_ranks
    assert [c["rank"] for c in m_pt["candidates"]] == expected_pt_ranks
    assert any(not c["has_dense_evidence"] and c["has_lexical_evidence"] for c in b_pt["candidates"])
    for b_c, c_c, m_c in zip(b_pt["candidates"], cli_pt["candidates"], m_pt["candidates"]):
        assert b_c["source_revision_id"] == c_c["source_revision_id"] == m_c["source_revision_id"]
        assert b_c["occurrence_id"] == c_c["occurrence_id"] == m_c["occurrence_id"]
        assert b_c["source_sample_pts"] == c_c["source_sample_pts"] == m_c["source_sample_pts"]
        assert b_c["source_timebase_num"] == c_c["source_timebase_num"] == m_c["source_timebase_num"]
        assert b_c["source_timebase_den"] == c_c["source_timebase_den"] == m_c["source_timebase_den"]
        assert b_c["selected_stream_index"] == c_c["selected_stream_index"] == m_c["selected_stream_index"]
        assert b_c["channel_ranks"] == c_c["channel_ranks"] == m_c["channel_ranks"]
        assert abs(b_c["score"] - c_c["score"]) < 1e-9 and abs(c_c["score"] - m_c["score"]) < 1e-9
        assert b_c["evidence_class"] == c_c["evidence_class"] == m_c["evidence_class"] == "MATCHED"
        assert b_c["binding_eligible"] is c_c["binding_eligible"] is m_c["binding_eligible"] is False

    # Video parity across Bridge, CLI, MCP (D-R08: cardinality, ordering)
    assert b_vid["status"] == cli_vid["status"] == m_vid["status"] == "OK"
    assert b_vid["representation_kind"] == cli_vid["representation_kind"] == m_vid["representation_kind"] == "VIDEO_WINDOW"
    assert len(b_vid["hits"]) == len(cli_vid["hits"]) == len(m_vid["hits"]) > 0
    expected_vid_ranks = list(range(1, len(b_vid["hits"]) + 1))
    assert [h["rank"] for h in b_vid["hits"]] == expected_vid_ranks
    assert [h["rank"] for h in cli_vid["hits"]] == expected_vid_ranks
    assert [h["rank"] for h in m_vid["hits"]] == expected_vid_ranks
    for b_h, c_h, m_h in zip(b_vid["hits"], cli_vid["hits"], m_vid["hits"]):
        assert b_h["source_sha256"] == c_h["source_sha256"] == m_h["source_sha256"]
        assert b_h["stream_index"] == c_h["stream_index"] == m_h["stream_index"]
        assert b_h["start_pts"] == c_h["start_pts"] == m_h["start_pts"]
        assert b_h["end_pts_exclusive"] == c_h["end_pts_exclusive"] == m_h["end_pts_exclusive"]
        assert b_h["timebase_num"] == c_h["timebase_num"] == m_h["timebase_num"]
        assert b_h["timebase_den"] == c_h["timebase_den"] == m_h["timebase_den"]
        assert b_h["window_fingerprint"] == c_h["window_fingerprint"] == m_h["window_fingerprint"]
        assert abs(b_h["score"] - c_h["score"]) < 1e-9 and abs(c_h["score"] - m_h["score"]) < 1e-9
        assert b_h["evidence_class"] == c_h["evidence_class"] == m_h["evidence_class"] == "MATCHED"
        assert b_h["binding_eligible"] is c_h["binding_eligible"] is m_h["binding_eligible"] is False


def test_desktop_bridge_capability_inventory_and_video_runtime_fingerprint(tmp_path: Path):
    import argparse
    from types import SimpleNamespace
    from vip_fvs.bridge import _startup_config_fingerprint
    from vip_fvs.cli import _product_runtime
    from vip_fvs.source_adapter import load_multi_source_manifest
    from vip_fvs.trusted_discovery_context import build_trusted_discovery_context, load_trusted_video_config

    fixtures = _build_desktop_fixtures(tmp_path)
    manifest = load_multi_source_manifest(fixtures["manifest_path"])
    runtime, _ = _product_runtime(
        argparse.Namespace(
            fake_embedder=True,
            model_profile_json=None,
            model_root=None,
            model_identity=None,
            model_revision=None,
            weights_sha256=None,
            pilot_authorization=None,
            output_root=None,
        ),
        index_operation=False,
    )
    unconfigured_ctx = build_trusted_discovery_context(
        index_root=fixtures["index_root"],
        manifest=manifest,
        runtime=runtime,
        semantic_space=runtime.semantic_space,
        engine=PersistentLocalSemanticIndexEngine(),
        source_manifest_paths=(fixtures["source_manifest_path"],),
        allow_verified_multi_occurrence_attribution=True,
    )
    unconfigured_server = BridgeServer(unconfigured_ctx, fixtures["collections_db"], video_config=None)
    unconfigured_inv = json.loads(
        unconfigured_server.handle_line(
            json.dumps({"protocol_version": 1, "request_id": "inv-0", "operation": "index_manager", "arguments": {}}).encode("utf-8")
        )
    )
    assert unconfigured_inv["status"] == "OK"
    assert unconfigured_inv["result"]["capabilities"] == {
        "dense": True,
        "hybrid": False,
        "video": False,
    }

    configured_ctx = build_trusted_discovery_context(
        index_root=fixtures["index_root"],
        manifest=manifest,
        runtime=runtime,
        semantic_space=runtime.semantic_space,
        engine=PersistentLocalSemanticIndexEngine(),
        source_manifest_paths=(fixtures["source_manifest_path"],),
        allow_verified_multi_occurrence_attribution=True,
        hybrid_config_path=fixtures["hybrid_cfg_path"],
    )
    video_cfg = load_trusted_video_config(fixtures["video_cfg_path"])
    configured_server = BridgeServer(configured_ctx, fixtures["collections_db"], video_config=video_cfg)
    configured_inv = json.loads(
        configured_server.handle_line(
            json.dumps({"protocol_version": 1, "request_id": "inv-1", "operation": "index_manager", "arguments": {}}).encode("utf-8")
        )
    )
    assert configured_inv["status"] == "OK"
    assert configured_inv["result"]["capabilities"] == {
        "dense": True,
        "hybrid": True,
        "video": True,
    }

    fp_a = _startup_config_fingerprint(configured_ctx, str(fixtures["collections_db"]), None, video_config=video_cfg)
    from vip_fvs.local_semantic import CheckedSyntheticEG2Runtime, SyntheticEG2Profile

    base_profile = video_cfg["runtime"].profile
    alt_profile = SyntheticEG2Profile(
        profile_id=base_profile.profile_id,
        model_identity=base_profile.model_identity,
        processor_identity=base_profile.processor_identity,
        encoder_contract_id=base_profile.encoder_contract_id,
        preprocessing_id=base_profile.preprocessing_id,
        dimension=base_profile.dimension,
        normalization_tolerance=base_profile.normalization_tolerance,
        sampling_policy_id=base_profile.sampling_policy_id,
        sampling_policy_version=base_profile.sampling_policy_version + 1,
        window_construction_id=base_profile.window_construction_id,
        stream_selection_policy_id=base_profile.stream_selection_policy_id,
        source_time_policy_id=base_profile.source_time_policy_id,
        runtime_identity=base_profile.runtime_identity,
        d01_fingerprint=base_profile.d01_fingerprint,
    )
    alt_video_cfg = dict(video_cfg)
    alt_video_cfg["runtime"] = CheckedSyntheticEG2Runtime(
        profile=alt_profile,
        text_encoder=video_cfg["runtime"].text_encoder,
        video_encoder=video_cfg["runtime"].video_encoder,
    )
    fp_b = _startup_config_fingerprint(configured_ctx, str(fixtures["collections_db"]), None, video_config=alt_video_cfg)
    assert fp_a != fp_b

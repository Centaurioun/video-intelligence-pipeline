"""Behavioral closure tests N-T01..N-T13 for Ruling VIP07-PRODUCT-FRONTIER-20261206-031."""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from tests.vip_fvs.integration.test_video_serving import _persist_admitted_synthetic_revision
from tests.vip_fvs.integration.test_w2_trust_challenges import _setup_fixture
from vip_fvs.hybrid_product_serving import search_admitted_points_hybrid
from vip_fvs.hybrid_retrieval import HybridUnavailable
from vip_fvs.lexical_sidecar import LexicalSidecar
from vip_fvs.point_metadata_snapshot import (
    build_point_metadata_snapshot,
    materialize_point_lexical_sidecar,
)
from vip_fvs.source_adapter import MultiSourceManifest, _canonical_manifest_bytes, _manifest_body


def test_n_t01_atomic_sidecar_validation_and_search_single_transaction(monkeypatch, tmp_path):
    context, scope, records, _paths, m_dig, att = _setup_fixture(tmp_path)
    snapshot = build_point_metadata_snapshot(
        scope, records, manifest_digest=m_dig, expected_attestation_sha256=att,
    )
    sidecar_dir = tmp_path / "sidecars"
    sidecar_path = sidecar_dir / "points.fts5.sqlite"
    materialize_point_lexical_sidecar(
        context,
        snapshot,
        expected_snapshot_sha256=snapshot.snapshot_digest,
        sidecar_path=sidecar_path,
        storage_root=sidecar_dir,
    )
    search_calls = []
    orig_search = LexicalSidecar.search

    def _spy_search(self, query, **kwargs):
        search_calls.append(kwargs)
        return orig_search(self, query, **kwargs)

    monkeypatch.setattr(LexicalSidecar, "search", _spy_search)
    result = search_admitted_points_hybrid(
        query="arabesque",
        context=context,
        sidecar_path=sidecar_path,
        sidecar_storage_root=sidecar_dir,
        expected_snapshot_sha256=snapshot.snapshot_digest,
        snapshot=snapshot,
        top_k=5,
        per_query_top_k=2,
    )
    assert result["status"] == "HYBRID"
    assert len(search_calls) == 1
    assert "expected_records" in search_calls[0]
    assert search_calls[0]["expected_records"] is not None


def test_n_t02_dynamic_activation_catalog_refused_in_hybrid(tmp_path):
    context, scope, records, _paths, m_dig, att = _setup_fixture(tmp_path)
    snapshot = build_point_metadata_snapshot(
        scope, records, manifest_digest=m_dig, expected_attestation_sha256=att,
    )
    catalog_ctx = replace(context, activation_slot_id="archive")
    with pytest.raises(HybridUnavailable, match="HYBRID_DYNAMIC_ACTIVATION_CATALOG_UNSUPPORTED"):
        search_admitted_points_hybrid(
            query="arabesque",
            context=catalog_ctx,
            sidecar_path=None,
            sidecar_storage_root=None,
            expected_snapshot_sha256=snapshot.snapshot_digest,
            snapshot=snapshot,
        )


def test_n_t03_cli_hybrid_stream_index_zero_refused(monkeypatch, capsys, tmp_path):
    import vip_fvs.cli as cli
    import hashlib
    from gate0.identity import opaque_id

    context, scope, records, _paths, _m_dig, _att = _setup_fixture(tmp_path, schema_version=1)
    sm_doc = {
        "records": list(context.inventory_payloads[0].source_records),
        "revision_ids": [scope.revision_id],
    }
    sm_bytes = _canonical_manifest_bytes(sm_doc)
    sm_digest = hashlib.sha256(sm_bytes).hexdigest()
    sm_artifact_id = opaque_id("artifact", {"type": "source_manifest.json", "digest": sm_digest})
    bound_entry = replace(
        context.manifest.entries[0],
        inventory_artifact_id=sm_artifact_id,
        inventory_payload_digest=sm_digest,
    )
    bound_manifest_body = _manifest_body((bound_entry,))
    bound_manifest_digest = hashlib.sha256(_canonical_manifest_bytes(bound_manifest_body)).hexdigest()
    bound_manifest_body["manifest_digest"] = bound_manifest_digest
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_bytes(_canonical_manifest_bytes(bound_manifest_body))

    snapshot = build_point_metadata_snapshot(scope, records, manifest_digest=bound_manifest_digest)
    hybrid_cfg = tmp_path / "hybrid_trust.json"
    hybrid_cfg.write_text(
        json.dumps({
            "expected_snapshot_sha256": snapshot.snapshot_digest,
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
        "--index-root", str(context.index_root),
        "--query", "arabesque",
        "--stream-index", "0",
        "--hybrid",
    ])
    assert rc == 1
    out = json.loads(capsys.readouterr().out)
    assert out["error"] == "HYBRID_METADATA_FILTER_UNSUPPORTED"


def test_n_t04_n_t05_exact_term_provenance_controlled_and_not_mislabeled(tmp_path):
    context, scope, records, _paths, m_dig, att = _setup_fixture(tmp_path)
    # Record 2 has exact canonical term "arabesque"
    snapshot = build_point_metadata_snapshot(
        scope, records, manifest_digest=m_dig, expected_attestation_sha256=att,
    )
    sidecar_dir = tmp_path / "sidecars"
    sidecar_path = sidecar_dir / "points.fts5.sqlite"
    materialize_point_lexical_sidecar(
        context,
        snapshot,
        expected_snapshot_sha256=snapshot.snapshot_digest,
        sidecar_path=sidecar_path,
        storage_root=sidecar_dir,
    )
    res_exact = search_admitted_points_hybrid(
        query="arabesque",
        context=context,
        sidecar_path=sidecar_path,
        sidecar_storage_root=sidecar_dir,
        expected_snapshot_sha256=snapshot.snapshot_digest,
        snapshot=snapshot,
        top_k=5,
        per_query_top_k=2,
    )
    by_pts = {c["source_sample_pts"]: c for c in res_exact["candidates"]}
    assert by_pts[2000]["exact_term_matches"] == ["arabesque"]
    assert by_pts[2000]["exact_term_provenance"] == [["arabesque", "terminology:CANONICAL:arabesque"]]

    # Ambiguous query "pile" / "plie" or ordinary non-terminology query "finale" must NOT claim exact_term_matches
    res_ord = search_admitted_points_hybrid(
        query="finale",
        context=context,
        sidecar_path=sidecar_path,
        sidecar_storage_root=sidecar_dir,
        expected_snapshot_sha256=snapshot.snapshot_digest,
        snapshot=snapshot,
        top_k=5,
        per_query_top_k=2,
    )
    res_ord = search_admitted_points_hybrid(
        query="finale",
        context=context,
        sidecar_path=sidecar_path,
        sidecar_storage_root=sidecar_dir,
        expected_snapshot_sha256=snapshot.snapshot_digest,
        snapshot=snapshot,
        top_k=5,
        per_query_top_k=2,
    )
    by_pts_ord = {c["source_sample_pts"]: c for c in res_ord["candidates"]}
    assert by_pts_ord[2000]["exact_term_matches"] == []
    assert by_pts_ord[2000]["exact_term_provenance"] == []

    # Ambiguous terminology query "pile" must NOT claim exact_term_matches
    ambig_records = [
        records[0],
        records[1],
        replace(records[2], text="dancer performs a pile step"),
    ]
    ambig_snap = build_point_metadata_snapshot(
        scope, ambig_records, manifest_digest=m_dig, expected_attestation_sha256=att,
    )
    ambig_sidecar_dir = tmp_path / "ambig_sidecars"
    ambig_sidecar_path = ambig_sidecar_dir / "points.fts5.sqlite"
    materialize_point_lexical_sidecar(
        context,
        ambig_snap,
        expected_snapshot_sha256=ambig_snap.snapshot_digest,
        sidecar_path=ambig_sidecar_path,
        storage_root=ambig_sidecar_dir,
    )
    res_ambig = search_admitted_points_hybrid(
        query="pile",
        context=context,
        sidecar_path=ambig_sidecar_path,
        sidecar_storage_root=ambig_sidecar_dir,
        expected_snapshot_sha256=ambig_snap.snapshot_digest,
        snapshot=ambig_snap,
        top_k=5,
        per_query_top_k=2,
    )
    assert res_ambig["terminology"]["status"] == "AMBIGUOUS"
    by_pts_ambig = {c["source_sample_pts"]: c for c in res_ambig["candidates"]}
    assert by_pts_ambig[2000]["exact_term_matches"] == []
    assert by_pts_ambig[2000]["exact_term_provenance"] == []


def test_w4_r01_r02_checked_non_synthetic_point_runtime_refused_before_embedding(tmp_path):
    import numpy as np
    from vip_fvs.local_semantic import checked_runtime

    context, scope, records, _paths, m_dig, att = _setup_fixture(tmp_path)
    snapshot = build_point_metadata_snapshot(
        scope, records, manifest_digest=m_dig, expected_attestation_sha256=att,
    )
    embed_calls = []
    non_synthetic_rt = checked_runtime(
        semantic_space=context.semantic_space,
        text_embedder=lambda texts: (
            embed_calls.append(tuple(texts))
            or (_ for _ in ()).throw(AssertionError("embedding must not run"))
        ),
        image_embedder=lambda images: np.array([[1.0, 0.0] for _ in images], dtype=np.float32),
        fake=False,
        runtime_identity=scope.runtime_identity,
    )
    non_synth_ctx = replace(context, runtime=non_synthetic_rt)
    with pytest.raises(ValueError, match="HYBRID_SYNTHETIC_RUNTIME_REQUIRED"):
        search_admitted_points_hybrid(
            query="arabesque",
            context=non_synth_ctx,
            sidecar_path=None,
            sidecar_storage_root=None,
            expected_snapshot_sha256=snapshot.snapshot_digest,
            snapshot=snapshot,
        )
    assert embed_calls == []

    # W4-R02: Checked synthetic runtime (fake=True) remains supported
    synth_rt = checked_runtime(
        semantic_space=context.semantic_space,
        text_embedder=context.runtime.text_embedder,
        image_embedder=context.runtime.image_embedder,
        fake=True,
        runtime_identity=context.runtime.runtime_identity,
    )
    synth_ctx = replace(context, runtime=synth_rt)
    res = search_admitted_points_hybrid(
        query="arabesque",
        context=synth_ctx,
        sidecar_path=None,
        sidecar_storage_root=None,
        expected_snapshot_sha256=snapshot.snapshot_digest,
        snapshot=snapshot,
        top_k=5,
        per_query_top_k=2,
    )
    assert res["status"] == "DENSE_ONLY"


def test_n_t06_incompatible_runtime_refused_before_retrieval(tmp_path):
    context, scope, records, _paths, m_dig, att = _setup_fixture(tmp_path)
    snapshot = build_point_metadata_snapshot(
        scope, records, manifest_digest=m_dig, expected_attestation_sha256=att,
    )
    bad_ctx = replace(context, runtime="not-a-checked-runtime")
    with pytest.raises(ValueError, match="HYBRID_CHECKED_RUNTIME_REQUIRED"):
        search_admitted_points_hybrid(
            query="arabesque",
            context=bad_ctx,
            sidecar_path=None,
            sidecar_storage_root=None,
            expected_snapshot_sha256=snapshot.snapshot_digest,
            snapshot=snapshot,
        )


def test_n_t07_unsafe_public_identifier_refused(tmp_path):
    context, scope, records, _paths, m_dig, att = _setup_fixture(tmp_path)
    bad_occ_rec = replace(records[2], occurrence_id="/private/secret/occ")
    bad_snapshot = build_point_metadata_snapshot(
        scope, [records[0], records[1], bad_occ_rec], manifest_digest=m_dig, expected_attestation_sha256=att,
    )
    with pytest.raises(ValueError, match="HYBRID_PUBLIC_RESPONSE_UNSAFE_IDENTIFIER"):
        search_admitted_points_hybrid(
            query="arabesque",
            context=context,
            sidecar_path=None,
            sidecar_storage_root=None,
            expected_snapshot_sha256=bad_snapshot.snapshot_digest,
            snapshot=bad_snapshot,
        )


@pytest.mark.skipif(importlib.util.find_spec("mcp") is None, reason="mcp SDK not installed in this environment")
def test_n_t08_to_n_t13_native_mcp_stdio_startup_and_parity(tmp_path):
    import anyio
    import hashlib
    import numpy as np
    import vip_fvs.cli as cli
    from gate0.identity import opaque_id
    from gate0.inventory import ProbeEvidence, SourceOccurrence, build_inventory
    from gate0.policy import PolicyDecision
    from mcp.client.session import ClientSession
    from mcp.client.stdio import StdioServerParameters, stdio_client
    from persistent_local_index.model_space import build_generation_spec
    from persistent_local_index.storage import (
        PersistedSample,
        append_source_segment,
        connect_db,
        open_or_create_generation,
    )
    from vip_fvs.discovery_service import DiscoveryExecutionContext
    from vip_fvs.lexical_sidecar import LexicalScope
    from vip_fvs.multi_source_index import _manifest_binding, _persist_manifest_binding
    from vip_fvs.point_metadata_snapshot import PointMetadataSnapshotRecord
    from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine
    from vip_fvs.source_adapter import SourceManifestEntry

    # 1. Setup persisted video index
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

    # 2. Setup persisted hybrid point index using real cli._fake_runtime()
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

    repo_root = Path(__file__).resolve().parents[3]
    env = dict(
        os.environ,
        PYTHONPATH=f"{repo_root / 'src'}:{repo_root / 'experiments'}:{repo_root / 'scripts'}",
        VIP_FVS_HYBRID_CONFIG=str(hybrid_cfg_path),
        VIP_FVS_VIDEO_CONFIG=str(video_cfg_path),
    )

    async def _run_stdio():
        params = StdioServerParameters(
            command=sys.executable,
            args=[
                "-m",
                "vip_fvs.mcp_server",
                "--manifest", str(manifest_path),
                "--index-root", str(index_root),
                "--fake-embedder",
                "--source-manifest-json", str(source_manifest_path),
                "--attribute-verified-occurrences",
            ],
            env=env,
        )
        async with stdio_client(params) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                tools_res = await session.list_tools()
                tool_names = {t.name for t in tools_res.tools}
                assert {"search", "search_intelligence", "similarity", "candidate_detail", "search_hybrid", "search_video"} <= tool_names

                # N-T11/N-T12: Hybrid point search
                hybrid_res = await session.call_tool("search_hybrid", {"query": "arabesque", "top_k": 5, "per_query_top_k": 2})
                assert not hybrid_res.isError
                hybrid_data = json.loads(hybrid_res.content[0].text)
                assert hybrid_data["status"] == "HYBRID"
                assert {c["source_sample_pts"] for c in hybrid_data["candidates"]} == {0, 1000, 2000}

                # N-T11/N-T12: Video search
                video_res = await session.call_tool("search_video", {"query": "a dancer turns", "top_k": 5})
                assert not video_res.isError
                video_data = json.loads(video_res.content[0].text)
                assert video_data["status"] == "OK"
                assert video_data["representation_kind"] == "VIDEO_WINDOW"
                assert len(video_data["hits"]) >= 1

                # N-T13: Request-controlled trust overrides refused
                override_res = await session.call_tool("search_hybrid", {"query": "arabesque", "expected_snapshot_sha256": "f" * 64})
                assert override_res.isError

                # W4-R03: Native CLI/MCP hybrid point parity
                cli_proc_pt = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "vip_fvs.cli",
                        "query-multi",
                        "--manifest", str(manifest_path),
                        "--source-manifest-json", str(source_manifest_path),
                        "--attribute-verified-occurrences",
                        "--index-root", str(index_root),
                        "--fake-embedder",
                        "--query", "arabesque",
                        "--top-k", "5",
                        "--per-query-top-k", "2",
                        "--hybrid",
                    ],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                cli_pt = json.loads(cli_proc_pt.stdout)
                assert hybrid_data["status"] == cli_pt["status"] == "HYBRID"
                assert hybrid_data["representation_kind"] == cli_pt["representation_kind"] == "POINT"
                assert hybrid_data["metadata_snapshot_id"] == cli_pt["metadata_snapshot_id"]
                assert len(hybrid_data["candidates"]) == len(cli_pt["candidates"]) == 3
                for m_c, c_c in zip(hybrid_data["candidates"], cli_pt["candidates"]):
                    assert m_c["source_revision_id"] == c_c["source_revision_id"]
                    assert m_c["occurrence_id"] == c_c["occurrence_id"]
                    assert m_c["source_sample_pts"] == c_c["source_sample_pts"]
                    assert m_c["source_timebase_num"] == c_c["source_timebase_num"]
                    assert m_c["source_timebase_den"] == c_c["source_timebase_den"]
                    assert m_c["selected_stream_index"] == c_c["selected_stream_index"]
                    assert m_c["channel_ranks"] == c_c["channel_ranks"]
                    assert abs(m_c["score"] - c_c["score"]) < 1e-9
                    assert m_c["evidence_class"] == c_c["evidence_class"] == "MATCHED"
                    assert m_c["binding_eligible"] is c_c["binding_eligible"] is False

                # W4-R04: Native CLI/MCP ordered-video parity
                cli_proc_vid = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "vip_fvs.cli",
                        "query-video",
                        "--query", "a dancer turns",
                        "--index-root", str(video_root),
                        "--generation-id", identity.video_generation_id,
                        "--revision-id", identity.video_revision_id,
                        "--admission-receipt-sha256", trust.admission_receipt_sha256,
                        "--runtime-profile", profile.profile_id,
                    ],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=True,
                )
                cli_vid = json.loads(cli_proc_vid.stdout)
                assert video_data["status"] == cli_vid["status"] == "OK"
                assert video_data["representation_kind"] == cli_vid["representation_kind"] == "VIDEO_WINDOW"
                assert video_data["generation_id"] == cli_vid["generation_id"]
                assert video_data["revision_id"] == cli_vid["revision_id"]
                assert len(video_data["hits"]) == len(cli_vid["hits"])
                for m_h, c_h in zip(video_data["hits"], cli_vid["hits"]):
                    assert m_h["source_sha256"] == c_h["source_sha256"]
                    assert m_h["stream_index"] == c_h["stream_index"]
                    assert m_h["start_pts"] == c_h["start_pts"]
                    assert m_h["end_pts_exclusive"] == c_h["end_pts_exclusive"]
                    assert m_h["timebase_num"] == c_h["timebase_num"]
                    assert m_h["timebase_den"] == c_h["timebase_den"]
                    assert m_h["window_fingerprint"] == c_h["window_fingerprint"]
                    assert abs(m_h["score"] - c_h["score"]) < 1e-9
                    assert m_h["evidence_class"] == c_h["evidence_class"] == "MATCHED"
                    assert m_h["binding_eligible"] is c_h["binding_eligible"] is False

        # W4-R06: Disabled MCP tools are not advertised
        env_no_video = dict(env)
        env_no_video.pop("VIP_FVS_VIDEO_CONFIG", None)
        params_no_video = StdioServerParameters(
            command=sys.executable,
            args=[
                "-m",
                "vip_fvs.mcp_server",
                "--manifest", str(manifest_path),
                "--index-root", str(index_root),
                "--fake-embedder",
            ],
            env=env_no_video,
        )
        async with stdio_client(params_no_video) as (r2, w2):
            async with ClientSession(r2, w2) as sess2:
                await sess2.initialize()
                tools_no_vid = {t.name for t in (await sess2.list_tools()).tools}
                assert "search_video" not in tools_no_vid
                assert {"search", "search_intelligence", "similarity", "candidate_detail", "search_hybrid"} <= tools_no_vid

    anyio.run(_run_stdio)

"""Behavioral trust, lifecycle, and CLI integration tests (W2-R01..W2-R14)."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import pytest

from gate0.inventory import ProbeEvidence, SourceOccurrence, build_inventory
from gate0.policy import PolicyDecision
from persistent_local_index.generation_provenance import (
    GenerationArtifactReceipt,
    artifact_set,
    write_generation_review_attestation,
)
from persistent_local_index.model_space import build_generation_spec, canonical_json
from persistent_local_index.search import MetadataFilter
from persistent_local_index.storage import (
    PersistedSample,
    _V2_WRITE_PERMIT,
    append_source_segment,
    connect_db,
    open_or_create_generation,
)
from vip_fvs.discovery_service import DiscoveryExecutionContext
from vip_fvs.hybrid_product_serving import search_admitted_points_hybrid
from vip_fvs.hybrid_retrieval import HybridUnavailable
from vip_fvs.lexical_sidecar import LexicalScope, LexicalSidecar, SidecarState
from vip_fvs.local_semantic import checked_runtime
from vip_fvs.point_metadata_snapshot import (
    PointMetadataSnapshotRecord,
    build_point_metadata_snapshot,
    materialize_point_lexical_sidecar,
    verify_canonical_point_evidence,
)
from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine, SemanticSpace
from vip_fvs.source_adapter import (
    MultiSourceManifest,
    SourceManifestEntry,
    _canonical_manifest_bytes,
    _manifest_body,
)


def _setup_fixture(tmp_path: Path, *, schema_version: int = 2, attest: bool = True):
    source_path = tmp_path / "ballet_rehearsal.mp4"
    payload = b"synthetic-ballet-source-bytes"
    source_path.write_bytes(payload)
    source_sha256 = hashlib.sha256(payload).hexdigest()
    revision_id = "rev-ballet-1"
    occurrence_id = "occ-ballet-1"

    authorization = PolicyDecision(
        "policy-ballet-1",
        (revision_id,),
        "DISCOVER",
        "SYNTHETIC",
        ("source_manifest", "discovery_authorization"),
        "LOCAL_ONLY",
        "LOCAL",
        "2030-01-01T00:00:00Z",
        None,
        "e" * 64,
        "ALLOW",
        True,
    )
    inventory = build_inventory(
        (SourceOccurrence(occurrence_id, revision_id, "content-ballet-1", source_path),),
        {revision_id: ProbeEvidence({"streams": [{"index": 0, "codec_type": "video"}]}, (1, 1000))},
        authorization,
        now="2026-12-01T00:00:00Z",
    )
    entry = SourceManifestEntry(
        revision_id,
        "content-ballet-1",
        source_path,
        source_sha256,
        0,
        "unique_probe",
        inventory.inventory_digest,
        authorization.policy_decision_id,
        "PRESERVED",
        None,
        None,
        occurrence_id,
        "VERIFIED",
    )
    manifest_digest = hashlib.sha256(_canonical_manifest_bytes(_manifest_body((entry,)))).hexdigest()
    manifest = MultiSourceManifest((entry,), manifest_digest)

    space = SemanticSpace(
        model_identity="fixture-model",
        frozen_revision="revision-1",
        weights_sha256="a" * 64,
        processor_digest="b" * 64,
        image_preprocessing_digest="c" * 64,
        text_preprocessing_contract="text-v1",
        embedding_dim=2,
        dtype="float32",
        normalization="l2",
    )
    spec = (
        build_generation_spec(space, schema_version=2, provenance_contract_version=1)
        if schema_version == 2
        else build_generation_spec(space, schema_version=1)
    )
    permit = _V2_WRITE_PERMIT if schema_version == 2 else None
    index_root = tmp_path / "indexes"
    paths = open_or_create_generation(index_root, spec, _v2_write_permit=permit)
    conn = connect_db(paths, _v2_write_permit=permit)
    try:
        thumb_dir = tmp_path / "thumbs"
        thumb_dir.mkdir(parents=True, exist_ok=True)
        samples = []
        for idx, pts in enumerate((0, 1000, 2000)):
            thumb = thumb_dir / f"thumb_{idx}.png"
            thumb.write_bytes(b"png")
            samples.append(
                PersistedSample(
                    pts=pts,
                    timebase_num=1,
                    timebase_den=1000,
                    pts_time=pts / 1000.0,
                    timestamp_human=f"00:00:0{idx}.000",
                    thumbnail_stage_path=thumb,
                )
            )
        vectors = np.array([[1.0, 0.0], [0.8, 0.6], [0.0, 1.0]], dtype=np.float32)
        append_source_segment(
            paths,
            conn,
            source_sha256=source_sha256,
            source_metadata={
                "source_revision": revision_id,
                "size_bytes": len(payload),
                "codec": "h264",
                "width": 64,
                "height": 64,
                "stream_index": 0,
                "timebase_num": 1,
                "timebase_den": 1000,
                "duration_seconds": 3.0,
            },
            samples=samples,
            normalized_vectors=vectors,
            expected_dim=2,
            _v2_write_permit=permit,
        )
        with conn:
            conn.execute(
                "INSERT INTO source_locations ("
                "path, source_sha256, last_observed_size, "
                "last_observed_mtime_ns, last_observed_at"
                ") VALUES (?, ?, ?, ?, ?)",
                (
                    str(source_path),
                    source_sha256,
                    len(payload),
                    source_path.stat().st_mtime_ns,
                    "2026-12-06T00:00:00Z",
                ),
            )
    finally:
        conn.close()

    expected_attestation = None
    if schema_version == 2 and attest:
        (index_root / "generations" / ".creation.lock").touch(exist_ok=True)
        artifacts, rows, vector_bytes = artifact_set(paths, spec)
        receipt = GenerationArtifactReceipt(
            spec.schema_version,
            1,
            1,
            None,
            None,
            spec.generation_id,
            spec.space_id,
            spec.sampling_policy_id,
            spec.sampling_policy_version,
            spec.sampling_interval_seconds,
            spec.selected_stream_policy,
            spec.space.model_identity,
            spec.space.frozen_revision,
            spec.space.weights_sha256,
            spec.space.processor_digest,
            spec.space.image_preprocessing_digest,
            "runtime-synthetic-w2",
            "cpu",
            "synthetic-test-only-authorization",
            "a" * 40,
            "b" * 64,
            (source_sha256,),
            rows,
            vector_bytes,
            artifacts,
        )
        payload_bytes = canonical_json(asdict(receipt)).encode()
        receipt_sha256 = hashlib.sha256(payload_bytes).hexdigest()
        receipt_path = paths.root / "provenance" / "receipts" / f"{receipt_sha256}.json"
        receipt_path.parent.mkdir(parents=True, exist_ok=True)
        receipt_path.write_bytes(payload_bytes)
        expected_attestation = write_generation_review_attestation(
            paths,
            receipt_sha256,
            reviewer_identity="synthetic-fixture",
            finding="approved: test artifact integrity",
        )

    from vip_fvs.multi_source_index import _manifest_binding, _persist_manifest_binding

    _persist_manifest_binding(index_root, _manifest_binding(manifest, spec.generation_id, spec.space_id))
    runtime = checked_runtime(
        semantic_space=space,
        text_embedder=lambda texts: np.array([[1.0, 0.0] for _ in texts], dtype=np.float32),
        image_embedder=lambda images: np.array([[1.0, 0.0] for _ in images], dtype=np.float32),
        fake=True,
        runtime_identity="runtime-synthetic-w2",
    )
    class _SchemaAwareEngine(PersistentLocalSemanticIndexEngine):
        def build_generation_spec(self, s):
            return spec

    engine = _SchemaAwareEngine()
    context = DiscoveryExecutionContext(
        index_root=index_root,
        manifest=manifest,
        runtime=runtime,
        semantic_space=space,
        engine=engine,
        expected_attestation_sha256=expected_attestation,
        inventory_payloads=(inventory,),
        active_generation_spec=spec,
    )
    scope = LexicalScope(
        generation_id=spec.generation_id,
        revision_id=revision_id,
        representation="POINT",
        semantic_space_id=spec.space_id,
        runtime_identity=runtime.runtime_identity,
    )
    records = [
        PointMetadataSnapshotRecord(
            source_revision_id=revision_id,
            occurrence_id=occurrence_id,
            source_sample_pts=0,
            source_timebase_num=1,
            source_timebase_den=1000,
            selected_stream_index=0,
            occurrence_identity_state="VERIFIED",
            stream_attribution_state="VERIFIED",
            text="stage lighting warmup",
            provenance_ref="manifest:rev-ballet-1#0",
            source_digest=source_sha256,
            lifecycle="ACTIVE",
        ),
        PointMetadataSnapshotRecord(
            source_revision_id=revision_id,
            occurrence_id=occurrence_id,
            source_sample_pts=1000,
            source_timebase_num=1,
            source_timebase_den=1000,
            selected_stream_index=0,
            occurrence_identity_state="VERIFIED",
            stream_attribution_state="VERIFIED",
            text="center stage arabesque extension",
            provenance_ref="manifest:rev-ballet-1#1000",
            source_digest=source_sha256,
            lifecycle="ACTIVE",
        ),
        PointMetadataSnapshotRecord(
            source_revision_id=revision_id,
            occurrence_id=occurrence_id,
            source_sample_pts=2000,
            source_timebase_num=1,
            source_timebase_den=1000,
            selected_stream_index=0,
            occurrence_identity_state="VERIFIED",
            stream_attribution_state="VERIFIED",
            text="soloist arabesque finale",
            provenance_ref="manifest:rev-ballet-1#2000",
            source_digest=source_sha256,
            lifecycle="ACTIVE",
        ),
    ]
    return context, scope, records, paths, manifest_digest, expected_attestation


def test_w2_r01_uncommitted_active_row_refused(tmp_path):
    context, scope, records, paths, _m_dig, att = _setup_fixture(tmp_path)
    # Insert an uncommitted active sample row (row_id = 99 >= committed_rows=3)
    conn = sqlite3.connect(str(paths.database))
    try:
        with conn:
            conn.execute(
                "INSERT INTO samples (row_id, source_sha256, stream_index, pts, timebase_num, timebase_den, pts_time, timestamp_human, thumbnail_relpath, active) "
                "VALUES (99, ?, 0, 9999, 1, 1000, 9.999, '00:00:09.999', 'thumbs/99.png', 1)",
                (context.manifest.entries[0].source_sha256,),
            )
    finally:
        conn.close()

    uncommitted_rec = replace(records[2], source_sample_pts=9999)
    with pytest.raises(ValueError):
        verify_canonical_point_evidence(
            context.index_root,
            scope.generation_id,
            context.manifest,
            expected_revision_id=scope.revision_id,
            identities=[uncommitted_rec.to_point_identity(scope)],
            spec=context.active_generation_spec,
            engine=context.engine,
            expected_attestation_sha256=att,
            inventory_payloads=context.inventory_payloads,
        )


def test_w2_r02_missing_or_wrong_attestation_refused(tmp_path):
    context, scope, records, _paths, _m_dig, _att = _setup_fixture(tmp_path, schema_version=2, attest=False)
    with pytest.raises(ValueError, match="GENERATION_ATTESTATION"):
        verify_canonical_point_evidence(
            context.index_root,
            scope.generation_id,
            context.manifest,
            expected_revision_id=scope.revision_id,
            identities=[records[2].to_point_identity(scope)],
            spec=context.active_generation_spec,
            engine=context.engine,
            expected_attestation_sha256=None,
            inventory_payloads=context.inventory_payloads,
        )


def test_w2_r03_wrong_source_digest_refused(tmp_path):
    context, scope, records, _paths, m_dig, att = _setup_fixture(tmp_path)
    bad_records = [replace(records[2], source_digest="f" * 64)]
    snapshot = build_point_metadata_snapshot(
        scope, bad_records, manifest_digest=m_dig, expected_attestation_sha256=att,
    )
    sidecar_dir = tmp_path / "sidecars"
    with pytest.raises(ValueError, match="SOURCE_DIGEST"):
        materialize_point_lexical_sidecar(
            context,
            snapshot,
            expected_snapshot_sha256=snapshot.snapshot_digest,
            sidecar_path=sidecar_dir / "points.fts5.sqlite",
            storage_root=sidecar_dir,
        )


def test_w2_r04_ambiguous_canonical_point_attribution_refused(tmp_path):
    context, scope, records, paths, _m_dig, _att = _setup_fixture(tmp_path, schema_version=1)
    # Add a second committed active row with identical (source_sha256, stream_index, pts, timebase)
    conn = sqlite3.connect(str(paths.database))
    try:
        with conn:
            conn.execute(
                "INSERT INTO samples (row_id, source_sha256, stream_index, pts, timebase_num, timebase_den, pts_time, timestamp_human, thumbnail_relpath, active) "
                "VALUES (3, ?, 0, 2000, 1, 1000, 2.0, '00:00:02.000', 'thumbs/dup.png', 1)",
                (context.manifest.entries[0].source_sha256,),
            )
            conn.execute("UPDATE generation_state SET committed_row_count=4, committed_vector_bytes=32 WHERE singleton=1")
            conn.execute("UPDATE source_objects SET row_end=4 WHERE source_sha256=?", (context.manifest.entries[0].source_sha256,))
        with paths.vectors.open("ab") as fh:
            fh.write(np.array([[0.0, 1.0]], dtype=np.float32).tobytes())
    finally:
        conn.close()

    with pytest.raises(ValueError, match="AMBIGUOUS"):
        verify_canonical_point_evidence(
            context.index_root,
            scope.generation_id,
            context.manifest,
            expected_revision_id=scope.revision_id,
            identities=[records[2].to_point_identity(scope)],
            spec=context.active_generation_spec,
            engine=context.engine,
            inventory_payloads=context.inventory_payloads,
        )


def test_w2_r05_substituted_sidecar_payload_under_same_snapshot_id_refused(tmp_path):
    context, scope, records, _paths, m_dig, att = _setup_fixture(tmp_path)
    trusted_snap = build_point_metadata_snapshot(
        scope, records, manifest_digest=m_dig, expected_attestation_sha256=att,
    )
    sidecar_dir = tmp_path / "sidecars"
    sidecar_path = sidecar_dir / "points.fts5.sqlite"
    materialize_point_lexical_sidecar(
        context,
        trusted_snap,
        expected_snapshot_sha256=trusted_snap.snapshot_digest,
        sidecar_path=sidecar_path,
        storage_root=sidecar_dir,
    )
    # Reseal sidecar with substituted text under the SAME snapshot_digest!
    tampered_records = [
        replace(records[0], text="tampered arabesque text").to_lexical_source_record(scope),
        records[1].to_lexical_source_record(scope),
        records[2].to_lexical_source_record(scope),
    ]
    sidecar_path.unlink()
    tampered_sidecar = LexicalSidecar(
        sidecar_path, scope, trusted_snap.snapshot_digest, storage_root=sidecar_dir,
    )
    tampered_sidecar.rebuild(tampered_records, metadata_snapshot_id=trusted_snap.snapshot_digest)

    with pytest.raises(HybridUnavailable, match="LEXICAL_PAYLOAD_EQUIVALENCE_MISMATCH"):
        search_admitted_points_hybrid(
            query="arabesque",
            context=context,
            sidecar_path=sidecar_path,
            sidecar_storage_root=sidecar_dir,
            expected_snapshot_sha256=trusted_snap.snapshot_digest,
            snapshot=trusted_snap,
            top_k=5,
            per_query_top_k=2,
        )


def test_w2_r06_changed_or_deleted_metadata_invalidates_previous_evidence(tmp_path):
    context, scope, records, _paths, m_dig, att = _setup_fixture(tmp_path)
    snap_1 = build_point_metadata_snapshot(
        scope, records, manifest_digest=m_dig, expected_attestation_sha256=att,
    )
    deleted_records = [records[0], records[1], replace(records[2], lifecycle="DELETED")]
    snap_2 = build_point_metadata_snapshot(
        scope, deleted_records, manifest_digest=m_dig, expected_attestation_sha256=att,
    )
    assert snap_1.snapshot_digest != snap_2.snapshot_digest

    sidecar_dir = tmp_path / "sidecars"
    sidecar_path = sidecar_dir / "points.fts5.sqlite"
    materialize_point_lexical_sidecar(
        context,
        snap_2,
        expected_snapshot_sha256=snap_2.snapshot_digest,
        sidecar_path=sidecar_path,
        storage_root=sidecar_dir,
    )
    result = search_admitted_points_hybrid(
        query="arabesque",
        context=context,
        sidecar_path=sidecar_path,
        sidecar_storage_root=sidecar_dir,
        expected_snapshot_sha256=snap_2.snapshot_digest,
        snapshot=snap_2,
        top_k=5,
        per_query_top_k=2,
    )
    pts_set = {cand["source_sample_pts"] for cand in result["candidates"]}
    assert 2000 not in pts_set


def test_w2_r07_canonically_inactive_point_cannot_contribute(tmp_path):
    context, scope, records, paths, m_dig, _att = _setup_fixture(tmp_path, schema_version=1)
    snap = build_point_metadata_snapshot(scope, records, manifest_digest=m_dig)
    sidecar_dir = tmp_path / "sidecars"
    sidecar_path = sidecar_dir / "points.fts5.sqlite"
    materialize_point_lexical_sidecar(
        context,
        snap,
        expected_snapshot_sha256=snap.snapshot_digest,
        sidecar_path=sidecar_path,
        storage_root=sidecar_dir,
    )
    # Deactivate row_id=2 (pts=2000) in canonical SQLite
    conn = sqlite3.connect(str(paths.database))
    try:
        with conn:
            conn.execute("UPDATE samples SET active=0 WHERE row_id=2")
    finally:
        conn.close()

    with pytest.raises(HybridUnavailable, match="LEXICAL_CANONICAL_MATERIALIZATION_FAILED"):
        search_admitted_points_hybrid(
            query="arabesque",
            context=context,
            sidecar_path=sidecar_path,
            sidecar_storage_root=sidecar_dir,
            expected_snapshot_sha256=snap.snapshot_digest,
            snapshot=snap,
            top_k=5,
            per_query_top_k=2,
        )


def test_w2_r08_derived_storage_inside_canonical_index_root_refused(tmp_path):
    context, scope, records, _paths, m_dig, att = _setup_fixture(tmp_path)
    snapshot = build_point_metadata_snapshot(
        scope, records, manifest_digest=m_dig, expected_attestation_sha256=att,
    )
    bad_dir = context.index_root / "derived"
    with pytest.raises(ValueError, match="DERIVED_STORAGE"):
        materialize_point_lexical_sidecar(
            context,
            snapshot,
            expected_snapshot_sha256=snapshot.snapshot_digest,
            sidecar_path=bad_dir / "points.fts5.sqlite",
            storage_root=bad_dir,
        )


def test_w2_r09_unsupported_hybrid_metadata_filter_refused(tmp_path):
    context, scope, records, _paths, m_dig, att = _setup_fixture(tmp_path)
    snapshot = build_point_metadata_snapshot(
        scope, records, manifest_digest=m_dig, expected_attestation_sha256=att,
    )
    with pytest.raises(ValueError, match="HYBRID_METADATA_FILTER_UNSUPPORTED"):
        search_admitted_points_hybrid(
            query="arabesque",
            context=context,
            sidecar_path=None,
            sidecar_storage_root=None,
            expected_snapshot_sha256=snapshot.snapshot_digest,
            snapshot=snapshot,
            metadata_filter=MetadataFilter(codec="h264"),
        )


def test_w2_r10_raw_lexical_text_and_provenance_not_disclosed(tmp_path):
    context, scope, records, _paths, m_dig, att = _setup_fixture(tmp_path)
    sensitive_records = [
        records[0],
        records[1],
        replace(records[2], text="private arabesque annotation", provenance_ref="/private/local/path.json"),
    ]
    snapshot = build_point_metadata_snapshot(
        scope, sensitive_records, manifest_digest=m_dig, expected_attestation_sha256=att,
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
    serialized = json.dumps(result)
    assert "private arabesque annotation" not in serialized
    assert "/private/local/path.json" not in serialized
    for cand in result["candidates"]:
        assert "lexical_text" not in cand
        assert "lexical_provenance_ref" not in cand


def test_w2_r11_to_r13_cli_hybrid_and_dense_compat_and_startup_trust(monkeypatch, capsys, tmp_path):
    import vip_fvs.cli as cli

    context, scope, records, _paths, m_dig, att = _setup_fixture(tmp_path, schema_version=1)
    sm_doc = {
        "records": list(context.inventory_payloads[0].source_records),
        "revision_ids": [scope.revision_id],
    }
    sm_bytes = _canonical_manifest_bytes(sm_doc)
    sm_digest = hashlib.sha256(sm_bytes).hexdigest()
    source_manifest_path = tmp_path / "source_manifest.json"
    source_manifest_path.write_bytes(sm_bytes)

    from gate0.identity import opaque_id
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
                "scope": {
                    "generation_id": scope.generation_id,
                    "revision_id": scope.revision_id,
                    "representation": scope.representation,
                    "semantic_space_id": scope.semantic_space_id,
                    "runtime_identity": scope.runtime_identity,
                },
                "records": [
                    {
                        "source_revision_id": r.source_revision_id,
                        "occurrence_id": r.occurrence_id,
                        "source_sample_pts": r.source_sample_pts,
                        "source_timebase_num": r.source_timebase_num,
                        "source_timebase_den": r.source_timebase_den,
                        "selected_stream_index": r.selected_stream_index,
                        "occurrence_identity_state": r.occurrence_identity_state,
                        "stream_attribution_state": r.stream_attribution_state,
                        "text": r.text,
                        "provenance_ref": r.provenance_ref,
                        "source_digest": r.source_digest,
                        "lifecycle": r.lifecycle,
                    }
                    for r in snapshot.records
                ],
            },
        }),
        encoding="utf-8",
    )
    monkeypatch.setenv("VIP_FVS_HYBRID_CONFIG", str(hybrid_cfg))
    monkeypatch.setattr(cli, "_product_runtime", lambda *_a, **_kw: (context.runtime, None))

    # W2-R11: CLI query-multi --hybrid returns lexical-only Candidate C (pts=2000)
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
    out = json.loads(capsys.readouterr().out)
    assert out["operation"] == "query-point-hybrid"
    assert out["status"] == "HYBRID", out
    assert {c["source_sample_pts"] for c in out["candidates"]} == {0, 1000, 2000}

    # W2-R12: Dense-only CLI without --hybrid remains compatible
    rc_dense = cli.main([
        "query-multi",
        "--manifest", str(manifest_path),
        "--index-root", str(context.index_root),
        "--query", "arabesque",
        "--top-k", "2",
    ])
    assert rc_dense == 0
    out_dense = json.loads(capsys.readouterr().out)
    assert out_dense["operation"] == "query-multi"

    # W2-R13: Without startup-bound hybrid config, --hybrid fails closed
    monkeypatch.delenv("VIP_FVS_HYBRID_CONFIG", raising=False)
    rc_untrusted = cli.main([
        "query-multi",
        "--manifest", str(manifest_path),
        "--index-root", str(context.index_root),
        "--query", "arabesque",
        "--hybrid",
    ])
    assert rc_untrusted == 1
    out_untrusted = json.loads(capsys.readouterr().out)
    assert "error" in out_untrusted


def test_w2_r14_empty_sidecar_fallback_is_explicit(tmp_path):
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
    result = search_admitted_points_hybrid(
        query="unmatchedtoken",
        context=context,
        sidecar_path=sidecar_path,
        sidecar_storage_root=sidecar_dir,
        expected_snapshot_sha256=snapshot.snapshot_digest,
        snapshot=snapshot,
        top_k=5,
        per_query_top_k=2,
    )
    assert result["status"] == "DENSE_ONLY"
    assert result["lexical_state"] == SidecarState.EMPTY.value

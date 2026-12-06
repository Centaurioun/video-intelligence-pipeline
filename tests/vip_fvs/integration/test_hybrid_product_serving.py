"""Integration tests for W2 genuine product hybrid retrieval (dense + FTS5)."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from gate0.policy import PolicyDecision
from persistent_local_index.model_space import build_generation_spec
from persistent_local_index.storage import (
    PersistedSample,
    append_source_segment,
    connect_db,
    open_or_create_generation,
)
from vip_fvs.discovery_service import DiscoveryExecutionContext
from vip_fvs.hybrid_retrieval import HybridUnavailable
from vip_fvs.lexical_sidecar import LexicalScope, SidecarState
from vip_fvs.local_semantic import checked_runtime
from vip_fvs.point_metadata_snapshot import (
    PointMetadataSnapshotRecord,
    build_point_metadata_snapshot,
    materialize_point_lexical_sidecar,
)
from vip_fvs.semantic_index import PersistentLocalSemanticIndexEngine, SemanticSpace
from gate0.inventory import ProbeEvidence, SourceOccurrence, build_inventory
from vip_fvs.source_adapter import (
    MultiSourceManifest,
    SourceManifestEntry,
    _canonical_manifest_bytes,
    _manifest_body,
)


def _persist_three_point_fixture(tmp_path: Path):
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
    spec = build_generation_spec(space, schema_version=1)
    index_root = tmp_path / "indexes"
    paths = open_or_create_generation(index_root, spec)
    conn = connect_db(paths)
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
        # Candidate A (pts=0): [1.0, 0.0] (top dense hit)
        # Candidate B (pts=1000): [0.8, 0.6] (second dense hit + lexical hit)
        # Candidate C (pts=2000): [0.0, 1.0] (orthogonal to query [1, 0]; excluded from top_k=2 dense!)
        vectors = np.array(
            [
                [1.0, 0.0],
                [0.8, 0.6],
                [0.0, 1.0],
            ],
            dtype=np.float32,
        )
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

    from vip_fvs.multi_source_index import _manifest_binding, _persist_manifest_binding

    _persist_manifest_binding(index_root, _manifest_binding(manifest, spec.generation_id, spec.space_id))
    runtime = checked_runtime(
        semantic_space=space,
        text_embedder=lambda texts: np.array([[1.0, 0.0] for _ in texts], dtype=np.float32),
        image_embedder=lambda images: np.array([[1.0, 0.0] for _ in images], dtype=np.float32),
        fake=True,
        runtime_identity="runtime-synthetic-w2",
    )
    engine = PersistentLocalSemanticIndexEngine()
    context = DiscoveryExecutionContext(
        index_root=index_root,
        manifest=manifest,
        runtime=runtime,
        semantic_space=space,
        engine=engine,
        inventory_payloads=(inventory,),
    )
    scope = LexicalScope(
        generation_id=spec.generation_id,
        revision_id=revision_id,
        representation="POINT",
        semantic_space_id=spec.space_id,
        runtime_identity=runtime.runtime_identity,
    )
    snapshot = build_point_metadata_snapshot(
        scope,
        [
            PointMetadataSnapshotRecord(
                source_revision_id=revision_id,
                occurrence_id=occurrence_id,
                source_sample_pts=0,
                source_timebase_num=1,
                source_timebase_den=1000,
                selected_stream_index=0,
                occurrence_identity_state="VERIFIED",
                stream_attribution_state="VERIFIED",
                text="stage lighting warmup",  # dense-only (does not match "arabesque")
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
                text="center stage arabesque extension",  # overlapping dense + lexical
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
                text="soloist arabesque finale",  # lexical-only (outside dense top_k=2)
                provenance_ref="manifest:rev-ballet-1#2000",
                source_digest=source_sha256,
                lifecycle="ACTIVE",
            ),
        ],
        manifest_digest=manifest_digest,
    )
    return context, scope, snapshot, paths.database


def test_w2_critical_acceptance_dense_overlapping_and_lexical_only_candidates(tmp_path):
    from vip_fvs.hybrid_product_serving import search_admitted_points_hybrid

    context, _scope, snapshot, db_path = _persist_three_point_fixture(tmp_path)
    db_sha_before = hashlib.sha256(db_path.read_bytes()).hexdigest()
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

    assert hashlib.sha256(db_path.read_bytes()).hexdigest() == db_sha_before
    assert result["operation"] == "query-point-hybrid"
    assert result["status"] == "HYBRID"
    assert result["lexical_state"] == "AVAILABLE"
    assert result["representation_kind"] == "POINT"
    assert result["original_query"] == "arabesque"
    assert "arabesque" in result["queries"]
    assert result["metadata_snapshot_id"] == snapshot.snapshot_digest

    by_pts = {item["source_sample_pts"]: item for item in result["candidates"]}
    assert set(by_pts) == {0, 1000, 2000}

    # Candidate A (pts=0): Dense-only
    assert by_pts[0]["has_dense_evidence"] is True
    assert by_pts[0]["has_lexical_evidence"] is False
    assert by_pts[0]["channel_ranks"] == [["DENSE", 1]]

    # Candidate B (pts=1000): Overlapping Dense + Lexical
    assert by_pts[1000]["has_dense_evidence"] is True
    assert by_pts[1000]["has_lexical_evidence"] is True
    b_channels = dict(by_pts[1000]["channel_ranks"])
    assert b_channels["DENSE"] == 2
    assert b_channels["LEXICAL_FTS5"] in {1, 2}

    # Candidate C (pts=2000): Lexical-only, materialized from canonical index + manifest
    cand_c = by_pts[2000]
    assert cand_c["has_dense_evidence"] is False
    assert cand_c["has_lexical_evidence"] is True
    assert len(cand_c["channel_ranks"]) == 1
    assert cand_c["channel_ranks"][0][0] == "LEXICAL_FTS5"
    assert cand_c["channel_ranks"][0][1] in {1, 2}
    assert cand_c["channel_ranks"][0][1] != b_channels["LEXICAL_FTS5"]
    assert cand_c["dense_score"] is None
    assert cand_c["occurrence_id"] == "occ-ballet-1"
    assert cand_c["source_revision_id"] == "rev-ballet-1"
    assert cand_c["evidence_class"] == "MATCHED"
    assert cand_c["binding_eligible"] is False
    assert cand_c["location_kind"] == "POINT"


def test_w2_absent_sidecar_falls_back_to_dense_only(tmp_path):
    from vip_fvs.hybrid_product_serving import search_admitted_points_hybrid

    context, _scope, snapshot, _db_path = _persist_three_point_fixture(tmp_path)
    result = search_admitted_points_hybrid(
        query="arabesque",
        context=context,
        sidecar_path=tmp_path / "missing" / "points.fts5.sqlite",
        sidecar_storage_root=tmp_path / "missing",
        expected_snapshot_sha256=snapshot.snapshot_digest,
        snapshot=snapshot,
        top_k=5,
        per_query_top_k=2,
    )

    assert result["status"] == "DENSE_ONLY"
    assert result["lexical_state"] == SidecarState.ABSENT.value
    assert len(result["candidates"]) == 2


def test_w2_corrupt_or_mismatched_sidecar_fails_closed(tmp_path):
    from vip_fvs.hybrid_product_serving import search_admitted_points_hybrid

    context, _scope, snapshot, _db_path = _persist_three_point_fixture(tmp_path)
    sidecar_dir = tmp_path / "sidecars"
    sidecar_path = sidecar_dir / "points.fts5.sqlite"
    materialize_point_lexical_sidecar(
        context,
        snapshot,
        expected_snapshot_sha256=snapshot.snapshot_digest,
        sidecar_path=sidecar_path,
        storage_root=sidecar_dir,
    )

    with pytest.raises(ValueError, match="POINT_METADATA_SNAPSHOT_DIGEST_MISMATCH"):
        search_admitted_points_hybrid(
            query="arabesque",
            context=context,
            sidecar_path=sidecar_path,
            sidecar_storage_root=sidecar_dir,
            expected_snapshot_sha256="f" * 64,
            snapshot=snapshot,
            top_k=5,
            per_query_top_k=2,
        )

    sidecar_path.write_bytes(b"corrupt sqlite bytes")
    with pytest.raises(HybridUnavailable):
        search_admitted_points_hybrid(
            query="arabesque",
            context=context,
            sidecar_path=sidecar_path,
            sidecar_storage_root=sidecar_dir,
            expected_snapshot_sha256=snapshot.snapshot_digest,
            snapshot=snapshot,
            top_k=5,
            per_query_top_k=2,
        )


def test_w2_multi_revision_manifest_refused_in_single_revision_scope(tmp_path):
    from vip_fvs.hybrid_product_serving import search_admitted_points_hybrid

    context, _scope, snapshot, _db_path = _persist_three_point_fixture(tmp_path)
    second_entry = replace(
        context.manifest.entries[0],
        revision_id="rev-ballet-2",
        source_path=tmp_path / "ballet_rehearsal_2.mp4",
    )
    multi_entries = (context.manifest.entries[0], second_entry)
    multi_manifest = MultiSourceManifest(
        multi_entries,
        hashlib.sha256(_canonical_manifest_bytes(_manifest_body(multi_entries))).hexdigest(),
    )
    multi_context = replace(context, manifest=multi_manifest)

    with pytest.raises(ValueError, match="HYBRID_SINGLE_SOURCE_REVISION_REQUIRED"):
        search_admitted_points_hybrid(
            query="arabesque",
            context=multi_context,
            sidecar_path=None,
            sidecar_storage_root=None,
            expected_snapshot_sha256=snapshot.snapshot_digest,
            snapshot=snapshot,
            top_k=5,
            per_query_top_k=2,
        )

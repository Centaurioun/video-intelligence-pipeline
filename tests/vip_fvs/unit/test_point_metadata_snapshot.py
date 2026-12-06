"""Unit tests for vip07.point-metadata-snapshot.v1 and canonical verification."""
from __future__ import annotations

import hashlib
import json

import pytest

from vip_fvs.lexical_sidecar import LexicalScope
from vip_fvs.point_metadata_snapshot import (
    POINT_METADATA_SNAPSHOT_DIGEST_DOMAIN,
    POINT_METADATA_SNAPSHOT_SCHEMA,
    PointMetadataSnapshotRecord,
    build_point_metadata_snapshot,
    verify_point_metadata_snapshot,
)


def _scope(revision_id: str = "rev-1") -> LexicalScope:
    return LexicalScope(
        generation_id="a" * 64,
        revision_id=revision_id,
        representation="POINT",
        semantic_space_id="space-1",
        runtime_identity="runtime-1",
    )


def _record(
    *,
    revision_id: str = "rev-1",
    occurrence_id: str = "occ-1",
    pts: int = 100,
    text: str = "dancer performs arabesque",
    lifecycle: str = "ACTIVE",
) -> PointMetadataSnapshotRecord:
    return PointMetadataSnapshotRecord(
        source_revision_id=revision_id,
        occurrence_id=occurrence_id,
        source_sample_pts=pts,
        source_timebase_num=1,
        source_timebase_den=1000,
        selected_stream_index=0,
        occurrence_identity_state="VERIFIED",
        stream_attribution_state="VERIFIED",
        text=text,
        provenance_ref="manifest:rev-1",
        source_digest="b" * 64,
        lifecycle=lifecycle,
    )


def test_snapshot_digest_uses_approved_schema_and_domain_prefix():
    scope = _scope()
    rec_b = _record(occurrence_id="occ-2", pts=200, text="grand jete")
    rec_a = _record(occurrence_id="occ-1", pts=100, text="arabesque")
    snap_1 = build_point_metadata_snapshot(scope, [rec_b, rec_a], manifest_digest="c" * 64)
    snap_2 = build_point_metadata_snapshot(scope, [rec_a, rec_b], manifest_digest="c" * 64)

    assert snap_1.schema_id == POINT_METADATA_SNAPSHOT_SCHEMA == "vip07.point-metadata-snapshot.v1"
    assert POINT_METADATA_SNAPSHOT_DIGEST_DOMAIN == b"VIP07:POINT-METADATA-SNAPSHOT:v1\x00"
    assert snap_1.snapshot_digest == snap_2.snapshot_digest
    assert len(snap_1.snapshot_digest) == 64

    verified = verify_point_metadata_snapshot(
        snap_1,
        expected_snapshot_sha256=snap_1.snapshot_digest,
        expected_scope=scope,
        expected_manifest_digest="c" * 64,
    )
    assert verified == snap_1


def test_snapshot_verification_fails_closed_on_digest_or_scope_mismatch():
    scope = _scope()
    snap = build_point_metadata_snapshot(scope, [_record()], manifest_digest="c" * 64)

    with pytest.raises(ValueError, match="POINT_METADATA_SNAPSHOT_DIGEST_MISMATCH"):
        verify_point_metadata_snapshot(
            snap,
            expected_snapshot_sha256="f" * 64,
            expected_scope=scope,
            expected_manifest_digest="c" * 64,
        )

    with pytest.raises(ValueError, match="POINT_METADATA_SNAPSHOT_SCOPE_MISMATCH"):
        verify_point_metadata_snapshot(
            snap,
            expected_snapshot_sha256=snap.snapshot_digest,
            expected_scope=_scope(revision_id="rev-other"),
            expected_manifest_digest="c" * 64,
        )

    with pytest.raises(ValueError, match="POINT_METADATA_SNAPSHOT_MANIFEST_MISMATCH"):
        verify_point_metadata_snapshot(
            snap,
            expected_snapshot_sha256=snap.snapshot_digest,
            expected_scope=scope,
            expected_manifest_digest="d" * 64,
        )


def test_snapshot_rejects_multi_revision_or_invalid_lifecycle():
    scope = _scope("rev-1")
    with pytest.raises(ValueError, match="POINT_METADATA_SINGLE_REVISION_REQUIRED"):
        build_point_metadata_snapshot(scope, [_record(revision_id="rev-2")], manifest_digest="c" * 64)

    with pytest.raises(ValueError, match="INVALID_POINT_METADATA_RECORD"):
        _record(lifecycle="UNKNOWN")


def test_real_eg2_snapshot_qualification_is_distinct_from_synthetic():
    from vip_fvs.point_metadata_snapshot import REAL_EG2_QUALIFICATION_V1, SYNTHETIC_QUALIFICATION_V1

    scope = _scope("rev-1")
    rec = _record()
    syn_snap = build_point_metadata_snapshot(
        scope, [rec], manifest_digest="c" * 64, synthetic_qualification=SYNTHETIC_QUALIFICATION_V1
    )
    real_snap = build_point_metadata_snapshot(
        scope, [rec], manifest_digest="c" * 64, synthetic_qualification=REAL_EG2_QUALIFICATION_V1
    )
    assert syn_snap.snapshot_digest != real_snap.snapshot_digest

    with pytest.raises(ValueError, match="POINT_METADATA_SNAPSHOT_QUALIFICATION_UNSUPPORTED"):
        verify_point_metadata_snapshot(
            syn_snap,
            expected_snapshot_sha256=syn_snap.snapshot_digest,
            expected_scope=scope,
            expected_manifest_digest="c" * 64,
            expected_synthetic_qualification=REAL_EG2_QUALIFICATION_V1,
        )
    with pytest.raises(ValueError, match="POINT_METADATA_SNAPSHOT_QUALIFICATION_UNSUPPORTED"):
        verify_point_metadata_snapshot(
            real_snap,
            expected_snapshot_sha256=real_snap.snapshot_digest,
            expected_scope=scope,
            expected_manifest_digest="c" * 64,
            expected_synthetic_qualification=SYNTHETIC_QUALIFICATION_V1,
        )

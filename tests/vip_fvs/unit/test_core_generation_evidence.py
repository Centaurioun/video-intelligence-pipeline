from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

import pytest

from persistent_local_index.storage import SCHEMA_SQL
from persistent_local_index.model_space import SemanticSpace, build_generation_spec
from vip_fvs.core_generation_evidence import SourceGenerationExpectation, VerifiedGenerationEvidence, inspect_single_source_generation
from vip_fvs.source_snapshot import SourceSnapshotStore


def _generation(tmp_path: Path, *, revision="revision-1", expected_revision=None, extra_source=False, wrong_stream=False, snapshot_bound=False):
    root = tmp_path / "generation"
    root.mkdir()
    source = tmp_path / "fixture.mp4"
    source.write_bytes(b"generated synthetic fixture")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    snapshot_evidence = None
    indexed_path = source
    indexed_revision = revision
    if snapshot_bound:
        snapshot_root = tmp_path / "snapshot-store"
        snapshot_root.parent.mkdir(parents=True, exist_ok=True)
        store = SourceSnapshotStore(snapshot_root, max_source_bytes=1024, max_store_bytes=16384)
        snapshot = store.capture(source, expected_sha256=digest, authorization_id="fixture-grant-01",
                                 source_revision_id=revision)
        snapshot_evidence = snapshot.as_evidence()
        indexed_path = snapshot.snapshot_path
        indexed_revision = None
    space = SemanticSpace("fake", "fixture-revision", "0" * 64, "1" * 64, "2" * 64, "padding=max_length", 2, "float32", "l2")
    spec = build_generation_spec(space)
    manifest = {
        "schema_version": spec.schema_version, "generation_id": spec.generation_id, "space_id": spec.space_id,
        "space": asdict(space), "sampling_policy_id": spec.sampling_policy_id,
        "sampling_policy_version": spec.sampling_policy_version,
        "sampling_interval_seconds": spec.sampling_interval_seconds, "selected_stream_policy": spec.selected_stream_policy,
        "embedding_dim": 2, "dtype": "float32", "normalization": "l2", "committed_rows": 2,
    }
    manifest_path = root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    db = sqlite3.connect(root / "index.sqlite")
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA_SQL)
    db.execute("INSERT INTO generation_state (singleton, generation_id, schema_version, space_id, sampling_policy_id, sampling_policy_version, sampling_interval_seconds, committed_row_count, committed_vector_bytes, provenance_contract_version) VALUES (1, ?, ?, ?, ?, ?, ?, 2, 16, ?)",
               (spec.generation_id, spec.schema_version, spec.space_id, spec.sampling_policy_id,
                spec.sampling_policy_version, spec.sampling_interval_seconds,
                spec.provenance_contract_version))
    stream = 1 if wrong_stream else 2
    db.execute("INSERT INTO source_objects VALUES (?, ?, ?, ?, 'codec', 10, 10, 1, 90000, NULL, 'COMPLETE', 0, 2, 'now', 1)",
               (digest, indexed_revision, source.stat().st_size, stream))
    db.execute("INSERT INTO source_locations VALUES (?, ?, ?, ?, 'now')", (str(indexed_path), digest, source.stat().st_size, source.stat().st_mtime_ns))
    for row_id, pts in ((0, 9000), (1, 45000)):
        db.execute("INSERT INTO samples VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)",
                   (row_id, digest, stream, pts, 1, 90000, pts / 90000, str(pts / 90000), f"thumbs/{row_id}.jpg"))
    if extra_source:
        other_digest = "f" * 64
        db.execute("INSERT INTO source_objects VALUES (?, 'revision-x', 10, 2, 'codec', 10, 10, 1, 90000, NULL, 'COMPLETE', 2, 3, 'now', 1)", (other_digest,))
        db.execute("INSERT INTO source_locations VALUES ('/foreign/other.mp4', ?, 10, 1, 'now')", (other_digest,))
        db.execute("INSERT INTO samples VALUES (2, ?, 2, 3, 1, 90000, 0.00003, '0.00003', 'thumbs/2.jpg', 1)", (other_digest,))
        db.execute("UPDATE generation_state SET committed_row_count=3, committed_vector_bytes=24")
        manifest["committed_rows"] = 3
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    (root / "vectors.f32").write_bytes(b"\0" * (24 if extra_source else 16))
    db.commit()
    db.close()
    expected_values = dict(generation_id=spec.generation_id, semantic_space_id=spec.space_id,
                           source_locator=str(indexed_path), source_revision_id=expected_revision or revision, source_sha256=digest,
                           source_byte_count=source.stat().st_size, selected_stream_index=2,
                           timebase_num=1, timebase_den=90000)
    expected = (SimpleNamespace(**expected_values, snapshot_evidence=snapshot_evidence) if snapshot_bound
                else SourceGenerationExpectation(**expected_values))
    return root / "index.sqlite", manifest_path, expected


def test_generation_rejects_foreign_source_even_same_sha_other_occurrence(tmp_path):
    db, manifest, expected = _generation(tmp_path)
    expected_other_occurrence = SourceGenerationExpectation(**{**expected.__dict__, "source_locator": "/other/occurrence.mp4"})
    with pytest.raises(ValueError, match="SOURCE_SCOPE_UNPROVABLE"):
        inspect_single_source_generation(db, manifest, expected=expected_other_occurrence)


def test_global_multi_source_generation_refuses_before_topk(tmp_path):
    db, manifest, expected = _generation(tmp_path, extra_source=True)
    with pytest.raises(ValueError, match="MULTI_SOURCE_INDEX_UNSUPPORTED"):
        inspect_single_source_generation(db, manifest, expected=expected)


def test_verified_sample_binds_absolute_stream_and_rational_pts(tmp_path):
    db, manifest, expected = _generation(tmp_path)
    evidence = inspect_single_source_generation(db, manifest, expected=expected)
    assert isinstance(evidence, VerifiedGenerationEvidence)
    assert evidence.eligibility_state == "SINGLE_SOURCE_VERIFIED"
    assert evidence.sample_rows[0]["stream_index"] == 2
    assert evidence.sample_rows[0]["pts"] == 9000
    assert evidence.sample_rows[0]["timebase_num"] == 1
    assert evidence.sample_rows[0]["timebase_den"] == 90000


def test_verified_snapshot_binds_external_revision_to_retained_generation_path(tmp_path):
    db, manifest, expected = _generation(tmp_path, snapshot_bound=True)
    evidence = inspect_single_source_generation(db, manifest, expected=expected)
    assert evidence.eligibility_state == "SINGLE_SOURCE_VERIFIED"
    assert expected.snapshot_evidence["snapshot_path"] == expected.source_locator
    assert expected.snapshot_evidence["source_revision_id"] == expected.source_revision_id
    assert evidence.sample_rows[0]["pts"] == 9000


def test_snapshot_binding_rejects_wrong_explicit_revision_even_when_digest_matches(tmp_path):
    db, manifest, expected = _generation(tmp_path, snapshot_bound=True)
    wrong = SourceGenerationExpectation(**{**expected.__dict__, "source_revision_id": "other-revision"})
    with pytest.raises(ValueError, match="SOURCE_SCOPE_UNPROVABLE"):
        inspect_single_source_generation(db, manifest, expected=wrong)


def test_missing_sample_row_does_not_infer_stream_from_hit(tmp_path):
    db, manifest, expected = _generation(tmp_path)
    con = sqlite3.connect(db)
    con.execute("DELETE FROM samples WHERE row_id=0")
    con.execute("UPDATE generation_state SET committed_row_count=1, committed_vector_bytes=8")
    con.commit(); con.close()
    (db.parent / "vectors.f32").write_bytes(b"\0" * 8)
    with pytest.raises(ValueError, match="GENERATION_EVIDENCE_IDENTITY_MISMATCH|SOURCE_SCOPE_UNPROVABLE"):
        inspect_single_source_generation(db, manifest, expected=expected)


@pytest.mark.parametrize("damage", ["manifest", "database", "generation", "revision", "stream"])
def test_invalid_or_stale_generation_refuses(tmp_path, damage):
    db, manifest, expected = _generation(tmp_path, revision="wrong" if damage == "revision" else "revision-1",
                                         expected_revision="revision-1", wrong_stream=damage == "stream")
    if damage == "manifest":
        manifest.write_text("{}", encoding="utf-8")
    elif damage == "database":
        db.write_bytes(b"not sqlite")
    elif damage == "generation":
        con = sqlite3.connect(db); con.execute("UPDATE generation_state SET generation_id='other'"); con.commit(); con.close()
    with pytest.raises(ValueError):
        inspect_single_source_generation(db, manifest, expected=expected)

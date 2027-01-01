from __future__ import annotations

import sqlite3
import hashlib
from dataclasses import replace
from pathlib import Path

import pytest

from vip_fvs.collections import (
    CollectionStore,
    SCHEMA_VERSION,
    VerifiedWindowReference,
    WindowReferenceCandidate,
)
from vip_fvs.media_presentation_contracts import HitKey


def _v1_database(path):
    db = sqlite3.connect(path)
    db.executescript(
        "CREATE TABLE collections (collection_id TEXT PRIMARY KEY, title TEXT NOT NULL, "
        "created_at TEXT NOT NULL, updated_at TEXT NOT NULL);"
        "CREATE TABLE selections (selection_id TEXT PRIMARY KEY, collection_id TEXT NOT NULL "
        "REFERENCES collections(collection_id) ON DELETE CASCADE, occurrence_id TEXT NOT NULL, "
        "revision_id TEXT NOT NULL, source_sha256 TEXT NOT NULL, stream_index INTEGER NOT NULL, "
        "pts INTEGER NOT NULL, timebase_num INTEGER NOT NULL, timebase_den INTEGER NOT NULL, "
        "generation_id TEXT, semantic_space_id TEXT, UNIQUE(collection_id, occurrence_id, "
        "revision_id, source_sha256, stream_index, pts, timebase_num, timebase_den));"
        "PRAGMA user_version=1;"
    )
    db.execute("INSERT INTO collections VALUES ('00000000-0000-0000-0000-000000000001','POINTs','created','updated')")
    db.execute("INSERT INTO selections VALUES ('00000000-0000-0000-0000-000000000002','00000000-0000-0000-0000-000000000001','occ','rev',?,0,7,1,90000,'gen','space')", ("a" * 64,))
    db.commit()
    return db


def _hit(**changes):
    data = dict(
        query_id="query-1", query_sha256="1" * 64, snapshot_sha256="2" * 64,
        compatibility_sha256="3" * 64, generation_id="gen-1", revision_id="rev-1",
        row_id=4, expected_ordinal=0, window_fingerprint="4" * 64, occurrence_id="occ-1",
        source_revision_id="source-rev-1", source_sha256="5" * 64, stream_index=0,
        start_pts=300, end_pts_exclusive=900, timebase_num=1, timebase_den=30000,
    )
    data.update(changes)
    return HitKey.from_dict(data)


def _reference(**changes):
    query = "find the leap"
    digest = hashlib.sha256(query.encode("utf-8")).hexdigest()
    data = dict(hit_key=_hit(query_sha256=digest), original_query=query, original_rank=2,
                score=0.875, evidence_class="MATCHED")
    data.update(changes)
    return WindowReferenceCandidate(**data)


def _query_reference(query: str):
    digest = hashlib.sha256(query.encode("utf-8")).hexdigest()
    hit = _hit(query_sha256=digest)
    return WindowReferenceCandidate(
        hit_key=hit, original_query=query, original_rank=2, score=0.875,
        evidence_class="MATCHED",
    )


def test_existing_v0_database_with_view_is_refused_without_mutation(tmp_path):
    path = tmp_path / "v0-with-view.sqlite3"
    db = sqlite3.connect(path)
    db.execute("CREATE VIEW unexpected_view AS SELECT 1 AS value")
    db.commit()
    db.close()

    before_bytes = path.read_bytes()
    before = sqlite3.connect(path)
    before_schema = before.execute(
        "SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
    ).fetchall()
    before_version = before.execute("PRAGMA user_version").fetchone()
    before.close()

    with pytest.raises(ValueError) as refusal:
        CollectionStore(path)

    assert path.read_bytes() == before_bytes
    check = sqlite3.connect(path)
    assert check.execute(
        "SELECT type, name, sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' ORDER BY type, name"
    ).fetchall() == before_schema
    assert check.execute("PRAGMA user_version").fetchone() == before_version == (0,)
    check.close()
    assert str(refusal.value) == "COLLECTION_SCHEMA_UNSUPPORTED"


def test_existing_empty_v0_database_initializes(tmp_path):
    path = tmp_path / "empty-v0.sqlite3"
    sqlite3.connect(path).close()

    store = CollectionStore(path)
    assert store._db.execute("PRAGMA user_version").fetchone() == (SCHEMA_VERSION,)
    assert store._db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall() == [("collections",), ("selections",), ("window_references",)]
    store.close()


class SyntheticVerifier:
    """Test verifier injected as trusted store-construction configuration."""

    def __init__(self):
        self.calls = 0

    def verify(self, candidate):
        self.calls += 1
        assert type(candidate) is WindowReferenceCandidate
        return VerifiedWindowReference(candidate.hit_key, candidate.original_query,
                                       candidate.original_rank, candidate.score,
                                       candidate.evidence_class)


def test_v1_migration_preserves_point_rows_and_rolls_back_ddl_fault(tmp_path, monkeypatch):
    import vip_fvs.collections as collections

    path = tmp_path / "v1.sqlite3"
    db = _v1_database(path)
    db.close()
    before = sqlite3.connect(path).execute("SELECT * FROM selections").fetchall()

    original_create = collections._create_window_references_table

    def fail_after_ddl(connection):
        original_create(connection)
        raise RuntimeError("injected DDL-stage failure")

    monkeypatch.setattr(collections, "_create_window_references_table", fail_after_ddl)
    with pytest.raises(RuntimeError, match="injected"):
        CollectionStore(path)
    check = sqlite3.connect(path)
    assert check.execute("PRAGMA user_version").fetchone() == (1,)
    assert check.execute("SELECT * FROM selections").fetchall() == before
    assert check.execute("SELECT name FROM sqlite_master WHERE name='window_references'").fetchone() is None
    check.close()

    monkeypatch.setattr(collections, "_create_window_references_table", original_create)
    store = CollectionStore(path)
    assert store._db.execute("SELECT * FROM selections").fetchall() == before
    assert store.list_selections("00000000-0000-0000-0000-000000000001")[0].selection_id == "00000000-0000-0000-0000-000000000002"
    assert store._db.execute("PRAGMA user_version").fetchone() == (SCHEMA_VERSION,)
    store.close()


def test_fresh_v2_window_reference_roundtrip_and_exact_hit_after_restart(tmp_path):
    path = tmp_path / "fresh.sqlite3"
    store = CollectionStore(path, window_reference_verifier=SyntheticVerifier())
    collection = store.create("Windows")
    ref = _reference()
    saved = store.add_window_reference(collection.collection_id, ref)
    assert saved.hit_key == ref.hit_key
    assert saved.original_query == "find the leap"
    assert saved.original_rank == 2 and saved.score == 0.875 and saved.evidence_class == "MATCHED"
    with pytest.raises(ValueError, match="COLLECTION_WINDOW_REFERENCE_DUPLICATE"):
        store.add_window_reference(collection.collection_id, ref)
    store.close()

    reopened = CollectionStore(path)
    assert reopened.list_window_references(collection.collection_id) == (saved,)
    with pytest.raises(ValueError, match="COLLECTION_WINDOW_REFERENCE_NOT_FOUND"):
        reopened.remove_window_reference("00000000-0000-0000-0000-000000000000", saved.selection_id)
    reopened.remove_window_reference(collection.collection_id, saved.selection_id)
    assert reopened.list_window_references(collection.collection_id) == ()
    reopened.close()


def test_generated_point_and_window_keep_source_timing_through_remove_reopen(tmp_path):
    path = tmp_path / "generated-selection-lifecycle.sqlite3"
    verifier = SyntheticVerifier()
    store = CollectionStore(path, window_reference_verifier=verifier)
    collection = store.create("Generated moments")

    point = store.add_selection(collection.collection_id, {
        "occurrence_id": "occ-1", "revision_id": "source-rev-1",
        "source_sha256": "5" * 64, "stream_index": 0,
        "pts": 123456, "timebase_num": 1, "timebase_den": 30000,
        "generation_id": "gen-1", "semantic_space_id": "space-1",
    })
    window = store.add_window_reference(collection.collection_id, _reference())
    store.close()

    reopened = CollectionStore(path, window_reference_verifier=verifier)
    assert reopened.list_selections(collection.collection_id) == (point,)
    assert reopened.list_window_references(collection.collection_id) == (window,)
    assert (point.revision_id, point.source_sha256, point.stream_index,
            point.pts, point.timebase_num, point.timebase_den) == (
                "source-rev-1", "5" * 64, 0, 123456, 1, 30000,
            )
    hit = reopened.list_window_references(collection.collection_id)[0].hit_key
    assert (hit.source_revision_id, hit.source_sha256, hit.stream_index,
            hit.start_pts, hit.end_pts_exclusive, hit.timebase_num, hit.timebase_den) == (
                "source-rev-1", "5" * 64, 0, 300, 900, 1, 30000,
            )

    reopened.remove_selection(collection.collection_id, point.selection_id)
    reopened.remove_window_reference(collection.collection_id, window.selection_id)
    with pytest.raises(ValueError, match="COLLECTION_WINDOW_REFERENCE_NOT_FOUND"):
        reopened.remove_window_reference(collection.collection_id, window.selection_id)
    reopened.close()

    class FailedVerifier:
        def verify(self, _candidate):
            raise ValueError("synthetic verifier failure")

    failed_refresh = CollectionStore(path, window_reference_verifier=FailedVerifier())
    with pytest.raises(ValueError, match="synthetic verifier failure"):
        failed_refresh.add_window_reference(collection.collection_id, _reference())
    assert failed_refresh.list_selections(collection.collection_id) == ()
    assert failed_refresh.list_window_references(collection.collection_id) == ()
    failed_refresh.close()

    final_reopen = CollectionStore(path)
    assert final_reopen.list_selections(collection.collection_id) == ()
    assert final_reopen.list_window_references(collection.collection_id) == ()
    final_reopen.close()


def test_reopened_generated_point_window_use_exact_source_and_fail_closed(tmp_path):
    from vip_fvs.discovery_service import DiscoveryExecutionContext, resolve_source_identity_playback
    from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry
    from vip_fvs.source_playback_policy import SourcePlaybackAuthorization

    source_path = tmp_path / "generated-source.bin"
    source_path.write_bytes(b"generated source fixture bytes")
    source_digest = hashlib.sha256(source_path.read_bytes()).hexdigest()
    query = "generated source moment"
    base_reference = _query_reference(query)
    base_hit = replace(base_reference.hit_key, occurrence_id="occurrence-a",
                       source_revision_id="source-rev-a", source_sha256=source_digest)
    candidate = replace(base_reference, hit_key=base_hit)

    def entry(*, revision="source-rev-a", stream=0, path=source_path, digest=source_digest):
        return SourceManifestEntry(
            revision_id=revision, content_id="generated-content", source_path=Path(path),
            source_sha256=digest, selected_stream_index=stream, selection_source="generated-test",
            inventory_digest="a" * 64, policy_decision_ref="synthetic-policy",
            custody_state="PRESERVED", occurrence_id="occurrence-a",
        )

    egress = "d" * 64
    policy = SourcePlaybackAuthorization(
        policy_decision_id="synthetic_playback_policy", revision_scope=("source-rev-a",),
        purpose="SOURCE_PLAYBACK", sensitivity_consent="SYNTHETIC",
        allowed_artifact_types=("source_media",), provider_model_boundary="LOCAL_ONLY",
        retention_class="SOURCE_REFERENCE", expires_at="2099-01-01T00:00:00Z",
        revocation_ref=None, egress_manifest_digest=egress, decision="ALLOW",
        effective_at_use=True,
    )

    def context(entries):
        manifest = MultiSourceManifest(tuple(entries), "b" * 64)
        return DiscoveryExecutionContext(
            index_root=tmp_path / "index", manifest=manifest, runtime=object(),
            semantic_space=object(), engine=object(),
            source_playback_policy_resolver=lambda _revision: policy,
            source_playback_egress_manifest_digest=egress,
        )

    database = tmp_path / "source-bound-lifecycle.sqlite3"
    store = CollectionStore(database, window_reference_verifier=SyntheticVerifier())
    collection = store.create("Source bound")
    point = store.add_selection(collection.collection_id, {
        "occurrence_id": "occurrence-a", "revision_id": "source-rev-a",
        "source_sha256": source_digest, "stream_index": 0,
        "pts": 300, "timebase_num": 1, "timebase_den": 30000,
    })
    window = store.add_window_reference(collection.collection_id, candidate)
    store.close()

    reopened = CollectionStore(database)
    restored_point = reopened.list_selections(collection.collection_id)[0]
    restored_window = reopened.list_window_references(collection.collection_id)[0]
    assert restored_point == point
    assert restored_window == window
    assert (restored_point.revision_id, restored_point.source_sha256,
            restored_point.stream_index, restored_point.pts,
            restored_point.timebase_num, restored_point.timebase_den) == (
                "source-rev-a", source_digest, 0, 300, 1, 30000,
            )
    assert (restored_window.hit_key.source_revision_id, restored_window.hit_key.source_sha256,
            restored_window.hit_key.stream_index, restored_window.hit_key.start_pts,
            restored_window.hit_key.end_pts_exclusive, restored_window.hit_key.timebase_num,
            restored_window.hit_key.timebase_den) == (
                "source-rev-a", source_digest, 0, 300, 900, 1, 30000,
            )
    assert resolve_source_identity_playback(context((entry(),)), "occurrence-a") == source_path.resolve()
    reopened.close()

    with pytest.raises(ValueError, match="SOURCE_PLAYBACK_UNAVAILABLE"):
        resolve_source_identity_playback(context((entry(revision="source-rev-b"),)), "occurrence-a")

    second_path = tmp_path / "generated-source-second.bin"
    second_path.write_bytes(b"second generated source fixture")
    second_digest = hashlib.sha256(second_path.read_bytes()).hexdigest()
    ambiguous = (
        entry(revision="source-rev-a", stream=0),
        entry(revision="source-rev-b", stream=1, path=second_path, digest=second_digest),
    )
    with pytest.raises(ValueError, match="SOURCE_PLAYBACK_UNAVAILABLE"):
        resolve_source_identity_playback(context(ambiguous), "occurrence-a")

    missing_path = tmp_path / "unavailable-generated-source.bin"
    with pytest.raises(ValueError, match="SOURCE_PLAYBACK_UNAVAILABLE"):
        resolve_source_identity_playback(
            context((entry(path=missing_path),)), "occurrence-a")


def test_v1_manifest_playback_recovers_occurrence_from_trusted_source_manifest(
    tmp_path, monkeypatch,
):
    from vip_fvs.discovery_service import (
        DiscoveryExecutionContext,
        resolve_source_identity_cached_preview,
        resolve_source_identity_playback,
    )
    from vip_fvs.source_adapter import MultiSourceManifest, SourceManifestEntry
    from vip_fvs.source_playback_policy import SourcePlaybackAuthorization

    source_path = tmp_path / "source.bin"
    source_path.write_bytes(b"source bytes")
    digest = hashlib.sha256(source_path.read_bytes()).hexdigest()
    entry = SourceManifestEntry(
        revision_id="revision-a", content_id="content-a", source_path=source_path,
        source_sha256=digest, selected_stream_index=0, selection_source="test",
        inventory_digest="a" * 64, policy_decision_ref="policy-a",
        custody_state="PRESERVED", occurrence_id=None,
    )
    source_manifest = tmp_path / "source_manifest.json"
    source_manifest.write_text("verified fixture", encoding="utf-8")
    egress = "e" * 64
    policy = SourcePlaybackAuthorization(
        policy_decision_id="policy-a", revision_scope=("revision-a",),
        purpose="SOURCE_PLAYBACK", sensitivity_consent="SYNTHETIC",
        allowed_artifact_types=("source_media",), provider_model_boundary="LOCAL_ONLY",
        retention_class="SOURCE_REFERENCE", expires_at="2099-01-01T00:00:00Z",
        revocation_ref=None, egress_manifest_digest=egress, decision="ALLOW",
        effective_at_use=True,
    )
    context = DiscoveryExecutionContext(
        index_root=tmp_path / "index", manifest=MultiSourceManifest((entry,), "b" * 64),
        runtime=object(), semantic_space=object(), engine=object(),
        source_manifest_paths=(source_manifest,), allowed_inventory_root=tmp_path,
        preview_cache_root=tmp_path / "preview-cache",
        source_playback_policy_resolver=lambda _revision: policy,
        source_playback_egress_manifest_digest=egress,
    )
    calls = []

    def resolve(manifest, *, inventory_payloads=(), source_manifest_paths=(), allowed_root=None):
        calls.append((manifest, tuple(source_manifest_paths), allowed_root))
        return {("revision-a", str(source_path)): "occurrence-a"}

    monkeypatch.setattr("vip_fvs.source_adapter.resolve_manifest_occurrence_ids", resolve)
    from vip_fvs.bridge import _identity_playback_response

    assert _identity_playback_response(context, "occurrence-a", expected_source_revision_id="revision-a")["status"] == "OK"
    assert len(calls) == 1
    preview_metadata = object()
    preview_artifact = object()
    preview_calls = []

    def resolve_preview(cache_root, *, source_revision_id, stream_index, kind):
        preview_calls.append((cache_root, source_revision_id, stream_index, kind))
        return type("Disposition", (), {"value": "ADMITTED"})(), preview_metadata, preview_artifact

    monkeypatch.setattr("vip_fvs.preview_catalog.resolve_cached_preview", resolve_preview)

    assert resolve_source_identity_playback(context, "occurrence-a") == source_path.resolve()
    assert resolve_source_identity_cached_preview(context, "occurrence-a", "CONTACT_SHEET") == (
        preview_metadata, preview_artifact,
    )
    expected = (context.manifest, (source_manifest,), tmp_path)
    assert calls == [expected, expected, expected]
    assert preview_calls == [(context.preview_cache_root, "revision-a", 0, "CONTACT_SHEET")]


@pytest.mark.parametrize("changes", [
    {"original_query": ""}, {"original_rank": 0}, {"score": float("nan")}, {"score": 10 ** 1000},
    {"evidence_class": "NOT_AN_EVIDENCE_CLASS"}, {"hit_key": {"caller": "dict"}},
])
def test_invalid_or_unverified_reference_is_rejected_without_write(tmp_path, changes):
    store = CollectionStore(tmp_path / "invalid.sqlite3", window_reference_verifier=SyntheticVerifier())
    collection = store.create("Windows")
    query = "query"
    bad = dict(hit_key=_hit(query_sha256=hashlib.sha256(query.encode("utf-8")).hexdigest()),
               original_query=query, original_rank=1, score=0.5, evidence_class="MATCHED")
    bad.update(changes)
    candidate = WindowReferenceCandidate(**bad)
    with pytest.raises(ValueError):
        store.add_window_reference(collection.collection_id, candidate)
    assert store.list_window_references(collection.collection_id) == ()
    store.close()


def test_future_and_corrupt_database_are_not_replaced(tmp_path):
    future = tmp_path / "future.sqlite3"
    db = sqlite3.connect(future)
    db.execute("PRAGMA user_version=99")
    db.execute("CREATE TABLE future_data(value TEXT)")
    db.execute("INSERT INTO future_data VALUES ('keep')")
    db.commit(); db.close()
    original = future.read_bytes()
    with pytest.raises(ValueError, match="COLLECTION_SCHEMA_UNSUPPORTED"):
        CollectionStore(future)
    assert future.read_bytes() == original

    foreign = tmp_path / "foreign.sqlite3"
    db = sqlite3.connect(foreign)
    db.execute("PRAGMA user_version=1")
    db.execute("CREATE TABLE unrelated(value TEXT)")
    db.commit(); db.close()
    original = foreign.read_bytes()
    with pytest.raises(ValueError, match="COLLECTION_SCHEMA_INVALID"):
        CollectionStore(foreign)
    assert foreign.read_bytes() == original

    malformed = tmp_path / "malformed.sqlite3"
    db = sqlite3.connect(malformed)
    db.executescript(
        "PRAGMA user_version=1;"
        "CREATE TABLE collections (collection_id TEXT PRIMARY KEY, title TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL);"
        "CREATE TABLE selections (selection_id TEXT, collection_id TEXT, occurrence_id TEXT, revision_id TEXT, source_sha256 TEXT, stream_index INTEGER, pts INTEGER, timebase_num INTEGER, timebase_den INTEGER, generation_id TEXT, semantic_space_id TEXT);"
    )
    db.commit(); db.close()
    original = malformed.read_bytes()
    with pytest.raises(ValueError, match="COLLECTION_SCHEMA_INVALID"):
        CollectionStore(malformed)
    assert malformed.read_bytes() == original


def test_reference_candidate_cannot_write_without_verifier(tmp_path):
    store = CollectionStore(tmp_path / "forged.sqlite3")
    collection = store.create("Windows")
    with pytest.raises(ValueError, match="COLLECTION_WINDOW_REFERENCE_UNVERIFIED"):
        store.add_window_reference(collection.collection_id, {"hit_key": _hit()})
    assert store.list_window_references(collection.collection_id) == ()
    store.close()


def test_original_query_utf8_digest_is_required_and_mismatch_does_not_write(tmp_path):
    store = CollectionStore(tmp_path / "query-digest.sqlite3", window_reference_verifier=SyntheticVerifier())
    collection = store.create("Windows")
    exact = _query_reference("café — pirouette")
    # Legacy construction currently accepts this despite a wrong digest.
    assert store.add_window_reference(collection.collection_id, exact).original_query == exact.original_query
    mismatched = WindowReferenceCandidate(
        hit_key=_hit(query_sha256="f" * 64), original_query="café — pirouette",
        original_rank=3, score=0.75, evidence_class="MATCHED",
    )
    before = store._db.execute("SELECT COUNT(*) FROM window_references").fetchone()[0]
    with pytest.raises(ValueError, match="COLLECTION_WINDOW_QUERY_DIGEST_MISMATCH"):
        store.add_window_reference(collection.collection_id, mismatched)
    assert store._db.execute("SELECT COUNT(*) FROM window_references").fetchone()[0] == before
    store.close()


def test_persisted_original_query_digest_corruption_is_refused_on_read(tmp_path):
    store = CollectionStore(tmp_path / "persisted-query-digest.sqlite3", window_reference_verifier=SyntheticVerifier())
    collection = store.create("Windows")
    ref = _query_reference("naïve café")
    saved = store.add_window_reference(collection.collection_id, ref)
    store._db.execute("UPDATE window_references SET original_query=? WHERE selection_id=?",
                      ("different query", saved.selection_id))
    with pytest.raises(ValueError, match="COLLECTION_DATABASE_CORRUPT"):
        store.list_window_references(collection.collection_id)
    store.close()


def test_non_ascii_original_query_roundtrips_as_exact_utf8_text(tmp_path):
    store = CollectionStore(tmp_path / "unicode-query.sqlite3", window_reference_verifier=SyntheticVerifier())
    collection = store.create("Windows")
    query = "舞者 café — 東京 🩰"
    ref = _query_reference(query)
    saved = store.add_window_reference(collection.collection_id, ref)
    store.close()
    reopened = CollectionStore(tmp_path / "unicode-query.sqlite3", window_reference_verifier=SyntheticVerifier())
    restored = reopened.list_window_references(collection.collection_id)[0]
    assert restored == saved
    assert restored.original_query.encode("utf-8") == query.encode("utf-8")
    assert restored.hit_key.query_sha256 == hashlib.sha256(query.encode("utf-8")).hexdigest()
    reopened.close()


def test_window_reference_requires_construction_injected_verifier(tmp_path, monkeypatch):
    monkeypatch.setenv("VIP_WINDOW_REFERENCE_VERIFIER", "test-selected")
    ordinary = CollectionStore(tmp_path / "ordinary-no-verifier.sqlite3")
    collection = ordinary.create("Windows")
    candidate = _query_reference("exact query")
    before = ordinary._db.execute("SELECT COUNT(*) FROM window_references").fetchone()[0]
    with pytest.raises(ValueError, match="COLLECTION_WINDOW_VERIFIER_UNAVAILABLE"):
        ordinary.add_window_reference(collection.collection_id, candidate)
    assert ordinary._db.execute("SELECT COUNT(*) FROM window_references").fetchone()[0] == before
    ordinary.close()

    verifier = SyntheticVerifier()
    trusted = CollectionStore(tmp_path / "injected-verifier.sqlite3", window_reference_verifier=verifier)
    trusted_collection = trusted.create("Windows")
    saved = trusted.add_window_reference(trusted_collection.collection_id, candidate)
    assert verifier.calls == 1
    assert saved.original_query == "exact query"
    with pytest.raises(TypeError):
        trusted.add_window_reference(trusted_collection.collection_id, candidate, verifier=verifier)
    with pytest.raises(ValueError, match="COLLECTION_WINDOW_REFERENCE_UNVERIFIED"):
        trusted.add_window_reference(trusted_collection.collection_id, {"hit_key": candidate.hit_key})
    assert verifier.calls == 1
    trusted.close()


@pytest.mark.parametrize("bad_fields", [
    {"pts": -(1 << 63) - 1},
    {"pts": 1 << 63},
    {"stream_index": 1 << 63},
    {"stream_index": -1},
    {"timebase_num": 0},
    {"timebase_num": 1 << 63},
    {"timebase_den": 0},
    {"timebase_den": 1 << 63},
])
def test_add_selection_rejects_out_of_range_int64_coordinates_with_structured_error(tmp_path, bad_fields):
    store = CollectionStore(tmp_path / "int64-bounds.sqlite3")
    collection = store.create("Bounds")
    evidence = {
        "occurrence_id": "occ-1",
        "revision_id": "source-rev-1",
        "source_sha256": "5" * 64,
        "stream_index": 0,
        "pts": 0,
        "timebase_num": 1,
        "timebase_den": 30000,
    }
    evidence.update(bad_fields)
    with pytest.raises(ValueError, match="COLLECTION_SELECTION_IDENTITY_INVALID"):
        store.add_selection(collection.collection_id, evidence)
    assert store.list_selections(collection.collection_id) == ()
    store.close()


def test_add_selection_accepts_exact_signed_int64_boundaries(tmp_path):
    store = CollectionStore(tmp_path / "int64-valid-bounds.sqlite3")
    collection = store.create("ValidBounds")
    min_pts = store.add_selection(collection.collection_id, {
        "occurrence_id": "occ-min",
        "revision_id": "source-rev-min",
        "source_sha256": "5" * 64,
        "stream_index": 0,
        "pts": -(1 << 63),
        "timebase_num": 1,
        "timebase_den": 1,
    })
    max_all = store.add_selection(collection.collection_id, {
        "occurrence_id": "occ-max",
        "revision_id": "source-rev-max",
        "source_sha256": "6" * 64,
        "stream_index": (1 << 63) - 1,
        "pts": (1 << 63) - 1,
        "timebase_num": (1 << 63) - 1,
        "timebase_den": (1 << 63) - 1,
    })
    assert store.list_selections(collection.collection_id) == (min_pts, max_all)
    store.close()


def test_personal_collection_workspace_requires_provenance_and_approved_evidence_class(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from types import SimpleNamespace
    import vip_fvs.personal_library_publication as pub_mod
    from vip_fvs.personal_delivery import (
        DeliveryService,
        DeliveryWindowReferenceVerifier,
        PersonalCollectionWorkspace,
    )
    from vip_fvs.personal_library_jobs import JobStore
    from vip_fvs.personal_library_registry import PersonalLibraryRegistry

    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    (state / "index").mkdir(mode=0o700)
    media = tmp_path / "media"
    media.mkdir()

    registry = PersonalLibraryRegistry(state / "registry")
    jobs = JobStore(state / "jobs")
    try:
        service = DeliveryService(state, registry, jobs, None, allowed=media, desktop=True)
        lib_id = service.desktop("library_create", {"path": str(media)})["library_id"]
        wf_fp = "c" * 64
        src_sha = "b" * 64
        gen_sha = "a" * 64
        synthetic_identity = SimpleNamespace(
            generation={"qualification_mode": "SYNTHETIC"},
            video_generation_id=gen_sha,
            video_revision_id="rev-gen-1",
            video_space_id="space-synthetic-v1",
            video_policy_id="policy-synthetic-v1",
            space={"synthetic": True},
            policy={},
            runtime_identity="synthetic",
            expected_coverage=({
                "window_fingerprint": wf_fp,
                "stream_index": 0,
                "start_pts": 0,
                "end_pts_exclusive": 2,
                "timebase_num": 1,
                "timebase_den": 30,
                "occurrence_bindings": ({"occurrence_id": "occ-1", "source_revision_id": "rev-1"},),
            },),
        )
        fake_manifest = SimpleNamespace(sha256=gen_sha)
        fake_snapshot = SimpleNamespace(entries=(
            SimpleNamespace(occurrence_id="occ-1", source_revision_id="rev-1",
                            relative_path="clip.mp4", sha256=src_sha),
        ))
        monkeypatch.setattr(pub_mod, "completed_generation_with_inventory",
                            lambda *_a: (fake_manifest, synthetic_identity, fake_snapshot))
        monkeypatch.setattr(pub_mod, "completed_generation",
                            lambda *_a: (fake_manifest, synthetic_identity))

        verifier = DeliveryWindowReferenceVerifier(service)
        store = CollectionStore(state / "collections.sqlite3", window_reference_verifier=verifier)
        try:
            ws = PersonalCollectionWorkspace(store, service, verifier)
            col = store.create("Personal Saved")
            base_hit = {
                "library_id": lib_id,
                "generation": gen_sha,
                "occurrence_id": "occ-1",
                "window_fingerprint": wf_fp,
                "score": 0.91,
                "start_pts": 0,
                "end_pts_exclusive": 2,
                "timebase_num": 1,
                "timebase_den": 30,
            }

            for bad_patch in (
                {},  # omitted query, rank, evidence_class
                {"query": "ballet", "rank": 2},  # omitted evidence_class
                {"query": "ballet", "evidence_class": "MATCHED"},  # omitted rank
                {"rank": 2, "evidence_class": "MATCHED"},  # omitted query
                {"query": "   ", "rank": 2, "evidence_class": "MATCHED"},
                {"query": "ballet\x00", "rank": 2, "evidence_class": "MATCHED"},
                {"query": "ballet", "rank": 0, "evidence_class": "MATCHED"},
                {"query": "ballet", "rank": True, "evidence_class": "MATCHED"},
                {"query": "ballet", "rank": "2", "evidence_class": "MATCHED"},
                {"query": "ballet", "rank": 2, "evidence_class": "NOT_OBSERVED"},
                {"query": "ballet", "rank": 2, "evidence_class": "UNKNOWN_CLASS"},
                {"query": "ballet", "rank": 2, "evidence_class": "MATCHED", "timebase_num": 2, "timebase_den": 60},
                {"query": "ballet", "rank": 2, "evidence_class": "MATCHED", "timebase_num": 0, "timebase_den": 30},
                {"query": "ballet", "rank": 2, "evidence_class": "MATCHED", "timebase_num": 1, "timebase_den": 0},
                {"query": "ballet", "rank": 2, "evidence_class": "MATCHED", "start_pts": 5, "end_pts_exclusive": 5},
            ):
                with pytest.raises(ValueError, match="COLLECTION_WINDOW_REFERENCE_INVALID"):
                    ws.add_window_reference(col.collection_id, {**base_hit, **bad_patch})
            assert store.list_window_references(col.collection_id) == ()

            saved = ws.add_window_reference(col.collection_id, {
                **base_hit,
                "query": "  arabesque leap  ",
                "rank": 3,
                "evidence_class": "MATCHED",
            })
            assert saved["status"] == "OK"
            ref = saved["reference"]
            assert ref["original_query"] == "arabesque leap"
            assert ref["original_rank"] == 3
            assert ref["evidence_class"] == "MATCHED"
            assert not ref["original_query"].startswith("personal-library:")
            assert store.list_window_references(col.collection_id)[0].evidence_class == "MATCHED"

            # Valid negative PTS (-4..<10, 1/30) must remain accepted
            neg_wf = "d" * 64
            neg_identity = SimpleNamespace(
                **{
                    **vars(synthetic_identity),
                    "expected_coverage": ({
                        "window_fingerprint": neg_wf,
                        "stream_index": 0,
                        "start_pts": -4,
                        "end_pts_exclusive": 10,
                        "timebase_num": 1,
                        "timebase_den": 30,
                        "occurrence_bindings": ({"occurrence_id": "occ-1", "source_revision_id": "rev-1"},),
                    },),
                }
            )
            monkeypatch.setattr(pub_mod, "completed_generation_with_inventory",
                                lambda *_a: (fake_manifest, neg_identity, fake_snapshot))
            monkeypatch.setattr(pub_mod, "completed_generation",
                                lambda *_a: (fake_manifest, neg_identity))
            neg_saved = ws.add_window_reference(col.collection_id, {
                **base_hit,
                "window_fingerprint": neg_wf,
                "start_pts": -4,
                "end_pts_exclusive": 10,
                "timebase_num": 1,
                "timebase_den": 30,
                "query": "negative pts window",
                "rank": 1,
                "evidence_class": "MATCHED",
            })
            assert neg_saved["status"] == "OK"
            assert neg_saved["reference"]["hit_key"]["start_pts"] == -4
            assert neg_saved["reference"]["hit_key"]["end_pts_exclusive"] == 10

            # PersonalCollectionWorkspace.collection_seek_request must also reject non-reduced 2/60 timebase
            from dataclasses import replace as dc_replace
            orig_list_refs = store.list_window_references
            monkeypatch.setattr(store, "list_window_references", lambda cid, *, limit=50, offset=0: tuple(
                dc_replace(item, hit_key=dc_replace(item.hit_key, timebase_num=2, timebase_den=60))
                for item in orig_list_refs(cid, limit=limit, offset=offset)
            ))
            bad_seek = ws.collection_seek_request(col.collection_id, ref["selection_id"])
            assert bad_seek == {
                "status": "UNAVAILABLE",
                "error_code": "SOURCE_SEEK_UNAVAILABLE",
                "source_locator": None,
            }
            monkeypatch.setattr(store, "list_window_references", orig_list_refs)
        finally:
            store.close()
    finally:
        jobs.close()
        registry.close()


def test_portable_rebind_requires_exact_unique_window():
    from types import SimpleNamespace
    from vip_fvs.portable_collections import rebind
    hit = _hit()
    window = hit.to_dict()
    window["occurrence_bindings"] = [{"occurrence_id": hit.occurrence_id, "source_revision_id": "new"}]
    identity = SimpleNamespace(
        expected_coverage=[window],
        video_generation_id="a" * 64,
        video_revision_id="updated",
        video_space_id="space-rebind-v1",
        video_policy_id="policy-rebind-v1",
        runtime_identity="runtime-rebind-v1",
    )
    current = rebind(hit, "lib_" + "f"*32, "b"*64, identity)
    assert current.source_revision_id == "new" and current.snapshot_sha256 == "b"*64
    for changed in (dict(source_sha256="e"*64), dict(stream_index=1), dict(start_pts=301),
                    dict(end_pts_exclusive=902), dict(timebase_den=30001), dict(occurrence_id="other"),
                    dict(window_fingerprint="c"*64)):
        with pytest.raises(ValueError, match="WINDOW_NOT_UNIQUE"):
            rebind(_hit(**changed), "lib_" + "f"*32, "b"*64, identity)
    identity.expected_coverage.append(window)
    with pytest.raises(ValueError, match="WINDOW_NOT_UNIQUE"):
        rebind(hit, "lib_" + "f"*32, "b"*64, identity)


def test_signed_collection_import_safely_replays_and_rejects_conflicts(tmp_path, monkeypatch):
    from contextlib import closing
    from types import SimpleNamespace
    from vip_fvs import portable_collections as pc

    class Verifier:
        def verify(self, candidate):
            return VerifiedWindowReference(**vars(candidate))

    lib = "lib_" + "1"*32
    candidate = _reference()
    hit = replace(candidate.hit_key, query_id="personal:" + lib)
    key = pc.ps.new_key(tmp_path / "publisher")
    public = key.public_key()
    package = tmp_path / "package"
    with closing(CollectionStore(tmp_path / "collections.sqlite3", window_reference_verifier=Verifier())) as db:
        for title in ("First", "Second"):
            db.add_window_reference(db.create(title).collection_id, replace(candidate, hit_key=hit))
    pc.export_file(tmp_path, key, package)
    receiver = tmp_path / "receiver"
    with pytest.raises(pc.ps.InvalidSignature):
        pc.import_file(receiver, pc.ps.new_key(tmp_path / "wrong").public_key(), package)
    with pytest.raises(ValueError):
        pc.import_file(receiver, public, package)
    assert not receiver.exists()
    receiver.mkdir(mode=0o700)  # The installer creates the workspace before reader registration.
    window = dict(hit.to_dict(), occurrence_bindings=[
        dict(occurrence_id=hit.occurrence_id, source_revision_id="current")])
    identity = SimpleNamespace(
        expected_coverage=[window],
        video_generation_id="a" * 64,
        video_revision_id="v",
        video_space_id="space-import-v1",
        video_policy_id="policy-import-v1",
        runtime_identity="runtime-import-v1",
    )
    monkeypatch.setattr(pc.catalog, "open_reader", lambda *args: tmp_path)
    monkeypatch.setattr(pc.catalog, "inspect", lambda root: (SimpleNamespace(sha256="b"*64), identity, None))
    assert pc.import_file(receiver, public, package) == dict(added=2, references=2)
    assert pc.import_file(receiver, public, package) == dict(added=0, references=0)
    with closing(CollectionStore(receiver / "personal/collections.sqlite3")) as db:
        col = db.list_collections()[0]
        ref, = db.list_window_references(col.collection_id)
        assert ref.hit_key.source_revision_id == "current"
        assert ref.hit_key.query_id == "personal:" + pc.catalog._alias(public, lib)
        db.rename(col.collection_id, "Local")
        with pytest.raises(ValueError, match="CONFLICT"):
            pc.import_file(receiver, public, package)
        assert db.get(col.collection_id).title == "Local"

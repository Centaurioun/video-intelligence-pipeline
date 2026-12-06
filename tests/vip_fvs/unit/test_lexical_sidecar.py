import hashlib
import sqlite3

import pytest

from vip_fvs.lexical_sidecar import (
    LexicalScope, LexicalSidecar, LexicalSourceRecord, PointIdentity,
    SCHEMA_VERSION, SidecarState, SidecarUnavailable, stable_point_key,
)

SNAPSHOT_A = "a" * 64
SNAPSHOT_B = "b" * 64


def _scope(generation="gen-a", space="space-a", runtime="runtime-a"):
    return LexicalScope(generation, "rev-a", "POINT", space, runtime)


def _identity(scope=None, *, occurrence="occ-a", pts=9000, stream=0):
    scope = scope or _scope()
    return PointIdentity(scope.generation_id, scope.revision_id, scope.representation,
                         scope.semantic_space_id, scope.runtime_identity, occurrence,
                         pts, 1, 90000, stream, "VERIFIED", "VERIFIED")


def _record(key="occ-a", text="Arabesque dancer", state="ACTIVE", scope=None):
    identity = _identity(scope, occurrence=key)
    return LexicalSourceRecord(stable_point_key(identity), identity, text,
                               "fixture-manifest", hashlib.sha256(text.encode()).hexdigest(), state)


def _sidecar(path, scope=None, snapshot=SNAPSHOT_A, **kwargs):
    return LexicalSidecar(path, scope or _scope(), snapshot, **kwargs)


def test_point_identity_is_complete_validated_and_stable():
    identity = _identity()
    assert stable_point_key(identity) == stable_point_key(identity)
    assert len(stable_point_key(identity)) == 64
    with pytest.raises(ValueError):
        PointIdentity("g", "r", "VIDEO_WINDOW", "s", "rt", "occ", 10, 1, 25, 0,
                      "VERIFIED", "VERIFIED")
    with pytest.raises(ValueError):
        PointIdentity("g", "r", "POINT", "s", "rt", "occ", 10, 1, 25, 0,
                      "NOT_OBSERVED", "VERIFIED")


def test_sidecar_restart_and_search_are_bound_to_scope_snapshot_and_schema(tmp_path):
    path = tmp_path / "lexical.sqlite3"
    _sidecar(path).rebuild((_record(),))
    first = _sidecar(path).search("arabesque", limit=10)
    reopened = _sidecar(path).search("arabesque", limit=10)
    assert first == reopened
    assert first.state is SidecarState.AVAILABLE
    hit = first.hits[0]
    assert hit.point_key == _record().point_key
    assert hit.scope == _scope()
    assert hit.metadata_snapshot_id == SNAPSHOT_A
    assert hit.identity == _identity()
    assert hit.exact_term_matches == ()
    assert _sidecar(path, snapshot=SNAPSHOT_B).search("arabesque", limit=5).state is SidecarState.UNAVAILABLE
    assert _sidecar(path, scope=_scope("gen-b"), snapshot=SNAPSHOT_A).search("arabesque", limit=5).state is SidecarState.UNAVAILABLE


def test_absent_empty_and_unavailable_are_distinguishable(tmp_path):
    path = tmp_path / "missing.sqlite3"
    assert _sidecar(path).search("dance", limit=5).state is SidecarState.ABSENT
    _sidecar(path).rebuild(())
    assert _sidecar(path).search("dance", limit=5).state is SidecarState.EMPTY
    path.write_bytes(b"not sqlite")
    assert _sidecar(path).search("dance", limit=5).state is SidecarState.UNAVAILABLE


def test_rebuild_refuses_unrelated_or_unknown_schema_without_changing_bytes(tmp_path):
    path = tmp_path / "unrelated.sqlite3"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE metadata (important TEXT)")
        db.execute("INSERT INTO metadata VALUES ('preserve me')")
    before = path.read_bytes()
    with pytest.raises(SidecarUnavailable):
        _sidecar(path).rebuild(())
    assert path.read_bytes() == before


def test_dangling_symlink_is_refused_before_sidecar_creation(tmp_path):
    target = tmp_path / "target.sqlite3"
    alias = tmp_path / "alias.sqlite3"
    alias.symlink_to(target.name)
    with pytest.raises(ValueError):
        _sidecar(alias)
    assert not target.exists()


def test_ancestor_symlink_is_refused_before_sidecar_creation(tmp_path):
    root = tmp_path / "storage"
    (root / "real").mkdir(parents=True)
    (root / "alias").symlink_to(root / "real", target_is_directory=True)
    path = root / "alias" / "sidecar.sqlite3"
    with pytest.raises(ValueError):
        LexicalSidecar(path, _scope(), SNAPSHOT_A, storage_root=root)
    assert not (root / "real" / "sidecar.sqlite3").exists()


def test_changed_payload_cannot_reuse_snapshot_identity_and_identical_rebuild_is_safe(tmp_path):
    path = tmp_path / "lexical.sqlite3"
    sidecar = _sidecar(path)
    original = _record("occ-a", "Arabesque dancer")
    sidecar.rebuild((original,))
    retained = sidecar.search("arabesque", limit=5)
    before = path.read_bytes()

    with pytest.raises(SidecarUnavailable):
        sidecar.rebuild((), metadata_snapshot_id=SNAPSHOT_A)
    assert path.read_bytes() == before
    current = _sidecar(path, snapshot=SNAPSHOT_A).search("arabesque", limit=5)
    assert current.state is SidecarState.AVAILABLE
    assert current.hits == retained.hits

    sidecar.rebuild((original,), metadata_snapshot_id=SNAPSHOT_A)
    assert _sidecar(path, snapshot=SNAPSHOT_A).search("arabesque", limit=5).hits == retained.hits


def test_schema_version_and_snapshot_change_fail_closed(tmp_path):
    path = tmp_path / "owned.sqlite3"
    _sidecar(path).rebuild((_record(),))
    with sqlite3.connect(path) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION
        db.execute(f"PRAGMA user_version={SCHEMA_VERSION + 1}")
    assert _sidecar(path).search("arabesque", limit=5).state is SidecarState.UNAVAILABLE

    other = tmp_path / "snapshot.sqlite3"
    _sidecar(other).rebuild((_record(),))
    assert _sidecar(other, snapshot=SNAPSHOT_B).search("arabesque", limit=5).state is SidecarState.UNAVAILABLE


def test_foreign_scope_metadata_update_and_delete_invalidate_old_hits(tmp_path):
    path = tmp_path / "lexical.sqlite3"
    sidecar = _sidecar(path)
    sidecar.rebuild((_record(),))
    retained = sidecar.search("arabesque", limit=5)
    sidecar.rebuild((), metadata_snapshot_id=SNAPSHOT_B)
    current = _sidecar(path, snapshot=SNAPSHOT_B)
    assert current.search("arabesque", limit=5).state is SidecarState.EMPTY
    assert retained.hits[0].metadata_snapshot_id == SNAPSHOT_A
    assert sidecar.search("arabesque", limit=5, expected_metadata_snapshot_id=SNAPSHOT_A).state is SidecarState.UNAVAILABLE


def test_unverified_identity_or_inconsistent_durable_key_is_rejected(tmp_path):
    identity = _identity()
    with pytest.raises(ValueError):
        LexicalSourceRecord("opaque-session-ref", identity, "term", "manifest", "c" * 64)
    with pytest.raises(ValueError):
        invalid = PointIdentity("gen-a", "rev-a", "POINT", "space-a", "runtime-a",
                                "occ-a", 1, 1, 25, 0, "NOT_OBSERVED", "VERIFIED")
        LexicalSourceRecord(stable_point_key(identity), invalid, "term", "manifest", "c" * 64)


def test_lifecycle_and_source_digest_tampering_fail_closed(tmp_path):
    path = tmp_path / "lexical.sqlite3"
    active, deleted = _record("occ-a"), _record("occ-b", "Arabesque removed", "DELETED")
    sidecar = _sidecar(path)
    sidecar.rebuild((active, deleted))
    result = sidecar.search("arabesque", limit=10)
    assert tuple(hit.point_key for hit in result.hits) == (active.point_key,)
    with sqlite3.connect(path) as db:
        db.execute("UPDATE lexical SET text='tampered' WHERE point_key=?", (active.point_key,))
    assert sidecar.search("tampered", limit=5).state is SidecarState.UNAVAILABLE


def test_safe_query_and_uri_with_reserved_filename_characters(tmp_path):
    path = tmp_path / "lexical?part#literal.sqlite3"
    sidecar = _sidecar(path)
    sidecar.rebuild((_record(),))
    assert sidecar.search("arabesque", limit=5).hits
    assert sidecar.search('" OR *', limit=5).state is SidecarState.EMPTY


def test_search_validates_and_queries_inside_one_read_transaction(tmp_path, monkeypatch):
    sidecar = _sidecar(tmp_path / "snapshot.sqlite3")
    sidecar.rebuild((_record(),))
    original = sidecar._read_metadata
    observed = []

    def read_metadata(db):
        assert db.in_transaction
        observed.append(True)
        return original(db)

    monkeypatch.setattr(sidecar, "_read_metadata", read_metadata)
    result = sidecar.search("arabesque", limit=5)
    assert result.state is SidecarState.AVAILABLE
    assert observed == [True]


def test_exact_terminology_evidence_requires_full_catalog_term_match(tmp_path):
    path = tmp_path / "lexical.sqlite3"
    _sidecar(path).rebuild((_record("only-dancer", "dancer"), _record("with-arabesque", "Arabesque dancer")))
    result = _sidecar(path).search("arabesque dancer", limit=5,
                                  exact_terms=("arabesque",),
                                  exact_term_provenance="builtin-exploratory-v2")
    by_key = {hit.identity.occurrence_id: hit for hit in result.hits}
    assert by_key["only-dancer"].exact_term_matches == ()
    assert by_key["only-dancer"].exact_term_provenance is None
    assert by_key["with-arabesque"].exact_term_matches == ("arabesque",)
    assert by_key["with-arabesque"].exact_term_provenance == "builtin-exploratory-v2"


def test_rebuild_failure_preserves_previous_valid_sidecar(tmp_path, monkeypatch):
    path = tmp_path / "lexical.sqlite3"
    sidecar = _sidecar(path)
    sidecar.rebuild((_record(),))
    before = path.read_bytes()
    original = sidecar._write_record
    count = 0

    def fail_second(db, row):
        nonlocal count
        count += 1
        if count == 2:
            raise sqlite3.IntegrityError("synthetic injected failure")
        original(db, row)

    monkeypatch.setattr(sidecar, "_write_record", fail_second)
    with pytest.raises(SidecarUnavailable):
        sidecar.rebuild((_record("occ-a"), _record("occ-b")))
    assert sidecar.search("arabesque", limit=5).hits[0].identity.occurrence_id == "occ-a"
    assert path.read_bytes() == before

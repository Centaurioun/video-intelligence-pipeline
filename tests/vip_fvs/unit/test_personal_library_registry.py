import sqlite3
import os
import stat
import threading

import pytest

from vip_fvs.personal_library_registry import (
    ArtifactProcessingId, ContentId, LibraryId, OccurrenceId,
    PersonalLibraryRegistry, RegistryError, SourceRevisionId,
)

# S-matrix: S01 missing table; S02 extra object; S03 missing column;
# S04 type; S05 nullability; S06 default; S07 PK; S08 uniqueness;
# S09 wrong index column; S10 N/A (no composite index); S11 collation;
# S12 order; S13 partial index; S14 N/A (no FKs; foreign_key_check runs);
# S15 N/A required CHECK (unexpected CHECK rejected); S16 trigger/view;
# S17 version; S18 damaged DB header; S19 N/A (no migration); S20 canonical;
# S21 N/A (no prior schema); S22 WITHOUT ROWID/STRICT; S23 invalid stored row;
# S24 refusal preserves schema/data/bytes.


def test_identity_domains_are_distinct_validated_types():
    values = [LibraryId.new(), OccurrenceId.new(), ContentId.new(),
              SourceRevisionId.new(), ArtifactProcessingId.new()]
    assert len({type(value) for value in values}) == 5
    assert all(value.value for value in values)
    with pytest.raises(ValueError):
        ContentId("")
    with pytest.raises(ValueError, match="IDENTITY_DOMAIN_MISMATCH"):
        LibraryId("occ_" + "a" * 32)


def test_create_and_metadata_rename_preserves_opaque_identity(tmp_path):
    registry = PersonalLibraryRegistry(tmp_path / "registry.sqlite")
    first = registry.create("Dance", "/chosen/root")
    renamed = registry.update_metadata(first.library_id, name="Practice", root_path="/moved/root")
    assert renamed.library_id == first.library_id
    assert registry.get(first.library_id) == renamed
    registry.close()


def test_new_registry_is_private_under_default_user_umask(tmp_path):
    db = tmp_path / "registry.sqlite"
    prior_umask = os.umask(0o022)
    try:
        registry = PersonalLibraryRegistry(db)
    finally:
        os.umask(prior_umask)
    try:
        assert stat.S_IMODE(db.stat().st_mode) == 0o600
    finally:
        registry.close()


def test_get_and_update_reject_cross_domain_library_ids(tmp_path):
    registry = PersonalLibraryRegistry(tmp_path / "registry.sqlite")
    with pytest.raises(ValueError, match="IDENTITY_DOMAIN_MISMATCH"):
        registry.get("occ_" + "a" * 32)
    with pytest.raises(ValueError, match="IDENTITY_DOMAIN_MISMATCH"):
        registry.update_metadata("occ_" + "a" * 32, name="x", root_path="/x")
    registry.close()


def test_duplicate_name_rejected_and_distinct_names_get_distinct_ids(tmp_path):
    registry = PersonalLibraryRegistry(tmp_path / "registry.sqlite")
    one = registry.create("Dance", "/one")
    two = registry.create("Music", "/two")
    assert one.library_id != two.library_id
    with pytest.raises(sqlite3.IntegrityError):
        registry.create("dance", "/three")
    registry.close()


def test_simultaneous_creates_are_serialized(tmp_path):
    db = tmp_path / "registry.sqlite"
    PersonalLibraryRegistry(db).close()
    barrier = threading.Barrier(2)
    results = []
    errors = []

    def create(name):
        reg = PersonalLibraryRegistry(db)
        barrier.wait()
        try:
            results.append(reg.create(name, "/root").library_id)
        except Exception as exc:  # captured for assertion in main thread
            errors.append(exc)
        finally:
            reg.close()

    threads = [threading.Thread(target=create, args=(n,)) for n in ("A", "B")]
    for thread in threads: thread.start()
    for thread in threads: thread.join()
    assert not errors
    assert len(set(results)) == 2


def test_malformed_database_fails_closed_without_reset(tmp_path):
    db = tmp_path / "registry.sqlite"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE unrelated (value TEXT)")
    conn.commit()
    conn.close()
    os.chmod(db, 0o600)
    with pytest.raises(RegistryError, match="REGISTRY_SCHEMA_CORRUPT"):
        PersonalLibraryRegistry(db)
    assert sqlite3.connect(db).execute(
        "SELECT name FROM sqlite_master WHERE name='unrelated'").fetchone()


@pytest.mark.parametrize("schema_sql,version", [
    ("CREATE TABLE registry_meta (schema_version INTEGER NOT NULL); CREATE TABLE libraries (library_id TEXT PRIMARY KEY, name TEXT, root_path TEXT)", 1),
    ("CREATE TABLE registry_meta (schema_version INTEGER NOT NULL); CREATE TABLE libraries (library_id TEXT PRIMARY KEY, name TEXT, root_path TEXT, created_at TEXT, updated_at TEXT)", 99),
])
def test_malformed_or_unsupported_registry_rejected_without_reset(tmp_path, schema_sql, version):
    db = tmp_path / "registry.sqlite"
    conn = sqlite3.connect(db)
    for statement in schema_sql.split(";"):
        if statement.strip(): conn.execute(statement)
    conn.execute("INSERT INTO registry_meta VALUES (?)", (version,))
    conn.commit(); conn.close()
    os.chmod(db, 0o600)
    with pytest.raises(RegistryError):
        PersonalLibraryRegistry(db)
    assert sqlite3.connect(db).execute("SELECT schema_version FROM registry_meta").fetchone()[0] == version


def test_column_complete_but_constraint_incomplete_schema_rejected(tmp_path):
    db = tmp_path / "registry.sqlite"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE registry_meta (schema_version INTEGER NOT NULL)")
    conn.execute("INSERT INTO registry_meta VALUES (1)")
    conn.execute("CREATE TABLE libraries (library_id TEXT, name TEXT, root_path TEXT, created_at TEXT, updated_at TEXT)")
    conn.commit(); conn.close()
    os.chmod(db, 0o600)
    with pytest.raises(RegistryError, match="REGISTRY_SCHEMA_CORRUPT"):
        PersonalLibraryRegistry(db)
    assert sqlite3.connect(db).execute("SELECT count(*) FROM libraries").fetchone()[0] == 0


def test_unique_name_index_with_wrong_collation_rejected(tmp_path):
    db = tmp_path / "registry.sqlite"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE registry_meta (schema_version INTEGER NOT NULL)")
    conn.execute("INSERT INTO registry_meta VALUES (1)")
    conn.execute("CREATE TABLE libraries (library_id TEXT PRIMARY KEY, name TEXT NOT NULL, root_path TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)")
    conn.execute("CREATE UNIQUE INDEX wrong_name ON libraries(name COLLATE BINARY DESC)")
    conn.commit(); conn.close()
    os.chmod(db, 0o600)
    with pytest.raises(RegistryError, match="REGISTRY_SCHEMA_CORRUPT"):
        PersonalLibraryRegistry(db)
    assert sqlite3.connect(db).execute("SELECT count(*) FROM libraries").fetchone()[0] == 0


def test_real_schema_version_one_rejected_without_reset(tmp_path):
    db = tmp_path / "registry.sqlite"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE registry_meta (schema_version REAL NOT NULL)")
    conn.execute("INSERT INTO registry_meta VALUES (1.0)")
    conn.execute("CREATE TABLE libraries (library_id TEXT PRIMARY KEY, name TEXT NOT NULL COLLATE NOCASE UNIQUE, root_path TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)")
    conn.commit(); conn.close()
    os.chmod(db, 0o600)
    with pytest.raises(RegistryError, match="REGISTRY_SCHEMA_VERSION_UNSUPPORTED"):
        PersonalLibraryRegistry(db)
    assert sqlite3.connect(db).execute("SELECT schema_version FROM registry_meta").fetchone()[0] == 1.0


@pytest.mark.parametrize("mutation", [
    "DROP TABLE libraries",  # S01/S03
    "CREATE TABLE extra (x TEXT)",  # S02
    "ALTER TABLE libraries RENAME COLUMN root_path TO root",  # S03
    "CREATE TABLE extra (x TEXT); CREATE TRIGGER t AFTER INSERT ON libraries BEGIN SELECT 1; END",  # S16
    "CREATE VIEW extra_view AS SELECT name FROM libraries",  # S16
    "CREATE UNIQUE INDEX wrong ON libraries(root_path)",  # S08/S09
    "CREATE UNIQUE INDEX wrong ON libraries(name COLLATE NOCASE DESC)",  # S11/S12
    "CREATE UNIQUE INDEX wrong ON libraries(name COLLATE NOCASE) WHERE name <> ''",  # S13
    "CREATE TABLE extra (x TEXT CHECK(x > 0))",  # S15 unexpected DDL
])
def test_adversarial_schema_object_and_index_matrix_rejected(tmp_path, mutation):
    db = tmp_path / "registry.sqlite"
    PersonalLibraryRegistry(db).close()
    conn = sqlite3.connect(db)
    conn.executescript(mutation)
    conn.commit(); conn.close()
    with pytest.raises(RegistryError):
        PersonalLibraryRegistry(db)
    assert sqlite3.connect(db).execute("SELECT count(*) FROM registry_meta").fetchone()[0] == 1


@pytest.mark.parametrize("case,ddl", [
    ("S04_declared_type", "CREATE TABLE libraries (library_id TEXT PRIMARY KEY, name TEXT NOT NULL COLLATE NOCASE UNIQUE, root_path BLOB NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"),
    ("S05_nullability", "CREATE TABLE libraries (library_id TEXT PRIMARY KEY, name TEXT COLLATE NOCASE UNIQUE, root_path TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"),
    ("S06_default", "CREATE TABLE libraries (library_id TEXT PRIMARY KEY, name TEXT NOT NULL COLLATE NOCASE UNIQUE, root_path TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT 'x', updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"),
    ("S07_primary_key", "CREATE TABLE libraries (library_id TEXT UNIQUE, name TEXT NOT NULL COLLATE NOCASE UNIQUE, root_path TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"),
    ("S08_unique", "CREATE TABLE libraries (library_id TEXT PRIMARY KEY, name TEXT NOT NULL COLLATE NOCASE, root_path TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"),
    ("S22_table_property", "CREATE TABLE libraries (library_id TEXT PRIMARY KEY, name TEXT NOT NULL COLLATE NOCASE UNIQUE, root_path TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP) WITHOUT ROWID"),
])
def test_named_schema_contract_cases_rejected(tmp_path, case, ddl):
    db = tmp_path / "registry.sqlite"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE registry_meta (schema_version INTEGER NOT NULL)")
    conn.execute("INSERT INTO registry_meta VALUES (1)")
    conn.execute(ddl)
    conn.commit(); conn.close()
    os.chmod(db, 0o600)
    with pytest.raises(RegistryError):
        PersonalLibraryRegistry(db)
    assert sqlite3.connect(db).execute("SELECT schema_version FROM registry_meta").fetchone()[0] == 1


def test_structurally_valid_schema_with_invalid_rows_rejected_and_preserved(tmp_path):
    db = tmp_path / "registry.sqlite"
    PersonalLibraryRegistry(db).close()
    conn = sqlite3.connect(db)
    conn.execute("INSERT INTO libraries(library_id,name,root_path) VALUES('bad','Bad','/root')")
    conn.commit(); conn.close()
    with pytest.raises(RegistryError, match="REGISTRY_DATA_INVALID"):
        PersonalLibraryRegistry(db)
    assert sqlite3.connect(db).execute("SELECT library_id FROM libraries").fetchone()[0] == "bad"


def test_canonical_schema_is_accepted(tmp_path):
    reg = PersonalLibraryRegistry(tmp_path / "registry.sqlite")
    reg.create("Canonical", "/root")
    reg.close()


def test_physical_database_corruption_fails_closed_without_reset(tmp_path):
    db = tmp_path / "registry.sqlite"
    PersonalLibraryRegistry(db).close()
    original = db.read_bytes()
    # Damage the SQLite header while preserving the original bytes for comparison.
    db.write_bytes(b"X" + original[1:])
    corrupted = db.read_bytes()
    with pytest.raises(RegistryError):
        PersonalLibraryRegistry(db)
    assert db.read_bytes() == corrupted


def test_failed_create_rolls_back_row(tmp_path, monkeypatch):
    registry = PersonalLibraryRegistry(tmp_path / "registry.sqlite")
    registry._db.execute("CREATE TRIGGER reject_insert BEFORE INSERT ON libraries BEGIN SELECT RAISE(ABORT, 'injected write failure'); END")
    with pytest.raises(sqlite3.IntegrityError):
        registry.create("Dance", "/root")
    assert registry._db.execute("SELECT count(*) FROM libraries").fetchone()[0] == 0
    assert not registry._db.in_transaction
    registry.close()


def test_registry_default_open_runs_integrity_checks_and_fast_open_skips_them(tmp_path, monkeypatch):
    db = tmp_path / "registry.sqlite"
    seed = PersonalLibraryRegistry(db)
    created = seed.create("Studio", "/studio/root")
    seed.close()

    real_connect = sqlite3.connect
    traced_default: list[str] = []

    def tracing_default(*args, **kwargs):
        conn = real_connect(*args, **kwargs)
        conn.set_trace_callback(traced_default.append)
        return conn

    monkeypatch.setattr("vip_fvs.personal_library_registry.sqlite3.connect", tracing_default)
    reg = PersonalLibraryRegistry(db)
    try:
        assert reg.get(created.library_id) == created
    finally:
        reg.close()
    assert any("BEGIN IMMEDIATE" in sql for sql in traced_default)
    assert any("PRAGMA quick_check" in sql for sql in traced_default)
    assert any("PRAGMA foreign_key_check" in sql for sql in traced_default)

    traced_fast: list[str] = []

    def tracing_fast(*args, **kwargs):
        conn = real_connect(*args, **kwargs)
        conn.set_trace_callback(traced_fast.append)
        return conn

    monkeypatch.setattr("vip_fvs.personal_library_registry.sqlite3.connect", tracing_fast)
    fast = PersonalLibraryRegistry(db, verify_integrity=False, read_only=True)
    try:
        assert fast.libraries() == (created,)
        assert not any("BEGIN IMMEDIATE" in sql for sql in traced_fast)
        assert not any("PRAGMA quick_check" in sql for sql in traced_fast)
        assert not any("PRAGMA foreign_key_check" in sql for sql in traced_fast)
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            fast.create("Blocked", "/blocked")
    finally:
        fast.close()


def test_registry_fast_open_preserves_permissions_schema_and_missing_file_guards(tmp_path):
    db = tmp_path / "registry.sqlite"
    with pytest.raises(ValueError, match="READ_ONLY_REQUIRED_TO_SKIP_INTEGRITY"):
        PersonalLibraryRegistry(db, verify_integrity=False, read_only=False)

    with pytest.raises(RegistryError, match="REGISTRY_INTEGRITY_FAILED"):
        PersonalLibraryRegistry(db, verify_integrity=False, read_only=True)
    assert not db.exists()

    PersonalLibraryRegistry(db).close()
    os.chmod(db, 0o644)
    with pytest.raises(RegistryError, match="REGISTRY_PERMISSIONS_TOO_OPEN"):
        PersonalLibraryRegistry(db, verify_integrity=False, read_only=True)
    os.chmod(db, 0o600)

    conn = sqlite3.connect(db)
    conn.execute("UPDATE registry_meta SET schema_version = 99")
    conn.commit()
    conn.close()
    with pytest.raises(RegistryError, match="REGISTRY_SCHEMA_VERSION_UNSUPPORTED"):
        PersonalLibraryRegistry(db, verify_integrity=False, read_only=True)


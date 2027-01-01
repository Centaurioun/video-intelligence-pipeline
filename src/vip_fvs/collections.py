"""Versioned, local persistence for source-attributed saved selections."""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import math
import re
import sqlite3
from pathlib import Path
from uuid import UUID, uuid4

from .media_presentation_contracts import HitKey

SCHEMA_VERSION = 3
DEFAULT_OWNER_SCOPE = "desktop"
MAX_TITLE_CHARS = 200
MAX_OWNER_SCOPE_CHARS = 4096
MAX_PAGE_SIZE = 100
MAX_WINDOW_QUERY_CHARS = 4096
_INT64_MIN = -(1 << 63)
_INT64_MAX = (1 << 63) - 1
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")
_EVIDENCE_CLASSES = frozenset({"MATCHED", "MEASURED", "VISUALLY_OBSERVED", "AUDIO_OBSERVED", "EDITORIAL_INFERENCE"})


@dataclass(frozen=True)
class Collection:
    collection_id: str
    title: str
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class SavedSelection:
    selection_id: str
    collection_id: str
    occurrence_id: str
    revision_id: str
    source_sha256: str
    stream_index: int
    pts: int
    timebase_num: int
    timebase_den: int
    generation_id: str | None
    semantic_space_id: str | None


@dataclass(frozen=True)
class WindowReferenceCandidate:
    hit_key: HitKey
    original_query: str
    original_rank: int
    score: float
    evidence_class: str


@dataclass(frozen=True)
class VerifiedWindowReference:
    hit_key: HitKey
    original_query: str
    original_rank: int
    score: float
    evidence_class: str

    def __post_init__(self) -> None:
        _validate_window_reference_fields(self.hit_key, self.original_query, self.original_rank,
                                          self.score, self.evidence_class)
        object.__setattr__(self, "score", float(self.score))


@dataclass(frozen=True)
class SavedWindowReference:
    selection_id: str
    collection_id: str
    hit_key: HitKey
    original_query: str
    original_rank: int
    score: float
    evidence_class: str
    created_at: str


def _validate_window_reference_fields(hit_key: object, original_query: object, original_rank: object,
                                      score: object, evidence_class: object) -> None:
    if type(hit_key) is not HitKey:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    if (type(original_query) is not str or not original_query.strip()
            or len(original_query) > MAX_WINDOW_QUERY_CHARS or "\x00" in original_query):
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    if type(original_rank) is not int or not 1 <= original_rank <= (1 << 63) - 1:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    try:
        finite_score = math.isfinite(float(score)) if type(score) in (int, float) else False
    except (OverflowError, ValueError):
        finite_score = False
    if not finite_score:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    if type(evidence_class) is not str or evidence_class not in _EVIDENCE_CLASSES:
        raise ValueError("COLLECTION_WINDOW_REFERENCE_INVALID")
    if hashlib.sha256(original_query.encode("utf-8")).hexdigest() != hit_key.query_sha256:
        raise ValueError("COLLECTION_WINDOW_QUERY_DIGEST_MISMATCH")


_V1_COLLECTIONS_SQL = (
    "CREATE TABLE collections (collection_id TEXT PRIMARY KEY, title TEXT NOT NULL, "
    "created_at TEXT NOT NULL, updated_at TEXT NOT NULL)"
)
_V3_COLLECTIONS_SQL = (
    "CREATE TABLE collections (collection_id TEXT PRIMARY KEY, title TEXT NOT NULL, "
    "created_at TEXT NOT NULL, updated_at TEXT NOT NULL, "
    "owner_scope TEXT NOT NULL DEFAULT 'desktop', UNIQUE(owner_scope, title))"
)
_SELECTIONS_SQL = (
    "CREATE TABLE selections (selection_id TEXT PRIMARY KEY, collection_id TEXT NOT NULL "
    "REFERENCES collections(collection_id) ON DELETE CASCADE, occurrence_id TEXT NOT NULL, "
    "revision_id TEXT NOT NULL, source_sha256 TEXT NOT NULL, stream_index INTEGER NOT NULL, "
    "pts INTEGER NOT NULL, timebase_num INTEGER NOT NULL, timebase_den INTEGER NOT NULL, "
    "generation_id TEXT, semantic_space_id TEXT, UNIQUE(collection_id, occurrence_id, "
    "revision_id, source_sha256, stream_index, pts, timebase_num, timebase_den))"
)
_WINDOW_REFERENCES_SQL = (
    "CREATE TABLE window_references ("
    "selection_id TEXT PRIMARY KEY, collection_id TEXT NOT NULL "
    "REFERENCES collections(collection_id) ON DELETE CASCADE, hit_key_json TEXT NOT NULL, "
    "original_query TEXT NOT NULL, original_rank INTEGER NOT NULL, score REAL NOT NULL, "
    "evidence_class TEXT NOT NULL, created_at TEXT NOT NULL, "
    "UNIQUE(collection_id, hit_key_json, original_query))"
)
_RENAME_TABLE_QUOTES = re.compile(r'\bcreate\s+table\s+"([a-z_]+)"')


def owner_scope_for_libraries(library_ids: Iterable[str]) -> str:
    """Derive canonical owner_scope from a collection's personal library set."""
    unique = sorted({lib for lib in library_ids if isinstance(lib, str) and lib})
    return f"personal:{','.join(unique)}" if unique else DEFAULT_OWNER_SCOPE


def _owner_scope(value: object) -> str:
    if (type(value) is not str or not value.strip()
            or len(value) > MAX_OWNER_SCOPE_CHARS or "\x00" in value):
        raise ValueError("COLLECTION_OWNER_SCOPE_INVALID")
    return value.strip()


def _create_v1_tables(db: sqlite3.Connection) -> None:
    db.execute(_V1_COLLECTIONS_SQL)
    db.execute(_SELECTIONS_SQL)


def _create_v3_tables(db: sqlite3.Connection) -> None:
    db.execute(_V3_COLLECTIONS_SQL)
    db.execute(_SELECTIONS_SQL)
    db.execute(_WINDOW_REFERENCES_SQL)


def _create_window_references_table(db: sqlite3.Connection) -> None:
    db.execute(_WINDOW_REFERENCES_SQL)


def _table_names(db: sqlite3.Connection) -> set[str]:
    rows = db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
    return {row[0] for row in rows}


def _validate_table_columns(db: sqlite3.Connection, table: str, expected: tuple[str, ...]) -> None:
    actual = tuple(row[1] for row in db.execute(f"PRAGMA table_info({table})"))
    if actual != expected:
        raise ValueError("COLLECTION_SCHEMA_INVALID")


def _normalize_ddl(value: str) -> str:
    unquoted = _RENAME_TABLE_QUOTES.sub(r"create table \1", value.lower())
    return "".join(unquoted.split())


def _expected_schema_for_version(version: int) -> tuple[set[str], dict[str, str], tuple[str, ...]]:
    tables = {"collections", "selections"} | ({"window_references"} if version >= 2 else set())
    collections_sql = _V3_COLLECTIONS_SQL if version >= 3 else _V1_COLLECTIONS_SQL
    collections_cols = (
        ("collection_id", "title", "created_at", "updated_at", "owner_scope")
        if version >= 3
        else ("collection_id", "title", "created_at", "updated_at")
    )
    expected_sql = {
        "collections": collections_sql,
        "selections": _SELECTIONS_SQL,
        "window_references": _WINDOW_REFERENCES_SQL,
    }
    return tables, expected_sql, collections_cols


def _validate_store_schema(db: sqlite3.Connection, version: int) -> None:
    expected_tables, expected_sql, collections_cols = _expected_schema_for_version(version)
    objects = db.execute("SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchall()
    if (_table_names(db) != expected_tables
            or any(kind != "table" and not (kind == "index" and sql is None)
                   for kind, _name, sql in objects)):
        raise ValueError("COLLECTION_SCHEMA_INVALID")
    actual_sql = {name: sql for kind, name, sql in objects if kind == "table"}
    for table in expected_tables:
        if actual_sql.get(table) is None or _normalize_ddl(actual_sql[table]) != _normalize_ddl(expected_sql[table]):
            raise ValueError("COLLECTION_SCHEMA_INVALID")
    _validate_table_columns(db, "collections", collections_cols)
    _validate_table_columns(db, "selections", ("selection_id", "collection_id", "occurrence_id", "revision_id", "source_sha256", "stream_index", "pts", "timebase_num", "timebase_den", "generation_id", "semantic_space_id"))
    if version >= 2:
        _validate_table_columns(db, "window_references", ("selection_id", "collection_id", "hit_key_json", "original_query", "original_rank", "score", "evidence_class", "created_at"))
    if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("COLLECTION_DATABASE_CORRUPT")


def _personal_library_from_hit_json(hit_json: object) -> str | None:
    try:
        record = json.loads(hit_json) if isinstance(hit_json, str) else None
    except json.JSONDecodeError:
        raise ValueError("COLLECTION_DATABASE_CORRUPT") from None
    if not isinstance(record, dict):
        raise ValueError("COLLECTION_DATABASE_CORRUPT")
    query_id = record.get("query_id")
    if isinstance(query_id, str) and query_id.startswith("personal:"):
        return query_id.removeprefix("personal:") or None
    return None


def _collection_personal_libraries(db: sqlite3.Connection, collection_id: str) -> set[str]:
    rows = db.execute(
        "SELECT hit_key_json FROM window_references WHERE collection_id=? ORDER BY rowid",
        (collection_id,),
    ).fetchall()
    return {lib for (hit_json,) in rows if (lib := _personal_library_from_hit_json(hit_json))}


def _candidate_titles(title: str, collection_id: str) -> Iterable[str]:
    yield title
    suffixes = [f" ({collection_id[:8]})", f" ({collection_id})"]
    for suffix in suffixes:
        yield f"{title[:MAX_TITLE_CHARS - len(suffix)].rstrip()}{suffix}"
    counter = 2
    while True:
        suffix = f" ({counter})"
        yield f"{title[:MAX_TITLE_CHARS - len(suffix)].rstrip()}{suffix}"
        counter += 1


def _disambiguate_title(
    title: str, collection_id: str, owner_scope: str, seen: set[tuple[str, str]],
) -> str:
    for candidate in _candidate_titles(title, collection_id):
        if (owner_scope, candidate) not in seen:
            return candidate
    raise AssertionError("unreachable")


def _backfill_v3_collections(db: sqlite3.Connection) -> None:
    db.execute(_V3_COLLECTIONS_SQL.replace("CREATE TABLE collections ", "CREATE TABLE collections_v3 ", 1))
    rows = db.execute(
        "SELECT collection_id, title, created_at, updated_at "
        "FROM collections ORDER BY created_at, collection_id"
    ).fetchall()
    seen: set[tuple[str, str]] = set()
    for collection_id, title, created_at, updated_at in rows:
        scope = owner_scope_for_libraries(_collection_personal_libraries(db, collection_id))
        unique_title = _disambiguate_title(title, collection_id, scope, seen)
        seen.add((scope, unique_title))
        db.execute(
            "INSERT INTO collections_v3 (collection_id, title, created_at, updated_at, owner_scope) "
            "VALUES (?, ?, ?, ?, ?)",
            (collection_id, unique_title, created_at, updated_at, scope),
        )


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _title(value: object) -> str:
    if type(value) is not str or not value.strip() or len(value) > MAX_TITLE_CHARS:
        raise ValueError("COLLECTION_TITLE_INVALID")
    return value.strip()


def _uuid(value: object, code: str) -> str:
    if type(value) is not str:
        raise ValueError(code)
    try:
        return str(UUID(value))
    except (ValueError, AttributeError):
        raise ValueError(code) from None


class CollectionStore:
    """Own one SQLite connection; future/corrupt stores fail without replacement."""

    def __init__(self, path: str | Path, *, window_reference_verifier: object | None = None) -> None:
        if window_reference_verifier is not None and not callable(getattr(window_reference_verifier, "verify", None)):
            raise ValueError("COLLECTION_WINDOW_VERIFIER_INVALID")
        self._window_reference_verifier = window_reference_verifier
        self.path = Path(path)
        existed = self.path.exists()
        if self.path.is_symlink() or (existed and not self.path.is_file()):
            raise ValueError("COLLECTION_DATABASE_INVALID")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(self.path, isolation_level=None)
        try:
            self._db.execute("PRAGMA foreign_keys=ON")
            if existed:
                try:
                    result = self._db.execute("PRAGMA integrity_check").fetchone()
                except sqlite3.DatabaseError:
                    raise ValueError("COLLECTION_DATABASE_CORRUPT") from None
                if result != ("ok",):
                    raise ValueError("COLLECTION_DATABASE_CORRUPT")
            version = self._db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1, 2, SCHEMA_VERSION):
                raise ValueError("COLLECTION_SCHEMA_UNSUPPORTED")
            if (version == 0 and existed
                    and self._db.execute(
                        "SELECT 1 FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' LIMIT 1"
                    ).fetchone() is not None):
                raise ValueError("COLLECTION_SCHEMA_UNSUPPORTED")
            self._initialize_schema(version)
        except Exception:
            self._db.close()
            raise

    def _initialize_schema(self, version: int) -> None:
        if version == 0:
            self._create_fresh_v3()
        elif version == 1:
            _validate_store_schema(self._db, 1)
            self._migrate_v1_to_v2()
            self._migrate_v2_to_v3()
        elif version == 2:
            _validate_store_schema(self._db, 2)
            self._migrate_v2_to_v3()
        else:
            _validate_store_schema(self._db, SCHEMA_VERSION)

    def _create_fresh_v3(self) -> None:
        self._db.execute("BEGIN IMMEDIATE")
        try:
            _create_v3_tables(self._db)
            self._db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
            _validate_store_schema(self._db, SCHEMA_VERSION)
            self._db.execute("COMMIT")
        except Exception:
            if self._db.in_transaction:
                self._db.execute("ROLLBACK")
            raise

    def _migrate_v1_to_v2(self) -> None:
        self._db.execute("BEGIN IMMEDIATE")
        try:
            _create_window_references_table(self._db)
            self._db.execute("PRAGMA user_version=2")
            _validate_store_schema(self._db, 2)
            self._db.execute("COMMIT")
        except Exception:
            if self._db.in_transaction:
                self._db.execute("ROLLBACK")
            raise

    def _migrate_v2_to_v3(self) -> None:
        self._db.execute("PRAGMA foreign_keys=OFF")
        try:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                _backfill_v3_collections(self._db)
                self._db.execute("DROP TABLE collections")
                self._db.execute("ALTER TABLE collections_v3 RENAME TO collections")
                self._db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
                _validate_store_schema(self._db, SCHEMA_VERSION)
                self._db.execute("COMMIT")
            except Exception:
                if self._db.in_transaction:
                    self._db.execute("ROLLBACK")
                raise
        finally:
            self._db.execute("PRAGMA foreign_keys=ON")

    def close(self) -> None:
        self._db.close()

    @contextmanager
    def atomic_batch(self):
        """Commit a verified set of store operations together or roll it all back."""
        with self._transaction():
            yield

    @contextmanager
    def _transaction(self):
        if self._db.in_transaction:
            self._db.execute("SAVEPOINT collection_item")
            try:
                yield
            except Exception:
                self._db.execute("ROLLBACK TO collection_item")
                raise
            finally:
                self._db.execute("RELEASE collection_item")
            return
        self._db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self._db.execute("COMMIT")
        except Exception:
            if self._db.in_transaction:
                self._db.execute("ROLLBACK")
            raise

    def create(self, title: str, owner_scope: str = DEFAULT_OWNER_SCOPE) -> Collection:
        name, scope, now = _title(title), _owner_scope(owner_scope), _now()
        row_id = str(uuid4())
        try:
            with self._transaction():
                self._db.execute(
                    "INSERT INTO collections (collection_id, title, created_at, updated_at, owner_scope) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (row_id, name, now, now, scope),
                )
        except sqlite3.IntegrityError:
            raise ValueError("COLLECTION_NAME_IN_USE") from None
        return Collection(row_id, name, now, now)

    def find_by_scope_title(self, owner_scope: str, title: str) -> Collection | None:
        scope, name = _owner_scope(owner_scope), _title(title)
        row = self._db.execute(
            "SELECT collection_id,title,created_at,updated_at FROM collections "
            "WHERE owner_scope=? AND title=?",
            (scope, name),
        ).fetchone()
        return Collection(*row) if row is not None else None

    def get(self, collection_id: str) -> Collection:
        key = _uuid(collection_id, "COLLECTION_NOT_FOUND")
        row = self._db.execute(
            "SELECT collection_id,title,created_at,updated_at FROM collections WHERE collection_id=?",
            (key,),
        ).fetchone()
        if row is None:
            raise ValueError("COLLECTION_NOT_FOUND")
        return Collection(*row)

    def list_collections(self, *, limit: int = 50, offset: int = 0) -> tuple[Collection, ...]:
        if type(limit) is not int or not 1 <= limit <= MAX_PAGE_SIZE or type(offset) is not int or offset < 0:
            raise ValueError("COLLECTION_PAGE_INVALID")
        rows = self._db.execute(
            "SELECT collection_id,title,created_at,updated_at FROM collections "
            "ORDER BY updated_at DESC,collection_id LIMIT ? OFFSET ?", (limit, offset)
        ).fetchall()
        return tuple(Collection(*row) for row in rows)

    def rename(self, collection_id: str, title: str) -> Collection:
        key, name, now = _uuid(collection_id, "COLLECTION_NOT_FOUND"), _title(title), _now()
        try:
            with self._transaction():
                cursor = self._db.execute(
                    "UPDATE collections SET title=?,updated_at=? WHERE collection_id=?", (name, now, key)
                )
                if cursor.rowcount != 1:
                    raise ValueError("COLLECTION_NOT_FOUND")
        except sqlite3.IntegrityError:
            raise ValueError("COLLECTION_NAME_IN_USE") from None
        return self.get(key)

    def add_selection(self, collection_id: str, evidence: dict) -> SavedSelection:
        key = _uuid(collection_id, "COLLECTION_NOT_FOUND")
        required = {"occurrence_id", "revision_id", "source_sha256", "stream_index", "pts", "timebase_num", "timebase_den"}
        if type(evidence) is not dict or not required <= set(evidence):
            raise ValueError("COLLECTION_SELECTION_IDENTITY_INVALID")
        occurrence, revision, digest = (evidence[name] for name in ("occurrence_id", "revision_id", "source_sha256"))
        ints = (evidence["stream_index"], evidence["pts"], evidence["timebase_num"], evidence["timebase_den"])
        if (type(occurrence) is not str or not occurrence or type(revision) is not str or not revision
                or type(digest) is not str or not _SHA256.fullmatch(digest)
                or any(type(value) is not int for value in ints)
                or not 0 <= ints[0] <= _INT64_MAX
                or not _INT64_MIN <= ints[1] <= _INT64_MAX
                or not 1 <= ints[2] <= _INT64_MAX
                or not 1 <= ints[3] <= _INT64_MAX):
            raise ValueError("COLLECTION_SELECTION_IDENTITY_INVALID")
        generation, space = evidence.get("generation_id"), evidence.get("semantic_space_id")
        if (generation is None) != (space is None) or any(
            value is not None and (type(value) is not str or not value) for value in (generation, space)
        ):
            raise ValueError("COLLECTION_SELECTION_PROVENANCE_INVALID")
        selection = SavedSelection(str(uuid4()), key, occurrence, revision, digest, *ints, generation, space)
        now = _now()
        try:
            with self._transaction():
                self._db.execute(
                    "INSERT INTO selections VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (selection.selection_id, key, occurrence, revision, digest, *ints, generation, space),
                )
                self._db.execute("UPDATE collections SET updated_at=? WHERE collection_id=?", (now, key))
        except sqlite3.IntegrityError as exc:
            if "FOREIGN KEY" in str(exc):
                raise ValueError("COLLECTION_NOT_FOUND") from None
            raise ValueError("COLLECTION_SELECTION_DUPLICATE") from None
        return selection

    def list_selections(self, collection_id: str, *, limit: int = 100, offset: int = 0) -> tuple[SavedSelection, ...]:
        key = _uuid(collection_id, "COLLECTION_NOT_FOUND")
        if type(limit) is not int or not 1 <= limit <= MAX_PAGE_SIZE or type(offset) is not int or offset < 0:
            raise ValueError("COLLECTION_PAGE_INVALID")
        self.get(key)
        rows = self._db.execute(
            "SELECT selection_id,collection_id,occurrence_id,revision_id,source_sha256,stream_index,"
            "pts,timebase_num,timebase_den,generation_id,semantic_space_id FROM selections "
            "WHERE collection_id=? ORDER BY rowid LIMIT ? OFFSET ?", (key, limit, offset)
        ).fetchall()
        return tuple(SavedSelection(*row) for row in rows)

    def remove_selection(self, collection_id: str, selection_id: str) -> None:
        key = _uuid(collection_id, "COLLECTION_SELECTION_NOT_FOUND")
        selection = _uuid(selection_id, "COLLECTION_SELECTION_NOT_FOUND")
        with self._transaction():
            cursor = self._db.execute(
                "DELETE FROM selections WHERE collection_id=? AND selection_id=?", (key, selection)
            )
            if cursor.rowcount != 1:
                raise ValueError("COLLECTION_SELECTION_NOT_FOUND")

    def add_window_reference(self, collection_id: str,
                             candidate: WindowReferenceCandidate) -> SavedWindowReference:
        key = _uuid(collection_id, "COLLECTION_NOT_FOUND")
        if type(candidate) is not WindowReferenceCandidate:
            raise ValueError("COLLECTION_WINDOW_REFERENCE_UNVERIFIED")
        verifier = self._window_reference_verifier
        if verifier is None:
            raise ValueError("COLLECTION_WINDOW_VERIFIER_UNAVAILABLE")
        reference = verifier.verify(candidate)
        if type(reference) is not VerifiedWindowReference:
            raise ValueError("COLLECTION_WINDOW_REFERENCE_UNVERIFIED")
        _validate_window_reference_fields(reference.hit_key, reference.original_query,
                                          reference.original_rank, reference.score,
                                          reference.evidence_class)
        selection_id, created_at = str(uuid4()), _now()
        hit_json = json.dumps(reference.hit_key.to_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        try:
            with self._transaction():
                self._db.execute(
                    "INSERT INTO window_references VALUES (?,?,?,?,?,?,?,?)",
                    (selection_id, key, hit_json, reference.original_query,
                     reference.original_rank, reference.score, reference.evidence_class, created_at),
                )
                self._db.execute("UPDATE collections SET updated_at=? WHERE collection_id=?", (created_at, key))
        except sqlite3.IntegrityError as exc:
            if "FOREIGN KEY" in str(exc):
                raise ValueError("COLLECTION_NOT_FOUND") from None
            raise ValueError("COLLECTION_WINDOW_REFERENCE_DUPLICATE") from None
        return SavedWindowReference(selection_id, key, reference.hit_key, reference.original_query,
                                    reference.original_rank, reference.score,
                                    reference.evidence_class, created_at)

    def list_window_references(self, collection_id: str, *, limit: int = 50,
                               offset: int = 0) -> tuple[SavedWindowReference, ...]:
        key = _uuid(collection_id, "COLLECTION_NOT_FOUND")
        if type(limit) is not int or not 1 <= limit <= MAX_PAGE_SIZE or type(offset) is not int or offset < 0:
            raise ValueError("COLLECTION_PAGE_INVALID")
        self.get(key)
        rows = self._db.execute(
            "SELECT selection_id,collection_id,hit_key_json,original_query,original_rank,score,evidence_class,created_at "
            "FROM window_references WHERE collection_id=? ORDER BY rowid LIMIT ? OFFSET ?",
            (key, limit, offset),
        ).fetchall()
        results = []
        for selection_id, collection_id, hit_json, query, rank, score, evidence_class, created_at in rows:
            try:
                hit_record = json.loads(hit_json)
                hit = HitKey.from_dict(hit_record)
                _validate_window_reference_fields(hit, query, rank, score, evidence_class)
            except (TypeError, ValueError, json.JSONDecodeError):
                raise ValueError("COLLECTION_DATABASE_CORRUPT") from None
            results.append(SavedWindowReference(selection_id, collection_id, hit, query,
                                                rank, score, evidence_class, created_at))
        return tuple(results)

    def remove_window_reference(self, collection_id: str, selection_id: str) -> None:
        key = _uuid(collection_id, "COLLECTION_WINDOW_REFERENCE_NOT_FOUND")
        selection = _uuid(selection_id, "COLLECTION_WINDOW_REFERENCE_NOT_FOUND")
        with self._transaction():
            cursor = self._db.execute(
                "DELETE FROM window_references WHERE collection_id=? AND selection_id=?",
                (key, selection),
            )
            if cursor.rowcount != 1:
                raise ValueError("COLLECTION_WINDOW_REFERENCE_NOT_FOUND")

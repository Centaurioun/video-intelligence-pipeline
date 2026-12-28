"""Versioned, local persistence for source-attributed saved selections."""
from __future__ import annotations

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

SCHEMA_VERSION = 2
MAX_TITLE_CHARS = 200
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


@dataclass(frozen=True)
class CollectionSummaryRow:
    collection: Collection
    window_count: int
    query_ids: tuple[str, ...]


def _extract_window_query_id(hit_json: str) -> str:
    try:
        record = json.loads(hit_json)
    except (TypeError, ValueError, json.JSONDecodeError):
        raise ValueError("COLLECTION_DATABASE_CORRUPT") from None
    query_id = record.get("query_id") if type(record) is dict else None
    if type(query_id) is not str or not query_id:
        raise ValueError("COLLECTION_DATABASE_CORRUPT")
    return query_id


def _group_collection_summaries(rows: list[tuple[object, ...]]) -> tuple[CollectionSummaryRow, ...]:
    ordered: list[Collection] = []
    counts: dict[str, int] = {}
    query_ids: dict[str, list[str]] = {}
    for collection_id, title, created_at, updated_at, hit_json in rows:
        if collection_id not in counts:
            ordered.append(Collection(collection_id, title, created_at, updated_at))
            counts[collection_id] = 0
            query_ids[collection_id] = []
        if hit_json is not None:
            counts[collection_id] += 1
            query_ids[collection_id].append(_extract_window_query_id(hit_json))
    return tuple(
        CollectionSummaryRow(col, counts[col.collection_id], tuple(query_ids[col.collection_id]))
        for col in ordered
    )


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


def _create_v1_tables(db: sqlite3.Connection) -> None:
    db.execute("CREATE TABLE collections (collection_id TEXT PRIMARY KEY, title TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)")
    db.execute("CREATE TABLE selections (selection_id TEXT PRIMARY KEY, collection_id TEXT NOT NULL REFERENCES collections(collection_id) ON DELETE CASCADE, occurrence_id TEXT NOT NULL, revision_id TEXT NOT NULL, source_sha256 TEXT NOT NULL, stream_index INTEGER NOT NULL, pts INTEGER NOT NULL, timebase_num INTEGER NOT NULL, timebase_den INTEGER NOT NULL, generation_id TEXT, semantic_space_id TEXT, UNIQUE(collection_id, occurrence_id, revision_id, source_sha256, stream_index, pts, timebase_num, timebase_den))")


def _create_window_references_table(db: sqlite3.Connection) -> None:
    db.execute(
        "CREATE TABLE window_references ("
        "selection_id TEXT PRIMARY KEY, collection_id TEXT NOT NULL "
        "REFERENCES collections(collection_id) ON DELETE CASCADE, hit_key_json TEXT NOT NULL, "
        "original_query TEXT NOT NULL, original_rank INTEGER NOT NULL, score REAL NOT NULL, "
        "evidence_class TEXT NOT NULL, created_at TEXT NOT NULL, "
        "UNIQUE(collection_id, hit_key_json, original_query))"
    )


def _table_names(db: sqlite3.Connection) -> set[str]:
    rows = db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
    return {row[0] for row in rows}


def _validate_table_columns(db: sqlite3.Connection, table: str, expected: tuple[str, ...]) -> None:
    actual = tuple(row[1] for row in db.execute(f"PRAGMA table_info({table})"))
    if actual != expected:
        raise ValueError("COLLECTION_SCHEMA_INVALID")


def _validate_store_schema(db: sqlite3.Connection, version: int) -> None:
    expected_tables = {"collections", "selections"} | ({"window_references"} if version == 2 else set())
    objects = db.execute("SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchall()
    if (_table_names(db) != expected_tables
            or any(kind != "table" and not (kind == "index" and sql is None)
                   for kind, _name, sql in objects)):
        raise ValueError("COLLECTION_SCHEMA_INVALID")
    expected_sql = {
        "collections": "CREATE TABLE collections (collection_id TEXT PRIMARY KEY, title TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL)",
        "selections": "CREATE TABLE selections (selection_id TEXT PRIMARY KEY, collection_id TEXT NOT NULL REFERENCES collections(collection_id) ON DELETE CASCADE, occurrence_id TEXT NOT NULL, revision_id TEXT NOT NULL, source_sha256 TEXT NOT NULL, stream_index INTEGER NOT NULL, pts INTEGER NOT NULL, timebase_num INTEGER NOT NULL, timebase_den INTEGER NOT NULL, generation_id TEXT, semantic_space_id TEXT, UNIQUE(collection_id, occurrence_id, revision_id, source_sha256, stream_index, pts, timebase_num, timebase_den))",
        "window_references": "CREATE TABLE window_references (selection_id TEXT PRIMARY KEY, collection_id TEXT NOT NULL REFERENCES collections(collection_id) ON DELETE CASCADE, hit_key_json TEXT NOT NULL, original_query TEXT NOT NULL, original_rank INTEGER NOT NULL, score REAL NOT NULL, evidence_class TEXT NOT NULL, created_at TEXT NOT NULL, UNIQUE(collection_id, hit_key_json, original_query))",
    }
    actual_sql = {name: sql for kind, name, sql in objects if kind == "table"}
    normalize = lambda value: "".join(value.lower().split())
    for table in expected_tables:
        if actual_sql.get(table) is None or normalize(actual_sql[table]) != normalize(expected_sql[table]):
            raise ValueError("COLLECTION_SCHEMA_INVALID")
    _validate_table_columns(db, "collections", ("collection_id", "title", "created_at", "updated_at"))
    _validate_table_columns(db, "selections", ("selection_id", "collection_id", "occurrence_id", "revision_id", "source_sha256", "stream_index", "pts", "timebase_num", "timebase_den", "generation_id", "semantic_space_id"))
    if version == 2:
        _validate_table_columns(db, "window_references", ("selection_id", "collection_id", "hit_key_json", "original_query", "original_rank", "score", "evidence_class", "created_at"))
    if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("COLLECTION_DATABASE_CORRUPT")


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
            if version not in (0, 1, SCHEMA_VERSION):
                raise ValueError("COLLECTION_SCHEMA_UNSUPPORTED")
            if (version == 0 and existed
                    and self._db.execute(
                        "SELECT 1 FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' LIMIT 1"
                    ).fetchone() is not None):
                raise ValueError("COLLECTION_SCHEMA_UNSUPPORTED")
            if version == 1:
                _validate_store_schema(self._db, 1)
                self._migrate_v1_to_v2()
            elif version == 0:
                self._db.execute("BEGIN IMMEDIATE")
                try:
                    _create_v1_tables(self._db)
                    _create_window_references_table(self._db)
                    self._db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
                    _validate_store_schema(self._db, SCHEMA_VERSION)
                    self._db.execute("COMMIT")
                except Exception:
                    if self._db.in_transaction:
                        self._db.execute("ROLLBACK")
                    raise
            else:
                _validate_store_schema(self._db, SCHEMA_VERSION)
        except Exception:
            self._db.close()
            raise

    def _migrate_v1_to_v2(self) -> None:
        self._db.execute("BEGIN IMMEDIATE")
        try:
            _create_window_references_table(self._db)
            self._db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
            _validate_store_schema(self._db, SCHEMA_VERSION)
            self._db.execute("COMMIT")
        except Exception:
            if self._db.in_transaction:
                self._db.execute("ROLLBACK")
            raise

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

    def create(self, title: str) -> Collection:
        name, now = _title(title), _now()
        row_id = str(uuid4())
        with self._transaction():
            self._db.execute(
                "INSERT INTO collections VALUES (?, ?, ?, ?)", (row_id, name, now, now)
            )
        return Collection(row_id, name, now, now)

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

    def list_collection_window_summaries(self) -> tuple[CollectionSummaryRow, ...]:
        """Read all collections with their window counts and query IDs in one read transaction."""
        rows = self._db.execute(
            "SELECT c.collection_id,c.title,c.created_at,c.updated_at,w.hit_key_json "
            "FROM collections c "
            "LEFT JOIN window_references w ON w.collection_id=c.collection_id "
            "ORDER BY c.updated_at DESC,c.collection_id,w.rowid"
        ).fetchall()
        return _group_collection_summaries(rows)

    def rename(self, collection_id: str, title: str) -> Collection:
        key, name, now = _uuid(collection_id, "COLLECTION_NOT_FOUND"), _title(title), _now()
        with self._transaction():
            cursor = self._db.execute(
                "UPDATE collections SET title=?,updated_at=? WHERE collection_id=?", (name, now, key)
            )
            if cursor.rowcount != 1:
                raise ValueError("COLLECTION_NOT_FOUND")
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

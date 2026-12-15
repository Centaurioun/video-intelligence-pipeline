"""Versioned, local persistence for source-attributed saved selections."""
from __future__ import annotations

from dataclasses import dataclass
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import re
import sqlite3
from pathlib import Path
from uuid import UUID, uuid4

SCHEMA_VERSION = 2
MAX_TITLE_CHARS = 200
MAX_PAGE_SIZE = 100
_SHA256 = re.compile(r"[0-9a-f]{64}\Z")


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
    selection_kind: str = "POINT"
    window_hit: dict | None = None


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

    def __init__(self, path: str | Path) -> None:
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
            if version == 0 and existed and self._db.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchone():
                raise ValueError("COLLECTION_SCHEMA_UNSUPPORTED")
            if version == 0:
                self._db.execute("BEGIN IMMEDIATE")
                try:
                    self._create_v1_schema()
                    self._upgrade_to_v2()
                    self._db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
                    self._db.execute("COMMIT")
                except Exception:
                    if self._db.in_transaction:
                        self._db.execute("ROLLBACK")
                    raise
            elif version == 1:
                self._db.execute("BEGIN IMMEDIATE")
                try:
                    self._upgrade_to_v2()
                    self._db.execute(f"PRAGMA user_version={SCHEMA_VERSION}")
                    self._db.execute("COMMIT")
                except Exception:
                    if self._db.in_transaction:
                        self._db.execute("ROLLBACK")
                    raise
        except Exception:
            self._db.close()
            raise

    def _create_v1_schema(self) -> None:
        self._db.execute(
            "CREATE TABLE collections (collection_id TEXT PRIMARY KEY, title TEXT NOT NULL, "
            "created_at TEXT NOT NULL, updated_at TEXT NOT NULL)"
        )
        self._db.execute(
            "CREATE TABLE selections (selection_id TEXT PRIMARY KEY, collection_id TEXT NOT NULL "
            "REFERENCES collections(collection_id) ON DELETE CASCADE, occurrence_id TEXT NOT NULL, "
            "revision_id TEXT NOT NULL, source_sha256 TEXT NOT NULL, stream_index INTEGER NOT NULL, "
            "pts INTEGER NOT NULL, timebase_num INTEGER NOT NULL, timebase_den INTEGER NOT NULL, "
            "generation_id TEXT, semantic_space_id TEXT, UNIQUE(collection_id, occurrence_id, "
            "revision_id, source_sha256, stream_index, pts, timebase_num, timebase_den))"
        )

    def _upgrade_to_v2(self) -> None:
        required = {"selection_id", "collection_id", "occurrence_id", "revision_id", "source_sha256",
                    "stream_index", "pts", "timebase_num", "timebase_den", "generation_id",
                    "semantic_space_id"}
        columns = {row[1] for row in self._db.execute("PRAGMA table_info(selections)")}
        if not required <= columns:
            raise ValueError("COLLECTION_SCHEMA_UNSUPPORTED")
        self._db.execute(
            "CREATE TABLE selections_v2 (selection_id TEXT PRIMARY KEY, collection_id TEXT NOT NULL "
            "REFERENCES collections(collection_id) ON DELETE CASCADE, occurrence_id TEXT NOT NULL, "
            "revision_id TEXT NOT NULL, source_sha256 TEXT NOT NULL, stream_index INTEGER NOT NULL, "
            "pts INTEGER NOT NULL, timebase_num INTEGER NOT NULL, timebase_den INTEGER NOT NULL, "
            "generation_id TEXT, semantic_space_id TEXT, selection_kind TEXT NOT NULL DEFAULT 'POINT', "
            "window_hit_json TEXT)"
        )
        self._db.execute(
            "INSERT INTO selections_v2 (rowid,selection_id,collection_id,occurrence_id,revision_id,source_sha256,"
            "stream_index,pts,timebase_num,timebase_den,generation_id,semantic_space_id,selection_kind,window_hit_json) "
            "SELECT rowid,selection_id,collection_id,occurrence_id,revision_id,source_sha256,stream_index,pts,"
            "timebase_num,timebase_den,generation_id,semantic_space_id,'POINT',NULL FROM selections"
        )
        self._db.execute("DROP TABLE selections")
        self._db.execute("ALTER TABLE selections_v2 RENAME TO selections")
        self._db.execute(
            "CREATE UNIQUE INDEX selections_point_identity ON selections(collection_id,occurrence_id,revision_id,"
            "source_sha256,stream_index,pts,timebase_num,timebase_den) WHERE selection_kind='POINT'"
        )
        self._db.execute(
            "CREATE UNIQUE INDEX selections_window_identity ON selections(collection_id,window_hit_json) "
            "WHERE selection_kind='WINDOW'"
        )

    @staticmethod
    def _selection_from_row(row) -> SavedSelection:
        base, kind, hit_json = row[:11], row[11], row[12]
        return SavedSelection(*base, kind, json.loads(hit_json) if hit_json is not None else None)

    def close(self) -> None:
        self._db.close()

    @contextmanager
    def _transaction(self):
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
                or ints[0] < 0 or ints[2] <= 0 or ints[3] <= 0):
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
                    "INSERT INTO selections (selection_id,collection_id,occurrence_id,revision_id,source_sha256,"
                    "stream_index,pts,timebase_num,timebase_den,generation_id,semantic_space_id) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (selection.selection_id, key, occurrence, revision, digest, *ints, generation, space),
                )
                self._db.execute("UPDATE collections SET updated_at=? WHERE collection_id=?", (now, key))
        except sqlite3.IntegrityError as exc:
            if "FOREIGN KEY" in str(exc):
                raise ValueError("COLLECTION_NOT_FOUND") from None
            raise ValueError("COLLECTION_SELECTION_DUPLICATE") from None
        return selection

    def add_window_selection(self, collection_id: str, hit: dict) -> SavedSelection:
        key = _uuid(collection_id, "COLLECTION_NOT_FOUND")
        fields = {"query_id", "query_sha256", "snapshot_sha256", "compatibility_sha256", "generation_id",
                  "revision_id", "row_id", "expected_ordinal", "window_fingerprint", "occurrence_id",
                  "source_revision_id", "source_sha256", "stream_index", "start_pts",
                  "end_pts_exclusive", "timebase_num", "timebase_den"}
        if type(hit) is not dict or set(hit) != fields:
            raise ValueError("COLLECTION_SELECTION_IDENTITY_INVALID")
        text_fields = ("query_id", "generation_id", "revision_id", "occurrence_id", "source_revision_id")
        digest_fields = ("query_sha256", "snapshot_sha256", "compatibility_sha256", "window_fingerprint", "source_sha256")
        int_fields = ("row_id", "expected_ordinal", "stream_index", "start_pts", "end_pts_exclusive",
                      "timebase_num", "timebase_den")
        if (any(type(hit[name]) is not str or not hit[name].strip() or len(hit[name]) > 256 or "\x00" in hit[name]
                for name in text_fields)
                or any(type(hit[name]) is not str or not _SHA256.fullmatch(hit[name]) for name in digest_fields)
                or any(type(hit[name]) is not int or not -(1 << 63) <= hit[name] < (1 << 63) for name in int_fields)
                or any(hit[name] < 0 for name in ("row_id", "expected_ordinal", "stream_index"))
                or any(hit[name] <= 0 for name in ("timebase_num", "timebase_den"))
                or hit["end_pts_exclusive"] <= hit["start_pts"]):
            raise ValueError("COLLECTION_SELECTION_IDENTITY_INVALID")
        canonical_hit = {name: hit[name] for name in sorted(fields)}
        hit_json = json.dumps(canonical_hit, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        now = _now()
        try:
            with self._transaction():
                cursor = self._db.execute("SELECT 1 FROM collections WHERE collection_id=?", (key,))
                if cursor.fetchone() is None:
                    raise ValueError("COLLECTION_NOT_FOUND")
                selection_id = str(uuid4())
                self._db.execute(
                    "INSERT INTO selections (selection_id,collection_id,occurrence_id,revision_id,source_sha256,"
                    "stream_index,pts,timebase_num,timebase_den,generation_id,semantic_space_id,selection_kind,window_hit_json) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,'WINDOW',?)",
                    (selection_id, key, hit["occurrence_id"], hit["source_revision_id"], hit["source_sha256"],
                     hit["stream_index"], hit["start_pts"], hit["timebase_num"], hit["timebase_den"],
                     hit["generation_id"], None, hit_json),
                )
                self._db.execute("UPDATE collections SET updated_at=? WHERE collection_id=?", (now, key))
        except sqlite3.IntegrityError as exc:
            if "UNIQUE" in str(exc):
                raise ValueError("COLLECTION_SELECTION_DUPLICATE") from None
            raise
        return SavedSelection(selection_id, key, hit["occurrence_id"], hit["source_revision_id"],
                              hit["source_sha256"], hit["stream_index"], hit["start_pts"],
                              hit["timebase_num"], hit["timebase_den"], hit["generation_id"], None,
                              "WINDOW", canonical_hit)

    def list_selections(self, collection_id: str, *, limit: int = 100, offset: int = 0) -> tuple[SavedSelection, ...]:
        key = _uuid(collection_id, "COLLECTION_NOT_FOUND")
        if type(limit) is not int or not 1 <= limit <= MAX_PAGE_SIZE or type(offset) is not int or offset < 0:
            raise ValueError("COLLECTION_PAGE_INVALID")
        self.get(key)
        rows = self._db.execute(
            "SELECT selection_id,collection_id,occurrence_id,revision_id,source_sha256,stream_index,"
            "pts,timebase_num,timebase_den,generation_id,semantic_space_id,selection_kind,window_hit_json FROM selections "
            "WHERE collection_id=? ORDER BY rowid LIMIT ? OFFSET ?", (key, limit, offset)
        ).fetchall()
        return tuple(self._selection_from_row(row) for row in rows)

    def remove_selection(self, collection_id: str, selection_id: str) -> None:
        key = _uuid(collection_id, "COLLECTION_SELECTION_NOT_FOUND")
        selection = _uuid(selection_id, "COLLECTION_SELECTION_NOT_FOUND")
        with self._transaction():
            cursor = self._db.execute(
                "DELETE FROM selections WHERE collection_id=? AND selection_id=?", (key, selection)
            )
            if cursor.rowcount != 1:
                raise ValueError("COLLECTION_SELECTION_NOT_FOUND")

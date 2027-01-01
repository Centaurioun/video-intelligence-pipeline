"""Transactional SQLite registry for user-created personal libraries.

This module records library metadata only; it never accesses library roots.
"""
from __future__ import annotations

from dataclasses import dataclass
import re
import sqlite3
import uuid
from pathlib import Path

from ._private_sqlite_store import (
    PrivateSqliteErrors,
    PrivateSqliteSpec,
    open_private_sqlite_store,
)

SCHEMA_VERSION = 1
_ID_RE = re.compile(r"^[a-z][a-z0-9_]*_[0-9a-f]{32}$")


@dataclass(frozen=True)
class _OpaqueId:
    value: str
    prefix = ""

    def __post_init__(self) -> None:
        if not isinstance(self.value, str) or not _ID_RE.fullmatch(self.value):
            raise ValueError("IDENTITY_INVALID")
        if not self.value.startswith(type(self).prefix + "_"):
            raise ValueError("IDENTITY_DOMAIN_MISMATCH")

    @classmethod
    def new(cls):
        return cls(cls.prefix + "_" + uuid.uuid4().hex)


class LibraryId(_OpaqueId): prefix = "lib"
class OccurrenceId(_OpaqueId): prefix = "occ"
class ContentId(_OpaqueId): prefix = "cnt"
class SourceRevisionId(_OpaqueId): prefix = "rev"
class ArtifactProcessingId(_OpaqueId): prefix = "proc"


class RegistryError(RuntimeError):
    """Registry is corrupt or cannot be safely migrated."""


@dataclass(frozen=True)
class Library:
    library_id: str
    name: str
    root_path: str


def _create_registry_schema(db: sqlite3.Connection) -> None:
    db.execute("CREATE TABLE registry_meta (schema_version INTEGER NOT NULL)")
    db.execute("INSERT INTO registry_meta VALUES (?)", (SCHEMA_VERSION,))
    db.execute("""CREATE TABLE libraries (
            library_id TEXT PRIMARY KEY,
            name TEXT NOT NULL COLLATE NOCASE UNIQUE,
            root_path TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")


def _validate_library_row(row: tuple) -> None:
    try:
        LibraryId(row[0])
    except ValueError as exc:
        raise RegistryError("REGISTRY_DATA_INVALID") from exc
    if any(not isinstance(value, str) or not value for value in row[1:]):
        raise RegistryError("REGISTRY_DATA_INVALID")


def _validate_registry_rows(db: sqlite3.Connection) -> None:
    rows = db.execute(
        "SELECT library_id,name,root_path,created_at,updated_at FROM libraries"
    )
    for row in rows:
        _validate_library_row(row)


_REGISTRY_SPEC = PrivateSqliteSpec(
    meta_table="registry_meta",
    required_tables=frozenset({"registry_meta", "libraries"}),
    schema_version=SCHEMA_VERSION,
    create_schema=_create_registry_schema,
    validate_rows=_validate_registry_rows,
    errors=PrivateSqliteErrors(
        error_type=RegistryError,
        path_unsafe="REGISTRY_PATH_UNSAFE",
        owner_mismatch="REGISTRY_OWNER_MISMATCH",
        permissions_too_open="REGISTRY_PERMISSIONS_TOO_OPEN",
        integrity_failed="REGISTRY_INTEGRITY_FAILED",
        foreign_key_failed="REGISTRY_FOREIGN_KEY_INTEGRITY_FAILED",
        schema_corrupt="REGISTRY_SCHEMA_CORRUPT",
        schema_version_unsupported="REGISTRY_SCHEMA_VERSION_UNSUPPORTED",
        data_invalid="REGISTRY_DATA_INVALID",
    ),
)


class PersonalLibraryRegistry:
    """Schema-versioned registry using SQLite's transactional writer lock."""

    def __init__(self, database: str | Path):
        self.database = str(database)
        self._db = open_private_sqlite_store(self.database, _REGISTRY_SPEC)

    def close(self) -> None:
        self._db.close()

    def create(self, name: str, root_path: str) -> Library:
        if not isinstance(name, str) or not name.strip() or not isinstance(root_path, str) or not root_path:
            raise ValueError("LIBRARY_METADATA_INVALID")
        library_id = LibraryId.new().value
        try:
            self._db.execute("BEGIN IMMEDIATE")
            self._db.execute("INSERT INTO libraries(library_id,name,root_path) VALUES(?,?,?)",
                             (library_id, name.strip(), root_path))
            self._db.execute("COMMIT")
        except Exception:
            if self._db.in_transaction:
                self._db.execute("ROLLBACK")
            raise
        return Library(library_id, name.strip(), root_path)

    def update_metadata(self, library_id: str, *, name: str, root_path: str) -> Library:
        LibraryId(library_id)
        if not name.strip() or not root_path:
            raise ValueError("LIBRARY_METADATA_INVALID")
        self._db.execute("BEGIN IMMEDIATE")
        try:
            cur = self._db.execute("UPDATE libraries SET name=?,root_path=?,updated_at=CURRENT_TIMESTAMP WHERE library_id=?",
                                   (name.strip(), root_path, library_id))
            if cur.rowcount != 1:
                raise KeyError("LIBRARY_NOT_FOUND")
            self._db.execute("COMMIT")
        except Exception:
            if self._db.in_transaction:
                self._db.execute("ROLLBACK")
            raise
        return Library(library_id, name.strip(), root_path)

    def libraries(self) -> tuple[Library, ...]:
        return tuple(Library(*row) for row in self._db.execute(
            "SELECT library_id,name,root_path FROM libraries ORDER BY name,library_id"))

    def get(self, library_id: str) -> Library:
        LibraryId(library_id)
        row = self._db.execute("SELECT library_id,name,root_path FROM libraries WHERE library_id=?", (library_id,)).fetchone()
        if row is None:
            raise KeyError("LIBRARY_NOT_FOUND")
        return Library(*row)

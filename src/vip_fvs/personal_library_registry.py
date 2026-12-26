"""Transactional SQLite registry for user-created personal libraries.

This module records library metadata only; it never accesses library roots.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
import re
import sqlite3
import stat
from urllib.parse import quote
import uuid
from pathlib import Path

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


class PersonalLibraryRegistry:
    """Schema-versioned registry using SQLite's transactional writer lock."""

    @staticmethod
    def _validate_open_options(database: str, *, verify_integrity: bool, read_only: bool) -> None:
        if not verify_integrity and not read_only:
            raise ValueError("READ_ONLY_REQUIRED_TO_SKIP_INTEGRITY")
        if read_only and database == ":memory:":
            raise ValueError("READ_ONLY_MEMORY_UNSUPPORTED")

    @staticmethod
    def _create_empty_file(database: str) -> os.stat_result:
        try:
            descriptor = os.open(database, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            pass
        else:
            os.close(descriptor)
        return os.lstat(database)

    @classmethod
    def _ensure_file_safe(cls, database: str, *, read_only: bool) -> None:
        if database == ":memory:":
            return
        try:
            st = os.lstat(database)
        except FileNotFoundError as exc:
            if read_only:
                raise RegistryError("REGISTRY_INTEGRITY_FAILED") from exc
            st = cls._create_empty_file(database)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
            raise RegistryError("REGISTRY_PATH_UNSAFE")
        if st.st_uid != os.getuid():
            raise RegistryError("REGISTRY_OWNER_MISMATCH")
        if stat.S_IMODE(st.st_mode) & 0o077 != 0:
            raise RegistryError("REGISTRY_PERMISSIONS_TOO_OPEN")

    @staticmethod
    def _connect(database: str, *, read_only: bool) -> sqlite3.Connection:
        if read_only:
            uri = f"file:{quote(os.path.abspath(database), safe='/')}?mode=ro"
            return sqlite3.connect(uri, uri=True, timeout=5, isolation_level=None)
        return sqlite3.connect(database, timeout=5, isolation_level=None)

    def __init__(
        self,
        database: str | Path,
        *,
        verify_integrity: bool = True,
        read_only: bool = False,
    ):
        self.database = str(database)
        self._validate_open_options(
            self.database, verify_integrity=verify_integrity, read_only=read_only,
        )
        self._ensure_file_safe(self.database, read_only=read_only)
        self._db = self._connect(self.database, read_only=read_only)
        self._db.execute("PRAGMA foreign_keys=ON")
        self._db.execute("PRAGMA busy_timeout=5000")
        try:
            self._initialize(verify_integrity=verify_integrity, read_only=read_only)
        except sqlite3.DatabaseError as exc:
            self._db.close()
            raise RegistryError("REGISTRY_INTEGRITY_FAILED") from exc
        except Exception:
            self._db.close()
            raise

    def close(self) -> None:
        self._db.close()

    def _ensure_schema(self, *, read_only: bool) -> None:
        tables = {r[0] for r in self._db.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        if tables:
            self._validate_schema()
            return
        if read_only:
            raise RegistryError("REGISTRY_SCHEMA_CORRUPT")
        self._create_schema(self._db)

    def _check_integrity(self) -> None:
        if self._db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise RegistryError("REGISTRY_INTEGRITY_FAILED")
        if self._db.execute("PRAGMA foreign_key_check").fetchall():
            raise RegistryError("REGISTRY_FOREIGN_KEY_INTEGRITY_FAILED")

    def _validate_rows(self) -> None:
        if self._db.execute("SELECT count(*) FROM registry_meta").fetchone()[0] != 1:
            raise RegistryError("REGISTRY_DATA_INVALID")
        for row in self._db.execute("SELECT library_id,name,root_path,created_at,updated_at FROM libraries"):
            try:
                LibraryId(row[0])
            except ValueError as exc:
                raise RegistryError("REGISTRY_DATA_INVALID") from exc
            if any(not isinstance(value, str) or not value for value in row[1:]):
                raise RegistryError("REGISTRY_DATA_INVALID")

    def _initialize(self, *, verify_integrity: bool = True, read_only: bool = False) -> None:
        try:
            self._db.execute("BEGIN DEFERRED" if read_only else "BEGIN IMMEDIATE")
            self._ensure_schema(read_only=read_only)
            if verify_integrity:
                self._check_integrity()
            self._validate_rows()
            self._db.execute("COMMIT")
        except Exception:
            if self._db.in_transaction:
                self._db.execute("ROLLBACK")
            raise

    @staticmethod
    def _create_schema(db: sqlite3.Connection) -> None:
        db.execute("CREATE TABLE registry_meta (schema_version INTEGER NOT NULL)")
        db.execute("INSERT INTO registry_meta VALUES (?)", (SCHEMA_VERSION,))
        db.execute("""CREATE TABLE libraries (
            library_id TEXT PRIMARY KEY,
            name TEXT NOT NULL COLLATE NOCASE UNIQUE,
            root_path TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")

    @classmethod
    def _canonical_schema(cls) -> tuple:
        db = sqlite3.connect(":memory:")
        cls._create_schema(db)
        fingerprint = cls._schema_fingerprint(db)
        db.close()
        return fingerprint

    @staticmethod
    def _schema_fingerprint(db: sqlite3.Connection) -> tuple:
        objects = tuple(db.execute("""SELECT type,name,tbl_name,sql FROM sqlite_master
            WHERE name NOT LIKE 'sqlite_%' ORDER BY type,name"""))
        tables = []
        indexes = []
        foreign_keys = []
        for obj_type, name, _table, _sql in objects:
            if obj_type == "table":
                tables.append((name, tuple(db.execute(f'PRAGMA table_xinfo("{name}")'))))
                foreign_keys.append((name, tuple(db.execute(f'PRAGMA foreign_key_list("{name}")'))))
            elif obj_type == "index":
                indexes.append((name, tuple(db.execute(f'PRAGMA index_xinfo("{name}")'))))
        return objects, tuple(tables), tuple(indexes), tuple(foreign_keys)

    def _validate_schema(self) -> None:
        names = {r[0] for r in self._db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
        if "registry_meta" not in names or "libraries" not in names:
            raise RegistryError("REGISTRY_SCHEMA_CORRUPT")
        meta = self._db.execute("PRAGMA table_info(registry_meta)").fetchall()
        if len(meta) != 1 or meta[0][1] != "schema_version" or meta[0][3] != 1:
            raise RegistryError("REGISTRY_SCHEMA_CORRUPT")
        if meta[0][2].upper() != "INTEGER":
            raise RegistryError("REGISTRY_SCHEMA_VERSION_UNSUPPORTED")
        version = self._db.execute("SELECT schema_version,typeof(schema_version) FROM registry_meta").fetchall()
        if len(version) != 1 or version[0] != (SCHEMA_VERSION, "integer"):
            raise RegistryError("REGISTRY_SCHEMA_VERSION_UNSUPPORTED")
        if self._schema_fingerprint(self._db) != self._canonical_schema():
            raise RegistryError("REGISTRY_SCHEMA_CORRUPT")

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

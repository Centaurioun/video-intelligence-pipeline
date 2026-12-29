"""SQLite v3 schema management, migration, validation, and dynamic row helpers."""

from contextlib import closing
import hashlib
from pathlib import Path
import sqlite3
from typing import Any


_SUPPORTED_SCHEMA_VERSIONS = (0, 1, 2, 3)
_EMPTY_PATHS_FINGERPRINT = "sha256:" + hashlib.sha256(b"[]").hexdigest()
_REQUIRED_REPO_BINDING_COLUMNS = frozenset({"repo_id", "git_common_dir", "origin_url"})
_INDEX_QUOTE_STRIP_TABLE = str.maketrans("", "", '"`[] ')

_V3_COLUMNS: dict[str, dict[str, str]] = {
    "repositories": {
        "repo_id": "TEXT",
        "git_common_dir": "TEXT",
        "origin_url": "TEXT",
        "canonical_admin_checkout": "TEXT",
        "observed_at": "TEXT",
    },
    "controllers": {
        "controller_id": "TEXT",
        "role": "TEXT",
        "status": "TEXT",
        "started_at": "TEXT",
        "last_seen_at": "TEXT",
        "run_id": "TEXT",
    },
    "threads": {
        "thread_key": "TEXT",
        "native_thread_id": "TEXT",
        "provisional_client_key": "TEXT",
        "actual_title": "TEXT",
        "host_kind": "TEXT",
        "activity_state": "TEXT",
        "archive_state": "TEXT",
        "archive_evidence": "TEXT",
        "last_observed_at": "TEXT",
        "worktree_id": "TEXT",
    },
    "worktrees": {
        "worktree_id": "TEXT",
        "repo_id": "TEXT",
        "absolute_canonical_path": "TEXT",
        "git_common_dir": "TEXT",
        "branch_ref": "TEXT",
        "base_sha": "TEXT",
        "head_sha": "TEXT",
        "kind": "TEXT",
        "status": "TEXT",
        "creation_run_id": "TEXT",
        "disposable_registered": "INTEGER",
        "retention_reason": "TEXT",
        "last_observed_at": "TEXT",
    },
    "tasks": {
        "task_id": "TEXT",
        "controller_id": "TEXT",
        "worker_thread_key": "TEXT",
        "worktree_id": "TEXT",
        "owned_paths_fingerprint": "TEXT",
        "status": "TEXT",
        "candidate_sha": "TEXT",
        "pr_url": "TEXT",
        "last_observed_at": "TEXT",
    },
    "events": {
        "event_id": "TEXT",
        "event_type": "TEXT",
        "object_type": "TEXT",
        "object_key": "TEXT",
        "observed_utc": "TEXT",
        "recorder": "TEXT",
        "evidence_kind": "TEXT",
        "details_json": "TEXT",
        "source_binding": "TEXT",
    },
    "admin_leases": {
        "lease_id": "TEXT",
        "resource": "TEXT",
        "owner_id": "TEXT",
        "acquired_utc": "TEXT",
        "expires_utc": "TEXT",
        "fencing_token": "INTEGER",
    },
}

_V3_UNIQUE_COLUMNS: tuple[tuple[str, str], ...] = (
    ("threads", "native_thread_id"),
    ("threads", "provisional_client_key"),
    ("worktrees", "absolute_canonical_path"),
)

_V3_PRIMARY_KEYS: dict[str, tuple[str, ...]] = {
    "repositories": ("repo_id",),
    "controllers": ("controller_id",),
    "threads": ("thread_key",),
    "worktrees": ("worktree_id",),
    "tasks": ("task_id",),
    "events": ("event_id",),
    "admin_leases": ("lease_id",),
}

_CONTROLLERS_DDL = (
    "CREATE TABLE IF NOT EXISTS controllers ("
    "controller_id TEXT PRIMARY KEY, role TEXT NOT NULL, status TEXT NOT NULL, "
    "started_at TEXT NOT NULL, last_seen_at TEXT NOT NULL, run_id TEXT NOT NULL)"
)
_TASKS_DDL = (
    "CREATE TABLE IF NOT EXISTS tasks ("
    "task_id TEXT PRIMARY KEY, controller_id TEXT NOT NULL, worker_thread_key TEXT, "
    "worktree_id TEXT, owned_paths_fingerprint TEXT NOT NULL, status TEXT NOT NULL, "
    "candidate_sha TEXT, pr_url TEXT, last_observed_at TEXT NOT NULL)"
)
_ADMIN_LEASES_DDL = (
    "CREATE TABLE IF NOT EXISTS admin_leases ("
    "lease_id TEXT PRIMARY KEY, resource TEXT NOT NULL, owner_id TEXT NOT NULL, "
    "acquired_utc TEXT NOT NULL, expires_utc TEXT NOT NULL, fencing_token INTEGER NOT NULL)"
)
_PROVISIONAL_INDEX_DDL = (
    "CREATE UNIQUE INDEX IF NOT EXISTS idx_threads_provisional_client_key "
    "ON threads(provisional_client_key) WHERE provisional_client_key IS NOT NULL"
)

_INITIAL_SCHEMA_SCRIPT = f"""
    BEGIN IMMEDIATE;
    CREATE TABLE IF NOT EXISTS repositories (
        repo_id TEXT PRIMARY KEY, git_common_dir TEXT NOT NULL,
        origin_url TEXT NOT NULL, canonical_admin_checkout TEXT NOT NULL,
        observed_at TEXT NOT NULL
    );
    {_CONTROLLERS_DDL};
    CREATE TABLE IF NOT EXISTS threads (
        thread_key TEXT PRIMARY KEY, native_thread_id TEXT UNIQUE,
        provisional_client_key TEXT, actual_title TEXT, host_kind TEXT,
        activity_state TEXT NOT NULL DEFAULT 'UNKNOWN',
        archive_state TEXT NOT NULL DEFAULT 'UNKNOWN',
        archive_evidence TEXT, last_observed_at TEXT,
        worktree_id TEXT REFERENCES worktrees(worktree_id)
    );
    {_PROVISIONAL_INDEX_DDL};
    CREATE TABLE IF NOT EXISTS worktrees (
        worktree_id TEXT PRIMARY KEY, repo_id TEXT NOT NULL REFERENCES repositories(repo_id),
        absolute_canonical_path TEXT NOT NULL UNIQUE, git_common_dir TEXT NOT NULL,
        branch_ref TEXT, base_sha TEXT, head_sha TEXT, kind TEXT NOT NULL,
        status TEXT NOT NULL, creation_run_id TEXT, disposable_registered INTEGER NOT NULL DEFAULT 0,
        retention_reason TEXT, last_observed_at TEXT
    );
    {_TASKS_DDL};
    CREATE TABLE IF NOT EXISTS events (
        event_id TEXT PRIMARY KEY, event_type TEXT NOT NULL, object_type TEXT NOT NULL,
        object_key TEXT NOT NULL, observed_utc TEXT NOT NULL, recorder TEXT NOT NULL,
        evidence_kind TEXT NOT NULL, details_json TEXT NOT NULL,
        source_binding TEXT NOT NULL REFERENCES repositories(repo_id)
    );
    {_ADMIN_LEASES_DDL};
    COMMIT;
"""


class _ManagedConnection(sqlite3.Connection):
    """SQLite connection that deterministically closes its descriptor on context exit."""

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> bool:
        try:
            return super().__exit__(exc_type, exc_val, exc_tb)
        finally:
            self.close()


def _table_columns(db: sqlite3.Connection, table: str) -> dict[str, sqlite3.Row]:
    return {row[1]: row for row in db.execute(f"PRAGMA table_info({table})")}


def _resolve_active_controller_id(db: sqlite3.Connection) -> str:
    active = db.execute(
        "SELECT controller_id FROM controllers WHERE status='ACTIVE' ORDER BY started_at DESC"
    ).fetchall()
    if len(active) != 1:
        raise ValueError("exactly one active H0 controller is required to record a thread")
    return active[0][0]


def _column_requires_explicit_value(column: sqlite3.Row) -> bool:
    if not column[3] or column[5]:
        return False
    return column[4] is None


def _filter_row_columns(
    columns: dict[str, sqlite3.Row],
    values: dict[str, Any],
) -> dict[str, Any]:
    return {key: value for key, value in values.items() if key in columns}


def _require_observed_columns(
    columns: dict[str, sqlite3.Row],
    values: dict[str, Any],
    entity_label: str,
) -> None:
    for name, column in columns.items():
        if _column_requires_explicit_value(column) and name not in values:
            raise ValueError(f"required {entity_label} field {name} is not observed")


def _should_update_thread_column(name: str, supplied: set[str]) -> bool:
    if name == "thread_key":
        return False
    return name in supplied or name not in {"activity_state", "archive_state"}


def _build_upsert_sql(
    table: str,
    key_column: str,
    names: list[str],
    updates: list[str],
) -> str:
    placeholders = ",".join(["?"] * len(names))
    sql = f"INSERT INTO {table}({','.join(names)}) VALUES({placeholders})"
    if not updates:
        return sql
    assignments = ",".join(f"{name}=excluded.{name}" for name in updates)
    return f"{sql} ON CONFLICT({key_column}) DO UPDATE SET {assignments}"


def _upsert_thread_row(
    db: sqlite3.Connection,
    columns: dict[str, sqlite3.Row],
    values: dict[str, Any],
) -> None:
    supplied = set(values)
    row_values = dict(values)
    if "controller_id" in columns and "controller_id" not in row_values:
        row_values["controller_id"] = _resolve_active_controller_id(db)
    row_values.setdefault("activity_state", "UNKNOWN")
    row_values.setdefault("archive_state", "UNKNOWN")
    filtered = _filter_row_columns(columns, row_values)
    _require_observed_columns(columns, filtered, "thread")
    names = list(filtered)
    updates = [name for name in names if _should_update_thread_column(name, supplied)]
    sql = _build_upsert_sql("threads", "thread_key", names, updates)
    db.execute(sql, tuple(filtered[name] for name in names))


def _upsert_worktree_row(db: sqlite3.Connection, values: dict[str, Any]) -> None:
    columns = _table_columns(db, "worktrees")
    filtered = _filter_row_columns(columns, values)
    _require_observed_columns(columns, filtered, "worktree")
    names = list(filtered)
    updates = [name for name in names if name != "worktree_id"]
    sql = _build_upsert_sql("worktrees", "worktree_id", names, updates)
    db.execute(sql, tuple(filtered[name] for name in names))


def _insert_dispatch_pending_task(
    db: sqlite3.Connection,
    columns: dict[str, sqlite3.Row],
    task_id: str,
    controller_id: str,
) -> None:
    task = _filter_row_columns(columns, {
        "task_id": task_id,
        "controller_id": controller_id,
        "owned_paths_fingerprint": _EMPTY_PATHS_FINGERPRINT,
        "status": "DISPATCH_PENDING",
        "last_observed_at": "NOT_OBSERVED",
    })
    names = list(task)
    placeholders = ",".join(["?"] * len(names))
    db.execute(
        f"INSERT INTO tasks({','.join(names)}) VALUES({placeholders}) ON CONFLICT(task_id) DO NOTHING",
        tuple(task[name] for name in names),
    )


def _has_user_schema_objects(db: sqlite3.Connection) -> bool:
    row = db.execute(
        "SELECT 1 FROM sqlite_master WHERE type IN ('table', 'index', 'trigger', 'view') "
        "AND name NOT LIKE 'sqlite_%' LIMIT 1"
    ).fetchone()
    return row is not None


def _ensure_schema(db: sqlite3.Connection) -> None:
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version not in _SUPPORTED_SCHEMA_VERSIONS:
        raise RuntimeError(f"unsupported registry schema version: {version}")
    if version == 0:
        if _has_user_schema_objects(db):
            raise RuntimeError("unversioned registry contains schema objects")
        _create_initial_schema(db)
    if version in (0, 1, 2):
        _migrate_schema_to_v3(db)
    else:
        _validate_v3_schema(db)


def _create_initial_schema(db: sqlite3.Connection) -> None:
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript(_INITIAL_SCHEMA_SCRIPT)


def _ensure_migrated_column(
    db: sqlite3.Connection,
    table: str,
    column: str,
    definition_sql: str,
) -> None:
    existing_columns = {row[1] for row in db.execute(f"PRAGMA table_info({table})")}
    if not existing_columns:
        raise RuntimeError(f"registry is missing its {table} table")
    if column not in existing_columns:
        db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition_sql}")


def _migrate_schema_to_v3(db: sqlite3.Connection) -> None:
    db.execute("BEGIN IMMEDIATE")
    try:
        _ensure_migrated_column(
            db, "events", "source_binding", "TEXT REFERENCES repositories(repo_id)",
        )
        _ensure_migrated_column(
            db, "threads", "worktree_id", "TEXT REFERENCES worktrees(worktree_id)",
        )
        db.execute(_PROVISIONAL_INDEX_DDL)
        db.execute(_CONTROLLERS_DDL)
        db.execute(_TASKS_DDL)
        db.execute(_ADMIN_LEASES_DDL)
        _validate_v3_schema(db)
        db.execute("PRAGMA user_version=3")
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise


def _extract_primary_key_columns(columns: dict[str, sqlite3.Row]) -> tuple[str, ...]:
    ordered_pk_rows = sorted((row for row in columns.values() if row[5]), key=lambda row: row[5])
    return tuple(row[1] for row in ordered_pk_rows)


def _validate_v3_table_structure(
    db: sqlite3.Connection,
    table: str,
    required: dict[str, str],
) -> None:
    columns = _table_columns(db, table)
    if not columns:
        raise RuntimeError(f"version 3 registry is missing {table} table")
    missing = set(required) - set(columns)
    if missing:
        raise RuntimeError(
            f"version 3 registry is missing required columns in {table}: {', '.join(sorted(missing))}"
        )
    invalid_types = [
        name for name, kind in required.items() if columns[name][2].upper() != kind
    ]
    if invalid_types:
        raise RuntimeError(
            f"version 3 registry has invalid column types in {table}: {', '.join(sorted(invalid_types))}"
        )
    if _extract_primary_key_columns(columns) != _V3_PRIMARY_KEYS[table]:
        raise RuntimeError(f"version 3 registry has an invalid primary key in {table}")


def _validate_v3_schema(db: sqlite3.Connection) -> None:
    for table, required in _V3_COLUMNS.items():
        _validate_v3_table_structure(db, table, required)
    for table, column in _V3_UNIQUE_COLUMNS:
        if not _has_unique_column(db, table, column):
            raise RuntimeError(
                f"version 3 registry is missing a unique constraint on {table}.{column}"
            )


def _is_provisional_not_null_partial_index(
    db: sqlite3.Connection,
    index_name: str,
) -> bool:
    row = db.execute(
        "SELECT sql FROM sqlite_master WHERE type='index' AND name=?",
        (index_name,),
    ).fetchone()
    if row is None or row[0] is None:
        return False
    normalized = " ".join(row[0].casefold().split())
    predicate = normalized.partition(" where ")[2].strip().strip("()")
    return predicate.translate(_INDEX_QUOTE_STRIP_TABLE) == "provisional_client_keyisnotnull"


def _index_satisfies_unique_column(
    db: sqlite3.Connection,
    table: str,
    column: str,
    index_row: Any,
) -> bool:
    if not index_row[2]:
        return False
    quoted_name = '"' + index_row[1].replace('"', '""') + '"'
    indexed_columns = tuple(row[2] for row in db.execute(f"PRAGMA index_info({quoted_name})"))
    if indexed_columns != (column,):
        return False
    if not index_row[4]:
        return True
    if (table, column) != ("threads", "provisional_client_key"):
        return False
    return _is_provisional_not_null_partial_index(db, index_row[1])


def _has_unique_column(db: sqlite3.Connection, table: str, column: str) -> bool:
    return any(
        _index_satisfies_unique_column(db, table, column, index_row)
        for index_row in db.execute(f"PRAGMA index_list({table})")
    )


def _cleanup_failed_initialization(
    db: sqlite3.Connection,
    path: Path,
    *,
    existed: bool,
) -> None:
    if db.in_transaction:
        db.execute("ROLLBACK")
    if not existed:
        db.close()
        path.unlink(missing_ok=True)


def _readonly_db_matches_repository(
    db: sqlite3.Connection,
    resolved_common_dir: str,
    origin_url: str,
) -> bool:
    tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "repositories" not in tables:
        return False
    columns = {row[1] for row in db.execute("PRAGMA table_info(repositories)")}
    if not _REQUIRED_REPO_BINDING_COLUMNS.issubset(columns):
        return False
    rows = db.execute(
        "SELECT repo_id FROM repositories WHERE git_common_dir=? AND origin_url=? ORDER BY repo_id",
        (resolved_common_dir, origin_url),
    ).fetchall()
    return len(rows) == 1


def _existing_binding_matches(
    path: Path,
    git_common_dir: Path,
    origin_url: str,
) -> bool:
    target = Path(path)
    if not target.is_file():
        return False
    try:
        resolved_common = str(Path(git_common_dir).resolve(strict=True))
        uri = target.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            return _readonly_db_matches_repository(db, resolved_common, origin_url)
    except (OSError, sqlite3.Error, ValueError):
        return False

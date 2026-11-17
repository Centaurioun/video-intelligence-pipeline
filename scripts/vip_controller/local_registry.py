"""Private SQLite registry for Codex-owned VIP threads and worktrees."""

import hashlib
import json
import os
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class RegistryEvent:
    event_id: str
    event_type: str
    object_type: str
    object_key: str
    observed_utc: str
    recorder: str
    evidence_kind: str
    details: dict[str, Any]
    source_binding: str | None = None


def resolve_registry_path(admin_git_common_dir: Path, configured_path: Path | None = None) -> Path:
    common = Path(admin_git_common_dir).resolve(strict=True)
    expected = common / "vip-local" / "registry.sqlite3"
    if expected.parent.is_symlink() or expected.is_symlink():
        raise ValueError("registry path may not traverse symlinks")
    if configured_path is not None:
        configured = Path(configured_path).expanduser().absolute()
        if configured.resolve(strict=False) != expected.resolve(strict=False):
            raise ValueError("configured registry path does not match H0 registry")
    return expected


def open_registry(path: Path) -> "Registry":
    return Registry(Path(path))


class Registry:
    def __init__(self, path: Path):
        self.path = Path(path).absolute()
        self.source_binding: str | None = None
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            self.path.parent.chmod(0o700)
        except OSError:
            pass
        self.initialize_schema()

    def initialize_schema(self) -> None:
        """Create the initial schema or refuse an unsupported existing version."""
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=5.0, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA busy_timeout=5000")
        return db

    def _initialize(self) -> None:
        exists = self.path.exists()
        db = sqlite3.connect(self.path, timeout=5.0, isolation_level=None)
        try:
            db.execute("PRAGMA busy_timeout=5000")
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1):
                raise RuntimeError(f"unsupported registry schema version: {version}")
            if version == 0:
                db.execute("PRAGMA journal_mode=WAL")
                db.executescript("""
                    BEGIN IMMEDIATE;
                    CREATE TABLE IF NOT EXISTS repositories (
                        repo_id TEXT PRIMARY KEY, git_common_dir TEXT NOT NULL,
                        origin_url TEXT NOT NULL, canonical_admin_checkout TEXT NOT NULL,
                        observed_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS threads (
                        thread_key TEXT PRIMARY KEY, native_thread_id TEXT UNIQUE,
                        provisional_client_key TEXT, actual_title TEXT, host_kind TEXT,
                        activity_state TEXT NOT NULL DEFAULT 'UNKNOWN',
                        archive_state TEXT NOT NULL DEFAULT 'UNKNOWN',
                        archive_evidence TEXT, last_observed_at TEXT
                    );
                    CREATE TABLE IF NOT EXISTS worktrees (
                        worktree_id TEXT PRIMARY KEY, repo_id TEXT NOT NULL REFERENCES repositories(repo_id),
                        absolute_canonical_path TEXT NOT NULL UNIQUE, git_common_dir TEXT NOT NULL,
                        branch_ref TEXT, base_sha TEXT, head_sha TEXT, kind TEXT NOT NULL,
                        status TEXT NOT NULL, creation_run_id TEXT, disposable_registered INTEGER NOT NULL DEFAULT 0,
                        retention_reason TEXT, last_observed_at TEXT
                    );
                    CREATE TABLE IF NOT EXISTS events (
                        event_id TEXT PRIMARY KEY, event_type TEXT NOT NULL, object_type TEXT NOT NULL,
                        object_key TEXT NOT NULL, observed_utc TEXT NOT NULL, recorder TEXT NOT NULL,
                        evidence_kind TEXT NOT NULL, details_json TEXT NOT NULL,
                        source_binding TEXT NOT NULL REFERENCES repositories(repo_id)
                    );
                    PRAGMA user_version=1;
                    COMMIT;
                """)
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            if not exists:
                db.close()
                self.path.unlink(missing_ok=True)
            raise
        finally:
            try:
                db.close()
            except Exception:
                pass
        try:
            self.path.chmod(0o600)
        except OSError:
            pass

    def bind_repository(self, repo_id: str, git_common_dir: Path, origin_url: str,
                        canonical_admin_checkout: Path, observed_at: str = "NOT_OBSERVED") -> None:
        with self._connect() as db:
            db.execute("INSERT INTO repositories VALUES(?,?,?,?,?) ON CONFLICT(repo_id) DO UPDATE SET "
                       "git_common_dir=excluded.git_common_dir, origin_url=excluded.origin_url, "
                       "canonical_admin_checkout=excluded.canonical_admin_checkout, observed_at=excluded.observed_at",
                       (repo_id, str(Path(git_common_dir).resolve()), origin_url,
                        str(Path(canonical_admin_checkout).resolve()), observed_at))
        self.source_binding = repo_id

    def _event(self, event_id: str, event_type: str, object_type: str, object_key: str,
               observed_utc: str, details: dict[str, Any]) -> bool:
        return self.record(RegistryEvent(event_id, event_type, object_type, object_key,
                                         observed_utc, "vip_controller", "LOCAL_OBSERVATION",
                                         details, self.source_binding))

    def _observation_event(self, event_type: str, object_type: str, object_key: str,
                          observed_utc: str, details: dict[str, Any],
                          source_binding: str | None = None) -> RegistryEvent:
        payload = json.dumps([event_type, object_type, object_key, observed_utc, details],
                             sort_keys=True, separators=(",", ":"))
        event_id = f"{event_type.lower()}-{hashlib.sha256(payload.encode()).hexdigest()}"
        return RegistryEvent(event_id, event_type, object_type, object_key, observed_utc,
                             "vip_controller", "LOCAL_OBSERVATION", details,
                             source_binding or self.source_binding)

    def _record_in_transaction(self, db: sqlite3.Connection, event: RegistryEvent) -> bool:
        if not event.source_binding:
            raise ValueError("source binding is required")
        values = (event.event_id, event.event_type, event.object_type, event.object_key,
                  event.observed_utc, event.recorder, event.evidence_kind,
                  json.dumps(event.details, sort_keys=True, separators=(",", ":")), event.source_binding)
        if db.execute("SELECT 1 FROM repositories WHERE repo_id=?", (event.source_binding,)).fetchone() is None:
            raise ValueError("source binding is not registered")
        prior = db.execute("SELECT * FROM events WHERE event_id=?", (event.event_id,)).fetchone()
        if prior is not None:
            if tuple(prior) != values:
                raise ValueError("event id reused with different payload")
            return False
        db.execute("INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?)", values)
        return True

    def record_thread_create_intent(self, run_id: str, task_id: str, event_id: str) -> bool:
        return self._event(event_id, "THREAD_CREATE_INTENT", "task", task_id, "NOT_OBSERVED",
                           {"run_id": run_id, "task_id": task_id})

    def bind_native_thread(self, thread_key: str, native_id: str | None, title: str | None,
                           host: str | None, observed_source: str) -> None:
        if not thread_key or not observed_source or (native_id is not None and not native_id.strip()):
            raise ValueError("observed thread binding is incomplete")
        details = {"native_thread_id": native_id, "title": title, "host": host}
        event = self._observation_event("NATIVE_THREAD_BOUND", "thread", thread_key, observed_source, details)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                applied = self._record_in_transaction(db, event)
                if applied:
                    db.execute("INSERT INTO threads(thread_key,native_thread_id,actual_title,host_kind,last_observed_at) "
                               "VALUES(?,?,?,?,?) ON CONFLICT(thread_key) DO UPDATE SET "
                               "native_thread_id=excluded.native_thread_id, actual_title=excluded.actual_title, "
                               "host_kind=excluded.host_kind, last_observed_at=excluded.last_observed_at",
                               (thread_key, native_id, title, host, observed_source))
                db.execute("COMMIT")
            except sqlite3.IntegrityError as exc:
                db.execute("ROLLBACK")
                raise ValueError("native thread id already bound") from exc
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def bind_worktree(self, thread_key: str, path: Path, common_dir: Path, branch: str | None,
                      base: str | None, head: str | None, disposable_flag: bool,
                      *, repo_id: str | None = None) -> None:
        repo_id = repo_id or self.source_binding
        if repo_id is None:
            raise ValueError("source binding is required")
        canonical = Path(path).resolve(strict=True)
        kind = "REGISTERED_DISPOSABLE" if disposable_flag else "DISCOVERED_UNMANAGED"
        details = {"path": str(canonical), "git_common_dir": str(Path(common_dir).resolve()),
                   "branch": branch, "base_sha": base, "head_sha": head,
                   "kind": kind, "disposable_registered": bool(disposable_flag)}
        event = self._observation_event("WORKTREE_BOUND", "worktree", thread_key, "NOT_OBSERVED",
                                        details, repo_id)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                prior = db.execute("SELECT kind,disposable_registered,status FROM worktrees WHERE worktree_id=?",
                                   (thread_key,)).fetchone()
                if prior is not None and (prior["kind"] != kind or prior["disposable_registered"] != int(disposable_flag)):
                    raise ValueError("worktree classification cannot be changed by rebinding")
                applied = self._record_in_transaction(db, event)
                if applied:
                    db.execute("INSERT INTO worktrees(worktree_id,repo_id,absolute_canonical_path,git_common_dir,branch_ref,base_sha,head_sha,kind,status,disposable_registered,last_observed_at) "
                               "VALUES(?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(worktree_id) DO UPDATE SET "
                               "absolute_canonical_path=excluded.absolute_canonical_path, git_common_dir=excluded.git_common_dir, "
                               "branch_ref=excluded.branch_ref, base_sha=excluded.base_sha, head_sha=excluded.head_sha, "
                               "last_observed_at=excluded.last_observed_at",
                               (thread_key, repo_id, str(canonical), str(Path(common_dir).resolve()), branch, base,
                                head, kind, "PRESENT", int(disposable_flag), "NOT_OBSERVED"))
                db.execute("COMMIT")
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def observe_archive(self, thread_key: str, source: str, status: str) -> None:
        if status not in {"ARCHIVED", "UNARCHIVED", "UNKNOWN"}:
            raise ValueError("invalid observed archive status")
        if status != "UNKNOWN" and not source:
            raise ValueError("archive evidence source is required")
        observed = source or "NOT_OBSERVED"
        event = self._observation_event("ARCHIVE_OBSERVED", "thread", thread_key, observed,
                                        {"status": status if source else "UNKNOWN", "source": source or None})
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                applied = self._record_in_transaction(db, event)
                if applied:
                    cursor = db.execute("UPDATE threads SET archive_state=?, archive_evidence=?, last_observed_at=? WHERE thread_key=?",
                                        (status if source else "UNKNOWN", source or None, observed, thread_key))
                    if cursor.rowcount != 1:
                        raise ValueError("thread must be bound before archive observation")
                db.execute("COMMIT")
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def inventory(self) -> tuple[dict[str, Any], ...]:
        with self._connect() as db:
            rows = db.execute("SELECT * FROM worktrees ORDER BY absolute_canonical_path").fetchall()
            return tuple(dict(row) for row in rows)

    def is_bound_to_admin_checkout(self, git_common_dir: Path) -> bool:
        common = str(Path(git_common_dir).resolve(strict=True))
        with self._connect() as db:
            return db.execute("SELECT 1 FROM repositories WHERE git_common_dir=? LIMIT 1", (common,)).fetchone() is not None

    def record(self, event: RegistryEvent) -> bool:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                applied = self._record_in_transaction(db, event)
                db.execute("COMMIT")
                return applied
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

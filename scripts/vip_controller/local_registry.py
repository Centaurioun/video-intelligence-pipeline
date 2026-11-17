"""Private SQLite registry for Codex-owned VIP threads and worktrees."""

import hashlib
import json
import os
import sqlite3
import subprocess
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from .worktree_lifecycle import RemovalEvidence, assess_removal, remove_eligible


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
            if version not in (0, 1, 2, 3):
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
                    CREATE TABLE IF NOT EXISTS controllers (
                        controller_id TEXT PRIMARY KEY, role TEXT NOT NULL, status TEXT NOT NULL,
                        started_at TEXT NOT NULL, last_seen_at TEXT NOT NULL, run_id TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS threads (
                        thread_key TEXT PRIMARY KEY, native_thread_id TEXT UNIQUE,
                        provisional_client_key TEXT, actual_title TEXT, host_kind TEXT,
                        activity_state TEXT NOT NULL DEFAULT 'UNKNOWN',
                        archive_state TEXT NOT NULL DEFAULT 'UNKNOWN',
                        archive_evidence TEXT, last_observed_at TEXT,
                        worktree_id TEXT REFERENCES worktrees(worktree_id)
                    );
                    CREATE UNIQUE INDEX IF NOT EXISTS idx_threads_provisional_client_key
                        ON threads(provisional_client_key) WHERE provisional_client_key IS NOT NULL;
                    CREATE TABLE IF NOT EXISTS worktrees (
                        worktree_id TEXT PRIMARY KEY, repo_id TEXT NOT NULL REFERENCES repositories(repo_id),
                        absolute_canonical_path TEXT NOT NULL UNIQUE, git_common_dir TEXT NOT NULL,
                        branch_ref TEXT, base_sha TEXT, head_sha TEXT, kind TEXT NOT NULL,
                        status TEXT NOT NULL, creation_run_id TEXT, disposable_registered INTEGER NOT NULL DEFAULT 0,
                        retention_reason TEXT, last_observed_at TEXT
                    );
                    CREATE TABLE IF NOT EXISTS tasks (
                        task_id TEXT PRIMARY KEY, controller_id TEXT NOT NULL, worker_thread_key TEXT,
                        worktree_id TEXT, owned_paths_fingerprint TEXT NOT NULL, status TEXT NOT NULL,
                        candidate_sha TEXT, pr_url TEXT, last_observed_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS events (
                        event_id TEXT PRIMARY KEY, event_type TEXT NOT NULL, object_type TEXT NOT NULL,
                        object_key TEXT NOT NULL, observed_utc TEXT NOT NULL, recorder TEXT NOT NULL,
                        evidence_kind TEXT NOT NULL, details_json TEXT NOT NULL,
                        source_binding TEXT NOT NULL REFERENCES repositories(repo_id)
                    );
                    CREATE TABLE IF NOT EXISTS admin_leases (
                        lease_id TEXT PRIMARY KEY, resource TEXT NOT NULL, owner_id TEXT NOT NULL,
                        acquired_utc TEXT NOT NULL, expires_utc TEXT NOT NULL, fencing_token INTEGER NOT NULL
                    );
                    COMMIT;
                """)
            if version in (0, 1, 2):
                columns = {row[1] for row in db.execute("PRAGMA table_info(events)")}
                if not columns:
                    raise RuntimeError("registry is missing its events table")
                if "source_binding" not in columns:
                    db.execute("ALTER TABLE events ADD COLUMN source_binding TEXT REFERENCES repositories(repo_id)")
                thread_columns = {row[1] for row in db.execute("PRAGMA table_info(threads)")}
                if thread_columns and "worktree_id" not in thread_columns:
                    db.execute("ALTER TABLE threads ADD COLUMN worktree_id TEXT REFERENCES worktrees(worktree_id)")
                elif not thread_columns:
                    raise RuntimeError("registry is missing its threads table")
                db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_threads_provisional_client_key ON threads(provisional_client_key) WHERE provisional_client_key IS NOT NULL")
                db.execute("CREATE TABLE IF NOT EXISTS controllers (controller_id TEXT PRIMARY KEY, role TEXT NOT NULL, status TEXT NOT NULL, started_at TEXT NOT NULL, last_seen_at TEXT NOT NULL, run_id TEXT NOT NULL)")
                db.execute("CREATE TABLE IF NOT EXISTS tasks (task_id TEXT PRIMARY KEY, controller_id TEXT NOT NULL, worker_thread_key TEXT, worktree_id TEXT, owned_paths_fingerprint TEXT NOT NULL, status TEXT NOT NULL, candidate_sha TEXT, pr_url TEXT, last_observed_at TEXT NOT NULL)")
                db.execute("CREATE TABLE IF NOT EXISTS admin_leases (lease_id TEXT PRIMARY KEY, resource TEXT NOT NULL, owner_id TEXT NOT NULL, acquired_utc TEXT NOT NULL, expires_utc TEXT NOT NULL, fencing_token INTEGER NOT NULL)")
                db.execute("PRAGMA user_version=3")
            else:
                for required in ("repositories", "controllers", "threads", "worktrees", "tasks", "events", "admin_leases"):
                    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (required,)).fetchone():
                        raise RuntimeError(f"version 3 registry is missing {required} table")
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

    @staticmethod
    def _table_columns(db: sqlite3.Connection, table: str) -> dict[str, sqlite3.Row]:
        return {row[1]: row for row in db.execute(f"PRAGMA table_info({table})")}

    def _upsert_thread(self, db: sqlite3.Connection, values: dict[str, Any]) -> None:
        columns = self._table_columns(db, "threads")
        if "controller_id" in columns and "controller_id" not in values:
            active = db.execute("SELECT controller_id FROM controllers WHERE status='ACTIVE' ORDER BY started_at DESC").fetchall()
            if len(active) != 1:
                raise ValueError("exactly one active H0 controller is required to record a thread")
            values["controller_id"] = active[0][0]
        values.setdefault("activity_state", "UNKNOWN")
        values.setdefault("archive_state", "UNKNOWN")
        values = {key: value for key, value in values.items() if key in columns}
        for name, column in columns.items():
            if column[3] and column[4] is None and name not in values and not column[5]:
                raise ValueError(f"required thread field {name} is not observed")
        names = list(values)
        updates = [name for name in names if name != "thread_key"]
        sql = f"INSERT INTO threads({','.join(names)}) VALUES({','.join('?' for _ in names)})"
        if updates:
            sql += " ON CONFLICT(thread_key) DO UPDATE SET " + ",".join(f"{name}=excluded.{name}" for name in updates)
        db.execute(sql, tuple(values[name] for name in names))

    @staticmethod
    def _upsert_worktree(db: sqlite3.Connection, values: dict[str, Any]) -> None:
        columns = {row[1]: row for row in db.execute("PRAGMA table_info(worktrees)")}
        values = {key: value for key, value in values.items() if key in columns}
        for name, column in columns.items():
            if column[3] and column[4] is None and name not in values and not column[5]:
                raise ValueError(f"required worktree field {name} is not observed")
        names = list(values)
        updates = [name for name in names if name != "worktree_id"]
        sql = f"INSERT INTO worktrees({','.join(names)}) VALUES({','.join('?' for _ in names)})"
        if updates:
            sql += " ON CONFLICT(worktree_id) DO UPDATE SET " + ",".join(f"{name}=excluded.{name}" for name in updates)
        db.execute(sql, tuple(values[name] for name in names))

    def record_thread_create_intent(self, run_id: str, task_id: str, event_id: str) -> bool:
        if not run_id or not task_id or not event_id:
            raise ValueError("thread creation intent is incomplete")
        event = self._observation_event("THREAD_CREATE_INTENT", "task", task_id,
                                        "NOT_OBSERVED", {"run_id": run_id, "task_id": task_id})
        event = RegistryEvent(event_id, event.event_type, event.object_type, event.object_key,
                              event.observed_utc, event.recorder, event.evidence_kind,
                              event.details, event.source_binding)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                controller = db.execute("SELECT controller_id FROM controllers WHERE run_id=? AND status='ACTIVE'",
                                        (run_id,)).fetchone()
                if controller is None:
                    raise ValueError("active controller for run is not registered")
                applied = self._record_in_transaction(db, event)
                if applied:
                    columns = self._table_columns(db, "tasks")
                    task = {"task_id": task_id, "controller_id": controller[0],
                            "owned_paths_fingerprint": "sha256:" + hashlib.sha256(b"[]").hexdigest(),
                            "status": "DISPATCH_PENDING", "last_observed_at": "NOT_OBSERVED"}
                    task = {key: value for key, value in task.items() if key in columns}
                    names = list(task)
                    db.execute(f"INSERT INTO tasks({','.join(names)}) VALUES({','.join('?' for _ in names)}) "
                               "ON CONFLICT(task_id) DO NOTHING", tuple(task[name] for name in names))
                db.execute("COMMIT")
                return applied
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def record_thread_create_response(self, task_id: str, provisional_client_key: str,
                                      observed_source: str) -> None:
        if not task_id or not provisional_client_key or not observed_source:
            raise ValueError("provisional thread response is incomplete")
        thread_key = f"pending:{task_id}"
        details = {"task_id": task_id, "provisional_client_key": provisional_client_key}
        event = self._observation_event("THREAD_CREATE_RESPONSE", "thread", thread_key,
                                        observed_source, details)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                applied = self._record_in_transaction(db, event)
                if applied:
                    self._upsert_thread(db, {"thread_key": thread_key,
                                             "provisional_client_key": provisional_client_key,
                                             "last_observed_at": observed_source})
                    db.execute("UPDATE tasks SET worker_thread_key=?,last_observed_at=? WHERE task_id=?",
                               (thread_key, observed_source, task_id))
                db.execute("COMMIT")
            except sqlite3.IntegrityError as exc:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise ValueError("provisional client id already bound") from exc
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def reconcile_native_thread(self, provisional_client_key: str, native_id: str | None,
                                title: str | None, host: str | None, observed_source: str) -> str:
        if not provisional_client_key or not observed_source:
            raise ValueError("thread reconciliation observation is incomplete")
        with self._connect() as db:
            row = db.execute("SELECT thread_key,native_thread_id FROM threads WHERE provisional_client_key=?",
                             (provisional_client_key,)).fetchone()
        if row is None:
            raise ValueError("unknown provisional client id")
        if native_id is None:
            return "PENDING"
        if row["native_thread_id"] not in (None, native_id):
            raise ValueError("provisional client id is already bound to another native thread")
        self.bind_native_thread(row["thread_key"], native_id, title, host, observed_source)
        return "BOUND"

    def bind_native_thread(self, thread_key: str, native_id: str | None, title: str | None,
                           host: str | None, observed_source: str) -> None:
        if not thread_key or not observed_source or (native_id is not None and not native_id.strip()):
            raise ValueError("observed thread binding is incomplete")
        details = {"native_thread_id": native_id, "title": title, "host": host}
        event = self._observation_event("NATIVE_THREAD_BOUND", "thread", thread_key, observed_source, details)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                prior = db.execute("SELECT native_thread_id FROM threads WHERE thread_key=?",
                                   (thread_key,)).fetchone()
                if prior is not None and prior["native_thread_id"] is not None and native_id not in (None, prior["native_thread_id"]):
                    raise ValueError("native thread id cannot be replaced")
                applied = self._record_in_transaction(db, event)
                if applied:
                    self._upsert_thread(db, {"thread_key": thread_key,
                                             "native_thread_id": native_id, "actual_title": title,
                                             "host_kind": host, "last_observed_at": observed_source})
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
                      *, observed_utc: str, creation_run_id: str | None = None,
                      repo_id: str | None = None) -> None:
        repo_id = repo_id or self.source_binding
        if repo_id is None or not observed_utc:
            raise ValueError("source binding is required")
        candidate = Path(path)
        if candidate.is_symlink():
            raise ValueError("worktree path may not be a symlink")
        canonical = candidate.resolve(strict=False)
        common = Path(common_dir).resolve(strict=False)
        is_main_checkout = False
        if candidate.exists() and disposable_flag:
            try:
                top_level = Path(subprocess.check_output(
                    ["git", "-C", str(canonical), "rev-parse", "--show-toplevel"],
                    text=True, stderr=subprocess.DEVNULL).strip())
                is_main_checkout = top_level == canonical and common == canonical / ".git"
            except (OSError, subprocess.CalledProcessError):
                pass
        disposable_flag = bool(disposable_flag and candidate.exists() and not is_main_checkout)
        kind = "REGISTERED_DISPOSABLE" if disposable_flag else "DISCOVERED_UNMANAGED"
        status = "PRESENT" if candidate.exists() else "UNKNOWN"
        details = {"path": str(canonical), "git_common_dir": str(Path(common_dir).resolve()),
                   "branch": branch, "base_sha": base, "head_sha": head,
                   "kind": kind, "disposable_registered": bool(disposable_flag), "status": status,
                   "thread_key": thread_key}
        with self._connect() as db:
            existing = db.execute("SELECT worktree_id,repo_id,git_common_dir FROM worktrees WHERE absolute_canonical_path=?",
                                  (str(canonical),)).fetchone()
        digest = hashlib.sha256(f"{repo_id}\0{common}\0{canonical}".encode()).hexdigest()
        worktree_id = existing["worktree_id"] if existing is not None else f"worktree-{digest}"
        if existing is not None and (existing["repo_id"] != repo_id or existing["git_common_dir"] != str(common)):
            raise ValueError("worktree path is already bound to another repository")
        event = self._observation_event("WORKTREE_BOUND", "worktree", worktree_id, observed_utc,
                                        details, repo_id)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                prior = db.execute("SELECT kind,disposable_registered,status FROM worktrees WHERE worktree_id=?",
                                   (worktree_id,)).fetchone()
                if prior is not None and (prior["kind"] != kind or prior["disposable_registered"] != int(disposable_flag)):
                    raise ValueError("worktree classification cannot be changed by rebinding")
                applied = self._record_in_transaction(db, event)
                if applied:
                    self._upsert_worktree(db, {"worktree_id": worktree_id, "repo_id": repo_id,
                                               "absolute_canonical_path": str(canonical),
                                               "git_common_dir": str(common), "branch_ref": branch,
                                               "base_sha": base, "head_sha": head or "NOT_OBSERVED",
                                               "kind": kind, "status": status,
                                               "disposable_registered": int(disposable_flag),
                                               "creation_run_id": creation_run_id or "NOT_OBSERVED",
                                               "last_observed_at": observed_utc})
                    self._upsert_thread(db, {"thread_key": thread_key, "worktree_id": worktree_id,
                                             "last_observed_at": observed_utc})
                    db.execute("UPDATE tasks SET worktree_id=?,worker_thread_key=?,last_observed_at=? "
                               "WHERE worker_thread_key=?",
                               (worktree_id, thread_key, observed_utc, thread_key))
                db.execute("COMMIT")
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def observe_thread_activity(self, thread_key: str, status: str, observed_source: str) -> None:
        if not thread_key or status not in {"active", "idle", "notLoaded", "unknown"} or not observed_source:
            raise ValueError("thread activity observation is incomplete")
        event = self._observation_event("THREAD_ACTIVITY_OBSERVED", "thread", thread_key,
                                        observed_source, {"activity_state": status})
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                applied = self._record_in_transaction(db, event)
                if applied:
                    cursor = db.execute("UPDATE threads SET activity_state=?,last_observed_at=? WHERE thread_key=?",
                                        (status, observed_source, thread_key))
                    if cursor.rowcount != 1:
                        raise ValueError("thread must be bound before activity observation")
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

    def inventory(self, status: str | None = None) -> tuple[dict[str, Any], ...]:
        with self._connect() as db:
            if status is None:
                rows = db.execute("SELECT * FROM worktrees ORDER BY absolute_canonical_path").fetchall()
            else:
                rows = db.execute("SELECT DISTINCT w.* FROM worktrees w "
                                  "LEFT JOIN threads t ON t.worktree_id=w.worktree_id "
                                  "LEFT JOIN tasks k ON k.worktree_id=w.worktree_id OR k.worker_thread_key=t.thread_key "
                                  "WHERE lower(w.status)=lower(?) OR lower(k.status)=lower(?) "
                                  "ORDER BY w.absolute_canonical_path", (status, status)).fetchall()
            return tuple(dict(row) for row in rows)

    def plan_remove_completed(self, plan_id: str, observed_utc: str) -> tuple[dict[str, Any], ...]:
        if not plan_id or not observed_utc:
            raise ValueError("removal plan identity and observation time are required")
        with self._connect() as db:
            rows = db.execute("SELECT DISTINCT w.worktree_id,w.absolute_canonical_path,w.head_sha,w.kind,w.status "
                              "FROM worktrees w LEFT JOIN threads t ON t.worktree_id=w.worktree_id "
                              "LEFT JOIN tasks k ON k.worktree_id=w.worktree_id OR k.worker_thread_key=t.thread_key "
                              "WHERE lower(w.status) IN ('completed','terminal_inactive') "
                              "OR lower(k.status) IN ('completed','terminal_inactive') "
                              "ORDER BY w.absolute_canonical_path").fetchall()
        candidates = tuple({**dict(row), "disposition": "PRESERVED_PENDING_EXPLICIT_APPROVAL",
                            "reason": "owner approval and fresh lifecycle evidence are required"} for row in rows)
        with self._connect() as db:
            prior = db.execute("SELECT details_json FROM events WHERE event_type='WORKTREE_REMOVAL_PLAN' AND object_key=?",
                               (plan_id,)).fetchone()
        if prior is not None:
            saved = json.loads(prior[0]).get("candidates", [])
            if saved != list(candidates):
                raise ValueError("removal plan id already exists with a different candidate set")
            return tuple(saved)
        details = {"plan_id": plan_id, "candidates": candidates}
        event = self._observation_event("WORKTREE_REMOVAL_PLAN", "removal_plan", plan_id,
                                        observed_utc, details)
        self.record(event)
        return candidates

    def approve_removal(self, plan_id: str, worktree_id: str, owner_instruction_ref: str,
                        observed_utc: str) -> str:
        """Record a separate, exact Owner instruction for one planned path/HEAD pair.

        H0 may call this only after a matching Owner request. Planning or thread/task
        completion never creates this approval event.
        """
        if not all((plan_id, worktree_id, owner_instruction_ref, observed_utc)):
            raise ValueError("exact Owner removal instruction is required")
        with self._connect() as db:
            plan = db.execute("SELECT details_json FROM events WHERE event_type='WORKTREE_REMOVAL_PLAN' AND object_key=?",
                              (plan_id,)).fetchone()
            worktree = db.execute("SELECT worktree_id,absolute_canonical_path,head_sha,kind,status,disposable_registered "
                                  "FROM worktrees WHERE worktree_id=?", (worktree_id,)).fetchone()
        if plan is None or worktree is None:
            raise ValueError("removal plan or candidate is unknown")
        candidates = json.loads(plan["details_json"]).get("candidates", [])
        candidate = next((item for item in candidates if item["worktree_id"] == worktree_id), None)
        exact = {"worktree_id": worktree_id, "path": worktree["absolute_canonical_path"], "head": worktree["head_sha"]}
        if (candidate is None or candidate["absolute_canonical_path"] != exact["path"]
                or candidate["head_sha"] != exact["head"]):
            raise ValueError("candidate path or HEAD changed after the removal plan")
        if worktree["kind"] != "REGISTERED_DISPOSABLE" or not worktree["disposable_registered"]:
            raise ValueError("candidate is not registered disposable")
        approval_id = "owner-remove-" + hashlib.sha256(
            json.dumps([plan_id, exact, owner_instruction_ref], sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        event = self._observation_event("WORKTREE_REMOVAL_APPROVAL", "removal_plan", plan_id,
                                        observed_utc, {**exact, "owner_instruction_ref": owner_instruction_ref})
        event = RegistryEvent(approval_id, event.event_type, event.object_type, event.object_key,
                              event.observed_utc, event.recorder, "EXPLICIT_OWNER_INSTRUCTION",
                              event.details, event.source_binding)
        self.record(event)
        return approval_id

    def remove_approved_worktree(self, plan_id: str, worktree_id: str, owner_instruction_ref: str,
                                 managed_root: Path, evidence: RemovalEvidence,
                                 evidence_observed_utc: str, *, now_utc: str) -> dict[str, Any]:
        """Remove one explicitly approved disposable worktree after immediate revalidation."""
        now = datetime.fromisoformat(now_utc.replace("Z", "+00:00"))
        proof_time = datetime.fromisoformat(evidence_observed_utc.replace("Z", "+00:00"))
        if now.tzinfo is None or proof_time.tzinfo is None or proof_time > now or now - proof_time > timedelta(seconds=60):
            raise ValueError("removal evidence is stale or lacks a UTC offset")
        with self._connect() as db:
            plan = db.execute("SELECT details_json FROM events WHERE event_type='WORKTREE_REMOVAL_PLAN' AND object_key=?",
                              (plan_id,)).fetchone()
            approval_rows = db.execute("SELECT details_json FROM events WHERE event_type='WORKTREE_REMOVAL_APPROVAL' AND object_key=?",
                                       (plan_id,)).fetchall()
            row = db.execute("SELECT * FROM worktrees WHERE worktree_id=?", (worktree_id,)).fetchone()
        if plan is None or row is None:
            raise ValueError("removal plan or candidate is unknown")
        candidates = json.loads(plan["details_json"]).get("candidates", [])
        planned = next((item for item in candidates if item["worktree_id"] == worktree_id), None)
        if planned is None or planned["absolute_canonical_path"] != row["absolute_canonical_path"] or planned["head_sha"] != row["head_sha"]:
            raise ValueError("worktree path or HEAD changed after planning")
        if row["kind"] != "REGISTERED_DISPOSABLE" or not row["disposable_registered"]:
            raise ValueError("candidate is not registered disposable")
        approval = next((json.loads(item[0]) for item in approval_rows
                         if json.loads(item[0]).get("owner_instruction_ref") == owner_instruction_ref
                         and json.loads(item[0]).get("worktree_id") == worktree_id
                         and json.loads(item[0]).get("path") == row["absolute_canonical_path"]
                         and json.loads(item[0]).get("head") == row["head_sha"]), None)
        if approval is None or not owner_instruction_ref:
            raise PermissionError("separate exact Owner removal approval is missing")
        with self._connect() as db:
            threads = db.execute("SELECT thread_key,activity_state FROM threads WHERE worktree_id=?", (worktree_id,)).fetchall()
            tasks = db.execute("SELECT status FROM tasks WHERE worktree_id=? OR worker_thread_key IN "
                               "(SELECT thread_key FROM threads WHERE worktree_id=?)", (worktree_id, worktree_id)).fetchall()
            active_lease = db.execute("SELECT 1 FROM admin_leases WHERE resource=? AND expires_utc>? LIMIT 1",
                                      (f"worktree:{worktree_id}", now_utc)).fetchone()
        if not threads or any(thread["activity_state"] != "idle" for thread in threads):
            raise PermissionError("thread activity is active or unknown")
        if not tasks or any(task["status"].lower() not in {"completed", "terminal_inactive"} for task in tasks):
            raise PermissionError("task completion is active or unknown")
        if active_lease:
            raise PermissionError("worktree has an active admin lease")
        if not isinstance(evidence, RemovalEvidence):
            raise TypeError("typed removal evidence is required")
        expected_run = row["creation_run_id"]
        canonical_path = Path(row["absolute_canonical_path"])
        if (evidence.registration_run_id != expected_run or evidence.expected_run_id != expected_run
                or evidence.registered_path != canonical_path or evidence.registered_head != row["head_sha"]
                or evidence.authorization_run_id != expected_run or evidence.authorized_path != canonical_path
                or evidence.authorized_head != row["head_sha"] or not evidence.exact_authorization
                or not evidence.inactive_thread or not evidence.inactive_process or not evidence.no_active_lease
                or not evidence.commits_remotely_reachable or not evidence.evidence_remotely_reachable
                or not evidence.recovery_proof_passed):
            raise PermissionError("fresh removal proof is incomplete or does not match the approved candidate")
        report = assess_removal(canonical_path, Path(managed_root), row["head_sha"], evidence)
        if not report.eligible:
            raise PermissionError("candidate must be preserved: " + "; ".join(report.reasons))
        lease_owner = f"remove:{plan_id}:{worktree_id}"
        lease_expires = (now + timedelta(minutes=2)).isoformat()
        lease_token = self.acquire_admin_lease("worktree-admin", lease_owner, now_utc, lease_expires)
        try:
            receipt = remove_eligible(report, lambda: evidence)
            details = {"plan_id": plan_id, "worktree_id": worktree_id, "path": str(receipt.path),
                       "head": receipt.head, "removed": receipt.removed,
                       "size_before_bytes": receipt.size_before_bytes, "size_after_bytes": receipt.size_after_bytes,
                       "owner_instruction_ref": owner_instruction_ref}
            event = self._observation_event("WORKTREE_REMOVAL_RECEIPT", "worktree", worktree_id,
                                            now_utc, details)
            with self._connect() as db:
                db.execute("BEGIN IMMEDIATE")
                try:
                    self._record_in_transaction(db, event)
                    db.execute("UPDATE worktrees SET status='REMOVED',last_observed_at=? WHERE worktree_id=?",
                               (now_utc, worktree_id))
                    db.execute("COMMIT")
                except BaseException:
                    if db.in_transaction:
                        db.execute("ROLLBACK")
                    raise
            return details
        finally:
            self.release_admin_lease("worktree-admin", lease_owner, lease_token)

    def acquire_admin_lease(self, resource: str, owner_id: str, acquired_utc: str,
                            expires_utc: str) -> int:
        if not resource or not owner_id or not acquired_utc or expires_utc <= acquired_utc:
            raise ValueError("admin lease is invalid")
        lease_id = f"lease:{resource}"
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                prior = db.execute("SELECT owner_id,expires_utc,fencing_token FROM admin_leases WHERE resource=?",
                                   (resource,)).fetchone()
                if prior is not None and prior["expires_utc"] > acquired_utc and prior["owner_id"] != owner_id:
                    raise RuntimeError("admin resource is leased by another owner")
                token = 1 if prior is None else prior["fencing_token"] + 1
                db.execute("INSERT INTO admin_leases VALUES(?,?,?,?,?,?) ON CONFLICT(lease_id) DO UPDATE SET "
                           "owner_id=excluded.owner_id,acquired_utc=excluded.acquired_utc,"
                           "expires_utc=excluded.expires_utc,fencing_token=excluded.fencing_token",
                           (lease_id, resource, owner_id, acquired_utc, expires_utc, token))
                db.execute("COMMIT")
                return token
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def release_admin_lease(self, resource: str, owner_id: str, fencing_token: int) -> bool:
        with self._connect() as db:
            cursor = db.execute("DELETE FROM admin_leases WHERE resource=? AND owner_id=? AND fencing_token=?",
                                (resource, owner_id, fencing_token))
            return cursor.rowcount == 1

    def is_bound_to_admin_checkout(self, git_common_dir: Path) -> bool:
        common = str(Path(git_common_dir).resolve(strict=True))
        with self._connect() as db:
            return db.execute("SELECT 1 FROM repositories WHERE git_common_dir=? LIMIT 1", (common,)).fetchone() is not None

    def bind_existing_repository(self, git_common_dir: Path) -> bool:
        common = str(Path(git_common_dir).resolve(strict=True))
        with self._connect() as db:
            rows = db.execute("SELECT repo_id FROM repositories WHERE git_common_dir=? ORDER BY repo_id", (common,)).fetchall()
        if len(rows) != 1:
            return False
        self.source_binding = rows[0][0]
        return True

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

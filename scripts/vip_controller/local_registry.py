"""Private SQLite registry for Codex-owned VIP threads and worktrees."""

import hashlib
import json
import sqlite3
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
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


@dataclass(frozen=True)
class ReconcileReport:
    threads_observed: int
    worktrees_observed: int


@dataclass(frozen=True)
class _ReconcileContext:
    repo_id: str
    common: Path
    observed_source: str
    observed_utc: str


@dataclass(frozen=True)
class _ValidatedObservation:
    collection: str
    row: dict[str, Any]
    native_id: str
    status: str
    thread_key: str


@dataclass(frozen=True)
class _ObservedWorktreeWrite:
    worktree_id: str
    repo_id: str
    canonical: Path
    common: Path
    branch: str | None
    head: str
    status: str
    observed_utc: str


def _worktree_id(repo_id: str, common: Path, canonical: Path) -> str:
    digest = hashlib.sha256(f"{repo_id}\0{common}\0{canonical}".encode()).hexdigest()
    return f"worktree-{digest}"


def _is_main_git_checkout(canonical: Path, common: Path) -> bool:
    try:
        top_level = Path(subprocess.check_output(
            ["git", "-C", str(canonical), "rev-parse", "--show-toplevel"],
            text=True, stderr=subprocess.DEVNULL,
        ).strip())
    except (OSError, subprocess.CalledProcessError):
        return False
    return top_level == canonical and common == canonical / ".git"


def _classify_bound_worktree(candidate: Path, canonical: Path, common: Path,
                             disposable_flag: bool) -> tuple[bool, str, str]:
    exists = candidate.exists()
    is_main = exists and disposable_flag and _is_main_git_checkout(canonical, common)
    effective_disposable = bool(disposable_flag and exists and not is_main)
    kind = "REGISTERED_DISPOSABLE" if effective_disposable else "DISCOVERED_UNMANAGED"
    status = "PRESENT" if exists else "UNKNOWN"
    return effective_disposable, kind, status


def _read_git_branch_ref(canonical: Path) -> str | None:
    try:
        return subprocess.check_output(
            ["git", "-C", str(canonical), "symbolic-ref", "-q", "HEAD"],
            text=True, stderr=subprocess.DEVNULL,
        ).strip() or None
    except subprocess.CalledProcessError:
        return None


def _verify_git_worktree_metadata(canonical: Path, common: Path, branch: str | None,
                                  head: str) -> None:
    try:
        facts = subprocess.check_output(
            ["git", "-C", str(canonical), "rev-parse", "--show-toplevel",
             "--path-format=absolute", "--git-common-dir", "HEAD"],
            text=True, stderr=subprocess.DEVNULL,
        ).splitlines()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError("observed path is not a verified Git worktree") from exc
    actual_root = Path(facts[0]).resolve(strict=True)
    actual_common = Path(facts[1]).resolve(strict=True)
    actual_branch = _read_git_branch_ref(canonical)
    if (actual_root, actual_common, facts[2], actual_branch) != (canonical, common, head, branch):
        raise ValueError("observed Git worktree metadata does not match the path")


def _flatten_observation_envelope(observations: dict[str, Any]) -> list[tuple[str, Any]]:
    is_dict = isinstance(observations, dict)
    if not is_dict or set(observations) - {"threads", "archived_threads"}:
        raise ValueError("invalid observation envelope")
    lists: list[tuple[str, Any]] = []
    for key in ("threads", "archived_threads"):
        value = observations.get(key, [])
        is_list = isinstance(value, list)
        if not is_list:
            raise ValueError("observation rows must be lists")
        lists.extend((key, row) for row in value)
    return lists


def _observation_time(value: str, source: str) -> tuple[str, str]:
    if not isinstance(source, str) or not source.strip():
        raise ValueError("observation source is required")
    if not isinstance(value, str) or not value.strip():
        raise ValueError("observed_utc must be a timezone-aware UTC timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("observed_utc must be a timezone-aware UTC timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("observed_utc must be a timezone-aware UTC timestamp")
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"), source.strip()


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


def open_registry(path: Path, *, timeout_seconds: float = 5.0) -> "Registry":
    return Registry(Path(path), timeout_seconds=timeout_seconds)


class Registry:
    def __init__(self, path: Path, *, timeout_seconds: float = 5.0):
        if timeout_seconds <= 0:
            raise ValueError("registry timeout must be positive")
        self.path = Path(path).absolute()
        self.timeout_seconds = timeout_seconds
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
        db = sqlite3.connect(self.path, timeout=self.timeout_seconds, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute(f"PRAGMA busy_timeout={max(1, int(self.timeout_seconds * 1000))}")
        return db

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                yield db
                db.execute("COMMIT")
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def _initialize(self) -> None:
        exists = self.path.exists()
        db = sqlite3.connect(self.path, timeout=self.timeout_seconds, isolation_level=None)
        try:
            db.execute(f"PRAGMA busy_timeout={max(1, int(self.timeout_seconds * 1000))}")
            _ensure_schema(db)
        except BaseException:
            _cleanup_failed_initialization(db, self.path, existed=exists)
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
        supplied = set(values)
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
        updates = [name for name in names if name != "thread_key" and
                   (name in supplied or name not in {"activity_state", "archive_state"})]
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
                                      observed_source: str, *, observed_utc: str) -> None:
        if not task_id or not provisional_client_key or not observed_source:
            raise ValueError("provisional thread response is incomplete")
        observed_utc, observed_source = _observation_time(observed_utc, observed_source)
        thread_key = f"pending:{task_id}"
        details = {"task_id": task_id, "provisional_client_key": provisional_client_key,
                   "observed_source": observed_source}
        event = self._observation_event("THREAD_CREATE_RESPONSE", "thread", thread_key,
                                        observed_utc, details)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                applied = self._record_in_transaction(db, event)
                if applied:
                    self._upsert_thread(db, {"thread_key": thread_key,
                                             "provisional_client_key": provisional_client_key,
                                             "last_observed_at": observed_utc})
                    db.execute("UPDATE tasks SET worker_thread_key=?,last_observed_at=? WHERE task_id=?",
                               (thread_key, observed_utc, task_id))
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
                                title: str | None, host: str | None, observed_source: str,
                                *, observed_utc: str) -> str:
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
        self.bind_native_thread(row["thread_key"], native_id, title, host, observed_source,
                                observed_utc=observed_utc)
        return "BOUND"

    def bind_native_thread(self, thread_key: str, native_id: str | None, title: str | None,
                           host: str | None, observed_source: str, *, observed_utc: str) -> None:
        if not thread_key or not observed_source or (native_id is not None and not native_id.strip()):
            raise ValueError("observed thread binding is incomplete")
        observed_utc, observed_source = _observation_time(observed_utc, observed_source)
        details = {"native_thread_id": native_id, "observed_source": observed_source}
        if title is not None:
            details["title"] = title
        if host is not None:
            details["host"] = host
        event = self._observation_event("NATIVE_THREAD_BOUND", "thread", thread_key, observed_utc, details)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                prior = db.execute("SELECT native_thread_id FROM threads WHERE thread_key=?",
                                   (thread_key,)).fetchone()
                if prior is not None and prior["native_thread_id"] is not None and native_id not in (None, prior["native_thread_id"]):
                    raise ValueError("native thread id cannot be replaced")
                applied = self._record_in_transaction(db, event)
                if applied:
                    values = {"thread_key": thread_key, "native_thread_id": native_id,
                              "last_observed_at": observed_utc}
                    if title is not None:
                        values["actual_title"] = title
                    if host is not None:
                        values["host_kind"] = host
                    self._upsert_thread(db, values)
                db.execute("COMMIT")
            except sqlite3.IntegrityError as exc:
                db.execute("ROLLBACK")
                raise ValueError("native thread id already bound") from exc
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def _require_repo_common_dir(self, db: sqlite3.Connection, common: Path) -> None:
        repo = db.execute("SELECT git_common_dir FROM repositories WHERE repo_id=?",
                          (self.source_binding,)).fetchone()
        if repo is None or repo[0] != str(common):
            raise ValueError("observed Git common dir does not match repository binding")

    @staticmethod
    def _lookup_worktree_identity(db: sqlite3.Connection, repo_id: str, common: Path,
                                  canonical: Path) -> tuple[str, sqlite3.Row | None]:
        existing = db.execute("SELECT * FROM worktrees WHERE absolute_canonical_path=?",
                              (str(canonical),)).fetchone()
        if existing is None:
            return _worktree_id(repo_id, common, canonical), None
        if existing["repo_id"] != repo_id or existing["git_common_dir"] != str(common):
            raise ValueError("worktree path is already bound to another repository")
        return existing["worktree_id"], existing

    @staticmethod
    def _check_worktree_rebind_classification(db: sqlite3.Connection, worktree_id: str,
                                              kind: str, disposable_flag: bool) -> None:
        prior = db.execute("SELECT kind,disposable_registered,status FROM worktrees WHERE worktree_id=?",
                           (worktree_id,)).fetchone()
        if prior is not None and (prior["kind"] != kind or prior["disposable_registered"] != int(disposable_flag)):
            raise ValueError("worktree classification cannot be changed by rebinding")

    def _bind_worktree_records(self, db: sqlite3.Connection, worktree_row: dict[str, Any],
                               thread_key: str, observed_utc: str) -> None:
        worktree_id = worktree_row["worktree_id"]
        self._upsert_worktree(db, worktree_row)
        self._upsert_thread(db, {"thread_key": thread_key, "worktree_id": worktree_id,
                                 "last_observed_at": observed_utc})
        db.execute("UPDATE tasks SET worktree_id=?,worker_thread_key=?,last_observed_at=? "
                   "WHERE worker_thread_key=?",
                   (worktree_id, thread_key, observed_utc, thread_key))

    def _apply_observed_worktree(self, db: sqlite3.Connection, prior: sqlite3.Row | None,
                                 spec: _ObservedWorktreeWrite, *, prunable: bool = False) -> None:
        if prior is None:
            self._upsert_worktree(db, {
                "worktree_id": spec.worktree_id, "repo_id": spec.repo_id,
                "absolute_canonical_path": str(spec.canonical), "git_common_dir": str(spec.common),
                "branch_ref": spec.branch, "base_sha": None, "head_sha": spec.head,
                "kind": "DISCOVERED_UNMANAGED", "status": spec.status,
                "disposable_registered": 0, "creation_run_id": "NOT_OBSERVED",
                "last_observed_at": spec.observed_utc,
            })
            return
        if prunable:
            status_expr = "CASE WHEN status IN ('PRESENT','UNKNOWN') THEN 'UNKNOWN' ELSE status END"
        else:
            status_expr = "CASE WHEN status='UNKNOWN' THEN 'PRESENT' ELSE status END"
        db.execute(
            f"UPDATE worktrees SET branch_ref=?,head_sha=?,status={status_expr},last_observed_at=? WHERE worktree_id=?",
            (spec.branch, spec.head, spec.observed_utc, spec.worktree_id),
        )

    def bind_worktree(self, thread_key: str, path: Path, common_dir: Path, branch: str | None,
                      base: str | None, head: str | None, disposable_flag: bool,
                      *, observed_utc: str, observed_source: str = "registry.bind_worktree",
                      creation_run_id: str | None = None,
                      repo_id: str | None = None) -> None:
        observed_utc, observed_source = _observation_time(observed_utc, observed_source)
        repo_id = repo_id or self.source_binding
        if repo_id is None:
            raise ValueError("source binding is required")
        candidate = Path(path)
        if candidate.is_symlink():
            raise ValueError("worktree path may not be a symlink")
        canonical = candidate.resolve(strict=False)
        common = Path(common_dir).resolve(strict=False)
        disposable_flag, kind, status = _classify_bound_worktree(candidate, canonical, common, disposable_flag)
        with self._connect() as db:
            worktree_id, _ = self._lookup_worktree_identity(db, repo_id, common, canonical)
        details = {"path": str(canonical), "git_common_dir": str(common),
                   "branch": branch, "base_sha": base, "head_sha": head,
                   "kind": kind, "disposable_registered": bool(disposable_flag), "status": status,
                   "thread_key": thread_key, "observed_source": observed_source}
        event = self._observation_event("WORKTREE_BOUND", "worktree", worktree_id, observed_utc,
                                        details, repo_id)
        worktree_row = {
            "worktree_id": worktree_id, "repo_id": repo_id,
            "absolute_canonical_path": str(canonical), "git_common_dir": str(common),
            "branch_ref": branch, "base_sha": base, "head_sha": head or "NOT_OBSERVED",
            "kind": kind, "status": status, "disposable_registered": int(disposable_flag),
            "creation_run_id": creation_run_id or "NOT_OBSERVED", "last_observed_at": observed_utc,
        }
        with self._transaction() as db:
            self._check_worktree_rebind_classification(db, worktree_id, kind, disposable_flag)
            if self._record_in_transaction(db, event):
                self._bind_worktree_records(db, worktree_row, thread_key, observed_utc)

    def observe_git_worktree(self, path: Path, common_dir: Path, branch: str | None,
                             head: str, observed_source: str, observed_utc: str) -> str:
        """Record a verified Git worktree path without inferring thread ownership."""
        observed_utc, observed_source = _observation_time(observed_utc, observed_source)
        candidate = Path(path)
        if not candidate.is_absolute() or candidate.is_symlink():
            raise ValueError("worktree path must be absolute and may not be a symlink")
        canonical = candidate.resolve(strict=True)
        common = Path(common_dir).resolve(strict=True)
        _verify_git_worktree_metadata(canonical, common, branch, head)
        if self.source_binding is None:
            raise ValueError("repository source binding is required")
        with self._connect() as db:
            self._require_repo_common_dir(db, common)
            worktree_id, prior = self._lookup_worktree_identity(db, self.source_binding, common, canonical)
        details = {"path": str(canonical), "git_common_dir": str(common), "branch": branch,
                   "head_sha": head, "observed_source": observed_source}
        event = self._observation_event("GIT_WORKTREE_OBSERVED", "worktree", worktree_id,
                                        observed_utc, details, self.source_binding)
        spec = _ObservedWorktreeWrite(worktree_id, self.source_binding, canonical, common,
                                      branch, head, "PRESENT", observed_utc)
        with self._transaction() as db:
            if self._record_in_transaction(db, event):
                self._apply_observed_worktree(db, prior, spec)
        return worktree_id

    def _observe_batch_entry(self, db: sqlite3.Connection,
                             entry: tuple[Path, str | None, str, bool],
                             context: _ReconcileContext) -> str:
        path, branch, head, prunable = entry
        if Path(path).exists() == prunable:
            raise ValueError("worktree availability changed after Git preflight")
        canonical = Path(path).resolve(strict=not prunable)
        worktree_id, prior = self._lookup_worktree_identity(db, context.repo_id, context.common, canonical)
        status = "UNKNOWN" if prunable else "PRESENT"
        details = {"path": str(canonical), "git_common_dir": str(context.common), "branch": branch,
                   "head_sha": head, "observed_source": context.observed_source, "availability": status}
        event = self._observation_event("GIT_WORKTREE_OBSERVED", "worktree", worktree_id,
                                        context.observed_utc, details, context.repo_id)
        if self._record_in_transaction(db, event):
            spec = _ObservedWorktreeWrite(worktree_id, context.repo_id, canonical, context.common,
                                          branch, head, status, context.observed_utc)
            self._apply_observed_worktree(db, prior, spec, prunable=prunable)
        return worktree_id

    def observe_git_worktree_batch(self, observations: list[tuple[Path, str | None, str, bool]],
                                   common_dir: Path, observed_source: str,
                                   observed_utc: str) -> list[str]:
        """Apply a fully preflighted Git worktree inventory atomically."""
        observed_utc, observed_source = _observation_time(observed_utc, observed_source)
        if self.source_binding is None:
            raise ValueError("repository source binding is required")
        common = Path(common_dir).resolve(strict=True)
        context = _ReconcileContext(self.source_binding, common, observed_source, observed_utc)
        with self._transaction() as db:
            self._require_repo_common_dir(db, common)
            return [self._observe_batch_entry(db, entry, context) for entry in observations]

    def associate_thread_worktree(self, thread_key: str, worktree_id: str,
                                  observed_source: str, observed_utc: str) -> None:
        """Associate existing identities without changing worktree classification."""
        observed_utc, observed_source = _observation_time(observed_utc, observed_source)
        details = {"thread_key": thread_key, "worktree_id": worktree_id,
                   "observed_source": observed_source}
        event = self._observation_event("THREAD_WORKTREE_ASSOCIATED", "thread", thread_key,
                                        observed_utc, details)
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                thread = db.execute("SELECT thread_key FROM threads WHERE thread_key=?", (thread_key,)).fetchone()
                worktree = db.execute("SELECT worktree_id FROM worktrees WHERE worktree_id=?", (worktree_id,)).fetchone()
                if thread is None or worktree is None:
                    raise ValueError("thread and worktree identities must already exist")
                applied = self._record_in_transaction(db, event)
                if applied:
                    db.execute("UPDATE threads SET worktree_id=?,last_observed_at=? WHERE thread_key=?",
                               (worktree_id, observed_utc, thread_key))
                    db.execute("UPDATE tasks SET worktree_id=?,last_observed_at=? WHERE worker_thread_key=?",
                               (worktree_id, observed_utc, thread_key))
                db.execute("COMMIT")
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def observe_thread_activity(self, thread_key: str, status: str, observed_source: str,
                                *, observed_utc: str) -> None:
        if not thread_key or status not in {"active", "idle", "notLoaded", "unknown"} or not observed_source:
            raise ValueError("thread activity observation is incomplete")
        observed_utc, observed_source = _observation_time(observed_utc, observed_source)
        event = self._observation_event("THREAD_ACTIVITY_OBSERVED", "thread", thread_key,
                                        observed_utc, {"activity_state": status,
                                                       "observed_source": observed_source})
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                applied = self._record_in_transaction(db, event)
                if applied:
                    cursor = db.execute("UPDATE threads SET activity_state=?,last_observed_at=? WHERE thread_key=?",
                                        (status, observed_utc, thread_key))
                    if cursor.rowcount != 1:
                        raise ValueError("thread must be bound before activity observation")
                db.execute("COMMIT")
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def observe_archive(self, thread_key: str, source: str, status: str, *, observed_utc: str) -> None:
        observed_utc, source = _observation_time(observed_utc, source)
        if status not in {"ARCHIVED", "UNARCHIVED", "UNKNOWN"}:
            raise ValueError("invalid observed archive status")
        event = self._observation_event("ARCHIVE_OBSERVED", "thread", thread_key, observed_utc,
                                        {"status": status, "observed_source": source})
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            try:
                applied = self._record_in_transaction(db, event)
                if applied:
                    cursor = db.execute("UPDATE threads SET archive_state=?, archive_evidence=?, last_observed_at=? WHERE thread_key=?",
                                        (status, source, observed_utc, thread_key))
                    if cursor.rowcount != 1:
                        raise ValueError("thread must be bound before archive observation")
                db.execute("COMMIT")
            except BaseException:
                if db.in_transaction:
                    db.execute("ROLLBACK")
                raise

    def reconcile_observations(self, observations: dict[str, Any], *, observed_source: str,
                               observed_utc: str) -> ReconcileReport:
        """Apply a fully validated local Codex history observation batch."""
        observed_utc, observed_source = _observation_time(observed_utc, observed_source)
        lists = _flatten_observation_envelope(observations)
        if self.source_binding is None:
            raise ValueError("repository source binding is required")
        with self._transaction() as db:
            repo = db.execute("SELECT git_common_dir FROM repositories WHERE repo_id=?",
                              (self.source_binding,)).fetchone()
            if repo is None:
                raise ValueError("repository source binding is unknown")
            common = Path(repo["git_common_dir"])
            self._reconcile_observations_in_transaction(
                db, lists, common, observed_source, observed_utc
            )
            worktrees = sum(bool(row.get("cwd")) for _, row in lists if isinstance(row, dict))
        return ReconcileReport(len(lists), worktrees)

    def _reconcile_observations_in_transaction(self, db: sqlite3.Connection, lists: list,
                                               common: Path, observed_source: str,
                                               observed_utc: str) -> None:
        validated = self._validate_observations_in_transaction(db, lists, common)
        self._apply_observations_in_transaction(
            db, validated, common, observed_source, observed_utc
        )

    @staticmethod
    def _resolve_observation_thread_key(db: sqlite3.Connection, native_id: str) -> str:
        prior = db.execute("SELECT thread_key FROM threads WHERE native_thread_id=?",
                           (native_id,)).fetchone()
        thread_key = prior["thread_key"] if prior is not None else f"codex:{native_id}"
        prior_key = db.execute("SELECT native_thread_id FROM threads WHERE thread_key=?",
                               (thread_key,)).fetchone()
        if prior_key is None or prior_key["native_thread_id"] == native_id:
            return thread_key
        if prior_key["native_thread_id"] is None:
            raise ValueError("native thread key is already reserved by an unbound thread")
        raise ValueError("native thread key is bound to another id")

    def _validate_observation_thread_identity(self, db: sqlite3.Connection, row: Any,
                                              seen: set[str]) -> tuple[str, str]:
        raw_id = row.get("id") if isinstance(row, dict) else None
        if not isinstance(raw_id, str) or not raw_id.strip():
            raise ValueError("native thread id is required")
        native_id = raw_id.strip()
        if native_id in seen:
            raise ValueError("duplicate native thread id in observation batch")
        seen.add(native_id)
        return native_id, self._resolve_observation_thread_key(db, native_id)

    def _validate_observation_fields(self, row: dict[str, Any]) -> str:
        if row.get("kind") != "codex" or row.get("projectId") != self.source_binding:
            raise ValueError("observation is outside the bound repository")
        status = row.get("status")
        if not isinstance(status, str) or status not in {"active", "idle", "notLoaded"}:
            raise ValueError("invalid observed thread status")
        for key in ("title", "hostId", "cwd"):
            value = row.get(key)
            if value is not None and not isinstance(value, str):
                raise ValueError("invalid optional observation field")
        return status

    def _validate_observation_cwd(self, db: sqlite3.Connection, cwd: str | None,
                                  common: Path) -> None:
        if not cwd:
            return
        path = Path(cwd)
        if path.is_symlink():
            raise ValueError("observed worktree path may not be a symlink")
        if not path.is_absolute():
            raise ValueError("observed worktree path must be absolute")
        canonical = str(path.resolve(strict=False))
        existing = db.execute("SELECT repo_id,git_common_dir FROM worktrees WHERE absolute_canonical_path=?",
                              (canonical,)).fetchone()
        if existing is not None and (existing["repo_id"] != self.source_binding or
                                     existing["git_common_dir"] != str(common)):
            raise ValueError("observed worktree is bound to another repository")

    def _validate_observations_in_transaction(self, db: sqlite3.Connection, lists: list,
                                              common: Path) -> list[_ValidatedObservation]:
        seen: set[str] = set()
        validated: list[_ValidatedObservation] = []
        for collection, row in lists:
            native_id, thread_key = self._validate_observation_thread_identity(db, row, seen)
            status = self._validate_observation_fields(row)
            self._validate_observation_cwd(db, row.get("cwd"), common)
            validated.append(_ValidatedObservation(collection, row, native_id, status, thread_key))
        return validated

    def _apply_thread_binding(self, db: sqlite3.Connection, obs: _ValidatedObservation,
                              context: _ReconcileContext) -> None:
        thread_details: dict[str, Any] = {
            "native_thread_id": obs.native_id,
            "observed_source": context.observed_source,
        }
        if obs.row.get("title") is not None:
            thread_details["title"] = obs.row["title"]
        if obs.row.get("hostId") is not None:
            thread_details["host"] = obs.row["hostId"]
        event = self._observation_event("NATIVE_THREAD_BOUND", "thread", obs.thread_key,
                                        context.observed_utc, thread_details)
        applied = self._record_in_transaction(db, event)
        prior = db.execute("SELECT native_thread_id FROM threads WHERE thread_key=?",
                           (obs.thread_key,)).fetchone()
        if prior is not None and prior["native_thread_id"] not in (None, obs.native_id):
            raise ValueError("native thread id cannot be replaced")
        if not applied:
            return
        values: dict[str, Any] = {
            "thread_key": obs.thread_key,
            "native_thread_id": obs.native_id,
            "last_observed_at": context.observed_utc,
        }
        if obs.row.get("title") is not None:
            values["actual_title"] = obs.row["title"]
        if obs.row.get("hostId") is not None:
            values["host_kind"] = obs.row["hostId"]
        self._upsert_thread(db, values)

    def _apply_thread_activity(self, db: sqlite3.Connection, obs: _ValidatedObservation,
                               context: _ReconcileContext) -> None:
        event = self._observation_event(
            "THREAD_ACTIVITY_OBSERVED", "thread", obs.thread_key, context.observed_utc,
            {"activity_state": obs.status, "observed_source": context.observed_source},
        )
        if not self._record_in_transaction(db, event):
            return
        cursor = db.execute("UPDATE threads SET activity_state=?,last_observed_at=? WHERE thread_key=?",
                            (obs.status, context.observed_utc, obs.thread_key))
        if cursor.rowcount != 1:
            raise ValueError("thread must be bound before activity observation")

    def _apply_thread_archive(self, db: sqlite3.Connection, obs: _ValidatedObservation,
                              context: _ReconcileContext) -> None:
        if obs.collection != "archived_threads":
            return
        event = self._observation_event(
            "ARCHIVE_OBSERVED", "thread", obs.thread_key, context.observed_utc,
            {"status": "ARCHIVED", "observed_source": context.observed_source},
        )
        if self._record_in_transaction(db, event):
            db.execute(
                "UPDATE threads SET archive_state='ARCHIVED',archive_evidence=?,last_observed_at=? WHERE thread_key=?",
                (context.observed_source, context.observed_utc, obs.thread_key),
            )

    def _associate_existing_worktree(self, db: sqlite3.Connection, worktree_id: str,
                                     thread_key: str, context: _ReconcileContext) -> None:
        details = {"thread_key": thread_key, "worktree_id": worktree_id,
                   "observed_source": context.observed_source}
        event = self._observation_event("THREAD_WORKTREE_ASSOCIATED", "thread", thread_key,
                                        context.observed_utc, details)
        if not self._record_in_transaction(db, event):
            return
        db.execute("UPDATE threads SET worktree_id=?,last_observed_at=? WHERE thread_key=?",
                   (worktree_id, context.observed_utc, thread_key))
        db.execute("UPDATE tasks SET worktree_id=?,last_observed_at=? WHERE worker_thread_key=?",
                   (worktree_id, context.observed_utc, thread_key))

    def _bind_discovered_worktree(self, db: sqlite3.Connection, path: Path,
                                  thread_key: str, context: _ReconcileContext) -> None:
        canonical = path.resolve(strict=False)
        worktree_id = _worktree_id(context.repo_id, context.common, canonical)
        kind, state = "DISCOVERED_UNMANAGED", "PRESENT" if path.exists() else "UNKNOWN"
        details = {"path": str(canonical), "git_common_dir": str(context.common), "branch": None,
                   "base_sha": None, "head_sha": None, "kind": kind,
                   "disposable_registered": False, "status": state,
                   "thread_key": thread_key, "observed_source": context.observed_source}
        event = self._observation_event("WORKTREE_BOUND", "worktree", worktree_id,
                                        context.observed_utc, details, context.repo_id)
        if not self._record_in_transaction(db, event):
            return
        worktree_row = {
            "worktree_id": worktree_id, "repo_id": context.repo_id,
            "absolute_canonical_path": str(canonical), "git_common_dir": str(context.common),
            "branch_ref": None, "base_sha": None, "head_sha": "NOT_OBSERVED", "kind": kind,
            "status": state, "disposable_registered": 0, "creation_run_id": "NOT_OBSERVED",
            "last_observed_at": context.observed_utc,
        }
        self._bind_worktree_records(db, worktree_row, thread_key, context.observed_utc)

    def _apply_thread_worktree(self, db: sqlite3.Connection, obs: _ValidatedObservation,
                               context: _ReconcileContext) -> None:
        cwd = obs.row.get("cwd")
        if not cwd:
            return
        path = Path(cwd)
        canonical = path.resolve(strict=False)
        existing = db.execute("SELECT worktree_id,repo_id,git_common_dir FROM worktrees WHERE absolute_canonical_path=?",
                              (str(canonical),)).fetchone()
        if existing is None:
            self._bind_discovered_worktree(db, path, obs.thread_key, context)
            return
        if existing["repo_id"] != context.repo_id or existing["git_common_dir"] != str(context.common):
            raise ValueError("observed worktree is bound to another repository")
        self._associate_existing_worktree(db, existing["worktree_id"], obs.thread_key, context)

    def _apply_observations_in_transaction(self, db: sqlite3.Connection,
                                           validated: list[_ValidatedObservation],
                                           common: Path, observed_source: str,
                                           observed_utc: str) -> None:
        if self.source_binding is None:
            raise ValueError("repository source binding is required")
        context = _ReconcileContext(self.source_binding, common, observed_source, observed_utc)
        for obs in validated:
            self._apply_thread_binding(db, obs, context)
            self._apply_thread_activity(db, obs, context)
            self._apply_thread_archive(db, obs, context)
            self._apply_thread_worktree(db, obs, context)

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

    @staticmethod
    def existing_binding_matches(path: Path, git_common_dir: Path, origin_url: str) -> bool:
        """Check the pinned DB's repo/origin identity without migrating or writing it."""
        path = Path(path)
        if not path.is_file():
            return False
        try:
            uri = path.resolve().as_uri() + "?mode=ro"
            with sqlite3.connect(uri, uri=True) as db:
                tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                if "repositories" not in tables:
                    return False
                columns = {row[1] for row in db.execute("PRAGMA table_info(repositories)")}
                if not {"repo_id", "git_common_dir", "origin_url"}.issubset(columns):
                    return False
                rows = db.execute(
                    "SELECT repo_id FROM repositories WHERE git_common_dir=? AND origin_url=? ORDER BY repo_id",
                    (str(Path(git_common_dir).resolve(strict=True)), origin_url),
                ).fetchall()
                return len(rows) == 1
        except (OSError, sqlite3.Error, ValueError):
            return False

    def bind_existing_repository(self, git_common_dir: Path, origin_url: str) -> bool:
        common = str(Path(git_common_dir).resolve(strict=True))
        with self._connect() as db:
            rows = db.execute("SELECT repo_id FROM repositories WHERE git_common_dir=? AND origin_url=? ORDER BY repo_id",
                              (common, origin_url)).fetchall()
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

def _ensure_schema(db: sqlite3.Connection) -> None:
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version not in (0, 1, 2, 3):
        raise RuntimeError(f"unsupported registry schema version: {version}")
    if version == 0:
        has_schema = db.execute(
            "SELECT 1 FROM sqlite_master WHERE type IN ('table', 'index', 'trigger', 'view') "
            "AND name NOT LIKE 'sqlite_%' LIMIT 1"
        ).fetchone()
        if has_schema:
            raise RuntimeError("unversioned registry contains schema objects")
        _create_initial_schema(db)
    if version in (0, 1, 2):
        _migrate_schema_to_v3(db)
    else:
        _validate_v3_schema(db)


def _create_initial_schema(db: sqlite3.Connection) -> None:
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


def _migrate_schema_to_v3(db: sqlite3.Connection) -> None:
    db.execute("BEGIN IMMEDIATE")
    try:
        event_columns = {row[1] for row in db.execute("PRAGMA table_info(events)")}
        if not event_columns:
            raise RuntimeError("registry is missing its events table")
        if "source_binding" not in event_columns:
            db.execute("ALTER TABLE events ADD COLUMN source_binding TEXT REFERENCES repositories(repo_id)")
        thread_columns = {row[1] for row in db.execute("PRAGMA table_info(threads)")}
        if not thread_columns:
            raise RuntimeError("registry is missing its threads table")
        if "worktree_id" not in thread_columns:
            db.execute("ALTER TABLE threads ADD COLUMN worktree_id TEXT REFERENCES worktrees(worktree_id)")
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_threads_provisional_client_key ON threads(provisional_client_key) WHERE provisional_client_key IS NOT NULL")
        db.execute("CREATE TABLE IF NOT EXISTS controllers (controller_id TEXT PRIMARY KEY, role TEXT NOT NULL, status TEXT NOT NULL, started_at TEXT NOT NULL, last_seen_at TEXT NOT NULL, run_id TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS tasks (task_id TEXT PRIMARY KEY, controller_id TEXT NOT NULL, worker_thread_key TEXT, worktree_id TEXT, owned_paths_fingerprint TEXT NOT NULL, status TEXT NOT NULL, candidate_sha TEXT, pr_url TEXT, last_observed_at TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS admin_leases (lease_id TEXT PRIMARY KEY, resource TEXT NOT NULL, owner_id TEXT NOT NULL, acquired_utc TEXT NOT NULL, expires_utc TEXT NOT NULL, fencing_token INTEGER NOT NULL)")
        _validate_v3_schema(db)
        db.execute("PRAGMA user_version=3")
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise


def _validate_v3_schema(db: sqlite3.Connection) -> None:
    for table, required in _V3_COLUMNS.items():
        columns = {row[1]: row for row in db.execute(f"PRAGMA table_info({table})")}
        if not columns:
            raise RuntimeError(f"version 3 registry is missing {table} table")
        missing = set(required) - set(columns)
        if missing:
            raise RuntimeError(f"version 3 registry is missing required columns in {table}: {', '.join(sorted(missing))}")
        invalid_types = [name for name, kind in required.items() if columns[name][2].upper() != kind]
        if invalid_types:
            raise RuntimeError(f"version 3 registry has invalid column types in {table}: {', '.join(sorted(invalid_types))}")
        primary_key = tuple(row[1] for row in sorted(columns.values(), key=lambda row: row[5]) if row[5])
        if primary_key != _V3_PRIMARY_KEYS[table]:
            raise RuntimeError(f"version 3 registry has an invalid primary key in {table}")
    for table, column in _V3_UNIQUE_COLUMNS:
        if not _has_unique_column(db, table, column):
            raise RuntimeError(f"version 3 registry is missing a unique constraint on {table}.{column}")


_V3_COLUMNS = {
    "repositories": {"repo_id": "TEXT", "git_common_dir": "TEXT", "origin_url": "TEXT",
                     "canonical_admin_checkout": "TEXT", "observed_at": "TEXT"},
    "controllers": {"controller_id": "TEXT", "role": "TEXT", "status": "TEXT",
                    "started_at": "TEXT", "last_seen_at": "TEXT", "run_id": "TEXT"},
    "threads": {"thread_key": "TEXT", "native_thread_id": "TEXT", "provisional_client_key": "TEXT",
                "actual_title": "TEXT", "host_kind": "TEXT",
                "activity_state": "TEXT", "archive_state": "TEXT", "archive_evidence": "TEXT",
                "last_observed_at": "TEXT", "worktree_id": "TEXT"},
    "worktrees": {"worktree_id": "TEXT", "repo_id": "TEXT", "absolute_canonical_path": "TEXT",
                 "git_common_dir": "TEXT", "branch_ref": "TEXT", "base_sha": "TEXT", "head_sha": "TEXT",
                 "kind": "TEXT", "status": "TEXT", "creation_run_id": "TEXT",
                 "disposable_registered": "INTEGER", "retention_reason": "TEXT", "last_observed_at": "TEXT"},
    "tasks": {"task_id": "TEXT", "controller_id": "TEXT", "worker_thread_key": "TEXT", "worktree_id": "TEXT",
             "owned_paths_fingerprint": "TEXT", "status": "TEXT", "candidate_sha": "TEXT", "pr_url": "TEXT",
             "last_observed_at": "TEXT"},
    "events": {"event_id": "TEXT", "event_type": "TEXT", "object_type": "TEXT", "object_key": "TEXT",
              "observed_utc": "TEXT", "recorder": "TEXT", "evidence_kind": "TEXT", "details_json": "TEXT",
              "source_binding": "TEXT"},
    "admin_leases": {"lease_id": "TEXT", "resource": "TEXT", "owner_id": "TEXT", "acquired_utc": "TEXT",
                    "expires_utc": "TEXT", "fencing_token": "INTEGER"},
}
_V3_UNIQUE_COLUMNS = (("threads", "native_thread_id"), ("threads", "provisional_client_key"),
                      ("worktrees", "absolute_canonical_path"))
_V3_PRIMARY_KEYS = {"repositories": ("repo_id",), "controllers": ("controller_id",),
                    "threads": ("thread_key",), "worktrees": ("worktree_id",),
                    "tasks": ("task_id",), "events": ("event_id",), "admin_leases": ("lease_id",)}


def _has_unique_column(db: sqlite3.Connection, table: str, column: str) -> bool:
    for index in db.execute(f"PRAGMA index_list({table})"):
        if not index[2]:
            continue
        name = '"' + index[1].replace('"', '""') + '"'
        indexed = tuple(row[2] for row in db.execute(f"PRAGMA index_info({name})"))
        if indexed != (column,):
            continue
        if not index[4]:
            return True
        if (table, column) == ("threads", "provisional_client_key"):
            row = db.execute("SELECT sql FROM sqlite_master WHERE type='index' AND name=?",
                             (index[1],)).fetchone()
            if row is not None and row[0] is not None:
                sql = " ".join(row[0].casefold().split())
                predicate = sql.partition(" where ")[2].strip().strip("()")
                predicate = predicate.replace('"', "").replace("`", "").replace("[", "").replace("]", "")
                if predicate.replace(" ", "") == "provisional_client_keyisnotnull":
                    return True
    return False


def _cleanup_failed_initialization(db: sqlite3.Connection, path: Path, *, existed: bool) -> None:
    if db.in_transaction:
        db.execute("ROLLBACK")
    if not existed:
        db.close()
        path.unlink(missing_ok=True)

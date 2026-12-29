"""Private SQLite registry for Codex-owned VIP threads and worktrees."""

from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import sqlite3
from typing import Any

from ._local_registry_observations import (
    _AdminLeaseSpec,
    _ThreadBindingSpec,
    _apply_observations_in_transaction,
    _assert_native_thread_not_replaced,
    _build_thread_binding_details,
    _build_thread_binding_values,
    _flatten_observation_envelope,
    _normalize_admin_lease_spec,
    _observation_time,
    _require_all_nonempty_strings,
    _resolve_admin_lease_token,
    _validate_archive_status,
    _validate_native_thread_binding,
    _validate_observations_in_transaction,
    _validate_thread_activity_inputs,
)
from ._local_registry_schema import (
    _ManagedConnection,
    _V3_COLUMNS,
    _V3_PRIMARY_KEYS,
    _V3_UNIQUE_COLUMNS,
    _cleanup_failed_initialization,
    _create_initial_schema,
    _ensure_schema,
    _existing_binding_matches,
    _has_unique_column,
    _insert_dispatch_pending_task,
    _migrate_schema_to_v3,
    _table_columns,
    _upsert_thread_row,
    _upsert_worktree_row,
    _validate_v3_schema,
)
from ._local_registry_worktrees import (
    _BatchObservationContext,
    _BoundWorktreeSpec,
    _bind_worktree_in_transaction,
    _classify_bound_worktree,
    _observe_batch_entry,
    _plan_remove_completed_in_transaction,
    _query_worktree_inventory,
    _record_verified_git_worktree,
    _reject_configured_path_symlinks,
    _require_repo_common_dir,
    _verify_git_worktree_metadata,
)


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


def resolve_registry_path(
    admin_git_common_dir: Path,
    configured_path: Path | None = None,
) -> Path:
    raw_common = Path(admin_git_common_dir).expanduser().absolute()
    if raw_common.is_symlink():
        raise ValueError("registry path may not traverse symlinks")
    common = raw_common.resolve(strict=True)
    expected = common / "vip-local" / "registry.sqlite3"
    if expected.parent.is_symlink() or expected.is_symlink():
        raise ValueError("registry path may not traverse symlinks")
    if configured_path is not None:
        configured = Path(configured_path).expanduser().absolute()
        _reject_configured_path_symlinks(raw_common, configured)
        if configured.resolve(strict=False) != expected.resolve(strict=False):
            raise ValueError("configured registry path does not match H0 registry")
    return expected


def open_registry(path: Path, *, timeout_seconds: float = 5.0) -> "Registry":
    return Registry(Path(path), timeout_seconds=timeout_seconds)


class Registry:
    def __init__(self, path: Path, *, timeout_seconds: float = 5.0) -> None:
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
        db = sqlite3.connect(
            self.path,
            timeout=self.timeout_seconds,
            isolation_level=None,
            factory=_ManagedConnection,
        )
        try:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            db.execute(f"PRAGMA busy_timeout={max(1, int(self.timeout_seconds * 1000))}")
        except BaseException:
            db.close()
            raise
        return db

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        with closing(self._connect()) as db:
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
        db = sqlite3.connect(
            self.path,
            timeout=self.timeout_seconds,
            isolation_level=None,
            factory=_ManagedConnection,
        )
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

    def bind_repository(
        self,
        repo_id: str,
        git_common_dir: Path,
        origin_url: str,
        canonical_admin_checkout: Path,
        observed_at: str = "NOT_OBSERVED",
    ) -> None:
        with closing(self._connect()) as db:
            db.execute(
                "INSERT INTO repositories VALUES(?,?,?,?,?) ON CONFLICT(repo_id) DO UPDATE SET "
                "git_common_dir=excluded.git_common_dir, origin_url=excluded.origin_url, "
                "canonical_admin_checkout=excluded.canonical_admin_checkout, "
                "observed_at=excluded.observed_at",
                (
                    repo_id,
                    str(Path(git_common_dir).resolve()),
                    origin_url,
                    str(Path(canonical_admin_checkout).resolve()),
                    observed_at,
                ),
            )
        self.source_binding = repo_id

    def _event(
        self,
        event_id: str,
        event_type: str,
        object_type: str,
        object_key: str,
        observed_utc: str,
        details: dict[str, Any],
    ) -> bool:
        return self.record(
            RegistryEvent(
                event_id,
                event_type,
                object_type,
                object_key,
                observed_utc,
                "vip_controller",
                "LOCAL_OBSERVATION",
                details,
                self.source_binding,
            )
        )

    def _observation_event(
        self,
        event_type: str,
        object_type: str,
        object_key: str,
        observed_utc: str,
        details: dict[str, Any],
        source_binding: str | None = None,
    ) -> RegistryEvent:
        payload = json.dumps(
            [event_type, object_type, object_key, observed_utc, details],
            sort_keys=True,
            separators=(",", ":"),
        )
        event_id = f"{event_type.lower()}-{hashlib.sha256(payload.encode()).hexdigest()}"
        return RegistryEvent(
            event_id,
            event_type,
            object_type,
            object_key,
            observed_utc,
            "vip_controller",
            "LOCAL_OBSERVATION",
            details,
            source_binding or self.source_binding,
        )

    def _record_in_transaction(self, db: sqlite3.Connection, event: RegistryEvent) -> bool:
        if not event.source_binding:
            raise ValueError("source binding is required")
        values = (
            event.event_id,
            event.event_type,
            event.object_type,
            event.object_key,
            event.observed_utc,
            event.recorder,
            event.evidence_kind,
            json.dumps(event.details, sort_keys=True, separators=(",", ":")),
            event.source_binding,
        )
        repo = db.execute(
            "SELECT 1 FROM repositories WHERE repo_id=?",
            (event.source_binding,),
        ).fetchone()
        if repo is None:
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
        return _table_columns(db, table)

    def _upsert_thread(self, db: sqlite3.Connection, values: dict[str, Any]) -> None:
        columns = self._table_columns(db, "threads")
        _upsert_thread_row(db, columns, values)

    @staticmethod
    def _upsert_worktree(db: sqlite3.Connection, values: dict[str, Any]) -> None:
        _upsert_worktree_row(db, values)

    def record_thread_create_intent(self, run_id: str, task_id: str, event_id: str) -> bool:
        _require_all_nonempty_strings(
            (run_id, task_id, event_id),
            "thread creation intent is incomplete",
        )
        template = self._observation_event(
            "THREAD_CREATE_INTENT",
            "task",
            task_id,
            "NOT_OBSERVED",
            {"run_id": run_id, "task_id": task_id},
        )
        event = RegistryEvent(
            event_id,
            template.event_type,
            template.object_type,
            template.object_key,
            template.observed_utc,
            template.recorder,
            template.evidence_kind,
            template.details,
            template.source_binding,
        )
        with self._transaction() as db:
            controller = db.execute(
                "SELECT controller_id FROM controllers WHERE run_id=? AND status='ACTIVE'",
                (run_id,),
            ).fetchone()
            if controller is None:
                raise ValueError("active controller for run is not registered")
            applied = self._record_in_transaction(db, event)
            if applied:
                _insert_dispatch_pending_task(
                    db,
                    self._table_columns(db, "tasks"),
                    task_id,
                    controller[0],
                )
            return applied

    def record_thread_create_response(
        self,
        task_id: str,
        provisional_client_key: str,
        observed_source: str,
        *,
        observed_utc: str,
    ) -> None:
        _require_all_nonempty_strings(
            (task_id, provisional_client_key, observed_source),
            "provisional thread response is incomplete",
        )
        observed_utc, observed_source = _observation_time(observed_utc, observed_source)
        thread_key = f"pending:{task_id}"
        details = {
            "task_id": task_id,
            "provisional_client_key": provisional_client_key,
            "observed_source": observed_source,
        }
        event = self._observation_event(
            "THREAD_CREATE_RESPONSE",
            "thread",
            thread_key,
            observed_utc,
            details,
        )
        try:
            with self._transaction() as db:
                if self._record_in_transaction(db, event):
                    self._upsert_thread(
                        db,
                        {
                            "thread_key": thread_key,
                            "provisional_client_key": provisional_client_key,
                            "last_observed_at": observed_utc,
                        },
                    )
                    db.execute(
                        "UPDATE tasks SET worker_thread_key=?,last_observed_at=? WHERE task_id=?",
                        (thread_key, observed_utc, task_id),
                    )
        except sqlite3.IntegrityError as exc:
            raise ValueError("provisional client id already bound") from exc

    def reconcile_native_thread(
        self,
        provisional_client_key: str,
        native_id: str | None,
        title: str | None,
        host: str | None,
        observed_source: str,
        *,
        observed_utc: str,
    ) -> str:
        _require_all_nonempty_strings(
            (provisional_client_key, observed_source),
            "thread reconciliation observation is incomplete",
        )
        with closing(self._connect()) as db:
            row = db.execute(
                "SELECT thread_key,native_thread_id FROM threads WHERE provisional_client_key=?",
                (provisional_client_key,),
            ).fetchone()
        if row is None:
            raise ValueError("unknown provisional client id")
        if native_id is None:
            return "PENDING"
        if row["native_thread_id"] not in (None, native_id):
            raise ValueError("provisional client id is already bound to another native thread")
        self.bind_native_thread(
            row["thread_key"],
            native_id,
            title,
            host,
            observed_source,
            observed_utc=observed_utc,
        )
        return "BOUND"

    def bind_native_thread(
        self,
        thread_key: str,
        native_id: str | None,
        title: str | None,
        host: str | None,
        observed_source: str,
        *,
        observed_utc: str,
    ) -> None:
        _validate_native_thread_binding(thread_key, native_id, observed_source)
        observed_utc, observed_source = _observation_time(observed_utc, observed_source)
        spec = _ThreadBindingSpec(
            thread_key=thread_key,
            native_id=native_id,
            title=title,
            host=host,
            observed_source=observed_source,
            observed_utc=observed_utc,
        )
        event = self._observation_event(
            "NATIVE_THREAD_BOUND",
            "thread",
            thread_key,
            observed_utc,
            _build_thread_binding_details(spec),
        )
        try:
            with self._transaction() as db:
                _assert_native_thread_not_replaced(db, spec.thread_key, spec.native_id)
                if self._record_in_transaction(db, event):
                    self._upsert_thread(db, _build_thread_binding_values(spec))
        except sqlite3.IntegrityError as exc:
            raise ValueError("native thread id already bound") from exc

    def bind_worktree(
        self,
        thread_key: str,
        path: Path,
        common_dir: Path,
        branch: str | None,
        base: str | None,
        head: str | None,
        disposable_flag: bool,
        *,
        observed_utc: str,
        observed_source: str = "registry.bind_worktree",
        creation_run_id: str | None = None,
        repo_id: str | None = None,
    ) -> None:
        observed_utc, observed_source = _observation_time(observed_utc, observed_source)
        effective_repo = repo_id or self.source_binding
        if effective_repo is None:
            raise ValueError("source binding is required")
        candidate = Path(path)
        if candidate.is_symlink():
            raise ValueError("worktree path may not be a symlink")
        canonical = candidate.resolve(strict=False)
        common = Path(common_dir).resolve(strict=False)
        disposable_flag, kind, status = _classify_bound_worktree(
            candidate, canonical, common, disposable_flag,
        )
        spec = _BoundWorktreeSpec(
            thread_key=thread_key,
            repo_id=effective_repo,
            canonical=canonical,
            common=common,
            branch=branch,
            base=base,
            head=head,
            kind=kind,
            status=status,
            disposable_flag=disposable_flag,
            creation_run_id=creation_run_id,
            observed_source=observed_source,
            observed_utc=observed_utc,
        )
        with self._transaction() as db:
            _bind_worktree_in_transaction(self, db, spec)

    def observe_git_worktree(
        self,
        path: Path,
        common_dir: Path,
        branch: str | None,
        head: str,
        observed_source: str,
        observed_utc: str,
    ) -> str:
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
        context = _BatchObservationContext(
            repo_id=self.source_binding,
            common=common,
            observed_source=observed_source,
            observed_utc=observed_utc,
        )
        with self._transaction() as db:
            return _record_verified_git_worktree(self, db, (canonical, branch, head), context)

    def observe_git_worktree_batch(
        self,
        observations: list[tuple[Path, str | None, str, bool]],
        common_dir: Path,
        observed_source: str,
        observed_utc: str,
    ) -> list[str]:
        """Apply a fully preflighted Git worktree inventory atomically."""
        observed_utc, observed_source = _observation_time(observed_utc, observed_source)
        if self.source_binding is None:
            raise ValueError("repository source binding is required")
        common = Path(common_dir).resolve(strict=True)
        context = _BatchObservationContext(
            repo_id=self.source_binding,
            common=common,
            observed_source=observed_source,
            observed_utc=observed_utc,
        )
        with self._transaction() as db:
            _require_repo_common_dir(db, self.source_binding, common)
            return [_observe_batch_entry(self, db, entry, context) for entry in observations]

    def associate_thread_worktree(
        self,
        thread_key: str,
        worktree_id: str,
        observed_source: str,
        observed_utc: str,
    ) -> None:
        """Associate existing identities without changing worktree classification."""
        observed_utc, observed_source = _observation_time(observed_utc, observed_source)
        details = {
            "thread_key": thread_key,
            "worktree_id": worktree_id,
            "observed_source": observed_source,
        }
        event = self._observation_event(
            "THREAD_WORKTREE_ASSOCIATED",
            "thread",
            thread_key,
            observed_utc,
            details,
        )
        with self._transaction() as db:
            thread = db.execute(
                "SELECT thread_key FROM threads WHERE thread_key=?",
                (thread_key,),
            ).fetchone()
            worktree = db.execute(
                "SELECT worktree_id FROM worktrees WHERE worktree_id=?",
                (worktree_id,),
            ).fetchone()
            if thread is None or worktree is None:
                raise ValueError("thread and worktree identities must already exist")
            if self._record_in_transaction(db, event):
                db.execute(
                    "UPDATE threads SET worktree_id=?,last_observed_at=? WHERE thread_key=?",
                    (worktree_id, observed_utc, thread_key),
                )
                db.execute(
                    "UPDATE tasks SET worktree_id=?,last_observed_at=? WHERE worker_thread_key=?",
                    (worktree_id, observed_utc, thread_key),
                )

    def observe_thread_activity(
        self,
        thread_key: str,
        status: str,
        observed_source: str,
        *,
        observed_utc: str,
    ) -> None:
        _validate_thread_activity_inputs(thread_key, status, observed_source)
        observed_utc, observed_source = _observation_time(observed_utc, observed_source)
        event = self._observation_event(
            "THREAD_ACTIVITY_OBSERVED",
            "thread",
            thread_key,
            observed_utc,
            {"activity_state": status, "observed_source": observed_source},
        )
        with self._transaction() as db:
            if self._record_in_transaction(db, event):
                cursor = db.execute(
                    "UPDATE threads SET activity_state=?,last_observed_at=? WHERE thread_key=?",
                    (status, observed_utc, thread_key),
                )
                if cursor.rowcount != 1:
                    raise ValueError("thread must be bound before activity observation")

    def observe_archive(
        self,
        thread_key: str,
        source: str,
        status: str,
        *,
        observed_utc: str,
    ) -> None:
        observed_utc, source = _observation_time(observed_utc, source)
        _validate_archive_status(status)
        event = self._observation_event(
            "ARCHIVE_OBSERVED",
            "thread",
            thread_key,
            observed_utc,
            {"status": status, "observed_source": source},
        )
        with self._transaction() as db:
            if self._record_in_transaction(db, event):
                cursor = db.execute(
                    "UPDATE threads SET archive_state=?, archive_evidence=?, last_observed_at=? "
                    "WHERE thread_key=?",
                    (status, source, observed_utc, thread_key),
                )
                if cursor.rowcount != 1:
                    raise ValueError("thread must be bound before archive observation")

    def reconcile_observations(
        self,
        observations: dict[str, Any],
        *,
        observed_source: str,
        observed_utc: str,
    ) -> ReconcileReport:
        """Apply a fully validated local Codex history observation batch."""
        observed_utc, observed_source = _observation_time(observed_utc, observed_source)
        lists = _flatten_observation_envelope(observations)
        if self.source_binding is None:
            raise ValueError("repository source binding is required")
        with self._transaction() as db:
            repo = db.execute(
                "SELECT git_common_dir FROM repositories WHERE repo_id=?",
                (self.source_binding,),
            ).fetchone()
            if repo is None:
                raise ValueError("repository source binding is unknown")
            common = Path(repo["git_common_dir"])
            self._reconcile_observations_in_transaction(
                db, lists, common, observed_source, observed_utc,
            )
            worktrees = sum(bool(row.get("cwd")) for _, row in lists if isinstance(row, dict))
        return ReconcileReport(len(lists), worktrees)

    def _reconcile_observations_in_transaction(
        self,
        db: sqlite3.Connection,
        lists: list[tuple[str, Any]],
        common: Path,
        observed_source: str,
        observed_utc: str,
    ) -> None:
        if self.source_binding is None:
            raise ValueError("repository source binding is required")
        validated = _validate_observations_in_transaction(db, self.source_binding, lists, common)
        context = _BatchObservationContext(
            repo_id=self.source_binding,
            common=common,
            observed_source=observed_source,
            observed_utc=observed_utc,
        )
        _apply_observations_in_transaction(self, db, validated, context)

    def inventory(self, status: str | None = None) -> tuple[dict[str, Any], ...]:
        with closing(self._connect()) as db:
            return _query_worktree_inventory(db, status)

    def plan_remove_completed(
        self,
        plan_id: str,
        observed_utc: str,
    ) -> tuple[dict[str, Any], ...]:
        _require_all_nonempty_strings(
            (plan_id, observed_utc),
            "removal plan identity and observation time are required",
        )
        with self._transaction() as db:
            return _plan_remove_completed_in_transaction(self, db, plan_id, observed_utc)

    def acquire_admin_lease(
        self,
        resource: str,
        owner_id: str,
        acquired_utc: str,
        expires_utc: str,
    ) -> int:
        raw_spec = _AdminLeaseSpec(
            resource=resource,
            owner_id=owner_id,
            acquired_utc=acquired_utc,
            expires_utc=expires_utc,
        )
        spec, acquired_dt = _normalize_admin_lease_spec(raw_spec)
        lease_id = f"lease:{spec.resource}"
        with self._transaction() as db:
            token = _resolve_admin_lease_token(db, spec, acquired_dt)
            db.execute(
                "INSERT INTO admin_leases VALUES(?,?,?,?,?,?) ON CONFLICT(lease_id) DO UPDATE SET "
                "owner_id=excluded.owner_id,acquired_utc=excluded.acquired_utc,"
                "expires_utc=excluded.expires_utc,fencing_token=excluded.fencing_token",
                (lease_id, spec.resource, spec.owner_id, spec.acquired_utc, spec.expires_utc, token),
            )
            return token

    def release_admin_lease(self, resource: str, owner_id: str, fencing_token: int) -> bool:
        with closing(self._connect()) as db:
            cursor = db.execute(
                "DELETE FROM admin_leases WHERE resource=? AND owner_id=? AND fencing_token=?",
                (resource, owner_id, fencing_token),
            )
            return cursor.rowcount == 1

    def is_bound_to_admin_checkout(self, git_common_dir: Path) -> bool:
        common = str(Path(git_common_dir).resolve(strict=True))
        with closing(self._connect()) as db:
            row = db.execute(
                "SELECT 1 FROM repositories WHERE git_common_dir=? LIMIT 1",
                (common,),
            ).fetchone()
            return row is not None

    @staticmethod
    def existing_binding_matches(path: Path, git_common_dir: Path, origin_url: str) -> bool:
        """Check the pinned DB's repo/origin identity without migrating or writing it."""
        return _existing_binding_matches(path, git_common_dir, origin_url)

    def bind_existing_repository(self, git_common_dir: Path, origin_url: str) -> bool:
        common = str(Path(git_common_dir).resolve(strict=True))
        with closing(self._connect()) as db:
            rows = db.execute(
                "SELECT repo_id FROM repositories WHERE git_common_dir=? AND origin_url=? "
                "ORDER BY repo_id",
                (common, origin_url),
            ).fetchall()
        if len(rows) != 1:
            return False
        self.source_binding = rows[0][0]
        return True

    def record(self, event: RegistryEvent) -> bool:
        with self._transaction() as db:
            return self._record_in_transaction(db, event)

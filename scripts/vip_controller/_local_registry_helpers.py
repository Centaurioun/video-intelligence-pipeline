"""Private SQL, worktree, lease, and envelope helpers for local_registry."""

import hashlib
import sqlite3
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any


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
    prunable: bool = False


@dataclass(frozen=True)
class _ThreadBindingSpec:
    thread_key: str
    native_id: str | None
    title: str | None
    host: str | None
    observed_source: str
    observed_utc: str


def _table_columns(db: sqlite3.Connection, table: str) -> dict[str, sqlite3.Row]:
    return {row[1]: row for row in db.execute(f"PRAGMA table_info({table})")}


def _validate_native_thread_binding(thread_key: str, native_id: str | None,
                                    observed_source: str) -> None:
    if not all((thread_key, observed_source)):
        raise ValueError("observed thread binding is incomplete")
    if native_id is not None and not native_id.strip():
        raise ValueError("observed thread binding is incomplete")


def _build_thread_binding_details(spec: _ThreadBindingSpec) -> dict[str, Any]:
    details: dict[str, Any] = {
        "native_thread_id": spec.native_id,
        "observed_source": spec.observed_source,
    }
    if spec.title is not None:
        details["title"] = spec.title
    if spec.host is not None:
        details["host"] = spec.host
    return details


def _build_thread_binding_values(spec: _ThreadBindingSpec) -> dict[str, Any]:
    values: dict[str, Any] = {
        "thread_key": spec.thread_key,
        "native_thread_id": spec.native_id,
        "last_observed_at": spec.observed_utc,
    }
    if spec.title is not None:
        values["actual_title"] = spec.title
    if spec.host is not None:
        values["host_kind"] = spec.host
    return values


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


def _filter_row_columns(columns: dict[str, sqlite3.Row], values: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in values.items() if key in columns}


def _require_observed_columns(columns: dict[str, sqlite3.Row], values: dict[str, Any],
                              entity_label: str) -> None:
    for name, column in columns.items():
        if _column_requires_explicit_value(column) and name not in values:
            raise ValueError(f"required {entity_label} field {name} is not observed")


def _should_update_thread_column(name: str, supplied: set[str]) -> bool:
    if name == "thread_key":
        return False
    return name in supplied or name not in {"activity_state", "archive_state"}


def _build_upsert_sql(table: str, key_column: str, names: list[str], updates: list[str]) -> str:
    placeholders = ",".join(["?"] * len(names))
    sql = f"INSERT INTO {table}({','.join(names)}) VALUES({placeholders})"
    if not updates:
        return sql
    assignments = ",".join(f"{name}=excluded.{name}" for name in updates)
    return f"{sql} ON CONFLICT({key_column}) DO UPDATE SET {assignments}"


def _insert_dispatch_pending_task(db: sqlite3.Connection, task_id: str, controller_id: str) -> None:
    columns = _table_columns(db, "tasks")
    task = _filter_row_columns(columns, {
        "task_id": task_id,
        "controller_id": controller_id,
        "owned_paths_fingerprint": "sha256:" + hashlib.sha256(b"[]").hexdigest(),
        "status": "DISPATCH_PENDING",
        "last_observed_at": "NOT_OBSERVED",
    })
    names = list(task)
    placeholders = ",".join(["?"] * len(names))
    db.execute(
        f"INSERT INTO tasks({','.join(names)}) VALUES({placeholders}) ON CONFLICT(task_id) DO NOTHING",
        tuple(task.values()),
    )


def _assert_native_thread_not_replaced(db: sqlite3.Connection, thread_key: str,
                                       native_id: str | None) -> None:
    prior = db.execute("SELECT native_thread_id FROM threads WHERE thread_key=?",
                       (thread_key,)).fetchone()
    if prior is None:
        return
    existing_id = prior["native_thread_id"]
    if existing_id is not None and native_id not in (None, existing_id):
        raise ValueError("native thread id cannot be replaced")


def _validate_admin_lease_request(resource: str, owner_id: str, acquired_utc: str,
                                  expires_utc: str) -> None:
    if not all((resource, owner_id, acquired_utc)) or expires_utc <= acquired_utc:
        raise ValueError("admin lease is invalid")


def _resolve_admin_lease_token(db: sqlite3.Connection, resource: str, owner_id: str,
                               acquired_utc: str) -> int:
    prior = db.execute("SELECT owner_id,expires_utc,fencing_token FROM admin_leases WHERE resource=?",
                       (resource,)).fetchone()
    if prior is None:
        return 1
    if prior["expires_utc"] > acquired_utc and prior["owner_id"] != owner_id:
        raise RuntimeError("admin resource is leased by another owner")
    return prior["fencing_token"] + 1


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
    if not candidate.exists():
        return False, "DISCOVERED_UNMANAGED", "UNKNOWN"
    if disposable_flag and not _is_main_git_checkout(canonical, common):
        return True, "REGISTERED_DISPOSABLE", "PRESENT"
    return False, "DISCOVERED_UNMANAGED", "PRESENT"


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


def _require_repo_common_dir(db: sqlite3.Connection, repo_id: str | None, common: Path) -> None:
    repo = db.execute("SELECT git_common_dir FROM repositories WHERE repo_id=?",
                      (repo_id,)).fetchone()
    if repo is None or repo[0] != str(common):
        raise ValueError("observed Git common dir does not match repository binding")


def _lookup_worktree_identity(db: sqlite3.Connection, repo_id: str, common: Path,
                              canonical: Path) -> tuple[str, sqlite3.Row | None]:
    existing = db.execute("SELECT * FROM worktrees WHERE absolute_canonical_path=?",
                          (str(canonical),)).fetchone()
    if existing is None:
        return _worktree_id(repo_id, common, canonical), None
    if existing["repo_id"] != repo_id or existing["git_common_dir"] != str(common):
        raise ValueError("worktree path is already bound to another repository")
    return existing["worktree_id"], existing


def _check_worktree_rebind_classification(db: sqlite3.Connection, worktree_id: str,
                                          kind: str, disposable_flag: bool) -> None:
    prior = db.execute("SELECT kind,disposable_registered,status FROM worktrees WHERE worktree_id=?",
                       (worktree_id,)).fetchone()
    if prior is None:
        return
    if prior["kind"] != kind or prior["disposable_registered"] != int(disposable_flag):
        raise ValueError("worktree classification cannot be changed by rebinding")


def _apply_observed_worktree(registry: Any, db: sqlite3.Connection, prior: sqlite3.Row | None,
                             spec: _ObservedWorktreeWrite) -> None:
    if prior is None:
        registry._upsert_worktree(db, {
            "worktree_id": spec.worktree_id, "repo_id": spec.repo_id,
            "absolute_canonical_path": str(spec.canonical), "git_common_dir": str(spec.common),
            "branch_ref": spec.branch, "base_sha": None, "head_sha": spec.head,
            "kind": "DISCOVERED_UNMANAGED", "status": spec.status,
            "disposable_registered": 0, "creation_run_id": "NOT_OBSERVED",
            "last_observed_at": spec.observed_utc,
        })
        return
    status_expr = (
        "CASE WHEN status IN ('PRESENT','UNKNOWN') THEN 'UNKNOWN' ELSE status END"
        if spec.prunable
        else "CASE WHEN status='UNKNOWN' THEN 'PRESENT' ELSE status END"
    )
    db.execute(
        f"UPDATE worktrees SET branch_ref=?,head_sha=?,status={status_expr},last_observed_at=? WHERE worktree_id=?",
        (spec.branch, spec.head, spec.observed_utc, spec.worktree_id),
    )


def _observe_batch_entry(registry: Any, db: sqlite3.Connection,
                         entry: tuple[Path, str | None, str, bool],
                         context: _ReconcileContext) -> str:
    path, branch, head, prunable = entry
    if Path(path).exists() == prunable:
        raise ValueError("worktree availability changed after Git preflight")
    canonical = Path(path).resolve(strict=not prunable)
    worktree_id, prior = _lookup_worktree_identity(db, context.repo_id, context.common, canonical)
    status = "UNKNOWN" if prunable else "PRESENT"
    details = {"path": str(canonical), "git_common_dir": str(context.common), "branch": branch,
               "head_sha": head, "observed_source": context.observed_source, "availability": status}
    event = registry._observation_event("GIT_WORKTREE_OBSERVED", "worktree", worktree_id,
                                        context.observed_utc, details, context.repo_id)
    if registry._record_in_transaction(db, event):
        spec = _ObservedWorktreeWrite(worktree_id, context.repo_id, canonical, context.common,
                                      branch, head, status, context.observed_utc, prunable=prunable)
        _apply_observed_worktree(registry, db, prior, spec)
    return worktree_id


def _require_observation_rows(value: Any) -> list[Any]:
    is_list = isinstance(value, list)
    if not is_list:
        raise ValueError("observation rows must be lists")
    return value


def _collect_observation_rows(observations: dict[str, Any]) -> list[tuple[str, Any]]:
    lists: list[tuple[str, Any]] = []
    for key in ("threads", "archived_threads"):
        rows = _require_observation_rows(observations.get(key, []))
        lists.extend((key, row) for row in rows)
    return lists


def _flatten_observation_envelope(observations: dict[str, Any]) -> list[tuple[str, Any]]:
    is_dict = isinstance(observations, dict)
    if not is_dict or set(observations) - {"threads", "archived_threads"}:
        raise ValueError("invalid observation envelope")
    return _collect_observation_rows(observations)

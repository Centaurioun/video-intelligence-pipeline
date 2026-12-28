"""Private observation validation and reconciliation helpers for local_registry."""

import sqlite3
from pathlib import Path
from typing import Any

from ._local_registry_helpers import (
    _assert_native_thread_not_replaced,
    _build_thread_binding_details,
    _build_thread_binding_values,
    _ReconcileContext,
    _ThreadBindingSpec,
    _ValidatedObservation,
    _worktree_id,
)


def _assert_thread_key_available(prior_key: sqlite3.Row | None, native_id: str) -> None:
    if prior_key is None or prior_key["native_thread_id"] == native_id:
        return
    if prior_key["native_thread_id"] is None:
        raise ValueError("native thread key is already reserved by an unbound thread")
    raise ValueError("native thread key is bound to another id")


def _resolve_observation_thread_key(db: sqlite3.Connection, native_id: str) -> str:
    prior = db.execute("SELECT thread_key FROM threads WHERE native_thread_id=?",
                       (native_id,)).fetchone()
    thread_key = prior["thread_key"] if prior is not None else f"codex:{native_id}"
    prior_key = db.execute("SELECT native_thread_id FROM threads WHERE thread_key=?",
                           (thread_key,)).fetchone()
    _assert_thread_key_available(prior_key, native_id)
    return thread_key


def _extract_native_thread_id(row: Any) -> str:
    raw_id = row.get("id") if isinstance(row, dict) else None
    if not isinstance(raw_id, str) or not raw_id.strip():
        raise ValueError("native thread id is required")
    return raw_id.strip()


def _validate_observation_thread_identity(db: sqlite3.Connection, row: Any,
                                          seen: set[str]) -> tuple[str, str]:
    native_id = _extract_native_thread_id(row)
    if native_id in seen:
        raise ValueError("duplicate native thread id in observation batch")
    seen.add(native_id)
    return native_id, _resolve_observation_thread_key(db, native_id)


def _validate_optional_observation_fields(row: dict[str, Any]) -> None:
    for key in ("title", "hostId", "cwd"):
        value = row.get(key)
        if value is not None and not isinstance(value, str):
            raise ValueError("invalid optional observation field")


def _validate_observation_status(row: dict[str, Any]) -> str:
    status = row.get("status")
    if not isinstance(status, str) or status not in {"active", "idle", "notLoaded"}:
        raise ValueError("invalid observed thread status")
    return status


def _validate_observation_fields(repo_id: str | None, row: dict[str, Any]) -> str:
    if row.get("kind") != "codex" or row.get("projectId") != repo_id:
        raise ValueError("observation is outside the bound repository")
    status = _validate_observation_status(row)
    _validate_optional_observation_fields(row)
    return status


def _validate_cwd_path(cwd: str) -> str:
    path = Path(cwd)
    if path.is_symlink():
        raise ValueError("observed worktree path may not be a symlink")
    if not path.is_absolute():
        raise ValueError("observed worktree path must be absolute")
    return str(path.resolve(strict=False))


def _assert_cwd_repo_match(db: sqlite3.Connection, repo_id: str | None,
                           canonical: str, common: Path) -> None:
    existing = db.execute("SELECT repo_id,git_common_dir FROM worktrees WHERE absolute_canonical_path=?",
                          (canonical,)).fetchone()
    if existing is None:
        return
    if existing["repo_id"] != repo_id or existing["git_common_dir"] != str(common):
        raise ValueError("observed worktree is bound to another repository")


def _validate_observation_cwd(db: sqlite3.Connection, repo_id: str | None,
                              cwd: str | None, common: Path) -> None:
    if not cwd:
        return
    _assert_cwd_repo_match(db, repo_id, _validate_cwd_path(cwd), common)


def _validate_observations_in_transaction(db: sqlite3.Connection, repo_id: str | None,
                                          lists: list[tuple[str, Any]],
                                          common: Path) -> list[_ValidatedObservation]:
    seen: set[str] = set()
    validated: list[_ValidatedObservation] = []
    for collection, row in lists:
        native_id, thread_key = _validate_observation_thread_identity(db, row, seen)
        status = _validate_observation_fields(repo_id, row)
        _validate_observation_cwd(db, repo_id, row.get("cwd"), common)
        validated.append(_ValidatedObservation(collection, row, native_id, status, thread_key))
    return validated


def _apply_thread_binding(registry: Any, db: sqlite3.Connection, obs: _ValidatedObservation,
                          context: _ReconcileContext) -> None:
    spec = _ThreadBindingSpec(
        obs.thread_key, obs.native_id, obs.row.get("title"), obs.row.get("hostId"),
        context.observed_source, context.observed_utc,
    )
    event = registry._observation_event(
        "NATIVE_THREAD_BOUND", "thread", obs.thread_key, context.observed_utc,
        _build_thread_binding_details(spec),
    )
    applied = registry._record_in_transaction(db, event)
    _assert_native_thread_not_replaced(db, obs.thread_key, obs.native_id)
    if applied:
        registry._upsert_thread(db, _build_thread_binding_values(spec))


def _apply_thread_activity(registry: Any, db: sqlite3.Connection, obs: _ValidatedObservation,
                           context: _ReconcileContext) -> None:
    event = registry._observation_event(
        "THREAD_ACTIVITY_OBSERVED", "thread", obs.thread_key, context.observed_utc,
        {"activity_state": obs.status, "observed_source": context.observed_source},
    )
    if not registry._record_in_transaction(db, event):
        return
    cursor = db.execute("UPDATE threads SET activity_state=?,last_observed_at=? WHERE thread_key=?",
                        (obs.status, context.observed_utc, obs.thread_key))
    if cursor.rowcount != 1:
        raise ValueError("thread must be bound before activity observation")


def _apply_thread_archive(registry: Any, db: sqlite3.Connection, obs: _ValidatedObservation,
                          context: _ReconcileContext) -> None:
    if obs.collection != "archived_threads":
        return
    event = registry._observation_event(
        "ARCHIVE_OBSERVED", "thread", obs.thread_key, context.observed_utc,
        {"status": "ARCHIVED", "observed_source": context.observed_source},
    )
    if registry._record_in_transaction(db, event):
        db.execute(
            "UPDATE threads SET archive_state='ARCHIVED',archive_evidence=?,last_observed_at=? WHERE thread_key=?",
            (context.observed_source, context.observed_utc, obs.thread_key),
        )


def _associate_existing_worktree(registry: Any, db: sqlite3.Connection,
                                 ids: tuple[str, str], context: _ReconcileContext) -> None:
    worktree_id, thread_key = ids
    details = {"thread_key": thread_key, "worktree_id": worktree_id,
               "observed_source": context.observed_source}
    event = registry._observation_event("THREAD_WORKTREE_ASSOCIATED", "thread", thread_key,
                                        context.observed_utc, details)
    if not registry._record_in_transaction(db, event):
        return
    db.execute("UPDATE threads SET worktree_id=?,last_observed_at=? WHERE thread_key=?",
               (worktree_id, context.observed_utc, thread_key))
    db.execute("UPDATE tasks SET worktree_id=?,last_observed_at=? WHERE worker_thread_key=?",
               (worktree_id, context.observed_utc, thread_key))


def _bind_discovered_worktree(registry: Any, db: sqlite3.Connection,
                              obs: _ValidatedObservation, context: _ReconcileContext) -> None:
    path = Path(obs.row["cwd"])
    canonical = path.resolve(strict=False)
    worktree_id = _worktree_id(context.repo_id, context.common, canonical)
    kind, state = "DISCOVERED_UNMANAGED", "PRESENT" if path.exists() else "UNKNOWN"
    details = {"path": str(canonical), "git_common_dir": str(context.common), "branch": None,
               "base_sha": None, "head_sha": None, "kind": kind,
               "disposable_registered": False, "status": state,
               "thread_key": obs.thread_key, "observed_source": context.observed_source}
    event = registry._observation_event("WORKTREE_BOUND", "worktree", worktree_id,
                                        context.observed_utc, details, context.repo_id)
    if not registry._record_in_transaction(db, event):
        return
    worktree_row = {
        "worktree_id": worktree_id, "repo_id": context.repo_id,
        "absolute_canonical_path": str(canonical), "git_common_dir": str(context.common),
        "branch_ref": None, "base_sha": None, "head_sha": "NOT_OBSERVED", "kind": kind,
        "status": state, "disposable_registered": 0, "creation_run_id": "NOT_OBSERVED",
        "last_observed_at": context.observed_utc,
    }
    registry._bind_worktree_records(db, worktree_row, obs.thread_key, context.observed_utc)


def _assert_existing_worktree_repo(existing: sqlite3.Row, context: _ReconcileContext) -> None:
    if existing["repo_id"] != context.repo_id or existing["git_common_dir"] != str(context.common):
        raise ValueError("observed worktree is bound to another repository")


def _apply_thread_worktree(registry: Any, db: sqlite3.Connection, obs: _ValidatedObservation,
                           context: _ReconcileContext) -> None:
    cwd = obs.row.get("cwd")
    if not cwd:
        return
    canonical = str(Path(cwd).resolve(strict=False))
    existing = db.execute("SELECT worktree_id,repo_id,git_common_dir FROM worktrees WHERE absolute_canonical_path=?",
                          (canonical,)).fetchone()
    if existing is None:
        _bind_discovered_worktree(registry, db, obs, context)
        return
    _assert_existing_worktree_repo(existing, context)
    _associate_existing_worktree(registry, db, (existing["worktree_id"], obs.thread_key), context)


def _apply_observations_in_transaction(registry: Any, db: sqlite3.Connection,
                                       validated: list[_ValidatedObservation],
                                       context: _ReconcileContext) -> None:
    for obs in validated:
        _apply_thread_binding(registry, db, obs, context)
        _apply_thread_activity(registry, db, obs, context)
        _apply_thread_archive(registry, db, obs, context)
        _apply_thread_worktree(registry, db, obs, context)

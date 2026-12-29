"""Timestamp, thread-binding, lease, and observation-batch helpers for local_registry."""

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Any

from ._local_registry_worktrees import (
    _BatchObservationContext,
    _persist_bound_worktree_records,
    _worktree_id,
)


_ALLOWED_ACTIVITY_STATES = frozenset({"active", "idle", "notLoaded", "unknown"})
_ALLOWED_OBSERVATION_BATCH_STATUSES = frozenset({"active", "idle", "notLoaded"})
_ALLOWED_ARCHIVE_STATES = frozenset({"ARCHIVED", "UNARCHIVED", "UNKNOWN"})
_OBSERVATION_ENVELOPE_KEYS = frozenset({"threads", "archived_threads"})
_OPTIONAL_OBSERVATION_STR_KEYS = ("title", "hostId", "cwd")


@dataclass(frozen=True)
class _ValidatedObservation:
    collection: str
    row: dict[str, Any]
    native_id: str
    status: str
    thread_key: str


@dataclass(frozen=True)
class _ThreadBindingSpec:
    thread_key: str
    native_id: str | None
    title: str | None
    host: str | None
    observed_source: str
    observed_utc: str


@dataclass(frozen=True)
class _AdminLeaseSpec:
    resource: str
    owner_id: str
    acquired_utc: str
    expires_utc: str


def _require_nonempty_observation_source(source: str) -> str:
    if not isinstance(source, str) or not source.strip():
        raise ValueError("observation source is required")
    return source.strip()


def _normalize_utc_timestamp(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("observed_utc must be a timezone-aware UTC timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("observed_utc must be a timezone-aware UTC timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("observed_utc must be a timezone-aware UTC timestamp")
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _observation_time(value: str, source: str) -> tuple[str, str]:
    normalized_source = _require_nonempty_observation_source(source)
    normalized_utc = _normalize_utc_timestamp(value)
    return normalized_utc, normalized_source


def _require_all_nonempty_strings(values: tuple[object, ...], error_message: str) -> None:
    if not all(values):
        raise ValueError(error_message)


def _validate_native_thread_binding(
    thread_key: str,
    native_id: str | None,
    observed_source: str,
) -> None:
    _require_all_nonempty_strings((thread_key, observed_source), "observed thread binding is incomplete")
    if native_id is not None and not native_id.strip():
        raise ValueError("observed thread binding is incomplete")


def _validate_thread_activity_inputs(
    thread_key: str,
    status: str,
    observed_source: str,
) -> None:
    if not thread_key or not observed_source:
        raise ValueError("thread activity observation is incomplete")
    if status not in _ALLOWED_ACTIVITY_STATES:
        raise ValueError("thread activity observation is incomplete")


def _validate_archive_status(status: str) -> None:
    if status not in _ALLOWED_ARCHIVE_STATES:
        raise ValueError("invalid observed archive status")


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


def _assert_native_thread_not_replaced(
    db: sqlite3.Connection,
    thread_key: str,
    native_id: str | None,
) -> None:
    prior = db.execute(
        "SELECT native_thread_id FROM threads WHERE thread_key=?",
        (thread_key,),
    ).fetchone()
    if prior is None:
        return
    existing_id = prior["native_thread_id"]
    if existing_id is not None and native_id not in (None, existing_id):
        raise ValueError("native thread id cannot be replaced")


def _parse_lease_utc(value: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("admin lease is invalid")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("admin lease is invalid") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("admin lease is invalid")
    return parsed.astimezone(timezone.utc)


def _format_lease_utc(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _normalize_admin_lease_spec(spec: _AdminLeaseSpec) -> tuple[_AdminLeaseSpec, datetime]:
    if not all((spec.resource, spec.owner_id)):
        raise ValueError("admin lease is invalid")
    acquired_dt = _parse_lease_utc(spec.acquired_utc)
    expires_dt = _parse_lease_utc(spec.expires_utc)
    if expires_dt <= acquired_dt:
        raise ValueError("admin lease is invalid")
    normalized = _AdminLeaseSpec(
        resource=spec.resource,
        owner_id=spec.owner_id,
        acquired_utc=_format_lease_utc(acquired_dt),
        expires_utc=_format_lease_utc(expires_dt),
    )
    return normalized, acquired_dt


def _validate_admin_lease_spec(spec: _AdminLeaseSpec) -> None:
    _normalize_admin_lease_spec(spec)


def _resolve_admin_lease_token(
    db: sqlite3.Connection,
    spec: _AdminLeaseSpec,
    acquired_dt: datetime | None = None,
) -> int:
    effective_acquired = acquired_dt if acquired_dt is not None else _parse_lease_utc(spec.acquired_utc)
    prior = db.execute(
        "SELECT owner_id,expires_utc,fencing_token FROM admin_leases WHERE resource=?",
        (spec.resource,),
    ).fetchone()
    if prior is None:
        return 1
    prior_expires = _parse_lease_utc(prior["expires_utc"])
    if prior_expires > effective_acquired and prior["owner_id"] != spec.owner_id:
        raise RuntimeError("admin resource is leased by another owner")
    return prior["fencing_token"] + 1


def _require_observation_rows(value: Any) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError("observation rows must be lists")
    return value


def _flatten_observation_envelope(observations: dict[str, Any]) -> list[tuple[str, Any]]:
    if not isinstance(observations, dict) or set(observations) - _OBSERVATION_ENVELOPE_KEYS:
        raise ValueError("invalid observation envelope")
    flattened: list[tuple[str, Any]] = []
    for key in ("threads", "archived_threads"):
        rows = _require_observation_rows(observations.get(key, []))
        flattened.extend((key, row) for row in rows)
    return flattened


def _assert_thread_key_available(prior_key: sqlite3.Row | None, native_id: str) -> None:
    if prior_key is None or prior_key["native_thread_id"] == native_id:
        return
    if prior_key["native_thread_id"] is None:
        raise ValueError("native thread key is already reserved by an unbound thread")
    raise ValueError("native thread key is bound to another id")


def _resolve_observation_thread_key(db: sqlite3.Connection, native_id: str) -> str:
    prior = db.execute(
        "SELECT thread_key FROM threads WHERE native_thread_id=?",
        (native_id,),
    ).fetchone()
    thread_key = prior["thread_key"] if prior is not None else f"codex:{native_id}"
    prior_key = db.execute(
        "SELECT native_thread_id FROM threads WHERE thread_key=?",
        (thread_key,),
    ).fetchone()
    _assert_thread_key_available(prior_key, native_id)
    return thread_key


def _extract_native_thread_id(row: Any) -> str:
    raw_id = row.get("id") if isinstance(row, dict) else None
    if not isinstance(raw_id, str) or not raw_id.strip():
        raise ValueError("native thread id is required")
    return raw_id.strip()


def _validate_observation_thread_identity(
    db: sqlite3.Connection,
    row: Any,
    seen: set[str],
) -> tuple[str, str]:
    native_id = _extract_native_thread_id(row)
    if native_id in seen:
        raise ValueError("duplicate native thread id in observation batch")
    seen.add(native_id)
    return native_id, _resolve_observation_thread_key(db, native_id)


def _validate_optional_observation_fields(row: dict[str, Any]) -> None:
    for key in _OPTIONAL_OBSERVATION_STR_KEYS:
        value = row.get(key)
        if value is not None and not isinstance(value, str):
            raise ValueError("invalid optional observation field")


def _validate_observation_status(row: dict[str, Any]) -> str:
    status = row.get("status")
    if not isinstance(status, str) or status not in _ALLOWED_OBSERVATION_BATCH_STATUSES:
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


def _assert_cwd_repo_match(
    db: sqlite3.Connection,
    repo_id: str | None,
    canonical: str,
    common: Path,
) -> None:
    existing = db.execute(
        "SELECT repo_id,git_common_dir FROM worktrees WHERE absolute_canonical_path=?",
        (canonical,),
    ).fetchone()
    if existing is None:
        return
    if existing["repo_id"] != repo_id or existing["git_common_dir"] != str(common):
        raise ValueError("observed worktree is bound to another repository")


def _validate_observation_cwd(
    db: sqlite3.Connection,
    repo_id: str | None,
    cwd: str | None,
    common: Path,
) -> None:
    if not cwd:
        return
    _assert_cwd_repo_match(db, repo_id, _validate_cwd_path(cwd), common)


def _validate_observations_in_transaction(
    db: sqlite3.Connection,
    repo_id: str | None,
    lists: list[tuple[str, Any]],
    common: Path,
) -> list[_ValidatedObservation]:
    seen: set[str] = set()
    validated: list[_ValidatedObservation] = []
    for collection, row in lists:
        native_id, thread_key = _validate_observation_thread_identity(db, row, seen)
        status = _validate_observation_fields(repo_id, row)
        _validate_observation_cwd(db, repo_id, row.get("cwd"), common)
        validated.append(_ValidatedObservation(collection, row, native_id, status, thread_key))
    return validated


def _apply_thread_binding(
    registry: Any,
    db: sqlite3.Connection,
    obs: _ValidatedObservation,
    context: _BatchObservationContext,
) -> None:
    spec = _ThreadBindingSpec(
        thread_key=obs.thread_key,
        native_id=obs.native_id,
        title=obs.row.get("title"),
        host=obs.row.get("hostId"),
        observed_source=context.observed_source,
        observed_utc=context.observed_utc,
    )
    event = registry._observation_event(
        "NATIVE_THREAD_BOUND",
        "thread",
        obs.thread_key,
        context.observed_utc,
        _build_thread_binding_details(spec),
    )
    applied = registry._record_in_transaction(db, event)
    _assert_native_thread_not_replaced(db, obs.thread_key, obs.native_id)
    if applied:
        registry._upsert_thread(db, _build_thread_binding_values(spec))


def _apply_thread_activity(
    registry: Any,
    db: sqlite3.Connection,
    obs: _ValidatedObservation,
    context: _BatchObservationContext,
) -> None:
    event = registry._observation_event(
        "THREAD_ACTIVITY_OBSERVED",
        "thread",
        obs.thread_key,
        context.observed_utc,
        {"activity_state": obs.status, "observed_source": context.observed_source},
    )
    if not registry._record_in_transaction(db, event):
        return
    cursor = db.execute(
        "UPDATE threads SET activity_state=?,last_observed_at=? WHERE thread_key=?",
        (obs.status, context.observed_utc, obs.thread_key),
    )
    if cursor.rowcount != 1:
        raise ValueError("thread must be bound before activity observation")


def _apply_thread_archive(
    registry: Any,
    db: sqlite3.Connection,
    obs: _ValidatedObservation,
    context: _BatchObservationContext,
) -> None:
    if obs.collection != "archived_threads":
        return
    event = registry._observation_event(
        "ARCHIVE_OBSERVED",
        "thread",
        obs.thread_key,
        context.observed_utc,
        {"status": "ARCHIVED", "observed_source": context.observed_source},
    )
    if registry._record_in_transaction(db, event):
        db.execute(
            "UPDATE threads SET archive_state='ARCHIVED',archive_evidence=?,last_observed_at=? "
            "WHERE thread_key=?",
            (context.observed_source, context.observed_utc, obs.thread_key),
        )


def _associate_existing_worktree(
    registry: Any,
    db: sqlite3.Connection,
    ids: tuple[str, str],
    context: _BatchObservationContext,
) -> None:
    worktree_id, thread_key = ids
    details = {
        "thread_key": thread_key,
        "worktree_id": worktree_id,
        "observed_source": context.observed_source,
    }
    event = registry._observation_event(
        "THREAD_WORKTREE_ASSOCIATED",
        "thread",
        thread_key,
        context.observed_utc,
        details,
    )
    if not registry._record_in_transaction(db, event):
        return
    db.execute(
        "UPDATE threads SET worktree_id=?,last_observed_at=? WHERE thread_key=?",
        (worktree_id, context.observed_utc, thread_key),
    )
    db.execute(
        "UPDATE tasks SET worktree_id=?,last_observed_at=? WHERE worker_thread_key=?",
        (worktree_id, context.observed_utc, thread_key),
    )


def _bind_discovered_worktree(
    registry: Any,
    db: sqlite3.Connection,
    obs: _ValidatedObservation,
    context: _BatchObservationContext,
) -> None:
    path = Path(obs.row["cwd"])
    canonical = path.resolve(strict=False)
    worktree_id = _worktree_id(context.repo_id, context.common, canonical)
    kind = "DISCOVERED_UNMANAGED"
    state = "PRESENT" if path.exists() else "UNKNOWN"
    details = {
        "path": str(canonical),
        "git_common_dir": str(context.common),
        "branch": None,
        "base_sha": None,
        "head_sha": None,
        "kind": kind,
        "disposable_registered": False,
        "status": state,
        "thread_key": obs.thread_key,
        "observed_source": context.observed_source,
    }
    event = registry._observation_event(
        "WORKTREE_BOUND",
        "worktree",
        worktree_id,
        context.observed_utc,
        details,
        context.repo_id,
    )
    if not registry._record_in_transaction(db, event):
        return
    worktree_row = {
        "worktree_id": worktree_id,
        "repo_id": context.repo_id,
        "absolute_canonical_path": str(canonical),
        "git_common_dir": str(context.common),
        "branch_ref": None,
        "base_sha": None,
        "head_sha": "NOT_OBSERVED",
        "kind": kind,
        "status": state,
        "disposable_registered": 0,
        "creation_run_id": "NOT_OBSERVED",
        "last_observed_at": context.observed_utc,
    }
    _persist_bound_worktree_records(
        registry,
        db,
        worktree_row,
        (obs.thread_key, context.observed_utc),
    )


def _assert_existing_worktree_repo(
    existing: sqlite3.Row,
    context: _BatchObservationContext,
) -> None:
    if existing["repo_id"] != context.repo_id or existing["git_common_dir"] != str(context.common):
        raise ValueError("observed worktree is bound to another repository")


def _apply_thread_worktree(
    registry: Any,
    db: sqlite3.Connection,
    obs: _ValidatedObservation,
    context: _BatchObservationContext,
) -> None:
    cwd = obs.row.get("cwd")
    if not cwd:
        return
    canonical = str(Path(cwd).resolve(strict=False))
    existing = db.execute(
        "SELECT worktree_id,repo_id,git_common_dir FROM worktrees WHERE absolute_canonical_path=?",
        (canonical,),
    ).fetchone()
    if existing is None:
        _bind_discovered_worktree(registry, db, obs, context)
        return
    _assert_existing_worktree_repo(existing, context)
    _associate_existing_worktree(registry, db, (existing["worktree_id"], obs.thread_key), context)


def _apply_observations_in_transaction(
    registry: Any,
    db: sqlite3.Connection,
    validated: list[_ValidatedObservation],
    context: _BatchObservationContext,
) -> None:
    for obs in validated:
        _apply_thread_binding(registry, db, obs, context)
        _apply_thread_activity(registry, db, obs, context)
        _apply_thread_archive(registry, db, obs, context)
        _apply_thread_worktree(registry, db, obs, context)

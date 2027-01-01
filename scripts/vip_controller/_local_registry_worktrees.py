"""Git worktree verification, classification, inventory, and removal-plan helpers."""

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
from typing import Any


_REMOVAL_DISPOSITION = "PRESERVED_PENDING_EXPLICIT_APPROVAL"
_REMOVAL_REASON = "owner approval and fresh lifecycle evidence are required"

_FILTERED_INVENTORY_SQL = (
    "SELECT DISTINCT w.* FROM worktrees w "
    "LEFT JOIN threads t ON t.worktree_id=w.worktree_id "
    "LEFT JOIN tasks k ON k.worktree_id=w.worktree_id OR k.worker_thread_key=t.thread_key "
    "WHERE lower(w.status)=lower(?) OR lower(k.status)=lower(?) "
    "ORDER BY w.absolute_canonical_path"
)

_COMPLETED_REMOVAL_CANDIDATES_SQL = (
    "SELECT DISTINCT w.worktree_id,w.absolute_canonical_path,w.head_sha,w.kind,w.status "
    "FROM worktrees w LEFT JOIN threads t ON t.worktree_id=w.worktree_id "
    "LEFT JOIN tasks k ON k.worktree_id=w.worktree_id OR k.worker_thread_key=t.thread_key "
    "WHERE lower(w.status) IN ('completed','terminal_inactive') "
    "OR lower(k.status) IN ('completed','terminal_inactive') "
    "ORDER BY w.absolute_canonical_path"
)


@dataclass(frozen=True)
class _BatchObservationContext:
    repo_id: str
    common: Path
    observed_source: str
    observed_utc: str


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
class _BoundWorktreeSpec:
    thread_key: str
    repo_id: str
    canonical: Path
    common: Path
    branch: str | None
    base: str | None
    head: str | None
    kind: str
    status: str
    disposable_flag: bool
    creation_run_id: str | None
    observed_source: str
    observed_utc: str


def _worktree_id(repo_id: str, common: Path, canonical: Path) -> str:
    digest = hashlib.sha256(f"{repo_id}\0{common}\0{canonical}".encode()).hexdigest()
    return f"worktree-{digest}"


def _is_main_git_checkout(canonical: Path, common: Path) -> bool:
    try:
        top_level = Path(
            subprocess.check_output(
                ["git", "-C", str(canonical), "rev-parse", "--show-toplevel"],
                text=True,
                stderr=subprocess.DEVNULL,
            ).strip()
        )
    except (OSError, subprocess.CalledProcessError):
        return False
    return top_level == canonical and common == canonical / ".git"


def _classify_bound_worktree(
    candidate: Path,
    canonical: Path,
    common: Path,
    disposable_flag: bool,
) -> tuple[bool, str, str]:
    if not candidate.exists():
        return False, "DISCOVERED_UNMANAGED", "UNKNOWN"
    if disposable_flag and not _is_main_git_checkout(canonical, common):
        return True, "REGISTERED_DISPOSABLE", "PRESENT"
    return False, "DISCOVERED_UNMANAGED", "PRESENT"


def _read_git_branch_ref(canonical: Path) -> str | None:
    try:
        return (
            subprocess.check_output(
                ["git", "-C", str(canonical), "symbolic-ref", "-q", "HEAD"],
                text=True,
                stderr=subprocess.DEVNULL,
            ).strip()
            or None
        )
    except subprocess.CalledProcessError:
        return None


def _verify_git_worktree_metadata(
    canonical: Path,
    common: Path,
    branch: str | None,
    head: str,
) -> None:
    try:
        facts = subprocess.check_output(
            [
                "git",
                "-C",
                str(canonical),
                "rev-parse",
                "--show-toplevel",
                "--path-format=absolute",
                "--git-common-dir",
                "HEAD",
            ],
            text=True,
            stderr=subprocess.DEVNULL,
        ).splitlines()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError("observed path is not a verified Git worktree") from exc
    if len(facts) < 3:
        raise ValueError("observed path is not a verified Git worktree")
    actual_root = Path(facts[0]).resolve(strict=True)
    actual_common = Path(facts[1]).resolve(strict=True)
    actual_branch = _read_git_branch_ref(canonical)
    if (actual_root, actual_common, facts[2], actual_branch) != (canonical, common, head, branch):
        raise ValueError("observed Git worktree metadata does not match the path")


def _require_repo_common_dir(
    db: sqlite3.Connection,
    repo_id: str | None,
    common: Path,
) -> None:
    repo = db.execute(
        "SELECT git_common_dir FROM repositories WHERE repo_id=?",
        (repo_id,),
    ).fetchone()
    if repo is None or repo[0] != str(common):
        raise ValueError("observed Git common dir does not match repository binding")


def _lookup_worktree_identity(
    db: sqlite3.Connection,
    repo_id: str,
    common: Path,
    canonical: Path,
) -> tuple[str, sqlite3.Row | None]:
    existing = db.execute(
        "SELECT * FROM worktrees WHERE absolute_canonical_path=?",
        (str(canonical),),
    ).fetchone()
    if existing is None:
        return _worktree_id(repo_id, common, canonical), None
    if existing["repo_id"] != repo_id or existing["git_common_dir"] != str(common):
        raise ValueError("worktree path is already bound to another repository")
    return existing["worktree_id"], existing


def _check_worktree_rebind_classification(
    db: sqlite3.Connection,
    worktree_id: str,
    kind: str,
    disposable_flag: bool,
) -> None:
    prior = db.execute(
        "SELECT kind,disposable_registered,status FROM worktrees WHERE worktree_id=?",
        (worktree_id,),
    ).fetchone()
    if prior is None:
        return
    if prior["kind"] != kind or prior["disposable_registered"] != int(disposable_flag):
        raise ValueError("worktree classification cannot be changed by rebinding")


def _build_bound_worktree_event_details(spec: _BoundWorktreeSpec) -> dict[str, Any]:
    return {
        "path": str(spec.canonical),
        "git_common_dir": str(spec.common),
        "branch": spec.branch,
        "base_sha": spec.base,
        "head_sha": spec.head,
        "kind": spec.kind,
        "disposable_registered": bool(spec.disposable_flag),
        "status": spec.status,
        "thread_key": spec.thread_key,
        "observed_source": spec.observed_source,
    }


def _build_bound_worktree_row(worktree_id: str, spec: _BoundWorktreeSpec) -> dict[str, Any]:
    return {
        "worktree_id": worktree_id,
        "repo_id": spec.repo_id,
        "absolute_canonical_path": str(spec.canonical),
        "git_common_dir": str(spec.common),
        "branch_ref": spec.branch,
        "base_sha": spec.base,
        "head_sha": spec.head or "NOT_OBSERVED",
        "kind": spec.kind,
        "status": spec.status,
        "disposable_registered": int(spec.disposable_flag),
        "creation_run_id": spec.creation_run_id or "NOT_OBSERVED",
        "last_observed_at": spec.observed_utc,
    }


def _persist_bound_worktree_records(
    registry: Any,
    db: sqlite3.Connection,
    worktree_row: dict[str, Any],
    thread_binding: tuple[str, str],
) -> None:
    thread_key, observed_utc = thread_binding
    worktree_id = worktree_row["worktree_id"]
    registry._upsert_worktree(db, worktree_row)
    registry._upsert_thread(
        db,
        {
            "thread_key": thread_key,
            "worktree_id": worktree_id,
            "last_observed_at": observed_utc,
        },
    )
    db.execute(
        "UPDATE tasks SET worktree_id=?,worker_thread_key=?,last_observed_at=? "
        "WHERE worker_thread_key=?",
        (worktree_id, thread_key, observed_utc, thread_key),
    )


def _apply_observed_worktree(
    registry: Any,
    db: sqlite3.Connection,
    prior: sqlite3.Row | None,
    spec: _ObservedWorktreeWrite,
) -> None:
    if prior is None:
        registry._upsert_worktree(db, {
            "worktree_id": spec.worktree_id,
            "repo_id": spec.repo_id,
            "absolute_canonical_path": str(spec.canonical),
            "git_common_dir": str(spec.common),
            "branch_ref": spec.branch,
            "base_sha": None,
            "head_sha": spec.head,
            "kind": "DISCOVERED_UNMANAGED",
            "status": spec.status,
            "disposable_registered": 0,
            "creation_run_id": "NOT_OBSERVED",
            "last_observed_at": spec.observed_utc,
        })
        return
    status_expr = (
        "CASE WHEN status IN ('PRESENT','UNKNOWN') THEN 'UNKNOWN' ELSE status END"
        if spec.prunable
        else "CASE WHEN status='UNKNOWN' THEN 'PRESENT' ELSE status END"
    )
    db.execute(
        f"UPDATE worktrees SET branch_ref=?,head_sha=?,status={status_expr},last_observed_at=? "
        "WHERE worktree_id=?",
        (spec.branch, spec.head, spec.observed_utc, spec.worktree_id),
    )


def _observe_batch_entry(
    registry: Any,
    db: sqlite3.Connection,
    entry: tuple[Path, str | None, str, bool],
    context: _BatchObservationContext,
) -> str:
    path, branch, head, prunable = entry
    if Path(path).exists() == prunable:
        raise ValueError("worktree availability changed after Git preflight")
    canonical = Path(path).resolve(strict=not prunable)
    worktree_id, prior = _lookup_worktree_identity(db, context.repo_id, context.common, canonical)
    status = "UNKNOWN" if prunable else "PRESENT"
    details = {
        "path": str(canonical),
        "git_common_dir": str(context.common),
        "branch": branch,
        "head_sha": head,
        "observed_source": context.observed_source,
        "availability": status,
    }
    event = registry._observation_event(
        "GIT_WORKTREE_OBSERVED",
        "worktree",
        worktree_id,
        context.observed_utc,
        details,
        context.repo_id,
    )
    if registry._record_in_transaction(db, event):
        spec = _ObservedWorktreeWrite(
            worktree_id=worktree_id,
            repo_id=context.repo_id,
            canonical=canonical,
            common=context.common,
            branch=branch,
            head=head,
            status=status,
            observed_utc=context.observed_utc,
            prunable=prunable,
        )
        _apply_observed_worktree(registry, db, prior, spec)
    return worktree_id


def _query_worktree_inventory(
    db: sqlite3.Connection,
    status: str | None,
) -> tuple[dict[str, Any], ...]:
    if status is None:
        rows = db.execute("SELECT * FROM worktrees ORDER BY absolute_canonical_path").fetchall()
    else:
        rows = db.execute(_FILTERED_INVENTORY_SQL, (status, status)).fetchall()
    return tuple(dict(row) for row in rows)


def _query_completed_removal_candidates(
    db: sqlite3.Connection,
) -> tuple[dict[str, Any], ...]:
    rows = db.execute(_COMPLETED_REMOVAL_CANDIDATES_SQL).fetchall()
    return tuple(
        {
            **dict(row),
            "disposition": _REMOVAL_DISPOSITION,
            "reason": _REMOVAL_REASON,
        }
        for row in rows
    )


def _find_existing_removal_plan_candidates(
    db: sqlite3.Connection,
    plan_id: str,
    candidates: tuple[dict[str, Any], ...],
) -> tuple[dict[str, Any], ...] | None:
    prior = db.execute(
        "SELECT details_json FROM events WHERE event_type='WORKTREE_REMOVAL_PLAN' AND object_key=?",
        (plan_id,),
    ).fetchone()
    if prior is None:
        return None
    saved = json.loads(prior[0]).get("candidates", [])
    if saved != list(candidates):
        raise ValueError("removal plan id already exists with a different candidate set")
    return tuple(saved)


def _ancestor_prefixes(path: Path) -> set[Path]:
    current = Path(path.anchor)
    prefixes = {current}
    for part in path.parts[1:]:
        current = current / part
        prefixes.add(current)
    return prefixes


def _reject_configured_path_symlinks(raw_common: Path, configured: Path) -> None:
    trusted_prefixes = _ancestor_prefixes(raw_common)
    current = Path(configured.anchor)
    for part in configured.parts[1:]:
        current = current / part
        if current not in trusted_prefixes and current.is_symlink():
            raise ValueError("registry path may not traverse symlinks")


def _bind_worktree_in_transaction(
    registry: Any,
    db: sqlite3.Connection,
    spec: _BoundWorktreeSpec,
) -> None:
    worktree_id, _ = _lookup_worktree_identity(db, spec.repo_id, spec.common, spec.canonical)
    _check_worktree_rebind_classification(db, worktree_id, spec.kind, spec.disposable_flag)
    event = registry._observation_event(
        "WORKTREE_BOUND",
        "worktree",
        worktree_id,
        spec.observed_utc,
        _build_bound_worktree_event_details(spec),
        spec.repo_id,
    )
    if registry._record_in_transaction(db, event):
        worktree_row = _build_bound_worktree_row(worktree_id, spec)
        _persist_bound_worktree_records(
            registry, db, worktree_row, (spec.thread_key, spec.observed_utc),
        )


def _record_verified_git_worktree(
    registry: Any,
    db: sqlite3.Connection,
    target: tuple[Path, str | None, str],
    context: _BatchObservationContext,
) -> str:
    canonical, branch, head = target
    _require_repo_common_dir(db, context.repo_id, context.common)
    worktree_id, prior = _lookup_worktree_identity(
        db, context.repo_id, context.common, canonical,
    )
    details = {
        "path": str(canonical),
        "git_common_dir": str(context.common),
        "branch": branch,
        "head_sha": head,
        "observed_source": context.observed_source,
    }
    event = registry._observation_event(
        "GIT_WORKTREE_OBSERVED",
        "worktree",
        worktree_id,
        context.observed_utc,
        details,
        context.repo_id,
    )
    if registry._record_in_transaction(db, event):
        spec = _ObservedWorktreeWrite(
            worktree_id=worktree_id,
            repo_id=context.repo_id,
            canonical=canonical,
            common=context.common,
            branch=branch,
            head=head,
            status="PRESENT",
            observed_utc=context.observed_utc,
        )
        _apply_observed_worktree(registry, db, prior, spec)
    return worktree_id


def _plan_remove_completed_in_transaction(
    registry: Any,
    db: sqlite3.Connection,
    plan_id: str,
    observed_utc: str,
) -> tuple[dict[str, Any], ...]:
    candidates = _query_completed_removal_candidates(db)
    existing = _find_existing_removal_plan_candidates(db, plan_id, candidates)
    if existing is not None:
        return existing
    details = {"plan_id": plan_id, "candidates": candidates}
    event = registry._observation_event(
        "WORKTREE_REMOVAL_PLAN",
        "removal_plan",
        plan_id,
        observed_utc,
        details,
    )
    registry._record_in_transaction(db, event)
    return candidates
